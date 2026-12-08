"""Retain known newer-index recoveries as proposals until their per-work review."""
import argparse
import datetime
import gzip
import hashlib
import json
import shutil
import sqlite3
import zlib

import atlas_paths as P
from pihier.common import POST_SNAPSHOT_CUTOFF, work_sha


def rows(path):
    if not path.exists():
        return []
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def work_ids(row):
    evidence = row.get('evidence') or {}
    nested = evidence.get('openalex_work') or {}
    values = [row.get('oa'), row.get('work'), evidence.get('oa'), nested.get('id')]
    return {value for value in values if isinstance(value, str) and value.startswith('https://openalex.org/W')}


def gate(school):
    root = P.SCRATCH / 'ucla-technion-papers-20261208'
    cache = root / f'{school}-authorworks-source.sqlite'
    late = set()
    with sqlite3.connect(cache.as_uri() + '?mode=ro', uri=True) as con:
        for wid, digest, body in con.execute("select id,sha256,body from records where disposition in ('held_post_snapshot_review','held_missing_creation_date')"):
            assert work_sha(json.loads(zlib.decompress(body))) == digest
            late.add(wid)
    review = P.data('post-snapshot-works.json', school)
    reviewed = set()
    for entry in (json.loads(review.read_text()).get('works') or {}).values() if review.exists() else []:
        if (entry.get('reviewed_by') and entry.get('why') and entry.get('record')
                and work_sha(entry['record']) == entry.get('sha256')
                and str(entry['record'].get('created_date') or '')[:10] > POST_SNAPSHOT_CUTOFF):
            reviewed.add((entry['pi'], entry['work']))
    receipts = []
    for name in ('dblp-recovered.jsonl.gz', 'labpage-recovered.jsonl.gz'):
        source = P.data(name, school)
        if not source.exists():
            continue
        assert source.resolve().is_relative_to(root / f'private-{school}') and not source.is_symlink()
        all_rows = rows(source)
        original = {json.dumps(row, sort_keys=True, ensure_ascii=False) for row in rows(root / 'first-frames' / school / name)}
        held, kept = [], []
        for row in all_rows:
            unreviewed = {wid for wid in work_ids(row) & late if (row['pi'], wid) not in reviewed}
            if unreviewed:
                assert json.dumps(row, sort_keys=True, ensure_ascii=False) not in original, 'Prior positive requires source review before changing it'
                held.append(dict(row=row, reason='Known post-snapshot index record requires a per-PI work review', work_ids=sorted(unreviewed)))
            else:
                kept.append(row)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if held:
            backup = root / f'{school}-{name}.before-post-snapshot-gate'
            assert not backup.exists(), 'Retain the existing source backup; inspect before a new gate round'
            shutil.copy2(source, backup)
            with gzip.open(root / f'{school}-{name}.post-snapshot-held.gz', 'wt') as stream:
                for row in held:
                    stream.write(json.dumps(row, ensure_ascii=False) + '\n')
            with P.gzip_text(source) as stream:
                for row in kept:
                    stream.write(json.dumps(row, ensure_ascii=False) + '\n')
        receipts.append(dict(artifact=name, before_sha256=digest, after_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                             rows_before=len(all_rows), rows_kept=len(kept), rows_held=len(held), held=held))
    receipt = dict(school=school, checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   status='Producer source gate only; unreviewed records retained for research, no negative paper decisions',
                   source_cache=str(cache), source_cache_sha256=hashlib.sha256(cache.read_bytes()).hexdigest(),
                   known_newer_or_undated_works=len(late), reviewed_pi_work_pairs=len(reviewed), artifacts=receipts)
    target = root / f'{school}-post-snapshot-gate.json'
    if target.exists():
        receipt['prior_runs'] = [json.loads(target.read_text())]
    target.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(school=school, reviewed_pairs=len(reviewed), held=sum(row['rows_held'] for row in receipts))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['ucla', 'technion'])
    gate(parser.parse_args().school)
