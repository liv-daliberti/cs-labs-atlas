import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
export async function smoke(origin, expectedBundle) {
  const get = async (path) => {
    const response = await fetch(new URL(path, origin), {
      signal: AbortSignal.timeout(30000),
      redirect: 'error',
    });
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return response;
  };
  const ready = await (await get('/readyz')).json();
  let expected, index;
  if (expectedBundle) {
    const config = JSON.parse(await readFile(path.join(expectedBundle, 'config.json')));
    const bytes = await readFile(path.join(expectedBundle, 'objects', config.manifestSha256));
    if (createHash('sha256').update(bytes).digest('hex') !== config.manifestSha256)
      throw new Error('Expected bundle manifest changed');
    expected = JSON.parse(bytes).files;
    const entry = expected['data/reader-objects.json'];
    index = entry
      ? JSON.parse(await readFile(path.join(expectedBundle, 'objects', entry.sha256)))
      : null;
  }
  for (const name of ['/', '/cs-departments.html', '/data.json', '/data/cs-hierarchy/index.json']) {
    const bytes = Buffer.from(await (await get(name)).arrayBuffer());
    const entry = expected?.[name === '/' ? 'index.html' : name.slice(1)];
    if (
      entry &&
      (createHash('sha256').update(bytes).digest('hex') !== entry.sha256 ||
        bytes.length !== entry.size)
    )
      throw new Error('Wrong deployed asset: ' + name);
  }
  const hidden = await fetch(new URL('/data/reader-objects.json', origin));
  if (hidden.status !== 404) throw new Error('Internal admission index is publicly exposed');
  const first = Object.keys(index?.files || {})[0];
  if (first) {
    const response = await get('/papers/' + first + '.' + (index.formats?.[first] || 'pdf'));
    const hash = createHash('sha256');
    let bytes = 0;
    for await (const part of response.body) {
      bytes += part.length;
      hash.update(part);
    }
    if (hash.digest('hex') !== first || bytes !== index.files[first])
      throw new Error('Paper smoke checksum failed');
  }
  const maintenance = await fetch(new URL('/api/atlas-storage/' + '0'.repeat(64), origin), {
    method: 'HEAD',
    redirect: 'error',
  });
  if (![401, 403, 404].includes(maintenance.status))
    throw new Error('Maintenance endpoint is publicly accessible');
  return ready;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(
    JSON.stringify(await smoke(process.argv[2] || 'http://127.0.0.1:8787', process.argv[3])),
  );
}
