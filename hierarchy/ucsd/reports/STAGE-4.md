# UCSD onboarding, stage 4 (appointment periods) - submitted, 2026-11-24

Chain submitted by hand (stage_gate has no dependency option): `atlas_pipeline.submit('stage4-ucsd', ..., dependency='afterany:32543240')`, so Wayback fetching starts only
when the stage-3 labpage-discover array ends (one fetching stage at a time, L-28/L-49). Jobs (afterok chain): periods-fetch 32545271, extract 32545272, gaps 32545273,
extend 32545274, truncated 32545275, deep 32545276. Run again for PIs that stage 2 adds (fetch is incremental).

## Recovery, 2026-11-27

The original fetch timed out; extract and its dependent steps were cancelled.
Offline extraction from the saved captures proposed 14 periods. Source review
rejected seven postal-code false years and a biography of another person, and
held two historical open-ended statements pending later departure evidence.

Five independently reviewed periods are now in `reviewed/faculty-periods.json`:
Christensen starts July 2016, confirmed through the 2026-07-17 capture; Shacham's
2007–2018 interval carries the literal announced Fall 2018 move to UT Austin;
Geiger starts in 2020, confirmed 2026-11-25; Cheng starts in 1986 and Ramamoorthi
on 2014-07-01, both confirmed by current official profiles on 2026-11-27.
No unsupported appointment day is inferred from a month or year.

Jensen's full-professor phase is not a total UCSD departure: his later emeritus
listings remain. Zhou's historical start statement is not used to infer a
current open interval; her dated annual listings remain independent evidence.
Neither omitted period removes a PI or a listing.

Original bytes are preserved under UCSD raw `papers60-20261127/`; each accepted
evidence item names its source file and original SHA-256. The exact five-period
input hash is c4339e4523eb2a46af95d51e395f25d7facc63a5bd31df30cdec6d62f6772232.
Independent source receipt: `ucsd-papers60-1127/independent-review/`
`faculty-period-repaired-input-audit-r2.json`, SHA-256
f64a0c6c8ec7208358d69711df413b59430fcd049b5d21652436487cd698e2c8.
This records source approval; later native, paper, identity and download gates
are assessed against their own frozen inputs and outputs.

Additional primary appointment evidence (2026-11-27): Ronald Graham's official
UCSD obituary gives a 1999 faculty arrival and death on 2020-07-06; later stale
listing years do not extend his appointment. Frank Würthwein's official 2015
UCSD account states a 2003 arrival, corroborated by the current HDSI professor
profile. Michael Norman's own CV in the January 2014 Senate proposal gives
UCSD Professor of Physics from 2000 and Distinguished Professor from 2007;
the current astronomy faculty page specifically says Professor of the Graduate
Division. No unobserved rank-transition year is inferred. These three exact
input deltas were independently reviewed (tail-three-source-input-delta-audit-r1,
SHA256 f3d77a61dcb377e3efb99a0040e67a9a9a3e6e543b37f5c8c0e9922d70c1b0bf).

Justin Eldridge's official HDSI profile explicitly states that he joined in
2018 and identifies his current teaching-professor appointment. Aaron
Fraenkel's February 2022 CV alone does not prove a later 2022 appointment.
Separate saved HDSI departmental faculty listings captured on 2021-08-13
and 2022-03-02 explicitly identify Aaron as Assistant Teaching Professor.
The reviewed supplement appends these two actual calendar-year observations
to the registered listings input, preserving every existing row. It does not
infer a 2023 or 2026 Aaron appointment. The 2022 original has SHA256
6fa5fd248fccf50eb0a87c30978eb93e13c9c3827f144866a8bec655755f607c.


## Final source repair and validation, 2026-11-30 — passed

Approved native job **32659482**, snapshot `402e47eb`, passes gate 4 with **zero open items** across 252 PIs. The source batch adds bounded starts for Nie (2007), Rhoades (2012), Leok (July 2009) and Suk (2017), plus nine exact profile-year observations. Meyer's unproven 2023–2025 years remain held. Michael B. Taylor's conflicting 2016/2017 departure evidence is retained, and stale post-2017 listings do not admit papers. Exact 2025/2026 nonprimary-role holds for Henrik Wann Jensen, Kamalika Chaudhuri and Arun Kumar remain separate from ordinary School appointments.

A dated professor listing establishes its observed calendar year, not an intervening interval. Group membership, programme faculty status, an old alumni header or a current profile never fabricates an appointment start or continuity. All original responses are retained and hashed before gzip decoding. The final native preservation check explains every retired prior PI-paper key and admits no foreign student proposals.

## Source points (D-0143, 2026-12-10)

The official archived2023–24,2024–25 and2025–26 catalogs name David A. Meyer in Mathematics under Professors, without an emeritus designation. Each edition proves its beginning calendar year only; the accepted2022 profile point remains.

The sole remaining appointment-gap person (David A. Meyer) now has proof for all 3 previously unresolved calendar years. Stock gate4: pass,0open; all gates0–5: pass. Each source is only a same-year faculty observation; no continuous interval, identity or new publication claim was granted. All prior native package files and managed reviewed inputs were hash-preserved; Princeton’s canonical evidence store was also unchanged.

The exact source evidence, independent reviews, guarded before/after installation and gate readbacks are retained in `reports/schools/og40-stage5-points-20261210/`. Original response bytes remain at their cited capture-store/file paths. Historical unproven search records remain preserved; the stock gate now reads the independently verified positive year proofs in its derived evidence artifact.
