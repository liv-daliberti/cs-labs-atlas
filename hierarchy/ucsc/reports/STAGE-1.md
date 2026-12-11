# UC Santa Cruz (ucsc): stage 1 report, 2026-12-10 (task UCSC-S1-1210)

Gate: `atlas stage-gate ucsc 0 1` passes (stage 1: 1 department, 4 reviewed gap years, `roster_years_open` 0); gap closing below.

## Departments and slots
One department, CSE (full). Stage 0's roster URL (engineering.ucsc.edu people page) is right only from 2021-09; before that the Baskin School site was soe.ucsc.edu, and until 2017 Computer Science and Computer Engineering were separate departments. The engineering `/people/` page was a leadership hub with no roster until about 2022-10; the roster then lived at `/faculty`.

| slot | URL era | format |
|---|---|---|
| CSE faculty (Baskin) | soe.ucsc.edu/departments/computer-science/people/faculty (to 2018-12-12); .../computer-science-engineering/people/faculty (2018-12-13 to 2021-09-22); engineering.ucsc.edu/.../computer-science-and-engineering/faculty (to 2022-10-01); .../people/ (from 2022-10-02) | `ucsc_cse_any` |
| CE faculty (Baskin, predecessor) | soe.ucsc.edu/departments/computer-engineering/people/faculty (2016-2018; owner accepted) | `ucsc_cse_any` |
| CSE faculty (school directory) | soe.ucsc.edu/people/faculty (2016 to 2021-09; all departments, reduced to Computer Science / Computer Engineering titles) | `ucsc_soe_schoolwide_cse` |

Formats: Drupal 7/8 `ul#soe-people-directory-list` (name link, title list items only; e-mail, phone, room, interests dropped) and WordPress cards (`h2#faculty`, `div.section-item.h-card`, `Title` row). Fixtures in `tests/test_ucsc_listing_formats.py` (5 tests, excerpts of stored captures with contact replaced). Entries per era sample: CS 2016/2017 37/36, CE 34/34, CSE 2019/2020 57/60, engineering /faculty 2022 64, cards 2025/2026 80/81. No pager markup on these pages.

## Chain
Jobs 32811182-32811187 (first chain; link 1 timed out and resumed, link 2 completed, unplanned 0), then 32812414, 32812415 after the truncation fix below. `plan_fetch.py ucsc --check`: unplanned 0.

## Rows and distinct people (listing_rows: 1,670 rows, 193 distinct names)
| year | H1 | H2 | distinct |
|---|---|---|---|
| 2016 | school list 67 | CS 37, CE 34, school 67 | 74 |
| 2017 | partial (catalog 54) | CS 36, CE 34, school 62 | 71 |
| 2018 | unresolved | CSE 59, school 60 | 63 |
| 2019 | 59 | 56 | 65 |
| 2020 | unresolved | 60 | 64 |
| 2021 | 62 | 65 | 71 |
| 2022 | 64 | 65 | 66 |
| 2023 | partial (46, truncated) | 70 | 70 |
| 2024 | 73 | 76 | 114 |
| 2025 | 80 | 82 | 85 |
| 2026 | 81 | 79 | 84 |

2024's 114 distinct names are name-form changes, not new people: 2024H2 lists full legal names ("Alexander Lee Wolf", "Daniel Juon Fremont") where H1 has "Alexander Wolf", "Daniel Fremont" (35 of 2024H1's names recur in 2025H1 versus 76 of 2024H2's). Stage 2 must merge them.

## Robots, soe.ucsc.edu (D-0141)
Live robots.txt is unreachable from the cluster (hosts.json `probe_result` disallowed, status -1), so the host stays wayback-only. Archived robots.txt read through the project kit (`wb.cdx` + `fetch_capture`): 2016-01-01, 2017-01-02, 2018-01-01, 2019-01-04, 2020-02-08 and 2021-02-23. Each has one group, `User-agent: *`, `Crawl-delay: 10`, and the Drupal default disallows (/includes/, /misc/, /modules/, /profiles/, /scripts/, /themes/, install and admin paths, /search/, /user/...). No group names ClaudeBot, anthropic-ai, Claude-Web, Claude-User, Claude-SearchBot, HomogenizingScienceResearch, faculty-listing-archival-research or any other AI crawler, and nothing disallows /people or /departments. The 2020 and 2021 captures (exact-URL CDX, 2021 filtered to status 200) are the same 2,189-byte file as 2017-2019. engineering.ucsc.edu live robots: allowed, Crawl-delay 30 (stage 0).

