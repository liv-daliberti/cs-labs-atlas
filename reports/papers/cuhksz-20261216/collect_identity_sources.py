"""Capture proposed ORCID records without changing a frozen paper build."""
import gzip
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
    run = Path(os.environ['CUHKSZ_RUN_DIR'])
    target = run / 'identity-sources.sqlite'
    if not target.exists():
        with sqlite3.connect(P.data('school-captures.sqlite', 'cuhksz').resolve().as_uri() + '?mode=ro', uri=True) as original:
            with sqlite3.connect(target) as copied:
                original.backup(copied)
    school_web.db_path = lambda key: target
    connection = school_web.con('cuhksz')
    proposals = json.loads(P.data('openalex-identity-proposals.json', 'cuhksz').read_text())
    stats = json.loads(gzip.decompress(P.data('oa-author-stats.json.gz', 'cuhksz').read_bytes()))['authors']
    targets = {}
    for name, entry in proposals['auto'].items():
        for aid in entry['openalex']:
            oids = set((stats.get(aid) or {}).get('orcids') or {})
            oids.update(re.findall(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', entry.get('why') or ''))
            for oid in oids:
                targets.setdefault(oid, set()).add(name)
    for name, entries in proposals['ambiguous'].items():
        for entry in entries:
            for oid in entry.get('orcids') or []:
                targets.setdefault(oid, set()).add(name)
    section = os.environ.get('CUHKSZ_IDENTITY_SECTION', 'public-record.json')
    assert section in {'public-record.json', 'affiliationGroups.json'}
    captured = []
    for oid, names in sorted(targets.items()):
        if not re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', oid):
            continue
        url = 'https://orcid.org/' + oid + '/' + section
        result = school_web.live(connection, url) if school_config.host_use('cuhksz', urlsplit(url).netloc) == 'live' else None
        row = dict(names=sorted(names), url=url, status=result[0] if result else 'policy_or_host_unavailable',
                   sha256=result[1] if result else None)
        captured.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    output = 'identity-source-captures.json' if section == 'public-record.json' else 'identity-affiliation-captures.json'
    (run / output).write_text(json.dumps(captured, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(dict(captured=len(captured),admitted_identities=0)), flush=True)


if __name__ == '__main__':
    main()
