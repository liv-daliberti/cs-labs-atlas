"""Collect every native author cluster; retain existing per-work admission rules."""
import collections
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import atlas_paths as P
import oa_api
import pi_fulltext_affiliation as F

run = Path(os.environ['BUFFALO_RUN_DIR'])
source = sqlite3.connect(run / 'author-works-sources.sqlite')
source.execute('create table if not exists queries (batch text primary key, cursor text, done integer)')
native = F.db('buffalo')
client = oa_api.Client(cap=400, kind='buffalo-all-native-author-clusters', floor=6000)
counts = collections.Counter()
rounds = []
def ids_now():
    pis = json.loads(P.data('pis.json', 'buffalo').read_text())
    return {a.rsplit('/', 1)[-1] for p in pis for a in (p.get('oaAuthorIds') or []) + (p.get('reviewedOpenAlex') or [])}
def complete_ids():
    return {a for batch, in source.execute('select batch from queries where done=1')
            if not batch.startswith('author.orcid:') for a in batch.split('|')}
status = 'partial'
try:
    while True:
        wanted = ids_now()
        missing = sorted(wanted - complete_ids())
        if not missing:
            status = 'complete'
            break
        rounds.append({'profiles': len(wanted), 'missing_before': len(missing)})
        print(json.dumps({'round': len(rounds), 'profiles': len(wanted), 'missing': len(missing)}), flush=True)
        for offset in range(0, len(missing), 25):
            batch = '|'.join(missing[offset:offset+25])
            previous = source.execute('select cursor,done from queries where batch=?', (batch,)).fetchone()
            cursor = previous[0] if previous else '*'
            while cursor:
                response, _headers = client.get('works', {'filter':'author.id:'+batch+',publication_year:2016-2026','per-page':200,'cursor':cursor})
                if not response or not isinstance(response.get('results'), list):
                    raise oa_api.OAError('Author batch returned no result list')
                records = response['results']
                counts.update(F.retain_author_works(native, source, records, '2026-10-14'))
                cursor = (response.get('meta') or {}).get('next_cursor') if records else None
                source.execute('insert or replace into queries values (?,?,?)', (batch, cursor, int(not cursor)))
                source.commit()
                print(json.dumps({'calls': client.requests, 'captured': len(records), 'counts': dict(counts), 'completed_batch': not cursor}), flush=True)
        # The ordinary native builder decides every identity, school, date, genre
        # and edition. Retrieval supplies no new reviewed author binding.
        subprocess.run([sys.executable, str(P.TOOLS / 'pi_hierarchy.py'), 'buffalo', '--force'], check=True)
except (oa_api.OAError, oa_api.Spent) as error:
    print(json.dumps({'stopped': oa_api.redact(str(error))}), flush=True)
result = {'school': 'buffalo', 'status': status, 'all_native_author_ids': len(ids_now()),
              'completed_native_author_ids': len(ids_now() & complete_ids()),
              'missing_native_author_ids': sorted(ids_now()-complete_ids()),
              'calls': client.requests, 'credits': client.used, 'remaining': client.remaining,
              'counts': dict(counts), 'rounds': rounds,
              'collector_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'note': 'Every current native anchored/reviewed profile is queried without a per-PI count limit. Capturing a cluster grants no additional identity binding; ordinary native per-work gates remain in force.'}
(run / 'author-profile-coverage.json').write_text(json.dumps(result, indent=1)+'\n')
print(json.dumps(result), flush=True)
if status != 'complete':
    raise SystemExit(2)
