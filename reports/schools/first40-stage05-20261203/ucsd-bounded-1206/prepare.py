"""Prepare a bounded, lossless identity cache and exact reviewed exclusions."""
import copy
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import shutil

import atlas_paths as P
import census_overrides as CO

w = Path.cwd()
q = P.SCRATCH / 'first40-stage05-20261203'
out = q / 'ucsd-bounded-1206'
out.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
dump = lambda p, x: p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n')
old_path = P.data('dblp-dump-persons-school.json.gz', 'ucsd')
full_path = q / 'ucsd-union-edward-1206/refreshed-dblp-persons-school.json.gz'
old = json.loads(gzip.decompress(old_path.read_bytes()))
full = json.loads(gzip.decompress(full_path.read_bytes()))
assert old['dump'] == full['dump']
assert all(full['persons'][pid] == record for pid, record in old['persons'].items())
approved = ['f/JeanneFerrante', 'k/IngolfKruger', '69/1463', '41/2337', '94/4658', '134/4031',
            '11/6446', '91/952-4', '14/2190-1', '55/2270-25', '161/3213', '45/339']
selected = ['https://dblp.org/pid/' + pid for pid in approved]
new = copy.deepcopy(old)
for pid in selected:
    new['persons'][pid] = copy.deepcopy(full['persons'][pid])
# Preserve every existing name mapping, add only mappings to selected records.
for name, ids in full['by_name'].items():
    additions = [pid for pid in ids if pid in selected]
    if additions:
        new['by_name'][name] = list(dict.fromkeys(new['by_name'].get(name, []) + additions))
assert len(old['persons']) == 218 and len(new['persons']) == 226
assert all(new['persons'][pid] == value for pid, value in old['persons'].items())
assert all(all(pid in new['by_name'][name] for pid in ids) for name, ids in old['by_name'].items())
cache_path = out / 'refreshed-dblp-persons-school.json.gz'
cache_path.write_bytes(gzip.compress((json.dumps(new, ensure_ascii=False) + '\n').encode(), mtime=0))
identity = P.data('identity-bindings-school.json', 'ucsd', root=w, layout='split')
before = json.loads(identity.read_text())
resolve = lambda name, school=None: P.data(name, school, root=w, layout='split')
section_before = CO.section('ucsd', resolve=resolve)
review_dir = w / 'reports/schools/ucsd-preservation26-review-20261206'
verdict_path = review_dir / 'casewise-verdicts.json'
quote_path = review_dir / 'primary-quotation-supplement.json'
verdicts = json.loads(verdict_path.read_text())
quotes = json.loads(quote_path.read_text())
assert sha(verdict_path) == 'ee4ada3627595f2f1e50ffff0e9bf8305371fbe1ed83930395fc112fe3e485a2'
assert sha(quote_path) == '289423f90f656cc213f9047b5664349ab1cf015b36e919616e6b1620caeaa4cc'
assert len(quotes['entries']) == 19
after = copy.deepcopy(before)
applications = []
for case in quotes['entries']:
    pi = case['pi']
    assert not section_before.get(pi, {}).get('no_identity'), pi
    assert case['verdict'] == 'PASS_EXCLUSION'
    for evidence in case['evidence']:
        assert sha(Path(evidence['artifact'])) == evidence['sha256']
        assert evidence['quote_is_verbatim']
    row = dict(oa=case['oa'], citation_doi=case['doi'], title=case['title'],
               year_in_prior_claim=case['year_in_prior_claim'],
               why=case['qualification'], reviewed_by=quotes['reviewer'], reviewed_on='2026-12-06',
               recorded_by='codex-stage5-20261206', rule='R-PAP-39',
               scope='Only this exact PI/OpenAlex edition; citation_doi is provenance and is not a global DOI selector.',
               evidence=case['evidence'])
    entry = after.setdefault(pi, {})
    if 'not_papers' not in entry:
        entry['not_papers'] = copy.deepcopy(section_before.get(pi, {}).get('not_papers') or [])
    assert not any(e.get('oa') == row['oa'] for e in entry['not_papers'])
    entry['not_papers'].append(row)
    applications.append(dict(pi=pi, oa=row['oa'], citation_doi=row['citation_doi'], source_case=case['case']))
signed = w / 'reports/schools/ucsd-stage5-fixed4-review-20261206/signed-audit-identity.json'
assert sha(signed) == '137f0284de7448810323782ec2503288381c4cd3ba110aff5c8ae4f980d589ba'
dump(out / 'identity-bindings-before.json', before)
dump(identity, after)
audit = P.data('audit-identity.json', 'ucsd', root=w, layout='split')
shutil.copy2(signed, audit)
section_after = CO.section('ucsd', resolve=resolve)
for pi in set(section_before) | set(section_after):
    a = dict(section_before.get(pi) or {})
    b = dict(section_after.get(pi) or {})
    a.pop('not_papers', None)
    b.pop('not_papers', None)
    # bind() explicitly stores False for an already absent/false identity hold.
    if not a.get('no_identity'):
        a['no_identity'] = False
    if not b.get('no_identity'):
        b['no_identity'] = False
    assert a == b, ('Unintended scientific change', pi)
receipt = dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), school='ucsd',
               purpose='Bounded approved identity cache and exact original-source genre corrections; not a school bibliography/pagination refresh.',
               canonical_cache=dict(path=str(old_path), sha256=sha(old_path), persons=218),
               complete_preparation_authority=dict(path=str(full_path), sha256=sha(full_path), persons=len(full['persons']),
                                                  limit='Retains all original candidate research; minimal runtime cache is not a complete competitor universe.'),
               bounded_cache=dict(path=str(cache_path), sha256=sha(cache_path), persons=226,
                                  selected_complete_persons=selected, canonical_persons_and_fields_preserved_exactly=True,
                                  all_existing_name_to_pid_mappings_retained=True),
               pagination_policy='No new school pagination file. Preserve canonical absence and existing global pagination evidence; this is a bounded identity update, not a school-wide pagination refresh.',
               canonical_local_pages_absent=not P.data('dblp-dump-pages-school.json.gz', 'ucsd').exists(),
               source_review=dict(path=str(verdict_path), sha256=sha(verdict_path)),
               original_quotations=dict(path=str(quote_path), sha256=sha(quote_path)),
               exact_oa_only_exclusions=applications, allowed_missing_student_links=[x for x in verdicts['student_cases'] if x['verdict']=='PASS_EXCLUSION'],
               preserved_pi_holds=quotes['unchanged_holds'], preserved_student_holds=quotes['student_holds_unchanged'],
               identity_source=dict(path=str(identity), sha256=sha(identity)), signed_four_case_audit=dict(path=str(audit), sha256=sha(audit)),
               native_or_delivery_approval=False)
assert receipt['canonical_local_pages_absent']
dump(out / 'bounded-source-application.json', receipt)
print('Prepared226-person bounded cache,19OA-only source corrections; independent application review and native validation pending.')
