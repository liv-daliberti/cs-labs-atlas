"""Preserve one bounded 2021 CDX prefix query in a private WHU checkpoint."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import school_web as W


def main(args):
    root = P.SCRATCH / 'whu-s4l-resume-20261211'
    source = args.source_database.resolve()
    assert source.is_relative_to(root.resolve())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == args.source_sha256
    out = root / ('discovery-' + os.environ['SLURM_JOB_ID'])
    out.mkdir()
    private = out / 'captures.sqlite'
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as a, sqlite3.connect(private) as b:
        a.backup(b)
    W.db_path = lambda key: private
    db = W.con('whu')
    # This is the exact institution-owned roster path already named by original
    # source links. Prefix matching includes differently ordered/encoded query
    # parameters, which exact rank-specific CDX queries may not discover.
    url = 'http://cs.whu.edu.cn/teacher.aspx'
    print('BOUNDED_PREFIX_CDX', url, '2021', flush=True)
    rows = W.cdx_rows(db, url, exact=False, frm='2021', to='2021')
    result = dict(school='whu', source_checkpoint=str(source), source_sha256=args.source_sha256,
                  snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], private_database=str(private),
                  query=dict(url=url, exact=False, frm='2021', to='2021'),
                  rows=rows, count=len(rows), canonical_writes=False, scientific_acceptance=False,
                  limitations='Discovery only. Every proposed appointment still requires original body, actual date and independent review.')
    (out / 'receipt.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print('PRIVATE_DISCOVERY_FINISHED', out, len(rows), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-database', type=Path, required=True)
    parser.add_argument('--source-sha256', required=True)
    main(parser.parse_args())
