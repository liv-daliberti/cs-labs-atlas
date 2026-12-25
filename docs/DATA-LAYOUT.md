# Data layout: raw, reviewed, derived (ROADMAP item 10)

**Status: phase A (design; nothing has moved), 2026-10-31.** The table below is `tools/atlas_paths.py` `DATA_FILES`;
`tests/test_schemas.py` checks that every entry is listed here. The move itself (phase B) is a dry-run tool and an owner
decision; it has not been run.

## The rules

| kind | what | who writes it | in git |
|---|---|---|---|
| `raw` | captures and bulk pulls: the OpenAlex sweep, pi-works, page captures, DBLP pulls, listing captures | the collectors and capture tools, once per capture; never rewritten (a re-capture adds rows, never edits them) | no (too large; the releases carry hashes) |
| `reviewed` | human or agent decisions with their evidence: overrides, corrections, researched evidence, review files | review tools and hand edits, through commits | yes (the `.gitignore` whitelist) |
| `derived` | what the build makes: packages, copies, ledger, audits, diagnoses, the census built from listings | only the build (`hierarchy/rebuild.sh` and the stage tools that build) | no; rebuilt, never hand-edited |
| `work` | tool state that can be rebuilt from raw + reviewed: recovery databases, recovered rows, `tmp/` | the tool that owns it | no |
| `logs`, `reports` | run logs; generated Markdown reports (`*-AUDIT.md`, `STAGE-*.md` are reviewed reports and stay tracked) | the runs | reports: tracked when reviewed |

## The target layout

```
hierarchy/
  <school>/
    raw/        openalex-sweep.sqlite, pi-works.sqlite, *-captures.sqlite, dblp_pubs.json.gz, school-captures.sqlite
    reviewed/   gap-evidence.json, dated-evidence.json, few-students-evidence.json, relation-evidence.json, labpage-additions.json, ...,
                census-additions.json, faculty-periods.json   (from census/ and periods/)
    derived/    pis.json, students.json, lab_papers.jsonl.gz, student_papers.jsonl.gz, report.json, copies.json,
                unavailable*.json*, link-diagnosis.json, sweep-check.json, census-faculty*.json, collection.json.gz
    work/       *-recover.sqlite, *-recovered.jsonl.gz, labpage-pubs.jsonl.gz, tmp/
    reports/    STAGE-*.md, REQUESTS-FOR-BUILDER.md
  raw/         dblp-dump-persons.json.gz, dblp-dump-pages.json.gz
  reviewed/    census-overrides.json, student-corrections.json, student-identity-review.json, student-name-candidates.json, home-departments.json,
               chain-reasons.json, zero-paper-review.json, cs-venues.json, nicknames/
  derived/     chain-audit.json, student-audit.json, EVIDENCE-CHECK.json, BUILD-REGRESSION.json, VALIDATION.json,
               zero-paper-labs.json, ids/
  logs/        every *.log (today scattered over hierarchy/ and hierarchy/<school>/tmp/)
  reports/     CHAIN-AUDIT.md, EVIDENCE-CHECK.md, BUILD-REGRESSION.md, SCHOOL-PROFILES.md, LABPAGE-AUDIT.md
listings/<school>/raw/captures.sqlite, listings/<school>/derived/{rows,listings,coverage,...}.json
```

`census/` and `periods/` are absorbed into the schools' `reviewed/` and `derived/`; `captures/<school>.sqlite` becomes the
school's `raw/school-captures.sqlite`. The stores (`stores/<school>/`) and the releases keep their own layout.

## Third placement: per-school directories (prepared 2026-11-26, not in force)

`CS_ATLAS_DATA_LAYOUT=school` places every per-school file under `<ROOT>/schools/<school>/{raw,derived,work,reports,tmp,listings,store,checks,ai}` and
`reviewed/` as a link to `code/hierarchy/<school>/reviewed`. The default is still `split`. Plan and cutover: `docs/relocation/SCHOOL-LAYOUT-PLAN.md`.

**Where per-school data lives, and how code finds it (2026-11-26).** Code never joins these paths by hand; `tests/test_route_school_paths.py` fails on a new
`hierarchy/<school>/...`, `stores/<school>`, `fulltext-push/checks` or `listings/<school>` in live code (a line that must name one carries `route-ok` and a reason).

| what | helper | split (today) | school placement |
|---|---|---|---|
| a named data file | `data(name, school)`, `data_w(...)` | `hierarchy/<school>/{raw,reviewed,derived,...}/<name>` | `schools/<school>/{raw,derived,...}/<name>`; reviewed through the link |
| a school's directory of one kind (listing, globbing, a whole dir) | `school_part(school, part)`, part = raw, reviewed, derived, work, reports, tmp, listings-raw, listings-derived | `hierarchy/<school>/<part>`, `listings/<school>/raw` | `schools/<school>/<part>`, `schools/<school>/listings/raw` |
| the full-text store | `store(school)` | `stores/<school>` | `schools/<school>/store` |
| the ledger's checks | `checks_db(school)` | `fulltext-push/checks/<school>.sqlite` | `schools/<school>/checks/<school>.sqlite` |
| embeddings of one model | `ai_dir(school, model)` | `<EMBEDDINGS>/<model>/<school>` | `schools/<school>/ai/embeddings/<model>` |
| a tracked decision file in a checkout (a worktree's branch copy) | `reviewed_path(name, school, code)`, `reviewed_rel(school, name)` for git-relative text | `<code>/hierarchy/<school>/reviewed/<name>` | the same (reviewed stays in git) |
| a record's or message's path text | `rel_label(path)` | `hierarchy/<school>/...` | `schools/<school>/...` |
| shell and Slurm | `cs_atlas_school_dir <school> <part> [code]`, `cs_atlas_store <school>`, `cs_atlas_checks <school>` (paths.sh) | follow `CS_ATLAS_DATA_LAYOUT` (default written by `atlas_paths.py --sh`) | |

`work/` also receives the untracked leftovers of `hierarchy/<school>/` at the move (owner decision 4: `cs-related-tools`, `openalex-sweep.sqlite`, `pi-works.sqlite`, ...).
The generated `derived/report.md` of 13 schools and EPFL's raw `wyart-publications` capture are no longer tracked (owner decision 2), so `derived/` and `raw/` move whole;
`data('census-report.md', school)` resolves to `derived/report.md` in both placements. An overlay code root (`tools/overlay_root.py`) in the school placement carries its own
`school-data/<school>/` that `atlas_paths.schools_base()` finds through `.overlay.json`.

**Second pass (not yet routed; held by live sessions):** `fulltext-push/` (collectors, ledgers, slurm and chain scripts), `ai-writing/` (embeddings, studies) and the
lab-page kits `hierarchy/labpage-tools-*`. Until they are routed, the school placement works for them only through compatibility links
(`relocate_schools.py --apply --compat-links`); `tests/test_route_school_paths.py` lets them lose hits but not gain any. The charters' unread `[store] path` lines are stale after the move.

## How the code finds a file

- `atlas_paths.data(name, school=None, root=None, layout=None)` gives a data file's path from `DATA_FILES`. `DATA_LAYOUT`
  (`CS_ATLAS_DATA_LAYOUT`) is `flat` today: every path is the old one. After the move it becomes `split`, and the code does
  not change. This is the same pattern as `LAYOUT_DEFAULT` for the project move. `root` points a trial build or a test at a
  copy; without it each top directory follows its slot (`HIERARCHY`, `CENSUS`, `LISTINGS`, `PERIODS`, `CAPTURES`).
- New slots: `RATE_STAMPS` (`<ROOT>/cache/rate-stamps`) and `LOCKS` (`/tmp/cs-atlas-locks`, below). No new top-level
  slot is needed for the kinds; they are directories inside `HIERARCHY` and `LISTINGS`.
- Routed so far (phase A): the builder (`tools/pihier/`), `tools/provenance.py`, `tools/validate.py`, the nickname tables.
  The equivalence run proves no output change. Still joining paths directly: 192 places in 37 files (below). They are routed the same way,
  one tool at a time, each with a stage-level equivalence check, before the move. Not ours to change: `tools/labpage_audit.py` and
  `hierarchy/labpage-tools-*` (the lab-page agent), `fulltext-push/**` (the downloads agent); their paths are mapped here.

## Locks and rate stamps (decided 2026-10-31)

- **Rate stamps are shared**, in `RATE_STAMPS` on project storage: one stamp file per host, flock'd. The NFS mount has
  `local_lock=none` (NFSv3 with NLM), so a flock is seen by every node, and the I/O is one tiny file per request. The
  Wayback throttle (`listings/scripts/wb.py`, `tools/school_web.py`) and `tools/mpcap.py`'s per-host spacing use it, so
  Slurm jobs on different nodes keep one request rate per host. Before this they were node-local and did not coordinate.
- **Node-local `LOCKS`** (`/tmp/cs-atlas-locks`) is for true mutexes inside one host. Nothing uses it today.
- The lab-page agent's `lpcap` still uses its own directory (`labpage_audit.py` sets `$TMPDIR/lp-ratelimit` for `lpcap`
  and `mpcap`). Pointing it at `RATE_STAMPS/hosts` would make all three share one stamp per host. That is for the lab-page agent.

