# Chinese Academy of Sciences: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

11 consistent charter hosts; 18,136 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# CAS stage 0 (2026-12-02, claude-cas-onboard-1202, task CAS-S01-1202)

Scope D-0099: computing institutes only (ICT, ISCAS, CASIA, IIE) plus the UCAS computer-science school.

- Lineage (snapshot institutions table, no API credits): I4210090176 ICT, I4210128818 ISCAS, I4210112150 CASIA, I4210156404 IIE (each lineage [I19820366, own id]); their key-laboratory children come along.
- The CAS parent I19820366 is in neither lineage nor `openalex_excluded`: every institute's lineage holds it, so excluding it drops every work (first extension, filter 32691769 + 32693551, merge 32693552: 0 works kept; moved aside to scratch/onboard-1202/ext-cas-EMPTY-works.*).
- Related (regex-only): UCAS I4210165038 (whole university). Excluded look-alikes: Shenyang Institute of Automation I142078773, Guangzhou Institute of Applied Software Technology I4210108135, Shenyang/Shanghai Institutes of Computing Technology I4210120842, I4210151021.
- Filter jobs 32691769 tasks 9-13 failed in 3-15 s on node013 (no log kept); rerun 32693551 excluded node013. Final extension: filter 32693937, merge 32693938: 70,836 works, 260,766 authors (gate reads snapshot_works 18136).
- Hosts: `school_hosts.py cas` 11 hosts, 0 inconsistent (every CAS site: robots 404 = no rules, probes ok; ROR api use=none).
- DBLP: `dblp_affiliated.py cas --pubs` 1682 persons (a regex without the reverse order "Chinese Academy of Sciences, Institute of X" found 427; the charter regex now covers it, plus NLPR and "CAS," forms).
- UCAS domains are not in [web].domains (people.ucas.ac.cn homepages span the whole university); only scce.ucas.ac.cn.
- scs.ucas.ac.cn is the UCAS School of Cyber Security, not computer science; the computer-science school (formerly 计算机与控制学院) is scce.ucas.ac.cn.
- Gate: `atlas stage-gate cas 0` PASS.
