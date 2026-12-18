# Monash: stage 4 (faculty periods and gap years)

Campaign: every school through gate 4 (owner 2026-12-17, D-0187), coordinator claude-s4-1217.

## 2026-12-18 first-pass runner output (periods_school.py), reviewed by the coordinator

The runner (fetch, extract, gaps, extend, deep) was stopped during `deep` on 2026-12-18 after it had proved one year in 33 per-PI records; the remaining holes are department-years and go to a department-first round. Gate 4 open: 65 before, 56 after.

- Gap years closed by dated captures (`gaps` step), each a bridged period with a lower-bound start, no end, and `asof` at the last dated source: Aamir Cheema 2017, Simon Colton 2019, Dragan Gasevic 2019, Nemai Chandra Karmakar 2019, Arthur J. Lowery 2019, Amrik Sohal 2021, Bonsoo Koo 2021, Ian M. Wanless 2019. Sources are Faculty of IT and ECSE staff lists, research.monash.edu person pages and the faculty person lists, all Wayback captures.
- Quotes that carried a staff email were split around it into a `quotes` list, so no contact detail is committed (Cheema, Colton, Gasevic, Sohal, Koo).
- `faculty-periods.json`: Frada Burstein 1992 ("has been working with the Faculty of Information Technology at Monash University since 1992", research.monash.edu captures 2019 and 2026).
- `gap-year-evidence.json` and `department-gap-years.json` record the pages tried per PI and per department-year.
- Open after this round: 56 PIs, holes mostly in 2018, 2020 and 2021 between Faculty of IT listings.
