# Source audit: mit / homes (stage 3)

seed `c0c69d0b54cc`, sample hash `6fde9e7643570e48`, 50 of 298 rows, drawn by `codex-all-schools-s34-1219`. The reviewer must be someone else.

A row FAILS only if a source you read proves it wrong (the home department is another unit). Not finding proof is a pass of the recorded evidence, not of the claim: say what you read.

## Adam Chlipala
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=groups&q=%2A%3A%2A&rows=216&start=0",
  "sha256": "777f4cbe2a07fb2e5142aceab224b922b745523cba7fb45cc85b5036956cc922",
  "quote": "\"sm_leads_title\":[\"Adam Chlipala\"] … \"ss_title\":\"Programming Languages & Verification\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Aleksander Mądry
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Temporary Visiting Professor\" … \"ss_title\":\"Aleksander Madry\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Alexandre Jacquillat
```json
{
 "home_department": "Sloan School of Management",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Zaman+AND+%28Tauhid%29%29+OR+%28Jones+AND+%28Graham%29%29+OR+%28Balakrishnan+AND+%28Hamsa%29%29+OR+%28Jacquillat+AND+%28Alexandre%29%29+OR+%28Perakis+AND+%28Georgia%29%29+OR+%28Hidalgo+AND+%28Cesar+OR+C%C3%A9sar%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=1&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "29266e9a2971c7fabdc5e01c7b1ad6c6c942885c2c6e4ebf370839c270783e66",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Jacquillat, Alexandre\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 }, { \"value\" : \"Simchi-Levi, David\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 1 } ], \"dc.contributor.author\" : [ { \"value\" : \"Kasliwal, Mohit\""
 },
 "note": "the census lists one academic unit (Sloan School of Management)"
}
```

## Ali Jadbabaie
```json
{
 "home_department": "Civil and Environmental Engineering",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=5&f.dateIssued=%5B2025+TO+2025%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "eb2c8383b5eef46ce44783da1198934293ca0804640d6c5fd702475e908fd9ca",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Jadbabaie, Ali\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Wang, William Wei\""
 },
 "note": "the census lists one academic unit (Civil and Environmental Engineering)"
}
```

## Antonio Torralba
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Professor\" … \"ss_title\":\"Antonio Torralba\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Arvind Satyanarayan
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=groups&q=%2A%3A%2A&rows=216&start=0",
  "sha256": "777f4cbe2a07fb2e5142aceab224b922b745523cba7fb45cc85b5036956cc922",
  "quote": "\"sm_leads_title\":[\"Arvind Satyanarayan\"] … \"ss_title\":\"Visualization Group\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Asu Ozdaglar
```json
{
 "home_department": "EECS",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://web.archive.org/web/20200125014020id_/http://www.eecs.mit.edu/people/faculty-advisors",
  "sha256": "c817f8231ef01f005c69f2ac7397aa9ba0312f6987fa82e1a169e191cf4db602",
  "quote": "Asuman Ozdaglar EECS Department Head; SoE Distinguished Professor of Engineering; MIT Schwarzman College of Computing Deputy Dean of Academics [AI&D and EE, CS]"
 },
 "note": "the census lists one academic unit (EECS)"
}
```

## Brian Williams
```json
{
 "home_department": "Aeronautics and Astronautics",
 "also": [
  "CSAIL"
 ],
 "basis": "primary_stated",
 "evidence": {
  "url": "https://aeroastro.mit.edu/people/brian-c-williams/",
  "sha256": "7e3b13fb47d64d01e294e2d6a6d129533946b7f79fd1a3680797d08233ad40f2",
  "quote": "Professor of Aeronautics and Astronautics, 2007-Present"
 },
 "note": "The AeroAstro department's own person page lists 'Professor of Aeronautics and Astronautics, 2007-Present' under Positions Held at MIT (live read 2026-11-10; fresh reviewer recommended this quote). His group sits within CSAIL (secondary). Hand review claude-stage3-released-1110."
}
```

