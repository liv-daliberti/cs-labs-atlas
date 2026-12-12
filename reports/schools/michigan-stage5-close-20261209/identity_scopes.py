"""Compare the whole school's identifier grants with exact reviewed scopes.

This is one inspection component. It does not establish a bibliography's
ownership, certify individual paper claims, waive differences or promote data.
"""


def canonical(kind, value):
    if kind == 'dblp':
        return value.removeprefix('https://dblp.org/pid/').rstrip('/')
    if kind == 'orcid':
        return value.removeprefix('https://orcid.org/').removeprefix('http://orcid.org/').rstrip('/')
    if kind == 'openalex':
        return value.removeprefix('https://openalex.org/').rstrip('/')
    raise ValueError(kind)


def values(person, kind, fields):
    return {canonical(kind, value) for field in fields for value in person.get(field) or []}


def inspect(board, baseline, candidate):
    before, after = {p['pi']: p for p in baseline}, {p['pi']: p for p in candidate}
    assert len(before) == len(baseline) and len(after) == len(candidate), 'Duplicate PI key'
    approved = board['allowed_identity_scopes']
    assert set(approved) == set(board['allowed_changed_people'])
    assert len(approved) == len(board['source_cases']) == 84
    assert approved == {c['person']: c['allowed_identity_scope'] for c in board['source_cases']}
    roles = board.get('supplemental_role_repairs') or {}
    withheld = {c['person'] for c in roles.get('cases', [])
                if c['native_disposition'] == 'withhold_unproven_pi_basis'}
    assert not withheld.intersection(approved), 'An identity repair cannot silently become an eligibility exclusion'
    assert not withheld or (roles.get('proposal') and roles.get('independent_review')), 'Missing exact independent role review'
    failures, observations = [], {}
    for name in sorted(withheld - (before.keys() - after.keys())):
        failures.append(dict(pi=name, reason='Approved source-role withholding was not reflected in the candidate population'))
    for name in sorted(set(approved) - (before.keys() & after.keys())):
        failures.append(dict(pi=name, reason='Reviewed repair person absent from baseline or candidate'))
    for name in sorted(before.keys() | after.keys()):
        if name not in before or name not in after:
            counts = before.get(name, {}).get('counts') or {}
            if (name in withheld and name in before and name not in after and counts
                    and all(counts.get(k) == 0 for k in ('labPapers', 'students', 'members', 'studentPaperLinks'))):
                observations[name] = dict(source_role_withholding=True, prior_counts=counts,
                                          independent_role_review=roles['independent_review'],
                                          prior_native_identifiers={k: list(before[name].get(k) or [])
                                              for k in ('dblp', 'orcid', 'reviewedOpenAlex')})
            else:
                failures.append(dict(pi=name, reason='PI population changed without an exact zero-fact role correction'))
            continue
        a, b = before[name], after[name]
        scope = approved.get(name, {})
        changes = {}
        for kind, source_field, projection_field in (
                ('dblp', 'dblp', 'dblpPids'), ('orcid', 'orcid', 'orcidIds')):
            if values(b, kind, (source_field,)) != values(b, kind, (projection_field,)):
                failures.append(dict(pi=name, kind=kind, reason='Native identifier projection differs from source grants'))
        for kind, fields, grant in (
                ('dblp', ('dblp', 'dblpPids'), 'global_dblp'),
                ('orcid', ('orcid', 'orcidIds'), 'explicit_orcid'),
                ('openalex', ('reviewedOpenAlex',), 'global_openalex')):
            old, new = values(a, kind, fields), values(b, kind, fields)
            allowed = {canonical(kind, v) for v in scope.get(grant, [])}
            if kind == 'orcid':
                allowed.update(canonical(kind, v) for v in scope.get('provider_orcid_policy', {}).get('allowed', []))
            added, removed = new - old, old - new
            forbidden = added - allowed
            if removed:
                failures.append(dict(pi=name, kind=kind, reason='Prior identifier grant removed', identifiers=sorted(removed)))
            if forbidden:
                failures.append(dict(pi=name, kind=kind, reason='New identifier has no exact independent source approval', identifiers=sorted(forbidden)))
            changes[kind] = dict(added=sorted(added), removed=sorted(removed), approved_additions=sorted(allowed),
                                 unapproved_additions=sorted(forbidden))
        if name in approved:
            policy = scope['provider_orcid_policy']
            actual = b.get('dblpOrcidReview')
            # A missing/different explicit withholding policy requires inspection;
            # provider metadata alone never grants an ORCID.
            if actual != policy:
                failures.append(dict(pi=name, reason='Native provider ORCID policy differs from reviewed policy',
                                     expected=policy, actual=actual))
            if not scope['global_dblp'] and not scope['explicit_orcid'] and not scope['global_openalex']:
                if not scope['finite_owned_works']:
                    failures.append(dict(pi=name, reason='No approved global or finite source identity'))
                if b.get('oaAuthorIds'):
                    failures.append(dict(pi=name, reason='Finite-only identity acquired global inferred author anchors',
                                         identifiers=b['oaAuthorIds']))
        inferred = values(b, 'openalex', ('oaAuthorIds',))
        projected = values(b, 'openalex', ('openalexIds',))
        reviewed = values(b, 'openalex', ('reviewedOpenAlex',))
        if projected != inferred | reviewed:
            failures.append(dict(pi=name, reason='Exported author identifiers differ from native reviewed and inferred provenance',
                                 unexpected=sorted(projected - inferred - reviewed),
                                 missing=sorted((inferred | reviewed) - projected)))
        if name in approved or any(v['added'] or v['removed'] for v in changes.values()):
            observations[name] = dict(identifier_changes=changes, inferred_author_ids=sorted(inferred),
                                      provider_orcids_withheld=b.get('dblpOrcidsWithheld'))
    return dict(all_school_pis_checked=len(before.keys() | after.keys()),
                repaired_people_checked=len(approved), observations=observations,
                failures=failures, passed=not failures,
                limits='Identifier grant conservation and exact source scope only; per-paper source, byline, affiliation, date and appointment checks remain separate.')
