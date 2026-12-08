"""Complete lab-paper SPECTER2 proximity embeddings, independent of sealed study stores.

prepare: freeze current native lab memberships (2016-2025), text sources and copies.
extract: all pages/sections of each local paper, without the old body/window caps.
gpu: canonical title/abstract CLS vectors and mean CLS over EVERY whole-paper window.
export: numerical abstract_vector and whole_paper_vector, with explicit coverage status.
All writes are restartable, use a dedicated run directory, and preserve source data.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import zlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import ecommon as C
import mainbody as M

P = C.P
MODEL = 'specter2_proximity'
RECIPE = 'all-pages-all-sections-510-tokens-cls-mean-v1'
BASE = ['paper_id', 'title', 'amount_ai', 'year', 'lab', 'department', 'university', 'PI']
FIELDS = BASE + ['vector', 'abstract_vector', 'whole_paper_vector', 'abstract_status', 'whole_paper_status', 'whole_paper_chunks', 'whole_paper_tokens']


def shard_of(pid, n):
    return int(hashlib.sha1(pid.encode()).hexdigest()[:8], 16) % n


def ro(path):
    return sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=600)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def short(oa):
    return (oa or '').rsplit('/', 1)[-1]


def normal(text):
    import unicodedata
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode().lower())


def connect(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=600)
    db.execute('pragma journal_mode=delete')
    return db


def prepare(a):
    """Frozen, current native memberships; retain earlier CSV IDs and scores on exact OA/ID joins."""
    run = a.run
    run.mkdir(parents=True, exist_ok=True)
    dest = run / 'inputs.sqlite'
    if dest.exists():
        raise SystemExit('Inputs already frozen; use a new run directory to refresh.')
    old = {}
    with (a.csv_dir / 'paper_vector_locations.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            old[row['paper_id']] = row
    study = P.HOMOGENIZATION_STUDY / 'work'
    current = study / 'ai40-20261130' / 'emb'
    aliases = {}
    for root in (current, P.EMBEDDINGS):
        with ro(root / 'universe.sqlite') as d:
            for pid, oa in d.execute('select paper_id,oa from papers'):
                if pid in old and oa:
                    aliases[short(oa)] = pid
    # The previous CSV uses the e32 IDs, some of which changed since the first universe.
    import pandas as pd
    prior = pd.read_parquet(study / 'entropy32-20261123' / 'papers_scored.parquet', columns=['paper_id', 'oa'])
    for pid, oa in prior.itertuples(index=False, name=None):
        if pid in old and isinstance(oa, str) and oa:
            aliases[short(oa)] = pid
    all_schools = sorted(p.stem for p in P.SCHOOL_CONFIGS.glob('*.toml') if P.data('lab_papers.jsonl.gz', p.stem).exists())
    schools = [s for s in C.SCHOOLS if s in all_schools] + [s for s in all_schools if s not in C.SCHOOLS]
    papers, links, copy_keys = {}, {}, {}
    for school in schools:
        pi_path = P.data('pis.json', school)
        pis = {r['pi']: r for r in json.loads(pi_path.read_text())} if pi_path.exists() else {}
        cfg = (P.SCHOOL_CONFIGS / f'{school}.toml').read_text()
        m = re.search(r'^name\s*=\s*"([^"]+)"', cfg, re.M)
        name = m.group(1) if m else school
        with gzip.open(P.data('lab_papers.jsonl.gz', school), 'rt') as f:
            for line in f:
                r = json.loads(line)
                year = r.get('year')
                if not year or not 2016 <= int(year) <= 2025:
                    continue
                oa = short(r.get('oa'))
                pid = aliases.get(oa) or r.get('atlasWorkId') or ('oa:' + oa if oa else f'key:{school}:{r.get("work") or r.get("doi") or r.get("title")}')
                p = papers.setdefault(pid, dict(paper_id=pid, oa=oa, title=r.get('title') or '', year=year, home_school=school, doi=r.get('doi') or ''))
                if not p['oa'] and oa:
                    p['oa'] = oa
                q = pis.get(r.get('pi'), {})
                lab = q.get('lab') or {}
                links.setdefault(pid, {})[(school, r.get('pi') or '')] = (lab.get('name') or '', q.get('departments') or [], name, r.get('pi') or '')
                copy_keys.setdefault(pid, []).append((school, r.get('work') or '', oa, r.get('doi') or '', r.get('title') or ''))
        C.log(stage='native_membership', school=school, papers=len(papers))
    tmp = run / 'inputs.partial.sqlite'
    db = connect(tmp)
    db.executescript('''create table papers(paper_id text primary key, oa text, title text, year int, home_school text, doi text,
        amount_ai text, lab text, department text, university text, PI text, copy_path text, copy_kind text);
        create table abstracts(paper_id text primary key,title text,abstract text,src text,words int,text_hash text);
        create table meta(key text primary key,value text);''')
    # Catalogs are read once per school, from routed store paths. Exact work ID/DOI first;
    # normalized-title fallback is accepted only when that title is unique in the catalog.
    catalog = {}
    for school in schools:
        path = P.store(school) / 'catalog.sqlite'
        if not path.exists():
            continue
        cat, titles, ambiguous = {}, {}, set()
        with ro(path) as d:
            for wid, title, doi, fp, status in d.execute("select id,title,doi,file_path,status from works where status in ('downloaded','fulltext_xml')"):
                if not fp:
                    continue
                file = P.store(school) / fp
                kind = 'pdf' if str(fp).lower().endswith('.pdf') else 'xml'
                hit = (str(file), kind)
                cat[wid] = hit
                if doi:
                    cat.setdefault('doi:' + doi.lower(), hit)
                key = normal(title)
                if key in titles and titles[key] != hit:
                    ambiguous.add(key)
                titles[key] = hit
            # Some XML assets have no works.file_path. Prefer a PDF asset if present.
            for wid, kind, fp in d.execute("select work_id,kind,path from assets where kind in ('pdf','xml')"):
                if fp and (wid not in cat or kind == 'pdf'):
                    cat[wid] = (str(P.store(school) / fp), kind)
        cat.update({'title:' + k: v for k, v in titles.items() if k and k not in ambiguous})
        catalog[school] = cat
        C.log(stage='catalog', school=school, keys=len(cat), ambiguous_titles=len(ambiguous))
    for pid, p in papers.items():
        hit = None
        for school, wid, oa, doi, title in copy_keys[pid]:
            cat = catalog.get(school, {})
            for key in (wid, f'{school}_oa_{oa}', 'doi:' + doi.lower() if doi else '', 'title:' + normal(title)):
                v = cat.get(key)
                if v and Path(v[0]).is_file():
                    hit = v
                    break
            if hit:
                break
        vals = list(links[pid].values())
        db.execute('insert into papers values(?,?,?,?,?,?,?,?,?,?,?,?,?)', (pid, p['oa'], p['title'], int(p['year']), p['home_school'], p['doi'],
                   old.get(pid, {}).get('amount_ai', ''), *[dump([v[i] for v in vals]) for i in range(4)], *(hit or ('', ''))))
    del catalog, copy_keys, prior
    db.commit()
    by_oa = {}
    for pid, p in papers.items():
        if p['oa']:
            by_oa.setdefault(p['oa'], []).append(pid)
    have = set()

    def add(key, title, ab, src):
        for pid in ([key] if key in papers else by_oa.get(short(key), [])):
            if pid in have or not ab or len(ab.split()) < 10:
                continue
            # Use the current linked paper's title, not a possibly stale cache title.
            title = papers[pid]['title'] or title or ''
            db.execute('insert into abstracts values(?,?,?,?,?,?)', (pid, title, ab, src, len(ab.split()), digest(title + '\n' + ab)))
            have.add(pid)
    for source in (current / 'texts.sqlite', P.EMBEDDINGS / 'texts.sqlite', study / 'entropy32-20261123' / 'absfill/emb/texts.sqlite'):
        if source.exists():
            with ro(source) as d:
                for pid, title, ab, src in d.execute('select paper_id,title,abstract,src from abstracts'):
                    add(pid, title, ab, str(source) + ':' + str(src))
            db.commit()
            C.log(stage='abstract_source', source=source, found=len(have))
    # OA snapshot fields recover abstracts even where a newer atlas ID replaced an older ID.
    for source in (current / 'oa_fields.sqlite', P.EMBEDDINGS / 'oa_fields.sqlite'):
        if source.exists():
            with ro(source) as d:
                for oa, title, ab in d.execute('select id,title,abstract from works where abstract is not null'):
                    add(oa, title, ab, str(source))
            db.commit()
    ext = study / 'entropy32-20261123' / 'absfill/ext/ext.sqlite'
    if ext.exists():
        with ro(ext) as d:
            for k, title, ab, src in d.execute("select k,title,abstract,source from abs where status='ok'"):
                add(k, title, ab, 'absfill_ext:' + src)
    meta = dict(recipe=RECIPE, model=MODEL, years=[2016, 2025], schools=schools, papers=len(papers), abstracts=len(have),
                copies=db.execute("select count(*) from papers where copy_path!=''").fetchone()[0], prior_rows=len(old),
                current_ids_not_in_prior=sum(pid not in old for pid in papers), prior_ids_not_current=sum(pid not in papers for pid in old),
                created_utc=C.now(), input_scope='current native lab_papers, 2016-2025; every linked paper retained even without source text')
    db.executemany('insert into meta values(?,?)', [(k, dump(v)) for k, v in meta.items()])
    db.commit()
    db.close()
    tmp.replace(dest)
    (run / 'inputs.json').write_text(json.dumps(meta, indent=2) + '\n')
    C.log(stage='prepared', **meta)


def explicit_abstract(text):
    """Recover only text explicitly labeled Abstract, ending at a named section."""
    head = text[:30000]
    start = re.search(r'(?im)^\s*(?:abstract|a[ \t]+b[ \t]+s[ \t]+t[ \t]+r[ \t]+a[ \t]+c[ \t]+t)\b[ \t]*[-—–:.]?[ \t]*', head)
    if not start:
        return ''
    tail = head[start.end():]
    end = re.search(r'(?im)^\s*(?:(?:1|I)[.)]?[ \t\n]+)?(?:Introduction|Keywords|Index Terms|CCS Concepts|ACM Reference Format)\b', tail)
    if not end:
        return ''
    abstract = ' '.join(tail[:end.start()].split())
    return abstract if 10 <= len(abstract.split()) <= 2000 else ''


def recover(a):
    """Add real cached and explicitly labeled PDF/XML abstracts before GPU jobs start."""
    db = sqlite3.connect(a.run / 'inputs.sqlite', timeout=600)
    papers = {pid: (oa, title) for pid, oa, title in db.execute('select paper_id,oa,title from papers')}
    have = {r[0] for r in db.execute('select paper_id from abstracts')}
    counts = Counter()

    def add(pid, abstract, source):
        if pid not in have and abstract and len(abstract.split()) >= 10:
            title = papers[pid][1]
            db.execute('insert into abstracts values(?,?,?,?,?,?)', (pid, title, abstract, source, len(abstract.split()), digest(title + '\n' + abstract)))
            have.add(pid)
            counts[source] += 1

    for path in sorted((a.run / 'texts').glob('texts-*.sqlite')):
        with ro(path) as d:
            for pid, flags in d.execute("select paper_id,flags from texts where status='ready'"):
                add(pid, json.loads(flags).get('abstract_text', ''), 'explicit_abstract_in_local_copy')
    db.commit()
    missing = {}
    for pid, (oa, title) in papers.items():
        if pid not in have and oa:
            missing.setdefault(oa, []).append(pid)
    snapshot = P.OA_SNAPSHOT / 'current/openalex.sqlite'
    if snapshot.exists():
        with ro(snapshot) as d:
            ids = list(missing)
            for offset in range(0, len(ids), 400):
                batch = ids[offset:offset + 400]
                for oa, body in d.execute('select id,body from works where id in (' + ','.join('?' for _ in batch) + ')', batch):
                    payload = json.loads(zlib.decompress(body))
                    inv = payload.get('abstract_inverted_index') or {}
                    abstract = ' '.join(w for _, w in sorted((i, w) for w, positions in inv.items() for i in positions))
                    for pid in missing.get(short(oa), []):
                        add(pid, abstract, 'current_openalex_snapshot')
                db.commit()
    total = db.execute('select count(*) from abstracts').fetchone()[0]
    db.execute('insert or replace into meta values(?,?)', ('abstracts', dump(total)))
    db.execute('insert or replace into meta values(?,?)', ('abstract_recovery', dump(dict(counts))))
    db.commit()
    db.close()
    C.log(stage='abstract_recovery_complete', recovered=dict(counts), abstracts=total, papers=len(papers))


def extract_one(job):
    """Extract every page and section. Never substitute a cached, truncated body."""
    pid, path, kind, title, *extra = job
    doi = extra[0] if extra else ''
    try:
        file = Path(path)
        before = file.stat()
        if kind == 'pdf':
            proc = subprocess.run(['pdftotext', '-q', '-enc', 'UTF-8', str(file), '-'], capture_output=True, timeout=180)
            if proc.returncode:
                return pid, '', 'extraction_failed', {'returncode': proc.returncode}
            text = proc.stdout.decode('utf-8', 'replace')
            pages = text.count('\x0c')
            text, article_scope = M.article_scope(text, title, doi)
            if not article_scope['admitted']:
                status = 'title_mismatch' if article_scope['status'] == 'title_or_doi_unverified' else article_scope['status']
                return pid, '', status, dict(path=str(file), source_admission_version=M.ADMISSION_VERSION,
                                             article_scope=article_scope)
            abstract = explicit_abstract(text)
        else:
            from lxml import etree
            parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=True)
            root = etree.parse(str(file), parser)
            articles = root.xpath("//*[local-name()='article']")
            if len(articles) > 1 or root.getroot().get('article-type', '').lower() in {'supplementary-material', 'supplement'}:
                return pid, '', 'non_article_or_multi_article_xml', dict(source_admission_version=M.ADMISSION_VERSION)
            text = ' '.join(root.getroot().itertext())
            article_scope = dict(admitted=True, status='single_article_xml')
            abstract_nodes = root.xpath("//*[local-name()='abstract']")
            abstract = ' '.join(' '.join(n.itertext()) for n in abstract_nodes)
            abstract = ' '.join(abstract.split())
            if len(abstract.split()) < 10:
                abstract = ''
            pages = None
        after = file.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            return pid, '', 'source_changed', {}
        title_match = bool(normal(title)) and normal(title)[:40] in normal(text[:12000])
        text = ' '.join(text.replace('ﬁ', 'fi').replace('ﬂ', 'fl').split())
        flags = dict(path=str(file), bytes=before.st_size, mtime_ns=before.st_mtime_ns, pages=pages, title_found=title_match,
                     abstract_text=abstract, includes_references=True, includes_appendices=True, page_cap=None, character_cap=None,
                     source_admission_version=M.ADMISSION_VERSION, article_scope=article_scope)
        if not text or len(text.split()) < 10:
            return pid, '', 'no_extractable_text', flags
        if not title_match:
            return pid, '', 'title_mismatch', flags
        return pid, text, 'ready', flags
    except FileNotFoundError:
        return pid, '', 'copy_missing', {}
    except Exception as exc:
        return pid, '', 'extraction_failed', {'error': type(exc).__name__}


def extract(a):
    inputs = ro(a.run / 'inputs.sqlite')
    db = connect(a.run / 'texts' / f'texts-{a.shard:03d}.sqlite')
    db.execute('create table if not exists texts(paper_id text primary key,body blob,text_hash text,status text,flags text)')
    done = {pid for pid, flags in db.execute('select paper_id,flags from texts')
            if json.loads(flags or '{}').get('source_admission_version') == M.ADMISSION_VERSION}
    jobs = [r for r in inputs.execute("select paper_id,copy_path,copy_kind,title,doi from papers where copy_path!='' order by paper_id")
            if r[0] not in done and shard_of(r[0], a.of) == a.shard]
    inputs.close()
    t0 = time.time()
    C.log(stage='extract_start', shard=a.shard, todo=len(jobs), done=len(done))
    incomplete = False
    with ProcessPoolExecutor(a.workers) as pool:
        def results():
            for offset in range(0, len(jobs), a.workers * 4):
                yield from pool.map(extract_one, jobs[offset:offset + a.workers * 4], chunksize=1)

        for i, (pid, text, status, flags) in enumerate(results(), 1):
            flags['source_admission_version'] = M.ADMISSION_VERSION
            db.execute('insert or replace into texts values(?,?,?,?,?)', (pid, zlib.compress(text.encode(), 3) if text else None,
                       digest(text) if text else '', status, dump(flags)))
            if i % 100 == 0:
                db.commit()
            if time.time() - t0 > a.budget:
                incomplete = True
                break
            if i % 1000 == 0:
                C.log(stage='extract_progress', shard=a.shard, done=i, total=len(jobs), seconds=round(time.time() - t0))
    db.commit()
    counts = dict(db.execute('select status,count(*) from texts group by status'))
    db.close()
    if incomplete:
        raise SystemExit(75)
    (a.run / 'texts' / f'complete-{a.shard:03d}.json').write_text(dump(dict(
        counts=counts, source_admission_version=M.ADMISSION_VERSION)))
    C.log(stage='extract_complete', shard=a.shard, counts=counts)


def all_windows(tok, text):
    raw = tok(text, add_special_tokens=False, truncation=False, verbose=False)['input_ids']
    size = 512 - tok.num_special_tokens_to_add(pair=False)
    seqs = [tok.build_inputs_with_special_tokens(raw[i:i + size]) for i in range(0, len(raw), size)]
    return seqs, len(raw)


def result_db(path):
    db = connect(path)
    db.executescript('''create table if not exists vectors(paper_id text,kind text,text_hash text,vector blob,chunks int,tokens int,primary key(paper_id,kind));
        create table if not exists meta(key text primary key,value text);''')
    return db


def gpu(a):
    """Checkpoint each paper; float32 accumulation, raw float16 CLS means, every token used."""
    started = time.time()
    db = result_db(a.run / 'vectors' / f'vectors-{a.shard:03d}.sqlite')
    done = {(p, k): h for p, k, h in db.execute('select paper_id,kind,text_hash from vectors')}
    src = ro(a.run / 'inputs.sqlite')
    abstracts = [r for r in src.execute('select paper_id,title,abstract,text_hash from abstracts order by paper_id')
                 if shard_of(r[0], a.of) == a.shard and done.get((r[0], 'abstract')) != r[3]]
    src.close()
    text_sources = []
    for path in sorted((a.run / 'texts').glob('texts-*.sqlite')):
        d = ro(path)
        rows = [r for r in d.execute("select paper_id,text_hash from texts where status='ready'")
                if shard_of(r[0], a.of) == a.shard and done.get((r[0], 'whole_paper')) != r[1]]
        if rows:
            text_sources.append((d, rows))
        else:
            d.close()
    if not abstracts and not text_sources:
        (a.run / 'vectors' / f'complete-{a.shard:03d}.json').write_text(dump(dict(at=C.now(), todo=0)))
        C.log(stage='gpu_complete', shard=a.shard, todo=0)
        return
    from embed import Embedder
    emb = Embedder(MODEL)
    meta = dict(model=MODEL, hf=emb.cfg['hf'], adapter=emb.cfg['adapter'], revision=emb.revision, recipe=RECIPE, dim=768,
                device=emb.torch.cuda.get_device_name(0) if emb.dev == 'cuda' else emb.dev, batch_token_budget=emb.cfg['budget'],
                dtype='float16', pooling='CLS per window; unweighted float32 mean of all windows; float16 storage',
                abstract_recipe='title [SEP] abstract; canonical max_length=512', whole_paper_recipe='all extracted pages and sections; all 510-token windows; keep final tail; no window cap',
                code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT', 'unknown'))
    db.executemany('insert or replace into meta values(?,?)', [(k, dump(v)) for k, v in meta.items()])
    db.commit()
    C.log(stage='gpu_start', shard=a.shard, abstracts=len(abstracts), whole_papers=sum(len(r) for _, r in text_sources))
    for offset in range(0, len(abstracts), 512):
        if time.time() - started > a.budget:
            db.commit()
            raise SystemExit(75)
        batch = abstracts[offset:offset + 512]
        seqs = [emb.encode_abstract(t, ab) for _, t, ab, _ in batch]
        vectors, _ = emb.embed(seqs)
        db.executemany('insert or replace into vectors values(?,?,?,?,?,?)', [(pid, 'abstract', h, v.astype(np.float16).tobytes(), 1, len(s))
                       for (pid, _, _, h), v, s in zip(batch, vectors, seqs)])
        db.commit()
        C.log(stage='abstract_progress', shard=a.shard, done=min(offset + 512, len(abstracts)), total=len(abstracts))
    t0, n = time.time(), 0
    for source, rows in text_sources:
        for offset in range(0, len(rows), 16):
            if time.time() - started > a.budget:
                db.commit()
                raise SystemExit(75)
            batch = rows[offset:offset + 16]
            seqs, sizes, token_counts = [], [], []
            for pid, h in batch:
                body = source.execute('select body from texts where paper_id=?', (pid,)).fetchone()[0]
                text = zlib.decompress(body).decode()
                windows, tokens = all_windows(emb.tok, text)
                if not windows:
                    raise RuntimeError(f'empty ready text: {pid}')
                seqs.extend(windows)
                sizes.append(len(windows))
                token_counts.append(tokens)
            vectors, _ = emb.embed(seqs)
            at = 0
            for (pid, h), size, tokens in zip(batch, sizes, token_counts):
                value = vectors[at:at + size].mean(0, dtype=np.float32).astype(np.float16)
                at += size
                if not np.isfinite(value).all():
                    raise RuntimeError(f'non-finite whole-paper mean: {pid}')
                db.execute('insert or replace into vectors values(?,?,?,?,?,?)', (pid, 'whole_paper', h, value.tobytes(), size, tokens))
            db.commit()
            n += len(batch)
            if n % 400 < 16:
                C.log(stage='whole_paper_progress', shard=a.shard, done=n, seconds=round(time.time() - t0), batch_windows=len(seqs))
        source.close()
    db.commit()
    C.log(stage='gpu_complete', shard=a.shard, counts=dict(db.execute('select kind,count(*) from vectors group by kind')))
    db.close()
    (a.run / 'vectors' / f'complete-{a.shard:03d}.json').write_text(dump(dict(at=C.now())))


def export(a):
    """Export every linked row and validate every stored coordinate before atomic replacement."""
    import orjson
    run = a.run
    db = ro(run / 'inputs.sqlite')
    info = {k: json.loads(v) for k, v in db.execute('select key,value from meta')}
    ab_hash = dict(db.execute('select paper_id,text_hash from abstracts'))
    statuses, body_hash = {}, {}
    for source in sorted((run / 'texts').glob('texts-*.sqlite')):
        with ro(source) as d:
            has_flags = 'flags' in {r[1] for r in d.execute('pragma table_info(texts)')}
            query = 'select paper_id,text_hash,status,' + ('flags' if has_flags else "'{}'") + ' from texts'
            for pid, h, status, flags in d.execute(query):
                if pid in statuses:
                    raise RuntimeError(f'duplicate extraction ID: {pid}')
                proof = json.loads(flags or '{}')
                if status == 'ready' and (proof.get('source_admission_version') != M.ADMISSION_VERSION
                        or not proof.get('article_scope', {}).get('admitted')):
                    status = 'pending_source_admission_review'
                statuses[pid], body_hash[pid] = status, h
    vectors, metadata = {}, []
    for source in sorted((run / 'vectors').glob('vectors-*.sqlite')):
        with ro(source) as d:
            metadata.append(dict(d.execute('select key,value from meta')))
            for pid, kind, h, v, chunks, tokens in d.execute('select * from vectors'):
                if kind == 'whole_paper' and statuses.get(pid) != 'ready':
                    continue  # retain the checkpoint; never export a held source
                expected = ab_hash.get(pid) if kind == 'abstract' else body_hash.get(pid)
                if h != expected:
                    raise RuntimeError(f'stale text hash: {pid}/{kind}')
                value = np.frombuffer(v, dtype=np.float16)
                if value.shape != (768,) or not np.isfinite(value).all():
                    raise RuntimeError(f'invalid vector: {pid}/{kind}')
                if (pid, kind) in vectors:
                    raise RuntimeError(f'duplicate vector: {pid}/{kind}')
                vectors[pid, kind] = (v, chunks, tokens)
    out = a.csv_dir
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / 'papers.csv.partial'
    counts = Counter()
    universities = set()
    with tmp.open('w', newline='') as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        rows = db.execute('select paper_id,title,amount_ai,year,lab,department,university,PI,copy_path from papers order by year,paper_id')
        for row in rows:
            pid = row[0]
            r = dict(zip(BASE, row[:8]))
            for kind, field in [('abstract', 'abstract_vector'), ('whole_paper', 'whole_paper_vector')]:
                val = vectors.get((pid, kind))
                r[field] = orjson.dumps(np.frombuffer(val[0], dtype=np.float16), option=orjson.OPT_SERIALIZE_NUMPY).decode() if val else ''
            r['vector'] = r['abstract_vector']  # preserve the previous CSV column's definition
            r['abstract_status'] = 'embedded' if r['abstract_vector'] else ('pending_embedding' if pid in ab_hash else 'abstract_unavailable')
            r['whole_paper_status'] = 'embedded' if r['whole_paper_vector'] else (statuses.get(pid, 'pending_extraction' if row[8] else 'full_text_unavailable'))
            if r['whole_paper_status'] == 'ready':
                r['whole_paper_status'] = 'pending_embedding'
            val = vectors.get((pid, 'whole_paper'))
            r['whole_paper_chunks'], r['whole_paper_tokens'] = (val[1], val[2]) if val else ('', '')
            writer.writerow(r)
            universities.update(json.loads(r['university']))
            counts['with_ai_score'] += bool(r['amount_ai'])
            counts['rows'] += 1
            counts['abstract_' + r['abstract_status']] += 1
            counts['whole_paper_' + r['whole_paper_status']] += 1
    db.close()
    if any('pending' in k for k in counts) and not a.allow_pending:
        tmp.unlink()
        raise RuntimeError(f'Embedding work remains; completed CSV preserved: {dict(counts)}')
    csv.field_size_limit(sys.maxsize)
    with tmp.open(newline='') as f:
        for row in csv.DictReader(f):
            assert row['vector'] == row['abstract_vector']
            for kind, field in [('abstract', 'abstract_vector'), ('whole_paper', 'whole_paper_vector')]:
                expected = vectors.get((row['paper_id'], kind))
                if expected:
                    restored = np.asarray(orjson.loads(row[field]), dtype=np.float16)
                    assert restored.shape == (768,) and restored.tobytes() == expected[0]
                else:
                    assert not row[field]
    # Keep the previous completed CSV and manifest until the new files pass validation.
    gz = out / 'papers.csv.gz.partial'
    with tmp.open('rb') as src, gzip.open(gz, 'wb', compresslevel=1) as dst:
        import shutil
        shutil.copyfileobj(src, dst, 4 << 20)
    with gzip.open(gz, 'rb') as f:
        while f.read(4 << 20):
            pass
    tmp.replace(out / 'papers.csv')
    gz.replace(out / 'papers.csv.gz')
    manifest = dict(info, exported_utc=C.now(), rows=counts['rows'], universities=len(universities),
                    papers_with_ai_score=counts['with_ai_score'], papers_missing_ai_score=counts['rows'] - counts['with_ai_score'],
                    papers_with_vector=counts['abstract_embedded'], papers_missing_vector=counts['rows'] - counts['abstract_embedded'],
                    papers_with_abstract_vector=counts['abstract_embedded'], papers_with_whole_paper_vector=counts['whole_paper_embedded'],
                    vector_text_kind='abstract', vector_alias='vector equals abstract_vector',
                    coverage=dict(counts), vector_model=MODEL, vector_dimension=768,
                    model_metadata=metadata, run=str(run), csv_bytes=(out / 'papers.csv').stat().st_size,
                    validation='Every vector dimension, finite value and all float16 coordinates read back bit-for-bit. Text hashes checked. Gzip integrity checked.',
                    complete_for_available_text=not any('pending' in k for k in counts))
    C.atomic_write(out / 'manifest.json', lambda path: path.write_text(json.dumps(manifest, indent=2) + '\n'))
    readme = (
        'Lab-paper AI scores and SPECTER2 abstract / whole-paper embeddings\n\n'
        f"papers.csv and papers.csv.gz contain {counts['rows']:,} current native lab-linked papers from 2016-2025.\n"
        f"Abstract embeddings: {counts['abstract_embedded']:,}. Whole-paper embeddings: {counts['whole_paper_embedded']:,}.\n\n"
        'Columns paper_id, title, amount_ai, year, lab, department, university, PI retain their meanings.\n'
        'Affiliation columns are aligned JSON arrays. amount_ai is the existing detector-v3 main-body passage share (0-1); blank means unavailable.\n'
        'abstract_vector: the 768 raw numerical CLS coordinates of title [SEP] abstract, canonical 512-token input limit.\n'
        'vector: an identical alias of abstract_vector, preserving the earlier column definition.\n'
        'whole_paper_vector: 768 raw numerical coordinates, the unweighted float32 mean of CLS vectors over EVERY 510-token window of the whole document, stored float16.\n'
        'All PDF pages / XML sections, references and appendices are included. No page, character or chunk cap. Final short windows are retained.\n'
        'Model: allenai/specter2_base with allenai/specter2 proximity adapter; exact revisions and GPU/batch settings are in manifest.json.\n'
        'This whole-document aggregation is our method; SPECTER2 itself has a 512-token input limit.\n'
        'abstract_status / whole_paper_status state embedded, unavailable, title mismatch, or extraction failure. Missing vectors are blank; no invented text or title-only substitute is used.\n'
        'whole_paper_chunks / whole_paper_tokens record complete document token coverage.\n\n'
        'Every numerical coordinate was read back bit-for-bit to its stored float16 value; input hashes, 768 dimensions, finite values and gzip integrity were checked.\n'
        f"Run data and provenance: {run}\n"
        'Previous completed CSV, gzip, manifest and README are preserved as *.before-wholepaper-20261204.\n'
        'The old location catalog describes the previous export; the current vector provenance is in the run SQLite stores and manifest.json.\n'
    )
    C.atomic_write(out / 'README.txt', lambda path: path.write_text(readme))
    C.log(stage='export_complete', **counts, complete_for_available_text=manifest['complete_for_available_text'])


def pending_gpu_shards(run, nshards):
    """Recheck actual input hashes: a completion marker may predate newly recovered abstracts."""
    expected = {}
    with ro(run / 'inputs.sqlite') as d:
        expected.update({(pid, 'abstract'): h for pid, h in d.execute('select paper_id,text_hash from abstracts')})
    for source in sorted((run / 'texts').glob('texts-*.sqlite')):
        with ro(source) as d:
            expected.update({(pid, 'whole_paper'): h for pid, h in d.execute("select paper_id,text_hash from texts where status='ready'")})
    done = {}
    for source in sorted((run / 'vectors').glob('vectors-*.sqlite')):
        with ro(source) as d:
            done.update({(pid, kind): h for pid, kind, h in d.execute('select paper_id,kind,text_hash from vectors')})
    return sorted({shard_of(pid, nshards) for (pid, kind), h in expected.items() if done.get((pid, kind)) != h})


def advance(a):
    """Continue the finite batch; recheck late sources before replacing the completed CSV."""
    phase = os.environ.get('WHOLE_PHASE', 'extract')
    markers = a.run / ('texts' if phase == 'extract' else 'vectors')
    present = len(list(markers.glob('complete-*.json')))
    script = Path(__file__).with_name('wholepaper.slurm')
    common = ['sbatch', '--parsable', '--partition=all', '--cpus-per-task=2', '--mem=16G', '--time=00:59:00',
              '--exclude=node302,node014,node805,node808', '--export=ALL', '--chdir=' + str(P.CODE)]

    def wait_for_workers(label):
        job = subprocess.check_output(common + ['--job-name=specter2-whole-control', '--begin=now+5minutes',
                                      '--output=' + str(a.run / 'logs/control-%j.out'), str(script), 'advance'], text=True).strip()
        C.log(stage='waiting', phase=label, completed=present, total=a.of, controller=job)

    def submit_gpu(shards):
        env = dict(os.environ, WHOLE_PHASE='gpu')
        gpu_job = subprocess.check_output(common + ['--job-name=specter2-whole-gpu', '--account=mltheory',
                                          '--gres=' + os.environ.get('WHOLE_GPU_GRES', 'gpu:a5000:1'),
                                          '--cpus-per-task=4', '--mem=24G', '--array=' + ','.join(map(str, shards)) + '%' + str(a.of),
                                          '--output=' + str(a.run / 'logs/gpu-%A_%a.out'), str(script), 'gpu'], env=env, text=True).strip()
        controller = subprocess.check_output(common + ['--job-name=specter2-whole-control', '--dependency=afterany:' + gpu_job,
                                             '--output=' + str(a.run / 'logs/control-%j.out'), str(script), 'advance'], env=env, text=True).strip()
        (a.run / 'GPU_JOBS.json').write_text(dump(dict(gpu=gpu_job, controller=controller)))
        C.log(stage='gpu_submitted', gpu=gpu_job, controller=controller, shards=shards)

    # Old extraction completion markers certify token coverage, not article
    # admission. Rescreen them before any new full-document export.
    unreviewed = []
    for shard in range(a.of):
        marker = a.run / 'texts' / f'complete-{shard:03d}.json'
        if marker.exists() and json.loads(marker.read_text()).get('source_admission_version') != M.ADMISSION_VERSION:
            unreviewed.append(shard)
    if unreviewed:
        env = dict(os.environ, WHOLE_PHASE='extract')
        for shard in unreviewed:
            (a.run / 'texts' / f'complete-{shard:03d}.json').unlink()
        worker = subprocess.check_output(common + ['--job-name=specter2-whole-extract',
            '--array=' + ','.join(map(str, unreviewed)) + '%' + str(a.of),
            '--output=' + str(a.run / 'logs/source-admission-%A_%a.out'), str(script), 'extract'], env=env, text=True).strip()
        controller = subprocess.check_output(common + ['--job-name=specter2-whole-control',
            '--dependency=afterany:' + worker, '--output=' + str(a.run / 'logs/control-%j.out'),
            str(script), 'advance'], env=env, text=True).strip()
        C.log(stage='source_admission_submitted', worker=worker, controller=controller, shards=unreviewed)
        return

    if present < a.of:
        active = subprocess.run(['squeue', '--noheader', '--name', 'specter2-whole-' + phase, '--format=%i'], capture_output=True, text=True, check=True).stdout.strip()
        if not active:
            (a.run / 'FAILED.json').write_text(dump(dict(phase=phase, complete=present, expected=a.of, at=C.now())))
            raise RuntimeError(f'{phase}: only {present}/{a.of} completion markers, no active workers; see job logs')
        wait_for_workers(phase)
        return
    if phase == 'extract':
        recover(a)
        submit_gpu(range(a.of))
        return
    wait_file = os.environ.get('WHOLE_WAIT_FILE')
    if wait_file and not Path(wait_file).exists():
        active = subprocess.run(['squeue', '--noheader', '--name', 'specter2-abstract-recovery', '--format=%i'], capture_output=True, text=True, check=True).stdout.strip()
        if not active:
            raise RuntimeError('The required abstract lookup has stopped without a completion marker; preserve the old CSV and inspect its logs.')
        wait_for_workers('abstract_recovery')
        return
    pending = pending_gpu_shards(a.run, a.of)
    if pending:
        for shard in pending:
            (a.run / 'vectors' / f'complete-{shard:03d}.json').unlink(missing_ok=True)
        submit_gpu(pending)
        return
    for name in ('papers.csv', 'papers.csv.gz', 'manifest.json', 'README.txt'):
        original = a.csv_dir / name
        backup = a.csv_dir / (name + '.before-wholepaper-20261204')
        if original.exists() and not backup.exists():
            os.link(original, backup)
    export(a)
    (a.run / 'COMPLETE.json').write_text(dump(dict(at=C.now(), csv=str(a.csv_dir / 'papers.csv'))))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage', choices=['prepare', 'extract', 'recover', 'gpu', 'export', 'advance'])
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--csv-dir', type=Path, required=True)
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--of', type=int, default=1)
    ap.add_argument('--allow-pending', action='store_true', help='export a clearly marked partial checkpoint')
    ap.add_argument('--budget', type=int, default=2900)
    ap.add_argument('-j', '--workers', type=int, default=4)
    a = ap.parse_args()
    if not 0 <= a.shard < a.of:
        ap.error('require 0 <= shard < of')
    globals()[a.stage](a)


if __name__ == '__main__':
    main()
