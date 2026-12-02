"""L-code step 1: candidate code-repository links in paper full texts and abstracts (GitHub / GitLab), with the context that decides
whether the link is the authors' own code. Reads the entropy32 sections sqlite files (main + appendix, zlib blobs) of the base run and rounds d1..d4
and the abstracts of the 40-school text store. Writes OUT/repos.sqlite table `links` (one row per paper x repo).

  codedeps_links.py extract      -> links table (resumable per sqlite file)
  codedeps_links.py select       -> choose one own-code repo per paper (score rule), table `own`
"""
import glob
import json
import re
import sqlite3
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

W = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work')
OUT = W / 'ai40-20261130' / 'labrel' / 'codedeps'
ROUNDS = ['entropy32-20261123', 'entropy32-20261123-d1', 'entropy32-20261123-d2', 'entropy32-20261123-d3', 'entropy32-20261123-d4']
URL = re.compile(r'(?:https?://)?(?:www\.)?(github\.com|gitlab\.com)\s?/\s?([A-Za-z0-9][A-Za-z0-9\-_.]{0,38})\s?/\s?([A-Za-z0-9_.\-]{1,100})', re.I)
NOT_OWNER = {'features', 'about', 'pricing', 'topics', 'orgs', 'sponsors', 'marketplace', 'login', 'join', 'settings', 'blog', 'enterprise', 'collections',
             'explore', 'trending', 'search', 'apps', 'readme', 'security', 'site', 'contact', 'sponsors', 'issues', 'pulls'}
OWN_CUES = ['our code', 'our implementation', 'our source', 'our repository', 'our repo', 'our library', 'our toolkit', 'our package', 'our framework',
            'our software', 'our tool', 'our open-source', 'our open source', 'our model', 'our dataset', 'our benchmark', 'we release', 'we released',
            'we open-source', 'we open source', 'we make', 'we made', 'we provide', 'we share', 'we publish', 'we have released', 'we will release',
            'will be released', 'will be made', 'is available', 'are available', 'available at', 'available on', 'available online', 'publicly available',
            'open-source', 'open source', 'source code', 'code and', 'code is', 'code can be', 'code for', 'implementation is', 'implementation of our',
            'reproduc', 'artifact', 'code', 'implementation', 'software', 'scripts', 'notebooks', 'repository', 'github', 'supplementary', 'project page', 'code:', 'code available', 'https://github.com/anonymous']
OTHER_CUES = ['baseline', 'official implementation', 'official code', 'provided by', 'we use the', 'we used the', 'we adopt', 'adopted from', 'based on the code',
              'built on', 'builds on', 'forked from', 'extends the', 'following the implementation', 'implementation of [', 'cite', 'et al', 'pretrained',
              'pre-trained', 'checkpoint', 'we download', 'downloaded from', 'obtained from', 'taken from', 'from the repository of', 'compared with', 'compare with',
              'released by', 'proposed by', 'developed by', 'authors of', 'dataset from', 'data from', 'version of', 'the library', 'library of', 'toolkit of',
              'python package', 'we rely on', 'we employ', 'using the', 'we run', 'run the', 'public implementation', 'their code', 'their implementation', 'code for [', 'code of [', 'image taken from', 'see their', 'taken from']


def norm_repo(host, owner, repo):
    repo = re.sub(r'(\.git|[.,;:)\]}>"\'!?\-_]+)$', '', repo)
    repo = re.sub(r'\.git$', '', repo)
    host, owner = host.lower(), owner.lower()
    if owner in NOT_OWNER or not repo or repo.lower() in {'issues', 'pulls', 'blob', 'tree', 'wiki', 'releases'}:
        return None
    if repo.lower().endswith('.github.io'):
        return None
    return host, owner, repo.lower()


def scan(text, loc, n_chars):
    """-> list of dict(host, owner, repo, pos, loc, ctx_before, ctx_after) for every link in the text (blob of len n_chars)."""
    out = []
    for m in URL.finditer(text):
        r = norm_repo(*m.groups())
        if r is None:
            continue
        out.append(dict(host=r[0], owner=r[1], repo=r[2], pos=m.start() / max(n_chars, 1), loc=loc, abs_pos=m.start(),
                        before=text[max(0, m.start() - 220):m.start()].replace('\n', ' '), after=text[m.end():m.end() + 160].replace('\n', ' ')))
    return out


def one_file(path):
    con = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    rows = []
    for k, main, app in con.execute('select k, main, appendix from sections'):
        for loc, blob in (('main', main), ('appendix', app)):
            if not blob:
                continue
            try:
                t = zlib.decompress(blob).decode('utf8', 'ignore')
            except Exception:
                continue
            if 'github' not in t.lower() and 'gitlab' not in t.lower():
                continue
            for h in scan(t, loc, len(t)):
                h['k'] = k
                rows.append(h)
    con.close()
    return path, rows


def init(db):
    db.executescript('''create table if not exists links (k text, host text, owner text, repo text, loc text, pos real, abs_pos int, before text, after text);
    create index if not exists links_k on links(k);
    create table if not exists done (path text primary key);
    create table if not exists paper (k text primary key, paper_id text, year int, round text);''')


