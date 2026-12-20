# All-school Stage 3 and 4 completion

Owner objective: finish every configured school through Stage 3 and Stage 4 carefully, with source-backed decisions and required independent audits. The goal remains open.

## Fresh runtime baseline

The read-only audit (Slurm 33020970, code `f39795a2d89776aefbf9fcc1a1975f2b36a14747`) measured all 105 configured schools between 2026-12-20 03:05:50 and 03:09:07 UTC. No school raised an evaluation error or changed its observed inputs during its read. These are runtime measurements: sixteen reviewed-directory links point into working branches. They do not measure committed main evidence alone.

| Measure | Schools |
| --- | ---: |
| Native Stage 3 pass | 88 / 105 |
| Native Stage 4 pass | 103 / 105 |
| Stage 3 pass with current independent homes and websites audits | 79 / 105 |

The native Stage 3 gate reports independent audit problems without failing previously released schools. Full completion for this goal requires those reviews too. A native Stage 4 pass does not certify a new source-quality review. See `BASELINE.md` and `baseline.json` for per-school findings.

The runtime Stage 4 findings are NTU (74 appointment-gap/interpolation cases) and Duke (Helen Li, missing 2024). Investigation found that both schools already pass using their accepted main reviewed inputs: NTU has 300 contiguous-listing, 130 period and 10 searched-no-source cases; Duke has 153 contiguous-listing and 20 period cases. NTU's input in closure commit `0e975969d` is byte-identical to main. Their older active Stage 3 branches mask those accepted closures. No active link or author file was changed.

## Accepted-evidence baseline

The corrected accepted-evidence audit (Slurm 33021148, code `f39795a2d89776aefbf9fcc1a1975f2b36a14747`, 2026-12-20 03:33:38–03:36:23 UTC) reads committed reviewed files from the pinned code archive, retaining live generated/raw packages and read-only store-backed audits. It completed all 105 schools with zero errors and zero observed concurrent input changes. The archive's artificial common mtime was replaced with the byte-identical main file's real mtime, or the last committed source-change time when the live file differed. Two earlier diagnostic attempts are preserved in private scratch and are not used for completion counts.

| Accepted-evidence measure | Schools |
| --- | ---: |
| Native Stage 3 pass | 88 / 105 |
| Native Stage 4 pass | 104 / 105 |
| Stage 3 pass with current independent homes and websites audits | 79 / 105 |

See `ACCEPTED-BASELINE.md` and `accepted-baseline.json`. ETH Zurich is the remaining accepted-evidence Stage 4 failure: seven PIs, eleven PI-years. Its runtime pass relies on a separate uncommitted legacy extraction of 43 appointment periods. That extraction is preserved; appointment announcements and an unspecified end must not become proof through 2026. Source reconciliation is separately claimed and continues from original dated evidence.

The sixteen working-branch routes are NTU, CAS, Duke, Fudan, HUST, SFU, UBC, Buffalo, Sydney, Beihang, Korea, Monash, PolyU, SYSU, UCF and UCL. Reconcile their accepted appointment decisions before their Stage 3 work lands. A searched-no-source year requires at least two logged source-ladder rounds under D-0191 and never admits that year's papers. Existing source and appointment decisions must be preserved and checked before further changes.

## Work ownership

The all-school task initially owns only its audit/report scratch paths. Live Stage 3 school claims remain with their holders. School-specific reviews and repairs receive separate queue claims before writing. New research inputs stay on isolated branches until the normal full tests, lint, charter, secret and school trap checks pass; no research repository push is performed.

## Oxford homes independent review

The separately claimed `OXFORD-S3-HOMES-AUDIT-1219` freezes the native 50-row draw of 177 existing accepted home allocations, seed `1ba9ef23ad14`. The reviewer did not author or alter the allocations; their individual historical author was not recorded and is identified as such in the worker field. Every sampled row was read against locally retained original source context with verified original-byte hashes. Surname-order and nickname variants were read explicitly. HTTP gzip decoding changes only the reading view.

No sampled source established a different home (50 pass, 0 fail under the native audit rule). David Wallom and Min Chen received additional official Engineering Science profile checks while retaining the Oxford e-Research Centre as secondary. Tom Rainforth's exact older allocation source hash was unavailable in the bounded local stores; the reviewer instead read and cites the independently captured 2026-11-10 official Statistics profile. That review does not certify the missing earlier version. Stephen Pulman's emeritus listing supports the department only; the audit grants no new active appointment or PI eligibility.

The branch's `hierarchy/oxford/reviewed/audit-homes.json` retains each exact reviewed source URL, original hash, literal text-view quotation and qualification. Native audit validation passes for the fixed sample. This home review alone does not close the school or change research admission.

## Oxford website counterexamples: rework required

The separately claimed website review freezes 50 of 177 existing rows, seed `6747bc0a02be`. It retrieved 147 original source/check captures locally and verified their original-byte hashes. Five inspected selections already exceed the native class limit of two errors:

| PI | Source-established problem |
| --- | --- |
| Aleks Kissinger | Shared Quantum Group thesis index presented as a PI homepage; his name appears as a 2011 thesis author. |
| Anthony W. Lin | Current site describes TU Munich/Max-Planck; Oxford appears as a former 2016–2019 post. |
| Matt Kusner | Current site describes Montreal/Mila and explicitly calls Oxford a former post. |
| Natalia Ares | Selected St Anne's institutional profile identifies a separate personal website. |
| Sadie Creese | Selected page resolves to the institutional faculty profile, classified as a homepage. |

These five failures are recorded with exact source quotations and original hashes in `audit-websites.json`. The other 45 verdicts remain pending; no passing verdict was inferred from retrieval or a hash match. The native audit therefore remains incomplete. The class needs source-backed repair and a fresh independent review; Oxford remains open under this goal. Historical eligible versions and explicit researched move/profile reasons may be investigated, while the person identities and scientific admission rules remain unchanged.

## Completion standard

Resolve each PI's basis, reviewed home and lab website or evidenced reason, preserve secondary affiliations, and finish the required source-read independent draws. Verify appointment intervals and missing years from actual sources; retain holds and excluded years transparently. Recompute gates and audit fingerprints after changes, land only tested exact files under the shared landing lock, and refresh the progress table from fresh measurements. The website release completed before this goal is version 86 at https://etai.works; subsequent research completion is a separate process.
