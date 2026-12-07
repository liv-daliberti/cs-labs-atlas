"""Read the frozen actual source credits; never write scientific school inputs."""
import collections
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
from pihier import identity  # noqa: E402
from pihier.periods import contains  # noqa: E402

folder = Path(__file__).parent
manifest = json.loads((folder / 'probe-input-manifest.json').read_text())
source = folder / 'frozen-owned-inputs.json'
assert hashlib.sha256(source.read_bytes()).hexdigest() == manifest['frozen_inputs_sha256']
code = Path(os.environ['CS_ATLAS_TOOLS']) / 'pihier/identity.py'
assert hashlib.sha256(code.read_bytes()).hexdigest() == manifest['candidate_identity_sha256']
data = json.loads(source.read_text())
pis = [dict(pi=pi, names=p['names'], blockedClusters=[]) for pi, p in data['pis'].items()]
ctx = SimpleNamespace(pis=pis, pid0={p['pi']: p for p in pis}, ov=data['reviews'], n=collections.Counter())
ctx.owned_work_credits = identity.owned_work_credit_index(ctx, data['owned_rows'])
results = []
for match in data['raw_matches']:
    pi, work = match['pi'], match['raw_work']
    candidates = identity.owned_work_byline_candidates(ctx, work)
    selected = [dict(position=i, raw_name=a.get('raw_author_name'), provider_author_id=(a.get('author') or {}).get('id'))
                for i, a in enumerate(work['authorships']) if pi in candidates.get(i, set())]
    periods = [contains(p['start'], p.get('end'), work['publication_date'], p.get('asof')) for p in data['pis'][pi]['periods']]
    expected = {'李柠': 'Ning Li', '郭为忠': 'Weizhong Guo'}.get(pi)
    if expected:
        assert [r['raw_name'] for r in selected] == [expected]
        assert 'supported' in periods
    else:
        assert all(value == 'outside' for value in periods)
    results.append(dict(pi=pi, id=work['id'], selected_credited_authorship=selected, normal_period_results=periods))
print(json.dumps(dict(scope='Actual byline candidate ingress only. No native package, primary-source re-review, global alias/ID or gate pass.',
                      rows=results, duplicate_provider_rows=ctx.n['owned_work_duplicate_authorship_rows'],
                      limits=['Ren remains outside approved appointment periods and requires compatible literal credited-name evidence.',
                              'Guo repeats the same full-name/provider-ID/affiliation facts with conflicting position/corresponding annotations. The existing first-match order is preserved; those role annotations are not certified.']),
                 ensure_ascii=False, indent=2))
