# Original forty schools through stage five

The canonical audit after delivery commit `fee24fa24` confirms **25/40 pass every
gate 0–5**, with all forty input guards stable. Harvard and WashU are the two
new completions. All forty pass gates 0–4. No gate or threshold was waived.

`status.json` and `status.csv` contain the canonical results. Suggestions from
the original identity audit are counted only for PIs still missing an anchor;
they are not accepted identities or completed gates.

## Remaining fifteen schools

These are stage-five **findings**, which can include multiple findings per PI.
The right column describes private native packages and does not replace the
canonical completion count.

| School | Original findings | Latest private native findings |
| --- | ---: | ---: |
| Michigan | 168 | 145 |
| NTU | 60 | 37, diagnostic only: original input guard failed |
| SJTU | 137 | 10 |
| PKU | 82 | 82 |
| WHU | 69 | 69 |
| ZJU | 3 | 3 |
| UMD | 118 | 6 |
| HIT | 1,461 | 1,219 |
| NYU | 22 | 20 |
| NUS | 11 | **0, all gates 0–5 pass; promotion pending** |
| SEU | 115 | 114, diagnostic only: original input guard failed |
| KAIST | 209 | 209 |
| UESTC | 85 | 85 |
| UCSD | 70 | 23, diagnostic only: original input guard failed |
| Northeastern | 16 | 10 |

The NTU, UCSD and SEU guards detected the reviewed identity-file landing while
their builds used frozen private inputs. Their original failed receipts are
retained. These candidates have not been promoted or relabeled as successful
producer jobs. Final integration requires matching inputs and verification.

SJTU's first native attempt timed out at 55 minutes. Retry `32720868`, with
48 GiB, completed in 54:10; a separate post-run receipt confirms unchanged
canonical inputs. Its remaining findings include an independent identity audit.

## Latest verified repairs

Native array `32721492`, pinned to `0072b5d1a`, completed both private builds
with unchanged canonical inputs. HIT has 1,219 findings; NUS has two. These
are private candidate measurements. The 25/40 canonical count is unchanged.

The next HIT source batch adds 101 author clusters for 92 distinct PIs, each
reviewed against at least two distinct original faculty-owned publication
citations. Eight candidate clusters remain held for mixed full names or
possibly duplicate publication editions. Accepted decisions and held cases
are retained separately.

Independent reviewers were authorized by the owner. Northeastern initially
failed its 15-row identity audit on three disproved source-only holds. The
three official publication lists were repaired; a new fixed draw independently
passes 15/15, covering 36 owned titles. The original failure receipt remains.
SJTU initially failed 8/50 identity rows. Reading literal numbered HTML line
breaks identified a ninth failure; the original and corrected failure receipts
are retained. All 117 class rows were reworked, yielding 17 source-backed DBLP
bindings. The new fixed 50-of-100 draw awaits a fresh independent reviewer. These failures were not waived.

SJTU Bo Peng now has a source-stated bilingual self-name and seven exact owned
citations selecting one DBLP person, with all same-name competitors checked.
No ORCID is inherited. Two historical NUS Goh faculty observations use authored
event bodies, supported by original institutional membership evidence;
administrative roles and current dynamic contact cards are not dated faculty
intervals. Native batch `32721574` confirms NUS has one remaining finding (Poo), while
Northeastern has ten: the identity review passes, and Gupta’s remaining
zero yield is an appointment-year issue. Four source-owned 2019 Gupta
citations and three further DBLP bindings are committed for another replay.

NUS native `32721623`, pinned to `ec17e6807`, passes every gate 0–5 with
canonical inputs unchanged. It adds only the actual 2016 and 2017 Poo faculty
roster calendar-year proofs. A requested 2018 archive URL redirected to 2017;
the requested date was not used. No hire date or interval was inferred. The
frozen seven-file promotion plan is prepared; canonical NUS promotion and
the canonical completion count remain pending integration.

The independent ZJU identity audit reviewed its fixed 50-row sample and all
81 owned-work citations. Two obsolete zero-yield holds were repaired with
original reasons preserved. The same draw retains both failed verdicts as
fixed, passing the existing two-failure limit; no redraw or waiver was used.

## Scientific repairs and limits

- The official retained DBLP dump was re-extracted for the seventeen original
  failures. Missing local bibliography records caused many apparent empty labs.
- Thirty-seven reviewed school-author bindings across NTU, NYU, Northeastern,
  UCSD and SEU have three distinct retained titles with strict-name own-school
  bylines. Two ambiguous NTU candidates remain held.
- The next HIT batch covers 53 distinct faculty identities: 52 reviewed OpenAlex
  clusters, six literal DBLP self-links and two directly declared ORCIDs, with
  overlap between routes. The exact-publication route requires at least two
  distinct titles per cluster; repeated editions count once. Another 38 ordinary
  decisions have no competing full-name author and three distinct retained
  titles, checked against the original faculty unit/research context.
- Twelve literal HIT professor/associate-professor intervals and four explicit
  NUS faculty intervals preserve the sources' year/month/day precision. Generic
  join dates, researcher-only histories and student dates were not expanded into
  professor appointments. UMD's existing Rama Chellappa source name was restored
  as an alias of the already reviewed Ramalingam Chellappa census person.
- Harvard's Safran and Vegas-Sánchez-Ferrero cases remain individually researched
  chronology limitations: known publications exist, but the evidence does not
  establish a qualifying appointment interval for them. Their identity anchors
  remain available. WashU's Franklin case separately documents retirement in
  2010 and no 2016–2026 records in the identified full DBLP bibliography.

Independent review remains required where the existing stage-five audit rules
apply. New source matches and prospective repairs are preparation until reviewed;
they do not count toward the 25 completed schools.

## Evidence and verification

`promotion/` records exact delivered bytes, original producer provenance and
backup paths for Harvard and WashU. `source-repair-replays/` preserves native
gate results, input seals and output hashes. `sjtu/` preserves the successful
retry and its post-run parity check. `hit-evidence/` includes preparation
artifacts as well as the earlier record-only deduplication diagnostic.

Original source bytes remain under the project scratch tree with their SHA-256
references; source metadata and exact job recipes are retained here. Current
source refusals were respected. No private native candidate or source cache was
substituted for canonical evidence without an explicit guarded delivery.

The first delivered branch passed the full Slurm test suite, repository lint,
all 61 charter checks and the secret scan. Later source repairs require the same
landing checks before integration. Nothing was pushed or released.
