# CISPA: all-lab paper recovery, Stages 3 and 4

[Browse every original lab record](bibliography/all-labs.md), download the
[source bibliography](bibliography/faculty-bibliography.csv), or inspect the
[provisional native links](bibliography/native-lab-papers.csv).

The source inventory covers all 82 original records, representing **81 unique
PIs**. The two Cristina Garbacea records share the exact official profile;
their original names and separate bibliography links remain visible. The
export contains **9,759 citation records** for 2016–2026. This is a recovered
source inventory, not a claim that every publication in existence was found.
Metadata variants remain visible and flagged.

The coherent private package has **2,180 provisional PI–paper links** to
**1,862 distinct works**, covering **58 PIs**. A global author bibliography
does not establish CISPA affiliation. The other 23 PIs have source citations
but no admitted native school paper links; no `no_papers` claim was invented
to clear Stage 5. Later author-query records are retained outside the frozen
school package and are explicitly labeled as bibliography candidates.

## Source and review boundaries

- All 81 identities were independently checked against original sources:
  82 selected DBLP profiles and 58 auxiliary ORCIDs, with zero identity
  failures. Normalized title excerpts are labeled as nonverbatim; literal
  visible text and literal links have separate quote kinds.
- Home departments cover all 81 PIs. The fresh independent 50-row source
  audit passed 50/50, seed `2026121481`, sample hash `13c08a2a1d301309`.
- The website register covers all 81 PIs: 51 captured websites and 30 scoped
  reasons, including 20 access-policy outcomes. Original bytes, URL bindings
  and owner names were rechecked for every selected website. An actual
  shared-host refusal is distinguished from an unperformed target request;
  a robots refusal is distinguished from a candidate-page response.
- Seven explicit appointment records and four separate predecessor-year
  witnesses were independently replayed against 14 original documents and
  42 literal quotations. No interval was inferred between isolated faculty
  observations. Postdoctoral employment was not promoted to faculty service.
- The native identity-hold audit population is zero: all positive identities
  have source bindings. Its empty draw does not replace the separate full
  81-person identity review.

## Reproduction

Run the committed recipes through `atlas submit --from-worktree`, after
`--test-only`. All school paths use `atlas_paths`. Each Slurm job takes a
commit snapshot and uses explicit resources. Raw captures and API responses
remain outside Git under
`scratch/cispa-papers-20261214` and the three independent CISPA review roots.

`collect.slurm` inventories the frozen DBLP dump and school sweep without
claiming author identities. The binding helpers require exact owned links,
school-qualified profiles or independently checked publication concordance.
`private.slurm` creates a detached private overlay. `trial.slurm` installs
manifest-pinned inputs, rebuilds census/homes/native papers and verifies all
selected website originals and native schemas. Set `CISPA_REUSE_DBLP_IDS=1`
and `CISPA_FETCH_AUTHOR_WORKS=0` to replay retained metadata without repeating
provider queries. The full recovery used job `32882791`; the corrected
coherent verification used job `32883704` and checked 16 native files with
zero schema violations. Sixteen optional files from other stages were absent.

`freeze_audits.py` preserves the exact final populations, seeded draws and
input hashes. Independent reviewers record their verdicts in separate
private copies. `export_bibliography.py` creates the linked Markdown and CSV
inventory, preserving the original frame and marking native links provisional.

After the required full test gate and landing, `canonical.slurm` backs up
canonical data, adopts the reviewed private raw stores and rebuilds the
canonical package. Existing capture rows must be conserved. It verifies all
51 website originals again, records the actual Stage 2/3/4 gates and writes
`canonical-final-summary.json` and `canonical-final-schema.json` to the run's
report directory. Canonical activation is task `CISPA-INTEGRATE-1214`.

Stage 5's 23 zero-yield findings and native paper-batch acceptance are separate
from the requested Stages 3 and 4. Student collection and release approval are
outside this recovery.
