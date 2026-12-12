# Stage 2 target: 75 passing schools

Fresh authoritative count: **68/105 schools pass every gate through Stage 2; seven more are needed to reach 75.** Measured 2026-12-12T18:56:10.374003+00:00 by completed compute job `32852081`, using code `02dd8b86142adfe5dfebe7b3261f845318092fa8`. The goal remains active.

The latest integration landed UVA’s source-fresh census, TAU’s repaired class and fresh independent 50-pass audit, and TU Wien’s refreshed census. Exact full validation job `32851979` passed 8,066 tests, with 25 skips; lint and all 105 charters passed. Canonical source and gate verification `32852079` passed with every promoted native file unchanged.

All 105 schools pass gates 0 and 1 in this measurement. Stage 1 checks source presence; historical roster coverage is reported separately. Source gaps, unresolved people and failed audits retain their actual findings. Private results and unsigned audits do not add to the passing total.

The independently audited NCSU, Brown, MBZUAI and TAMU packets are integrated and included. Rice’s fixed 50-row independent review found 48 passes and two missed faculty roles; the author is correcting those rows, and the reviewer must verify both fixes before it can count. UCSC source repair and UCF’s fresh independent audit are in progress. Beihang’s committed signed packet is undergoing fresh integration checks.

The historical 62/105 baseline remains in Git history. The previous 66/105 and latest 68/105 immutable count receipts are retained under `scratch/all-schools-stage2-1211/`. Existing failed samples, including Renmin’s three-failure review, remain evidence for required class repairs.

Every measured gate finding is in [the exact current count](target75-current.json).

