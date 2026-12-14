# NUS and UC Irvine — Stages 3–4, 2026-12-13

Both schools pass live Stages 2, 3, and 4 after the reviewed corrections and native rebuilds. NUS also passes Stage 5; UCI's 40 existing Stage 5 items remain for later identity work.

| School | Labs | Stage 3 open, before → after | Stage 4 open, before → after | Distinct works, before → after | Lab–paper links, before → after |
|---|---:|---:|---:|---:|---:|
| NUS | 148 | 2 → 0 | 0 → 0 | 6,476 → 6,482 | 7,199 → 7,210 |
| UC Irvine | 241 | 0 → 0 | 1 → 0 | 9,381 → 9,489 | 10,451 → 10,567 |

## Per-lab inventories

- [NUS: all 148 labs](nus/papers-by-lab.md), [CSV with attribution evidence](nus/papers-by-lab.csv).
- [UC Irvine: all 241 labs](uci/papers-by-lab.md), [CSV with attribution evidence](uci/papers-by-lab.csv).

A coauthored work may appear under more than one lab. These are attributed records for 2016–2026; later identity and paper audits are still required. Two NUS labs and 21 UCI labs have no attributed papers in this build and remain visible in the index. That is unresolved coverage, not proof of no publications.

## Reviewed source decisions

**NUS.** The officially linked, SHA-pinned homepages establish Jane E = Jane L. E (鄂小简) and WONG Lim Soon = WONG Limsoon. Two ownership flags are resolved. URL, original bytes, kind, reason, and status remain the audited values, so the existing seeded Stage 3 audit population fingerprints are unchanged. The historical corrected audit failure is retained. Separate lab links visible on the selected homepages are preserved as leads in [the source review](nus-source-review.json), without claiming that homepage coverage establishes student or publication completeness.

**UCI.** Each 2021–2025 all-campus faculty catalogue capture names Mizuko “Mimi” Ito with her Professor in Residence title in the endowed-chair section. The embedded nickname explains the earlier missed matches. [Five original-byte source reviews](uci-source-review.json) pin exact archive URLs, hashes, literal quotes, and one proven calendar year each. The new school override supplies both gate evidence and native builder year proofs. The old unresolved search history and the previously accepted 2023/2024 magazine evidence remain preserved. No interpolated appointment span is created.

Ito's native paper inventory rises from two to 11 records. The rebuild also applies the previously reviewed Chen, Gulsen, and Molloi periods: 79, 14, and 14 additional lab–paper links respectively. NUS's 11 added links come from the current native inputs and attribution rules, independently of the two ownership-only changes. Added records retain their native appointment and identity evidence in each school's `added-paper-review.json`; none is labeled as having passed the later paper audit.

## Verification

The two Slurm native builds used commit `37676c82a6c320efc463798b98f6e8bd01fd55b9`, 3 CPUs, 40 GB, and a 45-minute limit: NUS job `32881076` completed in 2:53; UCI job `32881078` in 3:49. Both jobs passed submission preflight and exited 0.

Each school has `inventory-manifest.json`, `gate-and-source-checks.json`, and `paper-conservation.json`. All 7,199 original NUS and 10,451 original UCI lab–paper identifiers remain selected, with no lost lab, lost paper, or edition remapping. Source originals were already retained in canonical capture databases; no new network capture was required for an accepted decision. Native outputs were first checked in private overlays. Canonical integration is checked after the reviewed inputs land; its machine receipts are retained in task scratch.

`review_sources.py` records the decisions against their unrevised preimages. `check_gates.py`, `reconcile_papers.py`, and `export_inventory.py` independently recheck sources, conservation, gates, and exports using the selected `atlas_paths` environment. `baseline-bundle-receipt.json` pins original bytes and local backup locations. The source and baseline receipts contain references, not copied raw web pages.
