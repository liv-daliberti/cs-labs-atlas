"""Author exact access outcomes without turning unreadable pages into absence."""
import copy
import hashlib
import json
import os
from pathlib import Path

run = Path(os.environ['CISPA_REPORT']).parent
source = run.parent / 'gate2-to3-20261213/cispa/lab-websites-candidate-v5.json'
assert hashlib.sha256(source.read_bytes()).hexdigest() == '98b189d233bf864fa433e362d0046a797055e38d0037f65ad5d132b7e7063beb'
doc = copy.deepcopy(json.loads(source.read_text()))
rows, pending = [], []
for row in doc['labs']:
    if row['pi'] == 'Georgeta-Cristina Gârbacea':
        continue  # exact source-qualified alias; original bibliography frame retained
    denied = [c for c in row.get('checks') or [] if c.get('source') in {'school_profile', 'candidate_site'}
              and c.get('result') in {'http_403', 'robots_disallowed', 'robots_unknown', 'host_access_blocked', 'bot_challenge'}]
    if row.get('reason_type') in {'pending_archive', 'access_blocked'} and denied:
        row['previous_discovery_reason'] = row['reason']
        row.update(coverage='reason', status='none_found', reason_code='host_access_blocked',
                   reason_type='access_blocked', blocked_source_url=denied[-1]['url'],
                   reason='The recorded source check is blocked by HTTP/robots access policy. This records an access outcome, not a finding that no homepage or lab site exists. Earlier archive deferrals remain visible; archive availability is unknown.',
                   reason_scope='Exact access restriction only; no homepage ownership, website absence, departure, or absence of archive captures asserted.',
                   access_evidence=denied, authored_by='codex-cispa-1214', authored_on='2026-12-14')
        row.pop('review_note', None)
    if row.get('reason_type') == 'pending_archive':
        pending.append(row['pi'])
    rows.append(row)
doc.update(labs=rows, pi_keys=sorted(r['pi'] for r in rows), review_status='Worker candidate; final independent audits pending',
           source_candidate_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
assert len(rows) == 81 and len({r['pi'] for r in rows}) == 81
(run / 'report/lab-websites-worker-candidate.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(labs=len(rows), unresolved_source_research=pending)), flush=True)
