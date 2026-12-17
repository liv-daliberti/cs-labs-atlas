"""Read owned profile links for unresolved identities; no scientific admission."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import school_config
import school_web


def main():
    run = Path(os.environ['YALE_RUN_DIR'])
    school_web.db_path = lambda key: run / 'identity-sources.sqlite'
    connection = school_web.con('yale')
    targets = {
        'Marynel Vázquez': 'https://www.marynel.net/assets/marynel_cv.pdf',
        'Shruti Puri': 'https://purigroup.research.yale.edu/',
        'Logan Wright': 'https://www.lgwrightlab.com/',
        'Hoon Cho': 'https://hcholab.org',
        'Tara Boroushaki': 'https://tara-boroushaki.com/',
        'Kim Blenman (discovery probe)': 'https://medicine.yale.edu/profile/kim-blenman/',
        'Andrew R. Barron (discovery probe)': 'https://statistics.yale.edu/people/andrew-barron',
    }
    captures = []
    for name, url in targets.items():
        result = school_web.live(connection, url) if school_config.host_use('yale', urlsplit(url).netloc) == 'live' else None
        entry = dict(name=name, url=url, status=result[0] if result else 'policy_or_host_unavailable',
                     sha256=result[1] if result else None)
        captures.append(entry)
        print(json.dumps(entry, ensure_ascii=False), flush=True)
    (run / 'followup-source-captures.json').write_text(json.dumps(captures, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(dict(admitted_identities=0, admitted_periods=0)), flush=True)


if __name__ == '__main__':
    main()
