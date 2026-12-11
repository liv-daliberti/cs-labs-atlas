"""Stage 11: evidence-backed code discovery for every current unique lab paper.

atlas paper-code status SCHOOL [--write]
atlas paper-code queue SCHOOL [--pi NAME] [--limit 50]
atlas paper-code record SCHOOL REVIEW.json

This tool never fetches a URL. Research uses the existing access-aware tools;
record verifies local source bytes before appending a decision to the store.
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from datetime import datetime, timezone
from urllib.parse import quote, urlsplit, urlunsplit

import atlas_paths as P

RESOLVED = {'found', 'not_found', 'not_applicable'}
STATUSES = RESOLVED | {'blocked'}
CODE_HOSTS = {'github.com', 'gitlab.com', 'bitbucket.org', 'codeberg.org', 'sourceforge.net', 'huggingface.co'}
URL = re.compile(r'https?://[^\s<>"\']+')


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def web_url(value):
    parts = urlsplit(value)
    if parts.scheme not in ('https', 'http') or not parts.hostname or parts.username or parts.password:
        raise ValueError(f'expected a public http(s) URL: {value!r}')
    return value


def candidates(value, explicit=False):
    """Candidates only: a URL in metadata never certifies a paper/code match."""
    result = set()
    if isinstance(value, dict):
        for key, child in value.items():
            # Appointment/author evidence and bibliographies are not code links.
            if key in ('appointment', 'authorship', 'byline', 'byline_school', 'identity'):
                continue
            result.update(candidates(child, explicit or key.lower() in ('code', 'code_url', 'repository', 'repository_url', 'software')))
    elif isinstance(value, list):
        for child in value:
            result.update(candidates(child, explicit))
    elif isinstance(value, str):
        for match in URL.findall(value):
            match = match.rstrip('.,;)]}')
            parts = urlsplit(match)
            if not parts.hostname or parts.username or parts.password:
                continue
            bits = [b for b in parts.path.split('/') if b]
            if explicit or (parts.hostname.lower() in CODE_HOSTS and len(bits) >= 2 and bits[0] not in ('search', 'topics', 'collections')):
                result.add(urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip('/'), parts.query, '')))
    return sorted(result)


def inventory(school):
    path = P.data('lab_papers.jsonl.gz', school)
    if not path.is_file():
        return None, dict(path=str(path), available=False)
    before = path.stat()
    papers = {}
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            row = json.loads(line)
            key = row.get('work') or row.get('oa')
            if not key or not row.get('pi'):
                raise ValueError('native paper lacks a work/OpenAlex key or PI')
            identity = {k: row.get(k) for k in ('work', 'oa', 'doi', 'title', 'year')}
            if key not in papers:
                papers[key] = dict(paper=key, **identity, pis=set(), candidate_urls=set(), identities=set(), landing=row.get('landing'))
            item = papers[key]
            item['pis'].add(row['pi'])
            item['candidate_urls'].update(candidates(row))
            item['identities'].add(digest(identity))
    after = path.stat()
    if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, after.st_size):
        raise ValueError('paper inventory changed during read; retry after the build')
    for item in papers.values():
        item['pis'] = sorted(item['pis'])
        item['candidate_urls'] = sorted(item['candidate_urls'])
        # Excludes membership: a new lab for the same paper reuses the research.
        item['fingerprint'] = digest(sorted(item.pop('identities')))
    return papers, dict(path=str(path), available=True, mtime_ns=after.st_mtime_ns, bytes=after.st_size,
                        inventory_sha256=digest({k: (v['fingerprint'], v['pis']) for k, v in papers.items()}))


def db_path(school):
    return P.store(school) / 'paper-code.sqlite'


def signature(path):
    return [path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None


def progress(school):
    """Cheap report read for dashboards; stale measurements receive no credit."""
    path = P.school_part(school, 'reports') / 'paper-code-summary.json'
    if not path.is_file():
        return dict(gate='unmeasured', summary=None)
    result = json.loads(path.read_text())
    source = result['source']
    expected = [source['mtime_ns'], source['bytes']] if source['available'] else None
    if (signature(P.data('lab_papers.jsonl.gz', school)) != expected
            or signature(db_path(school)) != result.get('review_signature')):
        return dict(gate='stale', summary=None, measured_at=result['measured_at'])
    return {k: v for k, v in result.items() if k not in ('papers', 'labs')}


def cells(result):
    summary = result.get('summary')
    if summary is None:
        label = 'stale' if result['gate'] == 'stale' else 'unmeasured'
        return {'Code searched (papers)': label, 'Code found (papers)': label}
    total = summary['papers']
    return {'Code searched (papers)': f"{summary['searched']:,}/{total:,}",
            'Code found (papers)': f"{summary['found']:,}/{total:,}"}


def reviews(school):
    path = db_path(school)
    if not path.exists():
        return {}
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=30) as db:
        # The latest review for this identity wins; previous reviews remain auditable.
        return {(key, fp): json.loads(payload) for key, fp, payload in db.execute(
            'select paper, fingerprint, payload from reviews order by id')}


def evidence(entry):
    """Retain the original bytes in SQLite, so the record outlives a scratch file."""
    web_url(entry['url'])
    raw = Path(entry['file']).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != entry['sha256']:
        raise ValueError('evidence sha256 does not match the source file')
    if not entry.get('quote') or entry['quote'] not in raw.decode('utf-8', 'replace'):
        raise ValueError('evidence quote must occur literally in the UTF-8 source file')
    return {k: entry[k] for k in ('url', 'sha256', 'quote')}, raw


def validate_review(review, paper):
    if review.get('fingerprint') != paper['fingerprint']:
        raise ValueError('review fingerprint is missing or stale; use the current queue')
    status = review.get('status')
    if status not in STATUSES:
        raise ValueError(f'status must be one of {sorted(STATUSES)}')
    if not review.get('reviewed_by') or not review.get('note'):
        raise ValueError('reviewed_by and a research note are required')
    sources, blobs = [], {}
    for source in review.get('evidence', []):
        item, raw = evidence(source)
        sources.append(item)
        blobs[item['sha256']] = raw
    if not sources:
        raise ValueError('every outcome requires captured source evidence')
    searches = review.get('searches') or []
    for search in searches:
        web_url(search['url'])
        if not search.get('query') or not search.get('outcome') or search.get('route') not in ('paper', 'project', 'github', 'web'):
            raise ValueError('search requires route, URL, query, and outcome')
    if status == 'not_found' and not {'paper', 'github', 'web'} <= {s['route'] for s in searches}:
        raise ValueError('not_found requires paper/project inspection, GitHub search and wider web search (routes paper, github, web)')
    repositories = review.get('repositories') or []
    if status == 'found' and not repositories:
        raise ValueError('found requires at least one evidenced repository or code archive')
    if status != 'found' and repositories:
        raise ValueError('only a found outcome may contain confirmed repositories')
    for repo in repositories:
        web_url(repo['url'])
        if repo.get('relationship') not in ('official', 'author', 'third_party'):
            raise ValueError('repository relationship must be official, author or third_party')
        source = next((s for s in sources if s['sha256'] == repo.get('evidence_sha256')), None)
        if not source or repo['url'] not in source['quote']:
            raise ValueError('repository URL must occur in its cited evidence quote')
        if not repo.get('match_basis'):
            raise ValueError('repository requires match_basis explaining the exact paper association')
    return dict(review, evidence=sources, recorded_at=now()), blobs


def record_many(school, entries):
    """Validate one bounded batch against one current inventory; append atomically."""
    entries = list(entries)
    if not entries:
        return []
    papers, source = inventory(school)
    payloads, all_blobs = [], {}
    for review in entries:
        if papers is None or review.get('paper') not in papers:
            raise ValueError('review paper is outside the current native inventory')
        payload, blobs = validate_review(review, papers[review['paper']])
        payloads.append(payload)
        all_blobs.update(blobs)
    if signature(P.data('lab_papers.jsonl.gz', school)) != [source['mtime_ns'], source['bytes']]:
        raise ValueError('paper inventory changed during batch validation; retry')
    path = db_path(school)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path, timeout=30) as db:
        db.execute('create table if not exists sources (sha256 text primary key, raw blob not null)')
        db.execute('create table if not exists reviews (id integer primary key, paper text not null, fingerprint text not null, payload text not null)')
        db.executemany('insert or ignore into sources values (?, ?)', all_blobs.items())
        db.executemany('insert into reviews(paper, fingerprint, payload) values (?, ?, ?)',
                       [(p['paper'], p['fingerprint'], json.dumps(p, ensure_ascii=False)) for p in payloads])
    return payloads


def record(school, review):
    return record_many(school, [review])[0]


def counts(items):
    states = collections.Counter(p['status'] for p in items)
    total = len(items)
    resolved = sum(states[s] for s in RESOLVED)
    return dict(papers=total, searched=resolved, found=states['found'], not_found=states['not_found'],
                not_applicable=states['not_applicable'], blocked=states['blocked'],
                pending=states['pending'], candidates=states['candidate'],
                open=total-resolved, search_share=resolved/total if total else None,
                code_share=states['found']/total if total else None)


def compute(school):
    papers, source = inventory(school)
    if papers is None:
        return dict(school=school, stage=11, measured_at=now(), gate='unmeasured', source=source, review_signature=signature(db_path(school)),
                    summary=None, labs={}, papers={})
    review_signature = signature(db_path(school))
    decisions = reviews(school)
    if signature(db_path(school)) != review_signature:
        raise ValueError('code reviews changed during read; retry')
    reviewed_keys = {key for key, _ in decisions}
    labs = collections.defaultdict(list)
    for item in papers.values():
        review = decisions.get((item['paper'], item['fingerprint']))
        item['status'] = review['status'] if review else 'candidate' if item['candidate_urls'] else 'pending'
        item['review'] = review
        item['stale_review'] = not review and item['paper'] in reviewed_keys
        for pi in item['pis']:
            labs[pi].append(item)
    pis = P.data('pis.json', school)
    if pis.exists():
        for pi in json.loads(pis.read_text()):
            labs.setdefault(pi['pi'], [])
    summary = counts(list(papers.values()))
    return dict(school=school, stage=11, measured_at=now(), gate='pass' if summary['papers'] and not summary['open'] else 'fail',
                source=source, review_signature=review_signature, summary=summary,
                labs={pi: counts(items) for pi, items in sorted(labs.items())}, papers=papers)


def gate_findings(school):
    result = compute(school)
    summary = result['summary']
    if summary is None:
        return ['paper-code: no current native paper inventory'], dict(paper_code=result)
    bad = []
    if not summary['papers']:
        bad.append('paper-code: empty inventory; no paper search denominator')
    if summary['open']:
        bad.append(f"paper-code: {summary['open']:,}/{summary['papers']:,} papers still pending, candidate or blocked")
    return bad, dict(paper_code={k: v for k, v in result.items() if k not in ('papers', 'labs')})


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False, encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
        temporary = stream.name
    os.replace(temporary, path)


def write(result):
    dest = P.school_part(result['school'], 'reports')
    atomic_json(dest / 'paper-code.json', result)
    atomic_json(dest / 'paper-code-summary.json', {k: v for k, v in result.items() if k != 'papers'})
    lines = ['# Stage 11 — paper code', '', f"Measured {result['measured_at']}; status: {result['gate']}.", '',
             'Search completion counts found, not found after research, and evidenced not applicable. Blocked searches remain open.', '',
             '| PI lab | Papers | Searched | Code found | Not found | N/A | Blocked | Open |',
             '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for pi, c in result['labs'].items():
        lines.append('| ' + ' | '.join([pi.replace('|', '\\|')] + [str(c[k]) for k in (
            'papers', 'searched', 'found', 'not_found', 'not_applicable', 'blocked', 'open')]) + ' |')
    (dest / 'STAGE-11.md').write_text('\n'.join(lines) + '\n')


def queue(result, pi=None, limit=50):
    output = []
    for item in result['papers'].values():
        if item['status'] in RESOLVED or (pi and pi not in item['pis']):
            continue
        query = f'"{item.get("title") or item.get("doi") or item["paper"]}" code'
        output.append(dict(item, search_urls=dict(
            github='https://github.com/search?type=repositories&q=' + quote(query),
            web='https://www.google.com/search?q=' + quote(query))))
        if len(output) >= limit:
            break
    return output


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', choices=('status', 'queue', 'record'))
    ap.add_argument('school')
    ap.add_argument('review', nargs='?', type=Path)
    ap.add_argument('--write', action='store_true', help='write per-paper JSON and per-lab Stage 11 report')
    ap.add_argument('--pi')
    ap.add_argument('--limit', type=int, default=50)
    args = ap.parse_args(argv)
    if args.limit < 1:
        ap.error('--limit must be positive')
    if args.school == 'all':
        if args.action != 'status':
            ap.error('all is supported only for status')
        import school_config
        for school in school_config.keys():
            result = compute(school)
            if args.write:
                write(result)
            print(json.dumps({k: result[k] for k in ('school', 'gate', 'summary')}, ensure_ascii=False), flush=True)
        return 0
    if args.action == 'record':
        if not args.review:
            ap.error('record requires REVIEW.json')
        record(args.school, json.loads(args.review.read_text()))
    result = compute(args.school)
    if args.write or args.action == 'record':
        write(result)
    output = queue(result, args.pi, args.limit) if args.action == 'queue' else {k: v for k, v in result.items() if k != 'papers'}
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