## Christopher Terman
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://web.archive.org/web/20210211064853id_/https://www.csail.mit.edu/people?person%5B0%5D=role%3A299",
  "sha256": "f0baa62313d55cd5bc8db1bd7561b55dfefdc75461ffd519918e4267dd5058d9",
  "quote": "Chris Terman Senior Lecturer"
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Collin Stultz
```json
{
 "home_department": "EECS",
 "also": [
  "Institute for Medical Engineering and Science",
  "CSAIL",
  "Harvard-MIT Division of Health Sciences and Technology",
  "RLE"
 ],
 "basis": "primary_unresolved",
 "evidence": {
  "url": "http://www.rle.mit.edu/stultz",
  "sha256": "5634638e908978e68c895482c52975fe068603da7a53b4b60cf1e838db22fec6",
  "quote": "Dr. Collin M. Stultz is a Professor of Electrical Engineering and Computer Science at the Massachusetts Institute of Technology ( MIT ), a faculty member in the Harvard-MIT Division of Health Sciences and Technology, a Professor in the Institute of Medical Engineering and Sciences at MIT , a member of the Research Laboratory of Electronics ( RLE ), and an associate member of the Computer Science and Artificial Intelligence Laboratory ( CSAIL ).",
  "observed": "2026-10-22T18:44:12+00:00",
  "subject": "Collin M. Stultz"
 },
 "note": "Named RLE faculty biography explicitly gives EECS and IMES professorships, plus HST, RLE and CSAIL affiliations. Official EECS profile supplies the canonical IMES name. EECS remains a reporting home only; neither source establishes a formal primary between the ranked units. No tenure-line, rank-date or period assertion is added."
}
```

## Connor Wilson Coley
```json
{
 "home_department": "Chemical Engineering",
 "also": [
  "EECS"
 ],
 "basis": "first_listed_site",
 "evidence": {
  "url": "https://coley.mit.edu/people",
  "sha256": "7d6b458fc9a5f23fbc4a894256df6732ab0482ec8130ee884fd7a9883583c86f",
  "quote": "Connor W. Coley Associate Professor Class of 1957 Career Development Professor Department of Chemical Engineering Department of Electrical Engineering and Computer Science Schwarzman College of Computing Massachusetts Institute of Technology",
  "observed": "2026-10-30T20:18:21+00:00",
  "subject": "Connor W. Coley",
  "kind": "faculty_owned_site",
  "ordered_departments": [
   "Chemical Engineering",
   "EECS"
  ]
 },
 "note": "Owned Coley Group people page names Connor W. Coley with both ranked Chemical Engineering and EECS appointments; the department block lists Chemical Engineering first. Select that reporting home under R-HOME-02 and preserve EECS. This replaces adviser-only metadata as home evidence; source order does not establish formal primary. Existing canonical identity and rank/period records are preserved."
}
```

## Constantinos Daskalakis
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Professor\" … \"ss_title\":\"Costis Daskalakis\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## César A. Hidalgo
```json
{
 "home_department": "Media Arts and Sciences",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Zaman+AND+%28Tauhid%29%29+OR+%28Jones+AND+%28Graham%29%29+OR+%28Balakrishnan+AND+%28Hamsa%29%29+OR+%28Jacquillat+AND+%28Alexandre%29%29+OR+%28Perakis+AND+%28Georgia%29%29+OR+%28Hidalgo+AND+%28Cesar+OR+C%C3%A9sar%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=0&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "e8902959ef0d52ca24debfc3835071be1bf5d5c0f344bd22b8cd7f238b248a5d",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"César Hidalgo.\", \"language\" : \"en_US\", \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Guruprasad, Sanjay\""
 },
 "note": "the census lists one academic unit (Media Arts and Sciences)"
}
```

## David Gifford
```json
{
 "home_department": "EECS",
 "also": [
  "Biological Engineering",
  "CSAIL"
 ],
 "basis": "primary_unresolved",
 "evidence": {
  "url": "https://be.mit.edu/faculty/david-gifford/",
  "sha256": "e7b6986057af296bed2244076cb2bdd442f77d4694aac618fe7cbe9463b68184",
  "quote": "David Gifford, PhD Professor of Electrical Engineering and Computer Science, Professor of Biological Engineering",
  "observed": "2026-10-30T19:18:55+00:00",
  "subject": "David Gifford"
 },
 "note": "Named official Biological Engineering profile states both EECS and Biological Engineering professorships. Preserve CSAIL and the separate EECS Post-Tenure qualification. No source establishes a formal primary, so EECS remains reporting-only with both ranked units explicit. The department-page order is not promoted into faculty-owned first-listed evidence."
}
```

