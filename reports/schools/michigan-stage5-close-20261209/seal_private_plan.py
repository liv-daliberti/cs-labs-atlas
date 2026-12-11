"""Seal Michigan's exact 84-source private plan, then its reviewed native board.

No command writes a store, cache, managed JSON view or canonical output. Drafts
remain pending. Approval requires all three independent exact-payload receipts;
a board additionally requires actual private-store application and cache proofs.
Existing artifacts are never overwritten. The final seeded audit is separate.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
import subprocess


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def ref(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha(path))


def check_ref(item):
    path = item.get('path', item.get('receipt'))
    require(path and sha(path) == item['sha256'], 'Changed source receipt: ' + str(path))
    return Path(path)


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def append(old, new):
    result = copy.deepcopy(old)
    for item in new:
        if item not in result:
            result.append(copy.deepcopy(item))
    return result


def merge(base, extra):
    result = copy.deepcopy(base)
    for field, value in extra.items():
        result[field] = (append(result.get(field) or [], value)
                         if field in {'periods', 'year_proofs', 'aliases', 'dblp', 'orcid', 'openalex'}
                         else copy.deepcopy(value))
    return result


def scientific_hash(plan):
    value = dict(new_layers=plan['new_layers'], operations=plan['operations'])
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def bootstrap():
    runpy.run_path(str(SOURCE / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    import evidence_store as E
    return P, E


def candidate_holds(proposal_path, review_path, baseline, workers):
    """Read independently reviewed withholding decisions, never positive grants."""
    require(bool(proposal_path) == bool(review_path), 'Candidate holds require their exact independent review')
    if not proposal_path:
        return [], []
    proposal, review = load(proposal_path), load(review_path)
    require(proposal.get('schema_version') == 1 and proposal.get('school') == 'michigan', 'Wrong candidate-hold source')
    require(review.get('verdict') == 'pass', 'Candidate holds are not independently accepted')
    require(review.get('reviewer') and review['reviewer'] not in set(workers) | set(proposal['source_workers']),
            'Candidate-hold reviewer authored the source')
    require(review.get('accepted_proposal') == ref(proposal_path), 'Candidate-hold review covers another proposal')
    check_ref(review['accepted_proposal'])
    check_ref(proposal['native_scope_diagnostic'])
    check_ref(proposal['baseline_store'])
    cases = proposal['cases']
    people = [c['person'] for c in cases]
    require(people and len(set(people)) == len(people), 'Duplicate or empty candidate-hold population')
    verdicts = review['cases']
    if isinstance(verdicts, list):
        require(len(verdicts) == len({v.get('person') for v in verdicts}), 'Duplicate candidate-hold verdict')
        verdicts = {v['person']: v for v in verdicts}
    require(set(verdicts) == set(people) and all(v.get('verdict') == 'pass' for v in verdicts.values()),
            'Candidate-hold review must cover every exact decision')
    for case in cases:
        old = baseline.get('identity-bindings-school.json', {}).get(case['person']) or {}
        new, pid = case['record'], case['candidate_pid']
        require(old == case['before_record'], 'Candidate-hold source preimage changed')
        require(pid.startswith('https://dblp.org/pid/') and pid not in case['prior_native_identity']['dblp'],
                'Cannot withhold a prior native DBLP grant')
        require(pid not in (old.get('dblp') or []), 'Cannot withhold a prior reviewed DBLP grant')
        require({k: v for k, v in new.items() if k not in {'dblp_drop', 'why_dblp_drop'}} ==
                {k: v for k, v in old.items() if k not in {'dblp_drop', 'why_dblp_drop'}},
                'Candidate withholding changed another scientific field')
        require(new.get('dblp_drop') == list(old.get('dblp_drop') or []) + [pid] and new.get('why_dblp_drop'),
                'Candidate withholding must append only the exact unreviewed PID and its reason')
    return cases, [ref(proposal_path), ref(review_path)]


def check_plan(plan):
    require(plan.get('schema_version') == 2, 'Regenerate the draft with deterministic source reconstruction')
    require(plan['school'] == 'michigan' and plan['all84_source_cases_researched'], 'Wrong school/population')
    require(plan['scientific_operations_sha256'] == scientific_hash(plan), 'Scientific operations changed')
    cases = plan['source_cases']
    require(len(cases) == 84 and len({c['person'] for c in cases}) == 84, 'Need exactly 84 distinct source cases')
    require(all(c['status'] == 'resolved' for c in cases), 'Unresolved scientific source case')
    groups = plan['operative_payloads']
    require(set(groups) == {'A', 'B', 'C'}, 'Need all three operative payloads')
    seen = set()
    scopes = {}
    for label, group in groups.items():
        check_ref(group)
        names = group['people']
        require(len(names) == 28 and len(set(names)) == 28 and not seen.intersection(names), 'Need disjoint 28-person batches')
        seen.update(names)
        payload = load(group['path'])
        bindings = payload['bindings'] if label == 'A' else payload if label == 'B' else payload['cases']
        require(set(bindings) == set(names), 'Operative payload population differs')
        for person, row in bindings.items():
            binding = merge(row['identity_bindings_school'], row['census_overrides_school']) if label == 'C' else row
            scopes[person] = dict(global_dblp=copy.deepcopy(binding.get('dblp') or []),
                                  explicit_orcid=copy.deepcopy(binding.get('orcid') or []),
                                  global_openalex=copy.deepcopy(binding.get('openalex') or []),
                                  provider_orcid_policy=copy.deepcopy(binding['dblp_orcid_review']),
                                  finite_owned_works=copy.deepcopy(row.get('pi_publication_lists') or []) if label == 'C' else [])
    require(seen == {c['person'] for c in cases}, 'Source population changed')
    for case in cases:
        require(case['allowed_identity_scope'] == scopes[case['person']], 'Allowed identifier/finite scope differs from exact operative source')
    check_ref(plan['intake'])
    require(seen == {r['name'] for r in load(plan['intake']['path'])['source_cases']}, 'Intake population changed')
    for item in plan['receipts']:
        check_ref(item)
    check_ref(plan['baseline_store'])
    check_ref(plan['a_source'])
    arguments = copy.deepcopy(plan['draft_arguments'])
    for name in ('a', 'b', 'c', 'a_source', 'intake', 'baseline_stores', 'out'):
        arguments[name] = Path(arguments[name])
    expected = make_plan(argparse.Namespace(**arguments))
    for field, value in expected.items():
        if field in ('receipts', 'independent_source_review'):
            continue
        require(plan.get(field) == value, 'Plan differs from deterministic reviewed-source reconstruction: ' + field)
    require(plan['receipts'][:len(expected['receipts'])] == expected['receipts'], 'Changed scientific source receipt chain')
    if plan['independent_source_review']['verdict'] == 'pending':
        require(plan['receipts'] == expected['receipts'], 'Pending plan has unexpected approval receipts')


def make_plan(args):
    """Derive every ordered write/preimage from exact payloads and baseline only."""
    args = copy.copy(args)
    for name in ('a', 'b', 'c', 'a_source', 'intake', 'baseline_stores', 'out'):
        setattr(args, name, Path(getattr(args, name)).resolve())
    _, E = bootstrap()
    from pihier.census import reviewed_dblp_orcids
    from pihier.periods import datebounds
    import stage_gate as G
    apply = runpy.run_path(str(HERE / 'apply_store_plan.py'))
    baseline = {n: json.loads(t) for n, t in E.rendered('michigan', args.baseline_stores).items()}
    a, b, c = load(args.a)['bindings'], load(args.b), load(args.c)['cases']
    require(all(len(x) == 28 for x in (a, b, c)), 'Exactly 28 cases per source batch required')
    require(len(set(a) | set(b) | set(c)) == 84, 'Batches must be disjoint')
    intake = load(args.intake)
    require(E.store_path('michigan', args.baseline_stores).resolve() ==
            Path(intake['store']['baseline_copy']).resolve(), 'Wrong original intake baseline store')
    require(set(a) | set(b) | set(c) == {x['name'] for x in intake['source_cases']}, 'Exact intake population required')
    bindings = {**copy.deepcopy(a), **copy.deepcopy(b)}
    credits, corrections, reasons = {}, [], {}
    for person, row in c.items():
        bindings[person] = merge(row['identity_bindings_school'], row['census_overrides_school'])
        if row.get('pi_publication_lists'):
            credits[person] = copy.deepcopy(row['pi_publication_lists'])
        corrections.extend(copy.deepcopy(row.get('census_source_scalar_corrections') or []))
        if row.get('lab_coverage_reasons'):
            reasons[person] = copy.deepcopy(row['lab_coverage_reasons'])
    scope = {}
    for person, binding in bindings.items():
        require(not any(binding.get(k) for k in ('no_identity', 'no_papers', 'exclude')), 'Filtering source disposition: ' + person)
        require(isinstance(binding.get('dblp_orcid_review'), dict), 'Missing explicit provider ORCID policy: ' + person)
        reviewed_dblp_orcids([dict(name=person)], {person: binding})
        for period in binding.get('periods', []):
            require(any(period.get(k) for k in ('start', 'end')), 'Empty period: ' + person)
            for field in ('start', 'end', 'asof'):
                require(not period.get(field) or bool(datebounds(period[field])), 'Unparseable period: ' + person)
        scope[person] = dict(global_dblp=copy.deepcopy(binding.get('dblp') or []),
                             explicit_orcid=copy.deepcopy(binding.get('orcid') or []),
                             global_openalex=copy.deepcopy(binding.get('openalex') or []),
                             provider_orcid_policy=copy.deepcopy(binding['dblp_orcid_review']),
                             finite_owned_works=copy.deepcopy(credits.get(person, [])))
        binding = merge(baseline.get('identity-bindings-school.json', {}).get(person) or {}, binding)
        if not binding.get('dblp') and not binding.get('orcid'):
            require(G.per_work_evidence(binding, credits.get(person)), 'Missing finite identity proof: ' + person)
        bindings[person] = binding
    operation_source = args.out
    if getattr(args, 'website_repairs', None):
        website_proposal = load(args.website_repairs)
        prior_source_plan = load(check_ref(website_proposal['prior_approved_plan']))
        operation_source = check_ref(prior_source_plan['draft_plan'])
        require(operation_source == Path(prior_source_plan['draft_arguments']['out']).resolve(),
                'Prior operation provenance does not name its exact accepted draft')
    operations = []

    def operation(layer, person, record, source, note, row=None):
        if row is None:
            rows = E.find('michigan', layer, key=person, stores_dir=args.baseline_stores)
            require(len(rows) <= 1, 'Ambiguous store preimage: ' + str((layer, person)))
            row = rows[0] if rows else None
        operations.append(dict(layer=layer, entry_key=person, record=record,
                               before_id=row[0] if row else None, before_record=row[5] if row else None,
                               source=str(operation_source if source == args.out else source), note=note))

    for person, binding in bindings.items():
        operation('identity-bindings-school.json', person, binding, args.out,
                  'Full84 source repair, positive identifiers and source-bounded calendars; no eligibility deletion or no-publications mask.')
    holds, hold_refs = candidate_holds(getattr(args, 'candidate_holds', None),
                                       getattr(args, 'candidate_holds_review', None), baseline,
                                       [args.decided_by, *args.source_worker])
    for case in holds:
        require(case['person'] not in bindings, 'Supplementary hold overlaps a positive source-repair case')
        operation('identity-bindings-school.json', case['person'], copy.deepcopy(case['record']), args.candidate_holds,
                  'Withhold only a newly inferred unreviewed PID; preserve all prior reviewed identity grants and positive facts.')
    for person, works in credits.items():
        require(all(all(w.get(k) for k in ('title', 'url', 'sha256', 'quote')) for w in works), 'Incomplete finite source: ' + person)
        previous = baseline.get('pi-publication-lists.json', {}).get(person, [])
        operation('pi-publication-lists.json', person, append(previous, works), args.out,
                  'Finite personally owned credits only; source dates, editions, affiliation and appointment retain native rules.')
    source_a = load(args.a_source)
    cong = next(x for x in source_a['cases'] if x['name'] == 'Cong Ma')
    limitation = cong['individual_coverage_disposition_proposal']
    reason = dict(code='retained_collection_and_calendar_limit', why=limitation['summary'],
                  sources_checked=[limitation['owned_source']] + cong['source_evidence'][:2],
                  reviewed_by=args.decided_by, reviewed_on='2026-12-09',
                  whole_corpus_queries=limitation['whole_corpus_queries'], exact_retained_matches=0,
                  known_owned_publications=cong['retained_owned_positive_publication_citations'])
    reasons['Cong Ma'] = dict(papers=reason)
    for person, addition in reasons.items():
        require(set(addition) <= {'students', 'links', 'papers'}, 'Unknown coverage reason field')
        for value in addition.values():
            require(value.get('why') and len(value.get('sources_checked') or []) >= 2,
                    'Incomplete individual source limit: ' + person)
        previous = baseline.get('lab-coverage-reasons.json', {}).get(person, {})
        operation('lab-coverage-reasons.json', person, merge(previous, addition), args.out,
                  'Individual nonfiltering collection/calendar limit; preserve positive authorship and student/link reasons.')
    for correction in corrections:
        require(correction['layer'] == 'census-additions.json', 'Unexpected source scalar layer')
        rows = E.find('michigan', correction['layer'], key=correction['person'], stores_dir=args.baseline_stores)
        require(len(rows) == 1, 'Ambiguous source scalar preimage')
        record = copy.deepcopy(rows[0][5])
        matches = [s for s in record['sources'] if all(s.get(k) == v for k, v in correction['source_match'].items())]
        require(len(matches) == 1 and matches[0] == correction['expected_source_preimage'], 'Source scalar preimage changed')
        matches[0].update(correction['set_fields'])
        require(matches[0] == correction['proposed_source_record'], 'Unexpected source scalar mutation')
        operation(correction['layer'], None, record, args.c, correction['why'], rows[0])
    role_helper = runpy.run_path(str(HERE / 'role_repairs.py'))
    role_ops, role_refs, role_cases = role_helper['reviewed_repairs'](
        getattr(args, 'role_repairs', None), getattr(args, 'role_repairs_review', None),
        args.baseline_stores, [args.decided_by, *args.source_worker], E.find)
    existing = {(op['layer'], op.get('before_id')) for op in operations if op.get('before_id') is not None}
    require(not any((op['layer'], op['before_id']) in existing for op in role_ops),
            'Source-role correction overlaps another exact source repair')
    operations.extend(role_ops)
    website_ops, website_refs, website_cases = [], [], []
    if getattr(args, 'website_repairs', None) or getattr(args, 'website_repairs_review', None):
        website_helper = runpy.run_path(str(SOURCE / 'reports/schools/mi-uestc-delivery-20261211/michigan-websites/repairs.py'))
        website_ops, website_refs, website_cases = website_helper['reviewed_repairs'](
            getattr(args, 'website_repairs', None), getattr(args, 'website_repairs_review', None),
            args.baseline_stores, [args.decided_by, *args.source_worker], E.find, prior_operations=operations)
    existing = {(op['layer'], op.get('before_id')) for op in operations if op.get('before_id') is not None}
    require(not any((op['layer'], op['before_id']) in existing for op in website_ops),
            'Website correction overlaps another exact scientific repair')
    operations.extend(website_ops)
    workers = sorted(set(args.source_worker) | {v.get('reviewer') for v in bindings.values() if v.get('reviewer')})
    arguments = {name: str(Path(getattr(args, name)).resolve())
                 for name in ('a', 'b', 'c', 'a_source', 'intake', 'baseline_stores', 'out')}
    arguments.update(decided_by=args.decided_by, source_worker=args.source_worker)
    if holds:
        arguments.update(candidate_holds=str(Path(args.candidate_holds).resolve()),
                         candidate_holds_review=str(Path(args.candidate_holds_review).resolve()))
    if role_ops:
        arguments.update(role_repairs=str(Path(args.role_repairs).resolve()),
                         role_repairs_review=str(Path(args.role_repairs_review).resolve()))
    if website_ops:
        arguments.update(website_repairs=str(Path(args.website_repairs).resolve()),
                         website_repairs_review=str(Path(args.website_repairs_review).resolve()))
    result = dict(schema_version=2, school='michigan', all84_source_cases_researched=True,
                  draft_arguments=arguments,
                  decided_by=args.decided_by, source_workers=workers,
                  independent_source_review=dict(verdict='pending', reviewer=None),
                  receipts=[ref(p) for p in (args.a, args.b, args.c, args.a_source, args.intake)],
                  intake=ref(args.intake), baseline_store=ref(E.store_path('michigan', args.baseline_stores)),
                  a_source=ref(args.a_source),
                  scientific_preimage_sha256=apply['scientific_preimage'](args.baseline_stores),
                  operative_payloads={group: dict(**ref(path), people=list(rows))
                                      for group, path, rows in [('A', args.a, a), ('B', args.b, b), ('C', args.c, c)]},
                  source_cases=[dict(person=name, batch=group, status='resolved', allowed_identity_scope=scope[name])
                                for group, rows in [('A', a), ('B', b), ('C', c)] for name in rows],
                  new_layers=[dict(name=n, shape='map') for n in ('identity-bindings-school.json', 'pi-publication-lists.json') if n not in baseline],
                  operations=operations)
    if holds:
        result['receipts'].extend(hold_refs)
        result['supplemental_candidate_holds'] = dict(proposal=hold_refs[0], independent_review=hold_refs[1],
                                                      people=[c['person'] for c in holds])
    if role_ops:
        result['receipts'].extend(role_refs)
        result['supplemental_role_repairs'] = dict(proposal=role_refs[0], independent_review=role_refs[1],
                                                  cases=role_cases)
    if website_ops:
        result['receipts'].extend(website_refs)
        result['supplemental_website_repairs'] = dict(proposal=website_refs[0], independent_review=website_refs[1],
                                                     cases=website_cases)
    result['scientific_operations_sha256'] = scientific_hash(result)
    return result


def draft(args):
    result = make_plan(args)
    check_plan(result)
    write(args.out, result)


def review_packet(path, operative, excluded, expected_source=None):
    review = load(path)
    actors = review.get('source_workers', [])
    require(isinstance(actors, list) and all(isinstance(x, str) for x in actors), 'Invalid source worker actors')
    require(review.get('reviewer') and review['reviewer'] not in set(excluded) | set(actors), 'Source worker cannot independently review its own packet')
    if 'verdict' in review:
        require(review['verdict'] == 'pass', 'Independent source review is not pass')
    else:
        require(review.get('status') == 'A28_source_binding_calendar_pre_review_accepted_for_parent_private_native_verification',
                'Independent source review is not pass')
    accepted = review.get('accepted_operative', review.get('operative_packet'))
    require(accepted is not None, 'Review must name exact accepted operative payload')
    require(check_ref(accepted).resolve() == Path(operative['path']).resolve() and
            accepted['sha256'] == operative['sha256'], 'Review covers a different operative payload')
    cases = review['cases']
    names = list(cases) if isinstance(cases, dict) else [r.get('person', r.get('name')) for r in cases]
    require(len(names) == 28 and set(names) == set(operative['people']), 'Review must cover all exact 28 source people')
    rows = list(cases.values()) if isinstance(cases, dict) else cases
    accepted_verdicts = {'pass', 'supported', 'pass_for_private_native_verification',
                         'operative_explicit_source_bounded_periods_and_yearproofs_supported'}
    for row in rows:
        values = [value for key, value in row.items() if 'verdict' in key]
        require(values and all(isinstance(value, str) and value in accepted_verdicts for value in values),
                'A source case has a failed, pending or missing verdict')
    if expected_source is not None:
        source = review.get('source_packet')
        require(source is not None and check_ref(source).resolve() == Path(expected_source['path']).resolve()
                and source['sha256'] == expected_source['sha256'], 'A review does not cover the source used for its individual limit')
    return review['reviewer']


def check_approved(plan):
    """Reopen every exact independent receipt at each downstream use."""
    check_plan(plan)
    approval = plan['independent_source_review']
    require(approval['verdict'] == 'pass', 'Complete independent source review required')
    refs = approval['receipts']
    require(set(refs) == {'A', 'B', 'C'}, 'All three pinned independent reviews required')
    reviewers = {}
    actors = plan['source_workers'] + [plan['decided_by']]
    for item in refs.values():
        actors += load(check_ref(item)).get('source_workers', [])
    for group in ('A', 'B', 'C'):
        path = check_ref(refs[group])
        reviewers[group] = review_packet(path, plan['operative_payloads'][group],
                                         actors,
                                         plan['a_source'] if group == 'A' else None)
    require(approval['reviewers'] == reviewers and approval['reviewer'] == '; '.join(sorted(set(reviewers.values()))),
            'Approval reviewer mapping differs from the exact signed receipts')
    initial = (5 + (2 if plan.get('supplemental_candidate_holds') else 0)
               + (2 if plan.get('supplemental_role_repairs') else 0)
               + (2 if plan.get('supplemental_website_repairs') else 0))
    require(plan['receipts'][initial:] == [refs[group] for group in ('A', 'B', 'C')], 'Approval receipt chain is not exact')
    check_ref(plan['draft_plan'])
    require(Path(plan['draft_plan']['path']).resolve() == Path(plan['draft_arguments']['out']).resolve(), 'Changed original draft reference')
    draft = load(plan['draft_plan']['path'])
    check_plan(draft)
    require(draft['independent_source_review']['verdict'] == 'pending', 'Approval must originate in a pending exact draft')
    require(all(plan.get(key) == value for key, value in draft.items()
                if key not in ('independent_source_review', 'receipts')), 'Approval changed the scientific draft')


def approve(args):
    require(sha(args.plan) == args.plan_sha256, 'Draft plan changed')
    plan = load(args.plan)
    check_plan(plan)
    require(plan['independent_source_review']['verdict'] == 'pending', 'Preserve earlier approved plans')
    reviews = dict(item.split('=', 1) for item in args.review)
    require(set(reviews) == {'A', 'B', 'C'} and len(args.review) == 3, 'Exactly one independent receipt for each source batch required')
    actors = plan['source_workers'] + [plan['decided_by']]
    for path in reviews.values():
        actors += load(path).get('source_workers', [])
    reviewers = {group: review_packet(reviews[group], plan['operative_payloads'][group], actors,
                                      plan['a_source'] if group == 'A' else None) for group in ('A', 'B', 'C')}
    plan['draft_plan'] = ref(args.plan)
    plan['receipts'].extend(ref(reviews[group]) for group in ('A', 'B', 'C'))
    plan['independent_source_review'] = dict(verdict='pass', reviewer='; '.join(sorted(set(reviewers.values()))),
                                            reviewers=reviewers, receipts={group: ref(reviews[group]) for group in ('A', 'B', 'C')},
                                            scope='Exact A28/B28/C28 source payload pre-review only; no native admission, final seeded audit or canonical promotion approval.')
    check_approved(plan)
    write(args.out, plan)


def manifest(args):
    require(sha(args.plan) == args.plan_sha256, 'Reviewed plan changed')
    plan = load(args.plan)
    check_approved(plan)
    selected = {}
    for case in plan['source_cases']:
        group = case['batch']
        receipt = plan['independent_source_review']['receipts'][group]
        check_ref(receipt)
        for pid in case['allowed_identity_scope']['global_dblp']:
            require(pid not in selected, 'One global PID assigned to multiple repaired people')
            selected[pid] = dict(pid=pid, global_identity_approved=True,
                                 review_reference=receipt['path'] + '#' + case['person'])
    finite = args.finite_only_pid or []
    require(not set(selected).intersection(finite), 'Finite-only PID cannot be globally materialized')
    materialize = runpy.run_path(str(HERE / 'materialize_dblp.py'))
    result = dict(schema_version=1, school='michigan', selection_kind='root_selected_global_identity_pids',
                  selected_by=plan['decided_by'], provider_orcids_are_identity_grants=False,
                  selected_global_pids=list(selected.values()), finite_only_pids=finite, by_name_additions={},
                  source_plan=ref(args.plan), **materialize['pins'](SOURCE, args.index_dir))
    write(args.out, result)


def runtime_pins():
    paths = subprocess.check_output(['git', '-C', str(SOURCE), 'ls-files', '-z', 'tools', 'vendor', 'schools/michigan.toml',
                                     'reports/schools/michigan-stage5-close-20261209',
                                     'reports/schools/mi-uestc-delivery-20261211/michigan-websites',
                                     'reports/schools/seu-stage5-close-20261208/positive_facts.py'], text=True).split('\0')
    paths = [p for p in paths if p and (p.endswith(('.py', '.toml', '.sh', '.slurm')))]
    return {p: sha(SOURCE / p) for p in paths}


def verify_runtime(pins, source):
    source = Path(source).resolve()
    require(bool(pins), 'Empty runtime pin set')
    for name, digest in pins.items():
        path = source / name
        require(not Path(name).is_absolute() and '..' not in Path(name).parts, 'Runtime pin escapes snapshot')
        require(sha(path) == digest, 'Native runtime differs from reviewed board: ' + name)


def sqlite_contents(path):
    """Stable hash of the actual schema and complete typed rows, including blobs.

    SQLite online backups need not preserve unused page/header bytes. This hashes
    the source values the native reader can consume, without dropping duplicates.
    """
    digest = hashlib.sha256()

    def value(item):
        if item is None:
            body = b'n'
        elif isinstance(item, bytes):
            body = b'b' + item
        else:
            body = type(item).__name__.encode() + b':' + str(item).encode()
        digest.update(str(len(body)).encode() + b':' + body)

    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as db:
        schema = db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall()
        for row in schema:
            for item in row:
                value(item)
        for typ, name, _, sql in schema:
            if typ != 'table':
                continue
            quoted = '"' + name.replace('"', '""') + '"'
            value(name)
            if sql and 'WITHOUT ROWID' in sql.upper():
                columns = db.execute('PRAGMA table_info(' + quoted + ')').fetchall()
                keys = [c[1] for c in sorted(columns, key=lambda c: c[5]) if c[5]]
                order = ','.join('"' + key.replace('"', '""') + '"' for key in keys)
                query = 'SELECT * FROM ' + quoted + ' ORDER BY ' + order
            else:
                query = 'SELECT rowid,* FROM ' + quoted + ' ORDER BY rowid'
            for row in db.execute(query):
                value(len(row))
                for item in row:
                    value(item)
    return digest.hexdigest()


def private_data(name, school, overlay):
    """Route an explicit private root through the overlay's school-data tree."""
    P, _ = bootstrap()
    import overlay_root as O
    layout = O.layout_of()
    registered = P.data(name, school, root=overlay, layout=layout)
    if layout == 'school':
        registered_school = P.school_part(school, 'derived', root=overlay, layout=layout).parent
        private_school = O.out_part(overlay, school, 'derived', layout=layout).parent
        return private_school / registered.relative_to(registered_school)
    return registered


