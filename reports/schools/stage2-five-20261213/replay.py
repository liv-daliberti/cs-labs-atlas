"""Rebuild native census outputs privately, retaining original evidence audits."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re

import atlas_paths as P
import census_build as C
import excluded_audit as E
import source_identity_groups as G
import stage_gate as SG
import listing_rows as LR
import school_config as S

SCHOOLS = ('pku', 'usc', 'stonybrook', 'northwestern', 'mbzuai')
RUN = P.SCRATCH / 'stage2-five-1213'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def main():
    key = SCHOOLS[int(os.environ['SLURM_ARRAY_TASK_ID'])]
    out = RUN / key
    assert Path(P.CODE).resolve() == (out / 'overlay').resolve()
    for name in ('census-faculty.json', 'listings.json', 'collection.json.gz'):
        assert P.data(name, key).resolve().is_relative_to(Path(P.CODE).resolve())
    audit_path = P.data('excluded-unresolved-audit.json', key)
    review_path = P.data('cs-related-review.json', key)
    audit_before = hashlib.sha256(audit_path.read_bytes()).hexdigest()
    review_before = hashlib.sha256(review_path.read_bytes()).hexdigest()
    before = json.loads((out / 'before/census-faculty.json').read_text())
    old_rows = {r['name']: r for r in before['faculty']}
    baseline = {s: SG.evaluate(key, s) for s in ('0', '1', '2')}
    rejected_non_people = []
    if key == 'stonybrook':
        cfg = S.get(key)
        rw = S.field(cfg, 'census.rank_words', {}) or {}
        tm = {d['code']: re.compile(d.get('title_match') or r'.', re.I) for d in S.listing_units(cfg)}
        actual, _, _ = LR.dated_evidence(key, cfg, rw, tm)
        assert not any(r['name_listed'] == 'Imaging, Detector Modeling' for r in actual)
        path = P.data('rows.json', key)
        all_rows = json.loads(path.read_text())
        rejected_non_people = [r for r in all_rows if r['name_listed'] == 'Imaging, Detector Modeling'
                               and r.get('source_kind') == 'official_graduate_bulletin']
        assert len(rejected_non_people) == 13
        assert not any(r.get('is_pi') for r in rejected_non_people)
        retained = [r for r in all_rows if r not in rejected_non_people]
        assert len(retained) + len(rejected_non_people) == len(all_rows)
        P.data_w('rows.json', key).write_text(json.dumps(retained, ensure_ascii=False, indent=1) + '\n')
    C.main(key)
    after = json.loads(P.data('census-faculty.json', key).read_text())
    stable_names = []
    if key == 'usc':
        new_names = {r['name'] for r in after['faculty']}
        rename = {}
        for name, old in old_rows.items():
            if name in new_names:
                continue
            matches = [r for r in after['faculty'] if name in r.get('aliases', [])]
            assert len(matches) == 1, (name, 'old native group must be conserved once')
            new = matches[0]
            literal = {(s['url'], s['sha256'], s['quote']) for s in new['sources']}
            assert {(s['url'], s['sha256'], s['quote']) for s in old['sources']} <= literal
            expanded = new['name']
            rename[expanded] = name
            new['aliases'] = list(dict.fromkeys([expanded] + [a for a in new.get('aliases', []) if a != name]))
            new.update(name=name, structure_name=name, collection_person_id=old['collection_person_id'])
            stable_names.append(dict(canonical=name, newer_literal_name=expanded,
                                     basis='Unique rebuilt native group retains every original literal source observation and the old full name as an alias. Stable export identity only; no new bibliographic or date inference.'))
        listing_path = P.data('listings.json', key)
        listings = json.loads(listing_path.read_text())
        for row in listings:
            row['pi'] = rename.get(row['pi'], row['pi'])
        listing_path.write_text(json.dumps(listings, ensure_ascii=False, indent=0) + '\n')
        P.data('census-faculty.json', key).write_text(json.dumps(after, ensure_ascii=False, indent=1) + '\n')
    rows = {r['name']: r for r in after['faculty']}
    _, groups, partition = G.partition(key, json.loads(P.data('rows.json', key).read_text()))
    assert partition == after['source_observation_partition']
    assert hashlib.sha256(audit_path.read_bytes()).hexdigest() == audit_before
    assert hashlib.sha256(review_path.read_bytes()).hexdigest() == review_before
    review = json.loads(review_path.read_text())
    audit = json.loads(audit_path.read_text())
    population = E.excluded_rows(review['decisions'])
    # Use the repository's actual validity rule (fixed sampled failures may leave the class).
    state = E.findings(key, review['decisions'])
    results = {s: SG.evaluate(key, s) for s in ('0', '1', '2')}
    changes = []
    for name in sorted(set(old_rows) & set(rows)):
        old, new = old_rows[name], rows[name]
        fields = [f for f in sorted(set(old) | set(new)) if old.get(f) != new.get(f)]
        if fields:
            changes.append(dict(name=name, changed_fields=fields, before_pi=old.get('is_pi'), after_pi=new.get('is_pi'),
                                before_years=old.get('years_listed'), after_years=new.get('years_listed')))
    with gzip.open(out / 'before/collection.json.gz', 'rt') as stream:
        old_collection = json.load(stream)
    # The bootstrap collection from census_build is evidence for newly observed people only.
    # Keep the live collection's works/links/units and all existing person records intact.
    with gzip.open(P.data('collection.json.gz', key), 'rt') as stream:
        bootstrap = json.load(stream)
    old_ids = {r['id'] for r in old_collection['people']}
    if stable_names:
        renames = {r['newer_literal_name']: r['canonical'] for r in stable_names}
        for person in bootstrap['people']:
            if person['name'] in renames:
                person['name'] = renames[person['name']]
                person['id'] = old_rows[person['name']]['collection_person_id']
    new_people = [r for r in bootstrap['people'] if r['id'] not in old_ids]
    conserved = dict(old_collection)
    conserved['people'] = old_collection['people'] + new_people
    P.data_w('collection.json.gz', key).write_bytes(gzip.compress(json.dumps(conserved, ensure_ascii=False).encode(), mtime=0))
    result = dict(school=key, baseline=baseline, gates=results, source_partition=partition, audit_sha256=audit_before,
                  review_sha256=review_before, exclusion_population=len(population), sample=len(audit['sample']),
                  seed=audit['seed'], reviewer=audit.get('reviewer'), audit_state=state,
                  old_faculty=len(old_rows), new_faculty=len(rows),
                  removed_faculty=sorted(set(old_rows) - set(rows)), added_faculty=sorted(set(rows) - set(old_rows)),
                  faculty_changes=changes, old_collection_people=len(old_collection['people']),
                  new_collection_people=len(conserved['people']), added_collection_people=[r['id'] for r in new_people],
                  existing_people_sha256=digest(old_collection['people']),
                  conserved_non_people_sha256=digest({k: v for k, v in old_collection.items() if k != 'people'}),
                  unresolved_source_groups=len(groups), collection_existing_records_preserved=True)
    result.update(stable_native_names=stable_names, rejected_non_person_observations=rejected_non_people)
    (out / 'replay-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n')
    print(key, 'gates', {s: r['gate'] for s, r in results.items()}, 'faculty', len(old_rows), '→', len(rows),
          'removed', result['removed_faculty'], 'new people', len(new_people), flush=True)


if __name__ == '__main__':
    main()
