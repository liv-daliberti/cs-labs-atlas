# University of Utah (utah), stage 2: faculty census

Date: 2026-12-11. Branch `agent/utah-s2` (not landed). Gate: `atlas stage-gate utah 0 1 2` **pass**.

## Census
- Listing census (Kahlert School of Computing): 152 persons, 89 PIs (all ladder faculty). Accepted CS-related additions of other units: 53 (person records in `collection.json.gz`, 205 people in total). The builder keeps additions out of `census-faculty.json` by design.
- Candidates: 181 (110 DBLP affiliation, 43 OpenAlex rule at first review; the rest are listed-unit candidates). Decisions: accepted 53, census_alias 3 (Kirby, Sadayappan, van der Merwe, through reviewed DBLP identity overrides), research_or_other_rank 3, faculty_not_computing 1 (Knudsen: 13 of 72 school works DBLP-indexed), excluded_unresolved 121 (all `no_source_covers_window`).

## Units
- Searched: ECE, SCI, MATH, BMI, ME. Owner D-0147 (applies D-0066): `[census] unit_wayback_years = [2016, 2019, 2022]`, live page for 2026; unsampled years are listing gaps.
- Era URLs added: MATH `www.math.utah.edu/people/faculty.html` (the `/people/` index is a link page), BMI `medicine.utah.edu/dbmi/people/faculty/` and `/faculty`, SCI `www.sci.utah.edu/people.html`.
- Remaining shells: SCI people.html and BMI faculty captures print names without titles; MATH 2019 and 2022 are JavaScript shells. These are listing gaps, so faculty of these units were admitted by per-person hand evidence (live directory pages, University of Utah profile pages) in `cs-related-hand.json`.
- Units re-queue pitfall: `stage-gate --run --submit` snapshots main's HEAD; a worktree charter needs `--from-worktree`.

## Audit
- Seed b231608d6c08, population 123 at the draw, sample 50; reviewer claude-utah-s2-reviewer-1: 48 pass, 2 fail (Eric G. Poitras, Jonathan R. Nebeker). Both fixed (accepted, share test passes: Poitras 9 of 32 DBLP-indexed, share 0.28; Nebeker 7 of 22, share 0.32), population now 121; no redraw (2 failures is within the limit).
- Reviewer notes: `faculty.utah.edu` is robots-disallowed for the kit (so profile pages there are not fetchable; `profiles.faculty.utah.edu` and department pages are); `page.py` needs `PYTHONPATH=<worktree>/tools`.

## Owner questions
- None. Stage 4 must pin periods: Yang (Civil Engineering) 2017-2022 only (adjunct since August 2022), Chun Yuan until emeritus (2 Sep 2025), Chenglu Li from 2023, Joseph Finkelstein from 2023, Nebeker's appointment dates.