## 2023-2024 engineering /people/ captures: truncated at the source
The stored bodies are exactly 1,048,576 bytes with no closing `</html>` for 2023-03-25, 2023-10-02 and 2024-10-03 (ends mid-alphabet, 43-47 of about 70 people). The pipeline is not the cause: 2025 and 2026 captures of the same page decompress to 1.9 MB intact, and nothing in `school_web.py`, `wb.py` or `discover_listings.py` caps at 1 MiB. The archived record itself is cut (the CDX compressed length for the cut captures, about 420-510 KB, is far below the 700-930 KB of the complete ones). Fix: `ucsc_baskin_cards` returns nothing when the body has no `</html>`; `replan.py ucsc "CSE faculty (Baskin)" ok` then `run_school.sh`. The planner moved to complete captures: 2023H2 2023-09-10 (70 people), 2024H2 2024-10-05 (76). 2023H1 has no other 200 capture, so it is a recorded gap. 2024H1 (2024-03-09, 73) was already complete.

## Pre-2021H1 coverage: school-wide list against department pages
Overlapping half-years (2016H2, 2017H2, 2018H2, 2019H1, 2019H2, 2020H2, 2021H1) agree within 1-9 names: the department pages list 1-9 people the title-filtered school list lacks (Computer Engineering faculty only on the CE page in 2016-17; Guthaus, Kolaitis; Wiberg, Munday), and the school list has 0-4 the department pages lack (Westphal, Ardestani, Ferguson, Yanik, Chan: ECE/Technology-management titles that mention computer engineering). The school list is therefore a good fill-in, not a replacement; stage 2 must read titles, not slot membership.

## Gap closing (owner 2026-12-10: no accepted gaps), task UCSC-S1GAP-1210, branch agent/ucsc-s1gap
Open before: 2017H1, 2018H1, 2020H1 (no capture of any CS/CE/CSE/school faculty URL) and 2023H1 (only capture truncated). 2016H1 is covered by the school-wide list.
After (current, 2026-12-11): 2017H1, 2018H1 and 2023H1 PARTIAL; 2020H1 PARTIAL with 1 of 68 adjacent-roster people (profile evidence; no further source known, see Step 5 below). `stage-gate ucsc 0 1` passes (roster_years_open 0, reviewed_gap_years 4).

