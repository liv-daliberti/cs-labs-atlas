# All-school Stage 3 and 4 completion

Owner objective: finish every configured school through Stage 3 and Stage 4 carefully, with source-backed decisions and required independent audits. The goal remains open.

## Latest accepted-input measurement

The fresh audit at `ebdcaabdb3ed10abb5b394d89803a196e118a2c2` (Slurm33022523,2026-12-20 04:45:08–04:48:59UTC) measures **105/105 native Stage4 passes**, **88/105 native Stage3 passes**, and **80/105 Stage3 passes with current independent homes and websites audits**. It observed zero evaluation errors and zero concurrent reviewed-input changes. The remaining25 schools need Stage3 work; known source-quality corrections remain open even where an older released-school gate passes. See `CURRENT-STATUS.md` for the full table and `post-ethz-closure.json` for source fingerprints, audit findings and appointment bases. These are gate/audit measurements, not a new independent source review of every historical appointment.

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

## Integrated follow-up evidence

ETH Zurich's ten original-source appointment-year repairs landed at `6fccf6380c9b6ed5a7fd152b6ef32fd5bfef50f6`. The full suite passed (10,127 tests, 29 skipped, 61 warnings, 635.22 seconds), along with lint, all 105 charters and staged secret scanning. The accepted-only remaining hold is Ender Konukoglu in 2018; `ETHZ-SOURCE-REPAIR.json` records the exact ten proofs and before/after validation. The baseline above remains the earlier measurement, not a current completion claim.

The subsequent exact-asset archive lookup retrieved the original official D-ITET welcome presentation dated September17,2018. The reviewer rendered and visually read page7, including its professor captions, department heading and printed date. It positively proves Ender Konukoglu, Florian Dörfler, Orçun Göksel and Maryam Kamgarpour in2018. The latter three earlier searched-no-source outcomes are preserved as superseded by positive evidence. `ETHZ-FINAL-2018.json` records the four original-source proofs and accepted-only Stage4 validation: pass,0 open,208 PIs (106 contiguous-listing cases,102 period cases). The archive capture is2022; only the explicitly dated2018 document year is claimed. A fresh all-school measurement and normal landing validation remain required before reporting all-school completion totals.

Princeton's native independent homes audit is now recorded in the source-of-truth store: 50 of 145 rows, seed `e19d7df0652c`, sample hash `6479c255117e8ffd`, zero source-established wrong homes. The reviewer read all 50 recorded sources and seven separate faculty/owned-page supplements. Advisor metadata alone was not treated as an appointment proof. Mung Chiang's and Nick Feamster's exact older allocation versions were not found locally; the audit cites different hash-verified original sources supporting their historical Princeton departments and expressly does not certify the missing versions. Rebrova's later Oxford move and emeritus qualifications remain explicit; no new active appointment or PI eligibility was granted.

The completed audit was first validated against a private SQLite backup, then saved through the native `stage_audit` API only after the live population fingerprints matched the frozen draw. Native integrity/row-count backups bracket the write; `evidence-store check princeton` confirms the 28 exported JSON files still match the store. `PRINCETON-HOMES-AUDIT.json` preserves the complete seeded review and backup hashes. No home allocation or exported reviewed JSON was changed. A fresh all-school measurement is still required before updating completion totals.

## CMU homes counterexamples: class rework required

The independent native draw covers50 of496 accepted home rows, seed `5bcaa1eaaea2`. Original-byte-verified official and owned supplements establish three wrong homes: Inseung Kang is Mechanical Engineering with a courtesy RI appointment; Sarah Cen is ranked in ECE and EPP while the S3D program lists her as affiliated; Nicholas Boffi's owned site identifies MLD and Mathematical Sciences, while the CSD phrase cited by the allocation describes a student. All three fail with literal source quotes; none has been silently fixed. The47 other verdicts remain pending. The whole class must be reworked and freshly independently sampled because three failures exceed the native limit of two. This is a failed partial source review, not a completed home audit.

The current CMU charter is store-sourced, as are Princeton, EPFL, Berkeley, Stanford and Michigan. The native draw initially wrote the unreviewed CMU sample to `audit_run` while the task scope still named the JSON path; that scope error was logged and corrected to `stores/cmu/evidence.sqlite` before any verdict save. A private SQLite backup held the source review. Frozen population and sample equality were checked before the three verdicts were saved with the native API, with native integrity/row-count backups before and after. Source decisions and exported JSON were not edited. `CMU-HOMES-REWORK.json` preserves the actual verdicts, pending count, fingerprints and backup hashes.

CMU's separate `labpage-evidence.json` export differs from its store. The same mismatch is present when checking the frozen pre-verdict store. Source decision and layer-table hashes are identical before and after this audit; only audit history was written. No sync was performed, preserving the unrelated author/export discrepancy for separate reconciliation.

## Required next steps

## MIT homes review and separate source follow-ups

The native independent homes draw covers50 of298 rows, seed `c0c69d0b54cc`. The reviewer read retained original named faculty/owned-page contexts, an archived2016 EECS roster for Patrick Winston, and four newly captured original MIT News sources for historical Hidalgo, Picard, Gershenfeld and Zuckerman contexts. Exact older API/listing versions unavailable locally are explicitly not certified; separate verified originals are cited in their place. Under the native criterion, no source read proves a different home among the50 sampled rows. This is a pass of the evidence read, not a new certificate of every appointment, rank or formal primary tenure line. Visiting Scientist, post-tenure, emeritus and historical-only qualifications remain explicit.

Six follow-ups keep full MIT Stage3 completion open: missing ranked secondary units for Stultz, Coley, Gifford and Wainwright; Adib's joint Media Lab/EECS allocation and single-unit basis; and stronger departmental evidence for Asada's allocation, which cited advisory metadata. These were not silently repaired or counted as wrong-home counterexamples. `MIT-HOMES-AUDIT.json` contains the full native draw, actual source quotations and open follow-ups. Website audit and full school completion remain separate. Any allocation repair must be sourced, preserve all named units and receive a fresh independent audit against the changed population.

## Completion work that remains

Resolve each PI's basis, reviewed home and lab website or evidenced reason, preserve secondary affiliations, and finish the required source-read independent draws. Verify appointment intervals and missing years from actual sources; retain holds and excluded years transparently. Recompute gates and audit fingerprints after changes, land only tested exact files under the shared landing lock, and refresh the progress table from fresh measurements. The website release completed before this goal is version 86 at https://etai.works; subsequent research completion is a separate process.
