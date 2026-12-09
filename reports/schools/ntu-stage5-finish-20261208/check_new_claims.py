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
import census_overrides as CO
import stage_gate as SG
from pihier import census, common, identity, papers, periods, publisher_issue_dates, reviewed_claims
from pihier.names import Name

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


def validate_finite_case(row,approval):
    fields=('pi','work','oa','doi','title','year','date')
    assert {k:row.get(k) for k in fields}==approval['exact_native_claim'], 'Finite identity approval does not cover this exact claim'
    signed=approval['full_native_row']
    assert row.get('byline')==signed.get('byline'), 'Finite identity approval does not cover this byline'
    assert all((row.get('authorship') or {}).get(k)==signed['authorship'].get(k) for k in ('position','raw_name','author_id','institutions','raw_affiliations'))
    return True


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


def possible_sweep_hits(ctx, original):
    """A conservative replay of hits that can populate stock in_sweep.

    Native learned anchor keys may include weaker half-anchors. Treat these as
    possible hits rather than claiming a no-hit result from incomplete counts.
    """
    work=common.school_scope_work(original,'ntu')
    if work.get('type') in common.NOT_PAPERS:
        return []
    owned=identity.owned_work_byline_candidates(ctx,work)
    found=[]
    for position,author in enumerate(work.get('authorships') or []):
        raw=author.get('raw_author_name') or (author.get('author') or {}).get('display_name') or ''
        aid=(author.get('author') or {}).get('id')
        for name in sorted(set(identity.candidate_pis(ctx,raw))|owned.get(position,set())):
            if reviewed_claims.excluded(ctx,name,work):
                continue
            conflict=identity.author_id_name_conflict(ctx.pid0[name]['names'],raw)
            direct=ctx.nm[name].match(raw) or name in owned.get(position,set())
            if direct:
                found.append(dict(pi=name,position=position,route='direct_name_or_owned_credit',full_given_conflict=conflict,conservative_possible_only=bool(conflict)))
            elif aid and aid not in ctx.blocked[name] and not conflict:
                reviewed=identity.reviewed_author_matches(ctx,name,work,aid)
                learned=aid in ctx.pid0[name].get('oaAuthorIds',[])
                if reviewed or learned:
                    found.append(dict(pi=name,position=position,route='reviewed_surname_only' if reviewed else 'native_learned_anchor_key',conservative_possible_only=not reviewed))
    return found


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
    for case in five['cases']:
        cases[case['pi']]=dict(case,binding=native_bindings[case['pi']])
    pi = {r['pi']:r for r in read(native['outputs']['pis.json']['path'])}
    baseline_pi = {r['pi']:r for r in read(seal['baseline']['pis.json']['path'])}
    old = read(seal['baseline']['lab_papers.jsonl.gz']['path'])
    old_atoms = {atom(r) for r in old}
    allrows = read(native['outputs']['lab_papers.jsonl.gz']['path'])
    additions = [r for r in allrows if atom(r) not in old_atoms]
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
    for receipt_path in (HERE/'independent-reviews').glob('*.json'):
        original_paths(read(receipt_path),declared)
    finite_route_path=HERE/'independent-reviews/six-finite-identity-routes.json'
    assert sha(finite_route_path)=='40d889f75c5ffa9f509ecac840f245605a4b8e936099e238cbf002ce8fe966d9'
    finite_routes=read(finite_route_path)
    tan_policy_path=HERE/'independent-reviews/tan-date-attribution-policy.json'
    assert sha(tan_policy_path)=='0b3cd167d5fe20495dba30e741da08ed0650bcf395321b3871982389b3a7c6ce'
    tan_policy=read(tan_policy_path)
    assert sha(tan_policy['faculty_2022']['path'])==tan_policy['faculty_2022']['sha256']
    route_key=lambda r:(r['pi'],r.get('oa'),common.ndoi(r.get('doi')))
    approved_finite={route_key(r['exact_native_claim']):r for r in finite_routes['cases']}
    original_paths(finite_routes,declared)
    needed = set()
    for row in additions:
        app = row.get('appointment') or {}
        evidence = [app['listing']] if app.get('listing') else [e for p in pi[row['pi']].get('periods', []) if p.get('id') == app.get('periodId') for e in p.get('evidence') or []]
        needed.update(e['sha256'] for e in evidence if e.get('sha256') and e['sha256']!='0'*64)
    # Rehash exact declared originals first; avoid rescanning unrelated SQLite
    # archives after the same immutable bytes have already been verified.
    direct={}
    for h in needed:
        refs=[dict(path=name,sha256=h,kind='declared_original_file') for name in declared.get(h,()) if Path(name).is_file() and sha(name)==h]
        if refs:
            direct[h]=refs
    proofs=reference['source_proofs'](needed-set(direct),declared,seal)
    proofs.update(direct)
    for case in finite_routes['cases']:
        for citation in case['citations']:
            assert sha(citation['artifact'])==citation['sha256']
        primary=case.get('primary_publisher_source')
        if primary:
            assert primary['status']==200 and sha(primary['path'])==primary['sha256']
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
    for case in finite_routes['cases']:
        assert all(citation in publication_lists.get(case['pi'],[]) for citation in case['citations'])
    gap_module=runpy.run_path(str(HERE/'check_unit_gap_proofs.py'))
    gap_context=gap_module['load'](seal,native,pi)
    ctx = common.Ctx('ntu', here=Path(seal['overlay']))
    ctx.pis, ctx.pid0, ctx.dblp_persons = list(pi.values()), pi, dict(persons=dblp)
    ctx.ov=CO.section('ntu')
    census.index_pis(ctx)
    identity.id_sets(ctx)
    ctx.owned_work_credits=identity.owned_work_credit_index(ctx,publication_lists)
    reviewed_claims.prepare(ctx)
    papers.venue_tables(ctx)
    ctx.inst, ctx.aff = 'https://openalex.org/' + common.INST['ntu'], re.compile(common.AFF['ntu'], re.I)
    checks = []
    for row in additions:
        name, failures = row['pi'], []
        binding = cases[name]['binding'] if name in cases else native_bindings.get(name,{})
        au = row.get('authorship') or {}
        aid, wid = au.get('author_id'), row.get('oa')
        finite = wid in binding.get('openalex_work_scope', {}).get(aid, [])
        approved_pids=cases.get(name,{}).get('binding',{}).get('dblp',[]) if name in {r['pi'] for r in packet['cases']} else []
        titles = {common.norm_title(pub.get('title')) for pid in approved_pids for pub in dblp[pid].get('pubs', [])}
        dois = {common.ndoi(doi) for pid in approved_pids for pub in dblp[pid].get('pubs', []) for doi in pub.get('dois',[])}
        approved_profile = common.norm_title(row.get('title')) in titles or bool(common.ndoi(row.get('doi')) and common.ndoi(row.get('doi')) in dois)
        finite_source_case=approved_finite.get(route_key(row))
        exact_source_citation=bool(finite_source_case)
        if finite_source_case:
            validate_finite_case(row,finite_source_case)
        owned_candidates=[r for r in publication_lists.get(name,[]) if common.norm_title(r.get('title'))==common.norm_title(row.get('title')) or (common.ndoi(row.get('doi')) and common.ndoi(r.get('doi'))==common.ndoi(row.get('doi')))]
        approved_five_owned=name in {r['pi'] for r in five['cases']} and bool(owned_candidates) and all(SG.per_work_evidence(binding,[r]) for r in owned_candidates)
        if approved_five_owned:
            for citation in owned_candidates:
                assert sha(citation['artifact'])==citation['sha256']
        old_person=baseline_pi[name]
        retained_identity=name not in cases and (aid in old_person.get('reviewedOpenAlex',[]) or (row.get('identity')=='anchored_author_id' and aid in old_person.get('oaAuthorIds',[])))
        if not (finite or approved_profile or exact_source_citation or approved_five_owned or retained_identity):
            failures.append('No exact approved finite author/work pair, complete profile or independently reviewed work citation')
        matches = []
        for ref, work in originals.get(wid, []):
            for pos, author in enumerate(work.get('authorships') or []):
                projection = dict(position=author.get('author_position'), raw_name=author.get('raw_author_name'), author_id=(author.get('author') or {}).get('id'), institutions=[i.get('display_name') for i in author.get('institutions') or []], raw_affiliations=author.get('raw_affiliation_strings') or [])
                if projection == {k:au.get(k) for k in projection}:
                    matches.append((ref, work, pos, author))
        # A matching ordinary target byline is itself a sweep hit. Stock hits()
        # skips piworks for a work with ANY sweep hit, including a different PI.
        # Never combine a shadow piworks observation into metadata ambiguity.
        all_matches=matches
        sweep_matches=[m for m in matches if m[0]['table']=='pages' and m[1].get('type') not in common.NOT_PAPERS and not reviewed_claims.excluded(ctx,name,m[1])]
        source_priority_failure=None
        if sweep_matches:
            for _,work,pos,author in sweep_matches:
                raw=author.get('raw_author_name') or (author.get('author') or {}).get('display_name') or ''
                if not Name(pi[name]['names']).match(raw):
                    source_aid=(author.get('author') or {}).get('id')
                    surname_hit=(name in identity.candidate_pis(ctx,raw) and source_aid not in ctx.blocked[name] and identity.reviewed_author_matches(ctx,name,work,source_aid) and not identity.author_id_name_conflict(pi[name]['names'],raw))
                    if not surname_hit and name not in identity.owned_work_byline_candidates(ctx,work).get(pos,set()):
                        source_priority_failure='Sweep target requires explicit surname/owned-credit hit replay'
            matches=sweep_matches
        elif any(ref['table']=='pages' for ref,_ in originals.get(wid,[])):
            global_hits=[dict(source=ref,hits=possible_sweep_hits(ctx,work)) for ref,work in originals[wid] if ref['table']=='pages']
            if any(r['hits'] for r in global_hits):
                source_priority_failure='Piworks source has a possible global sweep hit and cannot be certified by this restricted replay'
            matches=[m for m in all_matches if m[0]['table']=='works']
        else:
            global_hits=[]
        # Duplicate identical scientific observations remain equivalent; multiple
        # distinct active sweep versions need deterministic stock merge replay.
        unique = {}
        for match in matches:
            work = dict(match[1])
            work.pop('relevance_score', None)
            key = (json.dumps(work, sort_keys=True), match[2])
            unique.setdefault(key, match)
        groups = reference['source_position_groups'](list(unique.values()))
        if source_priority_failure:
            failures.append(source_priority_failure)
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
            datecheck = dict(date=date, dated_by=by, year=year, origin='stock_raw_indexed_date' if by is None else 'stock_review_or_venue_projection',primary_day_or_first_online_accuracy_asserted=False,pass_=date == row.get('date') and by == row.get('dated_by') and year == row.get('year'))
        if not datecheck['pass_']:
            failures.append('Native date/year cannot be replayed from retained original and ordinary source rules')
        if ((row.get('appointment') or {}).get('listing') or {}).get('kind')=='interpolated_department_gap':
            ap=gap_module['appointment'](row,pi[name],own,gap_context,periods)
        else:
            ap = reference['appointment'](row, pi[name], own, proofs, periods)
        failures += ap['failures']
        via = au.get('school_via') or []
        if papers.direct_via(via) and matches and via != rawchecks[0]['own_school_via'][:3]:
            failures.append('Claimed individual school basis differs from original target authorship')
        active_tuple_ids={id(m) for m in matches}
        inactive=[]
        for match in all_matches:
            if id(match) in active_tuple_ids:
                continue
            ref,work,_,_=match
            if ref['table']=='pages' and work.get('type') in common.NOT_PAPERS:
                reason='Ordinary sweep skips original source type '+str(work.get('type'))
            elif ref['table']=='pages' and reviewed_claims.excluded(ctx,name,work):
                reason='Ordinary sweep skips explicit reviewed source exclusion'
            else:
                reason='Ordinary piworks skips a work with an actual sweep hit'
            inactive.append(dict(source=ref,work=work['id'],original_work_sha256=hashlib.sha256(json.dumps(work,sort_keys=True).encode()).hexdigest(),reason=reason))
        checks.append(dict(pi=name, claim={k:row.get(k) for k in reference['ATOM']}, identity=row.get('identity'), finite_pair=finite, approved_complete_dblp_profile=approved_profile, finite_source_identity_case=finite_source_case['scope'] if finite_source_case else None, exact_source_citation=exact_source_citation,independently_reviewed_five_owned_work=approved_five_owned,retained_baseline_identity=retained_identity, original_authorships=rawchecks,inactive_original_observations=inactive,global_sweep_no_hit_proof=global_hits if not sweep_matches else None,source_priority='sweep_hit' if sweep_matches else 'piworks_after_global_no_hit',individual_ntu_affiliated=own, other_school_route=not own, date_check=datecheck, appointment_check=ap, failures=failures))
    approved_new_pids={(r['pi'],pid) for r in packet['cases'] for pid in r['binding'].get('dblp',[])}
    unapproved_pids=[dict(pi=name,pid=pid) for name,p in pi.items() for pid in set(p.get('dblp',[]))-set(baseline_pi[name].get('dblp',[])) if (name,pid) not in approved_new_pids]
    new_orcids=[dict(pi=name,orcid=identifier) for name,p in pi.items() for identifier in set(p.get('orcid',[]))-set(baseline_pi[name].get('orcid',[]))]
    unscoped_reviewed_ids=[dict(pi=name,author_id=identifier) for name,p in pi.items() for identifier in set(p.get('reviewedOpenAlex',[]))-set(baseline_pi[name].get('reviewedOpenAlex',[])) if not native_bindings.get(name,{}).get('openalex_work_scope',{}).get(identifier)]
    result = dict(school='ntu', mechanical_only=True, input_seal_sha256=sha(OUT/'input-seal.json'), native_output_receipt_sha256=sha(OUT/'output-receipt.json'), target_people=len(cases),new_claims_total=len(checks), new_target_claims=sum(r['pi']in cases for r in checks),retained_other_identity_claims=sum(r['pi']not in cases for r in checks), all_new_target_claims_checked=True,all_new_claims_checked=len(checks)==len(additions),unapproved_new_global_pids=unapproved_pids,new_orcid_grants=new_orcids,checks=checks, failures=[dict(pi=r['pi'],claim=r['claim'],failures=r['failures']) for r in checks if r['failures']],authentic_gap_proof_hooks={k:v for k,v in gap_context.items() if k!='cases'},finite_source_identity_receipt=dict(path=str(finite_route_path),sha256=sha(finite_route_path)))
    result['unscoped_new_reviewed_author_ids']=unscoped_reviewed_ids
    result['pass'] = not (result['failures'] or unapproved_pids or new_orcids or unscoped_reviewed_ids)
    result['exact_approved_profiles']=profiles
    result['independent_review_sha256']=sha(signed_path)
    result['date_validation_scope']='Replay of unchanged ordinary native source/venue date rules and appointment membership only; indexed January1 is not asserted as a primary verified day or earliest electronic publication. Independent primary Tan2022 versus venue/index2023 observations remain separate and do not grant a date override.'
    result['tan_attribution_policy']=dict(path=str(tan_policy_path),sha256=sha(tan_policy_path),original_index_date=tan_policy['original_index_date'],publisher_explicit_electronic_date=tan_policy['publisher_explicit_electronic_date'],publisher_bibliographic_issue=tan_policy['publisher_bibliographic_issue'],date_override_granted=False,r_pap26_direct_authority=False,later_paper_date_precision_review=True)
    destination=OUT/'new-claims-check.json'
    if os.environ.get('NTU_STAGE5_DIAGNOSTIC'):
        label=os.environ['NTU_STAGE5_DIAGNOSTIC']
        assert re.fullmatch(r'[a-z0-9-]+',label)
        destination=ROOT/(ATTEMPT+'-'+label+'-check.json')
    with destination.open('x') as stream:
        stream.write(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    print(json.dumps(dict(path=str(destination),sha256=sha(destination),claims=len(checks),failed=len(result['failures']),unapproved_new_global_pids=unapproved_pids,new_orcid_grants=new_orcids,verdict=result['pass'])),flush=True)
    assert result['pass'], 'Every new target claim needs exact reviewed scope and replayed original/calendar evidence'


if __name__ == '__main__':
    main()
