"""C1: paper features as a similarity space (owner 2026-11-30: "benchmarks, type of data, claim framed around a user study / observational study ...
a list of features that distinguish similar questions / methods"). A local open model reads each paper and fills a fixed schema; the features
then become one more space for E1/E2 (cosine), next to the text, rewritten-text and citation spaces. Paper text never leaves the cluster.

Input per paper (40-school text store, CS_ATLAS_EMBEDDINGS): title, abstract, the first OPEN_WORDS words of the main body, and up to EVAL_WORDS
words of paragraphs that talk about evaluation (experiment, evaluat, dataset, benchmark, participant, user study, survey, theorem, proof, simulat).
Model: Qwen2.5-7B-Instruct (the rewrite model), vLLM, greedy, seed 20261130, JSON constrained to SCHEMA when vLLM supports guided decoding.
  features.py pilot                         a 200-paper stratified sample -> OUT/features/pilot.sqlite (then read and check it)
  features.py run --shard I --of N          -> OUT/features/shards/feat-I-of-N.sqlite  (resumable; stops after --budget seconds)
  features.py merge | status
Rows: feats(paper_id PK, year, json, ok, why).
"""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'embeddings'))
sys.path.insert(0, str(HERE.parent / 'allai'))
import ecommon as C  # noqa: E402

OUT = Path(C.P.HOMOGENIZATION_STUDY) / 'work' / 'ai40-20261130' / 'labrel' / 'features'
SEED, OPEN_WORDS, EVAL_WORDS, MAX_PROMPT_TOKENS, CHUNK = 20261130, 500, 900, 3300, 256
EVAL_RX = re.compile(r'\b(experiment|evaluat|dataset|benchmark|participant|user stud|interview|survey|theorem|proof|we prove|simulat|baseline|accuracy|measure)', re.I)
CLAIMS = ['new system or artifact', 'new algorithm or method', 'theory or proof', 'benchmark evaluation of methods', 'controlled experiment',
          'user study with people', 'observational or measurement study', 'simulation study', 'new dataset or benchmark', 'survey or review', 'position or vision']
DATA = ['text', 'images', 'video', 'audio or speech', 'source code', 'graphs or networks', 'tabular', 'time series', 'robot or sensor data',
        'biological or medical', 'human behaviour or interaction logs', 'mathematical objects', 'synthetic', 'none']
SCHEMA = {'type': 'object', 'properties': {
    'claim_types': {'type': 'array', 'items': {'type': 'string', 'enum': CLAIMS}, 'minItems': 1, 'maxItems': 3},
    'data_types': {'type': 'array', 'items': {'type': 'string', 'enum': DATA}, 'minItems': 1, 'maxItems': 4},
    'benchmarks_datasets': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 10},
    'methods_models': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 10},
    'task': {'type': 'string'},
    'keywords': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 8}},
    'required': ['claim_types', 'data_types', 'benchmarks_datasets', 'methods_models', 'task', 'keywords']}
# The constraint vLLM enforces: the same fields without enums or item counts, which xgrammar compiles fast (with enums vLLM fell back to outlines
# and the 2026-11-30 pilot made no progress in 50 minutes). Allowed claim / data values are enforced after decoding by normalise().
SCHEMA_FAST = {'type': 'object', 'properties': {k: ({'type': 'string'} if k == 'task' else {'type': 'array', 'items': {'type': 'string'}}) for k in SCHEMA['properties']},
               'required': SCHEMA['required']}


def normalise(j):
    """Keep only allowed claim / data values (case-insensitive, prefix match), cap list lengths as SCHEMA says; True when the record is usable."""
    def pick(vals, allowed, cap):
        out = []
        for v in vals or []:
            v = str(v).strip().lower()
            hit = next((a for a in allowed if a == v or a.startswith(v) or v.startswith(a)), None)
            if hit and hit not in out:
                out.append(hit)
        return out[:cap]
    j['claim_types'] = pick(j.get('claim_types'), CLAIMS, 3)
    j['data_types'] = pick(j.get('data_types'), DATA, 4)
    GENERIC = re.compile(r'^(the )?((real[- ]world|public|benchmark|standard|synthetic|several|various|multiple|our|own|custom|\w+) )?(data ?sets?|data|benchmarks?|corpus|corpora)$', re.I)
    for k, cap in (('benchmarks_datasets', 10), ('methods_models', 10), ('keywords', 8)):
        j[k] = [str(x).strip() for x in (j.get(k) or []) if str(x).strip() and not (k == 'benchmarks_datasets' and GENERIC.match(str(x).strip()))][:cap]
    j['task'] = str(j.get('task') or '').strip()
    return bool(j['claim_types']) and bool(j['data_types'])


