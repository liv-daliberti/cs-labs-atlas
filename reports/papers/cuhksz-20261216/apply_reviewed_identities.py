"""Apply manually reviewed identities to the isolated CUHK Shenzhen collection only."""
import hashlib
import json
import os
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
from oa_identity_school import evidence


def main():
    run = Path(os.environ['CUHKSZ_RUN_DIR']).resolve()
    if Path(os.environ['CS_ATLAS_CODE']).resolve() != run / 'private':
        raise RuntimeError('This experiment may write only its private overlay')
    draft = json.loads((Path(__file__).parent / os.environ.get('CUHKSZ_IDENTITY_REVIEW_FILE', 'identity-review-draft.json')).read_text())
    targets = {a for d in draft['decisions'].values() for a in d['openalex']}
    native_evidence = evidence('cuhksz', targets)
    if targets - native_evidence.keys():
        raise RuntimeError('A reviewed cluster has no institutional work evidence')
    capture = sqlite3.connect((run / 'identity-sources.sqlite').as_uri() + '?mode=ro', uri=True)
    for decision in draft['decisions'].values():
        for source in decision['review_evidence']:
            row = capture.execute('select sha256,raw_zlib from live where url=? and status=200', (source['url'],)).fetchone()
            if not row or row[0] != source['sha256']:
                raise RuntimeError('Reviewed primary capture has changed')
            raw = zlib.decompress(row[1])
            if hashlib.sha256(raw).hexdigest() != source['sha256'] or source['quote'] not in raw.decode():
                raise RuntimeError('Reviewed quote or source hash does not verify')
    if os.environ.get('CUHKSZ_REVIEW_VALIDATE_ONLY') == '1':
        print('All identity source bytes, quotations and institutional work anchors verified; no writes')
        return
    target = P.data_w('identity-bindings-school.json', 'cuhksz')
    bindings = json.loads(target.read_text()) if target.exists() else {}
    for name, decision in draft['decisions'].items():
        bindings[name] = {**bindings.get(name, {}),
                          'openalex': decision['openalex'],
                          'why_openalex': '2026-12-17 manually reviewed: ' + decision['why'],
                          'openalex_evidence': [dict(native_evidence[a], source='Frozen CUHK Shenzhen institutional OpenAlex sweep; sorted-key JSON work record') for a in decision['openalex']],
                          'identity_review_evidence': decision['review_evidence'],
                          'reviewed_by': decision['reviewed_by'], 'reviewed_on': decision['reviewed_on'],
                          **({'aliases': list(dict.fromkeys((bindings.get(name, {}).get('aliases') or []) + decision['aliases']))} if decision.get('aliases') else {})}
    target.write_text(json.dumps(bindings, ensure_ascii=False, indent=1) + '\n')
    review_path = P.data_w('openalex-identity-review.json', 'cuhksz')
    combined = json.loads(review_path.read_text()) if review_path.exists() else dict(school='cuhksz', decisions={})
    combined['decisions'].update(draft['decisions'])
    combined['status'] = draft['status']
    review_path.write_text(json.dumps(combined, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({'private_identity_bindings': len(draft['decisions']), 'new_appointment_intervals': 0}))


if __name__ == '__main__':
    main()
