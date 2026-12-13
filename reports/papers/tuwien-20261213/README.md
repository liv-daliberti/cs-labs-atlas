# TU Wien bibliography recovery and Stages 3–4

The requested recovery retains all 71 original lab records and all 242 census
faculty records. The full linked bibliography is in
`scratch/tuwien-papers-20261213/report/all-labs.md` under the project data root;
`faculty-bibliography.csv` provides the same source inventory as a table.
Every lab has an individual linked bibliography, including explicit research
holds when no in-window entry has been identified. A broader bibliography
spans affiliations and is distinct from an eligible TU Wien lab assignment.

The original package had 20 lab–paper links for one lab. Recovery used the
institution sweep, source-owned publication sections, independently bound
DBLP identities, and complete paginated author queries. Raw API records,
original HTTP bytes, their hashes, excluded nonpaper genres and metadata
conflicts remain in the scratch evidence packet. No API cache is committed.

## Reviewed inputs

- `identity-bindings-school.json` contains 70 positive person bindings and an
  explicit unresolved provider-identity hold for Gerald Steinhardt. Independent
  review passed the whole positive class and its frozen 50-person sample.
  Same-school Ulrich Schmid and Michael Wimmer namesakes were distinguished
  through individually owned ORCIDs and source bridges.
- `faculty-periods.json` records eight independently verified appointment
  histories. Rank changes preserve their original dates. Pavol Cerny's end is
  2024 at year precision; Muhammad Shafique's is 2020 at year precision.
  Tobias Fiebig's TU Wien start is March 1, 2026. Michael Feischl's faculty
  start is March 2019. No continuous period is inferred from a retirement date.
- `gap-year-evidence.json` preserves exact qualified faculty-role points for
  Ina Wagner 2025, Margit Pohl 2025 and Wolfgang Zagler 2018/2019. The 2018
  thesis cover is genuinely dated 2018; a different thesis cataloged as 2019
  has a 2017 cover and was rejected as a 2019 role witness.
- `pi-basis-evidence.json` contains nine explicit doctoral-adviser records.
  Each source names the adviser and student, a dissertation, TU Wien and an
  in-window publication year. Observation dates are actual current readings.
  These are PI-basis evidence, not admitted student membership rows.
- `post-snapshot-works.json` contains 59 recent works accepted after independent
  original-source review. The third frozen 20-work round passed with zero
  errors. Earlier failed rounds and five unwired metadata conflicts are retained.

## Source-qualified replay

Exact original titles exposed retired and guest professors previously parsed
as regular ladder faculty, and unqualified German full-professor titles
previously missed. The independently reviewed correction candidate contains
335 exact observations. The isolated replay applies 330 observations within
the original 71-person frame; five additional faculty leads remain held for
separate Stage 2 review. Assistant, associate and `Ao.` titles are not globally
promoted against the TU Wien charter.

`census-overrides-candidate.json` preserves the live owner's existing Schmid
home-department correction and adds exact source-role corrections and three
year points. Its preimage and result hashes are recorded in
`census-candidate-manifest.json`. It is a private, reviewable merge candidate,
not an instruction to overwrite a live owner's source file.

The replay admits 61 source-qualified PIs: 54 through ladder-faculty evidence
and seven through independently verified doctoral advising. Ten original
records remain in the broader bibliography with an eligibility research hold;
they are not asserted to have no lab, identity or publications. Stage 4 passes
for all 61, using 53 contiguous listing spans and eight explicit periods.

Stage 3 requires a complete corrected homepage register and fresh independent
audits. The earlier website register selected 34 publication, project,
conference or redirect-stub pages; these cannot establish a lab homepage.
Actual homepage destinations, explicit Contact links and scoped access
outcomes are being reviewed in the isolated candidate. The new 61-person home
sample passed independently, 50/50. Shared unit sites preserve collective
ownership; a named coauthor citation is not evidence of site ownership.

## Reproduction and integration

All school paths use `atlas_paths`. `finalize_private.py` installs approved
inputs into an isolated replay. `final_native.slurm` builds the census, home
departments and native package, then checks Stage 4 and schemas. Submit from
the committed worktree with `atlas submit --from-worktree`; freeze its input
root while it runs. `website_candidate.py` authors a separate private worker
candidate requiring an independent seeded audit.

Use `TU_EXPORT_ORIGINAL_FRAME=1` with `export_bibliography.py` to retain the
original 71-record inventory after a source-qualified native rebuild. Prior
source candidates remain visible and native flags are recomputed from the
current package. The bibliography is a recovered source inventory, not a claim
of absolute completeness.

The canonical reviewed directory currently points to the separate live
`agent/tuwien-s3` owner's worktree. Its files and symlink have not been
overwritten. Canonical activation, the final Stage 3 audit and the refreshed
school status row must follow coordinated adoption of the reviewed candidate.
