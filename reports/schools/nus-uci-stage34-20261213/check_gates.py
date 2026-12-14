"""Record live school gates and verify retained original evidence."""
import json
import sys
from pathlib import Path

import atlas_paths as P
import stage_audit as SA
import stage_gate as G
from review_sources import original


def main(school):
    report = Path(__file__).resolve().parent
    receipts = json.loads((report / (school + '-source-review.json')).read_text())
    verified = []
    for row in receipts:
        sources = row.get('sources') or [row]
        for source in sources:
            raw, text = original(school, source['url'], source['sha256'])
            assert source['quote'] in text
            verified.append(dict(url=source['url'], sha256=source['sha256'], original_bytes_verified=True, quote_verified=True, nbytes=len(raw)))
    gates = {}
    for number in [2, 3, 4, 5]:
        bad, counts = getattr(G, 'g' + str(number))(school)
        gates[str(number)] = dict(pass_gate=not bad, counts=counts, open_items=bad)
    doc = dict(school=school, private=P.overlay_main() is not None, gates=gates, original_sources=verified,
               audits=SA.status(school), source_root=str(P.CODE))
    (report / school / 'gate-and-source-checks.json').write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(school=school, gates={k:v['pass_gate'] for k,v in gates.items()}, verified_original_sources=len(verified))))
    assert all(gates[str(n)]['pass_gate'] for n in [2, 3, 4]), 'Required gates are open'


if __name__ == '__main__':
    main(sys.argv[1])
