"""Exact SNU preservation with narrowly source-proved normalization/corrections."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('prior_preservation', Path(__file__).resolve().parents[1] / 'four-schools-integrate-20261208/preservation.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
_module = base._module


def listing_normalization(original, current):
    """The entire literal old rank survives in the identical hashed quote."""
    a, b = original['listing'], current['listing']
    if original['pi'] != current['pi'] or b.get('rank') != 'ladder':
        return False
    literal = a.get('rank') or ''
    ranks = {'교수', '부교수', '조교수', '연구 부주임, 교수', '학생 부주임, 부교수', '학생 부주임, 조교수'}
    if literal not in ranks or literal not in a.get('quote', ''):
        return False
    ignored = {'rank', 'emeritus', 'visiting'}
    if {k: v for k, v in a.items() if k not in ignored} != {k: v for k, v in b.items() if k not in ignored}:
        return False
    return all(a.get(k, False) is False and b.get(k, False) is False for k in ('emeritus', 'visiting'))


def paper_correction(original, decision, persons, native, pages, report):
    """No generic exemption: require the exact reviewed claim and original record."""
    if original != decision['original'] or decision['pid'] not in native[original['pi']]['dblp']:
        return None
    pubs = {p['key']: p for p in persons[decision['pid']]['pubs']}
    if not all(k in pubs for k in decision['keys']):
        return None
    records = [pubs[k] for k in decision['keys']]
    if not all(base._title(p['title']) == base._title(original['title']) for p in records):
        return None
    if decision['reason'] == 'venue_before_window':
        if not (len(records) == 2 and {p['type'] for p in records} == {'article', 'inproceedings'}
                and {p['year'] for p in records} == {2014}
                and any('10.1109/icdm.2014.78' in p['dois'] for p in records)):
            return None
    elif decision['reason'] == 'one_page_conference_abstract':
        pub = records[0]
        samples = report.get('notPaperSamples', {}).get('conference_abstract', [])
        if not (len(records) == 1 and pub['year'] == original['year'] == 2024
                and original['doi'] in pub['dois'] and pages.get(pub['key']) == '614'
                and any(s['pi'] == original['pi'] and s.get('oa') == original['oa']
                        and s.get('doi') == original['doi'] and s.get('type') == 'conference-abstract' for s in samples)):
            return None
    else:
        return None
    return dict(decision, original_dblp_records=records,
                page_literals={k: pages[k] for k in decision['keys'] if k in pages})


def compare(before, after, persons_path):
    result = base.compare(before, after, persons_path)
    missing = result['missing']
    F = _module()
    pis = F.read(after / 'pis.json')
    native = {p['pi']: p for p in pis}
    normalized = []
    for encoded in list(missing.get('pi_listing_facts', [])):
        old = json.loads(encoded)
        matches = [dict(pi=old['pi'], listing=l) for l in native[old['pi']]['listings']
                   if listing_normalization(old, dict(pi=old['pi'], listing=l))]
        if len(matches) == 1:
            normalized.append(dict(before=old, after=matches[0], proof='Identical source URL, SHA, calendar year and literal quote; the complete literal rank remains in that quote. Only ladder category and explicit false flags normalize.'))
            missing['pi_listing_facts'].remove(encoded)
    reviewed = F.read(Path(__file__).with_name('source-corrections.json'))
    pages_path = Path(reviewed['pages']['path'])
    assert hashlib.sha256(pages_path.read_bytes()).hexdigest() == reviewed['pages']['sha256']
    pages = json.load(gzip.open(pages_path, 'rt'))['pages']
    persons = json.load(gzip.open(persons_path, 'rt'))['persons']
    report = F.read(after / 'report.json')
    corrected, permitted_ids = [], set()
    for encoded in list(missing.get('lab_paper_claims', [])):
        original = json.loads(encoded)
        proofs = [p for d in reviewed['papers'] if (p := paper_correction(original, d, persons, native, pages, report))]
        if len(proofs) == 1:
            proof = proofs[0]
            corrected.append(proof)
            missing['lab_paper_claims'].remove(encoded)
            for kind in ('oa', 'doi', 'work'):
                if original.get(kind):
                    permitted_ids.add((original['pi'], kind, original[kind]))
    for encoded in list(missing.get('lab_paper_edition_identifiers', [])):
        row = json.loads(encoded)
        if (row['pi'], row['kind'], row['identifier']) in permitted_ids:
            missing['lab_paper_edition_identifiers'].remove(encoded)
    result['missing'] = {k: v for k, v in missing.items() if v}
    result['source_supported_listing_normalizations'] = normalized
    result['source_supported_paper_exclusions'] = corrected
    return result
