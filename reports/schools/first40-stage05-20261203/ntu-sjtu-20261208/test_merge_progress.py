"""Focused rejection tests for final report provenance and no-waiver guards."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import sys
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('two_progress_merge', Path(__file__).with_name('merge_progress.py'))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


def passing():
    return dict(school='ntu', gates={str(i): dict(gate='pass', open=0, items=[],
        unwaived_items=[], waived_items=[], waiver=None) for i in range(6)})


class StrictEvidence(unittest.TestCase):
    def test_absent_report_aliases_are_accounted_without_fabricated_files(self):
        account = M.runpy.run_path(str(Path(__file__).with_name('account_targets.py')))['account']
        with tempfile.TemporaryDirectory(prefix='og40-absent-output-') as temporary:
            root = Path(temporary)
            candidate = root / 'candidate'
            names = ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
                     'report.json', 'report.md', 'home-departments-school.json', 'census-faculty.json',
                     'collection.json.gz', 'listings.json', 'census-report.md']
            def canonical(name):
                return root / ('report.md' if name == 'census-report.md' else name)
            manifest = {name: dict(path=str(candidate / name),
                                  fingerprint=None if name.endswith('report.md') else {'sha256': 'fixture'})
                        for name in names}
            preimages = {name: dict(path=str(canonical(name)), fingerprint=copy.deepcopy(row['fingerprint']))
                         for name, row in manifest.items()}
            delivered = [dict(destination=str(canonical(name))) for name in names if not name.endswith('report.md')]
            absent = account(manifest, preimages, delivered, canonical, candidate)
            self.assertEqual(len(absent), 1)
            self.assertEqual(set(absent[0]['logical_names']), {'report.md', 'census-report.md'})
            preimages['report.md']['fingerprint'] = {'sha256': 'prior meaningful report'}
            with self.assertRaises(AssertionError):
                account(manifest, preimages, delivered, canonical, candidate)
            preimages['report.md']['fingerprint'] = None
            canonical('report.md').write_bytes(b'unexpected report')
            with self.assertRaises(AssertionError):
                account(manifest, preimages, delivered, canonical, candidate)
            canonical('report.md').unlink()
            with self.assertRaises(AssertionError):
                account(manifest, preimages, delivered[:-1], canonical, candidate)

    def test_both_signed_evidence_schemas_are_rehashed(self):
        helper = M.runpy.run_path(str(Path(__file__).with_name('recheck_evidence.py')))
        with tempfile.TemporaryDirectory(prefix='og40-review-originals-') as temporary:
            root = Path(temporary)
            original = root / 'original'
            original.write_bytes(b'actual synthetic source')
            ledger = root / 'ledger.json'
            document = {'evidence': {'named_source': M.source_ref(original),
                                     str(original): M.digest(original)},
                        'source_checks': M.source_ref(original)}
            M.dump(ledger, document)
            checker = types.SimpleNamespace(HERE=root, APPROVALS={'ledger.json': M.digest(ledger)})
            self.assertEqual(helper['recheck'](checker), {str(original): M.digest(original)})
            original.write_bytes(b'changed source')
            with self.assertRaises(AssertionError):
                helper['recheck'](checker)
            original.write_bytes(b'actual synthetic source')
            ledger.write_text(ledger.read_text() + ' ')
            with self.assertRaises(AssertionError):
                helper['recheck'](checker)

    def test_finite_reconciliation_requires_replay_and_unchanged_receipts(self):
        # Exercise the report boundary with synthetic receipts; the actual
        # school checker has separate full-source regression controls.
        with tempfile.TemporaryDirectory(prefix='og40-finite-proof-') as temporary:
            root = Path(temporary)
            candidate = root / 'candidate'
            candidate.mkdir()
            result = dict(literal_missing={'lab_paper_claims': ['finite old atom']},
                          unexplained_missing={}, reviewed_transitions=['finite transition'])
            M.dump(candidate / 'reconciliation.json', result)
            applied = root / 'applied.json'
            M.dump(applied, {'checks': {'receipt_sha256': {
                'reconciliation.json': M.digest(candidate / 'reconciliation.json')}}})
            record = dict(all_admitted_facts_preserved=False, literal_native_facts_preserved=False,
                all_valid_admitted_facts_preserved=True, prior_observations_archived=True,
                unexplained_missing={}, producer_commit='synthetic-producer', candidate=str(candidate),
                reviewed_conservation=result, missing=result['literal_missing'],
                applied_receipt=M.source_ref(applied))
            checker = types.SimpleNamespace(reconcile=lambda unused: copy.deepcopy(result))
            evidence = root / 'original'
            evidence.write_bytes(b'exact synthetic evidence')
            ledger = root / 'ledger.json'
            M.dump(ledger, {'evidence': {str(evidence): M.digest(evidence)},
                            'source_checks': M.source_ref(evidence)})
            checker.HERE = root
            checker.APPROVALS = {'ledger.json': M.digest(ledger)}
            loader = types.SimpleNamespace(exec_module=lambda unused: None)
            with patch.object(M, 'ROOT', root), \
                 patch.object(M.subprocess, 'check_output', return_value=''), \
                 patch.object(M.importlib.util, 'spec_from_file_location', return_value=types.SimpleNamespace(loader=loader)), \
                 patch.object(M.importlib.util, 'module_from_spec', return_value=checker):
                M.reviewed_conservation('sjtu', record)
                for field, value in [('all_valid_admitted_facts_preserved', False),
                                     ('prior_observations_archived', False),
                                     ('unexplained_missing', {'extra_loss': ['unreviewed']}),
                                     ('missing', {'lab_paper_claims': ['extra loss']}),
                                     ('reviewed_conservation', dict(result, reviewed_transitions=['changed']))]:
                    bad = copy.deepcopy(record)
                    bad[field] = value
                    with self.subTest(field=field), self.assertRaises(AssertionError):
                        M.reviewed_conservation('sjtu', bad)
                with self.assertRaises(AssertionError):
                    M.reviewed_conservation('ntu', record)
                with patch.object(M.subprocess, 'check_output', return_value='changed-checker.py\n'), \
                     self.assertRaises(AssertionError):
                    M.reviewed_conservation('sjtu', record)
                M.dump(candidate / 'reconciliation.json', dict(result, reviewed_transitions=['changed']))
                with self.assertRaises(AssertionError):
                    M.reviewed_conservation('sjtu', record)
                M.dump(candidate / 'reconciliation.json', result)
                applied.write_text(applied.read_text() + ' ')
                with self.assertRaises(AssertionError):
                    M.reviewed_conservation('sjtu', record)
                M.dump(applied, {'checks': {'receipt_sha256': {'reconciliation.json': 'stale'}}})
                record['applied_receipt'] = M.source_ref(applied)
                with self.assertRaises(AssertionError):
                    M.reviewed_conservation('sjtu', record)

    def test_all_finding_and_waiver_fields_are_rejected(self):
        M.strict_gates(passing())
        for field, value in [('gate', 'waived'), ('open', 1), ('items', ['finding']),
                             ('unwaived_items', ['finding']), ('waived_items', ['finding']),
                             ('waiver', {'reason': 'waived'})]:
            with self.subTest(field=field):
                row = passing()
                row['gates']['5'][field] = value
                with self.assertRaises(AssertionError):
                    M.strict_gates(row)

    def test_terminal_slurm_state_required(self):
        for status in ['42|RUNNING|0:0\n', '42|FAILED|1:0\n', '42|COMPLETED|1:0\n', '43|COMPLETED|0:0\n']:
            with self.subTest(status=status), patch.object(M.subprocess, 'check_output', return_value=status):
                with self.assertRaises(AssertionError):
                    M.successful_job('42')
        with patch.object(M.subprocess, 'check_output', return_value='42|COMPLETED|0:0\n'):
            self.assertEqual(M.successful_job('42')['state'], 'COMPLETED')

    def test_canonical_hashes_paths_and_root_verification_contract(self):
        with tempfile.TemporaryDirectory(prefix='og40-report-proof-') as temporary:
            root = Path(temporary)
            names = ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'report.json']
            for name in names:
                (root / name).write_bytes(name.encode())
            (root / 'audit-identity.json').write_bytes(b'independently signed synthetic audit')
            class Routes:
                @staticmethod
                def data(name, key):
                    return root / name
            verification = dict(passing(), canonical=True, all_0_to_5_pass=True,
                all_admitted_facts_preserved=True, literal_native_facts_preserved=True,
                all_valid_admitted_facts_preserved=True, prior_observations_archived=True,
                unexplained_missing={}, independently_signed_audit_sha256=M.digest(root / 'audit-identity.json'),
                missing={}, producer_state='COMPLETED',
                producer_exit_code='0:0', canonical_outputs={name: dict(path=str(root / name),
                    sha256=M.digest(root / name)) for name in names})
            path = root / 'verification.json'
            def save(value):
                path.write_text(json.dumps({'schools': {'ntu': value}}))
            audit_pins = patch.dict(M.SIGNED_AUDITS, ntu=M.digest(root / 'audit-identity.json'))
            audit_pins.start()
            self.addCleanup(audit_pins.stop)
            save(verification)
            self.assertEqual(set(M.delivery_proof(path, 'ntu', Routes)['verified_canonical_files']), set(names))
            for field, value in [('missing', {'old_fact': ['removed']}), ('producer_state', 'RUNNING'),
                                 ('all_admitted_facts_preserved', False)]:
                bad = copy.deepcopy(verification)
                bad[field] = value
                save(bad)
                with self.subTest(field=field), self.assertRaises(AssertionError):
                    M.delivery_proof(path, 'ntu', Routes)
            bad = copy.deepcopy(verification)
            other = root / 'private-copy'
            other.write_bytes((root / 'pis.json').read_bytes())
            bad['canonical_outputs']['pis.json']['path'] = str(other)
            save(bad)
            with self.assertRaises(AssertionError):
                M.delivery_proof(path, 'ntu', Routes)
            save(verification)
            (root / 'pis.json').write_bytes(b'changed after verification')
            with self.assertRaises(AssertionError):
                M.delivery_proof(path, 'ntu', Routes)

    def test_direct_or_legacy_receipts_cannot_skip_independent_conservation(self):
        with tempfile.TemporaryDirectory(prefix='og40-legacy-receipt-') as temporary:
            path = Path(temporary) / 'proof.json'
            for receipt in [dict(applied=True, checks={}, rows=[]),
                            dict(passing(), canonical=True, files=[]),
                            dict(passing(), canonical=True, all_0_to_5_pass=True,
                                 canonical_outputs={}, all_admitted_facts_preserved=True)]:
                M.dump(path, receipt)
                with self.subTest(receipt=receipt), self.assertRaises((AssertionError, KeyError)):
                    M.delivery_proof(path, 'ntu', types.SimpleNamespace())

    def test_fixture_bundle_preserves_38_rows_and_previous_checkpoint(self):
        # Entirely synthetic temporary evidence: no real school is certified.
        with tempfile.TemporaryDirectory(prefix='og40-report-bundle-fixture-') as temporary:
            root = Path(temporary)
            recipe = root / 'reports/schools/easy-wins-20261126'
            cohort = root / 'reports/schools/first40-stage05-20261203'
            recipe.mkdir(parents=True)
            cohort.mkdir(parents=True)
            names = ['ntu', 'sjtu', 'whu', 'seu', 'michigan', 'hit', 'kaist', 'uestc']
            names += ['fixture_school_' + str(i) for i in range(32)]
            old_progress = []
            old_status = []
            for name in names:
                row = passing()
                row.update(school=name, published=True, measured_at_utc='2026-12-08T00:00:00+00:00',
                    pis=2, pis_with_papers=1, pi_paper_rows=1, unique_papers=1, student_rows=0,
                    sources={}, source_signatures={}, inputs_changed_during_read=[])
                if name in ('ntu', 'sjtu', 'michigan', 'hit', 'kaist', 'uestc'):
                    row['gates']['5'].update(gate='fail', open=1, items=['fixture finding'], unwaived_items=['fixture finding'])
                old_progress.append(row)
                status = copy.deepcopy(row)
                if name in ('whu', 'seu'):
                    status['gates']['5'].update(gate='fail', open=1, items=['fixture finding'], unwaived_items=['fixture finding'])
                complete = status['gates']['5']['gate'] == 'pass'
                status.update(all_0_to_5_pass=complete, open_findings=[] if complete else [{'finding': 'fixture finding'}],
                    finding_counts={} if complete else {'other': 1}, openalex_candidates=0)
                old_status.append(status)
            M.dump(recipe / 'snapshot.json', {'rows': old_progress})
            for filename in M.PROGRESS_FILES:
                if filename != 'snapshot.json':
                    (recipe / filename).write_text('previous fixture report')
            M.dump(recipe / 'onboarding-snapshot.json', {'rows': []})
            M.dump(recipe / 'website-publication.json', {'schools': names})
            M.dump(cohort / 'status.json', {'through_stage_5': 32, 'rows': old_status})
            (cohort / 'status.csv').write_text('previous fixture CSV')
            (cohort / 'README.md').write_text('Historical fixture checkpoint32')
            originals = {str(p): p.read_bytes() for folder in (recipe, cohort) for p in folder.iterdir() if p.is_file()}
            for key in ('whu', 'seu'):
                measurement = root / (key + '-historical-measurement.json')
                row = copy.deepcopy(next(r for r in old_progress if r['school'] == key))
                row['published'] = False
                M.dump(measurement, {'rows': [row], 'main_commit': 'fixture-history'})
                M.dump(root / f'reports/schools/{key}-stage5-close-20261208/checks/progress-refresh.json',
                    dict(school=key, state='COMPLETED', exit_code='0:0',
                         measurement_source=str(measurement), measurement_sha256=M.digest(measurement)))
            measurement_root = root / 'progress-42'
            for key in M.TARGETS:
                row = copy.deepcopy(next(r for r in old_progress if r['school'] == key))
                row['gates'] = passing()['gates']
                for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'report.json'):
                    path = root / (key + '__' + name)
                    path.write_bytes(b'synthetic fixture')
                    row['sources'][name] = str(path)
                    row['source_signatures'][name] = [path.stat().st_mtime_ns, path.stat().st_size]
                M.dump(measurement_root / key / 'snapshot.json', dict(rows=[row], main_commit='fixture-new',
                    generated_at_eastern='2026-12-08T00:00:00-05:00'))
            routes = types.SimpleNamespace(overlay_main=lambda: None,
                data=lambda name, key: root / (key + '__' + name))
            def render(path, **unused):
                if str(path).endswith('render.py'):
                    out = Path(M.os.environ['ATLAS_PROGRESS_OUT_DIR'])
                    for name in M.PROGRESS_FILES:
                        if name != 'snapshot.json':
                            (out / name).write_text('synthetic renderer output')
                    M.dump(out / 'validation.json', {'tracked_rows': 61, 'newly_measured_schools': list(M.TARGETS)})
            arguments = types.SimpleNamespace(measurement_root=measurement_root, job='42',
                verification=['ntu=fixture-proof', 'sjtu=fixture-proof'], output=root / 'bundle', apply=False)
            with patch.object(M, 'ROOT', root), patch.dict(sys.modules, {'atlas_paths': routes}), \
                 patch.object(M.runpy, 'run_path', side_effect=render), \
                 patch.object(M, 'successful_job', return_value={'job': '42', 'state': 'COMPLETED', 'exit_code': '0:0'}), \
                 patch.object(M, 'delivery_proof', return_value={'verified_canonical_files': {}}), \
                 patch('builtins.print'):
                M.main(arguments)
            after = M.load(arguments.output / 'easy-wins-20261126/snapshot.json')
            self.assertEqual([r for r in old_progress if r['school'] not in M.TARGETS],
                             [r for r in after['rows'] if r['school'] not in M.TARGETS])
            self.assertEqual(M.load(arguments.output / cohort.name / 'status.json')['through_stage_5'], 36)
            self.assertFalse(M.load(arguments.output / 'final-progress-receipt.json')['applied_to_report_checkout'])
            self.assertTrue(all(Path(p).read_bytes() == content for p, content in originals.items()))
            self.assertEqual((arguments.output / 'history' / cohort.relative_to(root / 'reports/schools') / 'README.md').read_text(),
                             'Historical fixture checkpoint32')

    def test_cohort_row_retains_actual_observation(self):
        with tempfile.TemporaryDirectory(prefix='og40-report-measurement-') as temporary:
            path = Path(temporary) / 'snapshot.json'
            path.write_bytes(b'actual fixture')
            row = dict(passing(), measured_at_utc='2026-12-08T00:00:00+00:00',
                       sources={}, source_signatures={})
            result = M.cohort_row(row, path, {'main_commit': 'measured-code'})
            self.assertEqual(result['measured_at_utc'], row['measured_at_utc'])
            self.assertEqual(result['code_commit'], 'measured-code')
            self.assertEqual(result['source_measurement']['sha256'], M.digest(path))
            self.assertTrue(result['all_0_to_5_pass'])


if __name__ == '__main__':
    unittest.main()
