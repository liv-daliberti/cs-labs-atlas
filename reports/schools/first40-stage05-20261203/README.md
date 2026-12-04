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
| HIT | 1,461 | 1,348 |
| NYU | 22 | 20 |
| NUS | 11 | 3 |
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
