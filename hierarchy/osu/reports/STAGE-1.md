# The Ohio State University (osu), stage 1: sources and captures

Date 2026-12-10. Branch `agent/osu-s1` (not landed). Task OSU-S1-1210. **Stage 1 FAILS gate 1 by design**: the one computing department (CSE) has no roster source on a host we may read, and the owner chose to build partial evidence only. No chain was submitted: there is no slot to capture.

## Departments and slots
- CSE (College of Engineering, Columbus) is the only `[[departments]]` entry. ECE and Statistics are `[[affiliated_units]]` with no slots (stage 2).
- The stage-0 slot `cse.osu.edu/people/faculty` was removed: cse.osu.edu is `use = none`. CSE has no `[[departments.listings]]`; `listing_gaps` records every year 2016-2026 (2016-2022 UNRESOLVED, 2023-2026 PARTIAL planned: dated Trustees evidence, not yet built).
- Formats and fixtures: none written (nothing to parse).

## Ladder log (what was tried, in order)
1. **cse.osu.edu and ece.osu.edu.** Live robots.txt names ClaudeBot and anthropic-ai with `Disallow: /`; archived 2025 the same. Archived 2016, 2019 and 2022 name no Claude group (2016 and 2019: Crawl-delay 10, Drupal path disallows). Owner ruling 2026-12-10: the bar is not year-keyed; use `none` for every year; www.cse.ohio-state.edu and web.cse.ohio-state.edu (301 to cse.osu.edu) are the same site. Nothing read.
2. **engineering.osu.edu.** Live robots.txt (read by `school_hosts.py` 2026-12-10, HTTP 200; a plain curl had met a Cloudflare challenge on 403) names ClaudeBot and anthropic-ai with `Disallow: /`, so the host is `none` too. Before that was known, 3 Wayback captures of `/directory` (2016-07, 2020-05, 2024-03), 1 capture of `/people/panda.2` (2021-01), 3 archived robots.txt files (2016, 2020, 2024) and CDX listings were read. The coordinator purged all 7 captures and 17 CDX rows from the capture store on 2026-12-10 and added the host to its `blocked` table; they are not used. Archived robots verdicts, recorded as text only: 2016, 2020 and 2024 (HTTP 200) hold only `User-agent: *` with /user/* disallows (Crawl-delay 10 in 2016 and 2020), no Claude group. What the pages showed: `/directory` was a search form to 2020 and from 2024 a surname-sorted list of all college staff (name, department, no rank), with page=N captures fragmentary (at most 19 of about 125 pages in a month); person pages printed "Professor, Computer Science and Engineering", captured 2021-2024 only (1,822 URLs in CDX).
3. **catalog.osu.edu** (AWS WAF challenge; wayback-only): no archived page under `/colleges-and-schools/engineering`.
4. **Annual reports.** CSE annual reports (2006-2018 editions) sit on cse.osu.edu only (barred). None found on osu.edu or kb.osu.edu.
5. **trustees.osu.edu** (live robots allowed; archived 2019 and 2024 `*` only; Cloudflare challenge, so wayback-only). All 22 Certified Resolutions PDFs (2022-08 to 2026-05; list in `scratch/onboard44-s1-1210/osu_trustees_certified.json`) were fetched from Wayback and read with pdftotext. Two are scanned images without text (2023-07 signature copy, 2024-03 combined), 13 text PDFs hold no counted CSE entry, and 7 sources hold 15 counted entries (appointments of chairs, promotions, clinical reappointments, emeritus) printing the Department of Computer Science and Engineering. Faculty professional leaves are not counted. The manifest is `hierarchy/osu/reviewed/dated-evidence.json` (Wayback receipts: capture_url, wayback_timestamp, sha256; date_text is the printed `The Ohio State University <date> Board of Trustees` header). 2016-2019 minutes were only sampled: entries print `College: Engineering`, not the department, so they cannot evidence CSE.
6. **OSU Find People** (www.osu.edu/findpeople): a search form, no roster page archived.

## Result by year (listing_rows on the overlay: 15 dated rows, 14 distinct people)
- 2016-2022: UNRESOLVED (no readable source names CSE faculty).
- 2023 H1 partial 4 names; 2023 H2 partial 3; 2024 H1 partial 2; 2024 H2 partial 1; 2025 H1 partial 1; 2025 H2 partial 3 distinct names (Atiq appears twice). Partial means dated personnel actions, never a roster.
- 2026: UNRESOLVED (the March 2026 resolutions hold no counted CSE entry).
- Gate: stage 0 pass; stage 1 fail (`CSE: no roster source in any window year`), by design.

## Owner questions
1. Because engineering.osu.edu is barred like cse.osu.edu, OSU has no complete or profile-level roster source. Recommendation: accept the Trustees 2023-2025 partial halves, leave the rest UNRESOLVED, and do not advance OSU to stage 2 on CSE rosters.
