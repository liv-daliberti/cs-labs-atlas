"""Reconcile every new NTU target claim to its finite identity and original authorship.

Mechanical reconciliation supplements the independently signed named-person
reviews. It does not approve new identifiers or modify source metadata.
Run with the native private overlay routed through the stock bootstrap.
"""
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import zlib

import atlas_paths as P
from pihier import common, papers, periods, publisher_issue_dates

ROOT = P.SCRATCH / 'ntu-stage5-finish-20261208'
ATTEMPT=os.environ.get('NTU_STAGE5_ATTEMPT','native-04')
assert re.fullmatch(r'native-\d{2}',ATTEMPT)
OUT = ROOT / ATTEMPT
HERE = Path(__file__).parent


def read(path):
    path = Path(path)
    if path.name.endswith('.jsonl.gz'):
        return [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
    if path.name.endswith('.gz'):
        return json.loads(gzip.decompress(path.read_bytes()))
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def original_paths(value, out):
    if isinstance(value, dict):
        h = value.get('sha256')
        if isinstance(h, str) and re.fullmatch('[0-9a-f]{64}', h):
            for key in ('artifact', 'path', 'original_source_file', 'source_file'):
                path = value.get(key)
                if isinstance(path, str) and Path(path).is_absolute():
                    out[h].add(path)
        for item in value.values():
            original_paths(item, out)
    elif isinstance(value, list):
        for item in value:
            original_paths(item, out)


def main():
    reference = runpy.run_path(str(HERE.parent / 'seu-stage5-close-20261208/check_new_identifier_claims.py'))
    atom = reference['atom']
    seal = read(OUT / 'input-seal.json')
    native = read(OUT / 'output-receipt.json')
    assert sha(OUT / 'input-seal.json') == native['input_seal_sha256']
    for entry in native['outputs'].values():
        assert sha(entry['path']) == entry['sha256']
    packet = read(HERE / 'new29-source-packet.json')
    five = read(HERE / 'final-five-source-packet.json')
    signed_path=HERE/'independent-reviews/new29-source-review.json'
    assert sha(signed_path)=='70776b0ed19f65dddae8c7affeb1c6b548ef4a39be6ee411fea803679ae4784b'
    signed={r['pi']:r for r in read(signed_path)['cases']}
    native_bindings=read(P.data('identity-bindings-school.json','ntu'))
    for case in packet['cases']:
        assert native_bindings[case['pi']]==case['binding']
        encoded=json.dumps(case['binding'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        assert hashlib.sha256(encoded).hexdigest()==signed[case['pi']]['binding_sha256_canonical_json']
    cases = {r['pi']:r for r in packet['cases'] + five['cases']}
    pi = {r['pi']:r for r in read(native['outputs']['pis.json']['path'])}
    old = read(seal['baseline']['lab_papers.jsonl.gz']['path'])
    old_atoms = {atom(r) for r in old}
    allrows = read(native['outputs']['lab_papers.jsonl.gz']['path'])
    additions = [r for r in allrows if r['pi'] in cases and atom(r) not in old_atoms]
    wanted = {r['oa'] for r in additions if r.get('oa', '').startswith('https://openalex.org/')}
    originals = collections.defaultdict(list)
    store = P.data('pi-works.sqlite', 'ntu')
    with sqlite3.connect(store.as_uri() + '?mode=ro', uri=True) as db:
        for wid in sorted(wanted):
            for body, in db.execute('select body from works where id=?', (wid,)):
                originals[wid].append((dict(path=str(store), table='works', id=wid, compressed_sha256=hashlib.sha256(body).hexdigest()), json.loads(zlib.decompress(body))))
    sweep = P.data('openalex-sweep.sqlite', 'ntu')
    with sqlite3.connect(sweep.as_uri() + '?mode=ro', uri=True) as db:
        for year, page, body in db.execute('select year,page,body from pages order by year,page'):
            rows = json.loads(zlib.decompress(body))
            if isinstance(rows, dict):
                rows = rows['results']
            for row in rows:
                if row['id'] in wanted:
                    originals[row['id']].append((dict(path=str(sweep), table='pages', year=year, page=page, compressed_sha256=hashlib.sha256(body).hexdigest()), row))
    declared = collections.defaultdict(set)
    for logical in ('census-overrides-school.json', 'pi-publication-lists.json', 'identity-bindings-school.json'):
        path = P.data(logical, 'ntu')
        if path.is_file():
            original_paths(read(path), declared)
    original_paths(list(pi.values()), declared)
    original_paths(packet, declared)
    original_paths(five, declared)
    needed = set()
    for row in additions:
        app = row.get('appointment') or {}
        evidence = [app['listing']] if app.get('listing') else [e for p in pi[row['pi']].get('periods', []) if p.get('id') == app.get('periodId') for e in p.get('evidence') or []]
        needed.update(e['sha256'] for e in evidence if e.get('sha256'))
    proofs = reference['source_proofs'](needed, declared, seal)
    dblp = {}
    for path in (P.data('dblp-dump-persons.json.gz'), P.data('dblp-dump-persons-school.json.gz', 'ntu')):
        if path.is_file():
            dblp.update(read(path).get('persons', {}))
    profiles=[]
    for case in packet['cases']:
        for review in case['binding'].get('whole_bibliography_reviews',[]):
            ref=review['complete_profile']
            assert sha(ref['path'])==ref['sha256']
            source=read(ref['path'])
            actual=dblp[source['pid']]
            assert all(actual.get(k)==source.get(k) for k in ('pubs','names','affiliations'))
            profiles.append(dict(pi=case['pi'],pid=source['pid'],complete_profile=ref,entries=len(actual.get('pubs',[])),exact_scientific_fields=True))
    assert len(profiles)==8 and sum(r['entries'] for r in profiles)==486
    publication_lists=read(P.data('pi-publication-lists.json','ntu'))
    five_names={r['pi'] for r in five['cases']}
    ctx = common.Ctx('ntu', here=Path(seal['overlay']))
    ctx.pis, ctx.pid0, ctx.dblp_persons = list(pi.values()), pi, dict(persons=dblp)
    papers.venue_tables(ctx)
    ctx.inst, ctx.aff = 'https://openalex.org/' + common.INST['ntu'], re.compile(common.AFF['ntu'], re.I)
    checks = []
    for row in additions:
        name, failures = row['pi'], []
        binding = cases[name]['binding']
        au = row.get('authorship') or {}
        aid, wid = au.get('author_id'), row.get('oa')
        finite = wid in binding.get('openalex_work_scope', {}).get(aid, [])
        titles = {common.norm_title(pub.get('title')) for pid in binding.get('dblp', []) for pub in dblp[pid].get('pubs', [])}
        approved_profile = common.norm_title(row.get('title')) in titles
        own_titles = {common.norm_title(pub.get('title')) for pub in publication_lists.get(name, [])} if name in five_names else set()
        exact_owned = common.norm_title(row.get('title')) in own_titles
        if not (finite or approved_profile or exact_owned):
            failures.append('No exact approved finite author/work pair, approved complete-profile title, or personally owned exact title')
        matches = []
        for ref, work in originals.get(wid, []):
            for pos, author in enumerate(work.get('authorships') or []):
                projection = dict(position=author.get('author_position'), raw_name=author.get('raw_author_name'), author_id=(author.get('author') or {}).get('id'), institutions=[i.get('display_name') for i in author.get('institutions') or []], raw_affiliations=author.get('raw_affiliation_strings') or [])
                if projection == {k:au.get(k) for k in projection}:
                    matches.append((ref, work, pos, author))
        # Same original may occur in both retained stores; preserve receipts but
        # collapse exact scientific duplicates when judging author ambiguity.
        unique = {}
        for match in matches:
            work = dict(match[1])
            work.pop('relevance_score', None)
            key = (json.dumps(work, sort_keys=True), match[2])
            unique.setdefault(key, match)
        groups = reference['source_position_groups'](list(unique.values()))
        own, rawchecks = False, []
        for ref, work, pos, author in matches:
            scoped = common.school_scope_work(work, 'ntu')
            via = papers._authorship_school_via(scoped, scoped['authorships'][pos], ctx.inst, ctx.aff, school='ntu')
            own = own or bool(via)
            rawchecks.append(dict(source=ref, original_work_sha256=hashlib.sha256(json.dumps(work,sort_keys=True).encode()).hexdigest(), author_index=pos, author=author, own_school_via=via))
        if len(groups) != 1:
            failures.append('Original authorship does not select one unambiguous identity/work group: ' + str(len(groups)))
        datecheck = dict(pass_=False)
        if matches:
            work = matches[0][1]
            date, by = papers.venue_version_date(work, ctx.dblp_venue[name], ctx)
            date, by = publisher_issue_dates.resolve(ctx, name, work, date, by)
            year = int(date[:4]) if by else work.get('publication_year')
            datecheck = dict(date=date, dated_by=by, year=year, pass_=date == row.get('date') and by == row.get('dated_by') and year == row.get('year'))
        if not datecheck['pass_']:
            failures.append('Native date/year cannot be replayed from retained original and ordinary source rules')
        ap = reference['appointment'](row, pi[name], own, proofs, periods)
        failures += ap['failures']
        via = au.get('school_via') or []
        if papers.direct_via(via) and matches and via != rawchecks[0]['own_school_via'][:3]:
            failures.append('Claimed individual school basis differs from original target authorship')
        checks.append(dict(pi=name, claim={k:row.get(k) for k in reference['ATOM']}, identity=row.get('identity'), finite_pair=finite, approved_complete_dblp_profile_title=approved_profile, exact_owned_title=exact_owned, original_authorships=rawchecks, individual_ntu_affiliated=own, other_school_route=not own, date_check=datecheck, appointment_check=ap, failures=failures))
    result = dict(school='ntu', mechanical_only=True, input_seal_sha256=sha(OUT/'input-seal.json'), native_output_receipt_sha256=sha(OUT/'output-receipt.json'), target_people=len(cases), new_target_claims=len(checks), all_new_target_claims_checked=len(checks)==len(additions), checks=checks, failures=[dict(pi=r['pi'],claim=r['claim'],failures=r['failures']) for r in checks if r['failures']])
    result['pass'] = not result['failures']
    result['exact_approved_profiles']=profiles
    result['independent_review_sha256']=sha(signed_path)
    (OUT/'new-claims-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'checks'}),flush=True)
    assert result['pass'], 'Every new target claim needs exact reviewed scope and replayed original/calendar evidence'


if __name__ == '__main__':
    main()
