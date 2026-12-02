"""X3 (b) wording control: the industry sample rewritten with the all-AI corpus's own prompt, model and decoding (allai/rewrite.py: Qwen2.5-7B-Instruct,
'polish', greedy, same cleaning and acceptance), so industry papers live in the same all-AI wording space as the labs' rewritten abstracts.

  target_rewrite.py sample [--per-year N]    merged industry works -> OUT/target/industry_sample.parquet (N per year, deterministic hash order)
  target_rewrite.py run --shard i --of n [--budget S]   resumable -> OUT/target/industry_rw_<i>of<n>.sqlite;   merge -> industry_rw.sqlite
"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'allai'))
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402
import rewrite as RW  # noqa: E402

T = LR.OUT / 'target'
CHUNK = 2000
SEED = 20261201


def h(*xs):
    return int(hashlib.sha1('|'.join(map(str, xs)).encode()).hexdigest()[:10], 16)


def sample(per_year):
    df = pd.read_parquet(T / 'industry' / 'industry_all.parquet')
    df['o'] = [h(SEED, w) for w in df.w]
    s = df.sort_values('o').groupby('year').head(per_year).sort_values('w').reset_index(drop=True)
    s.drop(columns='o').to_parquet(T / 'industry_sample.parquet', index=False)
    print(s.groupby('year').size().to_dict(), len(s))


def shard_db(i, of):
    db = sqlite3.connect(T / f'industry_rw_{i}of{of}.sqlite', timeout=600)
    db.execute('create table if not exists rw (w text primary key, text text, ok int, why text, src_words int, words int, finish text)')
    return db


def run(shard, of, budget):
    t0 = time.time()
    s = pd.read_parquet(T / 'industry_sample.parquet')
    db = shard_db(shard, of)
    done = {r[0] for r in db.execute('select w from rw')}
    todo = [(str(w), t, a) for w, t, a in zip(s.w, s.title, s.abstract) if h('sh', w) % of == shard and str(w) not in done]
    print(json.dumps(dict(shard=shard, todo=len(todo), done=len(done))), flush=True)
    if not todo:
        return
    os.environ.setdefault('VLLM_USE_V1', '0')
    from vllm import LLM, SamplingParams
    llm = LLM(RW.snapshot_dir(), tensor_parallel_size=1, max_model_len=4096, gpu_memory_utilization=0.9, seed=RW.SEED, disable_custom_all_reduce=True)
    tok = llm.get_tokenizer()
    last = None
    for c0 in range(0, len(todo), CHUNK):
        el = time.time() - t0
        if last and el + last * 1.25 > budget:
            print(json.dumps(dict(stopped_for_budget=True, remaining=len(todo) - c0)), flush=True); break
        t1 = time.time()
        chunk = todo[c0:c0 + CHUNK]
        prompts, idx, rows = [], [], []
        for i, (w, title, ab) in enumerate(chunk):
            nt = len(tok(ab)['input_ids'])
            if nt > RW.MAX_SRC_TOKENS:
                rows.append((w, '', 0, 'source_too_long', len(ab.split()), 0, '')); continue
            chat = tok.apply_chat_template([{'role': 'system', 'content': RW.SYSTEM}, {'role': 'user', 'content': RW.build_prompt(title, ab, 'polish')}],
                                           tokenize=False, add_generation_prompt=True)
            prompts.append((chat, min(1500, int(1.5 * nt) + 100))); idx.append(i)
        sps = [SamplingParams(temperature=0.0, top_p=1.0, max_tokens=m, seed=RW.SEED) for _, m in prompts]
        outs = llm.generate([c for c, _ in prompts], sps, use_tqdm=False)
        for i, o in zip(idx, outs):
            w, title, ab = chunk[i]
            raw, fin = o.outputs[0].text, o.outputs[0].finish_reason
            text, okc = RW.clean_text(raw)
            ok, why = RW.accept(text, len(ab.split()), fin, okc)
            rows.append((w, text, ok, why, len(ab.split()), len(text.split()), fin))
        db.executemany('insert or replace into rw values (?,?,?,?,?,?,?)', rows)
        db.commit()
        last = time.time() - t1
        print(json.dumps(dict(chunk=c0 // CHUNK, rows=len(rows), seconds=round(last), elapsed=round(time.time() - t0))), flush=True)


def merge():
    out = sqlite3.connect(T / 'industry_rw.sqlite')
    out.execute('drop table if exists rw')
    out.execute('create table rw (w text primary key, text text, ok int, why text, src_words int, words int, finish text)')
    for f in sorted(T.glob('industry_rw_*of*.sqlite')):
        s = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        out.executemany('insert or replace into rw values (?,?,?,?,?,?,?)', s.execute('select * from rw'))
    out.commit()
    print(out.execute('select count(*), sum(ok) from rw').fetchone(), dict(out.execute('select why, count(*) from rw where ok=0 group by why')))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['sample', 'run', 'merge'])
    ap.add_argument('--per-year', type=int, default=6000)
    ap.add_argument('--shard', type=int, default=0); ap.add_argument('--of', type=int, default=1)
    ap.add_argument('--budget', type=int, default=3000)
    a = ap.parse_args()
    {'sample': lambda: sample(a.per_year), 'run': lambda: run(a.shard, a.of, a.budget), 'merge': merge}[a.cmd]()
