# Columbia stage 4: appointment periods (2026-12-11)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 36 open items
(PIs whose professor-rank span had listing gaps and no reviewed period).

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep columbia` (task COLUMBIA-S4-1210, coordinator claude-s4-1210).
- extract: 7 statements were found, and 4 were kept in `faculty-periods.json`: Peter N. Belhumeur (joined Columbia 2002),
  Angelos D. Keromytis (2001–2017, his own statement), Hod Lipson (joined 2015) and David D. Yao (Assistant Professor at Columbia
  from 1983). Yao was at Harvard in 1986–88, so 1983 is a lower bound that does not reach the 2016+ window.
  Changed by hand:
  - Julia B. Hirschberg 2012 removed: that year is the start of her term as department chair, not her appointment.
  - Itsik G. Pe'er 2008 removed: the quote is about his former student Yufeng Shen.
  - A duplicate Yao record was merged.
- gaps + deep: 6 PIs had every gap year closed by dated captures of their own pages (columbia.edu/~uni, ee.columbia.edu/~uni)
  and the Engineering Bulletin PDFs (2017–18, 2025–26). Each got a reviewed `periods` entry in `census-overrides-school.json`:
  Chris Wiggins, Adam N. Elmachtoub, John Wright, Michael I. Weinstein, Peter R. Kinget and Qiang Du.
  - 29 PIs got `unproven_years` and `why_unproven`.
  - No CDX lookup failed, so no redeep round ran.

**Gate 4: FAIL, 29 UNRESOLVED** (18 period, 106 contiguous listings). Gate 3 still passes. The open years fall in two blocks:
- 2018–2024 for 19 PIs, mostly EE, ME, BME, civil engineering and the Data Science Institute. They are listed in the 2017–18 and
  2025–26 Engineering Bulletins, and no dated department list or bulletin for the years in between is stored.
- 2024 alone for 6 IEOR PIs (Bienstock, Goldfarb, Sigman, Goyal, Faenza, Capponi), plus short IEOR/EE gaps for Iyengar, Sethuraman,
  Zhou, Anastassiou and Paisley.

Next: the source ladder (task COLUMBIA-S4L-1210). Work the Engineering Bulletin editions 2018–19 through 2024–25 first (one
dated edition per year would close most PIs), then archived department faculty pages.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (6 `periods`, 29 `unproven_years`).

**Not done here:** no census or build was re-run.

## Source ladder (D-0143, 2026-12-10)

Task COLUMBIA-S4L-1210. Gate 4 before: FAIL, 29 UNRESOLVED. After (gate4_wt.py on this branch): PASS, 0 open (period 47, contiguous listings 106).

**Step 3 closed all 29 PIs: Columbia Engineering Bulletin editions 2018-19 through 2024-25.** The 2017-18 and 2025-26 editions were already
stored. An exact-URL prefix CDX query on `bulletin.columbia.edu/columbia-engineering/bulletin-pdf/` found the seven intermediate editions
(the same series and host), each stored through the kit (`school_web.capture`) in `schools/columbia/raw/school-captures.sqlite`:

| edition (printed) | file | sha256 | year counted |
|---|---|---|---|
| 2018-19 | SEAS_Bulletin_2018_2019_revised_2019.pdf | f49d0d2cf0cbbaa9081705ed1e242e8569de079bc75cb0d4c74d5378556ffd07 | 2018 |
| 2019-20 | Bulletin_2019-2020_Final_Version.pdf | 12b1bba24e9f0e798a52a747af05a39991e5b1ae997a4e3d088c028a3f72e508 | 2019 |
| 2020-21 | SEAS_Engineering_Bulletin_2020_v6.pdf | 5b0e8c26b330eaebda15b6288c5d30e0d9f6f3223e1ce7f3d99c15ad301f282d | 2020 |
| 2021-22 | Bulletin_2021_final.pdf | 4042a57692866bfd91594812c95f32ad159226ed9b61d95442b3cecd4df65cea | 2021 |
| 2022-23 | Bulletin_2022-2023.pdf | 6e18ce0cbd2ad0678c625ca672894617bc6ea3dbc02ac7c381a6ae4ac1127975 | 2022 |
| 2023-24 | Bulletin_2023-2024.pdf | 62dfaa7be0fd31620c37eddc12954a8625a7914c03294820e46f5a477ab6b690 | 2023 |
| 2024-25 | Bulletin_2024-2025.pdf | 002b2739c64947b956aeb996f440ab078070cedc4f2736172b6e27b5d566887e | 2024 |

- The Wayback capture dates (2024-10 and 2024-12) are not the evidence dates. The evidence date is the printed academic-year edition, as for the stored
  2017-18 (counted 2017) and 2025-26 (counted 2025) items; an edition 20XX-YY is counted as XX.
- Text was read with `pdftotext` from the stored bytes. Each PI's name line is followed by the title lines (quotes are the bulletin's own words).
  All 29 PIs are named with a professor title in every edition covering their gap years.
- Department-years closed: EE, ME, BME, civil engineering and DSI-affiliated PIs 2018-2024 (19 PIs); IEOR 2024 (Bienstock, Goldfarb, Sigman, Goyal,
  Faenza, Capponi); Iyengar 2022-24, Sethuraman 2020 and 2024, Zhou 2018-24 (the override listed 2018 too), Anastassiou 2022-24, Paisley 2018-21.
- Each PI got a reviewed `periods` entry `override_period_ladder_columbia_<slug>` (start = first listing year, end null, asof 2025, kind
  `official_catalog` with `proves_years` per gap year, plus the existing listing items), `gap_ladder` per year, and no `unproven_years`.
- 233 evidence items; every sha256 re-checked in the captures table.

Steps 1, 2, 4 were not needed (the bulletin closed every year); the per-PI engineering.columbia.edu/faculty captures dated 2024 also exist in
the store (Smyth, Hendon, Konofagou, Wang, Agrawal) and agree. No D-0148 retirement/departure applies: every PI is titled in the 2025-26 edition.

**Still UNRESOLVED: none.**

Not reachable / caveats: the bulletin's 2018-19 file is the "revised 2019" version. Counting an academic-year edition as its opening year is a
choice (same as the stored 2017-18 and 2025-26 items); if the owner counts the closing year instead, the 2018-24 span is still covered by the seven editions.
