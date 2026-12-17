"""Capture permitted institutional pages for unresolved SFU faculty, without binding identities."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import school_config
import school_web


def main():
    run = Path(os.environ['SFU_RUN_DIR'])
    target = run / 'identity-sources.sqlite'
    if not target.exists():
        raise RuntimeError('Finish the separate ORCID capture job before this single writer')
    school_web.db_path = lambda key: target
    connection = school_web.con('sfu')
    targets = json.loads((Path(__file__).parent / 'extra-profile-targets.json').read_text())['targets']
    captured = []
    for item in targets:
        url = item['url']
        host = urlsplit(url).hostname or ''
        allowed = (host == 'sfu.ca' or host.endswith('.sfu.ca')) and school_config.host_use('sfu', host) == 'live'
        if not allowed:
            raise RuntimeError('Institutional capture target is outside the permitted host policy')
        result = school_web.live(connection, url)
        row = dict(names=item['names'], url=url, status=result[0] if result else 'host_unavailable',
                   sha256=result[1] if result else None)
        captured.append(row)
        (run / 'extra-profile-captures.json').write_text(json.dumps(captured, ensure_ascii=False, indent=1) + '\n')
        print(json.dumps(row, ensure_ascii=False), flush=True)
    print(json.dumps(dict(captured=len(captured), admitted_identities=0)), flush=True)


if __name__ == '__main__':
    main()
