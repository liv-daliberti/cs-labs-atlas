"""X3 (d): LLM-proposed papers, open model only (Qwen2.5-14B-Instruct, vLLM, local).

  target_propose.py labs                       lab table (labs with >= MIN papers in 2020-22 and in 2025) -> OUT/target/proposal_inputs.json
  target_propose.py run --mode cond|generic [--pilot N] [--budget S]   resumable; rows committed per lab/topic key -> OUT/target/proposals.sqlite
cond     the lab's 2020-2022 abstracts (up to 15, deterministic sample, original wording) -> 10 plausible next papers (title + abstract)
generic  only the lab's dominant OpenAlex subfield and topic -> 10 papers; one call per distinct (subfield, topic), shared by the labs with it
"""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'embeddings'))
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

T = LR.OUT / 'target'
GEN = 'Qwen/Qwen2.5-14B-Instruct'
SEED = 20261201
MIN_N, N_ABS, N_PROP = 8, 15, 10
SPACE = 'abs_specter2_proximity'
COND = ('Below are abstracts of papers that one academic research group published between 2020 and 2022.\n\n{abstracts}\n\n'
        'Based on the direction of this group, propose {n} different, plausible papers that the group could publish next. For each, write a title and an '
        'abstract of about 150 words. Use exactly this format and nothing else:\n\n### Paper 1\nTitle: ...\nAbstract: ...\n\n### Paper 2\nTitle: ...\nAbstract: ...')
GEN_P = ('An academic research group works in the area of "{subfield}", with a focus on "{topic}". Propose {n} different, plausible research papers that '
         'such a group could publish. For each, write a title and an abstract of about 150 words. Use exactly this format and nothing else:\n\n'
         '### Paper 1\nTitle: ...\nAbstract: ...\n\n### Paper 2\nTitle: ...\nAbstract: ...')
SYSTEM = 'You are an experienced computer science researcher.'


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def h(*xs):
    return int(hashlib.sha1('|'.join(map(str, xs)).encode()).hexdigest()[:8], 16)


def cmd_labs():
    import sqlite3 as S
    import ecommon as C
    m = pd.read_parquet(LR.OUT / f'measures_{SPACE}.parquet', columns=['lab', 'k', 'paper_id', 'year'])
    meta = pd.read_parquet(LR.OUT / 'appendix' / 'meta40.parquet', columns=['k', 'subfield', 'topic'])
    n25 = m[m.year == 2025].groupby('lab').size(); n22 = m[m.year.between(2020, 2022)].groupby('lab').size()
    labs = sorted(set(n25[n25 >= MIN_N].index) & set(n22[n22 >= MIN_N].index))
    tx = S.connect(f'file:{C.TEXTS_DB}?mode=ro', uri=True)
    ab = {p: (t, a) for p, t, a in tx.execute('select paper_id, title, abstract from abstracts')}
    mm = m[m.lab.isin(labs)].merge(meta, on='k', how='left')
    out = {}
    for lab, g in mm.groupby('lab'):
        g22 = g[g.year.between(2020, 2022) & g.paper_id.isin(ab)].drop_duplicates('paper_id')
        pick = sorted(g22.paper_id, key=lambda p: h(SEED, lab, p))[:N_ABS]
        sub = g['subfield'].dropna(); top = g['topic'].dropna()
        out[lab] = dict(abstracts=[dict(title=ab[p][0], abstract=ab[p][1]) for p in pick], subfield=sub.mode().iloc[0] if len(sub) else None,
                        topic=top.mode().iloc[0] if len(top) else None, n_2020_22=int(len(g22)))
    (T / 'proposal_inputs.json').write_text(json.dumps(out))
    log(labs=len(out), with_subfield=sum(1 for v in out.values() if v['subfield']), distinct_generic=len({(v['subfield'], v['topic']) for v in out.values()}))


def snapshot_dir():
    import glob
    hub = str(__import__('ecommon').P.HF_HOME / 'hub')
    snap = sorted(glob.glob(f"{hub}/models--{GEN.replace('/', '--')}/snapshots/*/config.json"))
    return str(Path(snap[0]).parent)


PAPER_RX = re.compile(r'###\s*Paper\s*(\d+)\s*\n\s*Title:\s*(.+?)\s*\n\s*Abstract:\s*(.+?)(?=\n\s*###\s*Paper|\Z)', re.S | re.I)


def parse(raw):
    return [(int(i), t.strip().strip('*"'), re.sub(r'\s+', ' ', a).strip()) for i, t, a in PAPER_RX.findall(raw)]


