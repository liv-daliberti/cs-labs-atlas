# University of Illinois Chicago: stage 0 (charter and config), 2026-12-09

Task UIC-S0-1209, branch agent/uic-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work was done.

## Verified
- Primary id I39422238 (University of Illinois Chicago, ROR 02mpq6x41, US, education) read from the local snapshot institutions table; no OpenAlex API call, no live ROR query. Snapshot works for the id: 193,179 (gate 0 PASS after merge job 32802514).
- `school_config.py --check uic`: ok (19 must_match, 19 must_not_match cases, all with person@ style addresses).
- `school_hosts.py uic`: 6 hosts, 0 inconsistent. Four 301s were resolved by probing the redirect target (cs, ece, mscs, ahs); the old business.uic.edu guess was a 404 and was replaced by the IDS faculty page found from the College of Business faculty index. Crawl-delay 2 s on every host, honoured.
- `dblp_affiliated.py uic --pubs` (local dump only): 222 persons. Notes checked against the regex: two UIC strings were first missed ("University of Illinois Cancer Center" and "University of Illinois, Department of Computer Science, Chicago"); the regex now covers both. UIUC, Illinois Institute of Technology and Northern Illinois notes are correctly out. DBLP confirms the unit name "Mathematics, Statistics and Computer Science" for CS-adjacent faculty.

## OpenAlex placement (lineage children read one by one)
- Primary: I39422238. Parent University of Illinois System I2801919071: not excluded, not swept, not listed.
- Related, regex-only: Rockford campus I4210110323 and Peoria campus I4210130227 (UIC College of Medicine regional sites; computing faculty only through the CS-related rule), University of Illinois Hospital & Health Sciences System I4210125096 (UI Health), John Marshall Law School I83978394 (UIC's law school only since 2019, so pre-merger works must not count).
- Excluded: UIS I79884896 (separate university), Illinois Indiana Sea Grant I2800461586 (multi-institution consortium).
- UIUC I157725225 is NOT excluded (coordinator fix 2026-12-10): it is another atlas school, and openalex_excluded is subtracted from every charter's sweep at a snapshot refresh. The regex and excluded_regex keep UIUC strings out.
- Not related, unlisted: Stroger Hospital, three Advocate hospitals, Jesse Brown VA (associated institutions with their own lineages).

## Departments
- CS (College of Engineering): full; cs.uic.edu/faculty-staff/faculty/.
- ECE: affiliated (separate from CS); ece.uic.edu/faculty-and-staff/faculty/.
- MSCS: affiliated. Reason: the LAS department holding statistics and computational mathematics faculty; CS is a separate department.
- IDS (College of Business): affiliated. Reason: information systems, analytics and operations research.
- BHIS (Applied Health Sciences): affiliated. Reason: health informatics, computational medicine.
- Listing eras and formats are stage 1 work; slots give only the current URL and the full window.

## Hosts
5 live (cs, ece, mscs, business, ahs), 1 wayback-only (indigo.uic.edu: AWS WAF challenge, HTTP 202, on every request incl. robots.txt), 0 none. Thesis: INDIGO, robots "unreachable", no adapter.

## Owner questions
1. John Marshall Law School I83978394 placed related, regex-only (in the UIC lineage but independent before 2019). Recommend keep.
2. Peoria and Rockford placed related (not in scope) under the medicine rule. Recommend keep.
3. Four affiliated units (MSCS, IDS, BHIS, ECE), each with its own listing. Recommend keep.
4. The College of Medicine Urbana regional site shares the UIC regex only through the "University of Illinois College of Medicine" string. Recommend keep.

## Gate
`atlas stage-gate uic 0`: pass (hosts 6, snapshot works 193179).
