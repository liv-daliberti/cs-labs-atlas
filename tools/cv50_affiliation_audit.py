"""Conservative qualification of CV50 source observations before native admission.

An available original paper takes precedence over noisy affiliation metadata.
Automated PDF recoveries require explicit numeric author/affiliation bindings in
layout-preserved text. Unmarked multi-institution author boxes stay held.
"""
import collections
import copy
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

import atlas_paths as P
import cv50_recovery as R
from cv50_pdf_batch import ARTIFACT, marker_tie
from dblp_recover import bare_key
from pihier.common import AFF, INST, norm_title
from pihier.names import Name

DEST = R.OUT / 'qualified-inputs'
MANUAL = {2, 12, 19, 21, 30, 33, 42, 44, 50}


def qualify(row, case, documents):
    """Return a qualified source row or a named hold; native gates still apply."""
    result = copy.deepcopy(row)
    names = list(case['pi_record']['names'])
    nm = Name(names)
    names += [name for name in row.get('byline') or [] if nm.match(name)]
    if documents:
        for doc in documents:
            text = doc['text']
            arxiv = re.search(r'/(\d{4}[.]\d{4,5})(?:v1)?[.]pdf', doc.get('url') or '')
            if arxiv and row.get('year') and row['year'] - (2000 + int(arxiv[1][:2])) >= 4:
                continue
            title = norm_title(row['title'])
            if title not in norm_title(text[:1800]):
                continue
            header = re.split(r'(?im)^[ \t]*abstract\b', text, maxsplit=1)[0]
            how, quotes, _ = marker_tie(header, names, case['school'])
            if not how and doc.get('manual'):
                how, quotes = 'reviewed_publisher_marker', doc['evidence']['quotes']
                result['evidence']['cv50_binding_review'] = {key: doc['evidence'].get(key)
                                                             for key in ('reviewed_by', 'reviewed_on', 'why', 'how')}
            if how:
                result['evidence'].update(how=how, quotes=quotes, url=doc['url'], pdf_sha256=doc['sha256'],
                                          source_file=doc['source_file'], cv50_affiliation_audit='explicit_original_binding')
                if arxiv:
                    result['evidence']['arxiv'] = arxiv[1]
                return result, 'explicit_original_binding'
        return None, 'original_pdf_pi_school_binding_unconfirmed'
    ev = row['evidence']
    if ev.get('basis') != 'openalex_authorship':
        return None, 'original_pdf_binding_required'
    work = ev.get('openalex_work') or {}
    scoped = R.school_scope_work(work, case['school'])
    for author in scoped.get('authorships') or []:
        raw_name = author.get('raw_author_name') or (author.get('author') or {}).get('display_name') or ''
        if not nm.match(raw_name):
            continue
        raw = author.get('raw_affiliation_strings') or []
        if raw and not any(re.search(AFF[case['school']], value, re.I) for value in raw):
            continue
        ties = R._authorship_school_via(scoped, author, 'https://openalex.org/' + INST[case['school']],
                                        re.compile(AFF[case['school']], re.I), school=case['school'])
        if ties:
            result['evidence']['cv50_affiliation_audit'] = 'structured_pi_authorship'
            return result, 'structured_pi_authorship'
    return None, 'structured_pi_school_binding_unconfirmed'


def canonical_source_identifier(row, kind):
    """A lab-page fallback ID uses the native labpage namespace."""
    if kind == 'labpage' and not row['evidence'].get('oa') and row['key'].startswith('owned:'):
        original = row['key']
        if not re.fullmatch(r'owned:[0-9a-f]{40}', original):
            raise ValueError('Invalid original CV50 source key')
        row['key'] = 'labpage:' + original.split(':', 1)[1]
        row['evidence'].setdefault('cv50_reference', original)
    return row


def main():
    DEST.mkdir(exist_ok=True)
    cases = R.packets()
    documents = collections.defaultdict(list)
    texts = {}

    def document(rank, key, title, file, url, sha, evidence=None):
        valid = file.exists() and not ARTIFACT.search(url) and hashlib.sha256(file.read_bytes()).hexdigest() == sha
        if valid and sha not in texts:
            try:
                info = subprocess.run(['pdfinfo', str(file)], capture_output=True, text=True, timeout=10, check=True).stdout
                pages = re.search(r'^Pages:\s+(\d+)', info, re.M)
                texts[sha] = (subprocess.run(['pdftotext', '-f', '1', '-l', '1', '-layout', str(file), '-'],
                                             capture_output=True, text=True, timeout=10, check=True).stdout
                              if pages and int(pages[1]) >= 2 else '')
            except (subprocess.SubprocessError, OSError):
                texts[sha] = ''
        doc = dict(text=texts.get(sha, '') if valid else '', url=url, sha256=sha, source_file=str(file),
                   manual=valid and rank in MANUAL and bool((evidence or {}).get('reviewed_by')), evidence=evidence)
        for ident in [('key', bare_key(key)), ('title', norm_title(title))]:
            if doc not in documents[rank, ident]:
                documents[rank, ident].append(doc)

    for file in sorted((R.OUT / 'pdfs').glob('[0-9][0-9].json')):
        value = json.loads(file.read_text()); rank = value['rank']
        for item in value.get('attempts') or []:
            if item.get('sha256'):
                document(rank, item['key'], item['title'], R.OUT / 'pdfs' / (item['sha256'] + '.pdf'),
                         item['url'], item['sha256'])
    for file in sorted((R.OUT / 'primary').glob('[0-9][0-9].json')):
        value = json.loads(file.read_text()); ev = value.get('evidence') or {}
        if not ev.get('source_file'):
            continue
        p = next(p for p in cases if p['rank'] == value['rank'])
        ref = next(r for r in p['shortlist']['candidates'] if norm_title(r['title']) == norm_title(value['title']))
        document(p['rank'], ref['key'], ref['title'], Path(ev['source_file']), ev['url'], ev['pdf_sha256'], ev)
    decisions = []; files = {}
    for school in sorted({p['school'] for p in cases}):
        for kind in ('dblp', 'labpage'):
            source = P.data(kind + '-recovered.jsonl.gz', school, root=R.OUT / 'inputs-before-affiliation-audit', layout='flat')
            kept = []
            for line in gzip.open(source, 'rt'):
                row = json.loads(line)
                p = next(p for p in cases if p['school'] == school and p['pi'] == row['pi'])
                key = row['dblp_key' if kind == 'dblp' else 'key']
                docs = documents[p['rank'], ('key', bare_key(key))] + documents[p['rank'], ('title', norm_title(row['title']))]
                result, reason = qualify(row, p, docs)
                decisions.append(dict(rank=p['rank'], school=school, pi=row['pi'], kind=kind, key=key, title=row['title'],
                                      qualified=result is not None, reason=reason,
                                      original_row_sha256=hashlib.sha256(line.encode()).hexdigest()))
                if result:
                    kept.append(canonical_source_identifier(result, kind))
            target = P.data(kind + '-recovered.jsonl.gz', school, root=DEST, layout='flat')
            target.parent.mkdir(parents=True, exist_ok=True)
            with P.gzip_text(target) as f:
                for row in kept:
                    f.write(json.dumps(row, ensure_ascii=False) + '\n')
            files[school + '/' + kind] = dict(sha256=hashlib.sha256(target.read_bytes()).hexdigest(), rows=len(kept))
    manifest = dict(version=1, tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), files=files, decisions=decisions)
    (DEST / 'qualification.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(total=len(decisions), qualified=sum(d['qualified'] for d in decisions),
                         reasons=dict(collections.Counter(d['reason'] for d in decisions))), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
