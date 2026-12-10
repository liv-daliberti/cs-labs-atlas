# UC Santa Cruz (ucsc): stage 0 report, 2026-12-09 (task UCSC-S0-1209)

Scope: D-0135 (refining D-0099/D-0103): UCSC only; the UC system is a parent, never excluded, never swept, never listed.

## Verified
- Primary id I185103710 (ROR 03s65by71) from scratch/onboard44-1209/primary-ids.json; the local snapshot's institutions table agrees. `children-counts`: 35,861 works 2016-2026, 0 without the UCSC id.
- Lineage has ONE child, QB3 I103922791 (UCSF, UCSC and UC Berkeley are its three parents; 1,984 works, 1,955 without the UCSC id): excluded as a joint entity.
- Associated, not children, not swept: Northern Gulf of Alaska LTER I4387155284, Moorea Coral Reef LTER I4387156131 (multi-institution LTER sites).
- Lick Observatory / UC Observatories: 'University of California Observatories' I4405271789 has no UCSC parent in OpenAlex (lineage is itself only): not a UCSC child, not swept. Raw strings naming UCSC or Lick Observatory still match the regex. No Silicon Valley campus institution exists in OpenAlex.
- No hospitals related (no medical school). ECE, Computational Media, Statistics, Applied Mathematics, UCSC Genomics Institute are affiliated (computing is object/method of research); CSE is full.
- Checks: `school_config.py --check ucsc` ok; `school_hosts.py ucsc` 8 hosts, 0 inconsistent; `dblp_affiliated.py ucsc --pubs` 211 persons (local dump, output in schools/ucsc/derived, untracked); `atlas stage-gate ucsc 0`: pass (snapshot_works 80360; merge job 32802514 COMPLETED).

## Hosts (8): live 3, wayback-only 5, none 0
- live: engineering.ucsc.edu (all five department people pages now live here; robots allows, Crawl-delay 30), games.ucsc.edu, genomics.ucsc.edu (robots allow, probes ok).
- wayback-only: cse.ucsc.edu, ece.ucsc.edu, stat.ucsc.edu, ams.ucsc.edu (old department hosts; robots.txt and probe unreachable from the cluster, so no live use; their pre-migration listings are for stage 1 to find through Wayback); escholarship.org (robots disallows; thesis `robots = "disallowed"`).
- Listing URLs in the charter are the engineering.ucsc.edu department people pages (HTTP 200 on 2026-12-09); the old-host listing eras are not yet known.

## Owner questions
1. QB3 excluded as joint (recommend: keep excluded; same treatment as UCSB's CNSI).
2. UC Observatories I4405271789 (a UCSC-administered unit with no OpenAlex link to UCSC): left unswept; its authors still count through the regex when strings name UCSC/Lick (recommend: keep unswept; revisit only if stage 2 shows missing Lick PIs).
3. Former Technology and Information Management and Biomolecular Engineering departments have no affiliated-unit rows (only home_units spellings); the genomics institute is the unit (recommend: as is).
