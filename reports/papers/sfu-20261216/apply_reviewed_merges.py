"""Apply source-verified SFU name groups while retaining all issued person IDs."""
import gzip
import hashlib
import json
import os
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P


def main():
    run = Path(os.environ['SFU_RUN_DIR']).resolve()
    if Path(os.environ['CS_ATLAS_CODE']).resolve() != run / 'private':
        raise RuntimeError('This review may write only its isolated overlay')
    draft_path = Path(__file__).parent / 'census-name-aliases-draft.json'
    draft = json.loads(draft_path.read_text())
    snapshot = draft['source_snapshot']
    raw = P.data(snapshot['file'], 'sfu').read_bytes()
    if hashlib.sha256(raw).hexdigest() != snapshot['sha256']:
        raise RuntimeError('The reviewed DBLP metadata snapshot changed')
    persons = json.loads(gzip.decompress(raw))['persons']
    bindings = json.loads(P.data('dblp-ids.json', 'sfu').read_text())
    original = json.loads((run / 'initial-native-pis.json').read_text())
    census = json.loads(P.data('census-faculty.json', 'sfu').read_text())['faculty']
    for merge in draft['native_pi_merges']:
        names = [merge['canonical'], *merge['aliases']]
        issued = {pid for row in original if row['pi'] in names for pid in row.get('personIds') or []}
        if set(merge['person_ids']) != issued:
            raise RuntimeError('ID preservation must exactly retain the previously issued IDs')
        primary = merge.get('primary_profile')
        if primary:
            # This mode requires the actual recorded URLs to cross-link the two census rows.
            if set(names) != {'Jason Peng', 'Xue Bin Jason Peng'}:
                raise RuntimeError('No institutional cross-link review exists for this name group')
            recorded = {x['name']: x.get('profile_url') for x in census if x['name'] in names}
            if recorded != {'Jason Peng': primary['personal_url'], 'Xue Bin Jason Peng': primary['url']}:
                raise RuntimeError('The reviewed census profile cross-link changed')
            with sqlite3.connect((run / 'identity-sources.sqlite').as_uri() + '?mode=ro', uri=True) as db:
                row = db.execute('select sha256,raw_zlib from live where url=? and status=200', (primary['url'],)).fetchone()
            if not row or row[0] != primary['sha256']:
                raise RuntimeError('The institutional source capture changed')
            body = zlib.decompress(row[1])
            if hashlib.sha256(body).hexdigest() != primary['sha256']:
                raise RuntimeError('The institutional source bytes do not verify')
            text = body.decode()
            if not all(name in text for name in names) or primary['personal_url'] not in text:
                raise RuntimeError('The institutional page does not explicitly cross-link both names and the personal homepage')
            for source in merge['evidence']:
                if source['url'] != primary['url'] or source['sha256'] != primary['sha256'] or source['quote'] not in text:
                    raise RuntimeError('Reviewed primary quote does not verify')
        else:
            pids = {bindings[n]['pid'] for n in names}
            if len(pids) != 1 or None in pids:
                raise RuntimeError('The name variants no longer share one reviewed DBLP person')
            person = persons[next(iter(pids))]
            if not set(names) <= set(person.get('names') or []):
                raise RuntimeError('The official person metadata does not explicitly list both forms')
            for source in merge['evidence']:
                if not any(all(binding.get(k) == source[k] for k in ('url', 'sha256', 'quote'))
                           for binding in bindings.values()):
                    raise RuntimeError('The source-bound DBLP identity proof changed')
    target = P.data_w('census-name-aliases.json', 'sfu')
    if target.exists() and target.read_bytes() != draft_path.read_bytes():
        previous = json.loads(target.read_text())
        if (hashlib.sha256(target.read_bytes()).hexdigest() != draft.get('previous_review_sha256')
                or previous.get('source_snapshot') != draft['source_snapshot']
                or previous.get('rows') != draft.get('rows')
                or any(m not in draft['native_pi_merges'] for m in previous['native_pi_merges'])):
            raise RuntimeError('Refuse to replace or alter another census-alias review')
    if os.environ.get('SFU_REVIEW_VALIDATE_ONLY') == '1':
        print('All primary identifiers, literal quotes, capture hashes and issued IDs verified; no writes')
        return
    target.write_bytes(draft_path.read_bytes())
    print(json.dumps(dict(private_name_merges=len(draft['native_pi_merges']), canonical_changes=0)))


if __name__ == '__main__':
    main()
