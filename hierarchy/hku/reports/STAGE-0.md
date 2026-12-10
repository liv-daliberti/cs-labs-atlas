# The University of Hong Kong (hku) stage 0 - 2026-12-09 (claude-hku-s0-1209, task HKU-S0-1209)

Scope D-0135 (refining D-0099/D-0103); D-0136 standing rule for in-scope recommendations. Charter `schools/hku.toml`, status `onboarding`.
No listing discovery, captures, sweeps or API calls were started. The only live requests were robots.txt and one probe per host (via `school_hosts.py`)
plus a few homepage reads to find the department hosts; api.ror.org was read once for relationships.

## Ids (local snapshot institutions table + ROR relationships)
- Primary I889458895 University of Hong Kong, ROR 02zhqgq86 (education, HK, no parent).
- Lineage children, both EXCLUDED: I4210094881 Institute of Molecular Functional Materials (ROR parents CUHK, CityU, HKBU, HKUST, HKU) and
  I4210130449 State Key Laboratory of Synthetic Chemistry (parents CUHK, SIOC, HKU). Jointly run, not HKU-only. Parent I889458895 is not excluded.
- Excluded, not lineage: I4210141719 University of Hong Kong - Shenzhen Hospital (separately incorporated, mainland); I4210142478 HKU-Pasteur Research Pole
  (joint with Institut Pasteur). HKU Shenzhen Institute of Research and Innovation (HKU-SIRI) and the Zhejiang institute have no id in the snapshot: held out
  by the regex look-ahead and `excluded_regex` (a DBLP note "University of Hong Kong, Shenzhen Institute of Research and Innovation (HKU-SIRI)" is correctly excluded).
- Related, regex-only (ROR "related" hospitals, 10): Queen Mary I2800810863, Tsan Yuk I2799679129, Tung Wah I2800869586, Grantham I2801285164,
  Prince Philip Dental I2801367772, Pamela Youde Nethersole Eastern I2801921532, Kowloon I2802459557, Alice Ho Miu Ling Nethersole I2802582348,
  Ruttonjee I2802975775, Duchess of Kent Children's I4210094324. Hong Kong Sanatorium and Hospital I4210100061 (private) is ROR-related but left unlisted.
- InnoHK centres: none found as ids in the snapshot (search "InnoHK", "Centre for", "Laboratory for" returned no HKU-run centre); revisit at the quarterly refresh.

## Regex and DBLP
Matches "University of Hong Kong" (not preceded by Chinese, City, Education, Hang Seng, Open; not followed by Shenzhen, Zhejiang, Pasteur, SPACE, School of
Professional...), the abbreviation HKU (same look-aheads, not after hkuspace.), and hku.hk hosts except hkuspace.hku.hk. HKU SPACE is placed OUT (separate
continuing-education entity; excluded host hkuspace.hku.hk). `must_not_match` covers CUHK (and CUHK-Shenzhen), HKUST, CityU, PolyU, EdUHK, HKBU, Hang Seng, Open
University, HKU SPACE, HKU-Shenzhen Hospital, HKU-SIRI, HKU Zhejiang, HKU-Pasteur, Sanatorium, and role-free addresses person@hkuspace.hku.hk / cuhk.edu.hk / ust.hk.
`dblp_affiliated.py hku --pubs` (local dump): 609 persons. 607 have an affiliation note matching the regex; 2 do not (one has no note, one lists only
"Chinese University of Hong Kong"): the tool matches substrings, so "University of Hong Kong" also pulls CUHK notes. The regex, not the substring, decides downstream.

## Units (placement, one line each)
- CS Department of Computer Science: FULL (core; inside the School of Computing and Data Science since 2024). www.cs.hku.hk/people/academic-staff/.
- SCDS School of Computing and Data Science: affiliated (parent school, not a department; its staff page is a school-wide guide).
- DASE Data and Systems Engineering: affiliated (Engineering department, computing as method).
- SAAS Statistics and Actuarial Science: affiliated (statistics; inside SCDS since 2024; saasweb.hku.hk).
- IDS Musketeers Foundation Institute of Data Science: affiliated centre (never a home; a person counts only with a department appointment).
- EEE Electrical and Electronic Engineering: affiliated (separate EE, not combined EECS); host ece.hku.hk answers 403, so Wayback-only.
Listing slots: only CS has one (stage 1 finds URL eras); affiliated `listings` are current URLs, to be verified at stage 1.

## Hosts (9; 0 inconsistent)
live 6: www.cs, www.cds, www.dase, saasweb, datascience, www.hku.hk; wayback-only 2: ece.hku.hk, www.eee.hku.hk (403); none 1: hub.hku.hk (HKU Scholars Hub:
Cloudflare robots disallow ClaudeBot/anthropic-ai/Claude-Web; also 403). Thesis: kind none, robots disallowed-for-ai-agents (never asked).
Local `schools/hku/derived/dblp-affiliated.json` is untracked.

## Owner questions
1. HKU-Pasteur Research Pole and the two joint state key labs excluded as joint entities (recommended). 2. SCDS and SAAS affiliated rather than full (recommended;
the school-wide staff page overlaps CS). 3. Hong Kong Sanatorium and Hospital unlisted (recommended). 4. HKU SPACE out (recommended).

## Gate
Merge job 32802514 COMPLETED (sacct 2026-12-09). `atlas stage-gate hku 0`: pass (9 hosts, 189,704 snapshot works).
