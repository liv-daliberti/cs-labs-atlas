# University of Chicago, stage 4: periods

Date: 2026-11-03. Gate (`atlas stage-gate uchicago 4`): **pass** (124 PIs: 102 contiguous listings, 10 reviewed periods, 12 gaps reviewed as unproven).

## What was done
- `periods_school.py fetch|extract|gaps|extend` (jobs 32085593-32085596, Wayback pace and robots rules): 7 PIs got reviewed periods from dated captures closing their gap years.
- 12 PIs keep a gap year no dated evidence closes, recorded as `unproven_years` + `why_unproven` in the school's override file (R-PAP-01: papers of those years stay outside the appointment):
  11 CS PIs for **2017** (the only 2017 capture of the CS directory is page 1 of a paged list, 5 of about 45 people; later pages are archived only from 2019), James A. Evans (2021-22), Shmuel Weinberger (Mathematics 2022).
- Overrides live in `hierarchy/uchicago/reviewed/census-overrides-school.json` (friction 31), not in the shared tracked file.

## For the owner
- The 2017 gap is the main judgement: these eleven were listed in 2016 and 2018 and plausibly were faculty in 2017, but the project never infers appointments from roster years. Alternatives: accept as recorded, or find 2017 evidence (FPO lists, news).

## Owner decision (2026-11-03): the 2017 gap
No hand work. The 11 CS PIs keep `unproven_years` for 2017. The accuracy pass's rule R-PAP-28 (branch `agent/missing-papers`: bridge two open captures when the PI has school-affiliated works in every
year between) lands after the release and covers this case; **re-check the gate and these entries after it lands.** Stage 4 re-evaluated for the 139-PI census: gate pass (118 contiguous, 10 reviewed periods, 11 unproven gaps; Weinberger left the list).

## Source ladder (D-0143, 2026-12-11)
Gate 4 before: 9 UNRESOLVED PIs, 9 PI-years (all CS, all 2017). After: **3 PIs, 3 PI-years**. Nothing is marked accepted.

**Department-year CS 2017.** The CS directory table has one 2017 capture (2017-08-29), page 1 of 8 (5 of 39 faculty); the paged `people/` directory (2017-11-05) is page 1 of 261. Prefix CDX for `cs.uchicago.edu/directories` (2017-18) returns only that capture; `cs.uchicago.edu/people` (2017-18) returns 15 URLs, all 2018 but `/people/`. So no 2017 department roster exists in the archive; the year closes per person from dated pages on the university's own hosts (D-0148 "own pages count").

**Closed (6), each with a stored capture (sha256 in school-captures.sqlite):**
- Ketan Mulmuley: department profile `cs.uchicago.edu/directory/ketan-mulmuley`, 2017-08-25, "Professor, Department of Computer Science".
- Aaron Elmore: own page on `people.cs.uchicago.edu`, 2017-05-04, "Assistant Professor in the Department of Computer Science".
- Anne Rogers: own page, 2017-08-08, "Associate Professor, Department of Computer Science".
- John Goldsmith: own page, 2017-06-12, "Edward Carson Waller Distinguished Service Professor of Linguistics and Computer Science".
- Ian Foster: own site `ianfoster.org/wordpress/about/`, "a Professor at the University of Chicago ... affiliated with ... Department of Computer Science"; the capture was requested for 2017-06-01 and the page footer prints "(c) 2017", the Wayback capture 2017-06-03 (memento-datetime; the request used 20170601000000).
- Todd Dupont: Department of Mathematics faculty page, 2017-01-20, listed under "Professors" (his 2016 and 2018 CS listings give the joint title Professor, Departments of Computer Science and Mathematics). His own 2017 CS-host page names no title, so the Mathematics page is the evidence; the owner may prefer a CS-only source.

**Still UNRESOLVED (3), 2017:** Michael Franklin, John H. Reppy, Rick Stevens.
- Franklin: `~dmfranklin` is Diana Franklin, a different person; his own directory profile is first captured 2018-01-29. Reppy: `~jhr` 2017 captures are a frameset with no text. Stevens: no 2017 page of his on the university host in the stored CDX answers.
- Catalog step: the College Catalog 2017-2018 Computer Science page (captured 2018-11-29, sha256 ab695ebebfba3ef3a99ce84e6f9dac71164a90f5865f928605a3bff33683960b) lists courses and instructor names only, no faculty titles, so it proves no appointment. No archived Graduate Announcements faculty list was found.
- Step 4 (archived JSON): the Drupal 7 site had no JSON endpoint.

## Source ladder, leftovers round (D-0143/D-0148, 2026-12-11, task UCHICAGO-S4L3-1211)
Gate 4 before: 3 UNRESOLVED PIs (Franklin, Reppy, Stevens, all 2017). After: 0. No gap was accepted.
The 2017 CS directory is archived only as page 1 of a paged list, so no department list can name them. D-0148 appointment statements on UChicago's own pages instead place each person in continuous service across the single gap year (listed 2016 and 2018 onward):
- Michael Franklin: University of Chicago News faculty profile, "Joined UChicago faculty: 2016".
- Rick Stevens: University of Chicago News faculty profile, "Professor of Computer Science ... Joined UChicago faculty: 1999".
- John H. Reppy: own Department of Computer Science profile, "I have been a faculty member at the University of Chicago since the Autumn of 2002".
Each is a reviewed period starting at the first listing year (2016) with no end. Host added to the charter: news.uchicago.edu (live; robots allows `*`). All three pages were fetched live through the kit on 2026-12-11 and are stored in schools/uchicago/raw/school-captures.sqlite (table live).
Owner note: this reads "joined in X, listed again later" as continuous service. If the owner wants a dated 2017 listing instead, these three reopen.

### Coordinator ruling (2026-12-11)
Franklin, Reppy and Stevens are NOT closed: "Joined UChicago faculty: X" and "faculty member since X" on current pages are start dates without a dated rank span (D-0151), so 2017 stays UNRESOLVED for all three.
