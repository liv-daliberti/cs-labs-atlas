# Stage 2 target: 75 passing schools

Fresh baseline: **62/105 schools pass every gate through Stage 2; 13 additional passes are needed to reach 75.** Measured 2026-12-12T14:52:20.717191+00:00 by compute job `32849317`, using code `c1d5f3ac5c30d611400ecc5454f77bd1cb8e38b7`. This replaces the older 63/105 report; it does not credit unlanded or private results.

All 105 schools pass gates 0 and 1 in this baseline. Stage 1 checks source presence, not complete historical roster coverage. The all-school Stage 2 goal remains in progress.

NCSU has an unchanged, independently signed 50-row audit with zero failures. Its full private census and candidate replay also passes gates 0–2. Canonical native outputs already match the private rebuild: all 811 faculty records and 164 PI flags, collection, listings and candidates are identical; only a build timestamp differs. Its source-name bindings are also already present unchanged in canonical data. The reviewed decisions and signed audit await final integration checks and landing. It is not included in the 62 passing total.

The independent Renmin audit of frozen seed `1886c72b22f5` found three source-proven missed faculty identities: Ruihua Song, Zhiwu Lu and Wei Lu. All 236 population fingerprints and the original 50-row draw are preserved; the other 47 rows remain unjudged. The affected class needs whole-class rework and a fresh independent audit. See [the exact findings](evidence/renmin-independent-75/1886c72b22f5-independent-partial-failure.json).

Existing easy-ten and Claude school workers retain their live claims. Collection-job success, private passes and unsigned audits do not establish completion. The failed inherited UBC finalizer is also not a passing integration receipt.

The baseline measurements and every gate finding are in [target75-baseline.json](target75-baseline.json). Private replay and validation receipts are in `/n/fs/resemble/homogenizing-science/scratch/all-schools-stage2-1211/`.

