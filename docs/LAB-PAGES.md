# Lab pages: the audit standard

Owner request (2026-10-30), verbatim:

> make sure we're scraping every lab page for every student + paper on the lab page:
> (1) every lab has a lab page
> (2) document reason if can't find any lab page
> (3) for every lab page we have all students (and alumni of lab)
> (4) document reason if not
> (5) every lab paper listed on the lab page
> (6) document reason if not — do this for all the universities

A **lab** is a PI (`hierarchy/<school>/pis.json`) and their advisees (R-HIER-01). Its **lab page** is the lab's own site
(people and publications pages), or, when there is none, the PI's own homepage, which is then audited as the lab page.
The tool is `tools/labpage_audit.py`; it runs on Slurm with `hierarchy/labpage-audit.slurm`.

## Outputs

| file | what |
|---|---|
| `hierarchy/<school>/labpage-audit.jsonl.gz` | one record per PI lab: `lab_page`, `students`, `papers` (schema below) |
| `hierarchy/<school>/labpage-additions.json` | proposed students and papers, each with url, sha256, verbatim quote and the admitting rule; **not read by the build** |
| `hierarchy/<school>/labpage-audit-discovery.jsonl` | every place checked per lab, with date and result (append-only; the latest line per PI counts) |
| `hierarchy/<school>/labpage-audit-captures.sqlite` | the pages fetched by the audit (lpcap schema: url, capture_url, fetched_at, status, sha256, bytes) |
| `hierarchy/<school>/labpage-audit-recover/` | the private copy of `tools/labpage_recover.py`'s store: every listed paper's resolution and verdict |
| `hierarchy/labpage-audit-summary.json`, `hierarchy/LABPAGE-AUDIT.md` | the per-school summary and its table |

## Method

1. **Discover** (network). For every PI lab:
   - the 2026-10-22 lab-page pass's record (`labpage-evidence.json`) and its dossier of pages fetched;
   - the department listing (the PI's latest listing URLs in `pis.json`), the PI's **school profile** found on it by
     anchor name (or named in the PI's period evidence), and the profile's website / lab / group links;
   - the **DBLP** person's homepage URLs (the local dump extract `hierarchy/dblp-dump-persons.json.gz`; dblp.org itself is
     never fetched), the PI's **ORCID** researcher URLs (`orcid.org/<id>/person.json`; `pub.orcid.org` disallows all
     crawling in robots.txt), and **OpenAlex** (recorded as `no_homepage_field_in_schema`: author records carry no homepage);
   - earlier homepage finds (`fulltext-push/raw/pi-homepages-<school>.json`) and the PI's own evidence URLs;
   - each candidate site (live, else the newest Wayback `id_` capture): it must name the PI; a profile page is never a
     site; a site at another institution is never this school's lab page;
   - on the chosen site, its people / members, alumni and publications links (same site; on a department host only under
     the PI's own path). The Wayback history (one CDX lookup and up to three `id_` captures, first / middle / last,
     2016-2026 from the PI's first year at the school, of each people and alumni page) is **not** requested here since V4a
     (2026-11-17): it is the students track's step (`labpage_audit.py history`, stage 6), asked only for a PI whose discovery
     found a people or alumni page (`history_pages` in its record) and read by the audit through `labpage-audit-history.jsonl`;
   - **local sources first, first proof stops (V4a):** candidates are evaluated in the order reviewed rows (register, earlier
     pass) -> stored evidence and earlier finds -> DBLP homepage fields -> ORCID researcher URLs -> school profile link, and the
     search ends at the first candidate no later one could outrank (the register's own website, or a lab site on the school's
     host that names the PI). The live ORCID record and the remaining candidates are then skipped, recorded as one dated
     `later_sources_skipped` check; the school profile and its dated `school_profile_link` check (the official-link check the
     gate needs) are always recorded. `--no-first-stop` and `--history-in-discover` restore the earlier behaviour;
   - **per PI and sharded (V4a):** a PI with a record is done (a record is a site, or a reason with its checks, or a recorded
     error); a rerun and every shard do only the open PIs, and one PI's failure never reruns or blocks another. Stage 3 runs
     `discover --shard i --of 8` as a Slurm array (a PI belongs to the shard its name hashes to; shard files
     `labpage-audit-discovery.shard-<i>of<n>.jsonl`, folded in by `discover-merge`); the shared Wayback slot
     (`fulltext-push/host_throttle.py`) and the per-host stamps (`RATE_STAMPS`, NFS locks) are cluster-wide, so the shards pace
     together. `audit` judges every PI that has a record while the others are open (a failed PI is listed in
     `labpage-audit-errors.json` and stays open);
   - for labs the 2026-10-22 pass recorded: only other candidate sites (a missed lab site), and the alumni and publications
     links on the stored lab and people pages that pass never read.
2. **Recover** (network; OpenAlex stops at 6,000 credits left for the day (the shared key allows 10,000 a day; the downloads agent uses the rest):
   queue the step after the UTC reset with `sbatch --begin` rather than skipping it). Every listed 2016-2026 paper that is not a lab paper goes through `tools/labpage_recover.run` in
   the private shadow tree: its parse (talks, patents, theses, headings), its resolution (school sweep, the PI's works,
   arXiv, proceedings, OpenAlex DOI and title search) and the build's own rule (PI on the byline, appointment R-PAP-01,
   school authorship or page 1 R-PAP-10).
