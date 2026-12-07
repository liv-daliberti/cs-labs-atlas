"""Complete admitted atomic PI/calendar/name/anchor/member/paper/link sets for private guards."""
import gzip
import json


def read(path):
    if path.name.endswith('.jsonl.gz'):
        return [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
    return json.loads(path.read_text())


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def facts(folder):
    pis = read(folder / 'pis.json')
    students = read(folder / 'students.json')
    papers = read(folder / 'lab_papers.jsonl.gz')
    return dict(
        pis={r['pi'] for r in pis},
        pi_role_facts={encoded({k: r.get(k) for k in ('pi', 'personIds', 'rank', 'title', 'departments', 'piBasis', 'lab')}) for r in pis},
        pi_period_facts={encoded(dict(pi=r['pi'], period=p)) for r in pis for p in r.get('periods') or []},
        pi_listing_facts={encoded(dict(pi=r['pi'], listing=s)) for r in pis for s in r.get('listings') or []},
        pi_after_move_listing_facts={encoded(dict(pi=r['pi'], listing=s)) for r in pis for s in r.get('listingsAfterMove') or []},
        pi_names={encoded(dict(pi=r['pi'], name=n)) for r in pis for n in r.get('names') or []},
        pi_anchors={encoded(dict(pi=r['pi'], kind=k, identifier=v)) for r in pis for k in ('dblp', 'orcid', 'reviewedOpenAlex') for v in r.get(k) or []},
        student_rows={encoded(dict(pi=pi, **s)) for pi, members in students.items() for s in members},
        lab_paper_claims={encoded({k: r.get(k) for k in ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date')}) for r in papers},
        lab_paper_edition_identifiers={encoded(dict(pi=r['pi'], kind=k, identifier=e[k])) for r in papers for e in [r] + (r.get('editions') or []) for k in ('work', 'oa', 'doi') if e.get(k)},
        student_paper_claims={encoded(r) for r in read(folder / 'student_papers.jsonl.gz')},
    )
