"""Recheck Brown's original sources, current gates and retained independent audits."""
import json
from pathlib import Path

import atlas_paths as P
import stage_audit as SA
import stage_gate as G
from review_sources import original


def main():
    report = Path(__file__).resolve().parent
    verified = [dict(name=s['name'], year=s['year'], source=original(s), original_bytes_verified=True)
                for s in json.loads((report / 'appointment-decisions.json').read_text())]
    gates = {}
    for number in [2, 3, 4, 5]:
        bad, counts = getattr(G, 'g' + str(number))('brown')
        gates[str(number)] = dict(pass_gate=not bad, counts=counts, open_items=bad)
    doc = dict(school='brown', private=P.overlay_main() is not None, gates=gates, original_sources=verified,
               audits=SA.status('brown'), source_root=str(P.CODE))
    (report / 'gate-and-source-checks.json').write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(gates={k:v['pass_gate'] for k,v in gates.items()}, verified_original_sources=len(verified))))
    assert all(gates[str(n)]['pass_gate'] for n in [2, 3, 4]), 'Required gates are open'


if __name__ == '__main__':
    main()
