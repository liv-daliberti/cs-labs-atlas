"""Apply exact manually reviewed faculty witnesses only to the private Shenzhen overlay."""
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P


def main():
    run = Path(os.environ['CUHKSZ_RUN_DIR']).resolve()
    if Path(os.environ['CS_ATLAS_CODE']).resolve() != run / 'private':
        raise RuntimeError('This experiment may write only its private overlay')
    draft = json.loads((Path(__file__).parent / 'appointment-review-draft.json').read_text())
    db = sqlite3.connect((run / 'identity-sources.sqlite').as_uri() + '?mode=ro', uri=True)
    target = P.data_w('census-overrides-school.json', 'cuhksz')
    overrides = json.loads(target.read_text()) if target.exists() else {}
    for name, review in draft['decisions'].items():
        for source in review.get('year_proofs', []) + [e for p in review.get('periods', []) for e in p['evidence']]:
            archived = '/web/' in source['url']
            query = ('select sha256,raw_zlib from captures where capture_url=? and http_status=200'
                     if archived else 'select sha256,raw_zlib from live where url=? and status=200')
            row = db.execute(query, (source['url'],)).fetchone()
            if not row or row[0] != source['sha256']:
                raise RuntimeError('Reviewed primary source changed: ' + name)
            raw = zlib.decompress(row[1])
            if raw.startswith(b'%PDF'):
                text = subprocess.run(['pdftotext', '-layout', '-', '-'], input=raw,
                                      stdout=subprocess.PIPE, check=True).stdout.decode()
            else:
                text = BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
            text = re.sub(r'\s+', ' ', text).strip()
            if hashlib.sha256(raw).hexdigest() != source['sha256'] or source['quote'] not in text:
                raise RuntimeError('Primary source hash or literal quotation failed: ' + name)
            if source.get('date_evidence', {}).get('quote') and source['date_evidence']['quote'] not in text:
                raise RuntimeError('Source-owned role date or update date does not verify: ' + name)
            if archived:
                stamp = re.search(r'/web/(\d{14})', source['url'])
                if not stamp or int(stamp[1][:4]) != source['supported_appointment_year']:
                    raise RuntimeError('Faculty observation is not its actual archive year')
        existing = overrides.setdefault(name, {})
        if review.get('periods') and existing.get('periods') not in (None, [], review['periods']):
            raise RuntimeError('Refuse to overwrite a different appointment review')
        proofs = existing.get('year_proofs', [])
        for proof in review.get('year_proofs', []):
            if proof not in proofs:
                proofs.append(proof)
        existing.update({k: v for k, v in review.items() if k != 'year_proofs'})
        if proofs:
            existing['year_proofs'] = proofs
    if os.environ.get('CUHKSZ_REVIEW_VALIDATE_ONLY') != '1':
        target.write_text(json.dumps(overrides, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(dict(primary_sources_verified=True, private_only=True,
                         dated_witnesses=sum(len(d.get('year_proofs', [])) for d in draft['decisions'].values()),
                         closed_periods=sum(len(d.get('periods', [])) for d in draft['decisions'].values()))))


if __name__ == '__main__':
    main()
