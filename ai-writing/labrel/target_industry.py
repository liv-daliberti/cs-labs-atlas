"""X3 (b): company-affiliated CS works from the public OpenAlex works snapshot, streamed part by part as absfill.py does (no API, nothing stored but the kept rows).

A work is kept when: published 2016-2025, language en, primary topic field Computer Science, not paratext/retracted, an abstract of >= 50 words, and at
least one authorship whose institution has OpenAlex type 'company'. One parquet per chunk of 20 parts (resumable) in OUT/target/industry/.
  target_industry.py chunk I      one array task
  target_industry.py merge        chunks -> industry_all.parquet (+ counts by year)
"""
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402
import oa_snapshot as OA  # noqa: E402

D = LR.OUT / 'target' / 'industry'
PER = 20
MIN_WORDS = 50
TYPES = {'article', 'preprint', 'book-chapter', 'review', 'conference-paper', 'proceedings-article'}
BIG = {'openai': 'OpenAI', 'deepmind': 'Google/DeepMind', 'google': 'Google/DeepMind', 'meta ': 'Meta', 'meta platforms': 'Meta', 'facebook': 'Meta',
       'microsoft': 'Microsoft', 'anthropic': 'Anthropic'}
IDRX = re.compile(rb'^\{"id":"https://openalex\.org/W(\d+)"')


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def abstract_of(inv):
    if not inv:
        return ''
    n = max(p for ps in inv.values() for p in ps) + 1
    words = [''] * n
    for w, ps in inv.items():
        for p in ps:
            if 0 <= p < n:
                words[p] = w
    return ' '.join(w for w in words if w)


def big_of(names):
    out = set()
    for n in names:
        s = (n or '').lower() + ' '
        for k, v in BIG.items():
            if k in s:
                out.add(v)
    return sorted(out)


def keep(w):
    y = w.get('publication_year')
    if not y or not 2016 <= y <= 2025 or w.get('language') != 'en' or w.get('type') not in TYPES or w.get('is_paratext') or w.get('is_retracted'):
        return None
    pt = w.get('primary_topic') or {}
    if ((pt.get('field') or {}).get('display_name')) != 'Computer Science':
        return None
    ab = abstract_of(w.get('abstract_inverted_index'))
    if len(ab.split()) < MIN_WORDS or not w.get('title'):
        return None
    comp, allinst, first_comp = [], set(), False
    for i, a in enumerate(w.get('authorships') or []):
        for ins in a.get('institutions') or []:
            allinst.add(ins.get('id'))
            if ins.get('type') == 'company':
                comp.append(ins.get('display_name'))
                first_comp = first_comp or a.get('author_position') in ('first', 'last')
    if not comp:
        return None
    n_auth = len(w.get('authorships') or [])
    n_comp_auth = sum(any(ins.get('type') == 'company' for ins in (a.get('institutions') or [])) for a in w.get('authorships') or [])
    return dict(w=int(w['id'].rsplit('/W', 1)[1]), year=y, title=w['title'], abstract=ab, subfield=((pt.get('subfield') or {}).get('display_name')),
                companies='; '.join(sorted(set(comp))[:8]), big=json.dumps(big_of(comp)), n_auth=n_auth, n_comp_auth=n_comp_auth, n_inst=len(allinst),
                first_or_last_company=bool(first_comp), cited_by=w.get('cited_by_count'))


def cmd_chunk(i):
    D.mkdir(parents=True, exist_ok=True)
    dest = D / f'ind-{i:03d}.parquet'
    if dest.exists():
        log(chunk=i, skipped='done'); return
    _, parts = OA.manifest('works')
    parts = sorted(parts, key=lambda x: x[0])
    parts = [parts[k:k + PER] for k in range(0, len(parts), PER)][i]
    rows, t0 = [], time.time()
    for n, (url, size, _) in enumerate(parts):
        for attempt in range(4):
            try:
                pr = []
                for line in OA.stream_lines(url):
                    if b'"type":"company"' not in line:
                        continue
                    r = keep(json.loads(line))
                    if r:
                        pr.append(r)
                break
            except Exception as e:  # noqa: BLE001
                log(part_retry=url, attempt=attempt, error=str(e)[:120]); time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f'part failed: {url}')
        rows += pr
        log(chunk=i, part=n + 1, of=len(parts), kept=len(rows), seconds=round(time.time() - t0))
    tmp = dest.with_name('.tmp-' + dest.name)
    pd.DataFrame(rows).to_parquet(tmp, index=False); tmp.replace(dest)
    log(chunk=i, finished=True, kept=len(rows))


def cmd_merge():
    fs = sorted(D.glob('ind-*.parquet'))
    df = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).drop_duplicates('w')
    df.to_parquet(D / 'industry_all.parquet', index=False)
    df['big_any'] = df['big'].map(lambda s: len(json.loads(s)) > 0)
    log(chunks=len(fs), works=len(df))
    print(df.groupby('year').agg(n=('w', 'size'), big=('big_any', 'sum'), lead=('first_or_last_company', 'sum')).to_string())


if __name__ == '__main__':
    if sys.argv[1] == 'chunk':
        cmd_chunk(int(sys.argv[2]))
    else:
        cmd_merge()
