# Brown University — PI paper recovery, 2016–2026

Every one of the **98 admitted PIs passes Stages 0–4**. The recovered native
package contains **3,379 PI–paper links, representing 3,061 distinct OpenAlex
works across 96 labs**, up from 118 works across three labs.

[All 98 PI bibliographies](bibliography/all-labs.md) ·
[Every attributed paper and its evidence](bibliography/papers.csv) ·
[Distinct works and their PIs](bibliography/distinct-papers.csv)

| Measure | Before | After |
|---|---:|---:|
| Admitted PIs | 98 | 98 |
| Stages 0–4 | pass | pass |
| PI–paper links | 118 | 3,379 |
| Distinct OpenAlex work IDs | 118 | 3,061 |
| Labs with papers | 3 | 96 |
| Stage 5 findings | 188 | 2 |

All 118 original links retain their original titles, publication years, dates
and DOIs. PI names and person IDs, student records, prior reviewed values and
the existing Stage 2/3 audits are preserved. Papers shared by several PIs count
once per lab in the link total and once per OpenAlex work in the distinct total.

## What filled the gaps

Brown lacked its school-local DBLP identity and bibliography extraction. The
standard bulk-source pass found matches for 77 of the 98 admitted PIs; the
native builder can also use its retained profile evidence. The extraction
retains 236 candidate profiles, 11,825 publication records and 8,382 page-range
records. Candidate profiles are source material, not additional admitted PIs.

Twenty previously accepted Stage 2 computing-share identity decisions are
materialized into the builder inputs. Four further identities are bound after
reading owned publication evidence: Karianne Bergen through two exact DOI
links and original snapshot authorships; Nora Ayanian, Randall Balestriero and
Serena Booth through two distinct owned works apiece and their exact full-name
DBLP authorships. The [decisions](owned-identity-decisions.json) retain source
URLs, hashes, literal excerpts and the selected works. The proposed Yu-Ang Cheng
match for Yu Cheng was rejected; the latter uses his own DBLP/ORCID evidence.

Jiao's old faculty source quoted his title without his name, which yielded no
native appointment listings. The named 2026 profile fixes that specific issue.
The [official University of Delaware seminar biography](https://events.udel.edu/event/cis-seminar-series-fall-2025-zhicheng-jiao-phd-brown-university)
explicitly states a Brown assistant professorship since 2021. Its original
bytes, event date and exact role statement support a year-precision period
confirmed through September 12, 2025, together with direct 2025 and 2026 year
witnesses. The [appointment decision](jiao-appointment-decision.json) preserves
the uncertain 2021 boundary and makes no departure or later continuity claim.
These proofs recover 64 attributed papers for his lab.

The frozen institution sweep is preserved. Additional author records come
from the existing snapshot, without an API refresh. Native identity,
institutional authorship, appointment, genre and edition checks select every
exported paper.

## Remaining coverage and verification

John E. Savage and Thomas W. Doeppner have no attributed in-window paper in
the inspected sources. Their retained DBLP profiles contain 61 and 10 records,
respectively, with none dated 2016–2026. Both PIs remain visible, with explicit
[open coverage cases](remaining-zero-paper-labs.json). Neither is declared to
have no publications, and no identity or paper waiver is added. Their two
Stage 5 yield findings remain open.

This is the recovered native bibliography, pending later paper and accuracy
audits. It is not a certification of absolute bibliography completeness or
full-text availability. Stages 6–9 and the existing roster-year gaps retain
their own outcomes.

The frozen final private build, Slurm job `32917228`, completed with a native
receipt confirming unchanged inputs. [Exact conservation](private-verification.json),
[gate results](final-private-summary.json), and [schema validation](private-schema-validation.json)
verify all 98 PIs, all 118 original scientific records, passing Stages 0–4,
and zero schema violations in the 16 existing checked files. Sixteen absent
optional/downstream files remain listed in the schema report.

`collect.slurm` retains bulk identities and bibliographies; `recover.slurm`
materializes accepted identities; `final_private.slurm` replays the frozen
reviewed candidate. Original sources remain in the capture/snapshot stores.
`canonical.slurm` installs collected metadata only after the exact reviewed
inputs have landed, checks canonical preimages, appends the new source without
replacement, rebuilds natively, repeats conservation checks, and seeds eligible
papers into the early download catalog without fetching fresh metadata.
Canonical installation and verification receipts are retained in
`scratch/brown-papers-20261214/`.
