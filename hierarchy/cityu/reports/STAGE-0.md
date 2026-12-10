# cityu stage 0 (CITYU-S0-1209, 2026-12-09)

Scope: D-0135 (refining D-0099/D-0103): the legal City University of Hong Kong in Kowloon Tong. Primary id I168719708 (ROR 03q8dnn23), read from the local snapshot; no OpenAlex API call.

## OpenAlex ids
| id | name | placement |
|---|---|---|
| I168719708 | City University of Hong Kong | primary |
| I4210105229 | CityU Shenzhen Research Institute (lineage child, CN) | excluded: mainland, separately constituted |
| I4405263171 | CityU (Dongguan) (own lineage, not a child) | excluded: separately constituted campus |
| I4210094881 | Institute of Molecular Functional Materials (lineage also HKU, HKUST, CUHK) | excluded: joint; only this id, no atlas school's id |
| I4391768037 | State Key Laboratory of Marine Pollution (lineage CityU only) | kept as child; owner question 2 |

Related: none (no human hospital; the Jockey Club College of Veterinary Medicine and Life Sciences is a unit). HKU, CUHK, HKUST and PolyU ids appear nowhere in the exclusions. InnoHK centres: the ones found (Hong Kong Centre for Logistics Robotics I4405261188) are not in CityU's lineage; the regex decides.

## Regex
Full name matches; bare "CityU" needs Hong Kong/HK/Kowloon context or a cityu.edu.hk address. Out: Shenzhen/Dongguan (also in reverse order "Shenzhen Research Institute of City University..."), CUNY, City University London, Macau, Seattle, other HK universities. Cases tested against the 960 distinct DBLP affiliation strings of the 854 dump persons (`tools/dblp_affiliated.py cityu --pubs`, local dump): 855 CityU strings match, the 8 non-matching ones are the Shenzhen/Dongguan/mainland-joint (USTC) strings, as intended. Mislabelled "City University of Hong Kong Shenzhen (CUHK-SZ)" is held out.

## Units
CS = full (Department of Computer Science). Affiliated, one line each: EE (separate department, no combined EECS); School of Data Science (formed 2019/2020; DBLP places it in the College of Computing); Information Systems (business school, computing is the object for part of the staff); Mathematics (computational work by the share test).

## Hosts (3)
| host | use | note |
|---|---|---|
| www.cs.cityu.edu.hk | live | robots allows (only Sogou disallowed), Crawl-delay 2 s |
| www.ee.cityu.edu.hk | live | same |
| www.cityu.edu.hk | wayback-only | plain probe answered with a bot challenge; robots allows; no AI-agent rule |
Thesis: none (scholars.cityu.edu.hk answered 403 to a plain robots request; the DSpace host did not answer).
`school_hosts.py cityu`: 0 inconsistent. `school_config.py --check cityu`: ok.

## Owner questions
1. School of Data Science: full or affiliated? Recommendation: keep affiliated now, promote to full if the owner treats the College of Computing as one computing unit.
2. State Key Laboratory of Marine Pollution (CityU-only lineage, a partner state key lab hosted at CityU): kept. Recommendation: keep.
3. `cityu-dg.edu.cn` in excluded_hosts is from general knowledge, not probed. Recommendation: accept, no contact.
