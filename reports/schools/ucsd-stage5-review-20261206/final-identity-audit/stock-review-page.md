# Source audit: ucsd / identity (stage 5)

seed `d7dd82897721`, sample hash `ac832090614eba65`, 3 of 3 rows, drawn by `codex-stage5-20261206`. The reviewer must be someone else.

A row FAILS only if a source you read proves it wrong (an identity/papers exist for a held PI; for a row marked [dblp] or [openalex] (a binding): the record or author id belongs to another person, a namesake). Not finding proof is a pass of the recorded evidence, not of the claim: say what you read.

## Glenn Tesler
```json
{
 "owned_per_work_only": true,
 "review": {
  "reviewed_by": "codex-ucsd-papers60-20261127",
  "reviewed_on": "2026-11-27",
  "why": "One exact owned2017 paper; author ID is absent. Individual raw-school authorship and primary PDF p29 corroborate UCSD. No global author cluster assigned."
 },
 "source_items": [
  {
   "url": "https://mathweb.ucsd.edu/~gptesler/pubs.html",
   "sha256": "9057530eeedc5cdf1d22d132074d1564ecf191827128a66730a7e4f7955b53a9",
   "quote": "Glenn Tesler. Multi de Bruijn sequences, Journal of Combinatorics, 8 no. 3 (2017), 439-474."
  }
 ],
 "credited_works": [
  {
   "title": "Multi de Bruijn sequences",
   "year": 2017,
   "url": "https://mathweb.ucsd.edu/~gptesler/pubs.html",
   "sha256": "9057530eeedc5cdf1d22d132074d1564ecf191827128a66730a7e4f7955b53a9"
  }
 ]
}
```

## Ingolf Krueger
```json
{
 "no_papers": true,
 "why_no_papers": "Researched on2026-12-06 for the actual admitted UCSD listing years2016–2022. The independently source-confirmed DBLP k/IngolfKruger record includes Ingolf Krüger, Ingolf Krueger and Ingolf H. Krüger; its complete84-record official bibliography ends in2014. A complete read-only search of214395 unique works in the existing UCSD school sweep using the family plus fullfirstgiven or initial in raw/display authorships found0 matches, including the spelling-normalized Krueger/Krüger variants. The original current UCSD Jacobs faculty profile confirms the CSE systems researcher and institutional ikrueger account, but provides only historical research/patent biography, not evidence of a later research publication. Homepage/CV discovery did not establish an accessible current owned bibliography; unavailable pages are not counted as proof of absence. No attributable qualifying2016–2022 research work was established in these finite researched sources. Preserve the PI and the correct DBLP identity; this bounded researched reason must be reconsidered if an actual supported in-window work is found."
}
```

## Pradeep K. Khosla
```json
{
 "owned_per_work_only": true,
 "review": {
  "reviewed_by": "codex-stage5-20261206",
  "reviewed_on": "2026-12-06",
  "why": "Original full primary preprint explicitly credits the complete name Pradeep K.Khosla with numbered UCSD CSE affiliation; original ownCV independently proves DistinguishedProfessor in CSE/ECE2012-present. Institution-maintained profile and original publisher-deposited journal record independently credit samefullauthor and exact2022journal title. Admit only individually reviewed publication titles; no globalDBLP,ORCID orOpenAlexcluster bound. The2020Science policy letter is not accepted as research. Preprint and journal provenance/versions remain explicit."
 },
 "source_items": [
  {
   "url": "https://pmc-oa-opendata.s3.amazonaws.com/PMC8996633.2/PMC8996633.2.pdf",
   "sha256": "0abcb968e78c7d2e50d72b59a01c588006f617b8e02f2ff9876ea52ad7d5c09d",
   "quote": "Patty Maysent24, David Pride25, Pradeep K. Khosla6, Louise C. Laurent3,9,26, Gene W Yeo3,26,27,"
  },
  {
   "url": "https://chancellor.ucsd.edu/_files/about/about-the-chancellor/Pradeep_Khosla_CV-2022-Dec.pdf",
   "sha256": "6803b81c242df9c119792afae673e5bf6be4f98fa28f7a47942324aa0fbf0e76",
   "quote": "Distinguished Professor of Electrical and Computer"
  },
  {
   "url": "https://profiles.ucsd.edu/Pradeep.Khosla",
   "sha256": "5eab07cd3385d64b7898d6494508c4db8ca2f5091ab637cd57d4f86500bc78ba",
   "quote": "Wastewater sequencing reveals early cryptic SARS-CoV-2 variant transmission. Nature. 2022"
```

## Verdict file

```json
[
 {
  "name": "Glenn Tesler",
  "verdict": "pass|fail",
  "evidence": "URL + quote of what you read",
  "fixed": false
 }
]
```
`record` adds reviewed_by, seed and sample_hash to every row. More than 2 fails: the class is reworked, then redrawn.
