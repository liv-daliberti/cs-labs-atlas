# Northwestern listed-lab paper recovery — December 6, 2026

## Native integration

The rebuilt Northwestern native package contains **1,529 PI–paper links across 109 of 127 labs**, up from 27 links across 6 labs. It contains 1,419 distinct native works. All 27 original links, all faculty and all student records were preserved. Publication identities were reviewed against the retained school, name, ORCID and official DBLP XML evidence; conflated author clusters remain explicitly marked.

[Updated progress table](../../schools/easy-wins-20261126/table.md) · [Every discovery record and its current flags](papers-flagged.csv) · [Native counts by lab](integration-lab-summary.csv) · [Labs still without admitted papers](labs-without-admitted-papers.csv) · [Integration receipt](integration-result.json)

Every one of the 10,224 discovery associations has an integration status. 1,412 match admitted native records; 8,812 remain flagged. The native rebuild can also recover initial-only bylines that the original strict-name discovery did not list. Flagged rows retain their original discovery evidence and identify namesake/mixed clusters, unbound identities, affiliation questions, appointment-year proof, possible alternate versions, or other builder filters. These are review leads, not waived attribution rules.

The original discovery snapshot below is retained with its original counts and source hashes.

Searched all **127 listed PI labs**, recovering **10,224 PI–bibliographic-record associations** across **127 labs**, representing 9,165 distinct DOI/OpenAlex/DBLP keys. The starting native package contains 27 PI–paper links (26 unique works) across 6 labs.

[Read papers by lab](papers-by-lab.md) · [All paper metadata and links](papers.csv) · [All 127 lab counts](lab-summary.csv) · [Primary-page citations](primary-publication-citations-deduplicated.csv) · [Source pages](primary-source-pages.csv)

The normalized inventory includes **6,519 associations with Northwestern authorship evidence** and **1,850 associations with recorded direct PDF URLs**. PDF URLs are discovery metadata; this pass did not download or verify those PDFs. 5,711 associations have an existing identifier, a selected Northwestern-linked DBLP author profile, a matching selected DBLP bibliography, or an existing native assignment. The remaining 4,513 retain proposed or unresolved identity labels.

The primary-page pass recorded source outcomes for all 127 labs and examined 198 pages; 151 returned HTTP 200. It retained 665 distinct PI/citation-text pairs across 53 labs and 1,346 exact normalized title mentions on official profiles, faculty-basis pages or linked own pages. These citations overlap the normalized inventory and are not added to its count. A title mention is supplementary evidence, not a hand-certified authorship decision.

## Scope and attribution

The collection window is 2016–2026, matching the charter. The main sources are the retained October 14, 2026 Northwestern OpenAlex snapshot, the September 1, 2026 official DBLP dump, and current official faculty profiles and their linked homepages/publication pages. The sweep is a snapshot, not a complete live bibliography through December 6. Recent primary-page citations are retained separately; not every citation could be normalized into a paper record.

A row with `northwestern_authorship` has a matching PI name on a school-affiliated OpenAlex authorship. A DBLP-only row has `not_asserted_by_bibliography`: it may precede the Northwestern appointment or belong to a different institution. Proposed or unique-name identities still require review. Shared papers appear once for each associated PI; preprint/published versions with different DOIs may remain separate. Counts describe bibliographic records, not deduplicated research projects.

Most PIs currently have sparse appointment evidence centered on the 2026 roster. Four PIs already have reviewed periods, and a small set have historical listing years; many historical faculty windows remain unresolved. `needs_period_review` records cannot be admitted as historical Northwestern lab papers until their identity, affiliation and faculty dates satisfy the existing builder rules. The initial discovery pass preserved every original native link and left canonical reviewed evidence, built packages, catalogs, progress scores and gates unchanged. The native integration documented above subsequently applied reviewed identities and the regular builder.

## Remaining gaps

Every listed lab has at least one bibliography record or candidate. This is coverage of the listed labs, not proof that every paper has been found.

Access denials, robots restrictions, redirects and transport errors are retained in `primary-source-pages.csv` and the raw capture database. No denied host was bypassed. Some linked pages redirected to new addresses; those initial requests remain explicit gaps in this pass.

## Files and reproducibility

- `papers.csv`: merged PI/paper records with title, year, venue, DOI, source URLs, PDF URLs and review flags.
- `source-paper-records.csv`: original matched source rows before merging; `source_evidence` on the merged rows preserves both sources.
- `lab-summary.csv`: every listed PI, including zero results, with coverage counts and official profile links.
- `identity-proposals.json`, `dblp-profile-matches.json`, `name-aliases.json`: proposed identities, selected dump profiles and source-supported publication names.
- `receipt.json`, `validation.json`, `artifact-manifest.json`: source hashes, counts, preservation checks and output hashes.
- `dblp-persons.json.gz`, `openalex-source-works.jsonl.gz`, `primary-captures.sqlite`: retained local source evidence; these large generated containers are not tracked in git.
- `collect.py` and `primary_sources.py`, with their Slurm wrappers: restartable collection from pinned commits. `finalize.py`: report construction and integrity checks.

