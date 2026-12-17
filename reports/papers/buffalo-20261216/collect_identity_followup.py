"""Capture proposed ORCID records without changing a frozen paper build."""
import json
import os
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P
import school_config
import school_web


def main():
    run = Path(os.environ['BUFFALO_RUN_DIR'])
    target = run / 'identity-sources.sqlite'
    if not target.exists():
        with sqlite3.connect(P.data('school-captures.sqlite', 'buffalo').resolve().as_uri() + '?mode=ro', uri=True) as original:
            with sqlite3.connect(target) as copied:
                original.backup(copied)
    school_web.db_path = lambda key: target
    connection = school_web.con('buffalo')
    # Native stage-5 followup includes zero-anchor DBLP people and 1–2-work candidates.
    # These are capture targets only; no identity decision is granted.
    targets = {'0000-0002-5034-6654': ['Andrew Crooks'], '0000-0002-1460-3246': ['Minghui Zheng'], '0000-0003-2596-4984': ['Qing He'], '0000-0002-2676-8689': ['Werner Ceusters'], '0000-0003-4788-8759': ['Xiao Liang'], '0000-0002-1870-5290': ['Xiaoyu Chen'], '0000-0003-3164-8021': ['Charlie Carlson'], '0000-0001-9654-8123': ['Naeem Maroof'], '0000-0002-8747-5601': ['Xianghang (Scott) Mi']}
    section = os.environ.get('BUFFALO_IDENTITY_SECTION', 'public-record.json')
    assert section in {'public-record.json', 'affiliationGroups.json'}
    captured = []
    for oid, names in sorted(targets.items()):
        if not re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', oid):
            continue
        url = 'https://orcid.org/' + oid + '/' + section
        result = school_web.live(connection, url) if school_config.host_use('buffalo', urlsplit(url).netloc) == 'live' else None
        row = dict(names=sorted(names), url=url, status=result[0] if result else 'policy_or_host_unavailable',
                   sha256=result[1] if result else None)
        captured.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    output = 'identity-followup-record-captures.json' if section == 'public-record.json' else 'identity-followup-affiliation-captures.json'
    (run / output).write_text(json.dumps(captured, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(dict(captured=len(captured),admitted_identities=0)), flush=True)


if __name__ == '__main__':
    main()
