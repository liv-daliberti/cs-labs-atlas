# SMU Stage3 source integration and guarded promotion

The previous canonical Stage3 check had82open findings: stale PI build metadata and a missing website register. The separately authored78-row source register now records53captured lab/home sites,23bounded absence/access/otherinstitution outcomes and2official links not fetched. Independent review verified111originals and245URL/hash/date/status bindings, corrected class-wide source/kind/metadata defects, and then passed the native default50website audit with0failures. The existing home50audit remains byte-identical and was independently reread. Root evaluated native gates0through3: all pass with0open.

This branch integrates committed source handoff0003a269c from codex-smu-source-author-20261215 and independent audit handoff82c9f348f from codex-smu-independent-1215. Exact source and audit SHA values are in the promotion plan. Review failures and rework remain in the separate independent report. No own-source audit was self-signed.

Canonical activation is pending required full-suite landing. The guarded plan conserves all78PI objects exactly, all home/student/paper hashes and the original114capture rows. It appends436actual source/cache-view records, transfers the actual native build file metadata for identical PI output, and changes only census built_at. Census faculty, source partition, eligibility, identity, ranks and periods are identical. Backups and strict canonical preimages are required before applying; canonical gates0through3 must pass afterward. No push or release.

[Private native preflight](private-native-preflight.json) · [Guarded promotion plan](promotion-plan.json). Root promotion script is in scratch/stage3-remainder-20261215/promote_smu_stage3.py; its exact hash is recorded below.

Promotion script SHA256: c28dfef4acb71bfa9b8f4c78c21b083abe21cceb699918c4659bb5519a71214d
