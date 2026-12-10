# UCF (University of Central Florida) stage 0 (2026-12-09, task UCF-S0-1209)

Scope: D-0135 (refining D-0099/D-0103). No OpenAlex API calls; local snapshot only. No job ids (the shared extension is ext-onboard44-1209, merge job 32802514).

## OpenAlex ids
- Primary (first): I106165777 University of Central Florida, ROR 036nfer12, lineage [itself].
- Excluded: I4210117267 Florida Space Grant Consortium (lineage child; multi-institution NASA consortium; its lineage also holds I4210124779, a Utah charter id, which is NOT excluded).
- Left unlisted: State University System of Florida I2801649442 (parent; never excluded), Florida High Tech Corridor Council I4405280983 (association).
- Related: none. UCF's institutes (CREOL, IST, FSEC, NanoScience Technology Center, CRCV) and the Lake Nona medical campus have no OpenAlex institution of their own; hospitals (Orlando Health, AdventHealth Orlando, Orlando VA) have no association to UCF in the snapshot.
- Look-alikes kept out by regex/excluded_regex/excluded_hosts only (none is another atlas school): University of Florida, Florida State, USF, FIU, FAU, Florida Tech, Florida Polytechnic, College of Central Florida, Valencia, Seminole State, AdventHealth/Orlando Health. Bare "UCF" is never matched (UCF Consortium / Unified Communication Framework); only "UCF College/School/Department/Health/Lake Nona/CREOL/CRCV/FSEC".

## Computing
- Department of Computer Science: full. Slots: "EECS faculty (combined era)" www.eecs.ucf.edu/faculty to 2018 and "CS faculty" www.cs.ucf.edu/people/faculty/ (Wayback 200 captures seen through 2025). Era boundary UNVERIFIED: DBLP affiliation notes carry both "Department of Electrical Engineering and Computer Science" / "School of Electrical Engineering and Computer Science" and "Department of Computer Science", so a combined EECS era exists; stage 1 settles dates by exact-URL CDX (Wayback CDX returned 503s during this run). The live www.eecs.ucf.edu now redirects to www.cecs.ucf.edu (the college).
- Affiliated: ECE, Statistics and Data Science (sciences.ucf.edu/sdmss), IST, IEMS, CREOL, NanoScience Technology Center, FSEC. CRCV is a research centre of CS/ECE faculty: not its own department (hosts entry only).
- DBLP dump: 213 persons (hierarchy output untracked, schools/ucf/derived/dblp-affiliated.json).

## Hosts (13): 12 live, 1 wayback-only (www.eecs.ucf.edu), 0 none; 0 inconsistent. All robots allowed (crawl-delay 2; www.fsec/www.crcv robots 404 = no rules). Moves found: fsec.ucf.edu -> energyresearch.ucf.edu; www.cs/ece -> /faculty-directory/; Statistics -> sciences.ucf.edu/sdmss/. Thesis: STARS (stars.library.ucf.edu), robots allowed, no adapter.

## Owner questions
1. Parent State University System of Florida: left unlisted/unswept (CAS rule). Recommend keep.
2. Florida Space Grant Consortium excluded. Recommend keep.
3. EECS-to-CS split date and whether pre-split EECS ECE-half faculty count (full under the combined-era rule). Recommend: settle at stage 1 from archived pages, combined era full.
