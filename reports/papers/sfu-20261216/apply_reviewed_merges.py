"""Preserve both issued IDs for the source-reviewed Ternovska name variants."""
import gzip
import hashlib
import json
import os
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
    for merge in draft['native_pi_merges']:
        names = [merge['canonical'], *merge['aliases']]
        pids = {bindings[n]['pid'] for n in names}
        if len(pids) != 1 or None in pids:
            raise RuntimeError('The name variants no longer share one reviewed DBLP person')
        person = persons[next(iter(pids))]
        if not set(names) <= set(person.get('names') or []):
            raise RuntimeError('The official person metadata does not explicitly list both forms')
        issued = {pid for row in original if row['pi'] in names for pid in row.get('personIds') or []}
        if set(merge['person_ids']) != issued:
            raise RuntimeError('ID preservation must exactly retain the previously issued IDs')
        for source in merge['evidence']:
            if not any(all(binding.get(k) == source[k] for k in ('url', 'sha256', 'quote'))
                       for binding in bindings.values()):
                raise RuntimeError('The source-bound DBLP identity proof changed')
    if os.environ.get('SFU_REVIEW_VALIDATE_ONLY') == '1':
        print('Shared official identifiers, explicit name variants, snapshot hash and issued IDs verified; no writes')
        return
    target = P.data_w('census-name-aliases.json', 'sfu')
    if target.exists() and target.read_text() != draft_path.read_text():
        raise RuntimeError('Refuse to replace another census-alias review')
    target.write_text(draft_path.read_text())
    print(json.dumps(dict(private_name_merges=len(draft['native_pi_merges']), canonical_changes=0)))


if __name__ == '__main__':
    main()
