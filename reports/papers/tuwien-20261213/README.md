# TU Wien bibliography recovery and Stages 3–4

The requested recovery retains all 71 original lab records and all 242 census
faculty records. The full linked bibliography is in
[the 71-lab index](bibliography/all-labs.md);
`bibliography/faculty-bibliography.csv` provides the same source inventory as a table.
Every lab has an individual linked bibliography, including explicit research
holds when no in-window entry has been identified. A broader bibliography
spans affiliations and is distinct from an eligible TU Wien lab assignment.
The current inventory has 13,247 source records across all 71 original labs.
Exact title/year variants sharing a DOI remain separately visible with conflict
flags; this number is not a count of distinct verified papers. Three additional
publisher chapter records close the two bibliography gaps. Steinhardt's faculty
attribution is explicitly inferred from primary conference biography and publisher
provenance; no provider binding or native assignment follows from that inference.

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
Preserving the other Stage 3 branch's committed namesake separation produces
243 census records, including the separately identified ETIT Ulrich Schmid;
all original faculty observations remain accounted for. The accepted PI set
and the audited home-department fingerprints remain unchanged. Stage 2 also passes.

Stage 3 passes with a complete corrected homepage register and fresh independent
audits. The earlier website register selected 34 publication, project,
conference or redirect-stub pages; these cannot establish a lab homepage.
Actual homepage destinations, explicit Contact links and scoped access
outcomes are independently reviewed: 50 captured sites and 11 official Contact
URLs retained without fetching under their recorded access-policy outcomes.
The new 61-person home and website samples each passed independently, 50/50.
The earlier 49/50 website round remains preserved; Werthner's frameset shell was
replaced by its literal named content page before the fresh passing draw.
Shared unit sites preserve collective
ownership; a named coauthor citation is not evidence of site ownership.

## Paper-batch acceptance remains open

The frozen replay has 3,874 provisional native links across 60 of the 61
qualified PIs. All 20 original rows are exactly unchanged. The independent full
native sample found 15 passes, four metadata failures and one doubtful row:
weighted error 4.5 exceeds the allowed one. There were no sampled faculty
identity, school-affiliation, appointment-year or paper-genre errors.

The four definite metadata errors concern three publication days and one coauthor
spelling. A separate source-disagreement screen found 816 work IDs with differing
sweep/current-provider dates, including 36 year differences; these are research
leads, not 816 proven errors or authorized replacements. Four same-PI/same-DOI
collision groups also require edition/title reconciliation. Original sources and
the frozen failed sample are retained. `labpage-acceptance.json` explicitly holds
the new paper batch; Stage 7 is not certified. Paper links remain visible in the
broader inventory with provisional and conflict labels.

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

Integration task `TUWIEN-INTEGRATE-1213` is separately claimed for the audited
source adoption. The prior `agent/tuwien-s3` source files and committed proposal
inputs are preserved. Canonical activation follows the required full tests and
landing lock; the paper hold remains in force throughout integration.
