# Boston University: stages 3–4 and professor papers

The reviewed census contains **177 distinct professors/PIs**. The earlier build had120; the unmerged178-PI list represented Jack/Xuezhou Zhang twice. The native rebuild resolves that duplicate while retaining the source history.

[All professor bibliographies](professor-papers.md) · [Bibliography CSV](professor-papers.csv) · [BU-attributed papers](papers-by-lab.md) · [BU attribution CSV](papers-by-lab.csv)

| Result | Count |
|---|---:|
| Professors with individual bibliography and attribution pages | 177 |
| Professor–bibliography-record associations | 12,887 |
| Professors with recovered bibliography records | 175 |
| Distinct normalized bibliography title forms | 9,847 |
| BU-attributed professor–paper associations | 4,566 |
| Distinct BU-attributed OpenAlex works | 4,075 |
| Professors with BU-attributed papers | 170 |
| Verified websites / dated search or access outcomes | 116 / 61 |

The study window is **2016–2026**. The broader bibliography retains source-linked DBLP and author-record citations after applying the native nonpaper exclusions, including work before or after a BU appointment. Distinct DOI editions and database records remain visible. The separate BU inventory applies the native identity, affiliation and appointment rules; coauthored work can appear under several professors.

OpenAlex author queries finished all12 batches. Original responses and hashes are retained in the task source database:12,415 record versions, with259 post-snapshot records held for review rather than admitted past the2026-10-14 creation cutoff. The native author-work cache has12,165 records, including previously retained records. This is a metadata and attribution inventory, not a PDF download campaign.

Wayne Snyder and Jean Morrison have **no verified study-window bibliography records recovered**. Snyder's resolved DBLP list has28 records dated1987–2004. Morrison's official geology/provost biography and historical CV were reviewed; incompatible biostatistics namesakes were rejected. Neither result proves absence of publications. [Coverage notes](coverage-notes.json) preserve these limits. Seven professors currently have no BU-attributed papers; the broader bibliography still supplies records for five of them.

Appointment decisions preserve actual year/month/season precision. Examples include Huggins's January2020 arrival, Liu's fall2023 Maryland move, Sarkar's specifically documented lecturer terms, Calin Belta's continuing BU research role after his Maryland move, and Naomi Saphra's fall2026 arrival. Cross-school and program affiliations remain visible; unresolved primary appointments are not invented.

The independent homes review passed50/50 with seed`feb3eafc688d`; all75 drawn source citations were verified against26 original bodies. Earlier failed rounds remain preserved. The first website audit returned49pass/1fail: Liu's current Maryland page was incorrectly retained as a BU website. That failure, its correction, the whole123-positive-site scan, and the subsequent final audit are preserved separately. A genuinely fresh50-row draw then returned48pass/2fail: a podcast interview and a book companion had been selected as owned homepages. All122 selected website originals were reviewed for ownership; the errors and newly confirmed current-employer cases were corrected. Calin Belta's current Maryland group and Derry Wijaya's current Monash research site are retained as joint-institution source outcomes, while their BU research/adjunct appointments remain in faculty history. Historical pages are explicitly limited to their source dates, and robots/TLS failures are access outcomes rather than proof of site absence.

Final native gates0–4 all PASS with0open items. Stage3 covers all177 PIs and accepted homes, with116 verified websites and61 explicitly bounded source/search/access outcomes. Stage4 has23 reviewed periods and154 contiguous source-year bases. The final fresh independent website audit passed50/50 (seed`ed0254a9b34f99bf`,130 original sources verified). [Native gate results](final-gates.json) and the independent audit receipts are saved with this report. Later identity, student, paper-accuracy, copy and release gates are not claimed here. The database/owned-source searches do not certify exhaustive publication coverage.

The first completed native build used pinned commit`055d361555785832ac2a02a954dc972c46449837`; its combined job32942254 exited at the then-pending independent-review gate after writing the stable native build. Source-stated Orabona/Plummer appointment closures subsequently required the final rebuild from pinned commit`7473adde01c9b5dbe2f5b3012e06a6d74c37d418`, job32942517. Final post-review gate checks are separate.