SYSTEM = 'You extract structured facts from research papers. Use only what the text states. Never invent names.'
PROMPT = '''Read this computer science paper excerpt and fill the JSON fields.
- claim_types: what the paper contributes and how it supports it (1-3), from: {claims}
  Definitions: "new algorithm or method" = a new model, algorithm, technique or training procedure; "new system or artifact" = software, hardware,
  a tool or a platform that was built (not just a model); "theory or proof" = theorems, bounds or formal analysis; "simulation study" = results
  from numerical simulation or physics-based computation (e.g. DFT, finite elements); "benchmark evaluation of methods" = comparing existing
  methods; "controlled experiment" = an experiment with manipulated conditions on non-human systems; "user study with people" = participants,
  interviews or surveys of people; "observational or measurement study" = measuring existing systems, people or data without intervention.
- data_types: the kinds of data the work uses or produces (1-4), from: {data}. Use "none" only for purely theoretical work with no data at all.
- benchmarks_datasets: named benchmarks or datasets, exactly as named (e.g. "ImageNet", "CoNLL-2003"); never generic descriptions such as
  "text datasets" or "real-world data". Empty list if none is named.
- methods_models: named methods, models, algorithms or tools the paper builds on or compares against, exactly as named (at most 10)
- task: the problem studied, in at most 8 words
- keywords: up to 8 short topic keywords

Title: {title}

Abstract: {abstract}

Opening of the paper: {opening}

Evaluation passages: {evaluation}

Answer with the JSON object only.'''


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw), default=str), flush=True)


def excerpt(body):
    paras = [p.strip() for p in re.split(r'\n\s*\n', body or '') if len(p.split()) > 15]
    opening = ' '.join(' '.join(paras).split()[:OPEN_WORDS])
    ev, n = [], 0
    for p in paras[3:]:
        if EVAL_RX.search(p):
            w = p.split()
            ev.append(' '.join(w[:250])); n += min(len(w), 250)
            if n >= EVAL_WORDS:
                break
    return opening, ' '.join(ev)


def papers(ids=None, keep=None):
    """[(paper_id, year, title, abstract, body)] for papers with a usable full text (the 40-school text store)."""
    tx = sqlite3.connect(f'file:{C.TEXTS_DB}?mode=ro', uri=True, timeout=600)
    ab = {p: (t or '', a or '') for p, t, a in tx.execute('select paper_id, title, abstract from abstracts')}
    uni = sqlite3.connect(f'file:{C.UNIVERSE_DB}?mode=ro', uri=True)
    yr = dict(uni.execute('select paper_id, year from papers')); uni.close()
    q = 'select paper_id, body from fulltext where usable = 1'
    out = []
    for p, body in tx.execute(q):
        if (ids is not None and p not in ids) or (keep is not None and not keep(p)):
            continue
        y = yr.get(p)
        if not y or not 2016 <= y <= 2025:
            continue
        t, a = ab.get(p, ('', ''))
        out.append((p, y, t, a, zlib.decompress(body).decode('utf-8', 'ignore') if body else ''))
    tx.close()
    return out


