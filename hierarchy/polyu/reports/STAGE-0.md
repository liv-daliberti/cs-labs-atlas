# polyu stage 0 (POLYU-S0-1209, 2026-12-09)

DBLP dump: 761 persons whose affiliation names PolyU (local dump only). Gate snapshot merge 32802514 COMPLETED.

Scope: D-0135 (refining D-0099/D-0103): the legal university in Hong Kong.

## Ids (local snapshot only; no API call)
- Primary I14243506 Hong Kong Polytechnic University, ROR 0030zas98. Lineage holds only itself; no children.
- Related: none. Excluded: none (no PolyU-owned id besides the primary exists in the snapshot; nothing of another atlas school is listed).
- PolyU Shenzhen Research Institute: mainland public institution (founded 2000), separately incorporated; also the PolyU-Shenzhen industrial research institute (2023, Guangming): out; no snapshot id, kept out by excluded_regex and excluded_hosts.
- Hong Kong Centre for Logistics Robotics I4405261188 (InnoHK, separate entity, in no other charter): left unlisted.
- Hong Kong Community College and SPEED (self-financing, PolyU-owned): out of scope, regex-only (excluded_regex, excluded_hosts hkcc-polyu.edu.hk and speed-polyu.edu.hk).

## Regex
Matches "Hong Kong Polytechnic (University)" (also pre-1994), "PolyU", polyu.edu.hk. Rejects Shenzhen Research Institute, HKCC, SPEED and all look-alikes listed in the brief (34 must_not_match cases). The Python re lookbehinds are fixed-length, so strings of the form "<unit>, The Hong Kong Polytechnic University" for the excluded units are rejected only for the listed lead-ins.

## Units
- COMP Department of Computing: full. DSAI Data Science and AI: full (founded 2024-07-01 in Engineering; Faculty of Computer and Mathematical Sciences from 2025-01 with COMP and AMA). EEE (formerly EIE): affiliated. AMA: affiliated (share test). ISE and Aeronautical: not listed.
- Listing URLs probed live 2026-12-09 (HTTP 200): comp, dsai, eee(redirect-free path), ama under www.polyu.edu.hk.

## Hosts
3 live (www.polyu.edu.hk, theses.lib.polyu.edu.hk, ira.lib.polyu.edu.hk), 0 wayback-only, 0 none; school_hosts: 0 inconsistent. robots groups: only `*` disallows of search paths; no AI-agent rule.

## Owner questions
1. DSAI full vs affiliated (recommend full; pre-2024 DSAI-area faculty sit in COMP/EEE/AMA/ISE and enter by those listings or the share test).
2. HKCC/SPEED out (recommend out).
3. Shenzhen Research Institute out per D-0135 (recommend out).
