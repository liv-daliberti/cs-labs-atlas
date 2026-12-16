**Result:** Reconciled the metadata of all 108 existing positive HKUST website selections against their exact retained originals, pending separate independent review.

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

**Owner decisions:** None. Root owns the native rebuild and durability replay; a separate reviewer owns the final source review and accuracy audit.

**Caveats:**

- Same-source metadata retention uses the existing classification guard; four ownership cases additionally bind `retained_review` to the unchanged exact URL and SHA. No generic alias, eligibility rule or source-access policy changes. Kun Xu retains personal-path precedence.
- Original discovery wording and old statuses remain explicitly historical, with prior fields preserved in source history. Palomar's retained embedded JSON artifact has unknown original HTTP status/date; its fields are distinguished from visible DOM and corroborated by the dated full-name IEDA contact block. Ming Liu's 2020–2024 Guangzhou role and mixed affiliations, and Pan Hui's concurrent roles and previous CSE tenure, remain qualified.
- All 108 source receipts and nonempty nested quotes were checked against retained bytes; current reviewed proof names/ties were checked against their source text. Kai Tang's truncated quote was replaced by literal `Dr. Kai TANG`. All selected URLs, hashes, kinds and roster/publication pointers, and the 29 negative objects, are conserved. No native build, cache write, audit, canonical activation, or PI/home/science admission was performed.

**Files:**

- `/n/fs/resemble/homogenizing-science/worktrees/hkust-metadata-author-1216/hierarchy/hkust/reviewed/lab-websites.json` SHA `9bb1ecd069d85175266c88606b8e42f4de74e5baf1a9168a304198bf18e57591`.
- `/n/fs/resemble/homogenizing-science/worktrees/hkust-metadata-author-1216/hierarchy/hkust/reviewed/person-website-review.json` SHA `b4b4b772c729dab9b4f230dfa7ec6f17b85438d93f60ef85924d23a23f35f6a9`.
- `/n/fs/resemble/homogenizing-science/scratch/stage3-remainder-20261215/hkust-metadata-author/ALL108-EXACT-PRIMARY-READS.json` and `AUTHOR-EXACT-AFTEROBJECTS-AND-CONSERVATION.json` record the actual original receipts and conservation checks. The private `reconcile_metadata.py` records the exact authoring operation.
