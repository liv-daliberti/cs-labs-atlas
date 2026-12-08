# UVA lab-paper recovery — 2026-12-08

Recovered papers for **112/114 native labs (98.25%)**, from 0/114. All original faculty labels and collection person IDs remain accounted for.

| Measure | Before | After |
|---|---:|---:|
| Labs with papers | 0 | 112 |
| PI-paper entries | 0 | 1,636 |
| Distinct work IDs | 0 | 1,502 |

The review binds 83 source-qualified DBLP people from the local official dump and reviews 110 OpenAlex people. The complete extraction contains 435 person records and 19,976 publication records. Provider ORCIDs were not adopted; recorded ORCIDs come only from source-qualified DBLP WWW hyperlinks.

Added primary appointment evidence for 19 people and replayed 20 appointment quotes against their original bytes. Archived sources retain their actual capture dates; internally dated older CVs retain their older confirmation bounds. Both original closed periods, David J. Wu and Yonghwi Kwon, are unchanged apart from stable IDs. Four exact post-January 2026 Heo claims are held because the stale 2026 listing cannot extend the documented closed independent UVA professorship through a later visiting role.

Three exact Michael Albert newsletter/case records are held pending primary research-genre confirmation, including the two Walker Advertising editions. Independent ORCID identity does not remove those explicit holds. The two qualified Worthy Martin records are explicitly merged into the canonical journal edition.

Vicente Ordóñez Román’s full DBLP aliases resolve the missing literal-name match. Chirag Agarwal’s two profiles and Michael Albert’s profile are restricted to individually matched owned-bibliography works. Worthy Martin’s additional 2017 journal profile is restricted to the two exact duplicate-edition work IDs; clinical L.W. Martin namesakes remain unbound. His prior reviewed 2023 identity is retained, with ordinary faculty-date checks.

Moorman’s historical faculty interval uses the speaker biography’s explicit 1990 UVA faculty arrival and 2017 UVA research-center leadership. Its conservative year-precision 2017 confirmation bound supplies the preceding complete years only. An inaccessible board PDF is not used to extend or date retirement, and a stale current professor page does not refresh the historical interval.

Zhe Zeng’s exact DBLP-listed ProbMoE record is supported by the original arXiv v1 public bulk PDF. Page 1 ties ‘Zhe Zeng 1’ to footnote 1, Department of Computer Science, University of Virginia. The native row retains the CoRR preprint type; the ICML header does not turn it into a separately verified conference edition. The PDF byte hash and individual byline/affiliation quotes are in `primary-paper-recovery-20261208.json`.

Conservation: all 114 original PI collection IDs survive; collection input bytes are identical; no original PI-paper entries were lost. Native schema validation checked 17 files with 0 violations. The inherited 28 student `capture_year_current` labels are represented by the schema’s `reviewer` enum with original labels and compatibility notes preserved; every original year, role, source and student entry is unchanged, and no student acceptance was introduced.

Final native job 32780991 used code `a700aab1f552611fe8d8ea383929085368751e47` and 15 frozen reviewed inputs. Source hashes, detailed per-lab counts, gap reasons and validation results are in the adjacent audit artifacts. The standard full-suite landing, lint, charter and history-secret-scan gates are required before the development push.

## Remaining 2 gaps

- **Tom Horton**: The only own-school name candidate is How Student Surveys Drive Change (2021, Thomas B. Horton). The original dated faculty listings cover 2016/2017; the complete literal Tom Horton DBLP record has no 2016–2026 papers. His archived homepage describes courses in later years but supplies no explicit dated research-faculty appointment span for the candidate. No identity or faculty dates are invented to force coverage.
- **Yan Long**: The original UVA record is an incoming-only announcement (starting July 2025), not proof of a held appointment. The current owned profile identifies an assistant professorship at HKUST (Guangzhou), following Michigan, and the local school sweep has no full-name own-UVA paper. The original UVA identity record is retained as an unresolved gap.

The original 114-lab census is retained for a paper-recovery comparison; this pass does not certify all roster, student, code or full-text collection stages. Identity, individual school affiliation, faculty time, paper genre and edition rules remain mandatory. Live DBLP and ORCID endpoints were never contacted. Charter Wayback-only hosts were not contacted live. Robots-blocked original sources were left blocked.
