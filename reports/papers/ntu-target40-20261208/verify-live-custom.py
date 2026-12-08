"""Verify actual public NTU bytes and the bounded fifty-lab release."""
import gzip
import hashlib
import json
import time

import requests
import atlas_paths as P

B = P.SCRATCH / 'ntu-target40-20261208'
R = P.ROOT / 'reports/papers/ntu-target40-20261208'
SITE = P.ROOT / 'site-worktrees/site-top45-20261207/.sites-checkout'
URL = 'https://etai.works/data/cs-hierarchy/ntu.json.gz'
for attempt in range(5):
    response = requests.get(URL, timeout=90)
    if response.status_code != 429 or attempt == 4:
        break
    delay = max(1, int(response.headers.get('Retry-After', '60')))
    response.close()
    print('Custom-domain check rate limited; retrying after', delay, 'seconds.', flush=True)
    time.sleep(delay)
response.raise_for_status()
local = (SITE / 'atlas/data/cs-hierarchy/ntu.json.gz').read_bytes()
digest = hashlib.sha256(local).hexdigest()
assert hashlib.sha256(response.content).hexdigest() == digest
payload = json.loads(gzip.decompress(response.content))
assert payload['counts']['labs'] == 440 and payload['counts']['labsWithPapers'] == 400
labs = {lab['pi']['name']: lab for lab in payload['labs']}
selected = json.loads((R / 'final-selection.json').read_text())
assert len(selected) == 50
for entry in selected:
    lab = labs[entry['pi']]
    assert len(lab['papers']) == 1
    paper = payload['papers'][lab['papers'][0][0]]
    assert (paper.get('oa') or paper['w']) == entry['work']
old_fifty = json.loads((P.ROOT / 'reports/papers/ntu-next50-20261207/additive/final-selection.json').read_text())
assert len(old_fifty) == 50
for entry in old_fifty:
    assert len(labs[entry['pi']]['papers']) == 1
    paper = payload['papers'][labs[entry['pi']]['papers'][0][0]]
    assert (paper.get('oa') or paper['w']) == entry['work']
removed = json.loads((R / 'six-corrected-relationships.json').read_text())
assert len(removed) == 6
for row in removed:
    assert all((payload['papers'][entry[0]].get('oa') or payload['papers'][entry[0]]['w']) != row['oa']
               for entry in labs[row['pi']]['papers'])
assert sum(len(lab['papers']) for lab in labs.values()) == 17241
assert payload['counts']['studentPaperLinks'] == 5405 and payload['counts']['people'] == 1891
receipt = dict(url=URL, status=response.status_code, passed=True, exact_bytes_matched=True, sha256=digest,
               labs=440, labs_with_papers=400, empty_labs=40, selected_labs_recovered=50,
               all_selected_exact_witnesses_verified=True, previous_fifty_witnesses_preserved=True,
               approved_six_relationships_absent=True, paper_links=17241, student_paper_links=5405)
for path in [B / 'custom-domain-verification.json', R / 'custom-domain-verification.json']:
    path.write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt), flush=True)
