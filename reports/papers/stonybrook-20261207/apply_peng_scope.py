"""Extend positive mixed-profile scope only through exact official ECE bibliography titles."""
import gzip
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
from cs_related_candidates import school_test
from pihier.common import ndoi, norm_title
from pihier.names import Name

OUT = Path(os.environ['STONYBROOK_REPORT'])


def main():
    pages = [p for p in json.load(gzip.open(OUT / 'peng-owned-publications.json.gz', 'rt'))['pages'] if p['status'] == 200]
    assert len(pages) == 3 and all('Electrical Engineering' in p['text'] for p in pages)
    primary=[(p,norm_title(p['text']),p['text'].lower()) for p in pages]
    bindings_path = P.reviewed_path('identity-bindings-school.json', 'stonybrook', code=OUT.parents[2])
    bindings = json.loads(bindings_path.read_text())
    b = bindings['Peng Zhang']
    assert not b.get('orcid') and b['dblp_orcid_review']['allowed'] == []
    scopes = {aid: set(ws) for aid, ws in b['openalex_work_scope'].items()}
    matched = {}
    at_school = school_test('stonybrook')
    for filename, wrapped in [('openalex-source-works.jsonl.gz', False), ('all-years-api-source-works.jsonl.gz', True)]:
        for line in gzip.open(OUT / filename, 'rt'):
            record = json.loads(line)
            if wrapped and record['pi'] != 'Peng Zhang':
                continue
            w = record['record'] if wrapped else record
            title = norm_title(w.get('title') or '')
            doi=ndoi(w.get('doi'))
            sources = [p for p,normalized,lower in primary if (len(title) >= 30 and title in normalized) or (doi and doi in lower)]
            if not sources:
                continue
            for a in w.get('authorships', []):
                aid = (a.get('author') or {}).get('id')
                if not aid or not at_school(a) or not Name(['Peng Zhang']).match(a.get('raw_author_name') or ''):
                    continue
                scopes.setdefault(aid, set()).add(w['id'])
                source = sources[0]
                matched[(aid, w['id'])] = dict(work=w['id'], author_id=aid, title=w['title'],
                    original_work_sha256=hashlib.sha256(json.dumps(w, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                    evidence=dict(url=source['url'], sha256=source['sha256'], quote=w['title']))
    expected = {'https://openalex.org/W7167472163', 'https://openalex.org/W7171559736'}
    assert expected <= {wid for aid, wid in matched}, 'Both original power-engineering papers must have exact primary corroboration'
    # Preserve the original frozen author/work pairs even where the live
    # provider now returns a different author fragment for the same DOI.
    for r in map(json.loads,gzip.open(OUT/'native-baseline.jsonl.gz','rt')):
        if r['pi']!='Peng Zhang' or r.get('oa') not in expected:continue
        aid=r['authorship']['author_id'];doi=ndoi(r.get('doi'))
        source=next(p for p,normalized,lower in primary if doi and doi in lower)
        scopes.setdefault(aid,set()).add(r['oa'])
        matched.setdefault((aid,r['oa']),dict(work=r['oa'],author_id=aid,title=r['title'],
            baseline_native_row_sha256=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
            evidence=dict(url=source['url'],sha256=source['sha256'],quote=r['title']),
            basis='Exact DOI on official Electrical Engineering publication record corroborates this original frozen byline and work pair; provider fragment changes do not erase the original identity proof. Publication dates and all other guards remain unchanged.'))
    b['openalex_work_scope'] = {aid: sorted(ws) for aid, ws in sorted(scopes.items())}
    b['openalex'] = sorted(set(b['openalex']) | set(scopes))
    b['openalex_scope_primary_evidence'] = list(matched.values())
    b['openalex_scope_reason'] = 'Mixed ECE/AMS provider profile: positive work ownership only by exact official ECE bibliography DOI/title or independently correlated original bibliography; no unscoped ORCID or author-cluster trust.'
    bindings_path.write_text(json.dumps(bindings, indent=1, ensure_ascii=False) + '\n')
    co_path = P.reviewed_path('census-overrides-school.json', 'stonybrook', code=OUT.parents[2])
    co = json.loads(co_path.read_text())
    co['Peng Zhang']['mixed_openalex'] = sorted(set(co['Peng Zhang']['mixed_openalex']) | set(scopes))
    co_path.write_text(json.dumps(co, indent=1, ensure_ascii=False) + '\n')
    (OUT / 'peng-work-scope-review.json').write_text(json.dumps(dict(pi='Peng Zhang', expected_originals_preserved=sorted(expected), exact_primary_matches=list(matched.values())), indent=2) + '\n')
    print('Exact official ECE bibliography matches', len(matched), 'scoped author IDs', len(scopes))


if __name__ == '__main__':
    main()