## Every file in the table: today and after the move

Tracked: tracked files / files on disk today, across the schools. Size: the largest class in the inventory.

| name | kind | today | after the move | tracked | size |
|---|---|---|---|---|---|
| `pis.json` | derived | `hierarchy/{school}/pis.json` | `hierarchy/{school}/derived/pis.json` | 0/7 | <100MB |
| `students.json` | derived | `hierarchy/{school}/students.json` | `hierarchy/{school}/derived/students.json` | 0/7 | <100MB |
| `lab_papers.jsonl.gz` | derived | `hierarchy/{school}/lab_papers.jsonl.gz` | `hierarchy/{school}/derived/lab_papers.jsonl.gz` | 0/7 | <100MB |
| `student_papers.jsonl.gz` | derived | `hierarchy/{school}/student_papers.jsonl.gz` | `hierarchy/{school}/derived/student_papers.jsonl.gz` | 0/7 | <100MB |
| `report.json` | derived | `hierarchy/{school}/report.json` | `hierarchy/{school}/derived/report.json` | 0/7 | <1MB |
| `copies.json` | derived | `hierarchy/{school}/copies.json` | `hierarchy/{school}/derived/copies.json` | 0/6 | <100MB |
| `unavailable.jsonl.gz` | derived | `hierarchy/{school}/unavailable.jsonl.gz` | `hierarchy/{school}/derived/unavailable.jsonl.gz` | 0/6 | <100MB |
| `unavailable-summary.json` | derived | `hierarchy/{school}/unavailable-summary.json` | `hierarchy/{school}/derived/unavailable-summary.json` | 0/6 | <1MB |
| `link-diagnosis.json` | derived | `hierarchy/{school}/link-diagnosis.json` | `hierarchy/{school}/derived/link-diagnosis.json` | 0/6 | <100MB |
| `listed-not-in-census.json` | derived | `hierarchy/{school}/listed-not-in-census.json` | `hierarchy/{school}/derived/listed-not-in-census.json` | 0/7 | <100MB |
| `sweep-check.json` | derived | `hierarchy/{school}/sweep-check.json` | `hierarchy/{school}/derived/sweep-check.json` | 0/7 | <1MB |
| `cs-related-candidates.json` | derived | `hierarchy/{school}/cs-related-candidates.json` | `hierarchy/{school}/derived/cs-related-candidates.json` | 0/7 | <100MB |
| `oa-author-stats.json.gz` | derived | `hierarchy/{school}/oa-author-stats.json.gz` | `hierarchy/{school}/derived/oa-author-stats.json.gz` | 0/1 | <100MB |
| `collection.json.gz` | derived | `hierarchy/{school}/collection.json.gz` | `hierarchy/{school}/derived/collection.json.gz` | 0/3 | <1MB |
| `census-faculty.json` | derived | `census/{school}-faculty.json` | `hierarchy/{school}/derived/census-faculty.json` | 0/7 | <100MB |
| `census-faculty-hierarchy.json` | derived | `census/{school}-faculty-hierarchy.json` | `hierarchy/{school}/derived/census-faculty-hierarchy.json` | 0/1 | <1MB |
| `listings.json` | derived | `listings/{school}/listings.json` | `listings/{school}/derived/listings.json` | 0/7 | <100MB |
| `openalex-sweep.sqlite` | raw | `hierarchy/{school}/openalex-sweep.sqlite` | `hierarchy/{school}/raw/openalex-sweep.sqlite` | 0/7 | >=100MB |
| `pi-works.sqlite` | raw | `hierarchy/{school}/pi-works.sqlite` | `hierarchy/{school}/raw/pi-works.sqlite` | 0/7 | >=100MB |
| `dblp_pubs.json.gz` | raw | `hierarchy/{school}/raw/dblp_pubs.json.gz` | `hierarchy/{school}/raw/dblp_pubs.json.gz` | 0/1 | <1MB |
| `relation-captures.sqlite` | raw | `hierarchy/{school}/relation-captures.sqlite` | `hierarchy/{school}/raw/relation-captures.sqlite` | 0/3 | >=100MB |
| `pubs-pages.sqlite` | raw | `hierarchy/{school}/pubs-pages.sqlite` | `hierarchy/{school}/raw/pubs-pages.sqlite` | 0/1 | <100MB |
| `gap-captures.sqlite` | raw | `hierarchy/{school}/gap-captures.sqlite` | `hierarchy/{school}/raw/gap-captures.sqlite` | 0/5 | <100MB |
| `few-students-captures.sqlite` | raw | `hierarchy/{school}/few-students-captures.sqlite` | `hierarchy/{school}/raw/few-students-captures.sqlite` | 0/5 | <100MB |
| `thesis-captures.sqlite` | raw | `hierarchy/{school}/thesis-captures.sqlite` | `hierarchy/{school}/raw/thesis-captures.sqlite` | 0/6 | >=100MB |
| `cs-related-captures.sqlite` | raw | `hierarchy/{school}/cs-related-captures.sqlite` | `hierarchy/{school}/raw/cs-related-captures.sqlite` | 0/5 | >=100MB |
| `labpage-captures.sqlite` | raw | `hierarchy/{school}/labpage-captures.sqlite` | `hierarchy/{school}/raw/labpage-captures.sqlite` | 0/6 | >=100MB |
| `labpage-audit-captures.sqlite` | raw | `hierarchy/{school}/labpage-audit-captures.sqlite` | `hierarchy/{school}/raw/labpage-audit-captures.sqlite` | 0/7 | >=100MB |
| `school-captures.sqlite` | raw | `captures/{school}.sqlite` | `hierarchy/{school}/raw/school-captures.sqlite` | 0/4 | >=100MB |
| `listings-captures.sqlite` | raw | `listings/{school}/captures.sqlite` | `listings/{school}/raw/captures.sqlite` | 0/6 | >=100MB |
| `release-corrections.json` | reviewed | `hierarchy/{school}/release-corrections.json` | `hierarchy/{school}/reviewed/release-corrections.json` | 5/5 | <10MB |
| `gap-evidence.json` | reviewed | `hierarchy/{school}/gap-evidence.json` | `hierarchy/{school}/reviewed/gap-evidence.json` | 5/5 | <100MB |
| `dated-evidence.json` | reviewed | `hierarchy/{school}/dated-evidence.json` | `hierarchy/{school}/reviewed/dated-evidence.json` | 5/5 | <100MB |
| `few-students-evidence.json` | reviewed | `hierarchy/{school}/few-students-evidence.json` | `hierarchy/{school}/reviewed/few-students-evidence.json` | 6/6 | <100MB |
| `undated-capture-evidence.json` | reviewed | `hierarchy/{school}/undated-capture-evidence.json` | `hierarchy/{school}/reviewed/undated-capture-evidence.json` | 1/9 | <100MB |
| `surname-adviser-evidence.json` | reviewed | `hierarchy/{school}/surname-adviser-evidence.json` | `hierarchy/{school}/reviewed/surname-adviser-evidence.json` | 1/9 | <100MB |
| `thesis-evidence.json` | reviewed | `hierarchy/{school}/thesis-evidence.json` | `hierarchy/{school}/reviewed/thesis-evidence.json` | 0/6 | <100MB |
| `roster-evidence.json` | reviewed | `hierarchy/{school}/roster-evidence.json` | `hierarchy/{school}/reviewed/roster-evidence.json` | 0/1 | <100MB |
| `group-source-evidence.json` | reviewed | `hierarchy/{school}/group-source-evidence.json` | `hierarchy/{school}/reviewed/group-source-evidence.json` | 0/1 | <100MB |
| `department-directory-evidence.json` | reviewed | `hierarchy/{school}/department-directory-evidence.json` | `hierarchy/{school}/reviewed/department-directory-evidence.json` | 0/1 | <100MB |
| `thesis-held-years-evidence.json` | reviewed | `hierarchy/{school}/thesis-held-years-evidence.json` | `hierarchy/{school}/reviewed/thesis-held-years-evidence.json` | 0/1 | <100MB |
| `labpage-evidence.json` | reviewed | `hierarchy/{school}/labpage-evidence.json` | `hierarchy/{school}/reviewed/labpage-evidence.json` | 0/6 | <100MB |
| `labpage-student-proposals-held.json` | work | `hierarchy/{school}/labpage-student-proposals-held.json` | `hierarchy/{school}/work/labpage-student-proposals-held.json` | 1/1 | <1MB |
| `labpage-acceptance.json` | reviewed | `hierarchy/{school}/labpage-acceptance.json` | `hierarchy/{school}/reviewed/labpage-acceptance.json` | 1/1 | <10KB |
| `native-student-acceptance.json` | work | `hierarchy/{school}/native-student-acceptance.json` | `hierarchy/{school}/work/native-student-acceptance.json` | - | immutable native-membership draws and independent reviews; audit output |
| `student-recall-check.json` | reviewed | `hierarchy/{school}/student-recall-check.json` | `hierarchy/{school}/reviewed/student-recall-check.json` | 1/1 | <100KB |
| `student-recall-captures.sqlite` | work | `hierarchy/{school}/student-recall-captures.sqlite` | `hierarchy/{school}/work/student-recall-captures.sqlite` | 1/1 | <20MB |
| `extra-lab-pages.json` | reviewed | `hierarchy/{school}/extra-lab-pages.json` | `hierarchy/{school}/reviewed/extra-lab-pages.json` | - | <100MB |
| `student-decisions.json` | reviewed | `hierarchy/{school}/student-decisions.json` | `hierarchy/{school}/reviewed/student-decisions.json` | - | <100MB |
| `cv-evidence.json` | reviewed | `hierarchy/{school}/cv-evidence.json` | `hierarchy/{school}/reviewed/cv-evidence.json` | - | <100MB |
| `wikidata-evidence.json` | reviewed | `hierarchy/{school}/wikidata-evidence.json` | `hierarchy/{school}/reviewed/wikidata-evidence.json` | - | <100MB |
| `lab-coverage-reasons.json` | reviewed | `hierarchy/{school}/lab-coverage-reasons.json` | `hierarchy/{school}/reviewed/lab-coverage-reasons.json` | - | <100MB |
| `labpage-additions.json` | reviewed | `hierarchy/{school}/labpage-additions.json` | `hierarchy/{school}/reviewed/labpage-additions.json` | 2/4 | <100MB |
| `publisher-publications.json` | reviewed | `hierarchy/{school}/publisher-publications.json` | `hierarchy/{school}/reviewed/publisher-publications.json` | optional | exact reviewed primary publications; original captures, complete credits and individual school proof |
| `recovery-source-review.json` | reviewed | `hierarchy/{school}/recovery-source-review.json` | `hierarchy/{school}/reviewed/recovery-source-review.json` | optional | source-bound complete publisher recovery projections; original observations retained |
| `relation-evidence.json` | reviewed | `hierarchy/{school}/relation-evidence.json` | `hierarchy/{school}/reviewed/relation-evidence.json` | 3/3 | <100MB |
| `pi-publication-lists.json` | reviewed | `hierarchy/{school}/pi-publication-lists.json` | `hierarchy/{school}/reviewed/pi-publication-lists.json` | 0/2 | <100MB |
| `cs-related-review.json` | reviewed | `hierarchy/{school}/cs-related-review.json` | `hierarchy/{school}/reviewed/cs-related-review.json` | 7/7 | <100MB |
| `missing-pi-review.json` | reviewed | `hierarchy/{school}/missing-pi-review.json` | `hierarchy/{school}/reviewed/missing-pi-review.json` | 7/7 | <1MB |
| `openalex-identity-review.json` | reviewed | `hierarchy/{school}/openalex-identity-review.json` | `hierarchy/{school}/reviewed/openalex-identity-review.json` | 1/1 | <10KB |
| `census-additions.json` | reviewed | `census/{school}-additions.json` | `hierarchy/{school}/reviewed/census-additions.json` | 7/7 | <100MB |
| `paper-claim-review.json` | reviewed | `hierarchy/{school}/paper-claim-review.json` | `hierarchy/{school}/reviewed/paper-claim-review.json` | optional | <5MB |
| `publication-date-review.json` | reviewed | `hierarchy/{school}/publication-date-review.json` | `hierarchy/{school}/reviewed/publication-date-review.json` | optional | <5MB |
| `publication-page-review.json` | reviewed | `hierarchy/{school}/publication-page-review.json` | `hierarchy/{school}/reviewed/publication-page-review.json` | optional | <5MB |
| `student-link-exclusions.json` | reviewed | `hierarchy/{school}/student-link-exclusions.json` | `hierarchy/{school}/reviewed/student-link-exclusions.json` | optional | <5MB |
| `paper-title-review.json` | reviewed | `hierarchy/{school}/paper-title-review.json` | `hierarchy/{school}/reviewed/paper-title-review.json` | optional | <5MB |
| `paper-source-review.json` | reviewed | `hierarchy/{school}/paper-source-review.json` | `hierarchy/{school}/reviewed/paper-source-review.json` | optional | <5MB |
| `recovery-source-review.json` | reviewed | `hierarchy/{school}/recovery-source-review.json` | `hierarchy/{school}/reviewed/recovery-source-review.json` | optional | source-bound complete publisher recovery projections; original observations retained |
| `member-paper-review.json` | reviewed | `hierarchy/{school}/member-paper-review.json` | `hierarchy/{school}/reviewed/member-paper-review.json` | optional | <5MB |
| `student-authorship-review.json` | reviewed | `hierarchy/{school}/student-authorship-review.json` | `hierarchy/{school}/reviewed/student-authorship-review.json` | optional | <5MB |
| `faculty-periods.json` | reviewed | `periods/{school}-faculty-periods.json` | `hierarchy/{school}/reviewed/faculty-periods.json` | 5/5 | <1MB |
| `dblp-recovered.jsonl.gz` | work | `hierarchy/{school}/dblp-recovered.jsonl.gz` | `hierarchy/{school}/work/dblp-recovered.jsonl.gz` | 0/7 | <1MB |
| `labpage-recovered.jsonl.gz` | work | `hierarchy/{school}/labpage-recovered.jsonl.gz` | `hierarchy/{school}/work/labpage-recovered.jsonl.gz` | 0/3 | <1MB |
| `labpage-pubs.jsonl.gz` | work | `hierarchy/{school}/labpage-pubs.jsonl.gz` | `hierarchy/{school}/work/labpage-pubs.jsonl.gz` | 0/6 | <100MB |
| `dblp-recover.sqlite` | work | `hierarchy/{school}/dblp-recover.sqlite` | `hierarchy/{school}/work/dblp-recover.sqlite` | 0/7 | <100MB |
| `labpage-recover.sqlite` | work | `hierarchy/{school}/labpage-recover.sqlite` | `hierarchy/{school}/work/labpage-recover.sqlite` | 0/5 | <100MB |
| `census-overrides.json` | reviewed | `hierarchy/census-overrides.json` | `hierarchy/reviewed/census-overrides.json` | 1/1 | <100MB |
| `census-overrides-school.json` | reviewed | `hierarchy/{school}/census-overrides-school.json` | `hierarchy/{school}/reviewed/census-overrides-school.json` | - | <100MB |
| `home-department-decisions-school.json` | reviewed | `hierarchy/{school}/home-department-decisions.json` | `hierarchy/{school}/reviewed/home-department-decisions.json` | - | <100MB |
| `identity-bindings-school.json` | reviewed | `hierarchy/{school}/identity-bindings-school.json` | `hierarchy/{school}/reviewed/identity-bindings-school.json` | - | <10MB |
| `student-corrections.json` | reviewed | `hierarchy/student-corrections.json` | `hierarchy/reviewed/student-corrections.json` | 1/1 | <10KB |
| `student-identity-review.json` | reviewed | `hierarchy/student-identity-review.json` | `hierarchy/reviewed/student-identity-review.json` | 1/1 | <1MB |
| `student-name-candidates.json` | reviewed | `hierarchy/student-name-candidates.json` | `hierarchy/reviewed/student-name-candidates.json` | 1/1 | <1MB |
| `home-departments.json` | reviewed | `hierarchy/home-departments.json` | `hierarchy/reviewed/home-departments.json` | 1/1 | <1MB |
| `chain-reasons.json` | reviewed | `hierarchy/chain-reasons.json` | `hierarchy/reviewed/chain-reasons.json` | 1/1 | <1MB |
| `zero-paper-review.json` | reviewed | `hierarchy/zero-paper-review.json` | `hierarchy/reviewed/zero-paper-review.json` | 1/1 | <1MB |
| `zero-paper-labs.json` | derived | `hierarchy/zero-paper-labs.json` | `hierarchy/derived/zero-paper-labs.json` | 1/1 | <10KB |
| `cs-venues.json` | reviewed | `hierarchy/cs-venues.json` | `hierarchy/reviewed/cs-venues.json` | 1/1 | <1MB |
| `nicknames` | reviewed | `hierarchy/nicknames` | `hierarchy/reviewed/nicknames` | 0/1 | dir |
| `dblp-dump-persons-school.json.gz` | raw | `hierarchy/{school}/dblp-dump-persons-school.json.gz` | `hierarchy/{school}/raw/dblp-dump-persons-school.json.gz` | - | <100MB |
| `dblp-dump-pages-school.json.gz` | raw | `hierarchy/{school}/dblp-dump-pages-school.json.gz` | `hierarchy/{school}/raw/dblp-dump-pages-school.json.gz` | - | <100MB |
| `dblp-dump-persons.json.gz` | raw | `hierarchy/dblp-dump-persons.json.gz` | `hierarchy/raw/dblp-dump-persons.json.gz` | 0/1 | <100MB |
| `dblp-dump-pages.json.gz` | raw | `hierarchy/dblp-dump-pages.json.gz` | `hierarchy/raw/dblp-dump-pages.json.gz` | 0/1 | <100MB |
| `chain-audit.json` | derived | `hierarchy/chain-audit.json` | `hierarchy/derived/chain-audit.json` | 0/1 | <100MB |
| `student-audit-school.json` | derived | `hierarchy/{school}/student-audit-school.json` | `hierarchy/{school}/derived/student-audit-school.json` | - | <100MB |
| `student-audit.json` | derived | `hierarchy/student-audit.json` | `hierarchy/derived/student-audit.json` | 0/1 | <1MB |
| `EVIDENCE-CHECK.json` | derived | `hierarchy/EVIDENCE-CHECK.json` | `hierarchy/derived/EVIDENCE-CHECK.json` | 0/1 | <1MB |
| `BUILD-REGRESSION.json` | derived | `hierarchy/BUILD-REGRESSION.json` | `hierarchy/derived/BUILD-REGRESSION.json` | 0/1 | <10KB |
| `VALIDATION.json` | derived | `hierarchy/VALIDATION.json` | `hierarchy/derived/VALIDATION.json` | - | - |
| `ids` | derived | `hierarchy/ids` | `hierarchy/derived/ids` | 0/1 | dir |
| `logs` | work | `hierarchy/logs` | `hierarchy/logs` | 0/1 | dir |
| `hosts.json` | derived | `hierarchy/{school}/hosts.json` | `hierarchy/{school}/derived/hosts.json` | - | <100MB |
| `few-students-input.json` | reviewed | `hierarchy/{school}/few-students-input.json` | `hierarchy/{school}/reviewed/few-students-input.json` | - | <100MB |
| `gap-input.json` | reviewed | `hierarchy/{school}/gap-input.json` | `hierarchy/{school}/reviewed/gap-input.json` | - | <100MB |
| `cs-related-home-departments.json` | reviewed | `hierarchy/{school}/cs-related-home-departments.json` | `hierarchy/{school}/reviewed/cs-related-home-departments.json` | - | <100MB |
| `departures-20261031.json` | reviewed | `hierarchy/{school}/departures-20261031.json` | `hierarchy/{school}/reviewed/departures-20261031.json` | - | <100MB |
| `pubs-fetch.log` | work | `hierarchy/{school}/pubs-fetch.log` | `hierarchy/{school}/work/pubs-fetch.log` | - | <100MB |
| `listings-pages.json` | derived | `listings/{school}/pages.json` | `listings/{school}/derived/pages.json` | - | <100MB |
| `listings-gaps.json` | derived | `listings/{school}/gaps.json` | `listings/{school}/derived/gaps.json` | - | <100MB |
| `listings-ambiguous.json` | derived | `listings/{school}/ambiguous.json` | `listings/{school}/derived/ambiguous.json` | - | <100MB |
| `listings-summary.json` | derived | `listings/{school}/summary.json` | `listings/{school}/derived/summary.json` | - | <100MB |
| `listings-verify.json` | derived | `listings/{school}/verify.json` | `listings/{school}/derived/verify.json` | - | <100MB |
| `listings-input.json` | reviewed | `hierarchy/listings-input-{school}.json` | `hierarchy/reviewed/listings-input-{school}.json` | - | <100MB |
| `COLLECTORS-STATUS.md` | derived | `hierarchy/COLLECTORS-STATUS.md` | `hierarchy/derived/COLLECTORS-STATUS.md` | - | <100MB |
| `COLLECTORS-STATUS.json` | derived | `hierarchy/COLLECTORS-STATUS.json` | `hierarchy/derived/COLLECTORS-STATUS.json` | - | <100MB |
| `STATUS-TABLE.csv` | derived | `hierarchy/STATUS-TABLE.csv` | `hierarchy/derived/STATUS-TABLE.csv` | - | <100MB |
| `STATUS-TABLE.json` | derived | `hierarchy/STATUS-TABLE.json` | `hierarchy/derived/STATUS-TABLE.json` | - | <100MB |
| `STATUS-TABLE.md` | derived | `hierarchy/STATUS-TABLE.md` | `hierarchy/derived/STATUS-TABLE.md` | - | <100MB |
| `status-packages.json` | reviewed | `hierarchy/status-packages.json` | `hierarchy/reviewed/status-packages.json` | - | <1MB |
| `labpage-parts` | work | `hierarchy/{school}/labpage-parts` | `hierarchy/{school}/work/labpage-parts` | - | <100MB |
| `labpage-input.json` | reviewed | `hierarchy/{school}/labpage-input.json` | `hierarchy/{school}/reviewed/labpage-input.json` | - | <100MB |
| `labpage-pubs-report.json` | derived | `hierarchy/{school}/labpage-pubs-report.json` | `hierarchy/{school}/derived/labpage-pubs-report.json` | - | <100MB |
| `labpage-audit-summary-school.json` | derived | `hierarchy/{school}/labpage-audit-summary-school.json` | `hierarchy/{school}/derived/labpage-audit-summary-school.json` | - | <100MB |
| `lab-websites.json` | reviewed | `hierarchy/{school}/lab-websites.json` | `hierarchy/{school}/reviewed/lab-websites.json` | - | <10MB |
| `host-alias-rule.json` | reviewed | `hierarchy/{school}/host-alias-rule.json` | `hierarchy/{school}/reviewed/host-alias-rule.json` | - | <1MB |
| `person-websites.json` | reviewed | `hierarchy/{school}/person-websites.json` | `hierarchy/{school}/reviewed/person-websites.json` | - | <10MB |
| `person-website-review.json` | reviewed | `hierarchy/{school}/person-website-review.json` | `hierarchy/{school}/reviewed/person-website-review.json` | - | <10MB |
| `profile-links.json` | reviewed | `hierarchy/{school}/profile-links.json` | `hierarchy/{school}/reviewed/profile-links.json` | - | <10MB |
| `profile-romanization.json` | reviewed | `hierarchy/{school}/profile-romanization.json` | `hierarchy/{school}/reviewed/profile-romanization.json` | - | <10MB |
| `post-snapshot-works.json` | reviewed | `hierarchy/{school}/post-snapshot-works.json` | `hierarchy/{school}/reviewed/post-snapshot-works.json` | - | <10MB |
| `lab-websites-sweep.json` | reviewed | `hierarchy/{school}/lab-websites-sweep.json` | `hierarchy/{school}/reviewed/lab-websites-sweep.json` | - | <10MB |
| `labpage-audit.jsonl.gz` | derived | `hierarchy/{school}/labpage-audit.jsonl.gz` | `hierarchy/{school}/derived/labpage-audit.jsonl.gz` | - | <100MB |
| `labpage-audit-errors.json` | derived | `hierarchy/{school}/labpage-audit-errors.json` | `hierarchy/{school}/derived/labpage-audit-errors.json` | - | <1MB |
| `labpage-audit-discovery.jsonl` | raw | `hierarchy/{school}/labpage-audit-discovery.jsonl` | `hierarchy/{school}/raw/labpage-audit-discovery.jsonl` | - | <100MB |
| `labpage-audit-discovery.done.json` | raw | `hierarchy/{school}/labpage-audit-discovery.done.json` | `hierarchy/{school}/raw/labpage-audit-discovery.done.json` | - | <1MB |
| `labpage-audit-history.jsonl` | raw | `hierarchy/{school}/labpage-audit-history.jsonl` | `hierarchy/{school}/raw/labpage-audit-history.jsonl` | - | <10MB |
| `labpage-audit-recover` | work | `hierarchy/{school}/labpage-audit-recover` | `hierarchy/{school}/work/labpage-audit-recover` | - | <100MB |
| `labpage-handcheck.json` | reviewed | `hierarchy/{school}/labpage-handcheck.json` | `hierarchy/{school}/reviewed/labpage-handcheck.json` | - | <100MB |
| `gate-exceptions.json` | reviewed | `hierarchy/{school}/gate-exceptions.json` | `hierarchy/{school}/reviewed/gate-exceptions.json` | - | <1MB |
| `excluded-unresolved-audit.json` | reviewed | `hierarchy/{school}/excluded-unresolved-audit.json` | `hierarchy/{school}/reviewed/excluded-unresolved-audit.json` | - | <1MB |
| `audit-homes.json` | reviewed | `hierarchy/{school}/audit-homes.json` | `hierarchy/{school}/reviewed/audit-homes.json` | - | <1MB |
| `audit-websites.json` | reviewed | `hierarchy/{school}/audit-websites.json` | `hierarchy/{school}/reviewed/audit-websites.json` | - | <1MB |
| `audit-identity.json` | reviewed | `hierarchy/{school}/audit-identity.json` | `hierarchy/{school}/reviewed/audit-identity.json` | - | <1MB |
| `audit-students.json` | reviewed | `hierarchy/{school}/audit-students.json` | `hierarchy/{school}/reviewed/audit-students.json` | - | <1MB |
| `labpage-departure-review.json` | reviewed | `hierarchy/labpage-departure-review.json` | `hierarchy/reviewed/labpage-departure-review.json` | - | <100MB |
| `labpage-audit-summary.json` | derived | `hierarchy/labpage-audit-summary.json` | `hierarchy/derived/labpage-audit-summary.json` | - | <100MB |
| `tobagi-review.json` | reviewed | `hierarchy/{school}/tobagi-review.json` | `hierarchy/{school}/reviewed/tobagi-review.json` | - | <100MB |
| `link-sweep.json` | derived | `hierarchy/link-sweep/{school}.json` | `hierarchy/derived/link-sweep/{school}.json` | - | <100MB |
| `reader-link-requests.tsv` | derived | `hierarchy/reader/link-check-requests.tsv` | `hierarchy/derived/reader/link-check-requests.tsv` | - | <100MB |
| `reader-link-verdicts.jsonl` | reviewed | `hierarchy/reader/link-verdicts.jsonl` | `hierarchy/reviewed/reader/link-verdicts.jsonl` | - | <100MB |
| `reader.jsonl.gz` | derived | `hierarchy/reader/{school}.jsonl.gz` | `hierarchy/derived/reader/{school}.jsonl.gz` | - | <100MB |
| `reader-SUMMARY.json` | derived | `hierarchy/reader/SUMMARY.json` | `hierarchy/derived/reader/SUMMARY.json` | - | <100MB |
| `reader-hosted-files.tsv` | derived | `hierarchy/reader/hosted-files.tsv` | `hierarchy/derived/reader/hosted-files.tsv` | - | <100MB |
| `reader-not-permitted.tsv` | derived | `hierarchy/reader/currently-hosted-not-permitted.tsv` | `hierarchy/derived/reader/currently-hosted-not-permitted.tsv` | - | <100MB |
| `reader-unpublish.tsv` | derived | `hierarchy/reader/unpublish.tsv` | `hierarchy/derived/reader/unpublish.tsv` | - | <100MB |
| `reader-upload.tsv` | derived | `hierarchy/reader/upload.tsv` | `hierarchy/derived/reader/upload.tsv` | - | <100MB |
| `catalog-listing-sources.json` | reviewed | `hierarchy/{school}/catalog-listing-sources.json` | `hierarchy/{school}/reviewed/catalog-listing-sources.json` | - | <100MB |
| `historical-source-review.json` | reviewed | `hierarchy/{school}/historical-source-review.json` | `hierarchy/{school}/reviewed/historical-source-review.json` | - | <100MB |
| `faculty-directory-identity-matches.json` | reviewed | `hierarchy/{school}/faculty-directory-identity-matches.json` | `hierarchy/{school}/reviewed/faculty-directory-identity-matches.json` | - | <100MB |
| `home-department-rules.json` | reviewed | `hierarchy/{school}/home-department-rules.json` | `hierarchy/{school}/reviewed/home-department-rules.json` | - | <100MB |
| `missed-labs-review.json` | reviewed | `hierarchy/{school}/missed-labs-review.json` | `hierarchy/{school}/reviewed/missed-labs-review.json` | - | <100MB |
| `catalog-captures.sqlite` | raw | `listings/{school}/catalog-captures.sqlite` | `listings/{school}/raw/catalog-captures.sqlite` | - | <100MB |
| `departed-faculty-review.json` | derived | `hierarchy/departed-faculty-review.json` | `hierarchy/derived/departed-faculty-review.json` | - | <100MB |
| `reader-README.md` | derived | `hierarchy/reader/README.md` | `hierarchy/derived/reader/README.md` | - | <100MB |
| `sweep.log` | work | `hierarchy/sweep-{school}.log` | `hierarchy/work/sweep-{school}.log` | - | <100MB |
| `tmp` | work | `hierarchy/{school}/tmp` | `hierarchy/{school}/work/tmp` | - | <100MB |
| `gaps.json` | derived | `hierarchy/{school}/gaps.json` | `hierarchy/{school}/derived/gaps.json` | - | <100MB |
| `coverage.json` | derived | `listings/{school}/coverage.json` | `listings/{school}/derived/coverage.json` | - | <100MB |
| `missing-pi-captures.sqlite` | raw | `hierarchy/missing-pi-captures.sqlite` | `hierarchy/raw/missing-pi-captures.sqlite` | - | <100MB |
| `home-departments-school.json` | derived | `hierarchy/{school}/home-departments.json` | `hierarchy/{school}/derived/home-departments.json` | - | <100MB |
| `school-profiles.json` | derived | `hierarchy/school-profiles.json` | `hierarchy/derived/school-profiles.json` | - | <100MB |
| `missing-papers-audit.json` | derived | `hierarchy/missing-papers-audit.json` | `hierarchy/derived/missing-papers-audit.json` | - | <100MB |
| `CHAIN-AUDIT.md` | derived | `hierarchy/CHAIN-AUDIT.md` | `hierarchy/derived/CHAIN-AUDIT.md` | - | <100MB |
| `EVIDENCE-CHECK.md` | derived | `hierarchy/EVIDENCE-CHECK.md` | `hierarchy/derived/EVIDENCE-CHECK.md` | - | <100MB |
| `BUILD-REGRESSION.md` | derived | `hierarchy/BUILD-REGRESSION.md` | `hierarchy/derived/BUILD-REGRESSION.md` | - | <100MB |
| `SCHOOL-PROFILES.md` | derived | `hierarchy/SCHOOL-PROFILES.md` | `hierarchy/derived/SCHOOL-PROFILES.md` | - | <100MB |
| `LABPAGE-AUDIT.md` | derived | `hierarchy/LABPAGE-AUDIT.md` | `hierarchy/derived/LABPAGE-AUDIT.md` | - | <100MB |
| `rows-coverage-only.json` | derived | `listings/{school}/rows-coverage-only.json` | `listings/{school}/derived/rows-coverage-only.json` | - | <100MB |
| `rows.json` | derived | `listings/{school}/rows.json` | `listings/{school}/derived/rows.json` | - | <100MB |
| `pi-basis-evidence.json` | reviewed | `hierarchy/{school}/pi-basis-evidence.json` | `hierarchy/{school}/reviewed/pi-basis-evidence.json` | - | <100MB |
| `dblp-ids.json` | derived | `hierarchy/{school}/dblp-ids.json` | `hierarchy/{school}/derived/dblp-ids.json` | - | <100MB |
| `homepage-identity.json` | derived | `hierarchy/{school}/homepage-identity.json` | `hierarchy/{school}/derived/homepage-identity.json` | - | <100MB |
| `census-report.md` | derived | `census/{school}-report.md` | `hierarchy/{school}/derived/report.md` | - | <100MB |
| `dblp-affiliated.json` | derived | `hierarchy/{school}/dblp-affiliated.json` | `hierarchy/{school}/derived/dblp-affiliated.json` | - | <100MB |
| `openalex-identity-proposals.json` | derived | `hierarchy/{school}/openalex-identity-proposals.json` | `hierarchy/{school}/derived/openalex-identity-proposals.json` | - | <10MB |
| `cross-school-ids.json` | derived | `hierarchy/{school}/cross-school-ids.json` | `hierarchy/{school}/derived/cross-school-ids.json` | - | <1MB |
| `person-urls.json` | reviewed | `hierarchy/{school}/person-urls.json` | `hierarchy/{school}/reviewed/person-urls.json` | - | <1MB |
| `deep-gap-evidence.json` | derived | `hierarchy/{school}/deep-gap-evidence.json` | `hierarchy/{school}/derived/deep-gap-evidence.json` | - | <10MB |
| `units-done.json` | derived | `hierarchy/{school}/units-done.json` | `hierarchy/{school}/derived/units-done.json` | - | <1MB |
| `truncated-title-evidence.json` | derived | `hierarchy/{school}/truncated-title-evidence.json` | `hierarchy/{school}/derived/truncated-title-evidence.json` | - | <10MB |
| `cs-related-hand.json` | reviewed | `hierarchy/{school}/cs-related-hand.json` | `hierarchy/{school}/reviewed/cs-related-hand.json` | - | <10MB |
| `cs-related-source-exclusions.json` | reviewed | `hierarchy/{school}/cs-related-source-exclusions.json` | `hierarchy/{school}/reviewed/cs-related-source-exclusions.json` | - | <5MB |
| `census-name-aliases.json` | reviewed | `hierarchy/{school}/census-name-aliases.json` | `hierarchy/{school}/reviewed/census-name-aliases.json` | - | <5MB |
| `cs-related-candidates-openalex.json` | derived | `hierarchy/{school}/cs-related-candidates-openalex.json` | `hierarchy/{school}/derived/cs-related-candidates-openalex.json` | - | <100MB |
| `defense-evidence.json` | reviewed | `hierarchy/{school}/defense-evidence.json` | `hierarchy/{school}/reviewed/defense-evidence.json` | - | <100MB |
| `defense-adviser-evidence.json` | reviewed | `hierarchy/{school}/defense-adviser-evidence.json` | `hierarchy/{school}/reviewed/defense-adviser-evidence.json` | 0/1 | <100MB |
| `thesis-committee-chair-evidence.json` | reviewed | `hierarchy/{school}/thesis-committee-chair-evidence.json` | `hierarchy/{school}/reviewed/thesis-committee-chair-evidence.json` | 0/1 | <100MB |
| `bulletin-listing-sources.json` | reviewed | `hierarchy/{school}/bulletin-listing-sources.json` | `hierarchy/{school}/reviewed/bulletin-listing-sources.json` | reviewed Bulletin PDFs (listing_rows) | <1MB |
| `live-listing-sources.json` | reviewed | `hierarchy/{school}/live-listing-sources.json` | `hierarchy/{school}/reviewed/live-listing-sources.json` | reviewed source groups | <100MB |
| `directory-evidence.json` | reviewed | `hierarchy/{school}/directory-evidence.json` | `hierarchy/{school}/reviewed/directory-evidence.json` | - | <100MB |
| `labpage-students-report.json` | derived | `hierarchy/{school}/labpage-students-report.json` | `hierarchy/{school}/derived/labpage-students-report.json` | - | <100MB |
| `holds.json` | derived | `periods/{school}-holds.json` | `hierarchy/{school}/derived/holds.json` | - | <100MB |
| `gap-year-evidence.json` | reviewed | `hierarchy/{school}/gap-year-evidence.json` | `hierarchy/{school}/reviewed/gap-year-evidence.json` | - | <100MB |
| `profile-year-evidence.json` | reviewed | `hierarchy/{school}/profile-year-evidence.json` | `hierarchy/{school}/reviewed/profile-year-evidence.json` | - | <100MB |

