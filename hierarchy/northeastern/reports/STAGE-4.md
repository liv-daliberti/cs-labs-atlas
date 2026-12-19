# Stage 4

## Source points (D-0143, 2026-12-10)

Actual2021–24 university profile biographies inside HTML templates name Renée Miller as University Distinguished Professor. The actual2025 archived profile names her Northeastern visiting/courtesy appointment separately from her Waterloo chair.

The sole remaining appointment-gap person (Renée Miller) now has proof for all 5 previously unresolved calendar years. Stock gate4: pass,0open; all gates0–5: pass. Each source is only a same-year faculty observation; no continuous interval, identity or new publication claim was granted. All prior native package files and managed reviewed inputs were hash-preserved; Princeton’s canonical evidence store was also unchanged.

The exact source evidence, independent reviews, guarded before/after installation and gate readbacks are retained in `reports/schools/og40-stage5-points-20261210/`. Original response bytes remain at their cited capture-store/file paths. Historical unproven search records remain preserved; the stock gate now reads the independently verified positive year proofs in its derived evidence artifact.

## Takeover rounds (D-0187, 2026-12-18/19, claude-s4-1217)


## Source ladder, prep round (D-0143/D-0146, 2026-12-18)

Gate 4 before: 31 open (all "department-year gap [2021-2025]", Khoury). After on the copy: 9 open; 22 PIs closed.

**Source.** Ladder step 2 (other pages of the same year): each PI's own Khoury profile page. The Wayback captures of
`www.khoury.northeastern.edu/people/<slug>/` for 2021-2025 were already in `schools/northeastern/raw/school-captures.sqlite`
(earlier passes stored them but read them as empty because the page body sits in HTML templates). Each page's hero block
(`headline` = name, `supporting-copy` primary line, or `single-people__header-*` in 2025) names the PI with a professor title
(Assistant/Associate/Professor, distinguished chairs) on Khoury's own host, in the capture's memento-datetime year (D-0148 "own pages
count"). One item per PI-year, kind `profile_capture`, `proves_years` = that year, appended to the PI's existing override period; the
`interpolated_department_gap` items stay as history. Slug variants: carla-brodley, alessandrovespignani.

**Closed (22 PIs fully, 145 items; one fetched this round: Borkin 2021, capture 20210626055654):** Ahmed, Barabasi, Borkin, Choffnes, Cooperman, Desnoyers, Goodwin, Kirda, Marsella, Noubir, Patel, Riedl, Vespignani, Wichs, Oprea, Tip, Ranganathan, Tripakis, Hand, Radivojac, Wong, Fallis.

**Still open (9 PIs, one year each unless noted):** Brodley 2021, Lazer 2021, Nita-Rotaru 2021, Riedewald 2021, Shivers 2021 and 2025,
Viola 2021, Dunne 2024, Nguyen 2021, Shelat 2021. For all but Nguyen and Shelat the Wayback CDX for the profile URL in that year
is stored in the cdx table and lists status-200 captures (Brodley 16, Lazer 12, Nita-Rotaru 6, Riedewald 3, Shivers 8 (2021) and 5 (2025),
Viola 9, Dunne 8); only the capture fetch is missing because the shared Wayback slot was saturated (503s, 6-12 min per request).
Nguyen and Shelat 2021: CDX not yet run. Coordinator action: `work/cap_ne.py <slug>...` (in this prep dir) fetches one capture per PI-year
through the kit, then `work/ev.py` + `work/apply.py` (run from schools/northeastern) add the items. Shivers 2025 and Dunne 2024 each
have a stored capture that is a stub without the profile (no name), so they need a different capture.

**D-0191 marks:** none. **Owner questions:** none; recommend no `searched_no_source`, since captures are known to exist.

## Round 2 (prep, 2026-12-18): the nine open PI-years closed

Gate 4 on the copy: 9 open -> 0 open (31 -> 9 -> 0 over two rounds); gate "pass", period 110, contiguous_listings 145.

**Source.** Same ladder step 2 as round 1 (own Khoury profile page, D-0148), now fetched. Wayback CDX (stored in the cdx table; Nguyen and Shelat 2021 queried this round: 3 and 10 status-200 captures) gave one capture per PI-year, fetched through the kit (`work/cap_ne2.py`, shared slot, 503 back-offs, about 10 min per capture). Each capture's hero block (headline name + primary title line; `single-people__header-*` in 2025) names the PI with a professor title on Khoury's own host in the capture's memento year.

| PI | year | capture (memento) | title line printed |
|---|---|---|---|
| Carla E. Brodley | 2021 | 2021-06-13 | Dean - Khoury College of Computer Sciences, Professor, Executive Director of the Center for Inclusive Computing |
| David Lazer | 2021 | 2021-07-29 | Distinguished Professor |
| Cristina Nita-Rotaru | 2021 | 2021-08-02 | Professor |
| Mirek Riedewald | 2021 | 2021-04-16 | Associate Professor |
| Olin Shivers | 2021 / 2025 | 2021-05-15 / 2025-08-06 | Professor |
| Emanuele Viola | 2021 | 2021-06-13 | Associate Professor |
| Cody Dunne | 2024 | 2024-07-10 | Associate Professor |
| Huy Le Nguyen | 2021 | 2021-04-20 | Assistant Professor |
| Abhi Shelat | 2021 | 2021-05-13 | Associate Professor |

Shivers 2025 and Dunne 2024 used a capture other than the stored stubs (2025-01-09 and 2024-02-05, which lack the profile body).
Items: kind `profile_capture`, one per PI-year, appended to the PI's gap period; `interpolated_department_gap` items kept as history.
Quote shape: `<name> [...] <title line>` with the quote_context used in round 1. Each was checked: the name occurs in the page text and the title occurs within 300 characters after it (clean text of the stored capture). A first build repeated the name three times (the hero div nests it); fixed to one copy before the gate.

**D-0191 marks:** none needed. **Owner questions:** none. Round-2 helpers: `work/cap_ne2.py`, `ev.py`, `apply.py` (the last skips years that already have a profile_capture). Pre-round copy: `work/overrides.before-r2.json`.

Coordinator review (2026-12-19): all 155 new profile_capture items were re-verified. Each cited sha256 is in the northeastern capture store, and in the tag-stripped page the title follows the name within 300 characters. No item already on main was removed. Brodley 2021 ('Dean - Khoury College of Computer Sciences, Professor, ...') counts: the page prints the professor title with the deanship (as D-0210(2)).
