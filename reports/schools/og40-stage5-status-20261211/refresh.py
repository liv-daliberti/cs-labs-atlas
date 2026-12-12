"""Publish separate Stage 5 and prerequisite counts from a stable original-40 check."""
import argparse
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo


def refresh(measurement, output):
    original = measurement.read_bytes()
    source = json.loads(original)
    rows = source['rows']
    assert source['read_only'] and source['all_inputs_stable']
    assert len(rows) == len({row['school'] for row in rows}) == 40
    stages = list(map(str, range(6)))
    result = []
    for row in rows:
        assert row['stable_inputs'] and set(row['gates']) == set(stages)
        failing = [stage for stage in stages if row['gates'][stage]['gate'] != 'pass']
        assert row['all_0_to_5_pass'] == (not failing)
        result.append(dict(
            school=row['school'], measured_at_utc=row['measured_at_utc'],
            all_0_to_5_pass=not failing, failing_stages=failing,
            open_findings={stage: len(gate.get('unwaived_items', gate.get('items', [])))
                           for stage, gate in row['gates'].items()},
        ))
    complete = sum(row['all_0_to_5_pass'] for row in result)
    assert complete == source['accepted_checkpoint_count']
    stage5 = [row['school'] for row in result if '5' in row['failing_stages']]
    status = dict(
        scope='original 40', measurement=dict(
            path=str(measurement.resolve()), sha256=hashlib.sha256(original).hexdigest(),
            code_commit=source['code_commit'], measured_at_utc=source['measured_at_utc'],
            note='Each row retains its own measurement time and stable input check.'),
        schools_with_stage5_failures=stage5,
        stage5_failure_count=len(stage5), through_stage5_count=complete,
        schools_not_yet_through_stage5=40 - complete,
        prerequisite_failure_count=sum(any(s != '5' for s in r['failing_stages']) for r in result),
        rows=result,
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / 'status.json').write_text(json.dumps(status, ensure_ascii=False, indent=2) + '\n')
    with (output / 'remaining.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['school', 'failing_stages', 'stage4_findings', 'stage5_findings', 'measured_at_utc'])
        for row in result:
            if row['failing_stages']:
                writer.writerow([row['school'], ','.join(row['failing_stages']),
                                 row['open_findings']['4'], row['open_findings']['5'], row['measured_at_utc']])
    local = dt.datetime.fromisoformat(source['measured_at_utc']).astimezone(ZoneInfo('America/New_York'))
    text = f"""**Result:** {len(stage5)} schools fail Stage 5 itself; {40 - complete} of the original 40 still need a gate closed before completion through Stage 5.

**Landed:** Measurement only; no scientific inputs, native outputs or completion decisions changed.

**Numbers:** Verified {local:%Y-%m-%d %H:%M %Z}, using code `{source['code_commit']}`.

| Check | Schools |
| --- | ---: |
| Every gate 0–5 passes | {complete}/40 |
| Stage 5 fails | {len(stage5)} |
| An earlier prerequisite fails | {status['prerequisite_failure_count']} |

Stage 5 failures: {', '.join(stage5)}. Earlier prerequisite failures overlap this list; do not add the two counts.

**Owner decisions:** Finish the original 40. Preserve the current evidence rules; historical table completion counts are not current acceptance.

**Caveats:** Source approval, a private build and integration are separate checkpoints. This measurement establishes current canonical gates; it does not credit pending repairs or certify continuous background work.

**Files:** [Remaining schools](remaining.csv), [machine-readable status](status.json), and [reproducer](refresh.py). The exact read-only measurement path, SHA-256 and per-school times are retained in `status.json`.
"""
    (output / 'README.md').write_text(text)
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measurement', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    summary = refresh(args.measurement, args.out)
    print('STAGE5_FAILURES', summary['stage5_failure_count'],
          'THROUGH_STAGE5', summary['through_stage5_count'],
          'REMAINING', summary['schools_not_yet_through_stage5'])
