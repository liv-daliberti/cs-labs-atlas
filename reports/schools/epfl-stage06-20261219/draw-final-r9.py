"""Preserve verified R9 and create exactly one new final50/default30 pair."""
import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import stage_audit as A
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    assert not path.exists(), 'Preserve existing frozen artifacts'
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def main():
    invariant_path = BASE / 'native-r9-invariants.json'
    invariants = json.loads(invariant_path.read_text())
    assert invariants['job'] == 33028239 and invariants['members'] == 4360
    assert all(g['gate'] == 'pass' and g['open'] == 0 for g in invariants['gates'] if g['stage'] < 6)
    for name in ['native-r9-invariants.json', 'final-students50-r9.draw.json', 'final-recall-r9.draw.json', 'native-round9-preservation-and-final-draws.json']:
        assert not (REPORT / name).exists(), name
    private_store = E.store_path('epfl')
    assert private_store.resolve() == (BASE / 'audit-stores/epfl/evidence.sqlite').resolve()
    history = BASE / 'audit-history/native-round9'
    assert not history.exists(), 'Preserve prior native/sample round; never overwrite'
    history.mkdir()
    preserved = []
    for product in invariants['products']:
        source, target = Path(product['path']), history / product['name']
        assert sha(source) == product['sha256']
        shutil.copy2(source, target)
        assert sha(target) == product['sha256']
        preserved.append(dict(product, path=str(target)))
    backup = history / 'private-audit-evidence.before-final-draw.sqlite'
    with sqlite3.connect(private_store.resolve().as_uri() + '?mode=ro', uri=True) as source, sqlite3.connect(backup) as target:
        source.backup(target)
        assert target.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    primary = P.data('student-recall-check.json', 'epfl')
    prior_recall = None
    if primary.exists():
        target = history / 'pre-r9-primary-student-recall-check.json'
        shutil.copy2(primary, target)
        assert sha(target) == sha(primary)
        prior_recall = dict(path=str(target), sha256=sha(target))
    population = {k: v[0] for k, v in A.population('epfl', 'students').items()}
    assert len(population) == 4360
    population_sha = hashlib.sha256(json.dumps(population, sort_keys=True).encode()).hexdigest()
    # Match the earlier final-audit convention: exactly one deterministic
    # seed derived from this new complete population. No old-seed default.
    seed = population_sha[:16]
    before_runs = []
    with sqlite3.connect(private_store.resolve().as_uri() + '?mode=ro', uri=True) as con:
        before_runs = con.execute('SELECT id,class,written_at,doc FROM audit_run ORDER BY id').fetchall()
    precision = A.draw('epfl', 'students', worker='codex-epfl-stage06-20261219', n=50, seed=seed)
    assert precision['population'] == population and precision['seed'] == seed
    assert len(precision['sample']) == 50 and not precision['verdicts'] and not precision['reviewer']
    precision_path = BASE / 'final-students50-r9.draw.json'
    write(precision_path, precision)
    recall = R.draw('epfl', drawn_by='codex-epfl-stage06-20261219')
    assert recall['seed'] == R.default_seed(R.bindings('epfl')) and len(recall['sample']) == 30
    recall_path = BASE / 'final-recall-r9.draw.json'
    write(recall_path, recall)
    with sqlite3.connect(private_store.resolve().as_uri() + '?mode=ro', uri=True) as con:
        after_runs = con.execute('SELECT id,class,written_at,doc FROM audit_run ORDER BY id').fetchall()
    assert after_runs[:len(before_runs)] == before_runs and len(after_runs) == len(before_runs) + 1
    result = dict(school='epfl', native_job=33028239, producer_commit=invariants['producer_commit'],
                  status='fresh_final_precision50_and_stratified_recall30_drawn_pending_new_source_reads',
                  invariant_receipt=dict(path=str(invariant_path), sha256=sha(invariant_path)),
                  products=preserved,
                  private_audit_before_final_draw=dict(path=str(backup), sha256=sha(backup)),
                  preserved_previous_primary_recall=prior_recall,
                  precision=dict(path=str(precision_path), sha256=sha(precision_path), population=4360,
                                 population_sha256=population_sha, seed=seed, sample_hash=precision['sample_hash'],
                                 private_audit_run_id=after_runs[-1][0], sample_size=50),
                  recall=dict(path=str(recall_path), sha256=sha(recall_path), seed=recall['seed'],
                              sizes=recall['sizes'], picked=recall['picked'], sample_size=30),
                  all_previous_audit_runs_unchanged=True, scientific_inputs_changed=False,
                  old_verdicts_transferred=False, canonical_promoted=False)
    write(BASE / 'native-round9-preservation-and-final-draws.json', result)
    shutil.copyfile(invariant_path, REPORT / 'native-r9-invariants.json')
    shutil.copyfile(precision_path, REPORT / 'final-students50-r9.draw.json')
    shutil.copyfile(recall_path, REPORT / 'final-recall-r9.draw.json')
    shutil.copyfile(BASE / 'native-round9-preservation-and-final-draws.json', REPORT / 'native-round9-preservation-and-final-draws.json')
    print(json.dumps(dict(precision=result['precision'], recall=result['recall'], canonical_promoted=False)), flush=True)


if __name__ == '__main__':
    main()
