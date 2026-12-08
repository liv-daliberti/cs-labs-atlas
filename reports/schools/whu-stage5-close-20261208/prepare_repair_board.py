"""Account for every finding in the last 59-item native result before another final audit."""
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import census_overrides as CO
import stage_gate as G

source = Path(__file__).resolve().parents[3]
report = source / 'reports/schools/whu-stage5-close-20261208'
scratch = P.SCRATCH / 'whu-stage5-close-20261208'
last = json.loads((scratch / 'eleven-native-probe-32782996/gates.json').read_text())['5']['items']
assert len(last) == 59
audits = [i for i in last if i.startswith('identity audit')]
findings = [i for i in last if i not in audits]
assert len(findings) == 58 and len(audits) == 1
people = {x['name']: x for x in G.pis_of('whu')}
ov = CO.section('whu', resolve=lambda n, school=None: P.data(n, school, root=source, layout='split'))
lists = json.loads(P.data('pi-publication-lists.json', 'whu', root=source, layout='split').read_text())
reasons = json.loads(P.data('lab-coverage-reasons.json', 'whu', root=source, layout='split').read_text())


def receipt(name):
    p = report / name
    assert p.is_file(), p
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


receipts = [receipt(n) for n in (
    'positive-four-and-coverage-twelve-application.json', 'final-nine-bounded-application.json',
    'final-four-source-application.json', 'independent-eleven-review/coverage-twelve-independent-review.json',
    'gap-source-agent/final-nine-whole-profile-class-review.json',
    'home-reviewer-extra-four/four-case-source-review-receipt.json')]
cases = []
for name in sorted({i.split(':')[0] for i in findings}):
    o = ov.get(name) or {}
    basis = G.identity_basis(people[name], o, lists.get(name))
    assert basis, ('Unresolved identity source finding', name)
    reason = (reasons.get(name) or {}).get('papers') or {}
    held = bool(o.get('no_identity') and o.get('why_no_identity'))
    positive = name == '怀念' and o.get('openalex') == ['https://openalex.org/A5076436026']
    assert reason.get('why') or held or positive, ('Unexplained zero native yield', name)
    if reason:
        assert len(reason.get('sources_checked') or []) >= 2, name
    if held:
        assert len(o.get('no_identity_sources') or []) >= 2, name
    cases.append(dict(id='person-' + name, person=name, status='resolved',
                      original_findings=[i for i in findings if i.startswith(name + ':')],
                      source_disposition=basis, researched_papers_reason=reason or None,
                      bounded_hold_reason=o.get('why_no_identity') if held else None,
                      expected_new_native_authorships=3 if positive else None,
                      native_positive_admission_must_be_verified=positive,
                      receipts=receipts, receipt=receipts[0]))
assert len(cases) == 31 and sum(len(c['original_findings']) for c in cases) == 58
prior_repairs = {'刘峰', '应时', '陈珉', '田天', '伍春香', '喻丹丹', '安杨', '康卓', '李春葆', '贺莲', '高建华'}
board = dict(schema=1, school='whu', worker='codex-stage5-20261208',
             prepared_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
             original_native_findings=59, individual_source_findings=58, individuals=31,
             source_cases=cases, cases=cases, all_non_audit_source_findings_resolved=True,
             audit_staleness_finding=audits[0],
             final_audit_not_drawn_at_source_freeze=True,
             final_identity_audit='Draw once after complete source-batch native validation; every owned-work identity is mandatory, all current bounded holds remain visible.',
             supplemental_identity_review='Independently review Huai D0011 medium OpenAlex binding and every newly admitted work explicitly, because current stock WHU audit population omits positive OpenAlex bindings.',
             homes_audit=receipt('homes-independent/signed-audit.json'),
             broad_scope=dict(retained_original_work_rows=136646, retained_pages=691, complete_pinned_DBLP_records=12928181,
                              legacy_and_current_Han_profile_routes='All literal profile generations checked for the unresolved blank-profile class; actual older rich CVs restored owned-work evidence in Yin, Mai and Zeng Ping cases.',
                              publication_and_identifier_namesakes='Exact raw names, target authorships, numbered DBLP bylines and known publisher works retained; discovery variants are never global identity grants.'),
             allowed_changed_people=sorted(prior_repairs | {c['person'] for c in cases}),
             scientific_mutation_bounds='Preserve every admitted faculty, role, period, name, anchor, member, paper and student-paper fact. No shared override edits, no new calendar interval, no paper-date change, no gate waiver or threshold change.',
             reviewed_source_sha256={n: hashlib.sha256(P.data(n, 'whu', root=source, layout='split').read_bytes()).hexdigest()
                                    for n in ('census-overrides-school.json', 'identity-bindings-school.json', 'pi-publication-lists.json', 'lab-coverage-reasons.json', 'audit-homes.json')},
             school_complete=False, canonical_changed=False)
(report / 'repair-board.json').write_text(json.dumps(board, ensure_ascii=False, indent=2) + '\n')
print('COMPLETE_SOURCE_BOARD', len(cases), 'people;', len(findings), 'source findings; final audit pending', flush=True)
