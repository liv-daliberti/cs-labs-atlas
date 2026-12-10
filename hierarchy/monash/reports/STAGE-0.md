# Monash University stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099/D-0103): Monash University with its domestic Victorian campuses (Clayton, Caulfield, Peninsula, Parkville).

## Verified
- Primary I56590836 (ROR 02bfwt286, AU) first in ids.openalex; local snapshot only, no API calls, live ROR API not queried. `grep schools/*.toml` shows no other charter lists any Monash, Alfred, IITB-Monash or Prato id.
- Lineage children (11) read. Kept: ARMI I2801239119, Organoid Program I4405272615, National Trauma Research Institute I4210142652 (Alfred/Monash; flagged).
  Excluded: Monash Malaysia I11662577, Monash Indonesia I4405262958, IITB-Monash Research Academy I2802772015 (its lineage holds IIT Bombay I162827531, not an atlas school, so no one else's sweep loses it),
  Monash European Research Foundation ETS I4401200314 (Prato-linked), ARC CoEs I4210124896 / I4210146297 / I4210155873, ANZCA Clinical Trials Network I4392021228.
- Left unlisted, regex-only keep-out: Monash Prato Centre I2801208038 (no Monash parent), SEU-Monash Joint Graduate School (no OpenAlex id), Monash Suzhou. Monash Health I4210121067, Children's Hospital, IVF, MIMR and Burnet are unswept.
- Related, regex-only: Alfred Health, The Alfred, Monash Medical Centre, Box Hill, Frankston, Jessie McPherson.
- Regex: 14 must_match / 18 must_not_match; negative lookahead for Malaysia/Indonesia/Prato/Suzhou/Sunway after "Monash University", lookbehind against "Southeast University-Monash"; excluded_regex names the same entities plus IITB-Monash and Jeffrey Cheah School. `school_config.py --check monash` passes.
- Departments: Faculty of Information Technology as ONE full unit (IT); ECSE affiliated. Listing URLs are guesses for stage 1; nothing was fetched.

## Hosts
www.monash.edu: robots.txt HTTP 403 -> wayback-only; `wayback_only_suffixes = ["monash.edu"]`. bridges.monash.edu (thesis): robots HTTP 202 -> use none, thesis robots disallowed. 2 hosts, 0 inconsistent.

## DBLP scan
`tools/dblp_affiliated.py monash --pubs` (local dump): 396 persons, in schools/monash/derived/dblp-affiliated.json (untracked). Five of them carry a Malaysia/Indonesia note beside (or instead of) a Clayton one; they matched by monash.edu URL domain; stage 2 must resolve them by campus.

## Owner questions
1. FIT as one full unit vs its three departments (created about 2019-20; before that a single school of IT). Recommend the faculty as one unit.
2. Hospitals: the brief's "regex-only only if lineage children" vs D-0135 "hospitals related": the six associated hospitals are listed related (Sydney precedent). Recommend keeping.
3. National Trauma Research Institute (lineage child, Alfred-linked) is kept. Recommend keeping.
