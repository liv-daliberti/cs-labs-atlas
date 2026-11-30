# Request protection

The Sites adapter contains the Worker routes and publishing generators described
below. This branch contains the shared guard and standalone server.

The Worker entrypoint and standalone HTTP server enforce shared, rolling
60-second limits before routing, storage access and edge caching: 10 JSON
requests (including compressed JSON and data paths), 30 other API requests,
and 120 ordinary page/asset requests per client. HEAD and failed requests count.
Excess requests return 429 with an integer Retry-After and private/no-store.
Missing identity, secret, database or schema fails closed with 503.

Sites uses D1 with an atomic timestamp-window update. The standalone server
uses persistent SQLite with the same SQL. Cloudflare supplies CF-Connecting-IP
at the Worker boundary; arbitrary Forwarded, X-Forwarded-For, X-Real-IP and
authenticated-user headers never select a rate-limit identity. Cloudflare's
[client IP contract](https://developers.cloudflare.com/fundamentals/reference/http-headers/#cf-connecting-ip)
applies, including its cross-zone Worker shared-IP behavior. Standalone serving
uses the TCP socket address. Behind a reverse proxy, enforce limits at the
public ingress; the standalone origin deliberately treats a proxy as one client.
Do not expose an additional unguarded origin.

Known AI crawler agents in scripts/rights/rights.json receive 403 except for
robots.txt. The generator synchronizes lib/ai-crawlers.json for both runtimes.
Other recognizable crawlers receive 403 on /data.json and /data/. robots.txt
excludes those paths for every crawler, including specifically named search
engines. Data responses carry noindex/nofollow/noarchive. A crawler that hides
its identity still encounters the per-IP limits; User-Agent matching cannot
identify every bot.

lib/public-data.mjs admits only datasets used by the present pages. The audit
command checks the full manifest, all visible school dataset references, and
potential secrets/internal paths in admitted JSON. It records every withdrawn
path in outputs/security/endpoint-audit.json. Research files and private bucket
objects are retained. The obsolete Princeton overlay API is removed. The
public metadata projection removes local evidence filesystem paths from three
datasets and updates their integrity references. Its original bytes remain in
private publication receipts; validation reconstructs the exact permitted
projection and rejects any other data change. Research rows, counts and the
reader allowlist retain their values.
The
reader's server-only admission index is no longer a public file. Both health
routes return status only. Reader files retain their frozen allowlist and ranges.
The upload API remains authenticated before object access. Dispatch-owned
authentication routes are controlled by Sites and are outside this Worker.

Successful assets use private browser caching for five minutes. Small ordinary
GET responses also use an internal, release-keyed edge cache after the guard.
No public shared-cache policy can skip per-request enforcement. Paper ranges
and conditional requests retain their original behavior. The frontend shares
pending research loads and school-progress data, caches school requests before
awaiting them, polls no more than once per two minutes, and respects Retry-After
with at most two automatic retries.

Monitoring stores minute/category/outcome totals and total handling duration
for 14 days. It never stores raw IPs, user agents, URLs, queries, cookies, user
identities or request bodies. Rate-limit state contains only purpose-separated
HMAC client keys and bounded admitted timestamps, expiring after two minutes
of inactivity. Cleanup runs at most once per minute of traffic; after an idle
period it runs on the next request. The standalone secret survives restarts
in the private SQLite database. Set ATLAS_MONITOR_DB to a persistent writable
path outside public assets; Docker Compose mounts a separate state volume.

Aggregate anomalies are recorded by their persistent counts and emitted as
structured warnings: 20 denied/crawler requests, 5 server failures, 50 missing
paths, or 500 requests per category/outcome per minute, with one escalation
at five times that count. GET /api/request-monitor returns the last 24 hours
(bounded to 2,000 rows) and flagged aggregates, requiring X-Atlas-Update-Token.
No external alert recipient or message delivery is configured.

Run npm run test:security and node scripts/audit-public-endpoints.mjs. Normal
publication also runs those gates. Add a dataset to the public policy only after
reviewing its need and exposure; changing the research manifest alone cannot
publish a withdrawn inventory route.