| School | Stage 0 | Stage 1 | Stage 2 | Work state |
| --- | --- | --- | --- | --- |
| Princeton University | pass | pass | pass | Complete |
| Carnegie Mellon University | pass | pass | pass | Complete |
| EPFL | pass | pass | pass | Complete |
| Massachusetts Institute of Technology | pass | pass | pass | Complete |
| University of California, Berkeley | pass | pass | pass | Complete |
| Stanford University | pass | pass | pass | Complete |
| University of Michigan | pass | pass | pass | Complete |
| University of Chicago | pass | pass | pass | Complete |
| Georgia Institute of Technology | pass | pass | pass | Complete |
| Harvard University | pass | pass | pass | Complete |
| Johns Hopkins University | pass | pass | pass | Complete |
| Washington University in St. Louis | pass | pass | pass | Complete |
| University of Oxford | pass | pass | pass | Complete |
| University of Cambridge | pass | pass | pass | Complete |
| University of Toronto | pass | pass | pass | Complete |
| University of Washington | pass | pass | pass | Complete |
| Wuhan University | pass | pass | pass | Complete |
| The Hong Kong University of Science and Technology | pass | pass | pass | Complete |
| Peking University | pass | pass | pass | Complete |
| The University of Texas at Austin | pass | pass | pass | Complete |
| Harbin Institute of Technology | pass | pass | pass | Complete |
| Purdue University, West Lafayette | pass | pass | pass | Complete |
| Tsinghua University | pass | pass | pass | Complete |
| Virginia Tech | pass | pass | pass | Complete |
| Nanyang Technological University | pass | pass | pass | Complete |
| University of Science and Technology of China | pass | pass | pass | Complete |
| Southeast University | pass | pass | pass | Complete |
| University of Illinois Urbana-Champaign | pass | pass | pass | Complete |
| University of California San Diego | pass | pass | pass | Complete |
| New York University | pass | pass | pass | Complete |
| University of Maryland, College Park | pass | pass | pass | Complete |
| Cornell University | pass | pass | pass | Complete |
| The Chinese University of Hong Kong | pass | pass | pass | Complete |
| ETH Zurich | pass | pass | pass | Complete |
| National University of Singapore | pass | pass | pass | Complete |
| Shanghai Jiao Tong University | pass | pass | pass | Complete |
| University of Electronic Science and Technology of China | pass | pass | pass | Complete |
| Zhejiang University | pass | pass | pass | Complete |
| Korea Advanced Institute of Science and Technology | pass | pass | pass | Complete |
| Northeastern University | pass | pass | pass | Complete |
| Chinese Academy of Sciences | pass | pass | open | Existing easy-ten worker |
| Max Planck Society | pass | pass | pass | Complete |
| Seoul National University | pass | pass | pass | Complete |
| Nanjing University | pass | pass | open | Existing easy-ten worker |
| University of Wisconsin-Madison | pass | pass | pass | Complete |
| Columbia University | pass | pass | pass | Complete |
| Technical University of Munich | pass | pass | pass | Complete |
| University of California, Los Angeles | pass | pass | pass | Complete |
| University of Pennsylvania | pass | pass | pass | Complete |
| University of Waterloo | pass | pass | pass | Complete |
| The University of Edinburgh | pass | pass | pass | Complete |
| Technion - Israel Institute of Technology | pass | pass | pass | Complete |
| University of Massachusetts Amherst | pass | pass | pass | Complete |
| University of Southern California | pass | pass | pass | Complete |
| Tel Aviv University | pass | pass | open | Existing easy-ten worker |
| Stony Brook University | pass | pass | pass | Complete |
| Northwestern University | pass | pass | pass | Complete |
| University of California, Riverside | pass | pass | pass | Complete |
| University of California, Irvine | pass | pass | pass | Complete |
| University of Virginia | pass | pass | pass | Complete |
| Rutgers University-New Brunswick | pass | pass | pass | Complete |
| Duke University | pass | pass | open | Existing Claude worker |
| Fudan University | pass | pass | open | Existing Claude worker |
| The Pennsylvania State University | pass | pass | pass | Complete |
| University of Utah | pass | pass | pass | Complete |
| Arizona State University | pass | pass | open | Source screening and independent review required |
| Boston University | pass | pass | open | Source screening and independent review required |
| George Mason University | pass | pass | open | Source screening and independent review required |
| Huazhong University of Science and Technology | pass | pass | open | Source screening and independent review required |
| Imperial College London | pass | pass | open | Existing Claude worker |
| Simon Fraser University | pass | pass | open | Source screening and independent review required |
| Texas A&M University | pass | pass | open | Existing Claude worker |
| The University of British Columbia | pass | pass | open | Source screening and independent review required |
| University of California, Santa Barbara | pass | pass | open | Existing Claude worker |
| University of California, Santa Cruz | pass | pass | open | Source screening and independent review required |
| University at Buffalo, The State University of New York | pass | pass | open | Source screening and independent review required |
| City University of Hong Kong | pass | pass | open | Source screening and independent review required |
| University of Colorado Boulder | pass | pass | open | Source screening and independent review required |
| The University of Hong Kong | pass | pass | open | Source screening and independent review required |
| Mohamed bin Zayed University of Artificial Intelligence | pass | pass | open | Existing easy-ten worker |
| North Carolina State University | pass | pass | open | Private pass; reviewed-input integration required |
| The Ohio State University | pass | pass | open | Existing easy-ten worker |
| Renmin University of China | pass | pass | open | Whole-class source repair and fresh audit required |
| Rice University | pass | pass | open | Source screening and independent review required |
| The University of Sydney | pass | pass | open | Source screening and independent review required |
| Technische Universität Darmstadt | pass | pass | open | Source screening and independent review required |
| TU Wien | pass | pass | open | Existing easy-ten worker |
| University of Illinois Chicago | pass | pass | open | Source screening and independent review required |
| The University of North Carolina at Chapel Hill | pass | pass | open | Source screening and independent review required |
| Yale University | pass | pass | open | Source screening and independent review required |
| Beihang University | pass | pass | open | Existing easy-ten worker |
| Brown University | pass | pass | open | Existing easy-ten worker |
| CISPA Helmholtz Center for Information Security | pass | pass | pass | Complete |
| The Chinese University of Hong Kong, Shenzhen | pass | pass | open | Source screening and independent review required |
| Korea University | pass | pass | open | Source screening and independent review required |
| Monash University | pass | pass | open | Source screening and independent review required |
| The Hong Kong Polytechnic University | pass | pass | open | Source screening and independent review required |
| Pohang University of Science and Technology | pass | pass | open | Existing easy-ten worker |
| Singapore Management University | pass | pass | pass | Complete |
| Sun Yat-sen University | pass | pass | open | Source screening and independent review required |
| Delft University of Technology | pass | pass | open | Source screening and independent review required |
| University of California, Davis | pass | pass | open | Source screening and independent review required |
| University of Central Florida | pass | pass | open | Existing easy-ten worker |
| University College London | pass | pass | open | Source screening and independent review required |
| University of Minnesota Twin Cities | pass | pass | open | Source screening and independent review required |
