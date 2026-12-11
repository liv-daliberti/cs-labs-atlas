# Johns Hopkins stage 4 (period proof)

Stage 4 proves each PI's span of ladder (or courtesy) years. Gaps are never accepted (D-0143); the source ladder below was worked
for every UNRESOLVED PI-year of the gate-4 list of 2026-12-11.

## Source ladder (D-0143, 2026-12-11)

Gate 4 before: 10 UNRESOLVED PIs, 23 PI-years. After: 1 UNRESOLVED PI (1 PI-year); 9 PIs closed. Every cited page is in
`schools/jhu/raw/school-captures.sqlite` (table captures); each sha256 was read from that table.

### Key finding: the Whiting School "Faculty & Research Directory" (engineering.jhu.edu/faculty/)
Its 2017-02-06 and 2018-04-03 captures are server-rendered lists "Surname, Given  Title" and were never read as listings. The 2018-04-03
copy closes four 2018 gaps at once. The 2023 copies are browser-built (no names), so they close nothing.

### Step 1/2: captures already in the store, never read as listings (no Wayback request)
| PI | years | source |
|---|---|---|
| Noah Cowan | 2021 | ECE faculty list 2021-01-21 and his ECE page 2021-01-28 ("Professor, Primary Appointment: Mechanical Engineering") |
| Noah Cowan | 2022 | LCSR faculty page 2022-01-19 and 2022-06-26 ("Professor, Department of Mechanical Engineering"; the ECE list had dropped him) |
| Paul Smolensky | 2017, 2020, 2021, 2023, 2024 | Cognitive Science people page, one capture per year, "Krieger-Eisenhower Professor" |
| G. Chirikjian, J. Brown, Chen Li | 2017 | LCSR faculty page 2017-02-13 (Professor / Assistant Professor, Department of Mechanical Engineering) |
| J. Brown, Chen Li | 2020 | LCSR faculty page 2020-02-18 |

### Step 3/5: pages fetched through the kit
| PI | years | source |
|---|---|---|
| Chirikjian, Brown, Chen Li, Popel | 2018 | Whiting School directory 2018-04-03 (CDX of the directory URL lists 2018-01-02, 04-03, 06-19). lcsr.jhu.edu/people has no 2018 capture (CDX prefix query empty) |
| Aleksander Popel | 2018 | also his own BME profile 2018-05-18 (URL era faculty_staff/, "Aleksander S. Popel, PhD Professor") |
| Daniel Povey | 2017, 2018 | Whiting School directory 2017-02-06 and 2018-04-03: "Povey, Daniel Associate Research Scient[ist]" (see below) |
| Reno Kriz | 2023 | CS Joint, Affiliate, and Research Faculty page 2023-02-08 ("Research Scientist ... Primary appointment in HLTCOE") |
| Reno Kriz | 2024, 2025 | CS research-scientists page 2024-03-04 and 2025-03-25 ("Research Scientist, HLTCOE") |
| Wojciech Zbijewski | 2023 | Johns Hopkins Medicine profile 2023-02-11: Titles "Assistant Professor of Biomedical Engineering" (BME faculty page 3 of 2023 is not archived; his BME own page of 2023-03-21 carries no title) |

### Role or class wording that differs from the census rows (owner may reopen)
- Povey 2017-2018: the directory's research-staff title is "Associate Research Scient[ist]"; the census rows of 2016 and 2019 say
  Assistant Research Professor. Kriz is held at Research Scientist class throughout. Periods end at the last listed year (2019 for
  Chirikjian and Povey).

### Still UNRESOLVED
- **Mehran Armand 2018.** Step 1: LCSR has no 2018 capture. Step 2: the Whiting directory 2018-04-03 and the CS faculty list
  2018-08-29 do not list him (joint faculty are on a separate CS page that has no 2018 capture; CDX prefix www.cs.jhu.edu/faculty 2018: 14
  captures, none his). Step 3: e-catalogue.jhu.edu (engineering and arts-sciences full-time-faculty) has no Wayback captures. Step 4: no
  JSON found. Step 5: no 2018 capture of his CS page or his Johns Hopkins Medicine profile in the CDX. Neighbours 2017 and 2019 are LCSR-proven.

### Other not reachable
- The e-catalogue.jhu.edu prefix queries returned nothing; the 2018 BME people list (bme.jhu.edu/people/faculty and complete-faculty URL
  eras) and the 2018 LCSR list have no 200 capture, so the Whiting directory was the only 2018 department-level list.

## Source ladder, leftovers round (D-0143, 2026-12-11, task JHU-S4L3-1211)
Gate 4 before: Mehran Armand [2018]. After: unchanged, still UNRESOLVED. No gap was accepted.
- Orthopaedic Surgery research-faculty pages (hopkinsmedicine.org/orthopaedic-surgery/research/researchers): CDX 2016-2020 returns 0 captures. His BIGSS lab people page (bigss.lcsr.jhu.edu/people) is archived only 2019-08-25 and 2019-10-16. The exact Medicine profile URL has no 2018 capture.
- APL pages: jhuapl.edu is in the charter's excluded hosts; not used. Hub appointment lists are not in the charter and showed no hit for him.
- A different-year source cannot bridge: a 2024-25 move to the University of Arkansas is a departure after 2018, not evidence for 2018.