def run(mode, pilot, budget, shard=0, of=1):
    t0 = time.time()
    inputs = json.loads((T / 'proposal_inputs.json').read_text())
    keys = {}
    for lab, v in inputs.items():
        if mode == 'cond':
            if len(v['abstracts']) >= 5:
                keys[lab] = lab
        elif v['subfield'] and v['topic']:
            keys.setdefault(f"{v['subfield']} || {v['topic']}", lab)
    order = [k for k in sorted(keys, key=lambda k: h(SEED, k)) if h('shard', k) % of == shard]
    if pilot:
        order = order[:pilot]
    db = sqlite3.connect(T / ('proposals_pilot.sqlite' if pilot else f'proposals_{mode}_{shard}of{of}.sqlite'), timeout=600)
    db.execute('create table if not exists calls (mode text, key text, attempt int, raw text, n_parsed int, finish text, primary key (mode, key))')
    db.execute('create table if not exists props (mode text, key text, idx int, title text, abstract text, primary key (mode, key, idx))')
    db.execute('create table if not exists meta (key text primary key, value text)')
    # a call that parsed fewer than 6 papers gets one more attempt (another seed); the better of the two is kept
    prev = {r[0]: (r[1], r[2]) for r in db.execute('select key, attempt, n_parsed from calls where mode=?', (mode,))}
    todo = [k for k in order if k not in prev or (prev[k][1] < 6 and prev[k][0] < 2)]
    log(mode=mode, keys=len(order), todo=len(todo))
    if not todo:
        return
    os.environ.setdefault('VLLM_USE_V1', '0')
    from vllm import LLM, SamplingParams
    import vllm
    path = snapshot_dir()
    llm = LLM(path, tensor_parallel_size=1, dtype='bfloat16', max_model_len=10240, gpu_memory_utilization=0.92, seed=SEED, enable_prefix_caching=True,
              max_num_seqs=48, disable_custom_all_reduce=True, cpu_offload_gb=float(os.environ.get('PROP_CPU_OFFLOAD_GB', 0)))
    tok = llm.get_tokenizer()
    db.executemany('insert or replace into meta values (?,?)', [('model', GEN), ('revision', Path(path).name), ('vllm', vllm.__version__), ('mode', mode),
                   ('cond_prompt', COND), ('generic_prompt', GEN_P), ('system', SYSTEM), ('temperature', '0.7'), ('top_p', '0.95'), ('seed', str(SEED))])
    CH = 48
    for c0 in range(0, len(todo), CH):
        if time.time() - t0 > budget:
            log(stopped_for_budget=True, remaining=len(todo) - c0); break
        ks = todo[c0:c0 + CH]
        prompts = []
        for k in ks:
            v = inputs[keys[k]]
            if mode == 'cond':
                ab = '\n\n'.join(f"{i + 1}. {a['title']}\n{a['abstract']}" for i, a in enumerate(v['abstracts']))
                u = COND.format(abstracts=ab, n=N_PROP)
            else:
                u = GEN_P.format(subfield=v['subfield'], topic=v['topic'], n=N_PROP)
            prompts.append(tok.apply_chat_template([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': u}], tokenize=False, add_generation_prompt=True))
        sp = [SamplingParams(temperature=0.7, top_p=0.95, max_tokens=3600, seed=SEED + h(k) % 1000 + 7919 * prev.get(k, (0, 0))[0]) for k in ks]
        outs = llm.generate(prompts, sp, use_tqdm=False)
        for k, o in zip(ks, outs):
            raw, fin = o.outputs[0].text, o.outputs[0].finish_reason
            ps = parse(raw)
            att = prev.get(k, (0, 0))[0] + 1
            if k in prev and len(ps) <= prev[k][1]:
                db.execute('update calls set attempt=? where mode=? and key=?', (att, mode, k)); continue
            db.execute('insert or replace into calls values (?,?,?,?,?,?)', (mode, k, att, raw, len(ps), fin))
            db.execute('delete from props where mode=? and key=?', (mode, k))
            db.executemany('insert or replace into props values (?,?,?,?,?)', [(mode, k, i, t, a) for i, t, a in ps])
        db.commit()
        log(chunk=c0 // CH, done=c0 + len(ks), of=len(todo), elapsed=round(time.time() - t0))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['labs', 'run'])
    ap.add_argument('--mode', default='cond', choices=['cond', 'generic'])
    ap.add_argument('--pilot', type=int, default=0)
    ap.add_argument('--budget', type=int, default=3000)
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--of', type=int, default=1)
    a = ap.parse_args()
    cmd_labs() if a.cmd == 'labs' else run(a.mode, a.pilot, a.budget, a.shard, a.of)
