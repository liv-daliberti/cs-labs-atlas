"""Retain complete candidate context and withhold actual new secondary IDs."""
import collections
import copy
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import shutil

import atlas_paths as P
import census_overrides as CO
import overlay_root as O
from pihier.identity import apply_dump

q = P.SCRATCH / 'first40-stage05-20261203'
w = Path.cwd()
out = q / 'ucsd-complete-cache-1206'
out.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
dump = lambda p, x: p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n')
source = q / 'ucsd-union-edward-1206/refreshed-dblp-persons-school.json.gz'
full = json.loads(gzip.decompress(source.read_bytes()))
canonical_path = P.data('dblp-dump-persons-school.json.gz', 'ucsd')
canonical = json.loads(gzip.decompress(canonical_path.read_bytes()))
assert len(canonical['persons']) == 218 and len(full['persons']) == 1248
assert canonical['dump'] == full['dump']
assert all(full['persons'][pid] == row for pid, row in canonical['persons'].items())
assert all(set(ids) <= set(full['by_name'].get(name, [])) for name, ids in canonical['by_name'].items())
old_pis = json.loads(P.data('pis.json', 'ucsd').read_text())
old_by_name = {p['pi']: p for p in old_pis}
seal = json.loads((q / 'repair-ucsd-bounded-1206/ucsd/repair-input-seal.json').read_text())
pis = json.loads((O.out_part(Path(seal['overlay']), 'ucsd', 'derived', layout='school') / 'pis.json').read_text())
resolve = lambda name, school=None: P.data(name, school, root=w, layout='split')
section = CO.section('ucsd', resolve=resolve)
excluded_pids = {p['pi']: {pid.rstrip('/') for name in [p['pi'], p.get('censusName'), *p['names']]
                          for pid in (section.get(name, {}).get('dblp_drop') or [])} for p in pis}
excluded_orcids = {p['pi']: {v.removeprefix('https://orcid.org/').rstrip('/')
                            for name in [p['pi'], p.get('censusName'), *p['names']]
                            for v in (section.get(name, {}).get('orcid_drop') or [])} for p in pis}
projected = copy.deepcopy(pis)
apply_dump(projected, full, collections.defaultdict(set), collections.defaultdict(dict),
           collections.Counter(), school='ucsd', excluded_pids=excluded_pids, excluded_orcids=excluded_orcids)
actual_new = []
for p in projected:
    additions = sorted(set(p['orcid']) - set(old_by_name[p['pi']]['orcid']))
    if additions:
        assert not old_by_name[p['pi']]['orcid'], ('Existing positive ORCID needs separate source preservation', p['pi'])
        assert 'dblp_orcid_review' not in section.get(p['pi'], {}), p['pi']
        actual_new.append(dict(pi=p['pi'], candidate_orcids=additions, candidate_dblp=p['dblp'],
                               canonical_orcids=old_by_name[p['pi']]['orcid']))
identity = resolve('identity-bindings-school.json', 'ucsd')
before = json.loads(identity.read_text())
after = copy.deepcopy(before)
for item in actual_new:
    after.setdefault(item['pi'], {})['dblp_orcid_review'] = dict(
        allowed=[],
        why='The complete candidate bibliography exposes actual new secondary ORCID links ' + ', '.join(item['candidate_orcids'])
            + '. Their primary ownership has not been independently reviewed. Withhold these new provider links; all existing primary identities and ordinary per-work/advisee rules remain available. No namesake or absence assertion.',
        evidence=[])
dump(out / 'identity-bindings-before.json', before)
dump(identity, after)
target = out / 'refreshed-dblp-persons-school.json.gz'
shutil.copy2(source, target)
assert sha(target) == sha(source)
application = json.loads((q / 'ucsd-bounded-1206/bounded-source-application.json').read_text())
application.update(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                   purpose='Complete retained candidate bibliography context, exact previously reviewed genre corrections and withholding of actual new unreviewed secondary ORCID links.',
                   bounded_cache=dict(path=str(target), sha256=sha(target), persons=1248,
                                      canonical_persons_and_fields_preserved_exactly=True,
                                      all_existing_name_to_pid_mappings_retained=True,
                                      scope='Retain the full frozen school candidate preparation, not a reduced uniqueness universe. Native automatic deductions retain their existing guards and are not manual identity approvals.'),
                   actual_new_secondary_orcid_links_withheld=actual_new,
                   identity_source=dict(path=str(identity), sha256=sha(identity)),
                   earlier_bounded_trial=dict(path=str(q / 'repair-ucsd-bounded-1206/ucsd/repair-gates.json'),
                                              gate_5_open_findings=11,
                                              explanation='All eleven existing bound person records are absent from the218-person canonical cache. The226-person targeted runtime cache preserved source-approved corrections and unresolved relationships but could not close these bibliography gaps. Its sealed failed gate remains unchanged.'),
                   automatic_inference_caveat='The complete runtime candidate records are needed by the existing name/affiliation/coauthor guards. A reduced runtime cache is not complete competitor proof. No threshold or inference rule changes.',
                   helper=dict(path=str(Path(__file__)), sha256=sha(Path(__file__))))
dump(out / 'bounded-source-application.json', application)
report = w / 'reports/schools/first40-stage05-20261203/ucsd-complete-cache-1206'
report.mkdir(exist_ok=True)
shutil.copy2(out / 'bounded-source-application.json', report / 'bounded-source-application.json')
shutil.copy2(Path(__file__), report / 'prepare.py')
print('Complete1248-person context retained; actual new secondary ORCID policies:', len(actual_new))
