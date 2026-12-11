# Monash University stage 1 (sources and captures), 2026-12-11

Gate: `stage-gate monash 0 1` PASS (the gate fails only on a department with no roster source in any window year). Every window year is still partial or open, see below; none is accepted.

## Departments and slots
One unit, Faculty of Information Technology (IT). ECSE stays affiliated (stage 2). Stage 0's slot (`/it/about-us/our-people`) is a leadership page only (about 11-12 people), so it is not a roster and was dropped.

| slot | URL | window | format |
|---|---|---|---|
| Find a researcher 2016-2019 | www.monash.edu/it/our-research/find-a-researcher | 2016-2019 | monash_find_researcher |
| Find a researcher 2020-2026 | www.monash.edu/it/research/find-a-researcher | 2020-2026 | monash_find_researcher |
| A-Z research staff | www.monash.edu/it/our-research/A-Z-research-staff | 2016-2019 | monash_az_staff |
| Research portal persons | research.monash.edu/en/organisations/faculty-of-information-technology/persons | 2019-2026 | monash_pure_persons |

Fixtures: tests/test_monash_listing_formats.py (real cards cut from captures 2016-12-09, 2019-07-19, 2020-04-06, 2021-04-19, 2022-05-09, A-Z 2017-04-28 and 2019-04-15). `is_paged` is wrapped at the end of listing_formats.py to read the script pager (`start_rank`) and the Pure `nav.pages ?page=N`. The three paged slots carry `partial_ok = true`: page 1 is kept as a PARTIAL source.

## Rows (distinct names per half, from rows.json)
2016H2 48; 2017 121/123; 2019 123/185; 2020 48/48; 2021 82/19; 2022 84/48; 2023 48/50; 2024H2 50; 2025 50/50. No rows: 2016H1, 2018, 2024H1, 2026. 410 distinct people overall. Titles: Find a researcher prints a honorific/rank prefix (Professor, Assoc Professor, Dr, Mr...); Pure 2021+ prints unit titles (Senior Lecturer...); A-Z prints none.

## Open years (UNRESOLVED, search logged in the charter's listing_gaps)
- No roster capture at all: 2016H1, 2018H1, 2018H2, 2024H1, 2026H2.
- Page 1 only (48 or 50 of 164-500 people): every other half. Find a researcher loads pages 2+ by script (Funnelback `_pure-search?start_rank=`, no 200 capture); Pure pages `?page=1..N` are not archived in those halves ("pages [1,2,3] of 4 not archived").
- Script-built, 0 entries parse: Find a researcher 2024H2, 2025H2, 2026H1.
- 2021H2: one capture says "19 researchers found" (truncated).
Ladder done: step 1 (CDX folds www/http; no variants), step 2 (Pure department pages probed: Human Centred Computing 2022H2, 2023H1, 2025H2; Data Science and AI 2025H1; 2019 units data-science-ai, computer-human-interaction-creativity, community-org-social-informatics; software-systems-cybersecurity, cyber-security-systems, it-education none; single captures, not added as slots), step 4 (Funnelback endpoint not archived). Not run: step 3 (Monash Handbook / annual reports need PDF/catalog work), step 5 (`profile_evidence` for people in adjacent halves; the best next step for 2016H1-2018, 2024-2026). Old Pure (monash.edu/research/explore/en/organisations/clayton-sch-of-info-technology(574a5586-6990-4145-9bb6-957ab8b0d939)/persons.html) has one 2017H1 capture.

## Robots (D-0141)
Wayback-only hosts: www.monash.edu (live robots 403) and research.monash.edu (live robots disallowed). Archived www.monash.edu/robots.txt 2016, 2018, 2020, 2022 read: only `User-agent: *` groups (Disallow on _edit/_admin/_nocache, Crawl-Delay 30), none names our crawler; later years sampled but not all fully read. Archived research.monash.edu/robots.txt 2019, 2021, 2023, 2025, 2026 read: `*` only plus (2025) GPTBot, ChatGPT-User, Google-Extended groups; none names ClaudeBot, anthropic-ai or our UAs; paths used are not disallowed.

## Chain
32831853-32831858 (links 1-6), 32835167-32835169, 32838437, 32838451 (32838452 cancelled). Last plan_fetch --check: 0 unplanned.

## Owner questions
1. Ladder step 5 (profile evidence) for the open halves, or step 3 (handbook/annual reports)? Recommend step 5 first.
2. FIT as one full unit (stage 0 question); recommend yes. No founded_year proposal: FIT's formation year was not evidenced here.
