"""Uniform-style ~1,000-word summaries of every locally held paper (owner 2026-11-23).

Owner: "For every paper that we have locally for our homogenizing science work, I want to re-write every paper to be a 1000 word summary
of the paper (all in the same style of writing, capturing all the main contributions) ... careful / solid / clear summary of the paper."
Model choice (owner, same day): "a 14B model (for now)".

Source  the entropy-32 build (studies/homogenization/work/entropy32-<id>): papers.parquet (every 2016-2025 lab paper of the 32 schools, one
        row per work, its stored copy) and sections/sections-<i>.sqlite (main body = Introduction up to the references, appendix excluded,
        the v3 splitter). A paper is summarized when its main body has >= 1,000 words (v3's `usable` rule); the rest get a row with why.
Model   Qwen/Qwen2.5-14B-Instruct, bf16, vLLM, one GPU (TP=1), max_model_len 32,768, greedy (temperature 0) with repetition_penalty 1.05
        (Qwen's own generation_config value), seed 20261123. One fixed system prompt and one fixed instruction (STYLE) for every paper.
Long    a main body over DIRECT_MAX tokens is cut at paragraph boundaries into parts of <= PART_TOKENS; each part gets faithful notes
        (NOTES prompt), and the summary is written from the notes with the same STYLE requirements (mode = 'notes').
Accept  ok = 1 when generation stopped on its own, the cleaned text has MIN_WORDS..MAX_WORDS words, is not a refusal, has no markdown
        residue and no runaway repetition. A failed paper is retried once with Qwen's sampling defaults (temperature 0.7, top_p 0.8,
        seed fixed); the row keeps the attempt and the first failure. Rows that stay ok = 0 keep their reason (why), so nothing is hidden.
Output  WORK = studies/homogenization/work/summaries14b-<id>/
        shards/sum-<i>.sqlite   (one writer per file; i = the entropy-32 shard)   s(k PK, ...), notes(k, part, text), meta
        summaries.sqlite        merged (stage merge)
usage   summarize.py run --shard I [--limit N] [--ids FILE] [--budget S] [--tag pilot]
        summarize.py pilot-ids [--n 120]          stratified pilot list -> WORK/pilot_ids.json
        summarize.py merge | status
"""
import argparse
import hashlib
import grounding as G
import json
import os
import re
import sqlite3
import sys
import time
import zlib
from pathlib import Path

ROOT = Path(os.environ.get('CS_ATLAS_ROOT', '/n/fs/resemble/homogenizing-science'))
E32 = ROOT / 'studies/homogenization/work' / f"entropy32-{os.environ.get('E32_ID', '20261123')}"
RUN_ID = os.environ.get('SUM_ID', '20261123')
WORK = ROOT / 'studies/homogenization/work' / f'summaries14b-{RUN_ID}'
HF_HUB = Path(os.environ.get('HF_HOME', ROOT / 'env/hf-cache')) / 'hub'

GEN = os.environ.get('SUM_MODEL', 'Qwen/Qwen2.5-14B-Instruct')   # or Qwen/Qwen2.5-14B-Instruct-AWQ (the official int4 build of the same model)
TP = int(os.environ.get('SUM_TP', 1))                                # 2 = one model over two cards (A6000 pair: ~4x the KV room)
KV_DTYPE = os.environ.get('SUM_KV', 'auto')                       # 'fp8' halves the KV cache (A6000: ~7 -> ~14 papers in flight)
SEED = 20261123
MAX_MODEL_LEN = 32768
SUM_MAX_TOKENS = 2300        # ~1,700 words: room above the 1,200-word ceiling so a stop is the model's, not the cap's
NOTE_MAX_TOKENS = 1200
DIRECT_MAX = 28500           # main-body tokens; 28,500 + ~700 instruction + 2,300 output < 32,768 (a length revision adds the draft: see REVISE)
PART_TOKENS = 12000
MIN_MAIN_WORDS = 1000
MIN_WORDS, MAX_WORDS = 400, 1300   # v4: shorter when the paper has less to say (owner); 1,300 ceiling (pilot 4)
LONG_PAPER_WORDS, LONG_MIN = 5000, 800   # a paper of >= 5,000 main-body words whose draft is < 800 words gets one length revision
CHUNK = int(os.environ.get('SUM_CHUNK', 192))   # papers per generate() call and per commit

