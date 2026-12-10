# TU Delft stage 0 report (2026-12-09, TUDELFT-S0-1209, scope D-0135)

## Verified
- Primary id I98358874 (ROR 02e2c7k09) from the local snapshot institutions table; no OpenAlex API call. Lineage children read: QuTech I4210145640 (lineage TNO + QuTech + TU Delft: joint, excluded) and TU Delft OPEN Publishing I4387153198 (TU Delft-only, kept).
- Associated ids not swept: 4TU I4388446384, Reinier de Graaf Hospital I4210099110, Holland Particle Therapy Center I4403386668, Pandemic and Disaster Preparedness Center I4405268770, Soehngen Institute I4405281572. IHE Delft I2799973717 is separate (own root): regex and excluded_regex only. TNO I148297040 and no other atlas school's id is excluded; the parent is never excluded.
- `school_config.py --check tudelft`: ok. `school_hosts.py tudelft`: 4 hosts, 0 inconsistent.

## Hosts
| host | use | note |
|---|---|---|
| www.tudelft.nl | live | robots allow, probe ok |
| microelectronics.tudelft.nl | wayback-only | https times out from the project host (30/60 s); http only 301s |
| repository.tudelft.nl | wayback-only | robots 200 (Crawl-delay 20 in a second `*` group; school_hosts records 2.0, so honour 20 by hand); home page timed out at 30/90/120 s |
| research.tudelft.nl | wayback-only | Cloudflare challenge, robots 403 |

## Units
Full: Software Technology (ST), Intelligent Systems (INSY) (EEMCS "Computer Science (INSY & ST)"). Affiliated: Electrical Sustainable Energy, Microelectronics, Quantum and Computer Engineering, Applied Mathematics (DIAM). No listing discovery was done (stage 1); both full departments share the EEMCS professors page as a placeholder slot. TPM's ICT section and Industrial Design Engineering are not included: no faculty listing of their own was verified at stage 0 (the TPM ICT guess URL returned 404).

## Owner questions
1. TPM ICT section and IDE as affiliated units: recommend deferring to stage 1 unless a own-listing page is found.
2. repository.tudelft.nl and microelectronics.tudelft.nl are marked wayback-only for unreachability, not a challenge; recommend re-probing from another host before stage 1.