## Dina Katabi
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=groups&q=%2A%3A%2A&rows=216&start=0",
  "sha256": "777f4cbe2a07fb2e5142aceab224b922b745523cba7fb45cc85b5036956cc922",
  "quote": "\"sm_leads_title\":[\"Dina Katabi\"] … \"ss_title\":\"Katabi Lab\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Domitilla Del Vecchio
```json
{
 "home_department": "Mechanical Engineering",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=6&f.dateIssued=%5B2024+TO+2024%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "8612d60c4a7d6533903a6596f6ef3d3a8278ecc5e907f0ca286d0c48cbb1e31d",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Del Vecchio, Domitilla\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Grunberg, Theodore W.\""
 },
 "note": "the census lists one academic unit (Mechanical Engineering)"
}
```

## Ethan Zuckerman
```json
{
 "home_department": "Media Arts and Sciences",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Urschel+AND+%28John%29%29+OR+%28Pataranutaporn+AND+%28Pat+OR+Pattarawat%29%29+OR+%28Zuckerman+AND+%28Ethan%29%29+OR+%28Casalegno+AND+%28Federico%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=0&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "3a039568e3fcae3d78508dca3f0bd9408bb4b77f10e9dbecf8e6ac69cacbd39e",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Zuckerman, Ethan\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Buolamwini, Joy\""
 },
 "note": "the census lists one academic unit (Media Arts and Sciences)"
}
```

## Fadel Adib
```json
{
 "home_department": "EECS",
 "also": [
  "Media Arts and Sciences",
  "MIT Media Lab"
 ],
 "basis": "primary_unresolved",
 "evidence": {
  "url": "https://news.mit.edu/2026/faculty-receive-promotions-school-architecture-and-planning-0903",
  "sha256": "47daa449fcb54cd61b915adfef2173628b39d8acc2437cee530bfeae736c3f8a",
  "quote": "Program in Media Arts and Sciences Fadel Adib has been promoted to full professor. Founding director of the Signal Kinetics research group , Adib holds a joint appointment in the Department of Electrical Engineering and Computer Science.",
  "observed": "2026-12-20T01:54:56",
  "subject": "Fadel Adib",
  "source_date": "2026-09-03"
 },
 "note": "Official September2026 promotions article places Adib in Program in Media Arts and Sciences and explicitly states joint EECS appointment; official EECS and owned faculty site corroborate Media Lab/EECS roles. Both formal units and Media Lab remain visible. No formal primary is stated, so EECS is reporting-only under R-HOME-01. Article promotion details are source context, not a change to ranked appointment intervals."
}
```

## Frederic Durand
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Professor\" … \"ss_title\":\"Fredo Durand\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## George Verghese
```json
{
 "home_department": "EECS",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://web.archive.org/web/20260311163629id_/https://www.eecs.mit.edu/role/faculty/",
  "sha256": "7406a8d4d803a87030cfa01fa6fc6bdfbeff07768ceebf61a013b038ffa91c14",
  "quote": "George Verghese Henry Ellis Warren (1894) Professor of Electrical and Biomedical Engineering (Post-Tenure), [EE and AI+D]"
 },
 "note": "the census lists one academic unit (EECS)"
}
```

## Georgia Perakis
```json
{
 "home_department": "Sloan School of Management",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Zaman+AND+%28Tauhid%29%29+OR+%28Jones+AND+%28Graham%29%29+OR+%28Balakrishnan+AND+%28Hamsa%29%29+OR+%28Jacquillat+AND+%28Alexandre%29%29+OR+%28Perakis+AND+%28Georgia%29%29+OR+%28Hidalgo+AND+%28Cesar+OR+C%C3%A9sar%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=1&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "29266e9a2971c7fabdc5e01c7b1ad6c6c942885c2c6e4ebf370839c270783e66",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Levi, Retsef\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 }, { \"value\" : \"Perakis, Georgia\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 1 } ], \"dc.contributor.author\" : [ { \"value\" : \"Zhang, Emily\""
 },
 "note": "the census lists one academic unit (Sloan School of Management)"
}
```

