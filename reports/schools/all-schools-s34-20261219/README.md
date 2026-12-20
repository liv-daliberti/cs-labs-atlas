# All-school Stage 3 and 4 completion

Owner objective: finish every configured school through Stage 3 and Stage 4 carefully, with source-backed decisions and required independent audits. The goal remains open.

## Fresh baseline

The read-only audit (Slurm 33020970, code `f39795a2d89776aefbf9fcc1a1975f2b36a14747`) measured all 105 configured schools between 2026-12-20 03:05:50 and 03:09:07 UTC. No school raised an evaluation error or changed its observed inputs during its read.

| Measure | Schools |
| --- | ---: |
| Native Stage 3 pass | 88 / 105 |
| Native Stage 4 pass | 103 / 105 |
| Stage 3 pass with current independent homes and websites audits | 79 / 105 |

The native Stage 3 gate reports independent audit problems without failing previously released schools. Full completion for this goal requires those reviews too. A native Stage 4 pass does not certify a new source-quality review. See `BASELINE.md` and `baseline.json` for per-school findings.

Stage 4 remains open for NTU (74 appointment-gap/interpolation cases) and Duke (Helen Li, missing 2024). A searched-no-source year requires at least two logged source-ladder rounds under D-0191 and never admits that year's papers. Existing source and appointment decisions must be preserved and checked before further changes.

## Work ownership

The all-school task initially owns only its audit/report scratch paths. Live Stage 3 school claims remain with their holders. School-specific reviews and repairs receive separate queue claims before writing. New research inputs stay on isolated branches until the normal full tests, lint, charter, secret and school trap checks pass; no research repository push is performed.

## Oxford homes independent review

The separately claimed `OXFORD-S3-HOMES-AUDIT-1219` freezes the native 50-row draw of 177 existing accepted home allocations, seed `1ba9ef23ad14`. The reviewer did not author or alter the allocations; their individual historical author was not recorded and is identified as such in the worker field. Every sampled row was read against locally retained original source context with verified original-byte hashes. Surname-order and nickname variants were read explicitly. HTTP gzip decoding changes only the reading view.

No sampled source established a different home (50 pass, 0 fail under the native audit rule). David Wallom and Min Chen received additional official Engineering Science profile checks while retaining the Oxford e-Research Centre as secondary. Tom Rainforth's exact older allocation source hash was unavailable in the bounded local stores; the reviewer instead read and cites the independently captured 2026-11-10 official Statistics profile. That review does not certify the missing earlier version. Stephen Pulman's emeritus listing supports the department only; the audit grants no new active appointment or PI eligibility.

The branch's `hierarchy/oxford/reviewed/audit-homes.json` retains each exact reviewed source URL, original hash, literal text-view quotation and qualification. Native audit validation passes for the fixed sample. Oxford still requires its independent websites audit; this home review alone does not close the school or change research admission.

## Completion standard

Resolve each PI's basis, reviewed home and lab website or evidenced reason, preserve secondary affiliations, and finish the required source-read independent draws. Verify appointment intervals and missing years from actual sources; retain holds and excluded years transparently. Recompute gates and audit fingerprints after changes, land only tested exact files under the shared landing lock, and refresh the progress table from fresh measurements. The website release completed before this goal is version 86 at https://etai.works; subsequent research completion is a separate process.
