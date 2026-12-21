"""Read-only inventory of source-bound degree dates and mixed native roles."""
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from unittest.mock import patch
import zlib
import atlas_paths as P
from pihier import census, students as S
from pihier.common import Ctx


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


out = Path(os.environ['CMU_DEGREE_INVENTORY_OUT'])
assert out.resolve().is_relative_to(P.SCRATCH.resolve()) and not out.exists()
path = P.data('students.json', 'cmu')
native = json.loads(path.read_text())
cases, refs, kinds = [], {}, collections.Counter()
for pi, members in native.items():
    for member in members:
        roles = ' '.join(member.get('roles') or []).lower()
        mixed = any(x in roles for x in ('phd', 'student')) and any(x in roles for x in ('postdoc', 'faculty'))
        relevant = []
        for index, relation in enumerate(member.get('relations') or []):
            for source in relation.get('sources') or []:
                kinds[source.get('kind') or relation.get('type')] += 1
                url, sha = source.get('url') or '', source.get('sha256')
                if sha and ('api.figshare.com/v2/articles/' in url or '/alumni/' in url or mixed):
                    refs.setdefault(sha, set()).add(url)
                    relevant.append(dict(relation=index, sha256=sha, url=url))
        if relevant:
            cases.append(dict(pi=pi, person=member['person'], name=member['name'], before_native=member,
                              before_native_sha256=digest(member), source_refs=relevant, mixed_global_roles=mixed))
originals, seen = {}, set()
for name, *_ in P.DATA_FILES:
    if not name.endswith('captures.sqlite'):
        continue
    source_path = P.data(name, 'cmu').resolve()
    if not source_path.exists() or source_path in seen:
        continue
    seen.add(source_path)
    with sqlite3.connect(source_path.as_uri() + '?mode=ro', uri=True) as con:
        con.row_factory = sqlite3.Row
        tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        for table in ['captures', 'live']:
            if table not in tables:
                continue
            cols = {r[1] for r in con.execute('pragma table_info(' + table + ')')}
            field = next((f for f in ['content', 'raw_zlib', 'body'] if f in cols), None)
            if not field or 'sha256' not in cols:
                continue
            wanted = sorted(set(refs) - set(originals))
            for i in range(0, len(wanted), 500):
                chunk = wanted[i:i + 500]
                for entry in con.execute('select * from ' + table + ' where sha256 in (' + ','.join('?' for _ in chunk) + ')', chunk):
                    row = dict(entry)
                    if (row.get('status') or row.get('http_status')) != 200 or not row.get(field):
                        continue
                    blob = row[field].encode() if isinstance(row[field], str) else bytes(row[field])
                    bodies = [blob]
                    for decode in [zlib.decompress, gzip.decompress]:
                        try:
                            bodies.append(decode(blob))
                        except (OSError, EOFError, zlib.error):
                            pass
                    raw = next((b for b in bodies if hashlib.sha256(b).hexdigest() == row['sha256']), None)
                    if raw is None:
                        continue
                    receipt = {k: v for k, v in row.items() if k != field and not isinstance(v, bytes)}
                    receipt.update(store=str(source_path), table=table)
                    source = dict(sha256=row['sha256'], receipt=receipt, original_raw_verified=True)
                    try:
                        doc = json.loads(raw)
                    except (ValueError, UnicodeDecodeError):
                        doc = None
                    if isinstance(doc, dict) and isinstance(doc.get('custom_fields'), list):
                        fields = {f.get('name'): f.get('value') for f in doc['custom_fields']}
                        source.update(source_type='structured_repository_degree_record', title=doc.get('title'), authors=doc.get('authors'),
                                      actual_date=fields.get('Date'), degree_name=fields.get('Degree Name'), degree_type=fields.get('Degree Type'),
                                      thesis_department=fields.get('Thesis Department'), advisors=fields.get('Advisor(s)'),
                                      published_date=doc.get('published_date'), timeline=doc.get('timeline'),
                                      literal_degree_fields=[f for f in doc['custom_fields'] if f.get('name') in ['Date', 'Degree Name', 'Degree Type', 'Thesis Department', 'Advisor(s)']])
                    else:
                        source.update(source_type='other_saved_source_requires_person_local_read', raw_bytes=len(raw), referenced_urls=sorted(refs[row['sha256']]))
                    originals[row['sha256']] = source
ctx = Ctx('cmu', out=path.parent)
for step in [census.load, census.reviewed_inputs, census.pi_records, census.index_pis]:
    step(ctx)
with patch('requests.sessions.Session.send', side_effect=RuntimeError('Read-only saved-source inventory')):
    S.gather(ctx)
for case in cases:
    member = ctx.stu.get(case['pi'], {}).get(case['person'])
    case.update(actual_gather_before=member, actual_gather_before_sha256=digest(member) if member else None)
counts = dict(native_members=sum(map(len, native.values())), candidate_members=len(cases), candidate_sources=len(refs),
              recovered_originals=len(originals), structured_degree_records=sum(v['source_type'] == 'structured_repository_degree_record' for v in originals.values()),
              mixed_global_role_candidates=sum(c['mixed_global_roles'] for c in cases))
result = dict(school='cmu', scientific_inputs_changed=False, native_written=False, approval=False,
              native_students_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), cases=cases, sources=originals,
              missing_original_sha256=sorted(set(refs) - set(originals)), all_native_source_kind_counts=dict(kinds), counts=counts,
              qualification='Typed source fields and mismatches are diagnosis, never automatic approval, absence, identity joins or evidence of a continuous programme.')
out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
print(json.dumps(counts))
