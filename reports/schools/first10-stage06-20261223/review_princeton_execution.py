"""Replay the frozen Princeton API plan in an isolated review database."""

import hashlib
import json
import sqlite3
from pathlib import Path

import evidence_store as E


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot(path):
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        tables = {
            name: [dict(r) for r in db.execute(
                'select rowid as _guard_rowid_,* from ' + name + ' order by rowid')]
            for (name,) in db.execute(
                "select name from sqlite_master where type='table' order by name")
        }
        rows = {r['id']: dict(r) for r in db.execute(
            'select e.*,l.name as layer_name,l.scope as layer_scope '
            'from evidence e join layer l on e.layer_id=l.layer_id order by e.id')}
    return tables, rows


def main():
    directory = Path(__file__).resolve().parent
    original = Path('/n/fs/resemble/homogenizing-science/scratch/'
                    'princeton-stage06-resume-20261222')
    plan_path = original / 'ancestry-eleven-operation-execution-plan.v1.json'
    plan_sha = '9a17ffad484f96028cda13d21853992129f194e8336916658c6cac8c69aed26f'
    assert file_digest(plan_path) == plan_sha
    plan = json.loads(plan_path.read_text())
    for binding in plan['bindings'].values():
        assert file_digest(binding['path']) == binding['sha256'], binding['path']
    for binding in plan['export_guards']:
        assert file_digest(binding['path']) == binding['sha256'], binding['path']
    assert file_digest(E.__file__) == plan['bindings']['official_API']['sha256']
    actual_store = Path(plan['store_path'])
    before, old_rows = snapshot(actual_store)
    assert {k: {'count': len(v), 'sha256': digest(v)} for k, v in before.items()} == plan['original_tables']
    assert len(old_rows) == plan['original_rows'] == 2899
    fixture = directory / 'princeton-execution-fixture-v1'
    fixture.mkdir(exist_ok=False)
    trial = E.store_path('princeton', fixture)
    trial.parent.mkdir(parents=True, exist_ok=False)
    with sqlite3.connect(actual_store.as_uri() + '?mode=ro', uri=True) as source:
        with sqlite3.connect(trial) as target:
            source.backup(target)
    assert snapshot(trial) == (before, old_rows)
    for operation in plan['operations']:
        if 'evidence_id' in operation:
            _, current = snapshot(trial)
            assert digest(current[operation['evidence_id']]) == operation['immediate_full_row_guard_sha256']
        kwargs = dict(source=str(plan_path), decided_by='independent-fixture-only',
                      reviewed_by='codex-root-first10-stage6-20261222',
                      note='Isolated execution review; no authoritative application',
                      stores_dir=fixture)
        if operation['official_API'] == 'evidence_store.set_meta':
            result = E.set_meta('princeton', operation['layer'], operation['key'],
                                operation['value'], **kwargs)
            assert result == operation['before_value']
        elif operation['official_API'] == 'evidence_store.record':
            if operation['action'] == 'supersede':
                kwargs['supersede'] = operation['evidence_id']
            else:
                kwargs['container'] = operation['container']
            E.record('princeton', operation['layer'], operation['record'], **kwargs)
        else:
            raise AssertionError(operation['official_API'])
    after, rows = snapshot(trial)
    assert len(rows) == plan['expected_after_rows'] == 2901
    for row in plan['protected_rows']:
        assert digest(rows[row['id']]) == row['sha256']
    assert set(before) == set(after)
    for name in before:
        if name not in ['evidence', 'layer', 'write_log', 'retract_log', 'meta_log']:
            assert after[name] == before[name], name
    for name, delta in [('write_log', 10), ('retract_log', 0), ('meta_log', 1)]:
        assert after[name][:len(before[name])] == before[name]
        assert len(after[name]) == len(before[name]) + delta
    rendered = E.rendered('princeton', stores_dir=fixture)
    for export in plan['planned_exports']:
        assert hashlib.sha256(rendered[export['layer']].encode()).hexdigest() == export['after_sha256']
        assert file_digest(export['after_file']['path']) == export['after_sha256']
    history = json.loads(rendered['labpage-handcheck.json'])
    acceptance = json.loads(rendered['labpage-acceptance.json'])
    pool = json.loads(rendered['labpage-additions.json'])
    assert history['rounds'][:-1] == plan['prior_histories']
    assert history['rounds'][-1]['round'] == 12
    assert history['rounds'][9]['source_application_accepted'] is False
    assert acceptance['papers'] == plan['preserved_papers']
    assert len(pool['students']) == 704
    assert snapshot(actual_store) == (before, old_rows), 'Actual source store changed'
    report = dict(schema=1, school='princeton', plan_sha256=plan_sha,
                  reviewer='codex-root-first10-stage6-20261222',
                  decision='isolated_exact_execution_replay_pass',
                  original_rows=2899, resulting_fixture_rows=2901,
                  protected_original_rows=len(plan['protected_rows']),
                  operations=len(plan['operations']), full_table_guards_checked=True,
                  planned_exports_match=True, old_rounds_preserved=True,
                  old_paper_acceptance_preserved=True, authoritative_writes=0,
                  fixture_store=str(trial), fixture_store_sha256=file_digest(trial))
    report_path = directory / 'princeton-execution-fixture-result.v1.json'
    with report_path.open('x') as output:
        json.dump(report, output, indent=2)
        output.write('\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
