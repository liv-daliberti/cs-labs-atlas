"""Rewrites -> an `abstracts` table that embed.py can read (--texts-db), after the content-preservation filter.

  build_texts.py build --style polish|paraphrase [--subsample]
reads   EMB/allai/rewrites_<style>.sqlite (rewrite.py merge) and EMB/texts.sqlite (title, original abstract)
writes  EMB/allai/texts_<style>.sqlite   abstracts(paper_id PK, title, abstract = the rewrite, src, words, text_hash = hash(title + '\\n' + rewrite))
        EMB/allai/flags_<style>.parquet   one row per rewrite: ok, why, the preservation checks and keep (the filter's verdict)
The filter (preserve.py `keep_rule`): the rewrite is ok (not truncated, not a refusal), loses fewer than 25% of the source's numbers, adds
no more than 25% new numbers, and loses fewer than 25% of its named methods (acronyms / CamelCase / hyphenated names). Rows that fail are
reported with their reason and left out of the all-AI corpus; the analyses then compare the SAME papers' originals and rewrites.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'embeddings'))
sys.path.insert(0, str(HERE))
import ecommon as C  # noqa: E402
import preserve as PR  # noqa: E402

ALLAI = C.EMB / 'allai'


def build(style, subsample=False):
    rw = sqlite3.connect(f'file:{ALLAI / f"rewrites_{style}.sqlite"}?mode=ro', uri=True)
    rows = rw.execute('select paper_id, text, ok, why, words, text_hash_src from rw').fetchall()
    tx = sqlite3.connect(f'file:{C.TEXTS_DB}?mode=ro', uri=True, timeout=600)
    src = {p: (t or '', a, h) for p, t, a, h in tx.execute('select paper_id, title, abstract, text_hash from abstracts')}
    tx.close()
    flags, keep, dropped = [], [], []
    gone = stale = 0
    for pid, text, ok, why, words, hsrc in rows:
        # 2026-11-30: rewrites reused from an earlier universe can name a paper id that no longer exists, or come from an abstract that has
        # since changed (a corrected title); neither is this paper's rewrite of its current text, so neither enters the corpus
        if pid not in src:
            gone += 1; continue
        title, ab, h = src[pid]
        if hsrc and hsrc != h:
            stale += 1; continue
        f = PR.checks(ab, text) if ok else {}
        k, reason = PR.keep_rule(ok, why, f)
        flags.append(dict(paper_id=pid, ok=int(ok), why=why or '', keep=int(k), reason=reason, **f))
        row = (pid, title, text, f'allai_{style}', len(text.split()), C.text_hash(title + '\n' + text))
        if k:
            keep.append(row)
        elif ok:
            dropped.append(row)   # ok rewrites the filter dropped: embedded into <model>__allaix for the unfiltered check
    out = ALLAI / f'texts_{style}.sqlite'

    def write(t):
        db = sqlite3.connect(t)
        db.execute('create table abstracts (paper_id text primary key, title text, abstract text, src text, words int, text_hash text)')
        db.executemany('insert into abstracts values (?,?,?,?,?,?)', keep)
        db.commit(); db.close()
    C.atomic_write(out, write)
    keep_all = keep
    keep = dropped
    C.atomic_write(ALLAI / f'texts_{style}_dropped.sqlite', write)
    keep = keep_all
    df = pd.DataFrame(flags)
    df.to_parquet(ALLAI / f'flags_{style}.parquet', index=False)
    C.log(style=style, rewrites=len(rows), not_in_universe=gone, stale_source=stale, kept=len(keep), dropped_ok=len(dropped), reasons=json.dumps(df[df['keep'] == 0]['reason'].value_counts().to_dict()))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build']); ap.add_argument('--style', default='polish')
    a = ap.parse_args()
    build(a.style)
