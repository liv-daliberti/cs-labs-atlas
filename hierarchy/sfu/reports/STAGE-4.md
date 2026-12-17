# SFU stage 4: appointment periods

## First pass (claude-s4-1217, 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated, deep. Gate 4: 1 open -> 0 (pass).
- Extracted periods kept after reading every quote: William Hsiao 2020, Nadine Provençal 2017, Tania Bubela 2017-2024.
- Removed: Marni Mishna 2023 (a PIMS Deputy Director term, not an SFU start) and Yue Wang 2017 (a promotion to Professor;
  she was Associate Professor from 2009).
- One quote cut before a contact detail.
