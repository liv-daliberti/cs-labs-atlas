"""Prepare one source-bound within-lab identity and its coupled guard refresh."""
import collections
import copy
import hashlib
import json
import runpy
from pathlib import Path
from types import SimpleNamespace

from bs4 import BeautifulSoup

import atlas_paths as P
import evidence_store as E
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = REPORT / 'proposed-ban-source-identity-and-guard.json'
    assert not out.exists(), 'Preserve frozen exact proposals'
    pi, uri = 'Negar Kiyavash', 'https://people.epfl.ch/sadegh.khorasani?lang=en'
    aid, bid = 'epfl_person_59e56bda40ff5bfda861', 'ext:epfl:mohammadsadegh-khorasani'
    native_path = P.data('students.json', 'epfl')
    native = {r['person']: r for r in json.loads(native_path.read_text())[pi]}
    assert native[aid]['name'] == 'Sadegh Khorasani'
    assert native[bid]['name'] == 'Mohammadsadegh Khorasani'
    specifications = [
        ('https://web.archive.org/web/20220705022906id_/https://www.epfl.ch/labs/ban/members/',
         '4d18c16cb7ab847a8bc34fc6e84fc2740298fe79d47f4f20a8c7a9050df6ac3f', 2022, 'Mohammadsadegh Khorasani'),
        ('https://www.epfl.ch/labs/ban/members/',
         'd1cfa798dc4df45d108ebc80a79dec43d0597d1fc73675a18f2dee7d3812c5e6', 2025, 'Mohammadsadegh Khorasani'),
        ('https://www.epfl.ch/labs/ban/members/',
         'eec8d9fbfc4b24a5eef1787f51e446cde2c87d5e4abce2d902a11418e1c83de2', 2026, 'Sadegh Khorasani'),
    ]
    evidence, sources, observations = [], [], []
    for url, raw_sha, year, name in specifications:
        version = H['original'](url, raw_sha)
        assert version and version['year'] == year
        soup = BeautifulSoup(version['raw'].decode('utf-8'), 'html.parser')
        anchors = [a for a in soup.find_all('a', href=uri) if a.get_text(' ', strip=True) == name]
        assert len(anchors) == 1
        quote = name + ' Position Doctoral Assistant'
        assert R.norm_text(quote) in R.page_text(version['raw'])
        proof = dict(url=url, sha256=raw_sha, quote=quote, person_href=uri)
        evidence.append(proof)
        sources.append(dict(source=H['summary'](version), exact_person_anchor_label=name,
                            exact_person_anchor_href=uri, doctoral_card_quote=quote))
        observations.append(dict(type='researched_membership', role='phd', years=[year],
                                 sources=[{k: proof[k] for k in ('url', 'sha256', 'quote')}],
                                 years_basis='actual_owned_current_doctoral_card_capture_point',
                                 programme_span_not_asserted=True))
    identity = dict(school='epfl', scope='within_lab', pi=pi,
                    a=[aid, native[aid]['name']], b=[bid, native[bid]['name']],
                    verdict='same_person', canonical_name=native[aid]['name'],
                    reason='The2022/2025 full-name and2026 short-name doctoral cards in the same owned BAN lab link to the exact same public institutional person URI. Merge only these two existing lab records; preserve both names and all scientific source provenance. No global or cross-lab join.',
                    evidence=evidence)
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    probe = json.loads(probe_path.read_text())
    raw = collections.defaultdict(dict)
    for row in probe['members']:
        raw[row['pi']][row['student']] = row['pre_correction_member']
    before_a, before_b = copy.deepcopy(raw[pi][aid]), copy.deepcopy(raw[pi][bid])
    original_read = S.read
    try:
        S.read = lambda path: [copy.deepcopy(identity)]
        count = S.identity_review(SimpleNamespace(here=P.CODE, school='epfl'), raw)
    finally:
        S.read = original_read
    assert count == 1 and aid in raw[pi] and bid not in raw[pi]
    merged = raw[pi][aid]
    assert sum(len(group) for group in raw.values()) == len(probe['members']) - 1
    corr_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    existing = [r for r in json.loads(corr_path.read_text()) if r.get('school') == 'epfl'
                and r.get('pi') == pi and r['student'] == aid]
    assert len(existing) == 1
    # Preserve the approved2026 postimage; replace the old full-name2022–25
    # aggregate span with separately witnessed2022 and2025 source points.
    relations = copy.deepcopy(native[aid]['relations']) + observations[:2]
    correction = dict(school='epfl', pi=pi, student=aid, action='replace_relations',
                      expected_member_sha256=digest(merged), roles=['phd'], relations=relations,
                      reason='Refresh the exact whole-member guard after the independently reviewed same-lab source-URI identity merge. Preserve the prior approved2026 episodes and actual2022/2025 doctoral observation points; do not invent a continuous programme interval from captures.',
                      evidence=evidence)
    assert not validate([identity], json.loads((REPORT.parents[2] / 'schemas/student-identity-review.schema.json').read_text()))
    assert not validate([correction], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_exact_independent_identity_and_coupled_guard_approval',
                  scientific_inputs_changed=False, native_job=33026033, students_sha256=sha(native_path),
                  preimage_probe_sha256=sha(probe_path), corrections_input_sha256=sha(corr_path),
                  case_ids=[f'{pi}|{aid}|{bid}|source-uri-identity', f'{pi}|{aid}|merged-guard-and-episodes'],
                  identity_decision=identity, correction=correction,
                  supersedes_existing_correction=existing[0],
                  unmerged_pre_correction_members=[before_a, before_b],
                  expected_merged_pre_correction_member=merged,
                  native_records_before=[native[aid], native[bid]], primary_source_checks=sources,
                  qualification='Coupled exact proposal only. Do not apply the identity without superseding the old guarded correction, or vice versa. No scientific-store/native mutation or final precision/recall signoff. Independent approval must bind both case IDs and this exact artifact SHA.')
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), sha256=sha(out), merged_guard=correction['expected_member_sha256'])))


if __name__ == '__main__':
    main()
