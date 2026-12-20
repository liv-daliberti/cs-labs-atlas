"""Freeze only the source-proven same-lab Mario thesis-record identity chain."""
import copy
import hashlib
import json
import re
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    fact_path = REPORT / 'independent-r9-precision-error-source-class-facts.json'
    assert sha(fact_path) == 'cf1f6887e81ab45690efb9305d87c10e783751d8cb006de41a92025dbb4adda3'
    fact = next(f for f in json.loads(fact_path.read_text())['identity_source_facts'] if f['disposition'].startswith('positive_within_lab_same_formal'))
    pi = 'Martin Jaggi'
    aid, bid = 'epfl_person_ae1e3006a00e0c50f78d', 'ext:epfl:mario-drumond'
    native = {r['person']: r for r in R._students('epfl')[pi]}
    assert native[aid]['name'] == 'Mario Paulo Drumond Lages De Oliveira' and native[bid]['name'] == 'Mario Drumond'
    evidence = []
    for key in ('short_name_anchor', 'owned_PI_anchor'):
        anchor = fact[key]
        v = H['original'](anchor['url'], anchor['sha256'])
        assert v
        soup = BeautifulSoup(v['raw'], 'html.parser')
        links = [a for a in soup.find_all('a', href=anchor['href']) if a.get_text(' ', strip=True) == anchor['literal_name']]
        assert len(links) == 1
        evidence.append(dict(url=anchor['url'], sha256=anchor['sha256'], quote=anchor['literal_name']))
    meta = fact['institutional_metadata_source']
    path = Path(meta['receipt']['raw_path'])
    assert sha(path) == meta['sha256']
    text = path.read_text()
    # Select the one bibliographic record through its stable formal record ID;
    # inspect only identifiers, author, advisers, type and issue metadata.
    records = [m.group() for m in re.finditer(r'<record\b[^>]*>.*?</record>', text, re.S) if re.search(r'<datafield tag="035"[^>]*>\s*<subfield code="a">280118</subfield>', m.group())]
    assert len(records) == 1
    record = records[0]
    for tag in ('024', '035', '260', '700', '720'):
        fields = re.findall(r'<datafield tag="' + tag + r'"[^>]*>.*?</datafield>', record, re.S)
        if tag == '720':
            fields = [f for f in fields if 'Jaggi, Martin' in f]
        assert fields
        evidence.extend(dict(url=meta['url'], sha256=meta['sha256'], quote=f) for f in fields)
    assert all(x in record for x in ['10.5075/epfl-thesis-10265', 'Drumond Lages De Oliveira, Mario Paulo', '243976', 'Jaggi, Martin', '2020'])
    decision = dict(school='epfl', scope='within_lab', pi=pi, a=[aid, native[aid]['name']], b=[bid, native[bid]['name']], verdict='same_person', canonical_name=native[aid]['name'], reason='Own MLO MarioDrumond link points to exact formal record280118. Its original MARC035280118/DOI10265 gives full authorDrumondLagesDeOliveira,MarioPaulo/SCIPER243976, EPFL2020 and Jaggi/Falsafi directors; owned PI full-name2020 alumni anchor links the same DOI. Merge only these two within-Jaggi records. No name-only/global identity or degree-conferral inference.', evidence=evidence)
    probe_path = BASE / 'all-member-preimages-r9-repair-inputs.json'
    raw = {r['student']: copy.deepcopy(r['pre_correction_member']) for r in json.loads(probe_path.read_text())['members'] if r['pi'] == pi}
    unmerged = [copy.deepcopy(raw[i]) for i in (aid, bid)]
    old_read = S.read
    try:
        S.read = lambda path: [copy.deepcopy(decision)]
        assert S.identity_review(SimpleNamespace(here=P.CODE, school='epfl'), {pi: raw}) == 1
    finally:
        S.read = old_read
    merged = raw[aid]
    assert bid not in raw and 'Mario Drumond' in merged['aliases']
    existing = [r for r in E.find('epfl', 'student-corrections.json') if r[-1].get('pi') == pi and r[-1].get('student') in [aid, bid] + merged.get('merged', [])]
    assert len(existing) == 1 and existing[0][-1]['student'] == aid
    assert existing[0][-1]['expected_member_sha256'] == digest(unmerged[0])
    relations = copy.deepcopy(native[aid]['relations'])
    correction = dict(school='epfl', pi=pi, student=aid, action='replace_relations', expected_member_sha256=digest(merged), relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)), reason='After the exact formal-record identity merge, preserve both source-bound owned2020 doctoral-alumnus and typed institutional2020 doctoral issue/adviser events. The short-name undated former roster remains provenance and alias, not an independently dated2020 or capture-year programme claim.', evidence=evidence, source_holds=[dict(previous_short_name_relations=native[bid]['relations'], qualification='Undated former student label survives as positive historical provenance.2020 is established by the same-identity owned/typed thesis originals, not by the undated roster alone.')])
    identity_case_id = f'{pi}|{aid}|{bid}|R9-formal-thesis-identity'
    correction_case_id = f'{pi}|{aid}|R9-merged-guard-and-doctoral-events'
    identity = dict(case_id=identity_case_id, identity_decision=decision, coupled_correction_case_id=correction_case_id, expected_merged_pre_correction_member=merged, unmerged_pre_correction_members=unmerged, native_records_before=[native[i] for i in (aid, bid)], independently_reviewed_source_facts=fact)
    case = dict(case_id=correction_case_id, name=native[aid]['name'], correction=correction, R9_native_member=native[aid], pre_correction_member=merged, expected_member_sha256=digest(merged), coupled_identity_case_id=identity_case_id, supersedes_evidence_id=existing[0][0], supersedes_existing_correction=existing[0][-1])
    for layer, rows in [('student-identity-review', [decision]), ('student-corrections', [correction])]:
        assert not validate(rows, json.loads((REPORT.parents[2] / f'schemas/{layer}.schema.json').read_text()))
    output = REPORT / 'proposed-r9-mario-formal-thesis-identity.v1.json'
    assert not output.exists()
    result = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_exact_coupled_identity_guard_and_full_gather_independent_review', input_bindings=dict(independent_source_facts=dict(path=str(fact_path), sha256=sha(fact_path)), preimage_probe=dict(path=str(probe_path), sha256=sha(probe_path)), native=R.bindings('epfl')), identity_cases=[identity], correction_cases=[case], new_membership_cases=[], scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(identities=1, coupled_guards=1, merged_guard=digest(merged), sha256=sha(output))))


if __name__ == '__main__':
    main()