## Files outside the table (inventory of 2026-10-31)

The inventory (`os.scandir` at depth 2 or less on known paths; 666 paths in 342 patterns) puts the rest into these groups.
Each group has one rule for the move:

| group | paths | rule |
|---|---|---|
| logs (`*.log`, `hierarchy/logs/`) | 186 | to `hierarchy/logs/` (shared) or `<school>/work/logs/`; never inputs |
| named by code, not yet in the table | 69 | added to `DATA_FILES` when the tool that names them is routed (the list below) |
| lab-page agent files (`labpage-audit*`, `labpage-parts/`, `labpage-handcheck.json`, ...) | 50 | mapped with the lab-page agent: captures to `raw/`, the hand checks to `reviewed/`, the audit to `derived/`, parts to `work/` |
| one-off outputs nothing reads (`period-targets-*.json`, `*-captures-<school>.sqlite`, ...) | 34 | to `hierarchy/archive-data/` with a dated note, or deleted after review |
| reports (`*.md`) | 21 | to `reports/`; the reviewed ones stay tracked |
| `hierarchy/<school>/tmp/` | 21 | to `<school>/work/tmp/` |
| leftover directories of the archived tools (untracked state, caches) | 19 | to `hierarchy/archive-data/<dir>/`; their code is in `archive/` |

