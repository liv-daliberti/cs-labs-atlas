"""Read-only, isolated review of the frozen UCSD cache and policy application."""
import collections
import copy
import datetime
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

boot_spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
boot = importlib.util.module_from_spec(boot_spec)
boot_spec.loader.exec_module(boot)
P = boot.P
import census_overrides as CO
import overlay_root as O
from pihier import census, identity
from pihier.papers import reviewed_not_paper

SOURCE = '96877bc66e8e5e91917e4da3c6608c86602049b8'
PREVIOUS = '8bf448fee79953fe4f5a425694f8899660ace6af'
scratch = P.SCRATCH / 'stage5-ucsd-complete-cache-independent-20261206'
reviewer_tree = P.ROOT / 'worktrees/ucsd-stage5-review-20261206'
source_tree = P.ROOT / 'worktrees/first40-stage05-1203'
packet_path = P.SCRATCH / 'first40-stage05-20261203/ucsd-complete-cache-1206/bounded-source-application.json'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text())

def gitbytes(commit, path):
    return subprocess.check_output(['git', 'show', commit + ':' + path], cwd=source_tree)

def tracked(commit, name):
    return gitbytes(commit, 'hierarchy/ucsd/reviewed/' + name)

def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

scratch.mkdir(exist_ok=True)
packet = read(packet_path)
(scratch / 'frozen-application-packet.json').write_bytes(packet_path.read_bytes())
assert packet_path.read_bytes() == gitbytes(SOURCE, 'reports/schools/first40-stage05-20261203/ucsd-complete-cache-1206/bounded-source-application.json')
source_bytes = tracked(SOURCE, 'identity-bindings-school.json')
before_bytes = tracked(PREVIOUS, 'identity-bindings-school.json')
assert hashlib.sha256(source_bytes).hexdigest() == packet['identity_source']['sha256']
assert Path(packet['identity_source']['path']).read_bytes() == source_bytes
assert read(packet_path.parent / 'identity-bindings-before.json') == json.loads(before_bytes)
(scratch / 'before-bindings.json').write_bytes(before_bytes)
(scratch / 'candidate-bindings.json').write_bytes(source_bytes)
before = json.loads(before_bytes)
after = json.loads(source_bytes)
observed = packet['actual_new_secondary_orcid_links_withheld']
by_pi = {item['pi']: item for item in observed}
assert len(observed) == len(by_pi) == 49
raw_changes = {}
for name in set(before) | set(after):
    old, new = before.get(name, {}), after.get(name, {})
    delta = {k: {'before': old.get(k), 'after': new.get(k)} for k in set(old) | set(new) if old.get(k) != new.get(k)}
    if delta:
        raw_changes[name] = delta
        assert name in by_pi and set(delta) == {'dblp_orcid_review'}, (name, delta)
        policy = new['dblp_orcid_review']
        assert set(policy) == {'allowed', 'why', 'evidence'} and policy['allowed'] == [] and policy['evidence'] == []
        assert all(value in policy['why'] for value in by_pi[name]['candidate_orcids'])
        assert census.reviewed_dblp_orcids([{'name': name}], {name: new}) == policy
assert set(raw_changes) == set(by_pi)

backgrounds = {}
def section(path):
    def resolve(name, school=None):
        if name == 'identity-bindings-school.json':
            return path
        result = P.data(name, school, root=source_tree, layout='split')
        backgrounds[str(result)] = sha(result) if result.exists() else None
        return result
    return CO.section('ucsd', resolve=resolve)

effective_before = section(scratch / 'before-bindings.json')
effective_after = section(scratch / 'candidate-bindings.json')
effective_changes = {}
normalized_false = []
for name in set(effective_before) | set(effective_after):
    old, new = effective_before.get(name, {}), effective_after.get(name, {})
    delta = {k: {'before': old.get(k), 'after': new.get(k)} for k in set(old) | set(new) if old.get(k) != new.get(k)}
    if delta:
        effective_changes[name] = delta
        assert name in by_pi and set(delta) <= {'dblp_orcid_review', 'no_identity'}, (name, delta)
        if 'no_identity' in delta:
            assert old.get('no_identity') is None and new['no_identity'] is False
            normalized_false.append(name)
        assert not old.get('no_identity') and not new.get('no_identity')
assert set(effective_changes) == set(by_pi)

caches = {}
for label in ['canonical_cache', 'complete_preparation_authority', 'bounded_cache']:
    path = Path(packet[label]['path'])
    assert sha(path) == packet[label]['sha256']
    caches[label] = json.load(gzip.open(path))
    assert len(caches[label]['persons']) == packet[label]['persons']
