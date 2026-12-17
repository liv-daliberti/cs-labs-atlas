"""Apply two explicitly dated faculty biographies to the isolated Yale run."""
import hashlib
import json
import os
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P


def main():
    run = Path(os.environ['YALE_RUN_DIR']).resolve()
    if Path(os.environ['CS_ATLAS_CODE']).resolve() != run / 'private':
        raise RuntimeError('This experiment may write only its private overlay')
    draft = json.loads((Path(__file__).parent / 'period-review-draft.json').read_text())
    capture = sqlite3.connect((run / 'identity-sources.sqlite').as_uri() + '?mode=ro', uri=True)
    target = P.data_w('census-overrides-school.json', 'yale')
    overrides = json.loads(target.read_text()) if target.exists() else {}
    for name, review in draft['decisions'].items():
        for source in review['periods'][0]['evidence']:
            row = capture.execute('select sha256,raw_zlib from live where url=? and status=200', (source['url'],)).fetchone()
            if not row or row[0] != source['sha256']:
                raise RuntimeError('Reviewed primary capture has changed')
            raw = zlib.decompress(row[1])
            text = ' '.join(BeautifulSoup(raw, 'html.parser').stripped_strings)
            if hashlib.sha256(raw).hexdigest() != source['sha256'] or source['quote'] not in text:
                raise RuntimeError('Reviewed quote or source hash does not verify')
        if overrides.get(name, {}).get('periods'):
            raise RuntimeError('Refuse to overwrite an existing appointment review')
        overrides[name] = {**overrides.get(name, {}), **review}
    if os.environ.get('YALE_REVIEW_VALIDATE_ONLY') == '1':
        print('All reviewed primary bytes and quotes verified; no writes')
        return
    target.write_text(json.dumps(overrides, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({'private_reviewed_periods': len(draft['decisions']), 'canonical_changes': 0}))


if __name__ == '__main__':
    main()
