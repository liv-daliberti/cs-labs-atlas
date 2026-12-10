# UCL stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099/D-0103): the legal University College London and its domestic institutes; UCL East counts; overseas (Qatar, Australia) out.

## Verified (local snapshot only; no API call; live ROR not queried)
- Primary id I45129253 (ROR 02jx3x895, GB, education) is the first openalex id. Its only parent is the University of London I124357947 (never excluded, not listed). Lineage = itself + 17 children.
- Children kept in the lineage (UCL institutes or UCL-hosted units): Queen Square Institute of Neurology I4405260083, Gatsby Unit I4405268824, Sainsbury Wellcome Centre I4396570676,
  Wellcome Centre for Human Neuroimaging I165524941, School of Pharmacy I4405283614, MRC CTU at UCL I4210091428, MRC Prion Unit I4210134576, MRC LMCB I4210093127,
  MRC Unit for Lifelong Health and Ageing I4210139815, Wellcome/EPSRC CISS I4210122016.
- Related, regex-only (joint children): UCL BRC I4210138523, NIHR Moorfields BRC I4210088407, Institute of Structural and Molecular Biology I4210157240 (joint with Birkbeck).
  Hospitals/trusts, related regex-only: UCH, UCH Westmoreland St, UCLH trust, Eastman Dental Hospital, GOSH (+trust), Royal Free (+trust), Whittington, RNOH (+trust), Moorfields, NHNN, Wellcome Trust Centre for the History of Medicine. Barts Health left unlisted (Queen Mary's trust).
- Excluded: UCL Qatar I4210089544, Sierra Leone Urban Research Centre I4210149513 (joint, overseas), UCL Hospitals Charitable Foundation I4392738225 (charity). No atlas school's id is in the excluded list (checked against schools/*.toml and primary-ids.json).
- Left UNLISTED: COMET I4210147017 (lineage holds Oxford and Cambridge, both atlas schools; not in any charter). Never swept: Crick I2801081054 and Alan Turing I4210128584 (not UCL lineage children; listed nowhere in the atlas), University of London, KCL, QMUL, Birkbeck, LSE, City, Imperial (atlas: regex only).
- Institute of Education, SSEES, Eastman Dental Institute, Institute of Child Health have no snapshot institution record of their own (their works carry I45129253); the regex covers Eastman and ICH.
- Regex: 23 must_match and 35 must_not_match cases (person@ addresses only). Exclusions are in the main regex by lookahead (the checker tests only the main regex): UCLH and "University College London Hospitals", UCL Qatar/Australia, UCLouvain/Universite catholique de Louvain "(UCL)", UCLA/UCLan, ucl.ac.be, University College Dublin/Cork/Utrecht. `school_config.py --check ucl` passes.
  Note: a UCLH-only byline string is not matched by the main regex; "UCL Hospitals" strings that also name UCL elsewhere still match.

## Departments and units
- CS (full): Department of Computer Science; listing `www.ucl.ac.uk/engineering/computer-science/people/academic-staff` (the page is a pointer to UCL Profiles; stage 1 must establish the real list source and the pre-2023 `www.ucl.ac.uk/computer-science/people` and www.cs.ucl.ac.uk captures; nothing was captured).
- Affiliated: Gatsby Unit (now `www.ucl.ac.uk/life-sciences/gatsby`, old www.gatsby.ucl.ac.uk redirects there), AI Centre (a centre: people have homes elsewhere; `center_units`), EEE, Statistical Science, Information Studies. The AI Centre sits in the Faculty of Engineering, with CS; Gatsby is a separate unit mixing ML theory and neuroscience, so affiliated, not full.

## Hosts (5): 2 live, 2 wayback-only, 1 none; 0 inconsistent
www.ucl.ac.uk live (robots allows; probe ok through school_web; plain curl sometimes met a Cloudflare challenge on /gatsby, /statistics, EEE paths: stage 1 must watch for 999s and fall back to Wayback), profiles.ucl.ac.uk live (robots: only */publications$ disallowed), www.cs.ucl.ac.uk wayback-only (robots unreachable), www.gatsby.ucl.ac.uk wayback-only (301 to the new site), discovery.ucl.ac.uk none (robots names ClaudeBot Disallow /, Crawl-delay 30). iris.ucl.ac.uk redirects to profiles; not listed.
Thesis: kind none, robots disallowed-for-ai-agents.

## DBLP scan
`tools/dblp_affiliated.py ucl --pubs` (local dump): pass 1 found 574 persons (affiliation note or ucl.ac.uk URL).

## Owner questions
1. MRC units hosted at UCL, SWC, Gatsby and WCHN are kept in the lineage as UCL units. Recommend keep (people count only under the CS-related rule).
2. Joint BRCs and ISMB are related regex-only, Sierra Leone Urban Research Centre and the Charitable Foundation excluded. Recommend keep.
3. Gatsby Unit affiliated rather than full. Recommend affiliated until stage 1 shows its listing carries ML faculty with Gatsby as their only unit.
4. COMET is left unlisted (Oxford/Cambridge lineage). Recommend keep.