SYSTEM = 'You are a careful scientific editor. You write accurate, clear and neutral summaries of research papers.'

# Pilot 1 (2026-11-23, 60 papers): "about 1,000 words" gave a median of ~620 words. Pilot 2 (7 x ~150 words) gave a median of ~860: the
# model writes ~125 words per "150-word" paragraph, so v3 asks for eight. Pilot 2 also repeated paragraph 3 in paragraph 4, echoed the
# prompt ("stated one by one... Firstly"), let LaTeX through and (AWQ) misread a flattened results table: v3 addresses each.
# Pilot 3 (v3, "eight paragraphs of about 150 words"): first drafts ~800 words, 70% needed the revision turn -> "at least 140 words" each.
# v4 (owner 2026-11-23: fabrications < 1% of summaries; "shorter when needed"): Gemma audit + hand check of pilot 4 found the remaining
# fabrications were mostly template filler (a "further findings" / "limitations" paragraph for demos, editorials and short papers that
# have none; "the authors acknowledge several limitations") and evaluative embellishment. So the length is a ceiling, not a quota.
STYLE = """Write a summary of this paper in clear, continuous prose. For a full research paper, aim for about 1,000 words in six to eight paragraphs. If the paper is short or offers less to say (for example a demo, an editorial, a position paper or an extended abstract), write a shorter summary, as short as 400 words. Never add anything to reach a length.

Cover, in this order, each of the following that the paper actually contains:
1. The problem the paper addresses and why the paper says it matters.
2. What the paper contributes.
3. The approach: its key ideas and how it works.
4. Further technical detail: important design choices, assumptions, components or theoretical results.
5. How the paper tests its claims: the experiments, data, baselines and metrics, or the proofs, analyses or studies it uses.
6. The main results.
7. Further findings that the paper reports, such as ablations or secondary analyses (only if it reports them).
8. Limitations, open questions or implications that the authors themselves state (only if they state them).

Requirements:
- Be faithful. Every sentence must state something the paper itself says. Do not add outside knowledge, speculation or your own evaluation. Do not describe applications, significance, impact, limitations or future work unless the paper states them.
- Be specific. Never write generic sentences such as "the authors acknowledge several limitations" or "the paper explores further findings": state the specific content, or leave the point out.
- Numbers must come from the text above, exactly as written there. Many papers give their results only in figures, whose values are not in this text: then describe those results in words and give no numbers for them. Never estimate, round or make up a number. Tables in the text have lost their layout, so report a number only when you are sure which method, dataset, setting and metric it belongs to.
- Each paragraph adds new content; never restate what an earlier paragraph said.
- Write for a reader with a general computer science background. Briefly define specialized terms the first time they appear, and keep the paper's own names for its methods, models, datasets and metrics. Describe mathematical results in words, using only simple inline notation when it is needed.
- Refer to the work as "the paper" or "the authors", in the present tense. Do not name the authors or their institutions, and do not cite other works by reference number.
- Use no headings, paragraph labels, bullet points, numbered lists, enumerations such as "firstly" and "secondly", tables, LaTeX or markdown. Do not end with a generic concluding sentence.
- Return only the summary, beginning directly with its first sentence."""

REVISE = {'too_short': ('Your summary has {n} words. This paper is long enough for about 1,000 words. Rewrite it in full, adding more of the '
                        'specific content the paper states (details of the method, the setup of the evidence, the results), without repeating '
                        'anything and without adding anything the paper does not say. Keep every requirement above. Return only the summary.'),
          'unsupported_number': ('These numbers in your summary do not appear in the paper\'s text: {nums}. Rewrite the summary in full: '
                                 'replace each with the exact number the text gives for that same result, or, if the text gives none, describe '
                                 'the result in words without a number. Keep about 1,000 words and every requirement above. Return only the summary.'),
          'too_long': ('Your summary has {n} words; it must be at most about 1,100 words. Rewrite it in full at about 1,000 words, keeping the '
                       'most important content and every requirement above. Return only the summary.')}

DIRECT = 'Below is the main text of a research paper titled "{title}" ({year}).\n\n<paper>\n{text}\n</paper>\n\n' + STYLE

FROM_NOTES = ('Below are detailed notes on consecutive parts of the main text of a research paper titled "{title}" ({year}). The paper was too '
              'long to show in full, so the notes stand in for it; treat them as the paper.\n\n<notes>\n{text}\n</notes>\n\n' + STYLE)