canonical = caches['canonical_cache']
complete = caches['bounded_cache']
authority = caches['complete_preparation_authority']
assert complete == authority
assert Path(packet['bounded_cache']['path']).read_bytes() == Path(packet['complete_preparation_authority']['path']).read_bytes()
assert len(canonical['persons']) == 218 and len(complete['persons']) == 1248
assert all(complete['persons'][pid] == row for pid, row in canonical['persons'].items())
assert {k: v for k, v in canonical.items() if k not in ['persons', 'by_name']} == {k: v for k, v in complete.items() if k not in ['persons', 'by_name']}
old_pairs = {(name, pid) for name, ids in canonical['by_name'].items() for pid in ids}
full_pairs = {(name, pid) for name, ids in complete['by_name'].items() for pid in ids}
assert old_pairs <= full_pairs
assert all(pid in complete['persons'] for name, pid in full_pairs)

# Reproduce the *actual* 49 links from the retained bounded-native PI input.
seal_path = P.SCRATCH / 'first40-stage05-20261203/repair-ucsd-bounded-1206/ucsd/repair-input-seal.json'
seal = read(seal_path)
baseline_pis_path = O.out_part(Path(seal['overlay']), 'ucsd', 'derived', layout='school') / 'pis.json'
baseline = read(baseline_pis_path)
canonical_pis_path = P.data('pis.json', 'ucsd')
canonical_pis = {p['pi']: p for p in read(canonical_pis_path)}
assert len(baseline) == len(canonical_pis) == 252
assert {p['pi'] for p in baseline} == set(canonical_pis)
stale_secondary_orcids = []
for p in baseline:
    if p['pi'] in by_pi:
        assert not p.get('dblpOrcidReview') and not canonical_pis[p['pi']]['orcid']
        if p['orcid']:
            assert set(p['orcid']) == set(p.get('orcidFromDblp') or [])
            stale_secondary_orcids.append({'pi': p['pi'], 'orcid': p['orcid'], 'basis': 'orcidFromDblp'})
subprocess.run([sys.executable, '-I', str(Path(__file__).with_name('fresh_census.py')), str(scratch)], check=True)
fresh_baseline = read(scratch / 'fresh-before-census-pis.json')
fresh_after = read(scratch / 'fresh-after-census-pis.json')
fresh_census_receipt = read(scratch / 'fresh-census-receipt.json')
assert {p['pi'] for p in fresh_baseline} == set(canonical_pis)

excluded_pids = {p['pi']: {pid.rstrip('/') for name in [p['pi'], p.get('censusName'), *p['names']] for pid in (effective_before.get(name, {}).get('dblp_drop') or [])} for p in baseline}
excluded_orcids = {p['pi']: {value.removeprefix('https://orcid.org/').rstrip('/') for name in [p['pi'], p.get('censusName'), *p['names']] for value in (effective_before.get(name, {}).get('orcid_drop') or [])} for p in baseline}

def project(with_policies):
    pis = copy.deepcopy(fresh_after if with_policies else fresh_baseline)
    dois, titles, counts = collections.defaultdict(set), collections.defaultdict(dict), collections.Counter()
    identity.apply_dump(pis, complete, dois, titles, counts, school='ucsd', excluded_pids=excluded_pids, excluded_orcids=excluded_orcids)
    return {p['pi']: p for p in pis}, dois, titles, counts

unfiltered, before_dois, before_titles, before_counts = project(False)
filtered, after_dois, after_titles, after_counts = project(True)
derived_links = []
for name, p in unfiltered.items():
    additions = sorted(set(p['orcid']) - set(canonical_pis[name]['orcid']))
    if additions:
        derived_links.append({'pi': name, 'candidate_orcids': additions, 'candidate_dblp': p['dblp'], 'canonical_orcids': canonical_pis[name]['orcid']})
assert sorted(derived_links, key=lambda x: x['pi']) == sorted(observed, key=lambda x: x['pi'])
assert before_dois == after_dois and before_titles == after_titles
projection_changes = {}
for name, p in filtered.items():
    raw = unfiltered[name]
    delta = {k: {'before': raw.get(k), 'after': p.get(k)} for k in set(raw) | set(p) if raw.get(k) != p.get(k)}
    if delta:
        projection_changes[name] = delta
        assert name in by_pi and set(delta) <= {'orcid', 'orcidFromDblp', 'dblpOrcidReview', 'dblpOrcidsWithheld'}, (name, delta)
    assert set(p.get('orcid') or []) == set(canonical_pis[name].get('orcid') or []), name
    for field in ['dblp', 'names', 'orcid']:
        assert set(canonical_pis[name].get(field) or []) <= set(p.get(field) or []), (name, field)
    if name in by_pi:
        assert set(by_pi[name]['candidate_orcids']) <= set(p.get('dblpOrcidsWithheld') or [])