3. **Audit** (offline). Students: every name the member extractor (`autom.extract`) finds on the people and alumni pages and
   their captures, with the disposition the lab-page rules give it, grouped by person within the lab (R-HIER-03; a
   one-transposition misspelling of the same first name joins), matched against the lab's students in the build
   (`names.match`: nicknames, initials, accents, compound and swapped names). Papers: every entry the publication
   extractor (`pubx.extract`, with the 2026-10-22 reviewer's per-page spec) finds, matched against the lab's papers and
   their editions by DOI, then arXiv id, then normalized title (the coverage counter's rule), then a 30+ character title
   inside the citation or a 30+ character prefix (the recovery's held test).

**Fetching** (all steps): robots.txt is honoured, including groups that name ClaudeBot, anthropic-ai, Claude-Web,
Claude-User or Claude-SearchBot; at least 3 s between requests to one host (Wayback 6 s); a bot challenge is stored and
never retried, and the host is then read only from existing Wayback `id_` captures; dblp.org, Google Scholar and
eScholarship are never fetched; no e-mail address is sent. Michigan is audited read-only from its own lab-page outputs
(the owner's never-used sources: Deep Blue, news.umich.edu, record.umich.edu).

## Record schema (`labpage-audit.jsonl.gz`)

```
{school, pi, labId, departments, audited_at,
 lab_page: {status: found|none_found|not_applicable, urls: {lab_site, people_page, alumni_page, pubs_page},
            evidence: {url, capture_url?, sha256, quote}, title, reason_code, reason, source,
            checks: [{source, url, at, result, ...}], discovery_run, prior_record},
 students: {page_status, pages, listed_current: [{name, role, years}], listed_alumni: [...], matched_in_build,
            missing_from_build: [{name, role, years, quote, url, sha256, section?, detail?, reason_code}],
            extra_in_build_not_on_page, reason_code, reason},
 papers:   {pubs_page_status, pages: [{url, capture_url, sha256, entries, spec}], listed, in_window_2016_2026,
            matched_in_lab_papers, matched_outside_window,
            missing: [{title, year, venue, url, sha256, quote?, detail?, reason_code}], reason_code, reason}}
```

## Reason vocabularies

### Lab pages (`lab_page.reason_code`)

| code | status | meaning |
|---|---|---|
| `lab_site` | found | a lab or group site exists and was audited |
| `pi_homepage_only_no_lab_site` | none_found | no lab site; the PI's homepage is the lab page and its students and papers were audited |
| `profile_only_no_homepage` | none_found | only the department profile exists; nothing links a homepage or lab site |
| `no_web_presence_found` | none_found | no homepage or lab site at any source checked |
| `site_dead_no_wayback` | none_found | the known site no longer answers and Wayback holds no capture |
| `host_blocked_by_robots` | none_found | robots.txt disallows the site (for our agent or AI agents by name) and Wayback holds no capture |
| `host_challenge_no_wayback` | none_found | the host serves a bot challenge and Wayback holds no capture |
| `pi_left_school_site_moved` | none_found | the PI left; the only site found is at the new institution |
| `site_at_other_institution` | none_found | the only site found is at another institution (joint or previous appointment) |
| `new_arrival_no_site_yet` | none_found | joined in 2025 or later; no school lab site yet |
| `emeritus_or_admin_no_lab` | none_found | emeritus or administrative appointment, no lab site |

Classification follows `lab_websites.site_kind`, including its 2026-11-25 personal-path precedence:
a selected personal path (`~user`, `/people/<person>`, `/personal/`, and the other paths defined there) is the
PI's homepage even when its source names a research group or links members. Preserve those literal group and
member facts. For other paths, a lab/group title or own heading, actual own members, a separate own members page,
or a dedicated school host outside the department hosts establishes a lab site. A publication title, prospective
recruitment text, or another group's link does not establish an own roster. Classify an archived source's underlying
site and recognize URL-encoded personal paths; retain the recorded source URL and bytes.
Shared faculty `homepages` and `blog` hosts require the same own-heading or actual-member evidence;
their hostname alone does not establish a dedicated lab host.

The website register's historical `pi_homepage_only_no_lab_site` code describes the selected homepage fallback;
it does not prove that no separate lab site exists anywhere. Its `coverage: website` describes website evidence,
not student or publication completeness. Historical upstream audit metadata remains historical. When the selected
source changes, preserve the old metadata as provenance and leave the new sections unaudited until their own audit.

### Students (`students.page_status`, `missing_from_build[].reason_code`)

`page_status`: `audited`, `no_people_section` (the page lists no members), `no_lab_page`, `page_not_captured`.

| code | meaning |
|---|---|
| `genuinely_missing` | a listed member placeable in 2016-2026 at this school who is not in the build: **a gap, proposed as an addition** |
| `evidence_not_in_build` | in `labpage-evidence.json` but in no student record of the lab: a build-side loss to check |
| `dropped_by_review` | removed by `hierarchy/student-corrections.json` |
| `at_previous_school` | stated years end before the PI's appointment here, or a PhD finished within 4 years of the PI's arrival (begun before it) |
| `outside_2016_2026` | stated years end before 2016 |
| `undated_alumni_cannot_place` | an undated alumni entry, never seen as current on a 2016+ capture, of a lab older than the window |
| `undated_cannot_place` | the page lists every era without dates and the reviewer required dates |
| `not_in_people_section` | on an archived capture (or an automatic plan's page) outside any people heading |
| `reviewer_excluded` | the 2026-10-22 reviewer excluded the name or its section (non-person, collaborator, other lab) |
| `not_a_student` | a faculty / collaborator / staff section, another PI of the school, a co-adviser ('joint with'), a rotation student |
| `name_unresolved` | a fragment, a first name only, a site credit or footer, or a quote that fails the verbatim check |

**Strict rules** (labs discovered by the audit, and the re-parse of labs another school's pass recorded): a name counts
only under a member section (students, PhD, postdocs, alumni, members, team, people ...; on a homepage used as the people
page only students / PhD / postdocs / advisees / alumni / group sections), never under committee, publications, theses,
talks, courses, collaborators, press or service headings, never in a byline or citation (the PI's family name or a venue in
the entry's text), never a site credit, a co-adviser ('joint with'), a rotation or high-school student, an initial-only or
implausible name; the section heading's role outranks a bio's degree words; a stated start year before the PI's arrival
(PI from 2010 on) is `at_previous_school`; and in a lab the school's own pass reviewed, an undated name the pass did not keep
counts only when marked current ('current' heading, 'Nth-year', 'candidate').

The build admits every lab-page row with a quote and hash whatever its role (R-STU-01), so postdocs, undergraduates,
visitors and staff listed on a lab page are lab members here too; their role is kept. A visiting student (PhD, master's or undergraduate, a student elsewhere; R-STU-17, 2026-11-04) is a member of this lab with role `visiting`, not `at_previous_school`; a visiting professor, scientist or scholar is `not_a_student`.

### Papers (`papers.pubs_page_status`, `missing[].reason_code`)

`pubs_page_status`: `audited`, `no_pubs_page`, `external_index_only` (the site points to DBLP / Scholar instead of a
list), `no_lab_page`, `page_not_captured`, `page_unparseable`.

| code | meaning |
|---|---|
| `genuinely_missing` | resolves to a work that passes the build rule but is not a lab paper: **proposed as an addition** |
| `pi_not_author` | the resolved work's byline lacks the PI (a student-only paper: the lab-paper rule needs the PI as author) |
| `from_previous_school` | dated before the PI's appointment here (R-PAP-01) |
| `outside_appointment` | outside the PI's reviewed periods and listed years here (R-PAP-01) |
| `other_institution_affiliation` | the PI's authorship lists only other institutions |
| `no_school_affiliation_evidence` | the PI's authorship lists no institution and page 1 does not tie the school to the PI |
| `unresolved_metadata` | no OpenAlex, arXiv or proceedings record matches the listed title |
| `not_a_paper` | a talk, patent, thesis, award, service or news line |
| `parse_artifact` | a heading, venue-only or author-only line, or a fragment |
| `outside_window` | listed outside 2016-2026 |
| `undated_entry` | no year shown, and no lab paper matches |
| `not_yet_resolved` | the recovery step has not judged it yet (a pass condition failure) |

## Additions and their rules

`hierarchy/<school>/labpage-additions.json`: `{school, generated_at, rules, students: [...], papers: [...]}`.

- **LP-STU-01** (students): a person listed on the PI's own lab page (people, members or alumni section; the live page or
  a Wayback `id_` capture), under a people heading, not the PI, not in a faculty / collaborator / staff section, not another
  PI of the school, not a co-adviser, whose stated years do not end before 2016 or before the PI's appointment here, and who
  is dated or listed as current on a 2016+ capture (undated alumni only when the lab has only ever been at this school), is
  a lab member. This is the admission the 2026-10-22 rows already had (R-STU-01 researched advisees). Each row has the
  `labpage-evidence.json` row shape (`name, role, years, url, capture_url, sha256, quote, note`) plus `pi`, `alumni`,
  `rule`, and `auto: true`.
- **LP-PAP-01** (papers): a paper listed on the PI's own publications page whose resolved work carries the PI on the
  byline, falls in the appointment (R-PAP-01) and whose PI authorship lists the school (or page 1 ties the school to the
  PI) is a lab paper with identity `labpage_listing` (R-PAP-04). Each row has the `labpage-recovered.jsonl.gz` row shape
  (`pi, key, title, year, doi, venue, byline, arxiv, evidence`).
  A preprint row the page lists at a venue in another year is dated by that listed venue year (R-PAP-26, `dated_by`).

**Integration (to apply in the next full rebuild, not by the audit):**

- students: in `tools/pi_hierarchy.py`, where the researched-students files are read (the loop over
  `('few-students-evidence.json', 'thesis-evidence.json', 'labpage-evidence.json', 'thesis-held-years-evidence.json')`),
  also read `labpage-additions.json` and append each `students[]` row to `fe[row['pi']]['students']`; the rows already carry
  `auto: true`, which that loop keeps on the relation.
- papers: in the loop over `(('dblp', 'dblp_person_page'), ('labpage', 'labpage_listing'))`, for `kind == 'labpage'` also
  iterate `labpage-additions.json` `papers[]` (same schema), after `labpage-recovered.jsonl.gz`, so the `seen` check keeps
  one row per work.

## Acceptance bar for wiring additions (owner's coordinator, 2026-10-31)

1. A school's `labpage-additions.json` is wired into the build only when a fresh random hand check of 20 proposed students
   has at most 1 membership error and at most 2 role/year errors, and 20 proposed papers have at most 1 error. A doubtful
   item counts as half an error; a paper whose metadata is wrong (a title with a byline) counts as an error.
2. A school that fails gets its rule fixed, is re-run, and is re-sampled with a NEW random 20 (a new seed). The same sample
   is never re-checked after a fix: that measures the fix, not the rate.
3. After any rule change, 10 students are re-sampled at every school already accepted.
4. Every round, failed ones included, is recorded in `hierarchy/<school>/labpage-handcheck.json` (`rounds`: date, seed,
   sample sizes, errors by type, the items, the result) and in the hand-check table of `hierarchy/LABPAGE-AUDIT.md`. The
   accepted round is written to `hierarchy/<school>/labpage-acceptance.json` (the round, the additions file's
   `generated_at` and sha256, the counts), which is checked before wiring.
   **The review page** (ROADMAP #36, `tools/review_page.py`): `atlas review-page labpage <school> --kind students|papers --seed S` draws the same
   `random.sample` as `labpage_audit.py sample` and writes a local HTML page (no external resource) with each row's facts, verbatim quote,
   capture link and a verdict box; its Export button downloads the verdicts, and `atlas review-page export <verdicts.json> --round N --label ...`
   turns them into the round spec (scores and result by this bar, scaled by sample size / 20) that `labpage_audit.py record` writes into
   `labpage-handcheck.json`. Accuracy samples work the same way (`atlas review-page accuracy <school>`, export -> `accuracy/record.py` input). A round's draw has its own files: `atlas review-page accuracy <school> --round r2` reads
   `accuracy/round-r2/sample-<school>.json`, adds the student-coverage page (candidates in the draw's order, the export keeps the first 50
   confirmed) and the export prints the `ACCURACY_ROUND=r2 accuracy/record.py` line that records into `verdicts-<school>.jsonl`.
   Open the file in a browser, or `atlas review-page serve <page.html>` (127.0.0.1 only). The judgement stays the checker's.
5. After 3 failed rounds at a school the work stops and the error patterns are reported, rather than patched further
   (Princeton was given a fourth and last round under the stricter undated-name rule; if it fails, its students are not wired).

**Undated names in labs older than the window** (no arrival year in 2016-2026, or an arrival before 2014; coordinator,
2026-10-31): an addition only with an explicit current marker in its own entry or its own section heading ('current',
'present', 'Nth-year', 'candidate', 'is a PhD student', an expected graduation year; a stated start year in the window makes
the entry dated). Everything else is `undated_cannot_place`; the earlier path for names on a 2025-26 page without a later
job is removed (it caused membership errors at Berkeley, CMU and Princeton). `removed_by_strict_current_rule` in the summary
counts the names that path used to admit.

**Membership-only wiring** (coordinator, 2026-11-01): when a kind's final students round passes on membership (at most 1
error, doubtful = 0.5) but fails on role/year, the students are wired membership-only: every addition's `role` is null with
`role_basis: "withheld_role_round_failed"` (and `years` null with `years_basis` likewise when the year check failed too);
`labpage-acceptance.json` records `students.accepted: true, scope: "membership_only"` with the round, seed and error breakdown, and
`labpage_audit.py audit` re-applies the withholding whenever the additions are regenerated. The builder treats a null role as
undetermined. It does not apply to a kind that failed on membership (Princeton and CMU students). Berkeley's round 3 is the first.

**Round-limit exception** (owner, 2026-11-01): Stanford and CMU students get two more rounds (4 and 5) with repairs in place, recorded as
`round_limit_extended_by_owner: 5` in their `labpage-acceptance.json`; after round 5 the work stops. Princeton is not included, and
Michigan keeps its normal limit (round 3 is its last).

**Second round-limit exception** (owner, 2026-11-02): one more students round each after repairs: Stanford round 6, Michigan round 4,
CMU round 6 (only if its round 5 fails). These rounds use a 30-row sample (fresh seed) at the same rates scaled: membership errors
<= 1.5, role/year errors <= 3, doubtful = 0.5. The acceptance files carry `round_limit_extended_by_owner` and `sample_size: 30`.
An extended round that fails ends the work; no further rounds without the owner.

**Students and papers are accepted separately**: a school whose students fail may still have its papers wired, and the
other way round; `labpage-acceptance.json` records `students` and `papers` each with its round and result. A school gets at
most four rounds per kind; when the last fails, that kind is not wired and the reason is recorded.

**First-ten students closeout exception** (owner, 2026-12-22, D-0218 in
`leases/coord/DECISIONS.md`): EPFL, CMU, Princeton, Stanford, Berkeley, Oxford, MIT,
U Washington, JHU and Cambridge may use up to **20 student acceptance rounds per
school**, including rounds already consumed. This supersedes the earlier student
round limits for these schools, including CMU. Preserve every earlier draw,
judgment and failed round. After repairs change the proposed pool, use a fresh
30-row random sample and an independent reviewer at the unchanged scaled bars:
membership score <= 1.5, role/year errors <= 3, doubtful = 0.5. A numerical pass
does not clear unresolved source-correctness holds. This exception changes no
paper acceptance limit or final precision, recall or Stage 0–6 requirement.

**Native membership acceptance without LP additions** (first-ten closeout,
2026-12-23): a school whose native members come from reviewed sources rather
than a nonempty `labpage-additions.json.students` pool uses the explicit
`native_membership` acceptance kind. This is a separate audit output, never a
fabricated LP pool or LP acceptance SHA. The native producer must first complete
normal stages0–6 maintenance certification. The draw binds the exact new
`students.json` and `pis.json` bytes, the full native member/PI facts, the sealed
producer and its successful Slurm job. A read-only gate never rebuilds those
facts from source inputs.

`tools/native_student_acceptance.py draw SCHOOL --run-dir RUN --worker ACTOR`
persists one fresh fixed30 draw in the routed work artifact
`native-student-acceptance.json` (the whole population when fewer than30).
An unjudged draw resumes unchanged. Every prior student round, including LP
rounds, counts toward the same20-round owner limit; history is appended, never
replaced. A judged pool cannot be repeatedly sampled without a genuine native
population change. The distinct reviewer supplies every row in original order,
separate membership and role/year judgments, actual original URL/path/SHA256
bindings and explicit source-correctness holds. The same scaled limits apply:
membership <=1.5/30, role/year <=3/30, doubtful=0.5. A known incorrect claim or
source hold remains unapproved even if its numerical score is within the bar.

The normal `labpage_audit.record_round(spec)` dispatches
`kind: "native_membership"` to the native recorder; its spec has `school`,
`round`, `draw_sha256`, actual `reviewer` and `filled_by`, `source_holds`, and
`verdicts` containing `id`, `membership`, `role_year`, `evidence`, and
`originals: [{url, path, sha256}]`. Decisions are `pass`, `fail`, `doubtful`, or
`hold`. The reviewer must differ from drawer and source filler. No acceptance
or historical LP file is rewritten. A nonempty LP pool cannot be displaced by
this kind. Different native student or PI hashes invalidate the acceptance.
The separate final50 precision and stratified recall30 remain mandatory.

Roles and years in additions are only what the entry states: `role` / `years` are null with `role_basis` / `years_basis`
`none` when the entry does not state them (`entry_role`, `entry_years`); the build keeps undated students.

## Pass condition (per school)

1. Every PI in `pis.json` has a `lab_page` record with a status, a reason code from the vocabulary and at least one dated check.
2. Every lab whose page is found, or whose homepage is the lab page, has its `students` and `papers` sections audited
   (`page_status` / `pubs_page_status` not missing), or a section-level reason from the vocabulary.
3. No paper is `not_yet_resolved`, and no student is `evidence_not_in_build` without a note.
4. `genuinely_missing` students and papers are each at most the whitelisted share (`docs/evidence-whitelist.json`,
   key `labpage_genuinely_missing`; 0 once the additions are wired), and every one of them is in `labpage-additions.json`.
5. A hand check of at least 20 random proposed additions per school (both kinds) is recorded in the school's report with its
   error count; additions do not go into the build before it.

## Per-school adapters

| school | adapter | status |
|---|---|---|
| princeton, mit | the reviewed plan modules (`plan_<school>.py`: people pages, Wayback history, reviewer drops, per-page publication specs), re-run through `lpauto`'s own rules with every disposition kept | princeton audited 2026-10-30 |
| cmu | `adapter_plan`: `labpage-evidence.json` `people_pages` (live and Wayback) and `pubs_pages`; strict re-parse | |
| epfl, berkeley | `adapter_plan`: `labpage-evidence.json` pages, publications pages from `labpage-pubs.jsonl.gz`, reviewer overrides in `labpage-tools-epfl-berkeley/manual_pages.json` | |
| stanford | no evidence file: `labpage-tools-stanford/decisions.json` pages seed the discovery of every lab | |
| michigan | `adapter_plan` over the Michigan pass's `labpage-evidence.json`; discovery for every other lab under the charter's host policy (`schools/michigan.toml`: Deep Blue, news.umich.edu, record.umich.edu never used, Wayback included; umich.edu hosts read only from Wayback `id_` captures) | |

Every school's charter host policy is applied to every fetch (`school_config.host_use`: `none` is refused, live or
Wayback; `wayback-only` is read from Wayback `id_` captures only). When `pubx` finds no entries on a publications page the
school's earlier parse of that page (`labpage-pubs.jsonl.gz` rows) stands in, flagged `from_prior_parse`.

## Template readers (ROADMAP P2 #27, 2026-11-02)

`tools/lp_templates.py` reads Google Sites, WordPress and al-folio/Jekyll pages by their DOM: a heading element (or a bold /
colon-terminated sub-label, or a bare text label such as `Postdocs`) and the entries under it (list item, table row, card,
column, paragraph). `labpage_audit.apply_template_reader` uses it conservatively: the DOM heading and entry replace the flattened
reading only when one person has the element, the entry text itself states no role (a role in the entry, `MS Student UM EECS`,
wins) and the DOM gives a role or the flattened reading gave none. `LP_TEMPLATE_READERS=0` turns it off. Measured on the 156
template-page rows of the Stanford, CMU and Michigan additions (Berkeley's are role-withheld): the unconstrained DOM reading changed
the role of 19 rows and was net negative by hand (2 better, 6 worse; it dropped roles stated in sibling text), the conservative
rule above keeps the 2 gains and none of the losses; membership is unchanged (the readers set section and role, not who is
listed). Used in further rounds only as part of the normal rule set.

## Recorded doubts

- **EPFL, Dario Floreano, "Tesla's problem: overestimating automation, underestimating humans"** (2018, DOI 10.64628/ab.erpghjxak):
  doubtful in three samples (EPFL paper rounds 1, 2 and 3). It looks like a comment piece, not a research paper; the DOI prefix is
  unusual and its metadata is not in OpenAlex as a typed article. If the publisher record shows a comment or editorial type, the row is
  `not_a_paper` and leaves the EPFL papers (28 rows) as a subset; it counted 0.5 in each EPFL paper round and is not a membership
  question. Decision pending a look at the publisher record.

## Open repairs (2026-11-02)

The lab-page work stops here for the November release. Two repairs remain open for the owner to revisit:

1. **Older-lab test.** The undated-name rule (an explicit current marker is needed in a lab older than the window) keys on the PI's
   first period year, which is 2016 for PIs whose earliest capture is the window start (Grossmann, Tai-Sing Lee). Those labs are
   treated as new and their undated alumni and visitors pass (CMU round 6).
2. **Stale-page footer year.** A page whose latest year is before 2016 (a footer such as `Copyright 2012`) is a stale page even when
   captured later; its 'current' students are pre-window (Stanford round 6, Olukotun).

## Per-PI website register

`tools/lab_websites.py build <school> --out <file>` consolidates the audit into
one record for every current `pis.json` PI. Missing audits remain `pending`;
an empty check list is not an absence reason. Websites need a capture hash,
a discovery source and dated source checks. Sites at another institution count
as a documented reason, not as this school's website. Each record preserves
actual check URLs, dates and results. Absence reasons describe the recorded
search/access outcome and do not prove that a website does not exist.

`--refresh-discovery` uses already-captured discovery pages to refresh only the
website fields. It makes no network requests and does not approve students or
papers; these retain their previous review status, or `pending_review`.
`--require-complete` exits nonzero if any PI still lacks a documented website or
reason. `--require-official-provenance` also requires a recorded official profile
link to each selected website. A DBLP/ORCID lead or older prior-pass label remains
visible as `official_link_status: not_recorded` until that link is documented.
Generated registers are audit outputs, not student-admission evidence.

Stage 3 checks the register (or consolidates an existing audit) against every
census PI, not just rows already in the register. It requires an official
profile-to-website link for website records and dated evidence for negative or
access-limited outcomes. Registers older than the PI build must be refreshed.
`reason_type` distinguishes `pending_archive`, `access_blocked`,
`site_unavailable`, `other_institution`, and `search_no_eligible_site`.
`--enrich-official-links` recovers exact outgoing links from cached official
profile HTML, preserving its hash and check date; it performs no requests.
`site_retired_archive_redirect` (EPFL, 2026-11-15; reason_type `site_unavailable`): the PI's fetched profile links a host whose `robots.txt` answers
a dated 302 to the school's own archive host (archiveweb.epfl.ch); the observed target is quoted, the archive is never fetched.
Archive-dependent outcomes remain documented but incomplete, and fail stage 3.

For bounded live-first discovery, pass `--live-first` to `labpage_audit.py discover`.
Both archive CDX and playback use cached bytes only; missing archive requests
are recorded as `wayback_deferred`. A transport guard also stops live redirects
to archive.org before sending them. Named-agent robot restrictions and charter
`none` policies apply to the original target of CDX/playback as well.
Live-first batches share a persistent refusal list at
`rate-stamps/labpage-live-denials.json`: recorded HTTP 403/429 responses prevent
later network requests to that host, including from a new process. Existing
captured bytes remain usable where the source policy permits. A prior-pass URL
without a stored capture is checked instead of being silently skipped.

### Recall lists with unresolved school membership or individual PI attribution

A visible international lab roster is not automatically a list of the PI's
members at the target school. Preserve individual uncertainty when the actual
source spans institutions or leaves a historical school episode unresolved.
This concerns **lab membership or hosting**, not a requirement for a degree from
that school or for sole advising. An explicitly hosted visiting doctoral student
or a source-proven student collaborator remains an eligible member. Missing an
individual school label on an otherwise clear sole-school roster is insufficient
grounds for a hold. Sparse faculty listings alone do not establish a departure.

A retained native row whose every relation is explicitly
`unverified_legacy_context` is provenance only: its name and aliases receive no
recorded-member credit in recall. A separate supported relation on the same row
still permits credit. This does not change ordinary generic lab membership,
name matching, source eligibility or any recall threshold.

New `student_recall.py draw` worksheets carry `scope_hold_schema: 1`. An entry
may carry a `scope_hold` object with:

- `reason`: `school_unproven`, `pi_school_window_unproven`, or
  `pi_attribution_unproven`;
- `note`: the individual unresolved membership or appointment context;
- `source`: `{url, sha256, quote}` naming the person on an admitted captured page;
- `role_source`: the same evidence fields for the actual current role context;
- `context_source`: the same fields for the relevant mixed-school or career context.
- `time_source`: those evidence fields plus `kind` and integer `year`.

Time kinds are `current_section` (year from the original archive timestamp or
stored live capture), `historical_episode` (a named former/completed/end context
with its literal year), and `authored_snapshot` (an actual document-date assertion,
not a publication reference or footer copyright). A current source cannot be
relabelled alumni or backdated to avoid doctoral potential. Role evidence must
refer locally to this person: a neighbor's master's/staff label cannot establish
their role. Historical time must use the same original document and named
role/episode fragment, with a local former/completed cue and the episode's end
year. An authored date must belong to the role's original document and associate
the year with actual date tokens, rather than a publication or citation clause.
The independent reviewer checks heading, episode and as-of scope.

`capture_observation` is a conservative fallback for a literal source whose
separate alumni heading and person/date entry cannot supply a single narrow
episode proof. Its year is the original capture year, not an episode or end
year. It always retains possible current-PhD potential regardless of that year;
only an independently supported local non-PhD role can remove that potential.
Use the narrower historical proof when the original supports it. All time kinds
must bind the same URL and hash as the role proof. An old admitted page cannot
backdate a role quoted from a different current document. Archive years come
from actual `web.archive.org` URLs, not a similarly named publisher path.

All four fragments must match retained original bytes and the PI's admitted captured
pages. The independent reviewer reads the complete relevant sections, checks the
role and time context, and verifies that explicit school hosting was not held.
An uncertainty hold cannot also claim a positive outside-school exclusion.

`pi_attribution_unproven` represents a different unresolved fact: a readable
shared roster establishes the person's school membership, but does not name
the sampled PI as their individual adviser or co-adviser (R-STU-33). Known
school hosting is preserved; it is not relabelled as unknown school or time.
This reason additionally requires:

- `pi`: the exact actual parent `sample[].pi`, checked by the evaluator;
- `faculty`: at least two `{name, quote}` objects, naming that sampled PI and
  another distinct faculty member with a local professor, reader or lecturer
  title. A bare `Dr`, neighboring role or free-form assertion is insufficient;
- all four source proofs on the **same URL and original hash** as the student's
  role; the context quote must include the literal shared-roster heading
  (`People`, `Team`, `Members`, `Faculty` or `Academic Staff`) and both local
  faculty quotes. Other-document and cross-host faculty proofs are refused.

The sampled PI's source name must match the actual parent name exactly, with
only omission of canonical middle initials allowed. Student nickname/fuzzy
matching is not used. Two middle-initial variants cannot manufacture a second
faculty member. The validator also reads the complete visible original, beyond
the filler-selected quotes, and refuses an explicit local clause assigning this
person an adviser/supervisor, including another faculty member or a third named
adviser outside the selected faculty proofs. Such a refusal asserts neither
sole/exclusive advising nor an exclusion: preserve those positive source facts
for separate normal disposition. A neighboring student's adviser or a coauthor
reference is not this person's advising clause. Explicit sole-PI context also
refuses the shared-roster hold. The independent reviewer must still
verify that the faculty are actual roster members and no individual advising
assignment was omitted; automatic text checks do not establish a new relation.
A clear sole-PI roster or row naming the sampled adviser must be assessed under
normal membership rules, not moved into this hold. Existing school/window holds
still reject explicit current target-school hosting.

The canonical worksheet shape is
`schemas/student-recall-check.schema.json`; retained-byte, parent-PI, shared
context and source-time semantics are checked by `student_recall.py`. This is
an optional representation within `scope_hold_schema: 1`; legacy records without
the new reason keep their existing validation and measurement. It does not
activate a new hold on a previously certified worksheet or replace the normal
fresh draw, source fill and independent review after a rule/build change.

Held names remain visible and count once against the **existing 20% X cap**,
with no outside-school exemption. They do not become confirmed school omissions or
admissions in R1. A possible current PhD contributes to R2's denominator with
zero credit, even if a same-name record exists. The captured role context is
used independently of the filler's role label; generic current-student ambiguity
remains possible, while explicit completed credentials or non-PhD roles do not
alone establish current PhD study. Existing declared current-PhD potential is
also retained conservatively.

If every placeable name of a physically read roster is scope-held, the PI counts
as unverifiable for U, not as a verified empty school roster. Its observed
potential current-PhD count remains in the imputation basis, and its denominator
cannot be replaced with a smaller mean. Moving a fixed source population into
uncertainty cannot improve R2. R1, U, R2, Z and X thresholds are unchanged.

Old freeform `hold` notes retain their original interpretation. Do not retrofit
new fields onto a signed failed worksheet: preserve it, complete the source
repair batch, rebuild, and draw a fresh bound worksheet under the new rules.
