"""Abstract scores for every lab paper the How much AI page could not count (owner 2026-11-30: "make sure that we have all like 200k+
papers included in this page").

The page counts a paper by its main-body detector share when it has a usable full text, else by its abstract flag (v1 abstract detector,
flag p_v1 >= 1.246e-6, the 12-school operating point). Abstract scores existed only for the sealed 12-school table and the field-300
snapshot, so ~76k lab papers (2016-2025, all with OpenAlex ids) had neither a usable copy nor an abstract score. This fills the abstract
side for every e32 lab paper (WORK/papers_latest.parquet) that has no abstract score in either table, with the SAME rules field300_prep.py
and dose_score.py use: abstract rebuilt from the OpenAlex inverted index, English (OpenAlex language 'en', or a missing language with a
>= 97% ASCII abstract), >= 50 words, a title; v1 on `title | abstract`.

Source: the public OpenAlex works snapshot, streamed part by part exactly as citeage.py does (no API credits, nothing of the dump stored).
stages (WORK/absfill/; restartable)
  need       ids to fill -> need.parquet (w, k, paper_id, home_school, year). With --round R (the daily refresh): only ids no earlier round
             asked for, and only when at least --min-new of them (prints ROUND=R or ROUND=none); a round's chunks go to chunks/R/
  chunk I    one array task: snapshot parts of chunk I -> chunks/abs-III.parquet (w, title, abstract, language, words, english)
  merge      every chunk -> emb/texts.sqlite (the layout dose_score.py reads via CS_ATLAS_EMBEDDINGS=WORK/absfill/emb) + found.csv by school
  scores     ai/parts/abstract/absfill-*.parquet (dose_score.py abstract, absfill_gpu.slurm) -> abstract_scores.parquet (paper_id 'W<id>', p_v1, p_v2)
  status
usage: absfill.py need | chunk I | merge | scores | status   [--id 20261123]
"""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
import e32  # noqa: E402
import oa_snapshot as OA  # noqa: E402

PER = 20                       # parts per chunk, as citeage.py
ID_RX = re.compile(rb'^\{"id":"https://openalex\.org/W(\d+)"')
MIN_WORDS = 50
ASCII_MIN = 0.97
STUDY = Path(e32.P.HOMOGENIZATION_STUDY)
SNAP_V3 = STUDY / 'snapshots' / '2026-11-08' / 'ai'
SNAP_F300 = STUDY / 'snapshots' / 'field300-2026-11-08' / 'ai' / 'abstract_scores.parquet'


def wdir(a):
    d = e32.work_dir(a.id) / 'absfill'
    for sub in ('chunks', 'emb', 'ai'):
        (d / sub).mkdir(parents=True, exist_ok=True)
    return d


def round_of(d):
    """The current round's tag ('' for the first fill, whose chunks sit directly in chunks/)."""
    f = d / 'need.json'
    return json.loads(f.read_text()).get('round', '') if f.exists() else ''


def chunk_dir(d):
    r = round_of(d)
    c = d / 'chunks' / r if r else d / 'chunks'
    c.mkdir(parents=True, exist_ok=True)
    return c


def chunks():
    _, p = OA.manifest('works')
    p = sorted(p, key=lambda x: x[0])
    return [p[i:i + PER] for i in range(0, len(p), PER)]


def abstract_of(inv):
    """field300_common.abstract_of: plain text from an OpenAlex abstract_inverted_index."""
    if not inv:
        return ''
    n = max(p for ps in inv.values() for p in ps) + 1
    words = [''] * n
    for w, ps in inv.items():
        for p in ps:
            if 0 <= p < n:
                words[p] = w
    return ' '.join(w for w in words if w)


def english(lang, abstract):
    """field300_prep.english: OpenAlex language 'en'; a missing language counts as English only for a (nearly) pure ASCII abstract."""
    if lang == 'en':
        return True
    if lang is None:
        a = abstract or ''
        return bool(a) and sum(c < '\x80' for c in a) / len(a) >= ASCII_MIN
    return False


