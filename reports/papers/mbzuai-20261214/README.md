# MBZUAI: all 109 lab bibliographies, through Stage 4

[Browse every lab](bibliography/all-labs.md), download the
[source citation CSV](bibliography/faculty-bibliography.csv), or inspect the
[held native links](bibliography/native-lab-papers.csv).

The export contains **26,601 citation records across all 109 original PI labs**
for 2016–2026. It preserves author bibliographies across institutions and
metadata variants; neither school affiliation nor exhaustive lifetime
publication coverage follows from a bibliography entry.

The repaired native package has **3,543 PI–paper links to 2,895 distinct papers
across 97 labs**, compared with zero canonical papers before recovery. All 109
PIs have nonempty source bibliographies. The remaining 12 have open Stage 5
yield findings; no no-papers waiver was introduced.

Final private job **32921801** completed successfully: **Stages 0–4 each pass
with zero open findings**, all 109 PI identities and original canonical rows
are conserved, and 16 emitted schemas have zero violations. Its exact paper
population is recorded in [the verification receipt](VERIFICATION.md).

The [original independent paper20 audit](independent-review/paper-round1.md)
failed with 8.5 weighted errors. Its sample, failed decision and original
4,406-row population remain frozen. The [whole-class repair](REPAIR.md)
sealed 2,541 DOI responses, replayed 1,948 publisher date records, and reviewed
published-edition and combined-affiliation classes. Every concrete failure
in the original sample is now corrected or held. **The rebuilt population
still awaits a fresh independent accuracy review**: this worker verification
cannot grant acceptance. The original acceptance input remains unchanged;
every native bibliography entry retains its hold label. Stage 7 and release
are not complete. Forty new native student corroborations await Stage 6 review.

## Identity and source review

The [independent identity review](independent-review/identity109-review.json)
passed all 109 identities: 101 people bound to 104 DBLP profiles, six exact
ORCID identities without a global DBLP binding, and two identities supported
only by individually owned publication credits. All 68 inherited ORCIDs were
explicitly reviewed. Eight mixed or wrong global DBLP containers remain
blocked; their genuine individually evidenced papers do not justify expanding
the whole container. The 13 per-work credits passed individual source,
citation and byline checks. No `no_identity` or `no_papers` assertion was made
to clear a yield finding.

The [standard native identity audit](independent-review/identity-native2-review.json)
passed both per-work identities, including all eight plus five underlying
credits. Seed `mbzuai-identity-20261214-r1`, sample hash `424b699a3975f160`.
This actual two-row population is separate from the full positive-identity
review.

Alexandre Tsybakov's exact ORCID query returned no works. Every one of the
five selected citations in his retained official profile was checked: only
the 2020 NeurIPS paper falls in the study window; the others date to 1999,
2007 and 2009. The [owned bibliography supplement](owned-bibliography-supplement.json)
links that individual work without granting its global DBLP container or
school affiliation. The source does not provide a full lifetime bibliography.
The [exact serialized supplement](independent-review/alexandre-owned-citations-review.json)
and all four out-of-window exclusions were independently approved.

The [20 professor-role records](independent-review/dates20-review.json) retain
literal starts and source date precision. Adjunct, affiliated, visiting,
future, research, administrative and postdoctoral facts remain distinct.
An [additional qualified research-role review](independent-review/research-roles-review.json)
supports Haonan Li's team-leading Senior Research Scientist role from June
2025, conservatively current through November 2026. The June handover day
remains unresolved and his earlier postdoctoral role supplies no PI continuity.
Guangyi Chen has a 2026 observation only, with research rank preserved and no
inferred historical start.

Home-department sources were independently replayed for all 109 PIs. The
[retained audit receipt](independent-review/homes-retained-review.json)
preserves the actual original 50-row sample: 49 passes and one historical
failure whose department correction is verified. An unchanged population is
not redrawn to erase that failure.

The whole website class was checked against original bytes, URL bindings,
actual own headings and named rosters. Archived pages are classified by
their underlying site, with the archive carrier retained. Actual robots
permission failures, a login wall, a parked archive and a current other-school
page have bounded descriptions; none is converted into unproven website or
archive absence. A corrupt historical cache copy is quarantined in the
retained source history; the correct original of the same captured page is
independently hash-verified.

