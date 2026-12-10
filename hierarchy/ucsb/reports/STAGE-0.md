# UCSB stage 0 (charter and config), 2026-12-09, task UCSB-S0-1209

Scope: D-0135 (refining D-0099/D-0103). Primary OpenAlex id I154570441 (ROR 02t274463), first in `ids.openalex`, from primary-ids.json. Stage 1 not started.

## OpenAlex children (read before placing; local snapshot only, no API calls)
- Kept as UCSB units (UCSB is the only parent): KITP I4405259940, NCEAS I4210100421, Santa Barbara Coastal LTER I4387152819, La Kretz Research Center at Sedgwick Reserve I4405260199, UCSB Microscopy and Microanalysis Facility I4405264958.
- Excluded (joint or multi-institution, conservative): California NanoSystems Institute I142207940 (parents UCSB and UCLA; UCLA's charter excludes it too), French-American Center for Theoretical Science I4405277488 (with CNRS), Institute for Collaborative Biotechnologies I4388482662 (UCSB, Caltech, MIT, US Army), Moorea Coral Reef LTER I4387156131 (multi-institution).
- Not swept, not excluded: UC System I2803209242 (parent, per D-0135); LTER Network I4387156201 (multi-institution network). No related ids (no medical school or hospital).
- Look-alikes never swept: Santa Barbara City College, Antioch University Santa Barbara, Santa Barbara Cottage Hospital and other "Santa Barbara" bodies (regex negatives).

## Departments
CS (College of Engineering): full, slot cs.ucsb.edu/people/faculty. Affiliated units with their own faculty listings: ECE (www.ece.ucsb.edu/people/faculty), Statistics and Applied Probability (www.pstat.ucsb.edu/people/faculty), Media Arts and Technology (www.mat.ucsb.edu/faculty/), Technology Management (tmp.ucsb.edu/faculty). Listing URLs are current ones, unverified by capture (stage 1).

## Hosts (school_hosts, 6 hosts, 0 inconsistent)
live 5 (cs, www.ece, www.pstat, www.mat, tmp), wayback-only 1 (escholarship.org, robots 403 to the fetcher), none 0. No host names AI agents. Probe redirects fixed: ece -> www.ece, tmp /people/faculty -> /faculty, mat /faculty -> /faculty/.

## Checks
school_config --check ucsb ok. dblp_affiliated --pubs (local dump): 369 persons; every UCSB affiliation string matches the regex (UCSB, UC Santa Barbara, "at Santa Barbara", "Santa Barbara CA" spellings); other-campus and other-institution notes in the output are co-affiliations.

## Owner questions
1. CNSI I142207940 excluded as joint (as UCLA does); the brief called CNSI a UCSB unit. Recommend: keep excluded; UCSB-named strings still match.
2. KITP kept in scope as a UCSB unit though it hosts visiting programme participants; recommend keep.