def scored_ids():
    """OpenAlex W ids (int) that already have an abstract score: the sealed 12-school table and the field-300 snapshot."""
    import pandas as pd
    v3 = pd.read_parquet(SNAP_V3 / 'papers_v3.parquet', columns=['paper_id', 'p_ai_abstract'])
    ids = pd.read_parquet(SNAP_V3 / 'paper_ai_v3.parquet', columns=['paper_id', 'oa_id']).dropna()
    have = set(ids.loc[ids['paper_id'].isin(set(v3.loc[v3['p_ai_abstract'].notna(), 'paper_id'])), 'oa_id'])
    have |= set(pd.read_parquet(SNAP_F300, columns=['paper_id'])['paper_id'])
    return {int(x[1:]) for x in have if isinstance(x, str) and x.startswith('W') and x[1:].isdigit()}


def cmd_need(a):
    import pandas as pd
    d = wdir(a)
    df = pd.read_parquet(e32.work_dir(a.id) / 'papers_latest.parquet', columns=['k', 'paper_id', 'oa', 'home_school', 'year'])
    df = df[df['oa'].fillna('').str.match(r'^W\d+$')].copy()
    df['w'] = df['oa'].str[1:].astype('int64')
    have = scored_ids()
    need = df[~df['w'].isin(have)].drop_duplicates('w')
    if a.round:
        asked = set()
        for f in [d / 'need.parquet'] + sorted(d.glob('need-*.parquet')):
            if f.exists():
                asked |= set(pd.read_parquet(f, columns=['w'])['w'].tolist())
        need = need[~need['w'].isin(asked)]
        if len(need) < a.min_new:
            print(json.dumps(dict(round='none', new=len(need)))); print('ROUND=none'); return
        if (d / 'need.parquet').exists():   # keep the earlier round's list: it marks those ids asked
            (d / 'need.parquet').replace(d / f"need-{round_of(d) or 'r0'}.parquet")
        (d / 'need.json').write_text(json.dumps(dict(round=a.round, built=time.strftime('%Y-%m-%dT%H:%M:%S'), need=len(need))))
    need[['w', 'k', 'paper_id', 'home_school', 'year']].to_parquet(d / 'need.parquet', index=False)
    print(json.dumps(dict(papers=len(df), already_scored=int(df['w'].isin(have).sum()), need=len(need),
                          by_school=need['home_school'].value_counts().to_dict())))
    if a.round:
        print(f'ROUND={a.round}')


def cmd_chunk(a):
    import pandas as pd
    d = wdir(a)
    dest = chunk_dir(d) / f'abs-{a.i:03d}.parquet'
    if dest.exists():
        print(json.dumps(dict(chunk=a.i, skipped='done'))); return
    want = set(pd.read_parquet(d / 'need.parquet', columns=['w'])['w'].tolist())
    rows, t0 = [], time.time()
    todo = chunks()[a.i]
    for n, (url, size, _) in enumerate(todo):
        for attempt in range(4):
            try:
                pr = []
                for line in OA.stream_lines(url):
                    m = ID_RX.match(line)
                    if not m or int(m.group(1)) not in want:
                        continue
                    w = json.loads(line)
                    ab = abstract_of(w.get('abstract_inverted_index'))
                    lang = w.get('language')
                    pr.append(dict(w=int(m.group(1)), title=w.get('title') or w.get('display_name') or '', abstract=ab, language=lang,
                                   words=len(ab.split()), english=english(lang, ab)))
                break
            except Exception as e:  # noqa: BLE001  network or gzip error: the part restarts from its start
                print(json.dumps(dict(part_retry=url, attempt=attempt, error=str(e)[:120])), flush=True)
                time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed after retries: {url}')
        rows += pr
        print(json.dumps(dict(chunk=a.i, part=n + 1, of=len(todo), found=len(rows), seconds=int(time.time() - t0))), flush=True)
    tmp = dest.with_name(f'.tmp-{dest.name}')
    pd.DataFrame(rows, columns=['w', 'title', 'abstract', 'language', 'words', 'english']).to_parquet(tmp, index=False)
    tmp.replace(dest)
    print(json.dumps(dict(chunk=a.i, finished=True, found=len(rows), minutes=round((time.time() - t0) / 60, 1))), flush=True)


