"""Resolve low-volume identity leads through exact owned bibliography DOIs only."""
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
import oa_api
from pihier.common import TODAY, ndoi
from pihier.names import Name

OUT = Path(os.environ['RUTGERS_REPORT'])


def main():
    decisions = json.loads((OUT / 'review-decisions.json').read_text())
    people = json.load(gzip.open(OUT / 'dblp-persons.json.gz', 'rt'))['persons']
    aliases = json.loads((OUT / 'name-aliases.json').read_text())
    pis = {p['pi']: p for p in json.loads(P.data('pis.json', 'rutgers').read_text())}
    client = oa_api.Client(cap=100, kind='rutgers-owned-doi-identities', floor=3000)
    records, leads = [], {}
    only=json.loads(Path(os.environ['RUTGERS_TARGET_FILE']).read_text()) if os.environ.get('RUTGERS_TARGET_FILE') else None
    for name, profiles in decisions['owned_bibliographies'].items():
        if only is not None and name not in only:
            continue
        pubs = [pub for pid,proof in profiles.items() for pub in people[pid]['pubs'] if (not proof.get('publication_keys') or pub['key'] in proof['publication_keys']) and 2016 <= (pub.get('year') or 0) <= 2026]
        pubs.sort(key=lambda p: p.get('year', 0), reverse=True)
        dois = list(dict.fromkeys(ndoi(d) for p in pubs for d in p.get('dois', [])))[:8]
        names = pis[name]['names'] + aliases.get(name, {}).get('aliases', [])
        matcher = Name(names)
        hits = collections.defaultdict(set)
        for doi in dois:
            doc, _ = client.get('works', dict(filter='doi:https://doi.org/' + doi, per_page=10), kind='exact-owned-bibliography-doi')
            for work in (doc or {}).get('results', []):
                if ndoi(work.get('doi')) != doi or str(work.get('publication_date') or '') > TODAY:
                    continue
                compatible = [a for a in work.get('authorships', []) if matcher.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
                if not compatible:
                    continue
                sha = hashlib.sha256(json.dumps(work, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                records.append(dict(pi=name, doi=doi, sha256=sha, record=work, compatible_authorships=compatible))
                for author in compatible:
                    aid = (author.get('author') or {}).get('id')
                    if aid:
                        hits[aid].add(doi)
        leads[name] = {aid: sorted(ds) for aid, ds in hits.items()}
        print(name, leads[name], flush=True)
    with gzip.open(OUT / os.environ.get('RUTGERS_IDENTITY_RECORDS','owned-doi-identity-records.json.gz'), 'wt') as f:
        json.dump(dict(calls=client.requests, records=records, leads=leads), f, ensure_ascii=False)


if __name__ == '__main__':
    main()
