"""Read only the retained native census inputs; write diagnostic snapshots locally."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

scratch = Path(sys.argv[1]).resolve()
seal_path = scratch.parent / 'first40-stage05-20261203/repair-ucsd-bounded-1206/ucsd/repair-input-seal.json'
overlay = Path(json.loads(seal_path.read_text())['overlay'])
tools = Path(os.environ['CS_ATLAS_TOOLS'])
os.environ.update(CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
                  CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
                  CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'),
                  CS_ATLAS_CENSUS=str(overlay / 'census'),
                  CS_ATLAS_LISTINGS=str(overlay / 'listings'),
                  CS_ATLAS_PERIODS=str(overlay / 'periods'),
                  CS_ATLAS_CAPTURES=str(overlay / 'captures'),
                  CS_ATLAS_SCHOOL_CONFIGS=str(tools.parent / 'schools'))
spec = importlib.util.spec_from_file_location('school_web', tools / 'school_web.py')
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)
P = boot.P
from pihier import census
from pihier.common import Ctx

ctx = Ctx('ucsd', here=overlay)
inputs = {}
for name in ['census-faculty-hierarchy.json', 'census-faculty.json', 'census-additions.json',
             'collection.json.gz', 'faculty-periods.json', 'listings.json', 'coverage.json',
             'identity-bindings-school.json', 'census-overrides-school.json', 'gap-evidence.json']:
    path = P.data(name, 'ucsd', root=overlay)
    assert overlay in path.parents, (name, str(path))
    inputs[name] = {'path': str(path), 'exists': path.exists(),
                    'sha256': hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None}
census.load(ctx)
census.reviewed_inputs(ctx)
old_ov = copy.deepcopy(ctx.ov)
census.pi_records(ctx)
before = copy.deepcopy(ctx.pis)
packet = json.loads((scratch / 'frozen-application-packet.json').read_text())
bindings = json.loads((scratch / 'candidate-bindings.json').read_text())
for row in packet['actual_new_secondary_orcid_links_withheld']:
    name = row['pi']
    assert not old_ov.get(name, {}).get('no_identity')
    ctx.ov.setdefault(name, {})['dblp_orcid_review'] = bindings[name]['dblp_orcid_review']
census.pi_records(ctx)
after = ctx.pis
assert len(before) == len(after) == 252
old_by_name = {p['pi']: p for p in before}
for p in after:
    old = old_by_name[p['pi']]
    assert {k: v for k, v in old.items() if k != 'dblpOrcidReview'} == {k: v for k, v in p.items() if k != 'dblpOrcidReview'}
for row in packet['actual_new_secondary_orcid_links_withheld']:
    assert not old_by_name[row['pi']]['orcid'], row['pi']
for name, value in [('fresh-before-census-pis.json', before), ('fresh-after-census-pis.json', after),
                    ('fresh-before-census-effective-overrides.json', old_ov)]:
    (scratch / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
receipt = {'scope': 'Only stock census.load, reviewed_inputs, pi_records; no identity scan or native output.',
           'before_pis': len(before), 'after_pis': len(after), 'original_input_hashes': inputs,
           'observed_49_before_census_orcids_all_empty': True,
           'all_PI_fields_identical_except_new_policy_metadata': True,
           'charter': {'path': str(P.SCHOOL_CONFIGS / 'ucsd.toml'),
                       'sha256': hashlib.sha256((P.SCHOOL_CONFIGS / 'ucsd.toml').read_bytes()).hexdigest()}}
(scratch / 'fresh-census-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('FRESH_CENSUS_DIAGNOSTIC_PASS', len(before), 'PIs; all49 new-provider candidate primary ORCIDs empty')