The inventory's writer and reader columns come from `git grep`, so a tool that builds a path from parts is missed.
`missing-pi-captures.sqlite` (`tools/mpcap.py`) shows up as unreferenced for that reason. Each file is checked by hand when its tool is routed.

## What stays where it is after the move (2026-11-01)

Files in `hierarchy/` that the table does not name were not moved, and nothing in live code reads them (their writers are retired to `archive/`):
`hierarchy/cs-related-captures*.sqlite`, `home-departments-captures.sqlite`, `period-captures.sqlite`, `period-targets-*.json`, `home-department-input.json`,
`new-pis-gap-input.json`, the `*-berkeley|cmu|epfl|mit|princeton|stanford.log` run logs, `LINKS-AGENT-REPORT-20261029.md`, and the leftover tool directories
(`cs-related-tools/`, `few-students-tools*/`, `gap-tools-*/`, `home-dept-tools/`, `missing-pi-tools/`, `period-tools/`, `chain-research-20261028/`).
They are candidates for `hierarchy/archive-data/` (with a dated note) or deletion after review, which is the owner's call.

**Cleanup 2026-11-07 (owner-approved).** These leftovers are moved out of `hierarchy/`:
- The run logs went to `archive/hierarchy-legacy/logs/`.
- The tool directories and this report went to `archive/hierarchy-legacy/`.
- The shared capture databases and their inputs went to `archive/hierarchy-legacy/data/`.
- The root `cs-related-captures-<school>.sqlite` files are NOT subsets of each school's `raw/cs-related-captures.sqlite` (Princeton has 231 rows against 59), so they were not unioned. They now sit at `hierarchy/<school>/raw/legacy/cs-related-captures-root-copy.sqlite`.

