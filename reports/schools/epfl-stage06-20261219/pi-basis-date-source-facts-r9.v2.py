"""Read bibliographic author/advisor/type/issue fields for the full R9 basis class."""
import hashlib
import json
import re
import runpy
import sqlite3

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
OUT = BASE / 'pi-basis-student-date-source-facts.r9.v2.json'
H = runpy.run_path(str(BASE / 'recall_evidence.py'))
# Extend the original-byte lookup to every registered capture store, read only.
for _name in ('relation-captures.sqlite', 'cs-related-captures.sqlite', 'thesis-captures.sqlite', 'few-students-captures.sqlite', 'gap-captures.sqlite', 'listings-captures.sqlite'):
    _path = P.data(_name, 'epfl')
    if _path.is_file() and _path.resolve() not in {_p.resolve() for _p, _, _ in H['connections']}:
        _conn = sqlite3.connect(_path.resolve().as_uri() + '?mode=ro', uri=True)
        _tables = {x[0] for x in _conn.execute("select name from sqlite_master where type='table'")}
        H['connections'].append((_path, _conn, _tables))
FIELDS = ('dc.contributor.author', 'dc.contributor.advisor', 'dc.date.issued', 'dc.type', 'dc.identifier.doi', 'dc.identifier.uri', 'dc.title')


def metadata_objects(obj):
    if isinstance(obj, dict):
        if isinstance(obj.get('metadata'), dict):
            yield obj
        for key, value in obj.items():
            if key not in ('metadata', 'abstract', 'description'):
                yield from metadata_objects(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from metadata_objects(value)


def natural_name(value):
    parts = value.split(',', 1)
    return (parts[1].strip() + ' ' + parts[0].strip()) if len(parts) == 2 else value


def values(metadata, key):
    return [x['value'] for x in metadata.get(key, []) if isinstance(x, dict) and isinstance(x.get('value'), str)]


def exact_field_quotes(text, key):
    out = []
    for match in re.finditer(re.escape(json.dumps(key)) + r'\s*:', text):
        tail = text[match.end():]
        leading = len(tail) - len(tail.lstrip())
        try:
            _, end = json.JSONDecoder().raw_decode(tail[leading:])
        except (json.JSONDecodeError, ValueError):
            continue
        out.append(text[match.start():match.end() + leading + end])
    return out


def main():
    assert not OUT.exists(), 'Preserve attempts'
    inv = json.loads((BASE / 'pi-basis-student-date-class.r9.json').read_text())
    assert inv['binds'] == R.bindings('epfl')
    result = []
    for case in inv['cases']:
        matches = []
        attempts = []
        for source in case['pi_basis_relation']['sources']:
            url, sha = source.get('url'), source.get('sha256')
            version = H['original'](url, sha)
            if not version:
                attempts.append(dict(url=url, sha256=sha, status='helper_original_unrecovered_not_absence'))
                continue
            raw = version['raw']
            assert hashlib.sha256(raw).hexdigest() == sha
            try:
                doc = json.loads(raw)
            except (ValueError, UnicodeError):
                attempts.append(dict(source=H['summary'](version), status='not_JSON_bibliographic_source_requires_individual_metadata_review'))
                continue
            text = raw.decode('utf-8')
            for obj in metadata_objects(doc):
                metadata = obj['metadata']
                authors = values(metadata, 'dc.contributor.author')
                advisers = values(metadata, 'dc.contributor.advisor')
                names = [case['name']] + case['R9_native_member'].get('aliases', [])
                if not any(R.name_match(natural_name(a), n) for a in authors for n in names):
                    continue
                if not any(R.name_match(natural_name(a), case['pi']) for a in advisers):
                    continue
                dates = values(metadata, 'dc.date.issued')
                years = sorted({int(x[:4]) for x in dates if re.match(r'^\d{4}', x)})
                subset = {key: metadata[key] for key in FIELDS if key in metadata}
                candidate_quotes = {key: exact_field_quotes(text, key) for key in subset}
                selected_quotes = {}
                for key, entries in subset.items():
                    selected_quotes[key] = [q for q in candidate_quotes[key] if json.loads(q.split(':', 1)[1]) == entries]
                    assert selected_quotes[key], (case['pi'], case['name'], key)
                matches.append(dict(source=H['summary'](version), source_record_id=obj.get('uuid') or obj.get('id'), bibliographic_metadata=subset, metadata_sha256=hashlib.sha256(json.dumps(subset, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest(), exact_field_quotes=selected_quotes, issue_years=years, qualification='Only listed bibliographic fields inspected. Same original structured item binds author, advisor, type and issue date. An issue year is not a degree-conferral date, programme interval or capture-year membership point.'))
        result.append(dict(pi=case['pi'], name=case['name'], student=case['student'], native_basis_years=case['pi_basis_relation'].get('years'), matched_metadata=matches, attempts=attempts, exact_mutation_approved=False))
        print(json.dumps(dict(pi=case['pi'], name=case['name'], issue_years=[m['issue_years'] for m in matches], unresolved=not bool(matches)), ensure_ascii=False))
    OUT.write_text(json.dumps(dict(school='epfl', status='full_class_bibliographic_source_facts_not_decisions', binds=inv['binds'], cases=result, scientific_inputs_changed=False), indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
