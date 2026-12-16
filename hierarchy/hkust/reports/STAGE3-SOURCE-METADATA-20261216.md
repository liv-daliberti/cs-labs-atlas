**Result:** Reconciled all 108 positive source records, then manually read the source contexts for all 137 existing decisions and recorded truthful retention metadata after the normal build exposed metadata loss. Separate independent review remains required.

**Landed:** Not landed. Source-author branch `agent/hkust-metadata-author-1216`, based on `6f45e501adbe08ebf300361e803ec3c556475554`.

**Numbers:**

| What | Before | After |
|---|---:|---:|
| PI register rows | 137 | 137 |
| Positive website selections | 108 | 108 |
| Unchanged negative outcomes | 29 | 29 |
| Positive rows carrying `none_found` | 79 | 0 |
| Positive rows missing nested evidence | 3 | 0 |
| Contradictory `no_lab_page` section fields | 6 | 0 |
| Exact abbreviated-name ownership bindings added | 0 | 4 |
| Positive exact-URL/SHA retention records | 6 | 108 |
| Bounded negative/linked manual retention records | 18 | 29 |

**Owner decisions:** None. Root owns the native rebuild and durability replay; a separate reviewer owns the final source review and accuracy audit.

**Caveats:**

- Normal private build `32951493` preserved core choices but reset metadata after the classification guard. Every positive decision now has source-author `retained_review` bound to its exact existing URL/SHA, with an individual source-purpose reading. The 29 bounded outcomes use the existing unbound manual form with actual source/permission receipts and explicit fresh-review requirements for new facts. All 24 prior retention objects remain verbatim in history. No code, alias or eligibility changes; Kun Xu retains personal-path precedence.
- Original discovery wording and old statuses remain explicitly historical, with prior fields preserved in source history. Palomar's retained embedded JSON artifact has unknown original HTTP status/date; its fields are distinguished from visible DOM and corroborated by the dated full-name IEDA contact block. Ming Liu's 2020–2024 Guangzhou role and mixed affiliations, and Pan Hui's concurrent roles and previous CSE tenure, remain qualified.
- All 137 core objects remain exactly equal to commit `533581bca` after excluding only the new retention/history metadata. The 108 positive sources were manually read; the 15 unfetched links and 14 reason outcomes were reviewed against actual cached sources. Unfetched targets receive no invented body, hash or HTTP status. Source dates keep their actual stored precision. No native build, cache write, audit, canonical activation, or PI/home/science admission was performed by this author.

**Files:**

- `/n/fs/resemble/homogenizing-science/worktrees/hkust-metadata-author-1216/hierarchy/hkust/reviewed/lab-websites.json` SHA `034fa91ec348ae3f44befce9527853f49ee9fd316eb48cd145ec61cf7f4b5b2c`.
- `/n/fs/resemble/homogenizing-science/worktrees/hkust-metadata-author-1216/hierarchy/hkust/reviewed/person-website-review.json` SHA `35074a65c771425dd9cdd8828e9f9d28b16532ec5b38c51313d61b843b34e992`.
- `/n/fs/resemble/homogenizing-science/scratch/stage3-remainder-20261215/hkust-metadata-author/` contains `MANUAL-108-PURPOSE-READS.json`, `MANUAL29-NEGATIVE-PURPOSE-READS.json`, `ACTUAL29-NEGATIVE-SOURCE-READS.json`, and `RETENTION-AUTHOR-VALIDATION.json`. The private scripts record both authoring operations; the original `533581bca` handoff and failed native trace remain available.