## Gioele Zardini
```json
{
 "home_department": "Civil and Environmental Engineering",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://zardini.mit.edu/",
  "sha256": "5b630bbc9638ad896c5383f8656643c95e4f89d6f843ece1829d02f164f4e0be",
  "quote": "Driven by societal challenges, the goal of the Zardini Lab at MIT is to develop efficient computational tools"
 },
 "note": "the census lists one academic unit (Civil and Environmental Engineering)"
}
```

## H. Harry Asada
```json
{
 "home_department": "Mechanical Engineering",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://meche.mit.edu/people/faculty/asada%40mit.edu/1",
  "sha256": "0ab94ebed71e975a8dab2788a493560afbe09254cf3664436c86218f5143d7d8",
  "quote": "Professor Harry Asada Ford Professor of Engineering Professor of Mechanical Engineering",
  "observed": "2026-12-20T01:37:00",
  "subject": "Harry Asada"
 },
 "note": "Exact named MIT Mechanical Engineering faculty biography explicitly states Professor of Mechanical Engineering. This replaces dissertation-adviser metadata with actual appointment evidence. The existing canonical H. Harry Asada identity and home are retained; no name merge, new eligibility, rank interval or sole-primary claim is introduced."
}
```

## Jeffrey Shapiro
```json
{
 "home_department": "EECS",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://web.archive.org/web/20260311163629id_/https://www.eecs.mit.edu/role/faculty/",
  "sha256": "7406a8d4d803a87030cfa01fa6fc6bdfbeff07768ceebf61a013b038ffa91c14",
  "quote": "Jeffrey Shapiro Julius A. Stratton Professor in EE (Post-Tenure), [EE and AI+D]"
 },
 "note": "the census lists one academic unit (EECS)"
}
```

## Jing Kong
```json
{
 "home_department": "EECS",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://web.archive.org/web/20240412162322id_/https://www.eecs.mit.edu/role/faculty/",
  "sha256": "d0f9008bef89f34c534cbcc3c16b41896cc1b9fadf85488e845caaa0989fa2f7",
  "quote": "Jing Kong Professor of EE, [EE and AI+D]"
 },
 "note": "the census lists one academic unit (EECS)"
}
```

## Joshua Tenenbaum
```json
{
 "home_department": "Brain and Cognitive Sciences",
 "also": [
  "CSAIL"
 ],
 "basis": "primary_stated",
 "evidence": {
  "url": "https://www.csail.mit.edu/person/joshua-tenenbaum",
  "sha256": "0bc95a806454f3ca91f45d45191cfda1942ffbef668ad8f516086502a00858f3",
  "quote": "Josh Tenenbaum is Professor of Computational Cognitive Science in the Department of Brain and Cognitive Sci"
 },
 "note": "The CSAIL profile (captured page) states the academic department of the appointment; CSAIL is a laboratory. Hand review claude-stage3-released-1110, 2026-11-10."
}
```

## Juanjuan Zhang
```json
{
 "home_department": "Sloan School of Management",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Simester+AND+%28Duncan%29%29+OR+%28Zheng+AND+%28Yanchong%29%29+OR+%28Catalini+AND+%28Christian%29%29+OR+%28Farboodi+AND+%28Maryam%29%29+OR+%28Zhang+AND+%28Juanjuan%29%29+OR+%28Nagakura+AND+%28Takehiko%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=0&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "12cb47ce3b37270459287122146a77469cf861d26c934a0d73441c968dff4d3e",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Simester, Duncan\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 }, { \"value\" : \"Zhang, Juanjuan\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 1 } ], \"dc.contributor.author\" : [ { \"value\" : \"Li, Keyan\""
 },
 "note": "the census lists one academic unit (Sloan School of Management)"
}
```