NOTES = """Below is part {i} of {n} of the main text of a research paper titled "{title}" ({year}).

<part>
{text}
</part>

Write detailed, faithful notes on this part, about 400 to 600 words. Record what it says about the problem and motivation, the method and its key ideas, theoretical results, the experimental setup (datasets, baselines, metrics), the results with their important numbers, and any limitations. State only what this part says. Write plain prose paragraphs with no headings, lists or markdown. Return only the notes."""

# retry: a too-short/too-long draft is sent back for one length revision (REVISE, greedy, the paper still in context; prefix caching reuses it);
# any other failure (cap, repetition, markdown, refusal) is resampled once with Qwen's own sampling defaults.
SAMPLING = dict(first=dict(temperature=0.0, top_p=1.0, repetition_penalty=1.05), retry=dict(temperature=0.7, top_p=0.8, repetition_penalty=1.05),
                seed=SEED, max_tokens=dict(summary=SUM_MAX_TOKENS, notes=NOTE_MAX_TOKENS))

S_SQL = '''create table if not exists s (k text primary key, paper_id text, school text, year int, title text, ok int, why text, first_why text,
    attempt text, mode text, n_parts int, text text, words int, paragraphs int, src_words int, src_tokens int, prompt_tokens int, gen_tokens int,
    finish text, raw_head text, src_hash text, seconds real, num_support real, has_latex int, first_words int, unsupported text,
    draft text, n_sent int, n_flag1 int, n_flag2 int, n_deleted int, flags text, deleted text);
create table if not exists notes (k text, part int, text text, gen_tokens int, finish text, primary key (k, part));
create table if not exists meta (key text primary key, value text);'''

LEAD = re.compile(r'^(?:here is|here\'s|below is|sure|certainly|summary\b|the following)', re.I)
TAIL = re.compile(r'^(?:note:|this summary|word count|\(word count|\[word count|i hope|let me know)', re.I)
REFUSE = re.compile(r"\b(?:I'm sorry|I am sorry|I cannot|I can't|as an AI)\b", re.I)
MD = re.compile(r'(^\s*(?:#+\s|[-*•]\s|\d+[.)]\s))|\*\*|__|\|\s*-{3}|^\s*\\\[|\$\$', re.M)   # markdown, lists, tables, display math
# Pilot 3: 11/96 rejections were theory papers stating bounds in inline LaTeX (O(\alpha \sqrt{d}) ...). That is content, so inline LaTeX is
# accepted and flagged (has_latex) rather than rejected; display math and markdown still fail.
LATEX = re.compile(r'\\[A-Za-z]+|\$[^$\s\d][^$]*\$|[_^]\{')


def log(**kw):
    print(json.dumps(dict(at=time.strftime('%H:%M:%S'), **kw)), flush=True)


def sha(s):
    return hashlib.sha1(s.encode()).hexdigest()


def clean(raw):
    """Keep paragraphs; drop a leading preamble line and trailing commentary; strip stray emphasis markers. -> text"""
    paras = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n|\n(?=\S)', raw.strip())]
    paras = [p for p in paras if p]
    if len(paras) > 1 and len(paras[0]) < 160 and (paras[0].rstrip('*').endswith(':') or LEAD.match(paras[0].lstrip('*# '))):
        paras.pop(0)
    for i, p in enumerate(paras):
        if i > 0 and TAIL.match(p.lstrip('*#>-• ')):
            paras = paras[:i]; break
    paras = [re.sub(r'\*\*|__|\\[()]', '', p) for p in paras]   # inline-math delimiters \( \) are dropped, their content kept
    return '\n\n'.join(paras)


def looped(t, n=8, rep=4):
    w = t.lower().split()
    seen = {}
    for i in range(len(w) - n + 1):
        g = ' '.join(w[i:i + n]); seen[g] = seen.get(g, 0) + 1
        if seen[g] >= rep:
            return True
    return False


NUM = re.compile(r'(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s?(%|x\b|×|-fold)?')


def _norm_src(source):
    """Commas out of numbers; '.36' -> '0.36'; '180k' -> also '180000'."""
    t = re.sub(r'(?<=\d),(?=\d{3})', '', source)
    t = re.sub(r'(?<![\d.])\.(\d)', r'0.\1', t)
    return t + ' ' + ' '.join(f'{m}000' for m in re.findall(r'(?<![\w.])(\d+)\s?[kK]\b', t))