assert set(projection_changes) == set(by_pi)

# The exact 19 source-owned selectors and 7+2 holds are unchanged from the prior signed application.
prior_review = read(reviewer_tree / 'reports/schools/ucsd-bounded-review-20261206/independent-application-verdict.json')
quotations = read(reviewer_tree / 'reports/schools/ucsd-preservation26-review-20261206/primary-quotation-supplement.json')
preservation = read(reviewer_tree / 'reports/schools/ucsd-preservation26-review-20261206/casewise-verdicts.json')
assert sha(Path(packet['source_review']['path'])) == packet['source_review']['sha256']
assert sha(Path(packet['original_quotations']['path'])) == packet['original_quotations']['sha256']
assert Path(packet['source_review']['path']).read_bytes() == (reviewer_tree / 'reports/schools/ucsd-preservation26-review-20261206/casewise-verdicts.json').read_bytes()
assert Path(packet['original_quotations']['path']).read_bytes() == (reviewer_tree / 'reports/schools/ucsd-preservation26-review-20261206/primary-quotation-supplement.json').read_bytes()
selectors = []
source_artifacts = set()
for row in quotations['entries']:
    name, oa = row['pi'], row['oa']
    matches = [e for e in after[name]['not_papers'] if e.get('oa') == oa]
    assert len(matches) == 1
    e = matches[0]
    assert e in before[name]['not_papers'] and 'doi' not in e and 'work' not in e
    assert e['citation_doi'] == row['doi'] and e['evidence'] == row['evidence']
    assert e['reviewed_by'] == 'codex-ucsd-review-20261206' and e['recorded_by'] == 'codex-stage5-20261206'
    assert e['rule'] == 'R-PAP-39'
    assert reviewed_not_paper({'notPapers': [e]}, {'oa': oa, 'doi': row['doi']}) is e
    assert reviewed_not_paper({'notPapers': [e]}, {'oa': 'https://openalex.org/W-unreviewed-other-edition', 'doi': row['doi'], 'title': e['title']}) is None
    for evidence in e['evidence']:
        assert sha(Path(evidence['artifact'])) == evidence['sha256']
        source_artifacts.add(evidence['artifact'])
    selectors.append({'pi': name, 'oa': oa, 'source_entry_exact': True, 'same_doi_other_oa_not_matched': True})
assert len(selectors) == 19
holds = [r['relationship'] for r in preservation['cases'] if r['verdict'] == 'HOLD_PRESERVE']
assert packet['preserved_pi_holds'] == holds
assert packet['preserved_student_holds'] == [r['relationship'] for r in preservation['student_cases'] if r['verdict'] == 'HOLD_PRESERVE']
assert packet['allowed_missing_student_links'] == [r for r in preservation['student_cases'] if r['verdict'] == 'PASS_EXCLUSION']
assert {(r['pi'], r['oa']) for r in packet['exact_oa_only_exclusions']} == {(r['pi'], r['oa']) for r in quotations['entries']}
for h in holds:
    assert reviewed_not_paper({'notPapers': effective_after[h['pi']].get('not_papers') or []}, h) is None
audit_bytes = tracked(SOURCE, 'audit-identity.json')
assert audit_bytes == tracked(PREVIOUS, 'audit-identity.json') == Path(packet['signed_four_case_audit']['path']).read_bytes()
assert hashlib.sha256(audit_bytes).hexdigest() == packet['signed_four_case_audit']['sha256'] == '137f0284de7448810323782ec2503288381c4cd3ba110aff5c8ae4f980d589ba'
audit = json.loads(audit_bytes)
assert audit['reviewer'] == 'codex-ucsd-review-20261206' and len(audit['verdicts']) == 4
assert all(v['verdict'] == 'pass' for v in audit['verdicts'])
assert all(effective_before[name] == effective_after[name] for name in audit['sample'])
unchanged_sources = {}
for name in ['group-source-evidence.json', 'pi-publication-lists.json']:
    assert tracked(SOURCE, name) == tracked(PREVIOUS, name)
    unchanged_sources[name] = hashlib.sha256(tracked(SOURCE, name)).hexdigest()
local_pages = P.data('dblp-dump-pages-school.json.gz', 'ucsd')
assert not local_pages.exists()
global_pages = P.data('dblp-dump-pages.json.gz')
global_state = {'path': str(global_pages), 'exists': global_pages.exists(), 'bytes': global_pages.stat().st_size if global_pages.exists() else None, 'modified_ns': global_pages.stat().st_mtime_ns if global_pages.exists() else None}
assert global_state == prior_review['global_pages_observed']

