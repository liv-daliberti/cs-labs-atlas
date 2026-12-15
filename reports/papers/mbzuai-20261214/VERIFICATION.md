# MBZUAI repaired private verification

Job **32921801**, completed **0:0**; source snapshot `6c76b10f0d10171489b0c056512193ec1ef6c845`.

| Measure | Result |
| --- | ---: |
| Original PIs conserved | 109 |
| PI–paper links | 3543 |
| Distinct papers | 2895 |
| Labs with native papers | 97 |
| Labs with source citations | 109 |
| Citation records, including retained variants | 26,601 |
| Removed predecessor claims, all accounted for | 902 |
| Unexplained removals | 0 |
| Unrepaired known failed sample cases | 0 |
| Native schemas checked / violations | 16 / 0 |
| Optional other-stage files absent | 16 |
| New native student rows pending Stage 6 | 40 |

| Stage | Gate | Open |
| --- | --- | ---: |
| 0 | pass | 0 |
| 1 | pass | 0 |
| 2 | pass | 0 |
| 3 | pass | 0 |
| 4 | pass | 0 |
| 5 | fail | 12 |

Stage 5 retains 12 open yield findings. Paper accuracy is **not accepted**.
The failed predecessor audit and active acceptance input remain unchanged.

## Known failed sample cases

| Sample | PI | Repair outcome |
| --- | --- | --- |
| 1 | Martin Takáč | publication date or precision repaired |
| 5 | Muhammad Abdul-Mageed | held or removed from native claims |
| 7 | Jin Tian | publication date or precision repaired |
| 9 | Mohsen Guizani | publication date or precision repaired |
| 10 | Hanan Aldarmaki | published edition leads |
| 14 | Timothy Baldwin | publication date or precision repaired |
| 15 | Ian Reid | publication date or precision repaired |
| 16 | Karthik Nandakumar | published edition leads |
| 19 | Monojit Choudhury | publication date or precision repaired |
| 20 | Youcheng Sun | publication date or precision repaired |

## Exact seals

Repaired population: `7eb6bc0851e29b865cf53fc637f29beb2b25982f5808438164dbad1cd77f0959`.

Failed predecessor population: `24c01991492036547be9b1fdaaf255ec84f7732d86394e6185d4c8d6bfcdf344`.

Verification JSON SHA-256: `a3bb98cdf9d4decc7d6b22175968edebbfa37f58c484200b305d2c65b72338d2`.

| Native file | SHA-256 |
| --- | --- |
| pis.json | `226dba3a4c058ba3ddded8af1ed7df951aaa71be1166144a6c81c058c8398a04` |
| students.json | `5d88571f58519aef4ee12aa8436c389ccafd8d10ababb3fcb88bd594e026fa13` |
| lab_papers.jsonl.gz | `cd14f4660cf92ee3ac55711401e501d455823b7c2f45a85b08da5073cc29f118` |
| report.json | `b7376827251970ad0da0ee8387dfe0014191ca79a39a8d285a378ccd8906f686` |

| Reviewed input | SHA-256 |
| --- | --- |
| publication-date-review.json | `000875fd0d0e3814a46b57768defb671e6781914f43bddf3c201eb0dba17b57d` |
| paper-claim-review.json | `9c92a8f8962867699d2c3b61ee7cfa0cf2deb42b74882ab0584b1c7dd8806d3f` |
| publisher-publications.json | `e48c7a638cec569c10e2505c4062fba0e9b557b6f128a5fe5592ff1fd8afe6d0` |
| identity-bindings-school.json | `9875f11bf12021e986bf7f79cdfc54f6c309ddd4cb7771668061540323abeebf` |
| census-overrides-school.json | `01cac03961b00df798dba2227d879068c46b585f92cbb937aef5451cba262cda` |
| faculty-periods.json | `6a8d5f72f22e3117caec89ebb46d55bc9c2c0c66b65ed2190da9c3d4f1d5437c` |
| lab-websites.json | `f9457aaf12fd0a7661d9cd4a0b3828b6ffc851106912ff256745ca34cf47a750` |
| labpage-acceptance.json | `393a39b6ee7f28327579ac1150fdf71edb24e728f762f03bed4c06e084e2b959` |

Immutable source plan: `repair-plan-32921801.json` in the retained repair root.
Full machine receipts: `final-private-verification.json` and
`final-private-verification-schema.json` in the same root.
This source-class worker verification does not replace an independent paper audit.
