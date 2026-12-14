Read-only final RAW-PRIMARY preflight completed in job32884871, pinned d9d8b30bb, node915, COMPLETED0:0 in16seconds. No source collection, canonical/private database mutation, science/date change or audit update occurred.

| School | Actual primary versions | Canonical exact | Append-safe missing | Private missing/invalid | Version conflicts |
|---|---:|---:|---:|---:|---:|
| SFU |171|2|169|0|0|
| Buffalo |47|2|45|0|0|
| PolyU |251|52|199|0|0|

All469expected actual URL/SHA versions were reopened against their assigned private stores and rehashed from raw_zlib with actual HTTP200. Every prospective canonical match was separately rehashed. No joint literal-URL version pressure or DOM-only originals were found. Canonical missing means a version still needs append; it is not a missing private original.

Buffalo47 includes the actual application/json originals https://orcid.org/0000-0001-7049-0592/affiliationGroups.json (SHA849da43c7b0f8d692549bee53e5d70fada26094ede2df04060af0e6bcf961409) and https://orcid.org/0000-0001-7049-0592/public-record.json (SHA664d0d9a12f4a4b9332981f3f0889340b39a0b078639d8df485060efa5cfb08c). Typed provider XML/API metadata is excluded by the root collector whitelist; no fragment was assigned an HTTP status or materialized as a capture. The collector is archived byte-exact and still matches the current root helper.

The complete per-version missing/append-safe/slot metadata and empty conflict manifests are in complete-primary-preflight.json. summary.json contains private store paths and SHA256 hashes, locator-set hashes and counts. All canonical reads used mode=ro and a consistent read-only transaction.

Initial job32884716 completed the live-root locator collection and raw comparison, with accepted URL/SHA sets unchanged at both ends. Refresh32884826 encountered a transient missing reviewed file during the root rebase. At root direction the final run uses the exact frozen469locator scope from that completed job (archived as frozen-initial-32884716.json), and the newest assigned SFU32884555 store; root explicitly confirmed no scientific changes during replay. Buffalo uses32884239 and PolyU uses the bounded final store. Signed review scope is unchanged.
