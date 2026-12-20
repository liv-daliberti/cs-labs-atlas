"""Freeze exact CMU proposal repairs from separately reviewed original-source facts.

This writes a proposal only. Missing judgments stop compilation; neither parser
output nor an unreadable source authorizes a scientific decision.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import evidence_store as E
from pihier.names import Name


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def supported_fields(case):
    facts = case.get('source_facts', {})
    disposition = case.get('source_fact_disposition') or case.get('factual_disposition') or case.get('disposition')
    if not disposition:
        raise ValueError('No explicit source disposition: ' + str(case['proposal_index']))
    if disposition.startswith(('hold', 'exclude')) or disposition in {'not_person', 'retract'}:
        return None, disposition
    role = facts.get('role_supported', case.get('role_supported'))
    role = {'phd_alumnus': 'phd', 'masters_alumnus': 'masters'}.get(role, role)
    if role not in {'phd', 'masters', 'undergraduate', 'visiting', 'visitor', 'intern', 'postdoc', 'member', 'student', None}:
        raise ValueError('Unresolved role semantics: ' + str((case['proposal_index'], role)))
    year_keys = ('years_supported', 'own_completed_degree_point', 'year_supported_as_current_roster_observation')
    years = next((facts[k] for k in year_keys if k in facts), case.get('years_supported'))
    if years is not None and (not isinstance(years, list) or any(y is not None and type(y) is not int for y in years)):
        raise ValueError('Invalid source-bound years: ' + str(case['proposal_index']))
    # Legacy census inputs take two endpoints, even for a dated observation.
    # This encodes the same source dates; an undated person remains undated.
    dated = [y for y in (years or []) if y is not None]
    years = [min(dated), max(dated)] if dated else None
    quote = facts.get('literal_quote') or facts.get('literal_member_quote') or case.get('literal_quote')
    name = facts.get('literal_person_name') or facts.get('person_name_supported') or case.get('literal_person_name')
    heading = facts.get('source_heading', '').casefold()
    alumni = True if ('alumni' in heading or 'former' in heading) else None
    return dict(role=role, years=years, quote=quote, name=name, alumni=alumni,
                source_url=facts.get('source_url'), source_sha256=facts.get('source_sha256'),
                source_capture_url=facts.get('source_capture_url'),
                source_capture_supplied='source_capture_url' in facts), disposition


def compile_proposal(fact_paths, override_paths=()):
    path = P.data('labpage-additions.json', 'cmu')
    old = load(path)
    native_path = P.data('students.json', 'cmu')
    native = load(native_path)
    facts, bindings = {}, []
    for fact_path in fact_paths:
        document = load(fact_path)
        binding = document.get('pool_binding') or document.get('bindings', {}).get('labpage_additions_pool')
        assert binding and binding['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
        bindings.append(dict(path=str(fact_path.resolve()), sha256=hashlib.sha256(fact_path.read_bytes()).hexdigest()))
        for case in document['cases']:
            index = case['proposal_index']
            if index in facts:
                raise ValueError('Duplicate source judgment: ' + str(index))
            facts[index] = (case, bindings[-1])
    for override_path in override_paths:
        document = load(override_path)
        assert document['pool_binding']['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
        binding = dict(path=str(override_path.resolve()), sha256=hashlib.sha256(override_path.read_bytes()).hexdigest())
        bindings.append(binding)
        for case in document['cases']:
            index = case['proposal_index']
            assert index in facts and case['supersedes_source_fact_sha256'] == digest(facts[index][0])
            facts[index] = (case, binding)
    missing = sorted(set(range(len(old['students']))) - set(facts))
    if missing:
        raise ValueError('Source class incomplete; remaining proposal indices: ' + ','.join(map(str, missing)))
    cases, retained, held, overlaps = [], [], [], []
    for index, before in enumerate(old['students']):
        case, binding = facts[index]
        if case.get('pi') and case['pi'] != before['pi']:
            raise ValueError('PI binding changed: ' + str(index))
        if case.get('before'):
            for key, value in case['before'].items():
                if before.get(key) != value:
                    raise ValueError('Source preimage changed: ' + str((index, key)))
        fields, disposition = supported_fields(case)
        # The separate source review explicitly withholds this NTHU student's
        # CMU host/degree subtype; a foreign home alone is never an exclusion.
        if index == 166:
            fields, disposition = None, 'hold_CMU_student_host_subtype_unproven'
        after = None
        if fields is not None:
            after = copy.deepcopy(before)
            after.update(role=fields['role'], years=fields['years'], relationship='membership',
                         role_basis='independent_original_person_local_role',
                         years_basis='independent_original_literal_or_current_observation')
            if fields['name']:
                after['name'] = fields['name']
            if fields['quote']:
                after['quote'] = fields['quote']
            if fields['alumni'] is not None:
                after['alumni'] = fields['alumni']
            if fields['source_sha256'] and (fields['source_sha256'] != before['sha256']
                                           or fields['source_capture_supplied']):
                assert fields['source_url'], 'An alternate original needs its own source URL'
                after.update(url=fields['source_url'], sha256=fields['source_sha256'],
                             capture_url=fields['source_capture_url'])
            after['note'] = ('Independently reviewed original-source lab membership. '
                             'An observation year or completed-degree point is not a program interval or conferral. '
                             'No exclusive personal adviser or degree institution is inferred. '
                             + str(case.get('source_facts', {}).get('qualification') or case.get('qualification') or ''))
            retained.append(after)
        else:
            held.append(dict(proposal_index=index, before=before, disposition=disposition,
                             source_facts=case, source_fact_receipt=binding,
                             qualification='Original positive facts remain preserved; this withholds the proposed PI/student claim, never establishes absence.'))
        matching = [r for r in native.get(before['pi'], [])
                    if Name([before['name']]).match(r['name'])
                    or (after is not None and Name([after['name']]).match(r['name']))]
        if matching:
            overlaps.append(dict(proposal_index=index, pi=before['pi'], before_members=matching,
                                 before_member_sha256=[digest(r) for r in matching],
                                 source_disposition=disposition))
        cases.append(dict(id='proposal:' + str(index), proposal_index=index,
                          before=before, before_sha256=digest(before),
                          action='supersede' if after is not None else 'retract_with_positive_hold_journal',
                          after=after, source_disposition=disposition, source_facts=case,
                          source_fact_receipt=binding))
    # These two existing people have positive own-lab association, while the
    # recorded PhD/current-year assertions came from a destination/credential.
    # Keep their existing identities as undated, untyped lab members, outside
    # the student additions pool. Full degree contexts remain in the facts.
    few_text = E.rendered('cmu')['few-students-evidence.json']
    few = json.loads(few_text)
    few_operations = []
    for index in (77, 78):
        case, receipt = facts[index]
        before = old['students'][index]
        source = case['source_facts']
        old_groups = [r for r in few if r['pi'] == before['pi']]
        assert len(old_groups) <= 1
        group = copy.deepcopy(old_groups[0]) if old_groups else dict(pi=before['pi'], students=[])
        assert not any(s['name'] == before['name'] for s in group['students'])
        student = dict(name=before['name'], role='member', relationship='membership', years=[],
                       url=before['url'], sha256=before['sha256'], quote=before['name'],
                       additional_sources=[dict(url=before.get('capture_url') or before['url'],
                                                sha256=before['sha256'], quote=source['source_heading'])],
                       note='Preserve the existing positive own-lab association and identity. Degree destination/credential is held separately; student level, membership year and personal adviser are not asserted.')
        if before.get('capture_url'):
            student['capture_url'] = before['capture_url']
        group['students'].append(student)
        few_operations.append(dict(proposal_index=index, layer='few-students-evidence.json',
                                   before=old_groups[0] if old_groups else None,
                                   before_sha256=digest(old_groups[0]) if old_groups else None,
                                   after=group, student=student, source_fact_receipt=receipt,
                                   expected_student_role_eligible=False))
    old_text = E.rendered('cmu')['labpage-additions.json']
    assert hashlib.sha256(old_text.encode()).hexdigest() == hashlib.sha256(path.read_bytes()).hexdigest()
    style = E.find_style(old, old_text)
    assert E.dumps(old, style) == old_text
    next_doc = copy.deepcopy(old)
    next_doc['students'] = retained
    next_text = E.dumps(next_doc, style)
    return dict(schema=1, school='cmu', worker='codex-epfl-stage06-20261219',
                scientific_inputs_changed=False, native_written=False,
                guards=dict(additions_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                            native_students_sha256=hashlib.sha256(native_path.read_bytes()).hexdigest(),
                            papers_sha256=digest(old['papers']),
                            authoritative_few_export_sha256=hashlib.sha256(few_text.encode()).hexdigest()),
                source_fact_receipts=bindings, cases=cases, new_students=retained,
                held_original_proposals=held, native_overlaps=overlaps,
                qualified_native_retention_operations=few_operations,
                expected_additions_export=dict(sha256=hashlib.sha256(next_text.encode()).hexdigest(),
                                               bytes=len(next_text.encode()),
                                               generated_at=next_doc.get('generated_at')),
                counts=dict(before=len(old['students']), retained=len(retained), held=len(held),
                            native_overlap_proposals=len(overlaps), protected_papers=len(old['papers'])),
                mutation_policy='Evidence-store supersede/retract only after independent exact approval. Full retracted preimages remain in retract_log; no global person exclusions.',
                round_policy='Preserve all prior rounds including the rejected V1/round9; freeze this pool, then draw fresh independent round10/30 before accepting students. Paper array and accepted paper decision remain semantically unchanged.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--facts', type=Path, nargs='+', required=True)
    parser.add_argument('--overrides', type=Path, nargs='*', default=[])
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists(), 'Preserve an existing frozen proposal'
    result = compile_proposal(args.facts, args.overrides)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(result['counts']))


if __name__ == '__main__':
    main()
