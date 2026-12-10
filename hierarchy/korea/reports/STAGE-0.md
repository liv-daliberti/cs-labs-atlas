# Korea University: stage 0 (charter and config), 2026-12-09

Task KOREA-S0-1209, branch agent/korea-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work.

## Verified
- Primary I197347611 (Korea University, ROR 047dqcg40, KR, education) from the local snapshot; no API calls.
- `school_config.py --check korea`: ok. `school_hosts.py korea`: 5 hosts, 0 inconsistent.
- `dblp_affiliated.py korea --pubs` (local dump): 271 persons.
- Regex tested against all 2981 DBLP affiliation notes naming Korea/Sejong: every "Korea University of Technology and Education", "... of Science and Technology" (UST), "Vietnam-Korea University of ICT", "South Korea University of Education" is rejected; KAIST, SNU, Yonsei, SKKU, POSTECH, Sejong University ("..., South Korea") are not matched; no unexpected hits.

## Placement
- Lineage children: Medical Center I2799980853, Anam I4405260934, Guro I4405258752, Ansan I4405261856 hospitals: related, regex-only. Nothing excluded (no other atlas school's id touched, D-0138).
- Never swept: KOREATECH I35886859, UST I88761825, Korea University of International Studies I4210151992; regex lookahead plus excluded_regex.
- Sejong campus: no OpenAlex id; GRAS 2025 CS&E roster lists "Korea University" (151-200) and separately "Sejong University" (a different university, I28777354), so Korea University Sejong is in (sejong.korea.ac.kr is under korea.ac.kr).

## Departments
Full: CSE, Artificial Intelligence, Data Science (College of Informatics), School of Cybersecurity (formerly Graduate School of Information Security). Affiliated: School of Electrical Engineering. Domains korea.ac.kr and korea.edu. Hosts all live (robots allow, crawl delay 2 s): www.korea.ac.kr, info.korea.edu, cs.korea.edu, gss.korea.edu, ee.korea.ac.kr. Thesis: none adapter, not probed.

## Owner questions
1. Cybersecurity as full (computing field). Recommend full.
2. AI and Data Science depts as full (SNU precedent); the college's own history page lists only CSE and DS. Recommend full; stage 1 sets founded years.
3. Listing URLs are placeholders (college faculty page for CSE/AI/DS); stage 1 refines.
