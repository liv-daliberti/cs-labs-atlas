# Purdue Stage 5: identity closeout, 2026-11-30

The initial live gate had eight open items: Ying Zhu lacked a current identity receipt, six valid identities yielded no eligible papers without explicit dispositions, and the old identity audit was stale.

Ying Zhu retains her existing exact owned-publication route and two verified paper claims. Her mixed DBLP person remains rejected; no global author ID or inherited ORCID is added. The existing owned citations now carry the explicit URL/SHA-256 fields and dated review required by the current gate.

Buster Dunsmore, Ahmed K. Elmagarmid, Kihong Park, Hatef Monajemi, Anne Carpenter and Midhul Vuppalapati retain their identities and faculty observations. Their individual source reviews record that the searched corpus yielded no verified eligible 2016–2026 own-Purdue research paper. Earlier publications, other-employer affiliations, namesakes and dissertations remain outside that claim. Each decision preserves primary quotes and hashes, the native scientific package hashes and local bibliography provenance. These are bounded search outcomes, not claims that the faculty never published.

The fresh independent audit draws every row in the eight-row identity-review population, including the mandatory owned-publication row. Seed: `purdue-stage5-20261130`; sample hash: `0717076021d0ca02`. The reviewer is `codex-purdue5-auditor-1130`, separate from worker `codex-wrap-1130`. The audit exposed a false legacy no-identity hold for the campus-excluded Jiang Yu Zheng; its failure, evidence and correction are preserved rather than replaced by a clean redraw.

The original unjudged draw and first judged audit are retained in `reviewed/stage5-identity-audit-history-20261130.json`. The active `reviewed/audit-identity.json` keeps the drawn row and its failure/fix history. The scientific package (`pis.json`, `students.json`, `lab_papers.jsonl.gz`, `student_papers.jsonl.gz`) stays byte-identical; the live paper-copy collector is unaffected.

Final isolated gate: **pass, zero open items**. All eight drawn rows were reviewed: seven passed; the one failed legacy row was corrected and independently verified under the original draw. Repository lint and all 40 charter checks passed. All changed override entries pass their schema; the inherited whole-file null `Alexandra Boltasseva.why_superseded_home_department` finding is outside this change. Full-suite landing validation is required before integration.