## Lalana Kagal
```json
{
 "home_department": "CSAIL",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=groups&q=%2A%3A%2A&rows=216&start=0",
  "sha256": "777f4cbe2a07fb2e5142aceab224b922b745523cba7fb45cc85b5036956cc922",
  "quote": "\"sm_leads_title\":[\"Lalana Kagal\"] … \"ss_title\":\"Decentralized Information Group (DIG)\""
 },
 "note": "Principal Research Scientist: research or affiliate staff appointed in CSAIL itself, no academic department (reviewed rule: staff_center_ranks)"
}
```

## Martin Wainwright
```json
{
 "home_department": "EECS",
 "also": [
  "Mathematics",
  "Laboratory for Information and Decision Systems",
  "Statistics and Data Science Center",
  "Institute for Data, Systems and Society"
 ],
 "basis": "first_listed_site",
 "evidence": {
  "url": "https://wainwrigwork.github.io",
  "sha256": "6971583ae6a279324ff0d84abf801368551ef9c570b2d4142b18a6c93a2fb704",
  "quote": "Martin Wainwright Ford Professor EECS and Mathematics Laboratory for Information and Decision Systems Statistics and Data Science Center Institute for Data, Systems and Society",
  "observed": "2026-10-22T03:55:26+00:00",
  "subject": "Martin Wainwright",
  "kind": "faculty_owned_site",
  "ordered_departments": [
   "EECS",
   "Mathematics"
  ]
 },
 "note": "Owned named faculty site explicitly lists EECS then Mathematics under the professorship, followed by three research affiliations. Select EECS under R-HOME-02, preserving Mathematics and the affiliations without calling the first unit a formally stated primary. No interval or rank changes."
}
```

## Michael Goemans
```json
{
 "home_department": "Mathematics",
 "also": [
  "CSAIL"
 ],
 "basis": "primary_stated",
 "evidence": {
  "url": "https://www.csail.mit.edu/person/michael-goemans",
  "sha256": "1a73ef52391524a09fd7d8c00131c9e3fbe1fda4b0d4f9a155427b44f947838a",
  "quote": "Michel Goemans is the RSA Professor of Mathematics"
 },
 "note": "The CSAIL profile (captured page) states the academic department of the appointment; CSAIL is a laboratory. Hand review claude-stage3-released-1110, 2026-11-10."
}
```

## Michael Stonebraker
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Adjunct Professor\" … \"ss_title\":\"Michael Stonebraker\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Mina Konakovic Lukovic
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Assistant Professor\" … \"ss_title\":\"Mina  Konakovic Lukovic\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Neil Gershenfeld
```json
{
 "home_department": "Media Arts and Sciences",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Roy+AND+%28Deb%29%29+OR+%28Breazeal+AND+%28Cynthia%29%29+OR+%28Gershenfeld+AND+%28Neil%29%29+OR+%28Fan+AND+%28Chuchu%29%29+OR+%28Minzer+AND+%28Dor%29%29+OR+%28Youcef+AND+Toumi+AND+%28Kamal%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=1&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "c7d33a397942c67e0c2bf46b6428262e910944ed7dffa575caa477eec0cf4885",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Gershenfeld, Neil\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Smith, Miana M.\""
 },
 "note": "the census lists one academic unit (Media Arts and Sciences)"
}
```

## Pat Pataranutaporn
```json
{
 "home_department": "Media Arts and Sciences",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.media.mit.edu/research/?filter=groups",
  "sha256": "3cbffc84ca1edb1688a011015c529a8e4495e9a1555ace84f1917289592c6f6e",
  "quote": "Cyborg Psychology Inventing, investigating, and inspiring human-AI systems for human flourishing Pat Pataranutaporn"
 },
 "note": "the census lists one academic unit (Media Arts and Sciences)"
}
```

## Patrick Winston
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=groups&q=%2A%3A%2A&rows=216&start=0",
  "sha256": "777f4cbe2a07fb2e5142aceab224b922b745523cba7fb45cc85b5036956cc922",
  "quote": "\"sm_leads_title\":[\"Patrick Winston\"] … \"ss_title\":\"Genesis Group\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Qiqi Wang