def unsupported_numbers(summary, source):
    """Numbers in the summary that the source text does not contain: every decimal, every percentage or multiplier (any size), and every
    integer of 2+ digits that is not a year. A percentage needs 'n%' in the source (or n itself when n is a decimal). Pilot 3 (v3 prompt):
    22 of 96 summaries had at least one, most of them invented results for papers that report results only in figures."""
    src = _norm_src(source)
    bad = []
    for n, u in NUM.findall(re.sub(r'(?<=\d),(?=\d{3})', '', summary or '')):
        n = n.rstrip('.,')
        if not (u or '.' in n or len(n) >= 2) or (not u and re.fullmatch(r'(19|20)\d\d', n)):
            continue
        num = re.escape(n) + r'(?![\d])'
        if u == '%':
            ok = re.search(r'(?<![\d.])' + num + r'\s?%', src) or ('.' in n and re.search(r'(?<![\d.])' + num, src))
        else:
            ok = re.search(r'(?<![\d.])' + num, src)
        if not ok and (n + (u or '')) not in bad:
            bad.append(n + (u or ''))
    return bad


def num_support(summary, source):
    """Share of the summary's numbers (decimals and 2+ digit integers, years excluded) found verbatim in the source; None when it has none.
    Pilot 1: 245 of 252 (97%); the misses were roundings. A cheap fabrication check, not a proof of faithfulness."""
    nums = {n for n in re.findall(r'(?<![\w.])\d+\.\d+|(?<![\w.])\d{2,}(?!\w)', summary or '') if not re.fullmatch(r'(19|20)\d\d', n)}
    return round(sum(n in source for n in nums) / len(nums), 4) if nums else None


def judge(text, finish, source='', src_words=0):
    """(ok, why, unsupported numbers). too_short below LONG_MIN only for long papers (a revision is asked); below MIN_WORDS always."""
    if finish == 'length':
        return 0, 'hit_token_cap', []
    if not text or REFUSE.search(text[:300]):
        return 0, 'refusal_or_empty', []
    if looped(text):
        return 0, 'repetition', []
    if MD.search(text):
        return 0, 'markdown_or_list', []
    bad = unsupported_numbers(text, source) if source else []
    if bad:
        return 0, 'unsupported_number', bad
    n = len(text.split())
    if n < MIN_WORDS or (src_words >= LONG_PAPER_WORDS and n < LONG_MIN):
        return 0, 'too_short', []
    if n > MAX_WORDS:
        return 0, 'too_long', []
    return 1, '', []


def split_parts(text, tok, budget=PART_TOKENS):
    """Paragraph-boundary parts of <= budget tokens (a paragraph longer than the budget is cut by tokens)."""
    parts, cur, cur_n = [], [], 0
    for p in re.split(r'\n\s*\n', text):
        ids = tok(p, add_special_tokens=False)['input_ids']
        while len(ids) > budget:
            if cur:
                parts.append('\n\n'.join(cur)); cur, cur_n = [], 0
            parts.append(tok.decode(ids[:budget])); ids = ids[budget:]
            p = tok.decode(ids)
        if cur_n + len(ids) > budget and cur:
            parts.append('\n\n'.join(cur)); cur, cur_n = [], 0
        cur.append(p); cur_n += len(ids)
    if cur:
        parts.append('\n\n'.join(cur))
    return parts


def snapshot_dir():
    snap = sorted(HF_HUB.glob(f"models--{GEN.replace('/', '--')}/snapshots/*/config.json"))
    if not snap:
        raise FileNotFoundError(GEN)
    return str(snap[0].parent)


def paper_meta():
    import pandas as pd
    d = pd.read_parquet(E32 / 'papers.parquet', columns=['k', 'paper_id', 'year', 'title', 'home_school'])
    return {r.k: (r.paper_id, r.year, r.title or '', r.home_school) for r in d.itertuples()}


def shard_db(shard, tag=''):
    p = WORK / 'shards' / f"sum-{shard}{('-' + tag) if tag else ''}.sqlite"
    p.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(p, timeout=600)
    db.executescript(S_SQL)
    return db


_LLM = {}


