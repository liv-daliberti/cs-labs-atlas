"""Account for only ten independently reviewed transitions; retain literal differences."""
import hashlib
import importlib.util
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError('Reconciliation guards require assertions enabled.')

HERE = Path(__file__).resolve().parent
APPROVALS = {
    'independent-review/five-rpap26-transition-verdicts.signed.json':
        '24f50684678b7b6ac8dad00767e85641f2469c94efbeb8461040d675561213bd',
    'independent-review/nonresearch/five-nonresearch-and-42-identifiers.signed.json':
        '31f190d925b1284f1e8099bcf0bfc8ec9df735566114838c2f2c5e7c872773b1',
}
NAMES = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def row_sha(row):
    return hashlib.sha256(encoded(row).encode()).hexdigest()


def claim(row):
    return encoded({k: row.get(k) for k in ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date')})


def normalized_inputs(seal):
    out = {}
    for path, value in seal['canonical_inputs'].items():
        key = 'charter/sjtu.toml' if Path(path).name == 'sjtu.toml' else path
        assert key not in out
        out[key] = value
    return out


def reconcile(candidate, *, output_dir=None):
    candidate = Path(candidate).resolve()
    seal = read(candidate / 'input-seal.json')
    manifest = read(candidate / 'native-output-manifest.json')
    spec = importlib.util.spec_from_file_location('positive_facts', HERE.parent / 'seu-stage5-close-20261208/positive_facts.py')
    facts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(facts)
    before = facts.facts(candidate / 'admitted')
    after_dir = Path(manifest['pis.json']['path']).parent
    after = facts.facts(after_dir)
    missing = {k: sorted(v - after[k]) for k, v in before.items() if v - after[k]}
    literal = read(candidate / 'preservation.json')
    assert missing == literal['missing']
    assert literal['all_admitted_facts_preserved'] == (not missing)
    old_rows = {encoded(r): r for r in facts.read(candidate / 'admitted/lab_papers.jsonl.gz')}
    new_rows = {encoded(r): r for r in facts.read(after_dir / 'lab_papers.jsonl.gz')}
    allowed = {'lab_paper_claims': set(), 'lab_paper_edition_identifiers': set()}
    transitions, archived, receipts = [], [], {}
    for relative, checksum in APPROVALS.items():
        path = HERE / relative
        assert sha(path) == checksum
        doc = read(path)
        assert doc['school'] == 'sjtu' and doc['reviewer'] == 'codex-sjtu-final-review-1208'
        assert doc['native_job'] == '32791218' and not doc['completion_asserted']
        failed_preservation = Path(doc['immutable_failed_preservation']['path'])
        assert sha(failed_preservation) == doc['immutable_failed_preservation']['sha256']
        failed = failed_preservation.parent
        assert read(failed_preservation)['all_admitted_facts_preserved'] is False
        assert sha(failed / 'input-seal.json') == doc['input_seal_sha256']
        assert sha(failed / 'output-receipt.json') == doc['native_output_receipt_sha256']
        original_seal = read(failed / 'input-seal.json')
        assert seal['private_patches'] == original_seal['private_patches']
        assert normalized_inputs(seal) == normalized_inputs(original_seal)
        assert sha(candidate / 'identity-source-frame.json') == sha(failed / 'identity-source-frame.json')
        for name in NAMES:
            assert sha(candidate / 'admitted' / name) == sha(failed / 'admitted' / name)
        for ref in doc['evidence'].values():
            if isinstance(ref, dict) and ref.get('path') and ref.get('sha256'):
                assert sha(ref['path']) == ref['sha256'], ref
        assert len(doc['reviewed_transitions']) == 5
        covered_claims, covered_ids = set(), set()
        for item in doc['reviewed_transitions']:
            old = item['before_observation']
            assert row_sha(old) == item['before_observation_sha256_canonical_json']
            assert encoded(old) in old_rows
            atom = claim(old)
            assert item['exact_missing_atom_kind'] == 'lab_paper_claims'
            assert atom == item['exact_missing_atom'] and atom in missing.get('lab_paper_claims', [])
            assert atom not in allowed['lab_paper_claims']
            new = item['after_observation']
            if new is not None:
                assert item['verdict'] == 'approve_exact_existing_policy_date_projection_only'
                assert row_sha(new) == item['after_observation_sha256_canonical_json']
                assert encoded(new) in new_rows and claim(new) == item['exact_after_atom']
                assert set(k for k in set(old) | set(new) if old.get(k) != new.get(k)) <= {'year', 'date', 'dated_by', 'identity'}
                assert new['dated_by']['oa_date'] == old['date']
                assert new['dated_by'] == item['replayed_ordinary_basis']
                assert new['date'] == item['replayed_ordinary_date'] == str(new['dated_by']['venue_year'])
                assert new['appointment'] == old['appointment'] == item['same_supported_appointment']
                assert new['dated_by']['dblp_key'] == item['exact_owned_dblp_publication']['record']['key']
                assert item['full_original_author_lists_equal'] is True
                assert item['covered_missing_edition_identifier_atoms'] == []
            else:
                assert item['verdict'] == 'approve_exact_existing_policy_exclusion_only'
                assert item['all_other_old_observations_unmodified_by_this_authorization'] is True
                for identifier in item['covered_missing_edition_identifier_atoms']:
                    assert identifier in missing.get('lab_paper_edition_identifiers', [])
                    parsed = json.loads(identifier)
                    assert parsed['pi'] == old['pi']
                    assert any(r.get(parsed['kind']) == parsed['identifier'] for r in [old] + old.get('editions', []))
                    assert identifier not in allowed['lab_paper_edition_identifiers']
                    covered_ids.add(identifier)
                # The native report caps each rejection sample at ten. An exact
                # independently inspected later column need not occur in it.
                assert item['rule_tag'] in {'conference_abstract', 'invited_abstract', 'column'}
                assert item['source_check_indices'] and item['reason']
            covered_claims.add(atom)
            archived.append(old)
            transitions.append(dict(id=item['id'], pi=item['pi'], verdict=item['verdict'], policy=item['policy'],
                                    before_sha256=row_sha(old), after_sha256=row_sha(new) if new else None,
                                    missing_atom=atom, reviewed_receipt_sha256=checksum,
                                    covered_edition_identifier_atoms=item['covered_missing_edition_identifier_atoms']))
        assert covered_claims == set(doc['only_covered_missing_atoms'])
        assert covered_ids == set(doc['covered_missing_edition_identifier_atoms'])
        allowed['lab_paper_claims'].update(covered_claims)
        allowed['lab_paper_edition_identifiers'].update(covered_ids)
        receipts[relative] = checksum
    assert len(transitions) == 10 and len(allowed['lab_paper_claims']) == 10
    assert len(allowed['lab_paper_edition_identifiers']) == 42
    unexplained = {k: sorted(set(values) - allowed.get(k, set())) for k, values in missing.items()
                   if set(values) - allowed.get(k, set())}
    assert all(allowed[k] <= set(missing.get(k, [])) for k in allowed)
    result = dict(literal_native_facts_preserved=not missing, all_admitted_facts_preserved=not missing,
                  all_valid_admitted_facts_preserved=not unexplained, prior_observations_archived=True,
                  literal_missing=missing, unexplained_missing=unexplained, reviewed_transitions=transitions,
                  independent_review_receipt_hashes=receipts,
                  archive=dict(observations=archived, sha256=row_sha(archived)),
                  baseline_hashes={n: sha(candidate / 'admitted' / n) for n in NAMES},
                  native_output_hashes={n: sha(after_dir / n) for n in NAMES},
                  scientific_source_patches=seal['private_patches'],
                  identity_source_frame_sha256=sha(candidate / 'identity-source-frame.json'))
    if output_dir is not None:
        destination = Path(output_dir)
        destination.mkdir(parents=True, exist_ok=True)
        path = destination / 'reconciliation.json'
        assert not path.exists()
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result