Tim Baldwin's selected standalone CV is replaced by the actual reciprocal
homepage and its own staff/student roster. BioMedIA's captured public module
and actual Firefox-rendered public UI name Mohammad Yaqub as group lead and
MBZUAI Associate Professor. Original HTTP shells, first-party resources and
derived DOM/text have distinct hashes. The explicit source review never
labels rendered text as original HTTP bytes.

The final [independent website sample](independent-review/websites-round1.json)
passed **50/50**, seed `mbzuai-websites-20261214-r1`, sample hash
`cc73874ce02675af`; the [whole final batch](independent-review/website-batch-review.json)
passed **109/109**. The selected sites are 30 lab sites and 48 PI homepages,
with 31 scoped reasons including four access outcomes. Tim, Yaqub and
Chaoyang's special source bridges were explicitly checked even though they
were outside the random sample. The [earlier whole-batch preflight](independent-review/website-batch-preflight.json)
retains its actual two failures: older archive-URL review tuples restored the
wrapper URLs and classifications. Both current review tuples and selected
URLs now use the original sites, preserving the exact archive carriers.

## Reproduction and boundaries

Use the committed Slurm recipes through `atlas submit --from-worktree`, after
`--test-only`. Every job runs a commit snapshot with explicit resources.
Raw originals, source caches and API responses remain outside Git under
`scratch/mbzuai-papers-20261214` and the three independent MBZUAI review roots.

`collect.slurm` inventories the frozen DBLP dump and school sweep without
granting identities. Binding helpers serialize separately reviewed identity
evidence. `private.slurm` creates a detached overlay. `rendered.slurm` authors
the source-qualified website batch. The dependent `trial.slurm` freezes those
exact site inputs, installs manifest-pinned identities and publication credits,
and rebuilds census, homes and native papers. Its DBLP index is compiled from
reviewed bindings rather than reselecting a profile by name. Author queries
are bounded and resumable; post-snapshot records are retained separately as
bibliography candidates and cannot silently enter the frozen school package.
All 77 author-query batches completed in 210 calls: 18,769 pre-snapshot raw
records were retained, with 932 later records held separately. These raw
record counts include non-paper metadata; the citation export filters genres.

`measure_trial.py` rechecks every selected website original, the separate
BioMedIA resource/render graph, identifier containment, original paper and
student conservation, native schemas and actual gates. `freeze_audits.py`
preserves the real final website and identity populations for independent
review. The native identity audit contains the two per-work identities; it
does not replace the separate full positive-identity review.
Job `32900638` completed the native rebuild, then its post-build source
verifier stopped on the literal family-name-first spelling "Song Chaoyang".
The [independent source bridge](independent-review/chaoyang-name-order-review.json)
confirms that exact name and the exact reviewed own ORCID. Corrected job
`32901006` passed all selected-source checks and 16 native schemas with zero
violations; 16 optional other-stage files were absent. No paper rows changed
to resolve that verifier issue. `check.slurm` requires actual Stage 2/3/4
pass/zero findings and compares the complete paper population with the
independent paper freeze before the canonical rebuild repeats that comparison.
Predecessor private check `32901507` passed Stage 2, Stage 3 and Stage 4 with zero
open findings, preserved the complete independently frozen paper population
`24c01991492036547be9b1fdaaf255ec84f7732d86394e6185d4c8d6bfcdf344`,
and exported all 109 nonempty lab bibliographies with the native hold labels.

`export_bibliography.py` produces linked Markdown and CSV inventories from
source-bound bibliographies, individual credits and provisional native rows.
After landing and the full test gate, `canonical_r2.slurm` backs up canonical
data, conserves original capture keys, installs the exact verified source
metadata and rebuilds through the native pipeline. Canonical PI, student and
paper files must match the verified private package exactly. Its actual result
is retained in `report/repair-r2/canonical-verification.json`; a source
bibliography is never a Stage 7 accuracy or release claim.
