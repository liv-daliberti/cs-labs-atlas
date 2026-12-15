"""Fill bibliography sources for the manually resolved author identities."""
import json
import sqlite3

import atlas_paths as P
import oa_api
import pi_fulltext_affiliation as F


def main():
    review = json.loads(P.data('openalex-identity-review.json', 'bu').read_text())
    ids = sorted({aid.rsplit('/', 1)[-1] for r in review['decisions'].values()
                  if r.get('auto') is not True for aid in r['openalex']})
    cache = P.SCRATCH / 'bu-s34-papers-20261215' / 'author-work-source-records.sqlite'
    source = sqlite3.connect(cache)
    native = F.db('bu')
    batch = 'manual-reviewed:' + '|'.join(ids)
    prior = source.execute('select cursor,done from queries where batch=?', (batch,)).fetchone()
    if prior and prior[1]:
        print('Reviewed-author bibliography batch already complete')
        return
    cursor = prior[0] if prior else '*'
    client = oa_api.Client(cap=100, floor=6000, kind='bu-reviewed-author-bibliographies')
    while cursor:
        response, _headers = client.get('works', dict(filter='author.id:' + '|'.join(ids) + ',publication_year:2016-2026',
                                                     **{'per-page': 200, 'cursor': cursor}))
        if not response or not isinstance(response.get('results'), list):
            raise oa_api.OAError('No source result list; batch remains pending')
        counts = F.retain_author_works(native, source, response['results'], '2026-10-14')
        cursor = response.get('meta', {}).get('next_cursor') if response['results'] else None
        source.execute('insert or replace into queries values (?,?,?)', (batch, cursor, int(not cursor)))
        source.commit()
        print(json.dumps(dict(author_ids=len(ids), captured=len(response['results']), counts=counts, complete=not cursor)), flush=True)


if __name__ == '__main__':
    main()
