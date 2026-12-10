# SFU stage 0 (2026-12-09, task SFU-S0-1209)

Scope: D-0135 (refining D-0099/D-0103): legal university, Burnaby + Surrey + Vancouver campuses; hospitals related, regex-only; separately incorporated or joint entities out.

## Verified (local snapshot only; no OpenAlex API, no live ROR)
- Primary I18014758 (ROR 0213rcc28), the only SFU institution record; lineage [I18014758]; 40,293 snapshot works 2016-2026.
- Lineage children, all excluded (works / without I18014758): Public Knowledge Project I4387153203 (94/70), Bamfield Marine Sciences Centre I2802902549 (198/181), Pacific Institute for Climate Solutions I4210094865 (82/68), Canadian Statistical Sciences Institute I4388891788 (24/3), Pacific Institute on Pathogens, Pandemics and Society I4405269517 (29/0). I18014758 is never excluded.
- Related (regex-only): BC Children's Hospital I4210153200, BC Women's Hospital I4210164805, Sunny Hill Health Centre for Children I4210136721 (OpenAlex 'related' to SFU). Surrey Memorial / Burnaby / Fraser Health not tied to SFU: not swept.
- Excluded, not lineage: Fraser Health I178133122, University of the Fraser Valley I170606269, Fraser Institute I220249241, PIMS I2802850869, TRIUMF I1304378839.
- Regex: 25 must_match / 26 must_not_match cases; bare "SFU" only with a Burnaby/Surrey/Vancouver/BC/Canada context (Southern Federal, Siberian Federal and Sigmund Freud universities all abbreviate SFU). Checked against the 293 DBLP persons' notes from `dblp_affiliated.py sfu --pubs` (local dump): every "Simon Fraser" note matches; no look-alike matches.
- Departments: CS full; ENSC, SIAT (Surrey), STAT affiliated. Listing URLs found by plain HEAD/GET of public pages (robots allow www.sfu.ca): current CS /fas/computing/people/faculty.html, ENSC /fas/schools/engineering-science/faculty.html, STAT /stat-actsci/department/faculty.html, SIAT /siat/people.html; legacy-host URLs and the 2021 era boundary are guesses for stage 1 to verify.
- Hosts (6, 0 inconsistent): www.sfu.ca live; summit.sfu.ca live (Islandora on Drupal 11, thesis kind none); www.cs/ensc/siat/stat.sfu.ca wayback-only (robots 403 or unreachable; not an AI-named opt-out).

## Owner questions
1. Public Knowledge Project (SFU Library, multi-partner): excluded; recommend keep excluded (70 of 94 works lack the SFU id).
2. PIPPS (SFU-hosted, BC-wide): excluded as a joint BC institute; recommend keep excluded (0 works lack the SFU id, so no loss).
3. School of Mechatronic Systems Engineering (Surrey) appears in DBLP notes: not added as a unit; recommend adding as affiliated at stage 1 if ENSC roster work shows its faculty are separate.
4. Statistics and Actuarial Science and SIAT are affiliated (computing is method or object for part of the faculty).