Every move has a line in `archive/migrations/cleanup-2026-11-07.jsonl`, with the restore command. The per-school inputs
`few-students-input.json`, `gap-input.json`, `cs-related-home-departments.json`, CMU's `departures-20261031.json`, Berkeley's `pubs-fetch.log` and
`hosts.json` (written by `tools/school_hosts.py`) are in the table now and move with `relocate_data.py --apply --only
hosts.json,few-students-input.json,gap-input.json,cs-related-home-departments.json,departures-20261031.json,pubs-fetch.log` (no loop or job touches them).
Ignore lines of the old layout in `.gitignore` were translated by hand in the same commit as this note.

## Still to route (direct path joins in live code, comments excluded)

| file | places |
|---|---|
| `tools/make_release.py` | 22 |
| `tools/periods_school.py` | 15 |
| `tools/labpage_students_school.py` | 15 |
| `tools/labpage_recover.py` | 13 |
| `tools/cs_related_school.py` | 12 |
| `tools/census_build.py` | 12 |
| `tools/stage_gate.py` | 10 |
| `tools/relation_recapture.py` | 7 |
| `tools/oa_identity_school.py` | 6 |
| `tools/dblp_recover.py` | 6 |
| `tools/cs_related_candidates.py` | 6 |
| `tools/sweep_check.py` | 5 |
| `tools/pi_fulltext_affiliation.py` | 5 |
| `tools/missing_papers_audit.py` | 5 |
| `tools/listed_not_in_census.py` | 5 |
| `tools/home_departments_school.py` | 5 |
| `tools/export_release.py` | 5 |
| `tools/lab_paper_copies.py` | 4 |
| `tools/dblp_ids_school.py` | 4 |
| `tools/zero_paper_ledger.py` | 3 |
| `tools/listing_rows.py` | 3 |
| `tools/diagnose_gaps.py` | 3 |
| `tools/sweep_school.py` | 2 |
| `tools/school_web.py` | 2 |
| `tools/school_profiles.py` | 2 |
| `tools/organize_tree.py` | 2 |
| `tools/dblp_dump_persons.py` | 2 |
| `tools/atlas_ids.py` | 2 |
| `tools/school_hosts.py` | 1 |
| `tools/oa_sweep.py` | 1 |
| `tools/mpcap.py` | 1 |
| `tools/homepage_links_school.py` | 1 |
| `tools/dblp_affiliated.py` | 1 |
| `tools/build_regression.py` | 1 |
| `hierarchy/rebuild.sh` | 1 |
| `accuracy/sample.py` | 1 |
| `accuracy/record.py` | 1 |