def get_llm():
    """The vLLM engine, built once per process (runmany walks several shards on one load). -> (llm, tokenizer, snapshot path, vllm module)"""
    if not _LLM:
        os.environ.setdefault('VLLM_USE_V1', '0')   # V0 unless SUM_V1=1 (the slurm scripts export it)
        from vllm import LLM
        import vllm
        path = snapshot_dir()
        kw = dict(quantization='awq_marlin') if 'AWQ' in GEN else {}
        llm = LLM(path, tensor_parallel_size=TP, dtype='bfloat16' if not kw else 'float16', max_model_len=MAX_MODEL_LEN, gpu_memory_utilization=0.92,
                  seed=SEED, kv_cache_dtype=KV_DTYPE, enable_chunked_prefill=True, max_num_batched_tokens=8192, max_num_seqs=64,
                  disable_custom_all_reduce=True, enable_prefix_caching=True, **kw)
        _LLM.update(llm=llm, tok=llm.get_tokenizer(), path=path, vllm=vllm)
    return _LLM['llm'], _LLM['tok'], _LLM['path'], _LLM['vllm']


def run(a):
    t0 = time.time()
    db = shard_db(a.shard, a.tag)
    done = {r[0] for r in db.execute('select k from s')}
    want = set(json.loads(Path(a.ids).read_text())) if a.ids else None
    src = sqlite3.connect(f"file:{E32 / 'sections' / f'sections-{a.shard}.sqlite'}?mode=ro", uri=True, timeout=600)
    keys = [k for (k,) in src.execute('select k from sections order by k') if k not in done and (want is None or k in want)]
    if a.limit:
        keys = keys[:a.limit]
    meta = paper_meta()
    log(shard=a.shard, todo=len(keys), already=len(done))
    if not keys:
        if a.ids is None and not a.limit:
            db.execute("insert or replace into meta values ('complete', '1')"); db.commit()
        return
    llm, tok, path, vllm = get_llm()
    from vllm import SamplingParams
    db.executemany('insert or replace into meta values (?,?)', [
        ('model', GEN), ('tp', str(TP)), ('vllm_v1', os.environ.get('VLLM_USE_V1', '')), ('kv_cache_dtype', KV_DTYPE), ('revise', json.dumps(REVISE)), ('revision', Path(path).name), ('vllm', vllm.__version__), ('system', SYSTEM), ('style', STYLE), ('direct', DIRECT),
        ('from_notes', FROM_NOTES), ('notes', NOTES), ('sampling', json.dumps(SAMPLING)), ('direct_max', str(DIRECT_MAX)),
        ('part_tokens', str(PART_TOKENS)), ('min_main_words', str(MIN_MAIN_WORDS)), ('words', f'{MIN_WORDS}-{MAX_WORDS}'),
        ('source', str(E32)), ('started', time.strftime('%Y-%m-%dT%H:%M:%S'))])
    db.commit()

    def chat(user, draft=None, revise=None):
        m = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}]
        if draft is not None:
            m += [{'role': 'assistant', 'content': draft}, {'role': 'user', 'content': revise}]
        return tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True)

    def sp(kind, retry=False, attempt=1):
        s = SAMPLING['retry' if retry else 'first']
        return SamplingParams(max_tokens=SAMPLING['max_tokens'][kind], seed=SEED + attempt - 1, **s)   # attempt 3's sample differs from attempt 2's

    n_ok = n_bad = 0
    last = None
    for c0 in range(0, len(keys), CHUNK):
        if last and time.time() - t0 + last * 1.2 > a.budget:
            log(stopped_for_budget=True, elapsed=round(time.time() - t0), remaining=len(keys) - c0)
            sys.exit(75)
        t1 = time.time()
        ks = keys[c0:c0 + CHUNK]
        q = ','.join('?' * len(ks))
        rows, jobs = [], {}       # jobs[k] = dict(...) for papers that get generated
        for k, school, mw, blob in src.execute(f'select k, school, main_words, main from sections where k in ({q})', ks):
            pid, year, title, home = meta.get(k, (None, None, '', school))
            base = dict(k=k, paper_id=pid, school=home or school, year=year, title=title, src_words=mw or 0)
            if not mw or mw < MIN_MAIN_WORDS:
                rows.append(dict(base, ok=0, why='main_under_1000_words')); continue
            text = zlib.decompress(blob).decode()
            ids = tok(text, add_special_tokens=False)['input_ids']
            yr = str(year) if year else 'year unknown'
            ttl = title.strip() or 'untitled'
            j = dict(base, src_tokens=len(ids), src_hash=sha(text), yr=yr, ttl=ttl, src_text=text)
            if len(ids) <= DIRECT_MAX:
                u = DIRECT.format(title=ttl, year=yr, text=text)
                j.update(mode='direct', n_parts=1, user=u, prompt=chat(u))
            else:
                parts = split_parts(text, tok)
                j.update(mode='notes', n_parts=len(parts),
                         note_prompts=[chat(NOTES.format(i=i + 1, n=len(parts), title=ttl, year=yr, text=p)) for i, p in enumerate(parts)])
            jobs[k] = j
        # phase 1: notes for long papers
        nreq = [(k, i, p) for k, j in jobs.items() if j['mode'] == 'notes' for i, p in enumerate(j['note_prompts'])]
        if nreq:
            outs = llm.generate([p for _, _, p in nreq], sp('notes'), use_tqdm=False)
            nrows = []
            for (k, i, _), o in zip(nreq, outs):
                jobs[k].setdefault('notes', {})[i] = clean(o.outputs[0].text)
                nrows.append((k, i, jobs[k]['notes'][i], len(o.outputs[0].token_ids), o.outputs[0].finish_reason))
            db.executemany('insert or replace into notes values (?,?,?,?,?)', nrows)
            for k, j in jobs.items():
                if j['mode'] == 'notes':
                    body = '\n\n'.join(f'[Notes on part {i + 1} of {j["n_parts"]}]\n{j["notes"][i]}' for i in range(j['n_parts']))
                    j['user'] = FROM_NOTES.format(title=j['ttl'], year=j['yr'], text=body)
                    j['prompt'] = chat(j['user'])
        # phase 2: summaries, then one retry for generation failures
        order = list(jobs)
        # attempt 2 = targeted revision (length or unsupported numbers) or resample; attempt 3 (pilot 4: ~9% still failing, mostly numbers
        # that survived the revision) = one fresh sample from the original prompt; what still fails is stored with its reason.
        for attempt in (1, 2, 3):
            todo = [k for k in order if attempt == 1 or not jobs[k]['ok']]
            if not todo:
                break
            prompts, sps = [], []
            for k in todo:
                j = jobs[k]
                if attempt == 2 and j['why'] in REVISE:
                    pr = chat(j['user'], j['text'], REVISE[j['why']].format(n=len(j['text'].split()), nums=', '.join(j.get('bad_numbers', [])[:20])))
                    if len(tok(pr, add_special_tokens=False)['input_ids']) + SUM_MAX_TOKENS <= MAX_MODEL_LEN:
                        prompts.append(pr); sps.append(sp('summary')); j['retry_kind'] = 'revise'; continue
                prompts.append(j['prompt']); sps.append(sp('summary', retry=attempt > 1, attempt=attempt)); j['retry_kind'] = 'resample'
            outs = llm.generate(prompts, sps, use_tqdm=False)
            for k, o in zip(todo, outs):
                j = jobs[k]
                raw, fin = o.outputs[0].text, o.outputs[0].finish_reason
                text = clean(raw)
                ok, why, bad = judge(text, fin, j['src_text'], j['src_words'] if attempt == 1 else 0)   # the long-paper length ask is made once
                j['bad_numbers'] = bad
                if attempt == 1:
                    j['first_words'] = len(text.split())
                if attempt == 1:
                    j['first_why'] = why
                j.update(ok=ok, why=why, attempt=attempt, text=text, finish=fin, raw_head=raw[:160], prompt_tokens=len(o.prompt_token_ids),
                         gen_tokens=len(o.outputs[0].token_ids))
        # phase 3 (v4): per-sentence grounding with the same model: check, one fix turn for flagged sentences, re-check, delete what still fails
        if GROUND:
            ground(llm, tok, chat, {k: jobs[k] for k in order if jobs[k].get('text') and jobs[k]['why'] not in ('hit_token_cap', 'refusal_or_empty')})
        el = time.time() - t1
        for k in order:
            j = jobs[k]
            rows.append(dict(j, words=len(j['text'].split()), paragraphs=j['text'].count('\n\n') + 1 if j['text'] else 0, seconds=el / max(1, len(order)),
                             draft=j.get('draft'), n_sent=j.get('n_sent'), n_flag1=j.get('n_flag1'), n_flag2=j.get('n_flag2'),
                             n_deleted=j.get('n_deleted'), flags=json.dumps(j.get('flags', [])), deleted=json.dumps(j.get('deleted_s', [])),
                             num_support=num_support(j['text'], j['src_text']), has_latex=int(bool(LATEX.search(j['text']))), unsupported=json.dumps(j.get('bad_numbers') or []), attempt=j['attempt'] if j['attempt'] == 1 else f"{j['attempt']}:{j.get('retry_kind')}"))
        cols = ['k', 'paper_id', 'school', 'year', 'title', 'ok', 'why', 'first_why', 'attempt', 'mode', 'n_parts', 'text', 'words', 'paragraphs',
                'src_words', 'src_tokens', 'prompt_tokens', 'gen_tokens', 'finish', 'raw_head', 'src_hash', 'seconds', 'num_support', 'has_latex', 'first_words', 'unsupported',
                'draft', 'n_sent', 'n_flag1', 'n_flag2', 'n_deleted', 'flags', 'deleted']
        db.executemany(f'insert or replace into s values ({",".join("?" * len(cols))})', [tuple(r.get(c) for c in cols) for r in rows])
        db.commit()
        n_ok += sum(1 for r in rows if r['ok']); n_bad += sum(1 for r in rows if not r['ok'])
        last = el
        log(shard=a.shard, chunk=c0 // CHUNK, papers=len(ks), generated=len(order), long=sum(1 for j in jobs.values() if j['mode'] == 'notes'),
            ok=n_ok, bad=n_bad, seconds=round(el), per_paper=round(el / max(1, len(order)), 2), elapsed=round(time.time() - t0))
    db.execute("insert or replace into meta values ('complete', ?)", ('1' if a.ids is None and not a.limit else '0',))
    db.execute("insert or replace into meta values ('finished', ?)", (time.strftime('%Y-%m-%dT%H:%M:%S'),))
    db.commit()


