# Rice University: stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099/D-0103). Primary OpenAlex id I74775410 (ROR 008zs3103), verified from the local snapshot institutions table only; no API call. Rice has no medical school.

## Lineage (3 children, each read before placing)
- Kinder Institute for Urban Research I4405254387 and Center for Research Computing I4405279097: Rice's own units (lineage = itself + Rice); stay in the university's sweep, not listed or excluded.
- Center for Theoretical Biological Physics I4210145836: joint centre (Rice, University of Houston, Baylor College of Medicine, Northeastern). Not excluded by id because Northeastern's charter lists it as related (D-0056; excluding would erase it from Northeastern's sweep). Kept out of Rice by not listing it; regex-only.
- `openalex_excluded` and `openalex_related` are empty. Parent: none. Associated LTER sites (Sevilleta, Moorea), Environmental Data Initiative and Gump Station left unswept and unlisted. Texas Medical Center bodies (Baylor, UTHealth, MD Anderson, Houston Methodist) are not related and not swept.

## Regex
Matches "Rice University" (incl. "William Marsh Rice University") and rice.edu hosts. Does not match IRRI, the China National and Chinese Academy rice research institutes, the Dale Bumpers rice centre, "Rice, J." person names, Rice Memorial Hospital, Luther Rice, Rice Lake, Baylor, UH, UTHealth, MD Anderson, Houston Methodist, bcm.edu/uh.edu/irri.org addresses. 33 test strings in the charter; --check passes. Anchored on "Rice University" / rice.edu, never bare "rice".

## Units and hosts
Computer Science (COMP, full): csweb.rice.edu/people/faculty (cs.rice.edu and www.cs.rice.edu redirect to csweb). Affiliated, listing URLs left for stage 1 (home pages only): Electrical and Computer Engineering (ECE; the main computing-adjacent engineering unit), Statistics (data science and ML faculty), CMOR (computational and applied mathematics, optimisation, numerical methods), Ken Kennedy Institute (the university's computing and data-science institute; a centre, never a PI's home).
DBLP scan (local dump, --pubs): 237 persons with a Rice University affiliation note. Hosts (7, 0 inconsistent): web.archive.org live (probe skipped, 302 as in other charters); csweb, statistics, cmor, kenkennedy live (robots 200 generic group, crawl delay 2 s honoured by the kit, no AI-agent group); ece.rice.edu wayback-only (robots.txt and home page do not answer, no HTTP status); repository.rice.edu wayback-only (AWS WAF challenge, http 202; robots itself is a generic group). Thesis repository: Rice Digital Scholarship Archive.

## Owner questions
1. CTBP I4210145836 is shared with Northeastern (related there); Rice keeps it out by regex only (recommend: keep).
2. "Rice Institute" I4210109302 (Rice's name until 1960) is left unswept; not in the 2016-2026 window (recommend: keep).
3. ECE host unreachable from here; revisit at stage 1 (recommend: Wayback only unless it answers).