## The collectors' data directories (decided 2026-10-31)

`fulltext-push/` keeps data next to its code. A job that runs from a code snapshot (docs/CONTRIBUTING.md) has no such data, so
each directory has an atlas_paths slot derived from `CODE` (the main checkout), not from `FULLTEXT_PUSH` (which a snapshot moves).
Flat layout today: the slot is the same directory the code used. `tools/route_ft_data.py` lists the places that still join by hand.

| slot (shell: `$CS_ATLAS_<NAME>`) | today | kind | holds |
|---|---|---|---|
| `FT_DATA` | `fulltext-push/` | (container) | the four below and `review-<stamp>/` |
| `FT_RAW` | `fulltext-push/raw/` | raw, and state | OpenAlex works caches, work-id lists, DBLP-ee / NSF-PAR / homepages pulls; state: `openalex_budget.jsonl` (the shared daily quota log), `downloads_stopped_for_disk`, `mit_oa_articles.done` |
| `FT_CHECKS` | `fulltext-push/checks/` | derived | `<school>.sqlite`: the ledger's recorded checks, rebuilt by the ledger |
| `FT_LOGS` | `fulltext-push/logs/` | logs, and state | run logs, `channels.jsonl`, yield files; state: the per-channel `run_steps-<step>.lock` files |
| `FT_LOCAL_REUSE` | `fulltext-push/local-reuse/` (data files only) | raw, and work | `inventory.sqlite`, `ident/`, `lists/`, `missing.jsonl.gz`, `stores.jsonl.gz`, `logs/` (the code beside them stays code) |
| `ft_review(<stamp>)` | `fulltext-push/review-<stamp>/` | reviewed | access, identity-review and quarantine plans with their verdicts |

