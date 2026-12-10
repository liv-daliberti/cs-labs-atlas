# The University of Sydney: stage 0 (charter and config), 2026-12-09

Task SYDNEY-S0-1209, branch agent/sydney-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work was done.

## Verified
- Primary id I129604602 (The University of Sydney, ROR 0384j8v12, AU, education, no parent) from the local snapshot; no OpenAlex API call.
- `school_config.py --check sydney`: ok. `school_hosts.py sydney`: 2 hosts, 0 inconsistent.
- `stage_gate.py sydney 0`: pass (snapshot works 340230; merge job 32802514 COMPLETED).
- `dblp_affiliated.py sydney --pubs` (local dump only): 394 persons; every University of Sydney note matches the regex; the 420-note misses are all other institutions (UTS, UNSW, Western Sydney, Macquarie, CSIRO, etc.), correctly out. "Sydney Neuroimaging Analysis Centre" (one note) does not match: left out, ambiguous.

## OpenAlex placement
- Primary: I129604602. UTS I114017466, UNSW I31746571, Western Sydney I63525965 and Macquarie are separate institutions: never swept, regex negatives.
- Lineage children read: Sydney Microscopy & Microanalysis I4387154357 and Charles Perkins Centre Histology Facility I4405258618 (own core facilities, kept); ARC Centre of Excellence for All-sky Astrophysics (CAASTRO) I4210155937 (multi-university centre, excluded as a joint entity). The parent is not excluded.
- Related, regex-only: 16 teaching hospitals associated in the snapshot plus Sydney Local Health District I4210140513 (ids in the charter note).
- Associated, not listed (out as separately incorporated): Children's Medical Research Institute, Centenary Institute, Woolcock Institute, Westmead Institute for Medical Research, Sydney College of Divinity, Royal Darwin Hospital.

## Departments and units
- School of Computer Science (Faculty of Engineering; earlier School of Information Technologies, renamed School of Computer Science in November 2018 (stage 1 correction, 2026-12-10)): full, `title_match` covers both names. Listing URL eras are stage 1 work; the slot holds the current school page.
- Affiliated: School of Electrical and Computer Engineering (formerly Electrical and Information Engineering; separate from CS); Sydney Informatics Hub (research computing and data science service with academic staff); School of Mathematics and Statistics (statistics and applied-maths PIs). Sydney Medical School only via the CS-related rule.

## Hosts
1 live (www.sydney.edu.au: robots allowed, no AI-agent group, probe ok, crawl delay 2 s), 1 none (ses.library.usyd.edu.au, Sydney eScholarship: robots.txt returns 403, recorded as disallowed). Thesis robots = disallowed. Staff-profile pages under /engineering/about/our-people/academic-staff/ are robots-disallowed: never read.

## Regex
Matches University of Sydney, Univ. of Sydney, Sydney University, sydney.edu.au / usyd.edu.au addresses, and USYD only with context (country/state before, or school/faculty/department before). Lookbehind/lookahead keep out Western Sydney University, Sydney University of Technology and Sydney University Press; excluded_regex names UTS, UNSW, Western Sydney and Macquarie.

## Owner questions
1. CAASTRO excluded as a joint ARC centre. Recommend keep.
2. Independent medical research institutes (CMRI, Centenary, Woolcock, WIMR) left unlisted. Recommend keep.
3. Affiliated units SIH and Maths and Statistics. Recommend keep as affiliated; Business Analytics could be added later.
