# UESTC Stage 2: closing pass (2026-11-29)

- Worker: `claude-seu-stage2-20261128`
- Queue task: `UESTC-STAGE2-CLOSE-1129`
- Branch: `agent/uestc-stage2-1129`

Gates 0, 1 and 2 pass with 0 open items. When this pass started, gate 2 had 37 open items.

## What was open and how each item was settled

- **33 candidates with no decision of their own.** Each was decided only as the alias of a Han-keyed row, and the gate matches decisions by name. Each now has its own row, keyed by its exact source id, carrying that row's decision. An accepted Han row gives `census_alias`.

  | Decision | Rows |
  |---|---:|
  | `census_alias` | 16 |
  | `research_or_other_rank` | 7 |
  | `faculty_no_pi_evidence` | 6 |
  | `not_faculty_listed` | 2 |
  | `faculty_not_computing` | 1 |
  | `excluded_unresolved` | 1 |

- **Two `pending_identity_collision` holds (Codex, 2026-11-27):**
  - 叶娅兰 → `census_alias`. There is one census PI of this name, in SCSE, and the graduate-school profile 11413 is the only one of that name in the 2,837-entry directory.
  - 刘奥 → `faculty_not_computing`. He is materials faculty with materials doctoral directions.
  - The DBLP record "Ao Liu" 182/7579-8 (Tokyo Tech + UESTC) is not bridged to 刘奥. It is `excluded_unresolved` (`identity_collision`).
- **Audit seed `c8ceaac780b1`** had 2 failed rows. Both are now `faculty_not_computing`, decided from their stored graduate-school supervisor pages:
  - Kai Chen / 陈凯: instrument science.
  - Zhongyu Li / 李中余: radar and signal processing (D-0049).

  The original audit is archived unchanged as `reviewed/audit-excluded-c8ceaac780b1-20261127.json`.
- **Redraw.** The new exclusion made the draw stale, so the class was redrawn:
  - seed `uestc-close-20261129-bba03cc1`, sample 50 from a population of 1,433;
  - independent reviewer `claude-uestc-stage2-auditor-20261129`, with per-row checks;
  - result: 48 pass, 2 fail.
- **Both new failures are now accepted PIs,** each with a census addition (`added = stage2_close_20261129`). The evidence is stored in `scratch/seu-stage2-1128/uestc/store.sqlite`.
  - **陈云坪 (Yunping Chen), AUTO, 2026.**
    - Source: supervisor page 11107.
    - Rank: 教授.
    - Doctoral row: 081100, with directions 复杂系统与智能信息处理 and 模式识别与智能系统.
    - Research: 人工智能, 深度学习, 空间数据挖掘.
  - **荣智海 (Zhihai Rong), SCSE, 2016–2022.**
    - Source: his Donghua University faculty page, which states "2014.12~2022.02 电子科技大学 计算机科学与工程学院 / 大数据研究中心 教授 / 博士生导师".
    - The host `siis.dhu.edu.cn` was registered in the charter before the fetch.

## Notes

- **Seven sampled rows are already census PIs** under another id: Shijie Zhou, Su Hu, Xiantao Cheng, Yun Li, Fen Miao, Lei Luo and Wei Jiang. Stage 5 should bind those ids.
- **The reviewer's least-sure passes:**
  - Linfeng Xu (许林峰): ICE professor whose page shows master's rows only.
  - Yuming Mao (毛玉明): 教授 and 博士生导师 in wireless networks, with no unit or dates on the page.
