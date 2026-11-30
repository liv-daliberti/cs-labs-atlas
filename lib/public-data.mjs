// Only datasets used by the current public pages. Retained research inventories
// stay in private storage and cannot become public merely by entering a manifest.
const files = new Set([
  '/data/cs-scope-rule.json',
  '/data/cs-metrics.json.gz',
  '/data/local-papers.json',
  '/data/paper-copies.json',
  '/data/local-library.json.gz',
  '/data/publication.json',
  '/data/school-progress.json',
  '/data/cs-hierarchy/index.json',
  '/data/cs-hierarchy/schools.json',
]);
export function publicDataPath(path) {
  if (!path.startsWith('/data/')) return true;
  return (
    files.has(path) ||
    /^\/data\/(?:cs-hierarchy|cs-pi-labs|cs-abstracts)\/[a-z0-9-]+\.json\.gz$/.test(path) ||
    /^\/data\/ai\/[a-zA-Z0-9_./-]+\.(?:json|json\.gz)$/.test(path)
  );
}