After the move (phase B) the raw state and locks stay out of git, the review directories join the `reviewed/` kind, and `checks/` moves
under derived; only these slot values change.

## Phase B: the move (tools/relocate_data.py)

Routed 2026-11-01: no tool, toolkit or script joins a data directory by hand any more (readiness: 0 joins; the check is the `readiness` part of the dry
run, and `route-ok` on a line says why it is not a data path). Code asks `atlas_paths`: `data()`/`data_w()` for a file, `SchoolDir(school[, hdir])` and
`ListingsDir` for a school's directory, `hfile(hdir, name)` for a tool that takes a hierarchy-like directory (the live one follows the layout, a release or
a backup is flat), and `flat_of()` so releases and the export keep the flat names whatever the working layout.

    relocate_data.py                     dry run: moves, conflicts, readiness, preflight, the .gitignore translation
    relocate_data.py --settle-journals   open each sqlite file that has a stale journal once for writing (rolls it back), then plan again
    relocate_data.py --apply --approved-by WHO [--no-commit]
    relocate_data.py --verify [--record FILE]

`--apply` refuses on any conflict, readiness blocker, busy process, sqlite journal, held `.loop.lock` or project Slurm job (listed), then moves every
entry of the table: tracked files by `git mv`, the rest by `os.rename`, a sqlite file's `-journal`/`-wal`/`-shm` with it; translates the 25 `.gitignore`
whitelist lines; sets `DATA_LAYOUT_DEFAULT = 'split'`; regenerates `paths.sh`; and commits the tracked moves with those three edits as one commit.
Every action is appended to `archive/migrations/relocate-data-<date>.jsonl`; `--verify` reads it. Nothing is copied or deleted; there are no compat links.
Not moved: tracked code that lives in hierarchy/ (`rebuild.sh`, `labpage-tools-*`, `gap-tools-*`) and the files the table does not name.