| School | Stage 0 | Stage 1 | Stage 2 | Work state |
| --- | --- | --- | --- | --- |
| Princeton University | pass | pass | pass | Verified |
| Carnegie Mellon University | pass | pass | pass | Verified |
| EPFL | pass | pass | pass | Verified |
| Massachusetts Institute of Technology | pass | pass | pass | Verified |
| University of California, Berkeley | pass | pass | pass | Verified |
| Stanford University | pass | pass | pass | Verified |
| University of Michigan | pass | pass | pass | Verified |
| University of Chicago | pass | pass | pass | Verified |
| Georgia Institute of Technology | pass | pass | pass | Verified |
| Harvard University | pass | pass | pass | Verified |
| Johns Hopkins University | pass | pass | pass | Verified |
| Washington University in St. Louis | pass | pass | pass | Verified |
| University of Oxford | pass | pass | pass | Verified |
| University of Cambridge | pass | pass | pass | Verified |
| University of Toronto | pass | pass | pass | Verified |
| University of Washington | pass | pass | pass | Verified |
| Wuhan University | pass | pass | pass | Verified |
| The Hong Kong University of Science and Technology | pass | pass | pass | Verified |
| Peking University | pass | pass | pass | Verified |
| The University of Texas at Austin | pass | pass | pass | Verified |
| Harbin Institute of Technology | pass | pass | pass | Verified |
| Purdue University, West Lafayette | pass | pass | pass | Verified |
| Tsinghua University | pass | pass | pass | Verified |
| Virginia Tech | pass | pass | pass | Verified |
| Nanyang Technological University | pass | pass | pass | Verified |
| University of Science and Technology of China | pass | pass | pass | Verified |
| Southeast University | pass | pass | pass | Verified |
| University of Illinois Urbana-Champaign | pass | pass | pass | Verified |
| University of California San Diego | pass | pass | pass | Verified |
| New York University | pass | pass | pass | Verified |
| University of Maryland, College Park | pass | pass | pass | Verified |
| Cornell University | pass | pass | pass | Verified |
| The Chinese University of Hong Kong | pass | pass | pass | Verified |
| ETH Zurich | pass | pass | pass | Verified |
| National University of Singapore | pass | pass | pass | Verified |
| Shanghai Jiao Tong University | pass | pass | pass | Verified |
| University of Electronic Science and Technology of China | pass | pass | pass | Verified |
| Zhejiang University | pass | pass | pass | Verified |
| Korea Advanced Institute of Science and Technology | pass | pass | pass | Verified |
| Northeastern University | pass | pass | pass | Verified |
| Chinese Academy of Sciences | pass | pass | fail | Open |
| Max Planck Society | pass | pass | pass | Verified |
| Seoul National University | pass | pass | pass | Verified |
| Nanjing University | pass | pass | fail | Committed source-class repair; fresh review pending |
| University of Wisconsin-Madison | pass | pass | pass | Verified |
| Columbia University | pass | pass | pass | Verified |
| Technical University of Munich | pass | pass | pass | Verified |
| University of California, Los Angeles | pass | pass | pass | Verified |
| University of Pennsylvania | pass | pass | pass | Verified |
| University of Waterloo | pass | pass | pass | Verified |
| The University of Edinburgh | pass | pass | pass | Verified |
| Technion - Israel Institute of Technology | pass | pass | pass | Verified |
| University of Massachusetts Amherst | pass | pass | pass | Verified |
| University of Southern California | pass | pass | pass | Verified |
| Tel Aviv University | pass | pass | pass | Verified |
| Stony Brook University | pass | pass | pass | Verified |
| Northwestern University | pass | pass | pass | Verified |
| University of California, Riverside | pass | pass | pass | Verified |
| University of California, Irvine | pass | pass | pass | Verified |
| University of Virginia | pass | pass | pass | Verified |
| Rutgers University-New Brunswick | pass | pass | pass | Verified |
| Duke University | pass | pass | fail | Open |
| Fudan University | pass | pass | fail | Open |
| The Pennsylvania State University | pass | pass | pass | Verified |
| University of Utah | pass | pass | pass | Verified |
| Arizona State University | pass | pass | fail | Open |
| Boston University | pass | pass | fail | Open |
| George Mason University | pass | pass | fail | Open |
| Huazhong University of Science and Technology | pass | pass | fail | Open |
| Imperial College London | pass | pass | fail | Open |
| Simon Fraser University | pass | pass | fail | Open |
| Texas A&M University | pass | pass | pass | Verified |
| The University of British Columbia | pass | pass | fail | Open |
| University of California, Santa Barbara | pass | pass | fail | Open |
| University of California, Santa Cruz | pass | pass | fail | Whole-class source repair |
| University at Buffalo, The State University of New York | pass | pass | fail | Open |
| City University of Hong Kong | pass | pass | fail | Open |
| University of Colorado Boulder | pass | pass | fail | Open |
| The University of Hong Kong | pass | pass | fail | Open |
| Mohamed bin Zayed University of Artificial Intelligence | pass | pass | pass | Verified |
| North Carolina State University | pass | pass | pass | Verified |
| The Ohio State University | pass | pass | fail | Open |
| Renmin University of China | pass | pass | fail | Open |
| Rice University | pass | pass | fail | Two sampled source corrections awaiting verification |
| The University of Sydney | pass | pass | fail | Open |
| Technische Universität Darmstadt | pass | pass | fail | Open |
| TU Wien | pass | pass | pass | Verified |
| University of Illinois Chicago | pass | pass | fail | Open |
| The University of North Carolina at Chapel Hill | pass | pass | fail | Open |
| Yale University | pass | pass | fail | Open |
| Beihang University | pass | pass | fail | Signed packet; fresh integration checks pending |
| Brown University | pass | pass | pass | Verified |
| CISPA Helmholtz Center for Information Security | pass | pass | pass | Verified |
| The Chinese University of Hong Kong, Shenzhen | pass | pass | fail | Open |
| Korea University | pass | pass | fail | Open |
| Monash University | pass | pass | fail | Open |
| The Hong Kong Polytechnic University | pass | pass | fail | Open |
| Pohang University of Science and Technology | pass | pass | fail | Open |
| Singapore Management University | pass | pass | pass | Verified |
| Sun Yat-sen University | pass | pass | fail | Open |
| Delft University of Technology | pass | pass | fail | Open |
| University of California, Davis | pass | pass | fail | Open |
| University of Central Florida | pass | pass | fail | Frozen 90-row class; fresh independent review pending |
| University College London | pass | pass | fail | Open |
| University of Minnesota Twin Cities | pass | pass | fail | Open |
