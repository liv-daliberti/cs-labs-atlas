# Columbia lab-paper recovery — 2026-12-07

Recovered source-qualified papers for **149/153 in-scope labs (97.39%)**, from 4/158 original lab records. Five courtesy records are explicitly excluded by the existing D-0099 campus charter; every original person is still accounted for.

| Measure | Before | After |
|---|---:|---:|
| Native labs | 158 | 153 |
| Labs with papers | 4 | 149 |
| PI-paper entries | 83 | 4,931 |
| Distinct work IDs | 83 | 4,495 |

The recovery binds 135 source-qualified DBLP identities from the local official dump, reviews 15 OpenAlex people by full raw names/field/years, and uses the ORCID hyperlink in Zishen Wan’s personally owned faculty CV. All 135 selected DBLP person records are present in the complete school extraction (402 persons,26,651 publication records). The 134 standard DBLP selections comprise 73 school-affiliation, 39 exact-homepage, 17 school-coauthor, 4 unique-exact-name and 1 unique-name selection; the final Xi Chen selection is manually resolved through the same owned CS homepage directory.

The dominant mechanical/nanoscience Xi Chen profile is not assigned to the CS theorist. Tian Zheng’s mixed profile is restricted to 42 individually reviewed works credited on her own CV; Tian Zeng and six older/uncertain-genre records are not permitted by that scope. John Hewitt’s primary research paper and original faculty card share the exact individual email. Wan has one manually reviewed D-0073 November 2026 preprint, after the snapshot; a bounded Holynski query returned no qualifying additions. Two API calls/credits were used. Snapshot data was not refreshed.

Conservation: all 158 original PI collection person IDs are partitioned into 153 active and 5 explicitly excluded identities; the collection input is byte-identical. All 83 original PI-paper entries survive by work/DOI/edition identity. All 60 reviewed primary-source quotes and all 5 original courtesy-listing quotes replay against their original hashes. The pre-existing Baldassano faculty dates and Abbott alias evidence are preserved.

Campus exclusions are Paulo Blikstein (Teachers College), Emily Black, Corey Toler-Franklin, Lucy Simko and Tiffany Tseng (Barnard). Original courtesy-listing captures and independently read appointing-college/owned profiles support each explicit decision. The coverage CSV includes all 158 original labels, including these five exclusions.

Native rebuild 32774751 uses code commit `78a0e78ea286624b13f87a75bd7f87af767b4aa4` with 8 frozen reviewed inputs. Schema validation checked 16 files with 0 violations. Optional absent files are reported separately. The standard full-suite landing gate and lint/charter/history-scan gates are required before the development push.

## Remaining 4 paper gaps

- **Aleksander Holynski**: Owned CV proves Columbia Assistant Professor since2024. The only name-matching snapshot work (CAT4D,2025) explicitly gives his own affiliation as Google DeepMind. Other authors Columbia affiliations do not prove his own school tie.
- **Guillermo Gallego**: Proper DBLP identity recovered. The school-affiliated candidate is dated2018 and the original Columbia department proof covers2016. The undated HKUST owned profile asserts2017–present Columbia emeritus status but also retains an outdated department-head title and a bibliography ending2017; it is not accepted as a dated2018 appointment observation. Current CUHK profile could not be read because its robots probe failed. The candidate remains held pending replayable dated appointment evidence.
- **Hongzhong Zhang**: The proposed profile mixes quantitative-finance/probability work with plant-cell/nematode imaging. Original2016 faculty profile states applied probability, mathematical statistics and financial engineering. No broad profile bound; primary actor-specific bibliography and computing-share recheck remain needed.
- **Yechiam Yemini**: Complete proper DBLP person record recovered:74 publication records, latest2014 and zero2016–2026 entries. No qualifying window paper recovered in the school sweep. His registered CS homepage is Wayback-only under the charter and was not contacted live.

Native identity, own-school authorship, faculty-date, genre and edition rules remain mandatory. This paper-recovery pass does not certify completion of every school stage. Charter Wayback-only hosts were not contacted live; Academic Commons, live DBLP and ORCID endpoints were never requested. Blocked sources were not bypassed.

Evidence: `paper-recovery-audit-20261207.json`, `author-proposal-review-20261207.json`, `lab-paper-coverage-followup-20261207.csv`, and `paper-gap-followup-20261207.json`.

The native provenance predates a rebase over unrelated AI-writing changes. `native-code-rebase-equivalence-20261207.json` proves identical runtime trees and all8 frozen reviewed inputs at reachable commit `1e81785dac6a65a64ba5c08ea219233ddf91fd63`; the actual native provenance is unchanged.

The final native scope check finds38 Tian Zheng entries, each linked to an approved exact work ID; the wrong Tian Zeng byline and all6 held date/genre records are absent.
