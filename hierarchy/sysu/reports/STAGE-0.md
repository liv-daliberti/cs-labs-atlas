# Sun Yat-sen University (sysu): stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099 / D-0103). Primary OpenAlex id I157773358 (ROR 0064kty71), checked against the local snapshot; no OpenAlex API calls, no stage 1.

## Ids
- Lineage: I157773358 plus six children that OpenAlex files under it and that stay in the lineage: Zhongshan Ophthalmic Center I4401726874, National Supercomputer Center in Guangzhou I4405256355, and four State Key Laboratories (Optoelectronic Materials I4391767867, Oncology in South China I4391768007, Ophthalmology I4391768270, Pest Control I4391768288). None is another atlas school's id.
- Related, regex-only: eight affiliated hospitals (First I4210128921, Third I4210146956, Fifth I4210113039, Sixth I4210093460, Seventh I4210096354, Eighth I4387154481, Sun Yat-sen Memorial I4210097354, Cancer Center I4210146711), Hospital of Stomatology I4387155047, Solar Energy Research Institute I4210119259. None holds the primary in its lineage, so related status cannot strip it.
- Excluded: National Sun Yat-sen University I142974352 (Kaohsiung, TW), Koo Foundation Sun Yat-Sen Cancer Center I4210136900, Peng Cheng Laboratory I4210136793, Southern Marine Science and Engineering Guangdong Laboratory Zhuhai I4391012567 / Guangzhou I4210106122, Guangdong Laboratory of AI and Digital Economy (Shenzhen) I4405260597. None appears in any other charter (grep checked) and none has the primary in its lineage.
- Left unlisted/unswept: SYSU-CMU International Joint Research Institute I4210129003 (its associated list holds Carnegie Mellon, an atlas school; never excluded), Guangzhou Women and Children Medical Center, Hainan Eye Hospital, Shantou Central Hospital (own identity), Guangzhou Laboratory, Pazhou Lab (no SYSU lineage).
- Campuses: Guangzhou (South/North/East), Zhuhai and Shenzhen are one legal university with no separate OpenAlex id: in scope under D-0135. SYSU Nanfang College and Xinhua College (independent colleges) are held by excluded_regex and the lookahead in the regex.
- Regex rejects National Sun Yat-sen University through lookbehinds (national / nat. / natl.) plus excluded_regex (NSYSU, 国立/國立中山大学); also Zhongshan Hospital (Fudan), Zhongshan city institutions, GDUT, SCUT, Jinan, Guangzhou University. Old name "Zhongshan University", 中山大学, Sun Yat-sen Memorial Hospital and Zhongshan Ophthalmic Center are in the regex because their strings often omit the university. National Supercomputer Center in Guangzhou is deliberately not in the regex (NUDT authors name it too).

## Units
- Full: CSE = School of Computer Science and Engineering (cse.sysu.edu.cn); CYBER = School of Cyber Science and Technology (Shenzhen; HUST cyber precedent).
- Affiliated: School of Software Engineering (Zhuhai), School of Artificial Intelligence, School of Systems Science and Engineering, School of Electronics and Information Technology. Listing URLs are stage 1; the hostnames cst/ses/seit/sai/sse are my best guesses and must be verified then.

## Checks
- school_config --check sysu: ok (18 must_match, 24 must_not_match).
- school_hosts sysu: 9 hosts, 0 inconsistent. live: www.sysu.edu.cn (robots 404, probe ok) and web.archive.org; wayback-only: cse, sse, sai, seit (robots.txt returns 403, a WAF denial, not an AI-agent group), cst, ses, faculty (robots.txt unreachable/timeout).
- dblp_affiliated sysu --pubs (local dump): 999 persons; no National Sun Yat-sen / Kaohsiung notes among them.
- Gate 0 snapshot part depends on shared merge job 32802514.

## Owner questions
1. CYBER full, Software/AI/Systems/Electronics affiliated (HUST precedent); recommend keep, revisit after stage 1 rosters.
2. Hospitals related and regex-only; recommend keep. Zhongshan Ophthalmic Center and the Supercomputer Center stay as lineage children (swept); recommend keep.
3. 403-robots hosts set wayback-only rather than none; recommend keep.
