"""Wire selected identities into the native layer using captured school-work evidence."""
import argparse
import copy
import datetime
import json

import atlas_paths as P
import census_overrides as CO
from oa_identity_school import evidence
from pihier import census
from pihier.common import Ctx, as_list


def wire(school):
    root = P.SCRATCH / 'ucla-technion-papers-20261208'
    private = (root / f'private-{school}').resolve()
    selected = json.loads((root / f'{school}-auto-application.json').read_text())['applied']
    observed = evidence(school, {a for row in selected.values() for a in row['openalex']})
    assert CO.onboarding(school)
    target = P.data_w('census-overrides-school.json', school)
    assert target.resolve().is_relative_to(private) and not target.is_symlink()
    original = json.loads(target.read_text()) if target.exists() else {}
    local = copy.deepcopy(original)
    effective = CO.section(school)
    applied, skipped = {}, {}
    for name, row in selected.items():
        old = effective.get(name) or {}
        ids = [a for a in row['openalex'] if a in observed]
        blocked = {str(a).rsplit('/', 1)[-1] for key in ('not_openalex', 'mixed_openalex') for a in old.get(key) or []}
        if old.get('no_identity') or old.get('no_papers') or old.get('blocked_clusters') or any(a.rsplit('/', 1)[-1] in blocked for a in ids):
            skipped[name] = 'existing identity hold or rejected cluster preserved'
            continue
        if not ids:
            skipped[name] = 'no captured school-work evidence; decision remains a proposal'
            continue
        entry = local.setdefault(name, {})
        entry['openalex'] = list(dict.fromkeys(as_list(old.get('openalex')) + ids))
        entry.setdefault('why_openalex', 'Private bibliography trial: ' + row['why'])
        entry['openalex_evidence'] = list(old.get('openalex_evidence') or []) + [dict(author_id=a, **observed[a]) for a in ids]
        applied[name] = dict(openalex=ids, evidence=[dict(author_id=a, **observed[a]) for a in ids])
    alias_path = root / f'{school}-source-bindings.json'
    aliases = json.loads(alias_path.read_text()) if alias_path.exists() else []
    for binding in aliases:
        name, pid = binding['pi'], binding['pid']
        assert binding.get('evidence') and binding.get('aliases')
        entry = local.setdefault(name, {})
        old = effective.get(name) or {}
        assert not old.get('no_identity') and pid not in as_list(old.get('dblp_drop'))
        entry['dblp'] = list(dict.fromkeys(as_list(old.get('dblp')) + [pid]))
        entry['aliases'] = list(dict.fromkeys(as_list(old.get('aliases')) + binding['aliases']))
        entry['bibliography_source_alias_review'] = binding
    (root / f'{school}-local-overrides-before-integration.json').write_text(json.dumps(original, ensure_ascii=False, indent=2) + '\n')
    temp = target.with_name(target.name + '.integration.tmp')
    temp.write_text(json.dumps(local, ensure_ascii=False, indent=1) + '\n')
    temp.replace(target)
    ctx = Ctx(school)
    for stage in (census.load, census.reviewed_inputs, census.pi_records, census.index_pis):
        stage(ctx)
    native = {p['pi']: p for p in ctx.pis}
    for pi, row in applied.items():
        assert set(row['openalex']) <= set(native[pi]['reviewedOpenAlex']), pi
    for binding in aliases:
        assert binding['pid'] in native[binding['pi']]['dblp']
        assert set(binding['aliases']) <= set(native[binding['pi']]['names'])
    receipt = dict(school=school, created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            status='Provisional native identity integration; independent review remains open',
            private_target=str(target), applied=applied, skipped=skipped,
            aliases=aliases, native_labs=len(ctx.pis),
            production_preflight='pass; every integrated author id is present in native reviewedOpenAlex')
    (root / f'{school}-native-identity-integration.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(school=school, integrated=len(applied), skipped=skipped, native_labs=len(ctx.pis))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['ucla', 'technion'])
    wire(parser.parse_args().school)