def raw_inputs(overlay, cache_outputs=None):
    """Pin the actual routed raw inputs, including copied private SQLite values."""
    P, _ = bootstrap()
    pins, fingerprints = {}, {}
    cache_outputs = cache_outputs or {}

    def fingerprint(path):
        path = Path(path).resolve()
        if path not in fingerprints:
            fingerprints[path] = (dict(method='sqlite_complete_typed_rows', sha256=sqlite_contents(path))
                                  if path.is_file() and path.suffix == '.sqlite'
                                  else dict(method='sha256', sha256=sha(path)) if path.is_file() else None)
        return fingerprints[path]

    for name, kind, flat, _ in P.DATA_FILES:
        if kind != 'raw' or '{school}' not in flat:
            continue
        canonical = P.data(name, 'michigan')
        consumed = private_data(name, 'michigan', overlay)
        original, actual = fingerprint(canonical), fingerprint(consumed)
        expected = next((r for r in cache_outputs.values() if Path(r['path']).name == name), None)
        if expected:
            require(sha(consumed) == expected['sha256'], 'Consumed cache differs from selected source: ' + name)
        else:
            require(original == actual, 'Consumed private raw contents differ from canonical baseline: ' + name)
        pins[name] = dict(canonical=str(canonical.resolve()), consumed=str(consumed.resolve()),
                          canonical_contents=original, consumed_contents=actual,
                          reviewed_cache_replacement=expected is not None)
    require('pi-works.sqlite' in pins and 'openalex-sweep.sqlite' in pins, 'Critical native raw routes missing')
    return pins


