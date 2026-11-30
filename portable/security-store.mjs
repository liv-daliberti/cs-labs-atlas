import { DatabaseSync } from 'node:sqlite';
import { randomBytes } from 'node:crypto';
import { SECURITY_SCHEMA } from '../lib/request-security.mjs';

// The production standalone server persists to a writable volume. No IPs or
// request headers are written to this database. D1 exposes the same interface.
export function securityStore(filename) {
  const sqlite = new DatabaseSync(filename);
  sqlite.exec('PRAGMA journal_mode = WAL; PRAGMA busy_timeout = 5000;');
  sqlite.exec(SECURITY_SCHEMA);
  sqlite.exec(
    'CREATE TABLE IF NOT EXISTS local_secret (id INTEGER PRIMARY KEY CHECK(id=1), secret TEXT NOT NULL)',
  );
  sqlite
    .prepare('INSERT OR IGNORE INTO local_secret(id, secret) VALUES(1, ?)')
    .run(randomBytes(32).toString('hex'));
  const { secret } = sqlite.prepare('SELECT secret FROM local_secret WHERE id=1').get();
  function prepare(sql) {
    const statement = sqlite.prepare(sql);
    return {
      bind(...values) {
        return {
          first: async () => statement.get(...values) ?? null,
          all: async () => ({ results: statement.all(...values) }),
          run: async () => statement.run(...values),
        };
      },
    };
  }
  return {
    secret,
    prepare,
    batch: async (statements) => {
      for (const statement of statements) await statement.run();
    },
    close: () => sqlite.close(),
  };
}
