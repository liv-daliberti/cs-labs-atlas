# MBZUAI: repair of the failed paper population

The original independent paper20 audit failed with 8.5 weighted errors. Its
sample, source findings, failed decision and 4,406-row native population remain
frozen. Rebuilding that population does not grant a new accuracy acceptance.
The repaired package remains held until a fresh independent paper review.

## Source classes

The complete exact-DOI collection contains 2,541 requests: 2,520 HTTP 200
responses and 21 HTTP 404 responses. Every retained original's SHA-256 was
replayed before sealing the receipts. Receipt SHA-256:
`0348a857f4ffa99ab861164f61056ad5b0d012086b47489b7b7400fc5ee57b66`.
Unavailable sources remain unavailable; no absence waiver follows from a 404.

There are 1,948 exact publisher date reviews, including 1,211 date or precision
changes. Year-only and month-only statements retain their actual precision.
The new replay route requires the exact DOI, title, complete ordered byline,
retained source bytes and immutable source-work fingerprint. It permits only
same-year article/proceedings precision corrections. It cannot resolve a year
change, retype a work, override appointment evidence or replace the existing
earlier-original rule for chapter reprints. Creation, registration and
acceptance dates supply no publication authority.

The original preprint population has 227 PI-paper claims with possible
published counterparts in owned bibliographies. Every candidate receives an
explicit outcome from owned-DOI reconciliation: 17 request a separately
eligible publisher DOI; 205 cannot be bound by that route; five need
byline/edition reconciliation. Two failed-sample editions unresolved by that
route have complete separately retained printed-source records:
Hanan Aldarmaki's Interspeech paper retains publication year 2026, and Karthik
Nandakumar's TMLR paper retains the printed month 2025-08. The original
preprints survive as aliases when their complete published targets qualify.
Printed marker proofs establish only the named PI's affiliation, never a
complete coauthor map. No OpenAlex identifier or journal DOI is invented.

A separate worker review read all 107 originals in the combined-affiliation
source class. Of 129 PI-paper claims, 77 have own-school support and 52 remain
unresolved. This review is explicitly not independent. The NADI 2025 header
credits Muhammad Abdul-Mageed only to UBC, while the MBZUAI marker belongs to
other authors; his school claim is held across DOI aliases. Source examples
also support withholding unreviewed combined coauthor school maps. Unknown
flags remain unknown rather than being asserted false.

The final reviewed claim input contains 882 holds, 19 requested edition merges
and one specific derived-flag hold. A requested merge only selects a complete
target that passes the ordinary native rules; a missing target stays held.
These categories overlap source findings and must not be summed as a count
of unique excluded papers.

## Conservation and reproduction

`repair_sources.slurm` retains the exact-DOI originals, and
`repair_affiliations.slurm` retains primary author headers.
`repair_trial.slurm` seals the full collection and rebuilds from reviewed
inputs in a separate private root. Diagnostic pilot populations are never
eligible for adoption. `verify_repair.py` conserves every original PI identity,
student and canonical paper row, accounts for every removed failed-population
claim, and requires every known failed sample case to be corrected or held.
New native student corroborations remain pending their separate Stage 6 review.

`retain_repaired_inputs.py` copies only verified reviewed inputs to the branch.
It preserves the original failed acceptance input byte for byte and records
the rebuilt population's hold separately. After the full landing test gate,
`canonical_r2.slurm` backs up canonical data, conserves original capture keys,
installs retained raw metadata and rebuilds through the native pipeline.
Canonical PI, student and paper files must exactly match the verified private
outputs. Scientific output files are never copied from the private root.

The bibliography export preserves every original lab and every discovered
predecessor citation. A withheld school claim remains a citation lead with an
explicit source label, without an admitted native identifier. Citation counts
include retained metadata variants and do not certify an exhaustive lifetime
bibliography or MBZUAI affiliation.

Raw originals and immutable per-job plans are retained under
`scratch/mbzuai-papers-20261214/report/repair-r2`. The original failed paper
population is `original-native-rows.jsonl.gz`; the final source receipt is
`publisher-receipts-final.json`. Final private and canonical verification
receipts record the actual emitted population, schemas and gates.
