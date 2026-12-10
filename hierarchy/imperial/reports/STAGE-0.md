# Imperial College London: stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099/D-0103). Primary OpenAlex id I47508984 (ROR 041kmwe10), verified from the local snapshot institutions table only; no API call.

## Lineage (8 children, all read before placing; snapshot shows 0 works under each so far)
All excluded as joint or separately run: KIOS (University of Cyprus centre) I4405255610; Abraham de Moivre I4405277948, Ayrton-Blériot Engineering Laboratory I4405278172, "Antoine Lavoisier" Multiscale Metabolism IRL I4405278388 (CNRS-Imperial); John Adams Institute I4400008925 (Oxford/RHUL/Imperial); MRC CoRE Restorative Neural Dynamics I4405263025 (multi-institution); MRC London Institute of Medical Sciences I4210161592 (MRC-owned); MRC Centre for Environment and Health I4392738229 (Imperial with King's). The parent id is never excluded.

## Related, regex-only
Imperial College Healthcare NHS Trust I153355300, Hammersmith I2801748203, St Mary's I4210106957, Charing Cross I2802369498, Chelsea and Westminster NHS FT I2799869770, West Middlesex University Hospital I2801629893. Other associated hospitals (Ealing, Mount Vernon, Northwick Park, Harefield, Hillingdon, St Peter's, St Mark's, Royal Marsden), The George Institute, the Healthcare Charity and Imperial Consultants are left unswept and unlisted.

## Regex
Matches "Imperial College" (any form, incl. "of Science, Technology and Medicine", Business School) and imperial.ac.uk / ic.ac.uk hosts; does not match "Imperial College Healthcare NHS Trust" alone, the Abu Dhabi Diabetes Centre, Imperial College of Toronto or of Business Studies (Pakistan), Imperial Valley College, Imperial War Museum, other "Imperial" strings, KCL/UCL/QMUL/RHUL.

## Units and hosts
Department of Computing full (COMP). Affiliated: Electrical and Electronic Engineering (peoplefinder page, dynamic), Mathematics (own academic-staff listing; statistics/ML groups). Data Science Institute and I-X: no own faculty listing found (probed paths 404), so not listed. Hosts: www.imperial.ac.uk live, spiral.imperial.ac.uk live (2 hosts, 0 inconsistent; robots allow, no AI-agent group, probes ok). The site reorganised: old /engineering/departments/<dept>/ and /natural-sciences/departments/mathematics/ paths 301 to /computing/, /electrical-engineering/, /mathematics/; charter slots use the current paths, stage 1 must add the legacy path keys for older Wayback years.

## Owner questions
1. MRC LIMS and MRC CEH excluded as MRC-owned / joint; include if the owner counts them as Imperial units (recommend: keep excluded).
2. Related hospital set limited to ICHT group plus Chelsea and Westminster and West Middlesex (recommend: keep).
3. Data Science Institute / I-X as affiliated units if a faculty listing appears at stage 1 (recommend: add then).
