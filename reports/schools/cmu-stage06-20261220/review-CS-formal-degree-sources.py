"""Read-only grouped source recovery and academic metadata extraction; not approval."""
import argparse
import datetime
import gzip
import hashlib
import json
import re
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P
import student_recall as R


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def bind(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def academic_fields(raw):
    if raw.lstrip().startswith(b'%PDF'):
        return dict(disposition='PDF_not_inspected_metadata_only_hold')
    try:
        text = raw.decode('utf-8')
        encoding = 'strict_UTF8'
    except UnicodeDecodeError:
        text = raw.decode('latin1')
        encoding = 'latin1_fallback'
    soup = BeautifulSoup(text, 'html.parser')
    for node in soup.select('script,style,noscript,header,footer,nav,head'):
        node.decompose()
    rendered = R.norm_text(soup.get_text(' ', strip=True))
    # Report front matter is academic metadata. Stop before research paragraphs.
    stops = [m.start() for m in re.finditer(r'\bKeywords?\s*:|\bAbstract\b\s*[:.]', rendered, re.I)]
    if stops:
        prefix = rendered[:min(stops)].strip()
    else:
        # No broad text fallback: a missing safe metadata boundary is a hold.
        labels = list(re.finditer(r'\b(?:Ph\.?\s*D\.?|Master.?s?|M\.?\s*S\.?|B\.?\s*S\.?)\s+(?:Thesis|Dissertation)\b', rendered, re.I))
        if not labels:
            return dict(disposition='no_safe_formal_degree_metadata_boundary', encoding=encoding)
        end = labels[0].end()
        tail_date = re.match(r'\s*(?:,\s*)?(?:January|February|March|April|May|June|July|August|September|October|November|December)?\s*20\d{2}', rendered[end:], re.I)
        if tail_date:
            end += tail_date.end()
        prefix = rendered[:end]
    if len(prefix) > 2200:
        return dict(disposition='metadata_boundary_too_long_manual_hold', encoding=encoding)
    label_matches = re.findall(r'\b(?:Ph\.?\s*D\.?|Master.?s?|M\.?\s*S\.?|B\.?\s*S\.?)\s+(?:Thesis|Dissertation)(?:\s+Proposal)?\b', prefix, re.I)
    role = None
    if any(re.match(r'Ph', label, re.I) for label in label_matches):
        role = 'phd' if any('proposal' in label.lower() for label in label_matches) else 'phd_alumnus'
    elif any(re.match(r'Master|M\.?\s*S', label, re.I) for label in label_matches):
        role = 'masters_alumnus'
    elif any(re.match(r'B\.?\s*S', label, re.I) for label in label_matches):
        role = 'undergrad'
    printed_dates = re.findall(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+(?:\d{1,2},?\s+)?(?:19|20)\d{2}\b', prefix, re.I)
    years = sorted({int(re.search(r'(?:19|20)\d{2}', date)[0]) for date in printed_dates})
    if not years:
        years = sorted({int(v) for v in re.findall(r'\b((?:19|20)\d{2})\b', prefix)})
    committee = None
    match = re.search(r'\bThesis\s+Committee\s*:', rendered, re.I)
    if match:
        tail = rendered[match.start():]
        # The post-abstract committee section contains names/roles. End at admin head/dean.
        stop = re.search(r'\b(?:Head,|Dean,|Dean of|Department Head|Interim Dean)', tail, re.I)
        committee = tail[:stop.start()].strip() if stop else tail[:1200].strip()
        if len(committee) > 1200:
            committee = None
    chairs = []
    if committee:
        previous = re.sub(r'^Thesis\s+Committee\s*:\s*', '', committee, flags=re.I)
        start = 0
        for chair in re.finditer(r'\((Co[-\s]?)?(?:C\s*hair|Advis[oe]r)(?:\s*,[^)]*)?\)', previous, re.I):
            name = previous[start:chair.start()].strip(' ,;')
            chairs.append(dict(literal_name=name, literal_role=chair[0]))
            start = chair.end()
    original_rendered = R.norm_text(R.page_text(raw))
    quotes = [prefix] + ([committee] if committee else [])
    quote_checks = [dict(quote=quote, exact_rendered_original_match=R.norm_text(quote) in original_rendered)
                    for quote in quotes]
    return dict(disposition='formal_metadata_extracted_requires_source_judgment', encoding=encoding,
                literal_academic_front_matter=prefix, literal_degree_labels=label_matches,
                neutral_role=role, printed_academic_dates=printed_dates,
                printed_year_candidates=years, literal_committee_metadata=committee,
                literal_chair_cochair_fields=chairs, chair_field_includes_explicit_Advisor_CoAdvisor=True, ordinary_committee_not_adviser=True,
                quote_checks=quote_checks,
                qualification='Academic issue/thesis metadata event only; not programme start/span, unique conferral, repository capture time or current role. Only literal Chair/Co-Chair/Advisor/Co-Advisor may support an adviser event; ordinary committee membership is not personal advising.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    assert args.out.resolve().is_relative_to(P.SCRATCH.resolve()) and not args.out.exists()
    students_path, pis_path = P.data('students.json', 'cmu'), P.data('pis.json', 'cmu')
    native = json.loads(students_path.read_text())
    cases, refs = [], {}
    for pi, members in native.items():
        for member in members:
            relevant = []
            for index, relation in enumerate(member.get('relations') or []):
                for source in relation.get('sources') or []:
                    url, sha = source.get('url') or '', source.get('sha256')
                    if not sha or not (source.get('kind') == 'phd_thesis' or
                                       ('reports-archive.adm.cs.cmu.edu' in url and '/abstracts/' in url)):
                        continue
                    refs.setdefault(sha, set()).add(url)
                    relevant.append(dict(relation_index=index, source=source))
            if relevant:
                cases.append(dict(pi=pi, person=member['person'], name=member['name'],
                                  before_native=member, before_native_sha256=digest(member), source_refs=relevant))
    print('BOUNDED_SCOPE', len(cases), 'cases', len(refs), 'source hashes', flush=True)
    originals, failures, seen = {}, [], set()
    stores = []
    for name, *_ in P.DATA_FILES:
        if not name.endswith('captures.sqlite'):
            continue
        for path in [P.data(name, 'cmu'), P.data(name, 'cmu', root=P.ROOT, layout='school')]:
            if path.exists() and path.resolve() not in seen:
                stores.append(path.resolve())
                seen.add(path.resolve())
    priorities = ['relation-captures.sqlite', 'cs-related-captures.sqlite', 'labpage-captures.sqlite', 'school-captures.sqlite']
    stores.sort(key=lambda path: priorities.index(path.name) if path.name in priorities else len(priorities))
    for path in stores:
        if len(originals) == len(refs):
            break
        print('READ_ONLY_STORE', path.name, 'remaining', len(refs) - len(originals), flush=True)
        with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as con:
            con.row_factory = sqlite3.Row
            for table, in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', table):
                    continue
                columns = [r[1] for r in con.execute('PRAGMA table_info(' + table + ')')]
                bodies = [c for c in ['content', 'raw_zlib', 'body'] if c in columns]
                if 'sha256' not in columns or not bodies:
                    continue
                missing = sorted(set(refs) - set(originals))
                for offset in range(0, len(missing), 150):
                    chunk = missing[offset:offset + 150]
                    marks = ','.join('?' for _ in chunk)
                    for row in con.execute('SELECT * FROM ' + table + ' WHERE sha256 IN (' + marks + ')', chunk):
                        values = dict(row)
                        sha = values['sha256']
                        if sha in originals:
                            continue
                        raw = None
                        decoder = None
                        for col in bodies:
                            blob = values.get(col)
                            if blob is None:
                                continue
                            blob = blob.encode() if isinstance(blob, str) else blob
                            attempts = [('raw', blob)]
                            for label, fn in [('zlib', zlib.decompress), ('gzip', gzip.decompress)]:
                                try:
                                    attempts.append((label, fn(blob)))
                                except (ValueError, OSError, EOFError, zlib.error):
                                    pass
                            found = next(((label, value) for label, value in attempts
                                          if hashlib.sha256(value).hexdigest() == sha), None)
                            if found:
                                decoder, raw = found
                                break
                        if raw is None:
                            failures.append(dict(store=str(path), table=table, sha256=sha,
                                                 disposition='no_exact_raw_zlib_gzip_hash_match'))
                            continue
                        receipt = {k: v for k, v in values.items() if k not in bodies + ['text', 'blocks_json']
                                   and not isinstance(v, bytes)}
                        receipt.update(store=str(path), table=table, decoded_from=decoder,
                                       exact_original_sha256_verified=True)
                        originals[sha] = dict(sha256=sha, urls=sorted(refs[sha]), original_receipt=receipt,
                                              academic_metadata=academic_fields(raw))
    output = dict(school='cmu', reviewer='codex-epfl-v2-recall-review-20261220',
                  reviewed_on=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  native_binding=bind(students_path), PI_binding=bind(pis_path),
                  counts=dict(native_members=sum(map(len, native.values())), formal_source_member_cases=len(cases),
                              unique_source_hashes=len(refs), exact_originals_recovered=len(originals)),
                  sources=originals, cases=cases, recovery_failures=failures,
                  missing_original_hashes=sorted(set(refs) - set(originals)),
                  extraction_only_not_scientific_or_mutation_approval=True,
                  scientific_native_identity_or_audit_writes=False,
                  no_abstract_method_mathematics_full_thesis_or_PDF_inspection=True)
    args.out.write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    print('OUTPUT', args.out, hashlib.sha256(args.out.read_bytes()).hexdigest(), output['counts'], flush=True)


if __name__ == '__main__':
    main()
