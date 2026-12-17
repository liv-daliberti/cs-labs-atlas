# CUHK-Shenzhen stage 4

## Periods for PIs with no listing year (D-0189, 2026-12-17)

74 census additions had no listing year (they were admitted on ORCID role rows, own homepages or Scholar pages), so gate 4 listed
"no period, listing years []". Each now has a reviewed period in `census-overrides-school.json` (`reviewed: s4_addperiods_20261217`)
from school pages only; no ORCID row is used as a source.

- Rung 1 (explicit appointment statement or dated career span with a rank): Junting Chen 2019, Yutian Li 2017, Ying-Chih Chiang 2020,
  Tianshu Yu 2021, Kai Zhou 2023, Li Qiu 2024, and five roster rows that state the announced start ("to join in ... YEAR":
  Pinjia He, Liyan Xie 2021, Rui Chen 2024, Juexiao Zhou, Tianyang Hu 2025).
- Rung 2 (earliest dated official capture with a professor-rank title, lower bound): the rest, from the school's own SSE, SDS, SAI and
  medical-school rosters and profiles (Wayback captures stored in `schools/cuhksz/raw/school-captures.sqlite`), plus own homepages
  for Jun Han (2022) and Qingyu Li (2025, fetched through the kit). Papers before a lower-bound start are not admitted.
- Ends: none; no retirement or departure statement was found (D-0148).
- Left open (2): Wenye Li (the school's pages say Research Associate Professor; rank question for the owner) and Man-On PUN
  (no stored page links the name to the SSE profile of Simon Pun; identity question already recorded in the census row).

## Last two no-listing-year PIs (coordinator claude-s4-1217, 2026-12-17)

- Man-On PUN: start 2015. Identity: the official SSE profile of 'PUN, Simon' lists his works as 'M.O. Pun' (the 2007 Multi-Carrier
  Techniques book and five 2024 IEEE TGRS papers); DBLP's dump (read locally) credits every one to 'Man-On Pun'. The profile states he
  joined SSE in 2015 and titles him Associate Professor (Assistant Dean 2016-2019). Strict D-0189 fallback: 2021 (first dated roster row).
- Wenye Li: start 2016 under the owner's case-by-case rule for CUHK-SZ (D-0185): his SDS profile says he joined CUHK(SZ) and SRIBD in
  Aug. 2016 and titles him Research Associate Professor. Owner may reverse (research track; fallback start 2024).

Gate 4: 2 -> 0 open (pass).
