# The University of British Columbia: stage 0 (charter and config), 2026-12-09

Task UBC-S0-1209, branch agent/ubc-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work was done.

## Verified
- Primary id I141945490 (University of British Columbia, ROR 03rmrcq20, CA, education) read from the local snapshot institutions table; no OpenAlex API call, no live ROR query. GRAS 2025 CS&E lists UBC as one entry (76-100); Okanagan is not ranked separately.
- `school_config.py --check ubc`: ok (22 must_match, 25 must_not_match cases).
- `school_hosts.py ubc`: 6 hosts, 0 inconsistent (robots allowed everywhere, no AI-agent group, no challenge; crawl delay 2 s). www.ece.ubc.ca answered 301, so the host is ece.ubc.ca.
- `dblp_affiliated.py ubc --pubs` (local dump only): 454 persons; every UBC note matches the regex (no misses); 3 persons matched by web domain only (no affiliation note). Notes include Kelowna and Okanagan-campus engineering, correctly in.

## OpenAlex placement (lineage children read one by one)
- In: Okanagan campus I4405260628 (same legal university, D-0103), Okanagan University College I822440 (predecessor merged 2005, lineage names UBC), PCIGR I4387154919, ICORD I4210128534, Centre for Heart Lung Innovation I4405268566, UBC Centre for Health Services and Policy Research I4405274529, Centre for Aging SMART I4405280308, Contraception & Abortion Research Team I4405275641.
- Excluded lineage children (per-affiliation exclusion keeps an author's own UBC affiliation): Bamfield Marine Sciences Centre I2802902549 (five-university consortium), Pacific Institute for Climate Solutions I4210094865 (joint UBC/UVic/SFU/UNBC), CPROOF I4405255738 (UBC/UVic joint), UBC Properties Trust I4210135497 (land company), St. Mark's College I4405278669 (affiliated college, separately incorporated).
- Excluded, not lineage: TRIUMF I1304378839, BCIT I174167972, UNBC I151934421, PIMS I2802850869.
- Simon Fraser University I18014758 is NOT excluded (coordinator fix 2026-12-10): it is another atlas school, and openalex_excluded is subtracted from every charter's sweep at a snapshot refresh. The regex keeps SFU strings out.
- Related, regex-only: UBC Hospital (a lineage child in OpenAlex, gated), Vancouver General, Vancouver Hospital and HSC, BC Children's, BC Women's, Providence Health Care Research Institute, St. Paul's, Kelowna General, BC Cancer Agency, Child and Family Research Institute, Vancouver Coastal Health and its research institute.
- children-counts shows 0 works for every id until the shared extension (merge job 32802514) lands, so it is not evidence yet.

## Departments
- CS (Vancouver, Faculty of Science): full; cs.ubc.ca/people/faculty (HTTP 200).
- ECE: affiliated (separate from CS); ece.ubc.ca/people/faculty/ (the old /faculty/ path redirects).
- Statistics: affiliated; own listing stat.ubc.ca/faculty. School of Information (iSchool): affiliated; own listing ischool.ubc.ca/people/ (faculty filter).
- Okanagan computer science: affiliated as CMPS (Computer Science, Mathematics, Physics and Statistics, Irving K. Barber Faculty of Science). One-line reason: it is one combined four-discipline department, not a computing department, so it reaches stage 2 through the CS-related-faculty rule. Listing science.ok.ubc.ca/people/ is faculty-wide, so the slot carries a title_filter; the dedicated CMPS page was not found (stage 1 work).
- Listing URL eras 2016-2026 and formats are stage 1 work; the slots here only give the current URL and the full window.

## Hosts
6 live (www.cs, ece, stat, ischool, science.ok, open.library), 0 wayback-only, 0 none. Thesis: UBC Library Open Collections (cIRcle successor), robots.txt answers 200 with an HTML page (no rules); no adapter enabled.

## Owner questions
1. Okanagan in scope as the same legal university (GRAS does not rank it separately). Recommend keep.
2. Okanagan CS placed as affiliated CMPS rather than full. Recommend affiliated.
3. Lineage consortium children (Bamfield, PICS, CPROOF), UBC Properties Trust and St. Mark's College excluded; UBC Hospital gated as related. Recommend keep.
4. Statistics and iSchool as affiliated units (each has its own faculty listing). Recommend keep.

## Gate
Snapshot merge job 32802514 was PENDING at 2026-12-09 19:10; the snapshot part of gate 0 waits on it.