module_hashes = {}
for relative in ['tools/pihier/identity.py', 'tools/pihier/census.py', 'tools/census_overrides.py', 'tools/pihier/papers.py']:
    current = source_tree / relative
    assert current.read_bytes() == gitbytes(SOURCE, relative)
    module_hashes[relative] = sha(current)

result = {
    'reviewer': 'codex-ucsd-review-20261206', 'at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'verdict': 'PASS_SOURCE_CACHE_AND_SECONDARY_ID_CONTAINMENT_ONLY', 'source_commit': SOURCE, 'previous_reviewed_source_commit': PREVIOUS,
    'frozen_application_sha256': sha(packet_path), 'identity_source_sha256': packet['identity_source']['sha256'], 'signed_audit_sha256': packet['signed_four_case_audit']['sha256'],
    'runtime_persons': 1248, 'runtime_cache_byte_exact_frozen_complete_authority': True, 'canonical_218_person_records_fields_exact': True,
    'all_existing_name_pid_pairs_retained': True, 'canonical_name_pid_pairs': len(old_pairs), 'new_name_pid_pairs': len(full_pairs - old_pairs),
    'other_cache_fields_exact': True, 'all_record_bibliographies_unchanged_from_frozen_authority': True,
    'raw_source_policy_changes': raw_changes, 'effective_override_changes': effective_changes,
    'standard_CO_bind_absent_to_false_names': sorted(normalized_false), 'prior_true_identity_holds_removed': [],
    'actual_unapproved_secondary_orcid_PIs': len(derived_links), 'actual_unapproved_secondary_orcid_links': sum(len(r['candidate_orcids']) for r in derived_links),
    'independently_reproduced_actual_links': sorted(derived_links, key=lambda x: x['pi']),
    'all_new_provider_links_withheld_in_actual_apply_dump': True, 'all_prior_ORCID_links_retained': True,
    'projection_only_policy_and_ORCID_metadata_changed': True, 'all_DBLP_DOI_and_title_anchors_identical_with_or_without_policy': True,
    'actual_projection_old_DBLP_names_ORCID_anchors_preserved': True, 'projection_casewise_changes': projection_changes,
    'projection_baseline': {'path': str(baseline_pis_path), 'sha256': sha(baseline_pis_path), 'seal_path': str(seal_path), 'seal_sha256': sha(seal_path)},
    'actual_containment_projection_uses_fresh_stock_preidentity_census': True,
    'fresh_census_receipt': fresh_census_receipt,
    'earlier_bounded_trial_preexisting_unreviewed_secondary_orcids': stale_secondary_orcids,
    'no_work_scopes_or_global_identity_policies_added': True, 'same_exact19_OA_only_selectors': selectors, 'rehashed_primary_quotation_bodies': len(source_artifacts),
    'seven_PI_holds_not_selected_by_exclusions': True, 'two_PIM_student_holds_exact': True, 'only_two_supported_student_exclusions_allowlisted': True,
    'four_case_audit_byte_exact_and_facts_unchanged': True, 'other_reviewed_sources_exact': unchanged_sources,
    'local_pagination_absent': True, 'global_pages_unchanged_since_prior_review': global_state,
    'background_effective_override_input_hashes': backgrounds, 'actual_loaded_module_hashes_equal_source_commit': module_hashes,
    'source_or_canonical_written_by_reviewer': False, 'native_stage_or_delivery_approved': False,
    'limitations': [
        'Actual apply_dump projection and exact source/cache application only. No new full native replay, stage5 pass or canonical delivery is certified. Relationship and metadata preservation still require completed native guard evidence.',
        '1248 is the byte-exact retained school candidate preparation, not a newly proved complete global namesake universe. Existing automatic identity deductions retain their stock guards; no new manual person approval or secondary ORCID ownership judgment is made.',
        '42 policy-only entries normalize previously absent no_identity to false under existing CO.bind; no prior true hold changes. The 19 source judgments and actual four-case audit carry forward only on verified unchanged facts. Earlier failed bounded native trial and all seven unresolved PI/two PIM student holds remain preserved.'
    ]
}
dump(scratch / 'independent-application-verdict.json', result)
print('PASS_SOURCE_CACHE_AND_SECONDARY_ID_CONTAINMENT_ONLY', len(complete['persons']), len(derived_links), 'ORCID_PIs', len(normalized_false), 'normalized_false', len(selectors), 'selectors')
print('VERDICT_SHA256', sha(scratch / 'independent-application-verdict.json'))