GROUND = os.environ.get('SUM_GROUND', '1') == '1'
GROUND_PAPER_MAX = MAX_MODEL_LEN - 1200          # paper tokens that fit next to one sentence query
FIX = """The summary of this paper below contains sentences that are not supported by the paper text:

{flagged}

<summary>
{summary}
</summary>

Rewrite the summary in full. Replace each listed sentence with one that states only what the paper text says, or remove it if the paper offers nothing on that point. Use no number that is not in the paper text and add nothing else new. Keep every other sentence exactly as it is and keep the paragraphs. Return only the summary."""


def ground(llm, tok, chat, jobs):
    """Per-sentence check (grounding.check) -> one FIX turn for flagged sentences -> re-check the changed sentences -> delete what still
    fails. Updates each job: draft (pre-grounding text), text (final), n_sent, n_flag1, n_flag2, n_deleted, flags, deleted_s, ok/why."""
    from vllm import SamplingParams
    sp_check = SamplingParams(temperature=0.0, max_tokens=G.MAX_TOKENS, seed=SEED)
    sp_fix = SamplingParams(temperature=0.0, max_tokens=SUM_MAX_TOKENS, seed=SEED, repetition_penalty=1.05)
    papers = {}
    for k, j in jobs.items():
        papers[k] = dict(ctx=G.contexts(j['src_text'], tok, j['ttl'], j['yr'], GROUND_PAPER_MAX, split_parts), sents=G.split_summary(j['text']),
                         src=j['src_text'])
        j['draft'] = j['text']
    G.check(llm, sp_check, chat, papers, unsupported_numbers)
    fixes = []
    for k, p in papers.items():
        j = jobs[k]
        j['flags'] = [(s, p['verdict'][s][1]) for _, s in p['sents'] if not p['verdict'][s][0]]
        j['n_sent'], j['n_flag1'] = len(p['sents']), len(j['flags'])
        if j['flags']:
            h = p['ctx'][0][0] if len(p['ctx']) == 1 else G.HEADER.format(title=j['ttl'], year=j['yr'], text=j['src_text'][:60000])
            fl = '\n'.join(f'- "{s}" (not stated: {why})' for s, why in j['flags'])
            pr = chat(h + FIX.format(flagged=fl, summary=j['text']))
            if len(tok(pr, add_special_tokens=False)['input_ids']) + SUM_MAX_TOKENS <= MAX_MODEL_LEN:
                fixes.append((k, pr))
    if fixes:
        for (k, _), o in zip(fixes, llm.generate([pr for _, pr in fixes], sp_fix, use_tqdm=False)):
            t = clean(o.outputs[0].text)
            if o.outputs[0].finish_reason == 'stop' and t and not MD.search(t):
                papers[k]['sents'] = G.split_summary(t)
        G.check(llm, sp_check, chat, {k: papers[k] for k, _ in fixes}, unsupported_numbers)
    for k, p in papers.items():
        j = jobs[k]
        keep = [(pi, s) for pi, s in p['sents'] if p['verdict'][s][0]]
        j['deleted_s'] = [(s, p['verdict'][s][1]) for _, s in p['sents'] if not p['verdict'][s][0]]
        j['n_flag2'] = j['n_deleted'] = len(j['deleted_s'])
        j['text'] = G.join_summary(keep)
        ok, why, bad = judge(j['text'], 'stop', j['src_text'])
        j.update(ok=ok, why=why if why != 'too_short' else 'too_short_after_grounding', bad_numbers=bad)