def cmd_extract():
    OUT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(OUT / 'repos.sqlite')
    init(db)
    done = {r[0] for r in db.execute('select path from done')}
    files = [f for r in ROUNDS for f in sorted(glob.glob(str(W / r / 'sections' / 'sections-*.sqlite')))]
    todo = [f for f in files if f not in done]
    print(len(files), 'files', len(todo), 'todo', flush=True)
    with ProcessPoolExecutor(6) as ex:
        for path, rows in ex.map(one_file, todo):
            db.executemany('insert into links values (?,?,?,?,?,?,?,?,?)', [(r['k'], r['host'], r['owner'], r['repo'], r['loc'], r['pos'], r['abs_pos'], r['before'], r['after']) for r in rows])
            db.execute('insert into done values (?)', (path,))
            db.commit()
            print(path.split('/')[-3], path.split('/')[-1], len(rows), flush=True)
    # abstracts of the 40-school text store
    if not db.execute("select 1 from done where path='abstracts'").fetchone():
        a = sqlite3.connect(f'file:{W}/ai40-20261130/emb/texts.sqlite?mode=ro', uri=True)
        n = 0
        for pid, ab in a.execute('select paper_id, abstract from abstracts'):
            if ab and ('github' in ab.lower() or 'gitlab' in ab.lower()):
                for h in scan(ab, 'abstract', len(ab)):
                    db.execute('insert into links values (?,?,?,?,?,?,?,?,?)', (pid.split(':')[-1], h['host'], h['owner'], h['repo'], 'abstract', h['pos'], h['abs_pos'], h['before'], h['after'])); n += 1
        db.execute("insert into done values ('abstracts')"); db.commit(); print('abstract links', n)
    import pandas as pd
    for r in ROUNDS:
        p = pd.read_parquet(W / r / 'papers.parquet', columns=[c for c in ['k', 'paper_id', 'year'] if True])
        db.executemany('insert or ignore into paper values (?,?,?,?)', [(a, b, int(c), r) for a, b, c in zip(p['k'], p['paper_id'], p['year'])])
    db.commit()
    print('links', db.execute('select count(*), count(distinct k) from links').fetchone(), 'papers', db.execute('select count(*) from paper').fetchone())



def _surnames(labs):
    out = set()
    for l in json.loads(labs) if isinstance(labs, str) else list(labs):
        nm = l.split('::')[-1].lower()
        for t in re.split(r'[\s\-.]+', nm)[-1:]:
            if len(t) >= 4:
                out.add(t)
    return out


def score_group(g, title, surnames):
    """g: rows of one (paper, repo). -> (score, features)."""
    f = dict(n=len(g), abstract=any(r['loc'] == 'abstract' for r in g), main=any(r['loc'] == 'main' for r in g))
    near = [(r['before'][-130:] + ' ' + r['after'][:70]).lower() for r in g]
    own = max(sum(c in t for c in OWN_CUES) for t in near)
    oth = max(sum(c in t for c in OTHER_CUES) for t in near)
    pos = min(r['pos'] for r in g)
    toks = {t for t in re.split(r'[^a-z0-9]+', (title or '').lower()) if len(t) >= 4}
    rn = {t for t in re.split(r'[^a-z0-9]+', g[0]['repo']) if len(t) >= 3}
    f.update(own=own, oth=oth, pos=round(pos, 3), name_in_title=bool(toks & rn), owner_is_author=any(s in g[0]['owner'] or s in g[0]['repo'] for s in surnames))
    sc = min(own, 3) * 1.0 - min(oth, 3) * 1.0
    sc += 3.0 * f['abstract'] + (1.0 if pos < 0.15 else 0) + (0.5 if pos > 0.85 else 0) + (1.0 if len(g) >= 2 else 0)
    sc += 1.5 * f['name_in_title'] + 3.0 * f['owner_is_author'] - (1.0 if not (f['main'] or f['abstract']) else 0)
    return sc, f


def cmd_select(threshold=1.0):
    import pandas as pd
    db = sqlite3.connect(OUT / 'repos.sqlite')
    meta = {}
    for r in ROUNDS:
        p = pd.read_parquet(W / r / 'papers.parquet', columns=['k', 'title', 'labs'])
        for k, t, l in zip(p['k'], p['title'], p['labs']):
            meta.setdefault(k, (t, l))
    db.execute('drop table if exists own')
    db.execute('create table own (k text, host text, owner text, repo text, score real, feats text, chosen int, n_candidates int)')
    cur = db.execute('select k, host, owner, repo, loc, pos, before, after from links order by k')
    from itertools import groupby
    rows = []
    for k, grp in groupby(cur, key=lambda r: r[0]):
        g = [dict(zip(['k', 'host', 'owner', 'repo', 'loc', 'pos', 'before', 'after'], r)) for r in grp]
        t, l = meta.get(k, ('', '[]'))
        sur = _surnames(l)
        by = {}
        for r in g:
            by.setdefault((r['host'], r['owner'], r['repo']), []).append(r)
        sc = sorted(((score_group(v, t, sur), key) for key, v in by.items()), key=lambda x: -x[0][0])
        for i, ((s, f), key) in enumerate(sc):
            rows.append((k, *key, s, json.dumps(f), int(i == 0 and s >= threshold), len(sc)))
    db.executemany('insert into own values (?,?,?,?,?,?,?,?)', rows)
    db.commit()
    print('papers with candidates', db.execute('select count(distinct k) from own').fetchone(), 'chosen', db.execute('select count(*) from own where chosen=1').fetchone())


if __name__ == '__main__':
    {'extract': cmd_extract, 'select': cmd_select}[sys.argv[1]]()
