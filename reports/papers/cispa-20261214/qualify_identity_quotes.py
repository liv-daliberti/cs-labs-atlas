"""Preserve explicit literal/normalized evidence modes from independent review."""
import hashlib
import json
import os
from pathlib import Path

out = Path(os.environ['CISPA_REPORT'])
source = out / 'identity-final-candidate-v1/identity-bindings-worker-candidate.json'
assert hashlib.sha256(source.read_bytes()).hexdigest() == 'b095084d4f0f1740e25700e0680551ecdb0116e160586587877748724f0ccaac'
receipt_path = out.parent.parent / 'cispa-identity-independent-20261214/final81-independent-original-source-review-v1.json'
receipt = json.loads(receipt_path.read_text())
assert receipt['identity_passes'] == 81 and not receipt['identity_failures']
bindings = json.loads(source.read_text())
checks = {(r['pi'], e.get('url'), e.get('sha256'), e.get('quote')): e
          for r in receipt['rows'] for e in r['original_source_evidence_checks']}
for name, binding in bindings.items():
    for ev in binding['dblp_identity_review']['evidence']:
        if not ev.get('quote'):
            continue
        check = checks.get((name, ev.get('url'), ev.get('sha256'), ev['quote']))
        assert check, (name, ev.get('url'))
        ev['quote_kind'] = ('literal_visible_text' if check.get('literal_visible_quote') else
                            'literal_href_or_anchor' if check.get('literal_href_or_serialized_anchor_quote') else
                            'normalized_title_or_public_listing_excerpt_not_verbatim')
    binding['independent_original_source_review'] = dict(reviewer=receipt['reviewed_by'], result='pass',
        candidate_sha256=receipt['candidate_sha256'], receipt_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
        scope='Global identity and source interpretation; final native seeded audit remains separate.')
dst = Path('hierarchy/cispa/reviewed/identity-bindings-school.json')
dst.write_text(json.dumps(bindings, ensure_ascii=False, indent=2) + '\n')
(out / 'identity-bindings-worker-candidate.json').write_bytes(dst.read_bytes())
print(json.dumps(dict(bound=len(bindings), sha256=hashlib.sha256(dst.read_bytes()).hexdigest())), flush=True)
