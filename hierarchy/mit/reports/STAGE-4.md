# MIT stage 4 report

## Source ladder (D-0143, 2026-12-11)

Gate 4 before: 12 UNRESOLVED PIs (Lo, Berners-Lee, Cafarella, Clark, Glass, Kagal, Katz, O'Reilly, Oliva, Shrobe, Weitzner, Sollins), each missing 2022-2025.
Gate 4 after: 0 open (126 contiguous listings, 163 periods).

**Department-year group.** All twelve are CSAIL principal-investigator rows; the same four years (2022-2025) were missing for all of them, which pointed to one missing roster source, not twelve absences.

- Step 1 (other copies of the listing). The archived HTML copies of `csail.mit.edu/people?person[0]=role:299` exist for 2022-2025 (CDX: 2022-01-27, 2022-02-16, 2022-07-11, 2022-08-10, 2022-12-02, 2023-03-09, 2023-10-02, 2024-09-10, 2024-12-08, 2025-06-14), but the stored 2022-08-10 copy is a 430-character script shell with no names. The EECS faculty pages stored for 2022-2025 name only Clark among the twelve.
- Step 4 (data behind the browser-built list). The CSAIL directory is built from a Solr API (`csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people`). The Wayback Machine holds dated captures of that API's JSON, including the full people list filtered to Principal Investigators, Core/Dual, Associates and Emeritus. Four captures were read through the kit and stored: 2022-05-18, 2023-07-12 (and 2023-12-20 for Sollins, who is not in the July list), 2024-03-11 and 2025-03-25. Each names the PI with his or her title; the quotes are the record's own words (for example "Boris Katz Principal Research Scientist (Core/Dual)"). The 2024-06-20 capture of a wider query is cut at row 216 before the letter S and was not used.

**Closed (11 PIs, evidence per year, kind `archived_json`).** Lo (Professor), Cafarella, Glass, Kagal, Katz, O'Reilly, Oliva, Shrobe, Weitzner, Clark and Sollins (research-scientist titles). Periods start at each PI's first listed year with no end, as `periods_school.py deep` writes them.

**D-0148 retirement (1 PI).** Tim Berners-Lee is "Professor (Core/Dual)" in the 2022-05-18 capture and "Professor Emeritus (Emeritus)" in the 2023-07-12, 2023-12-20, 2024-03-11 and 2025-03-25 captures. His period is 2016-2022. No retirement date is printed; the end is the last proven active year. The 2024-2026 emeritus listings are post-retirement and prove no active year.

**Still UNRESOLVED:** none.

## Notes for the owner
- The 2022-2025 evidence is a directory the department itself publishes, but we read it from Wayback captures of the API, not from a rendered page.
- Berners-Lee's end year (2022) is a lower bound: the emeritus date lies between 2022-05-18 and 2023-07-12. If the owner wants a printed date, an MIT news or emeritus announcement would fix it.