| Half | Status | Evidence | Names |
|---|---|---|---|
| 2017H1 | PARTIAL | registrar 2016-17 General Catalog, Teaching Staff page, Wayback capture 2017-05-06 (inside the half) | 54 CS/CE of about 70 (41 on the 2017H2 roster of 71) |
| 2018H1 | PARTIAL (2026-12-11, see PDF round) | 2017-18 General Catalog Teaching Staff page, archived only from 2018-12-13; staged as an academic_year source | 54 (same names as 2016-17) |
| 2020H1 | PARTIAL, 1 of 68 (profile evidence; the 2019-20 PDF prints no faculty list) | the 2019-20 catalog PDF (Wayback copy cut at 1 MiB; live copy read under the owner's CDN ruling) has no faculty list; one archived profile page (Ethan L. Miller, 2020-03-10) | 1 |
| 2023H1 | PARTIAL, truncated | the archive-cut 2023-03-25 capture of the engineering people page (slot "CSE faculty (Baskin, truncated archive copy)", format `ucsc_baskin_cards_truncated`) plus the 2022-23 catalog faculty list | 46 of about 70 (all 46 recur in 2023H2's 70); catalog 63 |

2023H1 mechanism: the main slot's format still rejects a cut body (so 2023H2 and 2024H2 come from complete captures only). A second slot with its own format, restricted to 2023H1, reads the whole cards before the cut and drops the last, possibly split, card. Rows: 1,670 to 1,716 (+46). The slot name carries the "truncated" flag; no shared tool was edited. Fixture: `tests/test_ucsc_listing_formats.py` (6 tests). Chain: job 32819521 (plan + captures, complete, unplanned 0); `ucsc-gap-chain.txt`.

Ladder log (2026-12-10):
- Step 1. Exact-URL CDX (scheme, www and slash fold into one key) of every CS, CE, CSE and school faculty/people URL and variant: nothing new in the open halves. Captures read: soe.ucsc.edu/people 2020-04-15 (a hub that shows an error list instead of people) and the CS people landing 2017-06-18 (chair, directors, staff). Computer Science and Computer Engineering were separate departments until the first CSE pages (2018-12-13); the CE page's last landing capture is 2018-06.
- Step 2. No archived faculty-by-research-area page on soe.ucsc.edu (0 captures of /people/faculty-research-areas, /research/faculty-research-areas); cse.ucsc.edu people URLs: 0 captures.
- Step 3. The registrar's HTML General Catalog (registrar.ucsc.edu/catalog, one Teaching and Administrative Staff page per edition, every entry "Name, College (year of arrival)" then "Title, Department") is the dated source. Editions 2016-17 and 2017-18 were read; the 2018-19 edition is still shown on 2019-12-12 (programs-courses/faculty/cmps.html), so no HTML 2019-20 edition exists. catalog.ucsc.edu has a faculty list from 2020-21 (CSE 55) and 2022-23 (CSE 63, "verified as of June 24, 2022", read live), none for 2019-20; its Wayback captures start 2020-09. The registrar's live PDFs of past editions (registrar.ucsc.edu/files/2025/08/YYYY-YY-General-Catalog.pdf) redirect to bpb-us-w2.wpmucdn.com, whose /robots.txt answers AccessDenied: the kit refuses it and it was not read (a robots ruling by the coordinator would open 2017-18 and 2019-20 PDFs; the ruling came 2026-12-11, next section).
- Step 4. Not applicable (no JSON behind these lists).
- Step 5. Needed for 2018H1 and 2020H1 if the edition-dating feature does not land: archived soe.ucsc.edu/people/<id> profile pages for people listed in the adjacent halves.

Dated-evidence manifest `hierarchy/ucsc/reviewed/dated-evidence.json` (reviewed file, exists only on this branch; entry quotes verbatim in the stored page, names without contact data): 3 sources, CSE, one per edition (2016-17 capture-backed for 2017H1, 54 entries; 2017-18 capture-backed academic_year 2017-2018, 54; 2022-23 live copy academic_year 2022-2023, 63). It counts in the gate only with the dated-evidence tooling of agent/profile-evidence (the ASU note on `DATA_FILES` and PDF text applies; these sources are HTML). `.gitignore` allows the file. Names are printed "First Last" for the HTML editions and "Last First" for the 2022-23 table (the quote must contain the name verbatim); stage 2 must flip the latter.

Robots (D-0141): registrar.ucsc.edu live robots.txt: one `*` group (/wp-admin/, Crawl-delay 30) plus named non-AI bots, no group naming our crawler; archived robots.txt 2017-05-04, 2018-05-02 and 2019-11-14 (kit): one `*` group (cgi-bin, css, php-bin, private, test, weblog; Crawl-delay 5), none names us. catalog.ucsc.edu live: `*` disallows /sitecore/ only. Hosts added to the charter as `live` (registrar.ucsc.edu, catalog.ucsc.edu), `school_hosts.py ucsc` run (11 hosts, 0 inconsistent). bpb-us-w2.wpmucdn.com: added 2026-12-11 (next section).

Overlay: `listing_rows` and the gate were run with `CS_ATLAS_SCHOOLS_TREE=scratch/onboard44-s1-1210/ucscgap-schools-tree` (derived and listings copied, `reviewed` pointing at this worktree), so nothing derived was written to the shared schools/ucsc tree. The chain wrote plan rows and captures to the shared captures databases (normal chain output). After landing, re-run `listing_rows.py ucsc` and the gate on main.

## Registrar PDF round (2026-12-11, task UCSC-S1GAP2-1211, branch agent/ucsc-s1gap2)
Owner ruling 2026-12-11 (docs/host-rulings.json, bpb-us-w2.wpmucdn.com): robots.txt statuses 301 and 403 are read as no rules, only for /wordpress.ucsc.edu/dist/e/242/files/*.pdf; 30 s between requests, each PDF stored once, stop on 401/403/429 or a challenge. Status note: the CDN's robots.txt answers HTTP 301 (Location /404.html) with an AccessDenied XML body (BunnyCDN); earlier notes said "AccessDenied" without the status. The first attempt (before the 301 was added to the ruling) fetched nothing.
The registrar page registrar.ucsc.edu/calendars-resources/general-catalog/ links `/files/2025/08/YYYY-YY-General-Catalog.pdf` for every edition 2003-04 to 2025-26; each answers 302 (stored as a redirect receipt) to the CDN path `.../dist/e/242/files/2025/08/...`. Fetched through `school_web.live` (min_delay 30), 8 requests, no refusal, no challenge: 2016-17 10.5 MB, 2017-18 12.5 MB, 2018-19 12.9 MB, 2019-20 16.2 MB, all `application/pdf`, body starts `%PDF-`.

| PDF | Content | Half-years | Result |
|---|---|---|---|
| 2016-17 | Teaching Staff list (verified as of 2016-07-31), 58 CS/CE names | 2016H2, 2017H1 | 2017H1 PARTIAL 58 (was 54 from the HTML capture; 9 names the HTML lacked, 5 it had that the PDF title line does not show) |
| 2017-18 | Teaching Staff list (verified as of 2017-07-31), 58 CS/CE names | 2017H2, 2018H1 | 2018H1 PARTIAL 58 (a live, dated copy; the 54-name Wayback HTML source also counts) |
| 2018-19 | program faculty lists with research interests, no Teaching Staff page | 2018H2, 2019H1 | not entered: both halves already have rosters |
| 2019-20 | web-catalog print, no Teaching Staff page and no program faculty lists (pdftotext: no Abadi, Alvaro, Kuper, Getoor, Flanagan) | 2019H2, 2020H1 | nothing: 2020H1 stays UNRESOLVED |

Manifest: two new sources, `catalog_pdf_teaching_staff`, url = the CDN URL, sha256 + fetched_at of the stored PDF, `date_text` "2016-17 General Catalog" / "2017-18 General Catalog" (printed in the running header), entries with `quote_parts` (the printed name line and the title line, verbatim in `pdftotext -layout`; no contact data). The names the HTML missed are real CS/CE faculty (Flanagan, Helmbold, Kolaitis, Long, Larrabee, Schlag, Varma, Pease, Ferguson).
Overlay run (`listing_rows --out` scratch, `gate1_on_coverage.py`): 2,236 rows, 520 dated rows, 293 distinct CSE names; gate 1 bad_items [], roster_years_open 0, roster_years_partial 0, dated_evidence_halves 9 (2016H2, 2017H1, 2017H2, 2018H1, 2022H2, 2023H1). Host `bpb-us-w2.wpmucdn.com` added to the charter (use live, probe = the 2017-18 PDF URL).
2020H1 ladder: steps 1-4 done (no capture, no other page, the PDF edition has no list, no feed); step 5 (profile evidence, Jan-Jun 2020 `soe.ucsc.edu/people/<id>` pages) is the only route left and has not been run.

## Step 5 for 2020H1: archived profile pages (2026-12-11, worktree ucsc-s1gap3)
Charter `[departments.profile_evidence]`: halves 2020H1, adjacent 2019H2 and 2020H2 (68 people), links = the rows' `profile` field (`www.soe.ucsc.edu/people/<id>`), format `ucsc_soe_profile` (h1 name + `#edit-title` item; e-mail, office, research and student blocks never read; fixture from the 2019-01-05 capture of /people/palvaro in `tests/test_ucsc_profile_format.py`). Slurm job 32836366 (59 min limit, 4G, 1 CPU, max 120 requests) completed in 25 min: exit 0, 6 Wayback requests, plan `nocapture` 67, `ok` 1. The one capture: Ethan L. Miller, 2020-03-10 (www.soe.ucsc.edu/people/elm, titles Professor and two chairs/directorships). The others have no 200 capture in Jan-Jun 2020 (Wayback crawled these pages in 2019-12 and again in 2020-08).
Robots (D-0141): live `www.soe.ucsc.edu/robots.txt` answers 301, none of our groups; archived robots 2020-10-13 and the latest (2021-06-09): one `*` group, no group of ours (earlier years 2016-2021 read on 2026-12-10, above).
Overlay result: rows 2,237 (one profile row), coverage `profile evidence H1: partial (1 of 68 adjacent-roster people found)`, gate 1 bad_items [], roster_years_open 0. **2020H1 is covered-partial on paper only: 1 of about 68. No further route is known; it needs an owner decision (below).**

1. Computer Engineering 2016-2018 slot: accepted. 2. UC Observatories and QB3 remain as in STAGE-0. 3. The CS/CE merger date (first CSE pages 2018-12) rests on captures only.
