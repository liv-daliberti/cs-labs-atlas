# PolyU stage 4: appointment periods

## First pass (claude-s4-1217, 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated, deep. Gate 4: 39 open -> 38.
- Extracted periods: 20, of which 17 kept after reading every quote. Removed: Ming Zhang 2003 (a one-month Johns Hopkins stint;
  his PolyU lectureship began in 1999), Norah Xiaolu Wang 2019 (the year belongs to a neighbouring CV line) and Sylvia Xihui Liu 2011
  (a visiting post). Zhibin Zhou: end 2025 removed, because the quote says he continues at PolyU from 2026.
- Open: 37 PIs are census additions with no listing year. Gap search cannot reach them; each needs an explicit, dated appointment
  statement. RAYNAL Michel 2020 is UNRESOLVED.