Validation checks all 127 lab rows, row totals, every original native PI/work link, unchanged canonical source hashes, and title-evidence bindings. Both recovery scripts pass Ruff and Python compilation; Slurm scripts pass shell syntax and submission preflight.

| Lab / PI | Bibliographic records | Northwestern authorship | Existing native links |
| --- | ---: | ---: | ---: |
| [Aaron Shaw](papers-by-lab.md#aaronshaw) | 49 | 37 | 0 |
| [Abel N. Kho](papers-by-lab.md#abelnkho) | 177 | 151 | 0 |
| [Adrienne Kline](papers-by-lab.md#adriennekline) | 31 | 31 | 0 |
| [Aggelos Katsaggelos](papers-by-lab.md#aggeloskatsaggelos) | 434 | 355 | 0 |
| [Aleksandar Kuzmanovic](papers-by-lab.md#aleksandarkuzmanovic) | 32 | 26 | 0 |
| [Alok Choudhary](papers-by-lab.md#alokchoudhary) | 160 | 141 | 0 |
| [Andrew B. L. Berry](papers-by-lab.md#andrewblberry) | 37 | 21 | 0 |
| [Andrew Crotty](papers-by-lab.md#andrewcrotty) | 27 | 7 | 0 |
| [Ankit Agrawal](papers-by-lab.md#ankitagrawal) | 157 | 140 | 0 |
| [Ann Kennedy](papers-by-lab.md#annkennedy) | 29 | 29 | 0 |
| [Annie Liang](papers-by-lab.md#annieliang) | 40 | 21 | 0 |
| [Aravindan Vijayaraghavan](papers-by-lab.md#aravindanvijayaraghavan) | 60 | 14 | 0 |
| [Benjamin Golub](papers-by-lab.md#benjamingolub) | 36 | 24 | 0 |
| [Brenna Argall](papers-by-lab.md#brennaargall) | 57 | 42 | 0 |
| [Brent J. Hecht](papers-by-lab.md#brentjhecht) | 83 | 48 | 0 |
| [Bruce Ankenman](papers-by-lab.md#bruceankenman) | 18 | 18 | 0 |
| [Bryan Pardo](papers-by-lab.md#bryanpardo) | 86 | 45 | 0 |
| [Chang Liu](papers-by-lab.md#changliu) | 39 | 32 | 0 |
| [Chang-Han Rhee](papers-by-lab.md#changhanrhee) | 14 | 10 | 0 |
| [Chris Riesbeck](papers-by-lab.md#chrisriesbeck) | 4 | 4 | 0 |
| [Christos Dimoulas](papers-by-lab.md#christosdimoulas) | 22 | 15 | 0 |
| [Daniel Apley](papers-by-lab.md#danielapley) | 88 | 73 | 0 |
| [Daniel Kim](papers-by-lab.md#danielkim) | 121 | 116 | 0 |
| [Darren Gergle](papers-by-lab.md#darrengergle) | 65 | 56 | 0 |
| [David M. Liebovitz](papers-by-lab.md#davidmliebovitz) | 80 | 66 | 0 |
| [David Morton](papers-by-lab.md#davidmorton) | 43 | 43 | 0 |
| [Diego Klabjan](papers-by-lab.md#diegoklabjan) | 223 | 112 | 6 |
| [Dongning Guo](papers-by-lab.md#dongningguo) | 87 | 56 | 0 |
| [Douglas Downey](papers-by-lab.md#douglasdowney) | 114 | 38 | 0 |
| [Duri Long](papers-by-lab.md#durilong) | 48 | 27 | 0 |
| [Edith Elkind](papers-by-lab.md#edithelkind) | 164 | 15 | 0 |
| [Eleanor O'Rourke](papers-by-lab.md#eleanororourke) | 26 | 20 | 0 |
| [Elizabeth Gerber](papers-by-lab.md#elizabethgerber) | 62 | 54 | 0 |
| [Emma Alexander](papers-by-lab.md#emmaalexander) | 12 | 12 | 0 |
| [Emőke-Ágnes Horvát](papers-by-lab.md#emokeagneshorvat) | 60 | 41 | 0 |
| [Erik C. Nisbet](papers-by-lab.md#erikcnisbet) | 21 | 19 | 0 |
| [Ermin Wei](papers-by-lab.md#erminwei) | 91 | 60 | 0 |
| [Fabian Bustamante](papers-by-lab.md#fabianbustamante) | 68 | 55 | 0 |
| [Gokhan Memik](papers-by-lab.md#gokhanmemik) | 20 | 20 | 0 |
| [Hai Zhou](papers-by-lab.md#haizhou) | 66 | 49 | 1 |
| [Han Liu](papers-by-lab.md#hanliu) | 207 | 62 | 10 |
| [Haoqi Zhang](papers-by-lab.md#haoqizhang) | 48 | 23 | 0 |
| [Hongmei Jiang](papers-by-lab.md#hongmeijiang) | 42 | 32 | 0 |
| [Ian Horswill](papers-by-lab.md#ianhorswill) | 16 | 7 | 0 |
| [Igor Kadota](papers-by-lab.md#igorkadota) | 55 | 20 | 0 |
| [Ilya Morozov](papers-by-lab.md#ilyamorozov) | 16 | 15 | 0 |
| [Izzy Grosof](papers-by-lab.md#izzygrosof) | 65 | 12 | 0 |
| [J. Edward Colgate](papers-by-lab.md#jedwardcolgate) | 64 | 55 | 0 |
| [Jakub Szefer](papers-by-lab.md#jakubszefer) | 165 | 18 | 0 |
| [Jason Hartline](papers-by-lab.md#jasonhartline) | 106 | 43 | 0 |
| [Jennie Rogers](papers-by-lab.md#jennierogers) | 27 | 13 | 0 |
| [Jeremy P. Birnholtz](papers-by-lab.md#jeremypbirnholtz) | 31 | 30 | 0 |
| [Jessica Hullman](papers-by-lab.md#jessicahullman) | 129 | 65 | 0 |
| [Jie Gu](papers-by-lab.md#jiegu) | 78 | 75 | 0 |
| [Jorge Nocedal](papers-by-lab.md#jorgenocedal) | 27 | 12 | 0 |
| [Joshua Glaser](papers-by-lab.md#joshuaglaser) | 25 | 21 | 0 |
| [Julia Gaudio](papers-by-lab.md#juliagaudio) | 30 | 11 | 0 |
| [Kaize Ding](papers-by-lab.md#kaizeding) | 181 | 47 | 0 |
| [Karan Ahuja](papers-by-lab.md#karanahuja) | 76 | 18 | 0 |
| [Karen Smilowitz](papers-by-lab.md#karensmilowitz) | 45 | 43 | 0 |
| [Kate Smith](papers-by-lab.md#katesmith) | 9 | 9 | 0 |
| [Kaylee Payne Kruzan](papers-by-lab.md#kayleepaynekruzan) | 43 | 39 | 0 |
| [Ken Forbus](papers-by-lab.md#kenforbus) | 89 | 53 | 0 |
| [Kevin Lynch](papers-by-lab.md#kevinlynch) | 49 | 49 | 0 |
| [Konstantin Makarychev](papers-by-lab.md#konstantinmakarychev) | 55 | 16 | 0 |
| [Kristian Hammond](papers-by-lab.md#kristianhammond) | 27 | 16 | 0 |
| [Laleh Rad](papers-by-lab.md#lalehrad) | 79 | 76 | 0 |
| [Lance J. Rips](papers-by-lab.md#lancejrips) | 26 | 15 | 0 |
| [Larry Birnbaum](papers-by-lab.md#larrybirnbaum) | 24 | 14 | 0 |
| [Lee A. D. Cooper](papers-by-lab.md#leeadcooper) | 94 | 78 | 0 |
| [Leslie A. DeChurch](papers-by-lab.md#leslieadechurch) | 49 | 46 | 0 |
| [Maia Jacobs](papers-by-lab.md#maiajacobs) | 38 | 24 | 5 |
| [Malcolm MacIver](papers-by-lab.md#malcolmmaciver) | 28 | 22 | 0 |
| [Manling Li](papers-by-lab.md#manlingli) | 138 | 13 | 0 |
| [Marcelo Worsley](papers-by-lab.md#marceloworsley) | 77 | 66 | 0 |
| [Mark Beeman](papers-by-lab.md#markbeeman) | 22 | 22 | 0 |
| [Matt Groh](papers-by-lab.md#mattgroh) | 43 | 10 | 0 |
| [Matthew C. Tresch](papers-by-lab.md#matthewctresch) | 32 | 32 | 0 |
| [Matthew Easterday](papers-by-lab.md#mattheweasterday) | 38 | 30 | 0 |
| [Matthew Kay](papers-by-lab.md#matthewkay) | 95 | 52 | 0 |
| [Michael A. Peshkin](papers-by-lab.md#michaelapeshkin) | 38 | 33 | 0 |
| [Michael Honig](papers-by-lab.md#michaelhonig) | 63 | 53 | 0 |
| [Michael Horn](papers-by-lab.md#michaelhorn) | 95 | 67 | 0 |
| [Michael Markl](papers-by-lab.md#michaelmarkl) | 355 | 347 | 0 |
| [Michael Rubenstein](papers-by-lab.md#michaelrubenstein) | 32 | 32 | 0 |
| [Miklos Racz](papers-by-lab.md#miklosracz) | 41 | 2 | 0 |
| [Mitra Hartmann](papers-by-lab.md#mitrahartmann) | 41 | 41 | 0 |
| [Mohammad Hosseini](papers-by-lab.md#mohammadhosseini) | 63 | 59 | 0 |
| [Mozziyar Etemadi](papers-by-lab.md#mozziyaretemadi) | 55 | 49 | 0 |
| [Nabil Alshurafa](papers-by-lab.md#nabilalshurafa) | 96 | 91 | 0 |
| [Nick Diakopoulos](papers-by-lab.md#nickdiakopoulos) | 102 | 66 | 0 |
| [Nikos Hardavellas](papers-by-lab.md#nikoshardavellas) | 39 | 29 | 0 |
| [Nivedita Arora](papers-by-lab.md#niveditaarora) | 29 | 13 | 0 |
| [Noelle I Samia](papers-by-lab.md#noelleisamia) | 19 | 17 | 0 |
| [Noshir Contractor](papers-by-lab.md#noshircontractor) | 110 | 104 | 0 |
| [Ohad Perry](papers-by-lab.md#ohadperry) | 17 | 16 | 0 |
| [Peter Dinda](papers-by-lab.md#peterdinda) | 46 | 40 | 0 |
| [Qi Zhu](papers-by-lab.md#qizhu) | 197 | 104 | 0 |
| [R James Cotton](papers-by-lab.md#rjamescotton) | 69 | 37 | 0 |
| [Randall Berry](papers-by-lab.md#randallberry) | 156 | 131 | 0 |
| [Randy Freeman](papers-by-lab.md#randyfreeman) | 29 | 23 | 0 |
| [Robby Findler](papers-by-lab.md#robbyfindler) | 26 | 21 | 0 |
| [Ruohan Zhang](papers-by-lab.md#ruohanzhang) | 97 | 0 | 0 |
| [Russell Joseph](papers-by-lab.md#russelljoseph) | 17 | 16 | 0 |
| [Ryan L. Truby](papers-by-lab.md#ryanltruby) | 39 | 31 | 0 |
| [Sam Kriegman](papers-by-lab.md#samkriegman) | 45 | 8 | 0 |
| [Samir Khuller](papers-by-lab.md#samirkhuller) | 60 | 16 | 0 |
| [Sanjay Mehrotra](papers-by-lab.md#sanjaymehrotra) | 92 | 82 | 0 |
| [Seda Ogrenci](papers-by-lab.md#sedaogrenci) | 41 | 32 | 0 |
| [Sidhanth Mohanty](papers-by-lab.md#sidhanthmohanty) | 52 | 1 | 0 |
| [Simge Küçükyavuz](papers-by-lab.md#simgekucukyavuz) | 45 | 26 | 0 |
| [Simone Campanoni](papers-by-lab.md#simonecampanoni) | 46 | 35 | 0 |
| [Stephen Xia](papers-by-lab.md#stephenxia) | 67 | 17 | 0 |
| [Steven Franconeri](papers-by-lab.md#stevenfranconeri) | 90 | 74 | 0 |
| [Thrasyvoulos (Thrasos) Pappas](papers-by-lab.md#thrasyvoulosthrasospappas) | 21 | 16 | 0 |
| [Todd Murphey](papers-by-lab.md#toddmurphey) | 181 | 119 | 4 |
| [Ulas Bagci](papers-by-lab.md#ulasbagci) | 428 | 245 | 0 |
| [Uri Wilensky](papers-by-lab.md#uriwilensky) | 89 | 68 | 0 |
| [V.S. Subrahmanian](papers-by-lab.md#vssubrahmanian) | 121 | 39 | 0 |
| [Wei Chen](papers-by-lab.md#weichen) | 312 | 271 | 0 |
| [Wenxin Jiang](papers-by-lab.md#wenxinjiang) | 20 | 15 | 0 |
| [Xiao Wang](papers-by-lab.md#xiaowang) | 152 | 80 | 0 |
| [Xinyu Xing](papers-by-lab.md#xinyuxing) | 100 | 14 | 1 |
| [Yan Chen](papers-by-lab.md#yanchen) | 100 | 68 | 0 |
| [Ying Wu](papers-by-lab.md#yingwu) | 80 | 57 | 0 |
| [Yuan Luo](papers-by-lab.md#yuanluo) | 364 | 298 | 0 |
| [Zhaoran Wang](papers-by-lab.md#zhaoranwang) | 308 | 69 | 0 |
