# Virginia Tech and Michigan missing-student recovery

Reviewed the 164 labs with zero recorded students in the starting packages. Added 1,010 student memberships across 76 previously empty labs. 88 labs remain without admissible student evidence. A zero in the package means no verified record, not a finding that a PI had no students.

| School | Labs with students before | After | Student records added | Empty labs remaining |
| --- | --- | --- | --- | --- |
| Virginia Tech | 78/141 (55.3%) | 108/141 (76.6%) | 510 | 33 |
| Michigan | 280/381 (73.5%) | 326/381 (85.6%) | 500 | 55 |

The reviewed evidence includes current and dated former PhD, master’s, undergraduate and explicitly student-role visitors. Entire eligible roster sections were considered. Postdocs, staff, committee-only relationships and coauthors alone do not establish student membership. Shared rosters require a named individual adviser. A dated observation proves membership in that year; it does not supply unobserved start or end dates. Former students without an individual in-window date remain unresolved. Future expected degrees are not completed degrees. Explicit nonlocal memberships and pre-2016 observations were excluded.

Each accepted entry retains a quotation, source URL, original captured-byte SHA-256, role, date basis and review metadata. Michigan decisions were recorded in its authoritative evidence store and exported through the supported API. Large PDFs, transfer-encoded captures and static embedded Google Sites HTML were decoded without executing page scripts. Source verification checks every accepted and held quotation against its saved source and verifies the original byte hash.

Both packages were rebuilt with the native builder in private school overlays. Validation recounts student roles, confirms the same PI inventory, preserves all existing member identifiers and lab-paper keys, and checks every proposed quote/hash survived native identity merging. Several evidence rows can collapse into one student record when degrees or spelling variants refer to the same person. Counts here are student–lab memberships, not globally unique people.

Remaining gaps include undated former rosters, mixed staff/student alumni, shared lab rosters without individual adviser attribution, and unavailable source pages. Michigan’s charter disallows live and archived Deep Blue thesis harvesting; Virginia Tech’s thesis host is archive-only. Those restrictions were respected. Search snippets, publication coauthorship, current jobs and download dates were not used to invent student relationships or dates.

Files:

- [All original empty labs and outcomes](labs.csv). Includes explicit unresolved reasons and candidate URLs.
- [New native student records](new-students.csv). Names, roles, observed year facts and source links.
- [Unresolved named observations](unresolved-observations.csv). These are review leads, not admitted student records.
- [Source retrieval attempts](source-attempts.csv). Includes unsuccessful and archived requests; a request status alone is not source evidence.
- [Validation and source receipts](validation.json). Native before/after counts, preservation results and source hashes.

The all-school [progress table](../easy-wins-20261126/table.md) is refreshed only for Virginia Tech and Michigan; other school measurements retain their own timestamps.
