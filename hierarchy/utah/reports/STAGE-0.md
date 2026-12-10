# University of Utah: stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099 / D-0103). Primary OpenAlex id I223532165 (ROR 03r0ha626), checked against the local snapshot; lineage = itself only. No OpenAlex API calls, no stage 1.

## Ids
- Related, regex-only: University of Utah Hospital I2803026726, University of Utah Health Care I4210148268, Huntsman Cancer Institute I2801159745.
- Lineage children excluded: Utah Space Grant Consortium I4210086494, NSF CI Compass I4396570572, NSF-Simons AI Institute for Cosmic Origins I4405256350 (multi-institution; their works still carry I223532165).
- Excluded, never swept: Primary Children's I1324574813, RMACC I4401726913, Utah State I121980950, Utah Valley I197572798, Southern Utah I110496330, Utah Tech I218822139.
- Parent Utah System of Higher Education I2801365484: never swept, not excluded (coordinator fix 2026-12-09; a parent is never excluded).
- Utah Asia Campus (Incheon): no OpenAlex id of its own in the snapshot; abroad, out. Raw strings are caught by excluded_regex (and the main regex does not match "University of Utah Asia"); host asia.utah.edu excluded.

## Units
- Full: CS = Kahlert School of Computing (www.cs.utah.edu/people/faculty/; kahlert.utah.edu does not resolve).
- Affiliated: ECE (separate department), SCI Institute, Mathematics, Biomedical Informatics (School of Medicine), Mechanical Engineering. Listing URLs are current-page probes only; era URLs are stage 1 work.

## Checks
- school_config --check utah: ok (16 must_match, 21 must_not_match).
- school_hosts utah: 7 hosts, 0 inconsistent. 6 live (all robots allowed, no AI-agent group, probes ok, Crawl-delay 2-10 s), 1 wayback-only: collections.lib.utah.edu (thesis repository; robots allow, plain request HTTP 418 bot block).
- dblp_affiliated utah --pubs (local dump): 279 persons, notes dominated by "University of Utah, Salt Lake City"; no Asia Campus or other-Utah-university notes in the top groups. Output is untracked derived data.

## Owner questions
1. Related ids Huntsman Cancer Institute and Utah Health Care are regex-only (D-0135 hospital rule); recommend keep.
2. NSF CI Compass and the NSF-Simons Cosmic Origins institute (multi-institution) excluded as joint entities; recommend keep excluded.
3. Affiliated unit set (ECE, SCI, Math, BMI, ME) is my pick; recommend keep, SCI as a centre unit.
