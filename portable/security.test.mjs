import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { securityStore } from './security-store.mjs';
import {
  createRequestGuard,
  cloudflareClient,
  requestCategory,
  securityReport,
} from '../lib/request-security.mjs';
import crawlers from '../lib/ai-crawlers.json' with { type: 'json' };
const secret = 'security-test-secret-'.repeat(4);
const request = (path = '/', headers = {}, method = 'GET') =>
  new Request('https://site.test' + path, { headers, method });
function fixture(t) {
  const db = securityStore(':memory:');
  t.after(() => db.close());
  let time = 1000;
  const anomalies = [];
  const options = { db, secret, crawlers, now: () => time, onAnomaly: (e) => anomalies.push(e) };
  return {
    db,
    options,
    anomalies,
    guard: createRequestGuard(options),
    advance: (seconds) => {
      time += seconds;
    },
  };
}
const ok = () => new Response('ok');

test('10 JSON, 30 API, 120 page requests per client across routes, methods and independent guards', async (t) => {
  for (const [prefix, limit] of [
    ['/json/', 10],
    ['/api/', 30],
    ['/page/', 120],
  ]) {
    const f = fixture(t),
      other = createRequestGuard(f.options);
    const responses = await Promise.all(
      Array.from({ length: limit + 8 }, (_, i) =>
        (i % 2 ? f.guard : other)(
          request(prefix + i + (limit === 10 ? '.json' : ''), {}, i % 2 ? 'HEAD' : 'GET'),
          '192.0.2.10',
          ok,
        ),
      ),
    );
    assert.equal(responses.filter((r) => r.status === 200).length, limit);
    for (const denied of responses.filter((r) => r.status === 429)) {
      assert.equal(denied.headers.get('Retry-After'), '60');
      assert.equal(denied.headers.get('Cache-Control'), 'private, no-store');
    }
    assert.equal(
      (await f.guard(request(prefix + (limit === 10 ? 'data.json' : '')), '192.0.2.11', ok)).status,
      200,
    );
    f.advance(59);
    assert.equal(
      (
        await other(request(prefix + (limit === 10 ? 'data.json' : '')), '192.0.2.10', ok)
      ).headers.get('Retry-After'),
      '1',
    );
    f.advance(1);
    assert.equal(
      (await other(request(prefix + (limit === 10 ? 'data.json' : '')), '192.0.2.10', ok)).status,
      200,
    );
  }
});

test('rolling window does not reset at a minute boundary and categories are independent', async (t) => {
  const f = fixture(t);
  for (let i = 0; i < 5; i++) await f.guard(request('/one.json'), 'client', ok);
  f.advance(30);
  for (let i = 0; i < 5; i++) await f.guard(request('/two.json.gz'), 'client', ok);
  assert.equal((await f.guard(request('/three.json'), 'client', ok)).status, 429);
  assert.equal((await f.guard(request('/api/other'), 'client', ok)).status, 200);
  f.advance(30);
  for (let i = 0; i < 5; i++)
    assert.equal((await f.guard(request('/new.json'), 'client', ok)).status, 200);
  assert.equal((await f.guard(request('/new.json'), 'client', ok)).status, 429);
  assert.equal(requestCategory('/api/data.json'), 'json');
});

test('crawler enforcement and private index withdrawal happen before data access, including encoded paths', async (t) => {
  const f = fixture(t);
  const forbiddenNext = () => {
    throw Error('Must not access storage');
  };
  for (const [i, bot] of crawlers.entries()) {
    assert.equal(
      (
        await f.guard(
          request('/', { 'User-Agent': 'Mozilla/5.0 ' + bot.toLowerCase() + '/1.0' }),
          'bot' + i,
          forbiddenNext,
        )
      ).status,
      403,
    );
  }
  assert.equal(
    (await f.guard(request('/data.json', { 'User-Agent': 'Googlebot' }), 'search', forbiddenNext))
      .status,
    403,
  );
  assert.equal(
    (await f.guard(request('/', { 'User-Agent': 'Googlebot' }), 'search', ok)).status,
    200,
  );
  assert.equal(
    (await f.guard(request('/robots.txt', { 'User-Agent': 'GPTBot' }), 'robots', ok)).status,
    200,
  );
  for (const target of [
    '/data/reader-objects.json',
    '/%64ata/reader-objects.json',
    '/api/princeton-release',
    '/data/%2572eader-objects.json',
  ])
    assert.equal((await f.guard(request(target), target, forbiddenNext)).status, 404);
});

test('missing trusted identity, secret or database fails closed; proxy headers cannot choose identity', async (t) => {
  const f = fixture(t);
  const spoof = request('/', {
    'X-Forwarded-For': '1.2.3.4',
    'X-Real-IP': '1.2.3.4',
    'CF-Connecting-IP': '1.2.3.4',
  });
  assert.equal(cloudflareClient(spoof), null);
  Object.defineProperty(spoof, 'cf', { value: { colo: 'TEST' } });
  assert.equal(cloudflareClient(spoof), null);
  assert.equal(cloudflareClient(spoof, true), '1.2.3.4');
  for (const options of [
    { ...f.options, db: null },
    { ...f.options, secret: '' },
  ])
    assert.equal((await createRequestGuard(options)(request(), 'client', ok)).status, 503);
  assert.equal((await f.guard(request(), null, ok)).status, 503);
  const broken = createRequestGuard({
    ...f.options,
    db: {
      prepare() {
        throw Error('database offline');
      },
    },
  });
  assert.equal((await broken(request(), 'client', ok)).status, 503);
});

test('monitoring persists aggregate anomalies without visitor identifiers and prunes expired state', async (t) => {
  const f = fixture(t);
  for (let i = 0; i < 31; i++)
    await f.guard(
      request('/secret.json?token=private', { 'User-Agent': 'private-agent' }),
      '198.51.100.123',
      ok,
    );
  assert.equal(f.anomalies.length, 1);
  assert.equal(f.anomalies[0].outcome, 'limited');
  const report = await (await securityReport(f.db, 1000)).json();
  assert.equal(
    report.rows.reduce((a, r) => a + r.requests, 0),
    31,
  );
  assert.doesNotMatch(JSON.stringify(report), /198\.51|private-agent|token|secret.json/);
  const rows = await f.db.prepare('SELECT * FROM request_limits').bind().all();
  assert.doesNotMatch(JSON.stringify(rows), /198\.51|private-agent|token/);
  f.advance(14 * 86400 + 180);
  await f.guard(request(), 'another-client', ok);
  assert.equal(
    (await f.db.prepare('SELECT count(*) AS n FROM request_limits').bind().first()).n,
    1,
  );
  assert.equal(
    (await f.db.prepare('SELECT count(*) AS n FROM request_metrics').bind().first()).n,
    1,
  );
});

test('restarting a standalone instance retains limits, secret and monitoring', async (t) => {
  const directory = await mkdtemp(path.join(os.tmpdir(), 'atlas-security-'));
  t.after(() => rm(directory, { recursive: true, force: true }));
  const filename = path.join(directory, 'monitor.sqlite');
  let db = securityStore(filename);
  let guard = createRequestGuard({ db, secret: db.secret, now: () => 1000 });
  for (let i = 0; i < 10; i++) await guard(request('/file.json'), 'client', ok);
  db.close();
  db = securityStore(filename);
  t.after(() => db.close());
  guard = createRequestGuard({ db, secret: db.secret, now: () => 1001 });
  assert.equal((await guard(request('/other.json'), 'client', ok)).status, 429);
  assert.equal(
    (await (await securityReport(db, 1001)).json()).rows.reduce((n, r) => n + r.requests, 0),
    11,
  );
});
