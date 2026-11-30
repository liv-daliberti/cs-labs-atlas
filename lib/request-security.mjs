// Runs before routing and caching. Counters are shared across isolates via D1/SQLite.
import { publicDataPath } from './public-data.mjs';
export const LIMITS = { json: 10, api: 30, page: 120 };
export const SECURITY_SCHEMA = `
CREATE TABLE IF NOT EXISTS request_limits (
  client TEXT NOT NULL, category TEXT NOT NULL, hits TEXT NOT NULL,
  allowed INTEGER NOT NULL, expires INTEGER NOT NULL,
  PRIMARY KEY(client, category)
);
CREATE INDEX IF NOT EXISTS request_limits_expiry ON request_limits(expires);
CREATE TABLE IF NOT EXISTS request_metrics (
  minute INTEGER NOT NULL, category TEXT NOT NULL, outcome TEXT NOT NULL,
  requests INTEGER NOT NULL DEFAULT 0, duration_ms INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(minute, category, outcome)
);
`;

export function normalizedPath(request) {
  try {
    const value = decodeURIComponent(new URL(request.url).pathname);
    if (value.includes('\\') || value.includes('\0') || value.includes('%')) return null;
    return value.replace(/\/{2,}/g, '/');
  } catch {
    return null;
  }
}

export function requestCategory(path) {
  if (
    /\.(json|json\.gz)$/i.test(path) ||
    path === '/healthz' ||
    path === '/readyz' ||
    path.startsWith('/data/')
  )
    return 'json';
  return path === '/api' || path.startsWith('/api/') ? 'api' : 'page';
}

export function cloudflareClient(request, trustedWorkerBoundary = false) {
  // Only call at the actual Worker boundary. Cloudflare overwrites this header;
  // never fall back to Forwarded, X-Forwarded-For, X-Real-IP or identity headers.
  // Sites dispatch preserves the provider header but not Request.cf.
  if (!trustedWorkerBoundary) return null;
  const ip = request.headers.get('CF-Connecting-IP');
  return ip && /^[0-9a-f:.]+$/i.test(ip) && ip.length <= 45 ? ip.toLowerCase() : null;
}

