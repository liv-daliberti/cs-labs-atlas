# University of Minnesota Twin Cities (umn), stage 0: charter and config

Date 2026-12-09. Branch `agent/umn-onboard` (not landed). Status stays `onboarding`. Scope: D-0135 (refining D-0099/D-0103). Task UMN-S0-1209.

## Ids (local OpenAlex snapshot only; no API calls; ROR not queried live)
- Primary I130238516 (ROR 017zqws13), first in `ids.openalex`.
- Campuses admitted as the same legal university (GRAS 2025 CS&E ranks only "University of Minnesota, Twin Cities", 201-300; no other Minnesota campus is in `docs/cohort/gras-2025-cse-roster.tsv` or the OpenAlex map): Duluth I4210115145, Morris I4210162301, Crookston I4210159608, Rochester I4210120349. Each has its own OpenAlex id (lineage = itself) and appears in no other charter. Waseca I2799834026 (closed 1992) not listed.
- System parent I2800403580: neither listed nor excluded (it holds the primary and the campuses as children).
- Lineage children of the primary kept (units of the university, lineage counts them): Masonic Cancer Center, Bell Museum, Minnesota Geological Survey, Agricultural Experiment Station, Cedar Creek, MSP LTER, Itasca, Libraries Publishing.
- Excluded (multi-institution or national): Continental Scientific Drilling Facility I4387152554, Midwest Climate Adaptation Science Center I4405278384, Minnesota Sea Grant I4210109757 (Duluth child). Look-alikes excluded for the record: Mankato I152014189, Moorhead I166613482, St. Cloud State I173963315, St. Thomas MN I161515732, Saint Mary's Univ. of Minnesota I4210147856, Islamic Univ. of Minnesota I4405261387. None is in another charter. Mayo Clinic I1330342723 left unlisted (separate institution; kept out by the regex).
- Related, regex-only: UMN Medical Center I4210135252, UMN Children's Hospital I4210166300 (M Health Fairview), Minnesota Supercomputing Institute I4400573273 (internal unit not linked to the primary in OpenAlex). Other associated hospitals (Hennepin, VA, Children's Minnesota, ...) not swept.

## Computing units
- CS&E (Twin Cities, College of Science and Engineering): full. Duluth Department of Computer Science: full (campus in scope). ECE, ISyE, School of Statistics: affiliated. Data Science Initiative / Digital Technology Center: no live page reachable (HTTP 429 / no answer); DTC kept as an own-unit name only. MSI is a facility whose robots.txt disallows Claudebot: host `none`, not an affiliated unit.
- Only the CS&E college-site page and the Duluth CS page were probed live (HTTP 200). ECE, Statistics and legacy listing URLs are best guesses and unverified: stage 1 settles them with CDX queries.

## Checks
- `school_config.py --check umn`: ok (28 must_match, 24 must_not_match).
- `school_hosts.py umn`: 8 hosts, 0 inconsistent. live 3 (cse.umn.edu, scse.d.umn.edu, cla.umn.edu); wayback-only 4 (www.cs.umn.edu, www.ece.umn.edu, www.d.umn.edu legacy hosts; conservancy.umn.edu, whose plain probe returned HTTP 403); none 1 (msi.umn.edu, robots group names Claudebot with Disallow: /). Crawl-delay 2 s recorded; no host sets a larger value.
- `dblp_affiliated.py umn --pubs` (local dump): 551 persons. The regex matches all 131 Minnesota-like affiliation strings (the one non-match is a LinkedIn URL).

## Owner questions
1. Duluth, Morris, Crookston, Rochester are IN (not ranked separately by GRAS), where the coordinator's default was Duluth/Rochester out. Recommend in (D-0137 logic); Duluth CS is a full department. To restrict to Twin Cities, drop the four campus ids and the CSD department.
2. ECE, ISyE, Statistics affiliated; confirm. 3. MSI related, regex-only, host not read (AI opt-out). 4. Midwest CASC / CSDF excluded as multi-institution facilities.
