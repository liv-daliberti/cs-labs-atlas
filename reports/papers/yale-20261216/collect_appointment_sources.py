"""Capture live appointment sources and emit candidates for manual review only."""
import json
import os
import zlib
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P
import periods_school as periods
import school_config
import school_web
import stage_gate


def main():
    run = Path(os.environ['YALE_RUN_DIR'])
    school_web.db_path = lambda key: run / 'identity-sources.sqlite'
    connection = school_web.con('yale')
    proposals = json.loads((run / 'preliminary-identity-proposals.json').read_text())
    names = set(json.loads((run / 'appointment-search-targets.json').read_text()))
    names.update(proposals['auto'])
    names.update(proposals['ambiguous'])
    names.update(proposals['unmatched'])
    targets = {}

    def add(name, url):
        if not isinstance(url, str):
            return
        parts = urlsplit(url)
        if parts.scheme not in {'http', 'https'} or parts.username or parts.password or parts.hostname == 'web.archive.org':
            return
        targets.setdefault(url, set()).add(name)

    for row in stage_gate.pis_of('yale'):
        if row['name'] in names or names.intersection(row.get('aliases') or []):
            add(row['name'], row.get('profile_url'))
            add(row['name'], (row.get('pi_basis') or {}).get('url'))
    for record in json.loads((run / 'identity-source-captures.json').read_text()):
        stored = connection.execute('select raw_zlib from live where url=? and status=200', (record['url'],)).fetchone()
        if not stored:
            continue
        profile = json.loads(zlib.decompress(stored[0]))
        oid = record['url'].split('/')[3]
        for website in (profile.get('website') or {}).get('websites') or []:
            if website.get('source') == oid and (website.get('visibility') or {}).get('visibility') == 'PUBLIC':
                for name in record['names']:
                    add(name, (website.get('url') or {}).get('value'))
    # Discovery probes only: no institutional link or alias is asserted here.
    for url in ['https://cpsc.yale.edu/people/marynel-vasquez',
                'https://cpsc.yale.edu/people/marynel-vazquez',
                'https://www.marynel.net/',
                'https://orcid.org/0000-0003-0698-5472/public-record.json']:
        add('Marynel Vázquez / Marynel Vasquez', url)
    captures = []
    for url, owners in targets.items():
        result = school_web.live(connection, url) if school_config.host_use('yale', urlsplit(url).netloc) == 'live' else None
        entry = dict(names=sorted(owners), url=url, status=result[0] if result else 'policy_or_host_unavailable',
                     sha256=result[1] if result else None)
        captures.append(entry)
        print(json.dumps(entry, ensure_ascii=False), flush=True)
    (run / 'appointment-source-captures.json').write_text(json.dumps(captures, ensure_ascii=False, indent=1) + '\n')
    periods.fetch('yale', only=names, everyone=True, live_only=True)
    original_writer = P.data_w
    outputs = {'faculty-periods.json': run / 'appointment-period-candidates.json',
               'holds.json': run / 'appointment-period-holds.json'}
    P.data_w = lambda name, school=None, **kw: outputs[name] if school == 'yale' and name in outputs else original_writer(name, school, **kw)
    periods.extract('yale')
    print(json.dumps(dict(accepted_periods=0, manual_review_required=True)), flush=True)


if __name__ == '__main__':
    main()
