"""Reconcile three Yale spelling groups in the private experiment only."""
import hashlib
import json
import os
import sqlite3
import subprocess
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P


def main():
    run = Path(os.environ['YALE_RUN_DIR']).resolve()
    if Path(os.environ['CS_ATLAS_CODE']).resolve() != run / 'private':
        raise RuntimeError('This experiment may write only its private overlay')
    path = Path(__file__).parent / 'census-name-aliases-draft.json'
    draft = json.loads(path.read_text())
    identities = json.loads(P.data('dblp-ids.json', 'yale').read_text())
    sources = [run / 'identity-sources.sqlite', P.data('school-captures.sqlite', 'yale'),
               P.school_part('yale', 'listings-raw') / 'captures.sqlite']
    for merge in draft['native_pi_merges']:
        names = [merge['canonical'], *merge['aliases']]
        if merge['canonical'] != 'Marynel Vázquez':
            pids = {identities[n]['pid'] for n in names}
            if len(pids) != 1 or None in pids:
                raise RuntimeError('The ID-preservation review no longer has a shared DBLP identity')
        for source in merge['evidence']:
            if source['url'].startswith('https://dblp.org/pid/'):
                if not any(x.get('url') == source['url'] and x.get('sha256') == source['sha256']
                           and x.get('quote') == source['quote'] for x in identities.values()):
                    raise RuntimeError('Existing source-reviewed DBLP evidence changed')
                continue
            found = False
            for database in sources:
                if not database.exists():
                    continue
                with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True) as db:
                    tables = {row[0] for row in db.execute("select name from sqlite_master where type='table'")}
                    for table in ('live', 'captures'):
                        if table not in tables:
                            continue
                        row = db.execute(f'select raw_zlib from {table} where sha256=?', (source['sha256'],)).fetchone()
                        if not row:
                            continue
                        raw = zlib.decompress(row[0])
                        if hashlib.sha256(raw).hexdigest() != source['sha256']:
                            raise RuntimeError('Primary evidence bytes do not verify')
                        if raw.startswith(b'%PDF'):
                            text = subprocess.run(['pdftotext', '-layout', '-', '-'], input=raw, stdout=subprocess.PIPE, check=True).stdout.decode()
                        else:
                            text = BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
                        found |= ' '.join(source['quote'].split()) in ' '.join(text.split())
            if not found:
                raise RuntimeError('Reviewed primary quote not verified: ' + source['url'])
    target = P.data_w('census-name-aliases.json', 'yale')
    if target.exists() and target.read_text() != path.read_text():
        raise RuntimeError('Refuse to replace another census-alias review')
    if os.environ.get('YALE_REVIEW_VALIDATE_ONLY') == '1':
        print('All reviewed primary bytes and quotes verified; no writes')
        return
    target.write_text(path.read_text())
    print(json.dumps({'private_name_merges': len(draft['native_pi_merges']), 'canonical_changes': 0}))


if __name__ == '__main__':
    main()
