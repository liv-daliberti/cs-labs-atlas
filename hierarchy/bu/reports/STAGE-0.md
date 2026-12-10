# bu stage 0 (charter and config), 2026-12-09, task BU-S0-1209

Scope: D-0135 (refining D-0099/D-0103). Primary id I111088046 (ROR 05qwgg493), verified against the local snapshot institutions table; no API calls.

## Ids
- In scope: I111088046 Boston University (lineage = itself + 3 children). Child Clinical and Translational Science Institute I4405260963 (BU is its only parent) stays in the lineage.
- Excluded (joint entities, read before placing): Framingham Heart Study I4210123017 (lineage also holds three non-BU ids; BU/NHLBI joint study); CARB-X I4405280656 (funder-type accelerator hosted at BU). Parent never excluded.
- Excluded (not the domestic university): Boston University Brussels I4210120062 (overseas study centre); Boston University Academy I4210114918 (secondary school).
- Related, regex-only: Boston Medical Center I1286490081. Other OpenAlex "associated" entries (Lahey, Mount Auburn, Roger Williams, MetroWest, Central Maine, MGHPCC, Wyss, LTER sites, CAARI) are not BU: unswept, unlisted.
- children-counts is 0 for every child (snapshot property, not evidence).

## Units
- CS: Department of Computer Science stays in the College of Arts & Sciences (www.bu.edu/cs); CDS lists some CS faculty only as affiliates. Full.
- Faculty of Computing & Data Sciences: full, because it has its own faculty roster (www.bu.edu/cds-faculty/culture-community/faculty/) and a computing mission; its faculty come from 23 departments in 11 schools.
- Affiliated: ECE (College of Engineering), Metropolitan College CS (only a school-wide MET directory, mostly teaching-track), Hariri Institute for Computing (has its own affiliate directory; centre, never a PI home).
- Listing URLs are from live pages read 2026-12-09 (CS, CDS, Hariri) or the department's nav (ECE); the legacy cs.bu.edu slot is a Wayback key unverified at stage 0 (stage 1 checks eras and formats).

## Hosts (4): live 3, wayback-only 1, none 0
www.bu.edu live (robots allowed, crawl delay 15 s); open.bu.edu live (OpenBU DSpace, delay 10 s); www.bumc.bu.edu live (delay 2 s); cs.bu.edu wayback-only (robots unreachable; legacy host). cs.bu.edu/hariri.bu.edu as live hosts and the apex bu.edu were dropped (unreachable / 301). Gate: school_hosts 0 inconsistent.

## Regex
Separates Boston University from Boston College, UMass Boston, Northeastern (Boston), Boston Children's, Bournemouth/Bangor/Benha (bu.edu.eg), and overseas/school-level look-alikes; BU Brussels/Academy/CARB-X in excluded_regex. Bare "BU" is not matched.

## Owner questions (recommendations)
1. Hariri Institute as affiliated: kept (own directory of ~400 affiliates). Recommend keep, centre only.
2. CDS as full: recommend keep (own roster); the stage-1 roster may need a title filter since members are drawn from many departments.
3. Hospitals: only Boston Medical Center related; recommend leaving the five other OpenAlex-associated hospitals unswept.