def cmd_merge(a):
    import pandas as pd
    d = wdir(a)
    n = len(chunks())
    have = sorted(chunk_dir(d).glob('abs-*.parquet'))
    if len(have) < n:
        raise SystemExit(f'{len(have)}/{n} chunks present: run the missing chunk tasks first')
    t = pd.concat([pd.read_parquet(f) for f in have]).drop_duplicates('w')
    need = pd.read_parquet(d / 'need.parquet')
    t = need.merge(t, on='w', how='left')
    t['in_snapshot'] = t['title'].notna()
    t['eligible'] = t['in_snapshot'] & t['english'].fillna(False).astype(bool) & (t['words'].fillna(0) >= MIN_WORDS) & (t['title'].fillna('') != '')
    g = t.groupby('home_school').agg(need=('w', 'size'), in_snapshot=('in_snapshot', 'sum'), has_abstract=('words', lambda x: int((x.fillna(0) > 0).sum())),
                                     eligible=('eligible', 'sum'))
    g.to_csv(d / f"found{'-' + round_of(d) if round_of(d) else ''}.csv")
    e = t[t['eligible']]
    dbp = d / 'emb' / 'texts.sqlite'
    tmp = dbp.with_name('.tmp-texts.sqlite')
    tmp.unlink(missing_ok=True)
    if dbp.exists() and round_of(d):      # a later round adds to the store; dose_score.py skips text hashes it already scored
        import shutil
        shutil.copyfile(dbp, tmp)
    db = sqlite3.connect(tmp)
    db.execute('create table if not exists abstracts (paper_id text primary key, title text, abstract text, src text, words int, text_hash text)')
    db.execute('create table if not exists fulltext (paper_id text primary key, school text, path text, kind text, chars int, words int, usable int, body blob, flags text, text_hash text)')
    db.executemany('insert or ignore into abstracts values (?,?,?,?,?,?)', ((f'W{r.w}', r.title, r.abstract, 'openalex-snapshot', int(r.words),
                   hashlib.sha1((r.title + ' ' + r.abstract).encode('utf-8', 'ignore')).hexdigest()[:16]) for r in e.itertuples(index=False)))
    db.commit(); db.close()
    tmp.replace(dbp)
    print(g.to_string())
    print(json.dumps(dict(need=len(t), in_snapshot=int(t['in_snapshot'].sum()), eligible=len(e), texts=str(dbp))))


def cmd_scores(a):
    import pandas as pd
    d = wdir(a)
    fs = sorted((d / 'ai' / 'parts' / 'abstract').glob('absfill-*.parquet'))
    if not fs:
        raise SystemExit('no absfill score parts: run absfill_gpu.slurm first')
    s = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates('paper_id', keep='last')
    s.to_parquet(d / 'abstract_scores.parquet', index=False)
    print(json.dumps(dict(parts=len(fs), scored=len(s), flagged_share=round(float((s['p_v1'] >= 1.2460367611311106e-06).mean()), 4))))


def cmd_status(a):
    d = wdir(a)
    print(json.dumps(dict(round=round_of(d), chunks_done=len(list(chunk_dir(d).glob('abs-*.parquet'))), chunks=len(chunks()), texts=(d / 'emb' / 'texts.sqlite').exists(),
                          scores=(d / 'abstract_scores.parquet').exists())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['need', 'chunk', 'merge', 'scores', 'status'])
    ap.add_argument('i', nargs='?', type=int, default=0)
    ap.add_argument('--id', default='20261123')
    ap.add_argument('--round', default='', help='need: start a later round with this tag (the daily refresh passes the date)')
    ap.add_argument('--min-new', type=int, default=500)
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