def board(args):
    P, E = bootstrap()
    require(sha(args.plan) == args.plan_sha256, 'Reviewed plan changed')
    plan = load(args.plan)
    check_approved(plan)
    applied = load(args.applied_receipt)
    require(applied['school'] == 'michigan' and applied['canonical_scientific_writes'] is False, 'Require actual private store application')
    require(applied['plan'] == ref(args.plan), 'Private apply used a different plan')
    target = Path(applied['target']).resolve()
    require(target.is_relative_to(P.SCRATCH.resolve()) and target != E.store_path('michigan').resolve(), 'Private store must remain in scratch')
    stores = target.parent.parent
    apply = runpy.run_path(str(HERE / 'apply_store_plan.py'))
    require(apply['scientific_preimage'](stores) == applied['source_history_after_sha256'], 'Private store changed after application')
    rendered = E.rendered('michigan', stores)
    require(applied['reviewed_sha256'] == {n: hashlib.sha256(t.encode()).hexdigest() for n, t in rendered.items()}, 'Private export changed')
    expected = [(o['layer'], o.get('entry_key'), o.get('before_id')) for o in plan['operations']]
    actual = [(o['layer'], o.get('entry_key'), o.get('superseded_id')) for o in applied['operations']]
    require(actual == expected, 'Private apply does not cover exact ordered scientific plan')
    cache = load(args.cache_receipt)
    require(cache['school'] == 'michigan' and cache['by_name_additions'] == {}, 'Unapproved cache scope')
    cache_manifest = load(check_ref(cache['manifest']))
    require(cache_manifest['source_plan'] == ref(args.plan), 'Cache was not selected from this reviewed plan')
    expected_pids = {pid for c in plan['source_cases'] for pid in c['allowed_identity_scope']['global_dblp']}
    require(set(cache['selected_global_pids']) == expected_pids, 'Cache selection differs from reviewed scientific scopes')
    cache_check = runpy.run_path(str(HERE / 'cache_preservation.py'))['verify_receipt'](args.cache_receipt)
    pins = runtime_pins()
    verify_runtime(pins, SOURCE)
    board = dict(school='michigan', all84_source_cases_researched=True, source_cases=plan['source_cases'],
                 allowed_changed_people=[c['person'] for c in plan['source_cases']],
                 allowed_identity_scopes={c['person']: c['allowed_identity_scope'] for c in plan['source_cases']},
                 source_workers=plan['source_workers'], independent_source_review=plan['independent_source_review'],
                 source_plan=ref(args.plan), scientific_operations_sha256=plan['scientific_operations_sha256'],
                 receipts=plan['receipts'] + [ref(args.plan), ref(args.applied_receipt), ref(args.cache_receipt)],
                 private_store=ref(target), private_reviewed_sha256=applied['reviewed_sha256'],
                 private_cache_receipt=ref(args.cache_receipt), cache_preservation=cache_check,
                 runtime_sha256=pins, native_admissions_certified=False,
                 final_seeded_audit_signed=False, canonical_promotion_approved=False)
    if plan.get('supplemental_candidate_holds'):
        board['supplemental_candidate_holds'] = plan['supplemental_candidate_holds']
    if plan.get('supplemental_role_repairs'):
        board['supplemental_role_repairs'] = plan['supplemental_role_repairs']
    if plan.get('supplemental_website_repairs'):
        board['supplemental_website_repairs'] = plan['supplemental_website_repairs']
    write(args.out, board)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    d = commands.add_parser('draft')
    for name in ('a', 'b', 'c', 'a-source', 'intake', 'baseline-stores'):
        d.add_argument('--' + name, type=Path, required=True)
    d.add_argument('--decided-by', required=True)
    d.add_argument('--source-worker', action='append', default=[])
    d.add_argument('--candidate-holds', type=Path)
    d.add_argument('--candidate-holds-review', type=Path)
    d.add_argument('--role-repairs', type=Path)
    d.add_argument('--role-repairs-review', type=Path)
    d.add_argument('--website-repairs', type=Path)
    d.add_argument('--website-repairs-review', type=Path)
    for name in ('approve', 'manifest', 'board'):
        command = commands.add_parser(name)
        command.add_argument('--plan', type=Path, required=True)
        command.add_argument('--plan-sha256', required=True)
        if name == 'approve':
            command.add_argument('--review', action='append', required=True, metavar='A|B|C=PATH')
        if name == 'manifest':
            command.add_argument('--index-dir', type=Path, required=True)
            command.add_argument('--finite-only-pid', action='append')
        if name == 'board':
            command.add_argument('--applied-receipt', type=Path, required=True)
            command.add_argument('--cache-receipt', type=Path, required=True)
    for command in commands.choices.values():
        command.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    globals()[args.command](args)
    print(args.command.upper(), ref(args.out))


if __name__ == '__main__':
    main()