def runmany(a):
    """x5: --ids FILE-PATTERN with {s} -> every shard that has an id file, one engine load, one shared time budget (exit 75 when it runs out)."""
    t0 = time.time()
    for sh in a.shards:
        f = Path(a.ids.format(s=sh))
        if not f.exists():
            continue
        b = argparse.Namespace(**vars(a)); b.shard, b.ids, b.budget = sh, str(f), a.budget - (time.time() - t0)
        if b.budget < 1500:   # a 59-paper chunk takes ~22 min on a pair; a chunk started later is killed at the time limit and lost
            log(stopped_for_budget=True, shard=sh); sys.exit(75)
        run(b)


def pilot_ids(a):
    """n papers from shard 0 and 1, stratified: mostly by main length quartile, plus every long (>DIRECT_MAX-ish, >21k words) paper up to 8."""
    out = []
    for sh in (0, 1):
        src = sqlite3.connect(f"file:{E32 / 'sections' / f'sections-{sh}.sqlite'}?mode=ro", uri=True)
        rows = sorted(src.execute('select k, main_words from sections where main_words >= ?', (MIN_MAIN_WORDS,)), key=lambda r: sha(f'{SEED}|{r[0]}'))
        longs = [k for k, w in rows if w > 21000][:4]
        out += longs + [k for k, _ in rows if k not in longs][:a.n // 2 - len(longs)]
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / 'pilot_ids.json').write_text(json.dumps(sorted(out)))
    log(pilot=len(out))