```json
{
 "home_department": "Aeronautics and Astronautics",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Peraire+AND+%28Jaime%29%29+OR+%28Wang+AND+%28Qiqi%29%29+OR+%28Fudenberg+AND+%28Drew%29%29+OR+%28Stirling+AND+%28Leia%29%29+OR+%28Makris+AND+%28Nicholas%29%29+OR+%28Rahwan+AND+%28Iyad%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=0&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "4c0175f48fa4bcbf6f616cf3811361b1877e48028e627864dca1438f0089dc25",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Wang, Qiqi\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Chandramoorthy, Nisha\""
 },
 "note": "the census lists one academic unit (Aeronautics and Astronautics)"
}
```

## Rahul Mazumder
```json
{
 "home_department": "Sloan School of Management",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=2&f.dateIssued=%5B2024+TO+2024%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "0bd9bd873417d1f636be8703a41988694823476a657083b4bad7eb36099ae325",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Mazumder, Rahul\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Ibrahim, Shibal\""
 },
 "note": "the census lists one academic unit (Sloan School of Management)"
}
```

## Rajeev Ram
```json
{
 "home_department": "EECS",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://web.archive.org/web/20260311163629id_/https://www.eecs.mit.edu/role/faculty/",
  "sha256": "7406a8d4d803a87030cfa01fa6fc6bdfbeff07768ceebf61a013b038ffa91c14",
  "quote": "Rajeev Ram Clarence J. LeBel Professor in Electrical Engineering and Computer Science, [EE and AI+D]"
 },
 "note": "the census lists one academic unit (EECS)"
}
```

## Randall Davis
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=groups&q=%2A%3A%2A&rows=216&start=0",
  "sha256": "777f4cbe2a07fb2e5142aceab224b922b745523cba7fb45cc85b5036956cc922",
  "quote": "\"sm_leads_title\":[\"Randall Davis\"] … \"ss_title\":\"Multimodal Understanding Group\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Retsef Levi
```json
{
 "home_department": "Sloan School of Management",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Zaman+AND+%28Tauhid%29%29+OR+%28Jones+AND+%28Graham%29%29+OR+%28Balakrishnan+AND+%28Hamsa%29%29+OR+%28Jacquillat+AND+%28Alexandre%29%29+OR+%28Perakis+AND+%28Georgia%29%29+OR+%28Hidalgo+AND+%28Cesar+OR+C%C3%A9sar%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=1&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "29266e9a2971c7fabdc5e01c7b1ad6c6c942885c2c6e4ebf370839c270783e66",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Levi, Retsef\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 }, { \"value\" : \"Perakis, Georgia\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 1 } ], \"dc.contributor.author\" : [ { \"value\" : \"Zhang, Emily\""
 },
 "note": "the census lists one academic unit (Sloan School of Management)"
}
```

## Robert Miller
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=groups&q=%2A%3A%2A&rows=216&start=0",
  "sha256": "777f4cbe2a07fb2e5142aceab224b922b745523cba7fb45cc85b5036956cc922",
  "quote": "\"sm_leads_title\":[\"Rob Miller\"] … \"ss_title\":\"Usable Programming Group\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Rosalind Picard
```json
{
 "home_department": "Media Arts and Sciences",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=4&f.dateIssued=%5B2018+TO+2018%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "35cc9324b8c0b8edaf5b77c1d043e1fb1afdaffb286ffa5492f92558a859a932",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Rosalind W. Picard.\", \"language\" : \"en_US\", \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Nosakhare, Ehimwenma\""
 },
 "note": "the census lists one academic unit (Media Arts and Sciences)"
}
```

## Ruonan Han
```json
{
 "home_department": "EECS",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=1&f.dateIssued=%5B2022+TO+2022%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "e756ec651ca834e9f12d512a0cdaff31d4d1cf049869aacf7ee7d7171275354f",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Han, Ruonan\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 } ], \"dc.contributor.author\" : [ { \"value\" : \"Monroe, Nathan M.\""
 },
 "note": "the census lists one academic unit (EECS)"
}
```

