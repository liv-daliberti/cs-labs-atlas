"""Validate exact independent source-role corrections before private store replay.

This permits source-backed corrections to appointment assertions, never new
identity grants or publication masks. Full preimages, original source hashes,
the complete role-class read and independent per-person verdicts are required.
"""
import copy
import hashlib
import json
from pathlib import Path


FIELDS = {
    'faculty-periods.json': {'retired_by_source_review', 'ongoingAsOf', 'facultyLastConfirmed',
        'facultyStart', 'datePrecision', 'qualification', 'facultyPeriodStatus',
        'boundaryYearUncertain', 'boundaryMonthUncertain'},
    'census-additions.json': {'rank', 'title_as_listed', 'years_listed', 'ranks_by_year',
        'sources', 'is_pi', 'pi_basis', 'not_pi_reason', 'reviewed_by', 'reviewed_on'},
    'cs-related-review.json': {'decision', 'reason', 'reason_code', 'sources_tried',
        'source_id', 'faculty_evidence', 'years_listed', 'reviewed_by', 'reviewed_on'},
    'census-overrides.json': {'periods', 'why_periods', 'year_proofs', 'exclude', 'why',
        'no_papers', 'why_no_papers', 'no_papers_evidence', 'eligibility_review', 'source_role_corrections', 'pi_basis'},
    'census-overrides-school.json': {'periods', 'why_periods', 'year_proofs', 'exclude', 'why',
        'no_papers', 'why_no_papers', 'no_papers_evidence', 'eligibility_review', 'source_role_corrections', 'pi_basis'},
}
DISPOSITIONS = {'retain_pi_with_corrected_role_points', 'withhold_unproven_pi_basis'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reference(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def read_ref(item):
    require(reference(item['path']) == item, 'Source-role reference changed')
    return json.loads(Path(item['path']).read_text())


def reviewed_repairs(proposal_path, review_path, baseline_stores, workers, find):
    require(bool(proposal_path) == bool(review_path), 'Source roles need an exact independent review')
    if not proposal_path:
        return [], [], []
    proposal = json.loads(Path(proposal_path).read_text())
    review = json.loads(Path(review_path).read_text())
    require(proposal.get('schema_version') == 1 and proposal.get('school') == 'michigan', 'Wrong source-role proposal')
    require(review.get('verdict') == 'pass' and review.get('accepted_proposal') == reference(proposal_path),
            'Source-role review must accept the exact proposal')
    require(review.get('reviewer') and review['reviewer'] not in set(workers) | set(proposal['source_workers']),
            'Source-role reviewer authored the proposal')
    for item in proposal.get('source_receipts') or []:
        read_ref(item)
    matrix = read_ref(proposal['complete_role_class_review'])
    native = read_ref(proposal['baseline_native_pi'])
    require(isinstance(native, list) and all(isinstance(p, dict) and p.get('pi') for p in native),
            'Source-role repair needs the complete baseline PI records')
    native_people = {p['pi'] for p in native}
    require(len(native_people) == len(native), 'Duplicate baseline source-role PI')
    require(matrix.get('school') == 'michigan' and isinstance(matrix.get('cases'), list)
            and isinstance(matrix.get('baseline_intake'), dict), 'Missing complete source-role matrix schema')
    intake = read_ref(matrix['baseline_intake'])
    require(intake.get('baseline_native_pi_file') == proposal['baseline_native_pi']
            and intake.get('people') == len(native)
            and matrix.get('summary', {}).get('people') == len(native), 'Source-role population differs from sealed intake')
    expected_native = {p['pi']: p for p in native}
    for population in (matrix['cases'], intake.get('cases') or []):
        require(len(population) == len(native) and {c.get('person') for c in population} == native_people,
                'Source-role matrix does not cover every baseline person exactly once')
        require(all(c.get('baseline_native_pi') == expected_native[c['person']] for c in population),
                'Source-role matrix baseline facts differ from the sealed native population')
    affected = {c['person'] for c in matrix['cases'] if c.get('affected_assertion_type')}
    require(matrix.get('summary', {}).get('scalar_source_assertion_cases') == len(affected),
            'Source-role affected class count changed')
    for item in proposal.get('additional_role_source_packets') or []:
        packet = read_ref(item)
        require(packet.get('school') == 'michigan' and isinstance(packet.get('proposals'), list),
                'Invalid additional source-role packet')
        names = [c['person'] for c in packet['proposals']]
        require(len(names) == len(set(names)) and set(names) <= native_people, 'Invalid additional source-role population')
        affected.update(names)
    cases = proposal['cases']
    people = [c['person'] for c in cases]
    require(people and len(people) == len(set(people)), 'Duplicate or empty source-role cases')
    require(set(people) == affected, 'Source-role repair must cover the exact complete affected class')
    verdicts = review['cases']
    if isinstance(verdicts, list):
        require(len(verdicts) == len({v['person'] for v in verdicts}), 'Duplicate source-role verdict')
        verdicts = {v['person']: v for v in verdicts}
    require(set(verdicts) == set(people) and all(v.get('verdict') == 'pass' for v in verdicts.values()),
            'Every exact source-role case needs an independent verdict')
    operations, locations = [], set()
    for case in cases:
        require(case.get('native_disposition') in DISPOSITIONS and case.get('why'), 'Missing source-role disposition')
        require(case.get('source_evidence') and case.get('operations'), 'Missing role originals or exact corrections')
        require(verdicts[case['person']].get('native_disposition') == case['native_disposition'],
                'Independent review did not approve the exact native disposition')
        for source in case['source_evidence']:
            require(source.get('url') and source.get('quote'), 'Incomplete source-role evidence')
            actual = reference(source['path'])
            require(actual['sha256'] == source['sha256'], 'Source-role original changed')
        actually_withheld = False
        for op in case['operations']:
            layer, old, new = op['layer'], op['before_record'], op['record']
            require(layer in FIELDS and (old is None or isinstance(old, dict)) and isinstance(new, dict), 'Unsupported source-role layer')
            require(op.get('shared', False) == (layer == 'census-overrides.json'), 'Wrong shared source-role scope')
            if op.get('before_id') is None:
                require(layer == 'census-overrides-school.json' and old is None and op.get('entry_key') == case['person']
                        and not op.get('sub_key'), 'A new source-role row may only be a school-local correction map')
                require(not find('michigan', layer, key=case['person'], stores_dir=baseline_stores),
                        'Source-role store preimage changed')
            else:
                require(isinstance(op['before_id'], int), 'Source-role correction needs an exact row id')
                rows = [r for r in find('michigan', layer, stores_dir=baseline_stores) if r[0] == op['before_id']]
                require(len(rows) == 1 and rows[0][5] == old, 'Source-role store preimage changed')
                require(rows[0][3] == op.get('entry_key') and rows[0][4] == op.get('sub_key'), 'Source-role row keys changed')
            old = old or {}
            person_key = op.get('sub_key') if op.get('shared') else op.get('entry_key') or old.get('name')
            require(person_key == case['person'], 'Source-role correction targets another person')
            changed = {k for k in set(old) | set(new) if old.get(k) != new.get(k) or (k in old) != (k in new)}
            require(changed and changed <= FIELDS[layer], 'Source-role correction changed another scientific field')
            require(not new.get('no_papers'), 'Source-role correction cannot add or retain a publication mask')
            if layer == 'cs-related-review.json':
                if new.get('source_id') != old.get('source_id'):
                    ids = (old.get('cs_basis') or {}).get('dblp', []) + (old.get('cs_basis') or {}).get('openalex', [])
                    require(old.get('source_id') is None and new.get('source_id') in ids,
                            'Source-role correction cannot replace a candidate identity selector')
                if case['native_disposition'] == 'retain_pi_with_corrected_role_points':
                    require(new.get('decision') == old.get('decision'), 'A retained PI cannot change its census admission decision')
            basis = new.get('pi_basis')
            if basis and basis != old.get('pi_basis'):
                require(basis.get('kind') in {'ladder_faculty', 'courtesy_faculty'}
                        and all(basis.get(k) for k in ('url', 'sha256', 'quote', 'observed', 'role'))
                        and not {'start', 'end', 'historical_appointment', 'dblp', 'orcid', 'openalex'}.intersection(basis),
                        'Replacement PI basis must be a literal role point without new career or identity grants')
                require(any(all(basis.get(k) == source.get(k) for k in ('url', 'sha256', 'quote'))
                            for source in case['source_evidence']), 'Replacement PI basis lacks its exact original source')
            if case['native_disposition'] == 'retain_pi_with_corrected_role_points':
                require(not new.get('exclude') and (layer != 'census-additions.json' or new.get('is_pi') is True),
                        'A retained valid PI cannot be excluded by a source-role correction')
            elif layer == 'census-additions.json':
                require(new.get('is_pi') is False and new.get('pi_basis') is None,
                        'Withheld census admission must revoke only the unsupported PI basis')
            if layer in {'census-overrides.json', 'census-overrides-school.json'} and new.get('exclude') is True:
                require(new.get('why'), 'Withheld PI needs an explicit source-based reason')
                actually_withheld = True
            location = (layer, op.get('before_id'), op.get('entry_key'), op.get('sub_key'))
            require(location not in locations, 'Duplicate source-role correction')
            locations.add(location)
            operations.append(dict(copy.deepcopy(op), source=str(Path(proposal_path).resolve()),
                                   note=case['why']))
        if case['native_disposition'] == 'withhold_unproven_pi_basis':
            require(actually_withheld, 'Withheld PI disposition requires an actual explicit exclusion operation')
    return operations, [reference(proposal_path), reference(review_path)], copy.deepcopy(cases)
