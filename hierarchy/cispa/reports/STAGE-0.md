# CISPA stage 0 (CISPA-S0-1209, 2026-12-09, D-0135)

Verified: charter passes `school_config.py --check`; `school_hosts.py cispa` 3 hosts, 0 inconsistent; `dblp_affiliated.py cispa --pubs` found 164 persons (local dump only); `tests/test_cohort_roster.py` passes with the new owner-additions row.

## Ids (local snapshot, no API)
- Primary I4210128801 Helmholtz Center for Information Security (facility, ROR 02njgxr09), lineage [I1305996414, own id]. No children.
- Related: none. Excluded: none. The parent Helmholtz Association I1305996414 is in every Helmholtz centre's lineage: never listed (CAS lesson).
- Saarland University and the Saarbruecken MPIs (mpg charter) are not in CISPA's lineage and are not listed anywhere: kept out by regex / excluded_regex / excluded_hosts only.

## Regex
Matches the word CISPA in any era, the old name "Center for IT-Security, Privacy and Accountability", "Helmholtz Center/Zentrum fuer Information Security", and cispa.de / cispa.saarland hosts. 21 must_match and 31 must_not_match cases (Saarland University alone, MPI-INF/SWS/SP, DFKI, other Helmholtz centres, Helmholtz Association, KIT, Fraunhofer SIT).

## Units and hosts
One full unit "CISPA" (the six research areas are topics, not units; the people page has one Faculty section). Listing slot cispa.de/en/about/people, format empty (stage 1 finds pre-2019 eras and the format). Hosts: cispa.de live (robots allow all, Crawl-delay 2); cispa.saarland wayback-only (308 redirect to cispa.de, gate reads it as unreadable); publications.cispa.de wayback-only (robots request returns empty HTTP 202, looks like a bot challenge; re-check). Thesis: none (degrees conferred by Saarland University / partners).

## Owner questions
1. Pre-2019 years (2011-2018 as a Saarland University centre) are in scope by the regex; confirm. Recommendation: keep in.
2. Founding dates (2011 centre; Helmholtz centre 2019) are from memory, not verified from a source in this stage.
3. publications.cispa.de may be only a transient WAF response; re-probe at stage 1 before relying on wayback-only.