## Sara Beery
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Assistant Professor\" … \"ss_title\":\"Sara Beery\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Saurabh Amin
```json
{
 "home_department": "Civil and Environmental Engineering",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28goldwasser+AND+%28shafi+OR+shafrira%29%29+OR+%28golland+AND+%28polina%29%29+OR+%28guttag+AND+%28john%29%29+OR+%28hadfield+AND+menell+AND+%28dylan%29%29+OR+%28han+AND+%28song%29%29+OR+%28he+AND+%28kaiming%29%29+OR+%28hopkins+AND+%28sam+OR+samuel%29%29+OR+%28huang+AND+%28anna+OR+cheng%29%29+OR+%28huttenlocher+AND+%28dan+OR+daniel%29%29+OR+%28indyk+AND+%28piotr%29%29+OR+%28isola+AND+%28phillip%29%29+OR+%28jaakkola+AND+%28tommi%29%29+OR+%28jackson+AND+%28dan+OR+daniel%29%29+OR+%28jaillet+AND+%28patrick%29%29%29+AND+NOT+dc.relation.orgunit%3A%22Electrical+Engineering+and+Computer+Science%22&dsoType=ITEM&size=100&page=0&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "4040064b73619b8d7cc1a47a3daa7eeaa66e9e5a1a4197077b942777b86dde9e",
  "quote": "\"dc.contributor.advisor\" : [ { \"value\" : \"Amin, Saurabh\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 0 }, { \"value\" : \"Jaillet, Patrick\", \"language\" : null, \"authority\" : null, \"confidence\" : -1, \"place\" : 1 } ], \"dc.contributor.author\" : [ { \"value\" : \"Guinet, Gauthier Marc Benoit\""
 },
 "note": "the census lists one academic unit (Civil and Environmental Engineering)"
}
```

## Shafrira Goldwasser
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Professor\" … \"ss_title\":\"Shafi Goldwasser\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Srini Devadas
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Professor\" … \"ss_title\":\"Srini Devadas\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Thodoris Lykouris
```json
{
 "home_department": "Sloan School of Management",
 "also": [],
 "basis": "listed_title",
 "evidence": {
  "url": "https://dspace.mit.edu/server/api/discover/search/objects?query=dc.contributor.advisor%3A%28%28Lermusiaux+AND+%28Pierre%29%29+OR+%28Fiete+AND+%28Ila%29%29+OR+%28Lykouris+AND+%28Thodoris%29%29+OR+%28Orlin+AND+%28James%29%29+OR+%28Sinha+AND+%28Pawan%29%29+OR+%28DiCarlo+AND+%28James%29%29%29&dsoType=ITEM&size=100&page=0&f.dateIssued=%5B2016+TO+2026%5D%2Cequals&sort=dc.date.accessioned%2CASC",
  "sha256": "5af28bb6b1877330086c04a7dcc9a08e19c4b30486d7ac566210e41dc749b7a5",
  "quote": "Lykouris, Thodoris"
 },
 "note": "the census lists one academic unit (Sloan School of Management)"
}
```

## Tim Kraska
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://www.csail.mit.edu/api-proxy/angular-solr?_api_proxy_uri=people&q=%2A%3A%2A&rows=216&start=0&fq%5B%5D=ss_name%3A%22Core%2FDual%22",
  "sha256": "2e961ca44a3d500d2a8a84f729c95761a39ae4b2120396fdcedb825d9f134307",
  "quote": "\"ss_name\":\"Core/Dual\", \"ss_field_title\":\"Professor\" … \"ss_title\":\"Tim Kraska\""
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Vivienne Sze
```json
{
 "home_department": "EECS",
 "also": [
  "CSAIL"
 ],
 "basis": "listed_title",
 "evidence": {
  "url": "https://web.archive.org/web/20210211064853id_/https://www.csail.mit.edu/people?person%5B0%5D=role%3A299",
  "sha256": "f0baa62313d55cd5bc8db1bd7561b55dfefdc75461ffd519918e4267dd5058d9",
  "quote": "Vivienne Sze Associate Professor"
 },
 "note": "the census lists one academic unit (EECS); also CSAIL (not a department)"
}
```

## Verdict file

```json
[
 {
  "name": "Adam Chlipala",
  "verdict": "pass|fail",
  "evidence": "URL + quote of what you read",
  "fixed": false
 }
]
```
`record` adds reviewed_by, seed and sample_hash to every row. More than 2 fails: the class is reworked, then redrawn.
