# Penn State (psu), stage 2: faculty census, candidates, review, audit

Date 2026-12-11. Branch `agent/psu-s2`. Gates: `bin/atlas stage-gate psu 0 1 2` all PASS (stage 2: open 0).

## Census and candidates
- Census: 184 persons, 138 PIs (basis ladder_faculty), 1185 listing rows. `listed_not_in_census`: 7 names (2 emeritus, 4 other, 1 ladder), `likely_missing_pis` 0.
- Candidates 461: dblp_affiliation 317, openalex_rule 122, official_profile_ladder 22 (hand rows; several duplicate a DBLP candidate of the same person, a tool quirk that the gate tolerates).
- Decisions: accepted 173, excluded_unresolved 274 (no_source_covers_window 268, identity_collision 6), research_or_other_rank 5, faculty_not_computing 5, too_few_school_works 4.
- Two census aliases (Wang Lee = Wang-Chien Lee, Chitaranjan Das = Chita R. Das) are bound in `hierarchy/psu/reviewed/census-overrides-school.json`.

## Affiliated units (stage 2)
IST (four listing URLs incl. `ist.psu.edu/research-faculty`), STAT, MATH (2018H2-2021H1 only), GEOG, ME (2019+), IME, SCIS, Great Valley Engineering Division (2020+), SEDI (2022+), Harrisburg SET (3 URLs), BMB (2022+). EE was dropped (its faculty are in the EECS directory). D-0147 sampling: `unit_wayback_years = [2016, 2019, 2022]` plus live 2026. Shell years remain: IST 2024-2026, BMB 2022. New IST hires since 2024 enter only through hand rows.

## Audit (seed d23c88c2806b, 50 rows per draw, worker claude-psu-s2-worker, reviewer claude-psu-s2-reviewer-N)
- Round 1 (population ~280): 47 pass, 3 fail (Nekrutenko, Srinivasan, Tehranchi). Reworked: units added, hand profiles, identity collisions fixed; redrawn.
- Round 2 (population 293): 46 pass, 4 fail (Zhenhui Jessie Li, Nan Zhang, Qingxiao Zheng, Padma Raghavan). Reworked: Li and Zheng accepted; systematic screen of every IST-noted row and every row with dblp_window >= 20 (116 names, log `scratch/s2-1210/psu-screen.tsv`: 8 more people accepted via hand rows, the rest students, postdocs, PhD alumni or faculty elsewhere); redrawn.
- Round 3 (population 275): 49 pass, 1 fail (Nan Zhang). Fixed: hand row from the live page https://faculty.ist.psu.edu/nan/ (sha256 78354d92..., "Professor of Information Sciences & Technology, Penn State University"; joined August 2017). Verdicts re-recorded with fixed true; gate 2 passes.

## Unresolved people (believed Penn State ladder faculty in the window, no dated page through the kit)
- Padma Raghavan (CSE distinguished professor to 2016-02): cse.psu.edu/~raghavan has only 2014 and 2015 captures; www.cse.psu.edu/people/faculty none.
- Hosam Fathy (ME to ~2018): esm.psu.edu 2016 news, me.psu.edu/people/faculty, me.psu.edu/department/faculty-list.aspx: no captures.
- Marylyn Ritchie (BMB to ~2017): science.psu.edu news, /bmb/people/mdr23, huck.psu.edu/people/marylyn-ritchie: no captures.
- Nathalia Moraes do Nascimento (Great Valley, 2026): greatvalley.psu.edu/node/17756 no captures; pure.psu.edu 2026 capture has no title text.
- Shahid Hussain (Behrend CS): behrend.psu.edu/person/shahid-hussain and /node/65531 not fetchable with a title.
- Sandeep Purao (IST, then Bentley): faculty.ist.psu.edu/purao no captures.
(Christopher Griffin is an ARL research professor, non-ladder, excluded.)

## Owner questions
1. Nekrutenko share-test: `share_test_settles` (owner-named acceptances only) is pending; he stays faculty_not_computing. Recommend deciding from the owner's list.
2. Lei Wang identity (reviewer note, round 3): DBLP pid 181/2817-218 (7 works, bare "University Park" affiliation) may or may not be the Smeal assistant professor of information systems (directory.smeal.psu.edu, 2014-present); nothing ties them. The row passed on the same-name rule but is borderline: if they are the same person it would be a fail. Recommend resolving identity before stage 3.
3. The six unresolved people above: owner-attest only if wanted.
