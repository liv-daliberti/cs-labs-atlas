# cuboulder — Stage 4 (appointment periods)

Coordinator claude-s4-1217 (D-0187; owner 2026-12-18 takeover). Main had no census-overrides-school.json for cuboulder; this file is new.

## Source ladder (D-0143, 2026-12-18, prep round claude-s4prep-cuboulder-1218)

Base: main at the commit in BASE.txt. Gate 4 on main: 56 open ("no period": the school has no census-overrides-school.json on main). Gate 4 on the prepared copy: 0 open (165 contiguous_listings). Gaps: 53 PIs missing 2018 (department-wide: stage 1 found no 2018 roster capture) and 3 PIs missing 2025 (Dig, Ayanzadeh, Suzuki). All closures are `gap_year_evidence` items (D-0149); no `periods`, no D-0191 marks.

### Sources
1. **2018-19 University Catalog, Revised May 2018** (registrar PDF, www.colorado.edu/registrar/media/700; Wayback 20241227011427, sha256 0b18a5ca...ba4ed, stored in schools/cuboulder/raw/school-captures.sqlite, 11.9 MB). The Faculty section (pp. 20-90) lists every CU Boulder faculty member with rank and unit. 51 PIs closed for 2018 with "Professor / Associate / Assistant Professor: Computer Science" (rank as printed). Edition in force from fall 2018. The kit does not read PDFs: quotes were taken with pdftotext from the stored bytes (the quote contains the printed experts-profile URL, which is a profile link, not a contact).
   Name variants matched by the experts id printed in the entry equal to the id on the PI's census profile URL: Jed Brown = "Kallen-Brown, Jedediah A" (153965), Tom Yeh = "Yeh, Pei Hsiu" (151584), Robin D. Dowell = "Dowell-Deen, Robin DeAnne" (147779). Others by name, rank and degree: Nikolaus Correll ("Nicolaus"), Ben Shapiro ("Shapiro, Ryan Benjamin"), Tamara Sumner ("Tammy R").
2. **CS news item 2017-10-03 "Meet our 15 new faculty members"** (Wayback 20181011060439, sha256 fcc831d7d908613764fb5093a0eeea5a0658b985c01806ded01d3985a5c8696e): "welcomed 15 new tenure-track faculty members for the 2017-18 academic year". Closes Ashutosh Trivedi 2018 (not in either catalog) under the academic-year convention (2017-18 runs to summer 2018).
3. **Own CVs through the kit (live, 2026-12-18), D-0151 career spans**: Danielle Szafir 2018 ("2015-2019 Assistant Professor & Founding Faculty Member, Information Science" with courtesy appointments in Computer Science; not in either catalog) and Ryo Suzuki 2025 ("08/2024 - current Assistant Professor, ATLAS Institute and Department of Computer Science").
4. **2025-26 graduate catalog** (catalog.colorado.edu graduate CS page, Wayback 20250821003733, sha256 eb3d6eaf...7417): "Ayanzadeh, Ramen Assistant Professor; PhD, University of Maryland". Closes Ramin Ayanzadeh 2025 (the census matched the 2026 live catalog by name but not this spelling).
5. **Own course page, Fall 2025** (danny.cs.colorado.edu CSCI 7000-011 F25, live 2026-12-18): "INSTRUCTOR Prof. Danny Dig". Closes Danny Dig 2025 (he is absent from the 2024-25 and 2025-26 catalog lists; his home page mentions an entrepreneurial leave at JetBrains Research).

### Tried and not used
- Legacy www.cs.colorado.edu /people/ and /people/faculty/bytitle.html captures dated 2018-05-07 and 2018-07-27 (same digest as 2016): the page says "This site contains outdated information", so not a 2018 roster.
- /cs/research/complex-systems 20181127 (stored, sha 6d52e023...): lists Bradley, Frongillo, Grochow, Larremore, Tan under "Faculty" without rank; unused, the catalog covers them. Prefix CDX of www.colorado.edu/cs/ for 2018 (534 URLs): only 2 news items, the complex-systems page, the cs-theory site and person pages; no roster.
- 2017-18 catalog PDF (registrar/media/647, sha 0828fd97...efcf023, stored): no entry for Jed Brown, Szafir, Trivedi; not used. Wayback capture of the 2025-07-20 jsonapi people feed (CDX said 200): the Wayback copy answered 404 for the bracket URL (an encoded retry was stopped, not needed).
- catalog.colorado.edu/archive/2018-19/ (website edition): robots `*` Disallow /archive/ and the kit refuses; not fetched. Live www.colorado.edu is marked blocked in the store (js_render false positive 2026-12-11), so registrar PDFs came through Wayback.

### Owner questions
1. Does a rank-less-year inference stand for Trivedi (2017-18 academic-year news item proving calendar 2018) and Szafir (own CV, Information Science with a courtesy CS appointment)? Recommendation: yes for both, per D-0151 and the charter's academic-year rule; flag Szafir as courtesy.
2. The www.colorado.edu host block (store table `blocked`) comes from a js-render false positive on the recaptcha script (stage 1). Recommendation: lift it so live registrar and directory pages are usable.

Coordinator review (2026-12-18): all 56 quotes re-checked against the stored captures (catalog PDF read with pdftotext); the catalog's 'observed' is its printed revision month (2018-05) with the Wayback capture recorded in dated_by. Szafir 2018 (own CV, Information Science with a CS courtesy appointment) and Trivedi 2018 (2017-18 academic-year welcome item) are accepted under D-0151.
