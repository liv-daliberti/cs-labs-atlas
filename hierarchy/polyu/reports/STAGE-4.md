# PolyU stage 4: appointment periods

## First pass (claude-s4-1217, 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated, deep. Gate 4: 39 open -> 38.
- Extracted periods: 20, of which 17 kept after reading every quote. Removed: Ming Zhang 2003 (a one-month Johns Hopkins stint;
  his PolyU lectureship began in 1999), Norah Xiaolu Wang 2019 (the year belongs to a neighbouring CV line) and Sylvia Xihui Liu 2011
  (a visiting post). Zhibin Zhou: end 2025 removed, because the quote says he continues at PolyU from 2026.
- Open: 37 PIs are census additions with no listing year. Gap search cannot reach them; each needs an explicit, dated appointment
  statement. RAYNAL Michel 2020 is UNRESOLVED.

## Census additions without a listing year (POLYU-S4ADD-1217, 2026-12-17, D-0187, D-0189)

Gate 4: 38 open -> 1 (RAYNAL Michel 2020, a gap-year PI, not part of this job). The 37 census additions were admitted on the PAIR
Annual Report 2021/22 (observation point 30 June 2022) and have no listing year, so each gets a reviewed period
(`override_period_s4add_polyu_*`, reviewed `s4_addperiods_20261217`) under D-0189 rung 2: the start is the year of the earliest dated
official source naming the PI with a professor-rank title at PolyU, and it is a lower bound (papers before it are not admitted).
No end: no retirement or departure statement was found (D-0148).
- 24 PIs start 2022 on the PAIR report alone (kind `earliest_dated_official_profile`; evidence is the report's own date sentence plus the PI's
  table row; the rank is the census-admitted rank, from the table heading).
- 13 PIs start earlier on a dated Wayback capture of the department staff list (stored in schools/polyu/raw/school-captures.sqlite):
  CEE 2020-10-25 (Hsu Shu-chien Mark, Zhao Qi), BRE 2021-04-11 (Zayed, Fan Hongqin, Seo, Siu), BEEE 2021-10-20 (Niu Jianlei, Wang Shengwei,
  Mak Cheuk Ming, Xiao Fu Linda, Jiang Liming, You Ruoyu), ME 2021-03-05 (Li Mengying; the ME list of 2020-09-24 does not name her).
- No rung-1 (explicit appointment statement) source was used: PolyU Scholars Hub (research.polyu.edu.hk) answers robots with 403 and is not read.
- Not searched: Wayback lists before 2022 for ABCT, LSGI (earliest captures 2022-01), SFT (2022-08), HTI, AP, RS and the other
  departments; earlier PAIR annual reports are not archived (CDX shows only the 2023 and 2024 reports and the 2021/22 cover).

## Searched-no-source sweep (claude-polyu-sns-1217, 2026-12-17, D-0191)

RAYNAL Michel 2020: no earlier ladder round existed, so it is not markable. One round done: the four stored 2020 COMP staff lists omit him (he is listed 2017-2019 and from 2021), and the profile and index CDX have no 2020 copy. Left open with its log; a second round (annual report, news) would allow marking.

## SNS leftovers extra round (claude-sns2-1217, 2026-12-17, D-0191)

- RAYNAL Michel 2020: second round done, not closed, MARKED searched_no_source (rounds 2: the earlier SNS round plus this one). New this round: CDX prefix of the department's staff site for 2020 (57 URLs; the root page 2020-07-01 and /staffs/research 2020-10-24 read, no mention of him), new-era profile URL (no capture 2019-2021), live profile (present title only, no span), web search for 2020 news/seminar/annual report (none). His own CV (team.inria.fr, "Distinguished Chair Professor ... (2017-2020)") and the PolyU Scholars Hub are barred by robots for our crawler, so neither was fetched; owner could rule on the CV span if robots changes.
- Gate 4: 1 open -> 0 (searched_no_source 1).