## Paper files on Hugging Face (owner 2026-12-18)
The store objects (`<store>/objects/<sha256>.<ext>`) of the 2026-12-17 upload plan are kept privately on Hugging Face
(`hamlab-princeton/papers-fulltext`) and most local copies are deleted to free the share. `<STORES>/OFFLOADED-papers.sqlite`
maps each sha256 to its byte range in a tar shard and records `copy_quality`'s verdict from the moment the local file went.
- Read a store object through `tools/paper_objects.py` (`exists`, `resolve`, `read_bytes`, `size`): a missing object that is
  offloaded is fetched (one range request, sha256-checked) into a node-local cache, never back into the store.
- Already routed: `copy_quality.file_quality` (so counts, gate 8/9, the reader export and `recover_missing` see the copy),
  `fulltext_sections.split_file`, `paper_objects.vendored_extract` (wraps the vendored `fulltext_store.extract` for
  `ai-writing/fulltext.py` and `embeddings/texts.py`), `identity_rule.page_text`/`pdf_meta_title`,
  `paper_code_collect`, and `organize_tree.link` (reports `stored_file_offloaded`, no lab-tree link).
- Kept local: openly licensed copies (the site reader hosts them), files added after the plan, and files that still have
  hard links outside the stores and lab trees (old site preview builds), because deleting those frees nothing.
- A new direct `open()` / `pdftotext` on an object path should go through `paper_objects.resolve`.
- Delete step: `tools/paper_objects.py offload --work <node-local dir> [--apply]` (dry run without `--apply`).

## Embeddings (2026-11-04)
Slot `EMBEDDINGS` (`CS_ATLAS_EMBEDDINGS`, default `<CODE>/ai-writing/data/embeddings`, git-ignored, derived: rebuilt by `ai-writing/embeddings/`): `universe.sqlite`, `oa_fields.sqlite`,
`texts.sqlite`, `parts/<model>/<kind>/`, `<model>/<school>/<kind>.npz` with `<kind>.index.sqlite`, `results/*.parquet`. One container per model x home school x text kind (no per-paper files).
Layout and models: `ai-writing/embeddings/README.md`.
