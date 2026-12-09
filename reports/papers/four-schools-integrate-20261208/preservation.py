"""Preserve every admitted fact except exact source-proved R-PAP-26 publication redatings."""
import gzip
import importlib.util
import json
from pathlib import Path
import unicodedata


def _module():
    source = Path(__file__).resolve().parents[3] / 'reports/schools/seu-stage5-close-20261208/positive_facts.py'
    spec = importlib.util.spec_from_file_location('positive_facts', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _title(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.lower()) if c.isalnum())


def compare(before, after, persons_path):
    module = _module()
    old, new = module.facts(before), module.facts(after)
    missing = {k: set(old[k] - new[k]) for k in old if old[k] - new[k]}
    papers = module.read(after / 'lab_papers.jsonl.gz')
    persons = json.load(gzip.open(persons_path, 'rt'))['persons']
    native = {r['pi']: r for r in module.read(after / 'pis.json')}
    corrected = []
    for encoded in sorted(missing.get('lab_paper_claims', [])):
        original = json.loads(encoded)
        matches = [r for r in papers if all(r.get(k) == original.get(k)
                   for k in ('pi', 'work', 'oa', 'doi', 'title'))]
        if len(matches) != 1:
            continue
        current = matches[0]
        basis = current.get('dated_by') or {}
        if not (basis.get('oa_date') == original['date'] and basis.get('venue_year') == current['year']
                and current['date'] == str(current['year']) and basis.get('dblp_key')):
            continue
        pubs = [(pid, pub) for pid in native[current['pi']]['dblp'] if pid in persons
                for pub in persons[pid]['pubs'] if pub['key'] == basis['dblp_key']]
        if len(pubs) != 1:
            continue
        pid, pub = pubs[0]
        if pub['year'] != current['year'] or _title(pub['title']) != _title(current['title']):
            continue
        corrected.append(dict(pi=current['pi'], oa=current.get('oa'), doi=current.get('doi'),
                              title=current['title'], before_year=original['year'], before_date=original['date'],
                              after_year=current['year'], after_date=current['date'], rule='R-PAP-26',
                              owned_dblp_pid=pid, owned_dblp_key=pub['key'], owned_dblp_title=pub['title'],
                              owned_dblp_byline=pub['authors']))
        missing['lab_paper_claims'].remove(encoded)
    return dict(missing={k: sorted(v) for k, v in missing.items() if v},
                source_supported_publication_date_updates=corrected,
                before={k: len(v) for k, v in old.items()}, after={k: len(v) for k, v in new.items()})
