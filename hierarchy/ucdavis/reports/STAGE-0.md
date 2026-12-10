# UC Davis stage 0 (2026-12-09, task UCDAVIS-S0-1209, D-0135)

## OpenAlex ids (local snapshot only, no API calls)
- Primary I84218800 (first in ids.openalex), ROR 05rrcem69. Parent UC System I2803209242: unlisted, never excluded, never swept.
- Lineage children kept: Tahoe Environmental Research Center I4387155247; NeuroMab I4210092208 (its lineage also lists HHS/NIH/NINDS, other charters' ids, untouched).
- Related, regex-only: UC Davis Health I4210160856, UC Davis Medical Center I4210160527, UC Davis Children's Hospital I4210163129, Veterinary Medical Teaching Hospital I2800030765. Cancer Center I4390039352 (lineage Health) not listed.
- Excluded ids: none. Other UC campuses are kept out by excluded_regex and excluded_hosts only.
- Not separate OpenAlex institutions: California National Primate Research Center, Bodega Marine Laboratory (UC Davis units, named in the regex). Lawrence Livermore National Laboratory I1282311441 is out (not a lineage child; UC-managed national lab).
- children-counts (tools/oa_institutions.py) was started but timed out in the foreground; the lineage listing already shows only two children.

## Affiliation regex
Accepts "University of California, Davis" in all punctuation forms, UC Davis, ucdavis.edu, CNPRC, Bodega Marine Lab, TERC. Rejects bare "University of California", the other UC campuses, Davis surname/Davis Hall/Davis & Elkins/Sutter Davis/Davis College/Lady Davis, Livermore, Sacramento State and VA. 23 must_match, 30 must_not_match, all pass (school_config --check).

## Computing
CS = full (College of Engineering); affiliated: ECE (separate department), Statistics, Mathematics, DataLab (a centre). Listing URLs are current guesses for stage 1 (not verified by capture).

## Hosts (8): 3 live, 5 wayback-only, 0 inconsistent
- live: math.ucdavis.edu, datalab.ucdavis.edu, health.ucdavis.edu (probe /welcome/, the bare URL 301s).
- wayback-only (probe was a challenge): cs.ucdavis.edu, ece.ucdavis.edu, statistics.ucdavis.edu, engineering.ucdavis.edu. wayback-only (robots disallow, 2026-11-05 rule): escholarship.org.
- All robots allow (Crawl-delay 2); none names AI agents.

## DBLP
tools/dblp_affiliated.py ucdavis --pubs: 307 persons from the local dump (output in the main data tree, untracked).

## Owner questions
1. UC Davis Health related ids are regex-only (D-0099 default); recommend as is.
2. TERC and NeuroMab are kept as internal units; recommend keep.
3. DataLab as an affiliated centre; recommend keep (people via DBLP/OpenAlex only).