def pilot_ids(n=200):
    uni = sqlite3.connect(f'file:{C.UNIVERSE_DB}?mode=ro', uri=True)
    rows = list(uni.execute('select paper_id, year, home_school from papers where year between 2016 and 2025')); uni.close()
    tx = sqlite3.connect(f'file:{C.TEXTS_DB}?mode=ro', uri=True)
    have = {r[0] for r in tx.execute('select paper_id from fulltext where usable = 1')}; tx.close()
    rows = [r for r in rows if r[0] in have]
    rows.sort(key=lambda r: hashlib.sha1(f'{SEED}|{r[0]}'.encode()).hexdigest())
    pre = [r[0] for r in rows if r[1] <= 2022][:n // 2]; post = [r[0] for r in rows if r[1] >= 2023][:n - n // 2]
    return set(pre + post)


def shard_of(p, n):
    return int(hashlib.sha1(p.encode()).hexdigest()[:8], 16) % n


def open_db(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=600)
    db.execute('create table if not exists feats (paper_id text primary key, year int, json text, ok int, why text)')
    db.execute('create table if not exists meta (key text primary key, value text)')
    return db


def extract(rows, db, budget):
    os.environ.setdefault('VLLM_USE_V1', '0')
    import rewrite as RW
    from vllm import LLM, SamplingParams
    t0 = time.time()
    llm = LLM(RW.snapshot_dir(), tensor_parallel_size=1, max_model_len=4096, gpu_memory_utilization=0.9, seed=SEED, disable_custom_all_reduce=True)
    tok = llm.get_tokenizer()
    try:
        from vllm.sampling_params import GuidedDecodingParams
        guided = GuidedDecodingParams(json=SCHEMA_FAST, backend='xgrammar')
    except Exception:  # noqa: BLE001  older vLLM: free JSON, validated below
        guided = None
    sp = SamplingParams(temperature=0.0, max_tokens=500, seed=SEED, **({'guided_decoding': guided} if guided else {}))
    db.executemany('insert or replace into meta values (?,?)', [('model', RW.GEN), ('revision', Path(RW.snapshot_dir()).name), ('guided', str(bool(guided))),
                                                                ('prompt', PROMPT), ('system', SYSTEM), ('schema', json.dumps(SCHEMA)), ('started', C.now())])
    db.commit()
    done = {r[0] for r in db.execute('select paper_id from feats')}
    rows = [r for r in rows if r[0] not in done]
    log(todo=len(rows), already=len(done), guided=bool(guided))
    for c0 in range(0, len(rows), CHUNK):
        if time.time() - t0 > budget:
            log(stopped_for_budget=True, remaining=len(rows) - c0); break
        chunk = rows[c0:c0 + CHUNK]
        prompts = []
        for p, y, t, a, body in chunk:
            op, ev = excerpt(body)
            text = PROMPT.format(claims='; '.join(CLAIMS), data='; '.join(DATA), title=t, abstract=a, opening=op, evaluation=ev or '(none found)')
            ids = tok(text)['input_ids']
            if len(ids) > MAX_PROMPT_TOKENS:
                text = tok.decode(ids[:MAX_PROMPT_TOKENS]) + '\n\nAnswer with the JSON object only.'
            prompts.append(tok.apply_chat_template([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': text}], tokenize=False, add_generation_prompt=True))
        outs = llm.generate(prompts, sp, use_tqdm=False)
        recs = []
        for (p, y, *_), o in zip(chunk, outs):
            raw = o.outputs[0].text
            try:
                j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
                ok = all(k in j for k in SCHEMA['required']) and normalise(j)
                recs.append((p, y, json.dumps(j), int(ok), '' if ok else 'missing_or_invalid_fields'))
            except Exception:  # noqa: BLE001
                recs.append((p, y, raw[:2000], 0, 'not_json'))
        db.executemany('insert or replace into feats values (?,?,?,?,?)', recs); db.commit()
        log(done=c0 + len(chunk), of=len(rows), ok=sum(r[3] for r in recs), seconds=round(time.time() - t0))


def cmd_pilot(a):
    ids = pilot_ids()
    extract(papers(ids), open_db(OUT / f'pilot{a.tag}.sqlite'), a.budget)


def cmd_run(a):
    rows = papers(keep=lambda p: shard_of(p, a.of) == a.shard)
    extract(rows, open_db(OUT / 'shards' / f'feat-{a.shard}-of-{a.of}.sqlite'), a.budget)


def cmd_merge(a):
    out = open_db(OUT / 'features.sqlite')
    for f in sorted((OUT / 'shards').glob('feat-*.sqlite')):
        s = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        out.executemany('insert or replace into feats values (?,?,?,?,?)', s.execute('select * from feats')); s.close()
    out.commit()
    log(merged=out.execute('select count(*), sum(ok) from feats').fetchone())


def norm_name(x):
    """Comparable entity name: lower case, punctuation and spaces folded, a trailing version / size dropped ("ResNet-50" -> "resnet",
    "CoNLL 2003" -> "conll2003" stays one token since digits inside a name are kept unless they follow a separator at the end)."""
    x = re.sub(r'\(.*?\)', ' ', str(x).lower())
    x = re.sub(r'[^a-z0-9+#.]+', ' ', x).strip()
    x = re.sub(r'[\s\-]+v?\d+(\.\d+)*[kmb]?$', '', x)
    x = re.sub(r'\s+', '', x)
    return re.sub(r'^([a-z+#.]{3,}?)\.?\d+(\.\d+)*[kmb]?$', r'\1', x)   # family level: conll2003 -> conll, gpt4 -> gpt; t5 keeps its digit


def cmd_space(a):
    """The paper-features space: a bag of bench:/method:/task:/kw: tokens per paper (claim and data types left out: the 7B model's labels
    were unreliable in the pilots), TF-IDF, SVD to 256 -> labrel OUT/features.npz (keys = paper ids). Tokens used by fewer than 2 papers drop."""
    import numpy as np
    import scipy.sparse as sp
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfTransformer
    db = sqlite3.connect(f'file:{OUT / "features.sqlite"}?mode=ro', uri=True)
    rows = [(p, json.loads(j)) for p, j in db.execute('select paper_id, json from feats where ok = 1')]
    docs = []
    for p, j in rows:
        t = {'bench:' + norm_name(x) for x in j.get('benchmarks_datasets', []) if norm_name(x)}
        t |= {'method:' + norm_name(x) for x in j.get('methods_models', []) if norm_name(x)}
        t |= {'kw:' + norm_name(x) for x in j.get('keywords', []) if norm_name(x)}
        t |= {'task:' + w for w in re.findall(r'[a-z]{4,}', (j.get('task') or '').lower())}
        docs.append(t)
    vocab = {}
    for t in docs:
        for x in t:
            vocab[x] = vocab.get(x, 0) + 1
    keep = {x: i for i, x in enumerate(sorted(k for k, v in vocab.items() if v >= 2))}
    r, c = [], []
    for i, t in enumerate(docs):
        for x in t:
            if x in keep:
                r.append(i); c.append(keep[x])
    M = sp.csr_matrix((np.ones(len(r), np.float32), (r, c)), shape=(len(docs), len(keep)))
    ok = np.asarray(M.sum(1)).ravel() >= 2
    T = TfidfTransformer(sublinear_tf=True).fit_transform(M[ok])
    X = TruncatedSVD(256, random_state=SEED).fit_transform(T).astype(np.float32)
    lr = OUT.parent
    np.savez(lr / 'features.npz', keys=np.array([p for (p, _), k in zip(rows, ok) if k]), X=X)
    kinds = {}
    for x in keep:
        kinds[x.split(':')[0]] = kinds.get(x.split(':')[0], 0) + 1
    log(papers=int(ok.sum()), of=len(rows), tokens=len(keep), by_kind=kinds)


def cmd_status(a):
    n = ok = 0
    for f in sorted((OUT / 'shards').glob('feat-*.sqlite')):
        s = sqlite3.connect(f'file:{f}?mode=ro', uri=True); x = s.execute('select count(*), sum(ok) from feats').fetchone(); s.close()
        n += x[0]; ok += x[1] or 0
    log(rows=n, ok=ok)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['pilot', 'run', 'merge', 'status', 'space'])
    ap.add_argument('--shard', type=int, default=int(os.environ.get('SLURM_ARRAY_TASK_ID', 0)))
    ap.add_argument('--of', type=int, default=8)
    ap.add_argument('--budget', type=int, default=3000)
    ap.add_argument('--tag', default='')
    a = ap.parse_args()
    globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    main()
