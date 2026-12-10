# Arizona State University: stage 0 (charter and config), 2026-12-09

Task ASU-S0-1209, branch agent/asu-onboard. Scope: D-0135 (refining D-0099/D-0103). Stage 1 not started.

## Verified (local OpenAlex institutions snapshot only; no API calls)
- Primary I55732556 "Arizona State University", ROR 03efmqc40 (the snapshot's; live ROR not queried), US, education, asu.edu. GRAS 2025 CS&E rank 151-200 is one ASU entry: no campus is ranked separately, so all domestic campuses (Tempe, Polytechnic, Downtown Phoenix, West Valley, Lake Havasu, Skysong) stay in; none has its own OpenAlex id.
- Lineage = itself + 3 children. `oa_institutions.py children-counts` shows 0 works for every id: the shared extension ext-onboard44-1209 (job 32802514) is not merged at charter time, so "do ASU's own works carry the excluded ids" must be re-read after the merge.

## Placement
| id | name | placement | why |
|---|---|---|---|
| I55732556 | Arizona State University | primary | the legal university |
| I4405262469 | Center for Digital Antiquity | in lineage (kept) | SHESC centre; only parent ASU |
| I4387155030 | Central Arizona-Phoenix LTER | in lineage (kept) | NSF LTER site hosted by ASU's sustainability institute; parents ASU + the LTER network label |
| I4394709161 | OpenTopography | excluded | joint SDSC/ASU/EarthScope facility (three parents) |
| I3132585960 | Arizona's Public Universities (Board of Regents) | unlisted, unswept | parent record; never excluded |
| I138006243, I203172682 | University of Arizona, Northern Arizona University | excluded | other universities (also regex tests) |
| I4405282407 | ASU Foundation for A New American University | excluded | separately incorporated foundation (OpenAlex "related") |
| I4387154505, I4401726913 | Jornada Basin LTER (NMSU), RMACC | not placed | other host / multi-institution consortium |
Related, regex-only: none. No ASU-owned hospital exists in OpenAlex; Mayo Clinic in Arizona, Banner Health hospitals and Phoenix Children's are separate systems and are not listed. Biodesign, Thunderbird, Knowledge Enterprise, Decision Theater have no OpenAlex record.

## Regex
Strict: "Arizona State Univ(ersity|.)" (not followed by Foundation/Museum; not the California Center / Los Angeles / Dubai sites) or an asu.edu host/address. 18 must_match, 26 must_not_match (University of Arizona, Northern Arizona, Arizona State Museum/Land Department/Library, other State universities, nasu.edu-style look-alikes; test addresses are person@domain). Run against the 526 DBLP persons from `dblp_affiliated.py asu --pubs` (local dump): all 520 ASU-matching affiliation strings accepted by the regex, none hits excluded_regex; the only Arizona strings it rejects are University of Arizona.

## Units
SCAI (School of Computing and Augmented Intelligence, formerly CIDSE, Fulton Schools) = full; ECEE = affiliated. School of Arts, Media and Engineering (ame.asu.edu) and the Polytechnic School of Manufacturing Systems and Networks are affiliated_units with no listing URL (affiliated only if their own faculty listing exists: stage 1). Decision Theater not entered (staff, not a faculty roster). No listing URLs or slots: stage 1.

## Hosts (9)
live 6 (www.asu.edu, scai, ecee, engineering, keep.lib.asu.edu, api.openalex.org) + web.archive.org live (kit); wayback-only 1 (ame.asu.edu: robots HTTP 522 unreachable); none 1 (api.ror.org). `school_hosts.py asu`: 9 hosts, 0 inconsistent. Thesis: ASU KEEP, robots allowed (HTTP 200), no collection at stage 0.

## Owner questions
1. CAP LTER kept as an ASU child (hosted at ASU; the LTER parent is a network label). Recommend keep; drop it if the post-merge counts show it is mostly non-ASU authors.
2. OpenTopography excluded as joint. Recommend keep excluded unless ASU's own works carry only that id after the merge.
3. AME and SMSN as affiliated only once a faculty listing is found at stage 1. Recommend decide then.
