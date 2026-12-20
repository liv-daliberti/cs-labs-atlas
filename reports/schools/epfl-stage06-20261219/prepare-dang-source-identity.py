"""Freeze a within-GCM metadata identity and its coupled correction guard."""
import collections
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import atlas_paths as P
import evidence_store as E
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = REPORT / 'proposed-dang-source-identity-and-guard.json'
    assert not output.exists()
    facts_path = REPORT / 'independent-r8-error-source-cohort-review.json'
    assert sha(facts_path) == 'f0538f606518f015a1b541e9f2c0267a66547e3e685bb8c5e0b37b71d7ef4d30'
    fact = json.loads(facts_path.read_text())['GCM']['identity_collision_requires_separate_exact_coupled_review']
    pi, aid, bid = 'Mark Pauly', 'epfl_person_d4d222854f53f92feeea', 'ext:epfl:minh-dang'
    native_path = P.data('students.json', 'epfl')
    native = {r['person']: r for r in json.loads(native_path.read_text())[pi]}
    assert [native[i] for i in (aid, bid)] == fact['both_full_native_inputs']
    evidence = []
    for entry in fact['source_person_local_anchors']:
        source = entry['source']
        quote = entry.get('person_local_quote') or entry['anchors'][0]['name']
        evidence.append(dict(url=source.get('url') or source['source_url'], sha256=source['sha256'], quote=quote))
    evidence.append(fact['institutional_exact_metadata']['source'])
    identity = dict(school='epfl', scope='within_lab', pi=pi,
                    a=[aid, native[aid]['name']], b=[bid, native[bid]['name']],
                    verdict='same_person', canonical_name=native[aid]['name'],
                    reason='The person-local GCM Minh Dang thesis title matches the owned Ngoc Minh Dang2016 doctoral DOI and exact institutional record: same title, DOI10.5075/epfl-thesis-6940, author Dang Ngoc Minh/SCIPER199221 and director Mark Pauly. Merge only these two same-lab records; preserve both names and all original provenance.', evidence=evidence)
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    probe = json.loads(probe_path.read_text())
    raw = collections.defaultdict(dict)
    for row in probe['members']:
        raw[row['pi']][row['student']] = copy.deepcopy(row['pre_correction_member'])
    unmerged = [copy.deepcopy(raw[pi][i]) for i in (aid, bid)]
    original_read = S.read
    try:
        S.read = lambda path: [copy.deepcopy(identity)]
        assert S.identity_review(SimpleNamespace(here=P.CODE, school='epfl'), raw) == 1
    finally:
        S.read = original_read
    merged = raw[pi][aid]
    assert bid not in raw[pi]
    corr_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    old = [c for c in json.loads(corr_path.read_text()) if c.get('school') == 'epfl' and c.get('pi') == pi and c['student'] == aid]
    assert len(old) == 1
    relations = copy.deepcopy(native[aid]['relations'])
    assert any(r['type'] == 'thesis_adviser' and r['years'] == [2016] for r in relations)
    correction = dict(school='epfl', pi=pi, student=aid, action='replace_relations',
                      expected_member_sha256=digest(merged), roles=list(dict.fromkeys(r['role'] for r in relations)),
                      relations=relations,
                      reason='Refresh the whole-member guard after the positive same-lab thesis-metadata identity merge. Preserve the already reviewed owned doctoral-alumnus2016 and exact institutional thesis-adviser2016 events. The second name on an undated former roster does not add a capture-year student episode.',
                      evidence=evidence,
                      source_holds=[dict(original_relation=r, qualification='Duplicate-name source retained as undated former doctoral provenance;2016 is independently supported by owned and institutional metadata, not inferred from capture time.') for r in native[bid]['relations']])
    for layer, rows in [('student-identity-review.json', [identity]), ('student-corrections.json', [correction])]:
        assert not validate(rows, json.loads((REPORT.parents[2] / ('schemas/' + layer.removesuffix('.json') + '.schema.json')).read_text()))
    result = dict(school='epfl', author='codex-epfl-stage06-20261219', status='pending_exact_coupled_identity_and_guard_review',
                  scientific_inputs_changed=False, native_job=33026033, students_sha256=sha(native_path),
                  preimage_probe_sha256=sha(probe_path), corrections_input_sha256=sha(corr_path),
                  source_facts=dict(file=facts_path.name, sha256=sha(facts_path)), case_ids=[f'{pi}|{aid}|{bid}|thesis-metadata-identity', f'{pi}|{aid}|merged-guard-and-episodes'],
                  identity_decision=identity, correction=correction, supersedes_existing_correction=old[0],
                  unmerged_pre_correction_members=unmerged, expected_merged_pre_correction_member=merged,
                  native_records_before=[native[i] for i in (aid, bid)], primary_source_facts=fact,
                  qualification='Metadata-only identity proposal. No thesis methods, global merge, programme interval or degree-conferral claim. Identity and guard must receive the same exact independent approval and be applied together before rebuilding.')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), merged_guard=correction['expected_member_sha256'])))


if __name__ == '__main__':
    main()
