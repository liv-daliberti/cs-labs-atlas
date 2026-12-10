# CU Boulder stage 0 (2026-12-09, CUBOULDER-S0-1209, D-0099 / D-0103 / D-0135)

Verified: primary I188538660 (first id; ROR 02ttsq026, snapshot's) from the local institutions table; `school_config.py --check` ok; `school_hosts.py` 3 hosts, 0 inconsistent; `dblp_affiliated.py --pubs` 218 persons (local dump).

## OpenAlex placement
- Kept children (internal institutes): LASP I4210114008, INSTAAR I182286215.
- Excluded by id (joint/multi-institution, none an atlas id): JILA I137473845 (NIST), CIRES I161675122 (NOAA), NSIDC I4390039322, Colorado Space Grant I4210104538 (NASA), NC CASC I4401200346, Niwot Ridge LTER I4387155619, McMurdo LTER I4387154106.
- Unlisted: XSEDE I4210158039, ACCESS I4387152812, CloudBank I4405259881 (shared NSF programmes; coordinator ruling); University of Colorado System I2802236040 (parent); CU Denver I921990950 and Anschutz hospitals (CU Hospital, Children's Hospital Colorado, Cancer Center, CU Health); NCAR, NREL, NIST, Space Science Institute.
- Related: none.

## Hosts
www.colorado.edu live (robots allowed, delay 2 s), lasp.colorado.edu live, scholar.colorado.edu (CU Scholar) wayback-only (robots 403).

## Departments
CS (College of Engineering and Applied Science) full: directory https://www.colorado.edu/cs/faculty-staff-directory plus emeritus page. Affiliated: ECEE, ATLAS Institute, Information Science, Applied Mathematics (listing URLs found at stage 1).

## Owner questions
1. DBLP has 25 notes that read only "University of Colorado, USA": the regex does not match them (campus unknown). Recommend leaving them out until a paper or page names Boulder.
2. JILA/CIRES excluded by id only; their authors count when the raw string names CU Boulder. Recommend keeping.