def status(a):
    for f in sorted((WORK / 'shards').glob('sum-*.sqlite')):
        db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
        n, ok = db.execute('select count(*), coalesce(sum(ok),0) from s').fetchone()
        why = dict(db.execute("select why, count(*) from s where ok = 0 group by why"))
        log(file=f.name, rows=n, ok=ok, failures=why)


def merge(a):
    files = sorted(f for f in (WORK / 'shards').glob('sum-*.sqlite') if re.fullmatch(r'sum-\d+\.sqlite', f.name))
    tmp = WORK / 'summaries.sqlite.tmp'
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    db.executescript(S_SQL)
    for f in files:
        db.execute('attach ? as x', (str(f),))
        db.execute('insert or replace into s select * from x.s'); db.execute('insert or replace into notes select * from x.notes')
        db.execute('insert or replace into meta select * from x.meta where key not in ("started", "finished", "complete")')
        db.commit(); db.execute('detach x')
    db.execute("insert or replace into meta values ('merged', ?)", (time.strftime('%Y-%m-%dT%H:%M:%S'),))
    db.execute("insert or replace into meta values ('shards', ?)", (str(len(files)),))
    db.commit()
    n, ok = db.execute('select count(*), sum(ok) from s').fetchone()
    db.close()
    os.replace(tmp, WORK / 'summaries.sqlite')
    log(merged=len(files), rows=n, ok=ok)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'runmany', 'pilot-ids', 'merge', 'status'])
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--shards', type=int, nargs='*', default=[])
    ap.add_argument('--limit', type=int)
    ap.add_argument('--ids')
    ap.add_argument('--tag', default='')
    ap.add_argument('--n', type=int, default=120)
    ap.add_argument('--budget', type=int, default=int(os.environ.get('SUM_BUDGET', 10 ** 9)))
    a = ap.parse_args()
    {'run': run, 'runmany': runmany, 'pilot-ids': pilot_ids, 'merge': merge, 'status': status}[a.cmd](a)