async function clientKey(secret, ip, now) {
  const encoder = new TextEncoder();
  const key = await crypto.subtle.importKey(
    'raw',
    encoder.encode(secret),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  const signature = await crypto.subtle.sign(
    'HMAC',
    key,
    encoder.encode('atlas-request-limit:' + ip),
  );
  return [...new Uint8Array(signature)].map((x) => x.toString(16).padStart(2, '0')).join('');
}

// An atomic rolling 60-second window: parallel requests cannot over-admit.
// Only admitted timestamps are retained, at most LIMITS[category] per client.
export async function consume(db, key, category, now) {
  return db
    .prepare(
      `INSERT INTO request_limits(client, category, hits, allowed, expires)
    VALUES (?, ?, json_array(?), 1, ? + 120)
    ON CONFLICT(client, category) DO UPDATE SET
      allowed = (SELECT count(*) FROM json_each(request_limits.hits) WHERE value > ?) < ?,
      hits = (SELECT json_group_array(value) FROM (
        SELECT value FROM json_each(request_limits.hits) WHERE value > ?
        UNION ALL SELECT ? WHERE (SELECT count(*) FROM json_each(request_limits.hits) WHERE value > ?) < ?
      )), expires = ? + 120
    RETURNING allowed, CAST(json_extract(hits, '$[0]') AS INTEGER) + 60 AS reset`,
    )
    .bind(
      key,
      category,
      now,
      now,
      now - 60,
      LIMITS[category],
      now - 60,
      now,
      now - 60,
      LIMITS[category],
      now,
    )
    .first();
}

function errorResponse(request, status, message, retry) {
  const headers = {
    'Cache-Control': 'private, no-store',
    'Content-Type': 'text/plain; charset=utf-8',
  };
  if (retry) headers['Retry-After'] = String(retry);
  return new Response(request.method === 'HEAD' ? null : message, { status, headers });
}

export function createRequestGuard({
  db,
  secret,
  crawlers = [],
  now = () => Math.floor(Date.now() / 1000),
  onAnomaly = () => {},
}) {
  let lastCleanup = -Infinity;
  const crawler = new RegExp(
    crawlers.map((s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') || '(?!)',
    'i',
  );

  async function record(category, outcome, duration = 0) {
    const time = now(),
      minute = Math.floor(time / 60) * 60;
    const row = await db
      .prepare(
        `INSERT INTO request_metrics(minute, category, outcome, requests, duration_ms)
      VALUES (?, ?, ?, 1, ?) ON CONFLICT(minute, category, outcome)
      DO UPDATE SET requests = requests + 1, duration_ms = duration_ms + excluded.duration_ms
      RETURNING requests`,
      )
      .bind(minute, category, outcome, Math.max(0, Math.round(duration)))
      .first();
    // Bounded, aggregate-only alerts: no IP, path, query, UA, token or user ID.
    const threshold =
      outcome === 'limited'
        ? 20
        : outcome === 'error'
          ? 5
          : outcome === 'missing'
            ? 50
            : outcome === 'crawler'
              ? 20
              : 500;
    if (row.requests === threshold || row.requests === threshold * 5)
      onAnomaly({ event: 'request_anomaly', minute, category, outcome, requests: row.requests });
    if (time - lastCleanup >= 60) {
      lastCleanup = time;
      await db.batch([
        db.prepare('DELETE FROM request_limits WHERE expires <= ?').bind(time),
        db.prepare('DELETE FROM request_metrics WHERE minute < ?').bind(minute - 14 * 86400),
      ]);
    }
  }

  return async function guard(request, client, next) {
    const path = normalizedPath(request),
      category = requestCategory(path || '/');
    const started = performance.now();
    try {
      if (!db || typeof secret !== 'string' || secret.length < 32 || !client) {
        onAnomaly({
          event: 'request_protection_unavailable',
          category,
          reason: !db ? 'database_missing' : !client ? 'client_identity_missing' : 'secret_missing',
        });
        return errorResponse(request, 503, 'Request protection temporarily unavailable.', 60);
      }
      const time = now();
      const row = await consume(db, await clientKey(secret, client, time), category, time);
      let response, outcome;
      if (!row.allowed) {
        response = errorResponse(
          request,
          429,
          'Too many requests. Please try again later.',
          Math.max(1, row.reset - time),
        );
        outcome = 'limited';
      } else if (
        path !== '/robots.txt' &&
        (crawler.test(request.headers.get('User-Agent') || '') ||
          ((path === '/data.json' || path?.startsWith('/data/')) &&
            /bot|crawl|spider|slurp|facebookexternalhit/i.test(
              request.headers.get('User-Agent') || '',
            )))
      ) {
        response = errorResponse(request, 403, 'Automated AI crawling is not permitted.');
        outcome = 'crawler';
      } else if (!path || !publicDataPath(path) || path === '/api/princeton-release') {
        response = errorResponse(request, 404, 'Not found');
        outcome = 'missing';
      } else {
        try {
          response = await next();
        } catch {
          onAnomaly({ event: 'request_handler_unavailable', category });
          response = errorResponse(request, 503, 'Site data temporarily unavailable.', 60);
        }
        outcome =
          response.status >= 500
            ? 'error'
            : response.status === 404
              ? 'missing'
              : response.status >= 400
                ? 'rejected'
                : 'ok';
      }
      await record(category, outcome, performance.now() - started);
      // Keep responses browser-cacheable; shared caches must never skip this guard.
      response = new Response(response.body, response);
      response.headers.set('X-Content-Type-Options', 'nosniff');
      response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
      if (path === '/data.json' || path?.startsWith('/data/'))
        response.headers.set('X-Robots-Tag', 'noindex, nofollow, noarchive, noai, noimageai');
      return response;
    } catch {
      onAnomaly({ event: 'request_protection_unavailable', category });
      return errorResponse(request, 503, 'Request protection temporarily unavailable.', 60);
    }
  };
}

export async function securityReport(db, now = Math.floor(Date.now() / 1000)) {
  const results = await db
    .prepare(
      `SELECT minute, category, outcome, requests, duration_ms
    FROM request_metrics WHERE minute >= ? ORDER BY minute DESC, category, outcome LIMIT 2000`,
    )
    .bind(Math.floor(now / 60) * 60 - 86400)
    .all();
  const rows = results.results;
  const anomalies = rows.filter(
    (row) =>
      row.requests >=
      (row.outcome === 'limited' || row.outcome === 'crawler'
        ? 20
        : row.outcome === 'error'
          ? 5
          : row.outcome === 'missing'
            ? 50
            : 500),
  );
  return Response.json(
    { retentionDays: 14, period: 'last 24 hours', rows, anomalies },
    {
      headers: { 'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff' },
    },
  );
}
