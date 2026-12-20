"""Qualify the complete DSLAB conflicting doctoral-year source cohort."""
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path.cwd() / 'reports/schools/epfl-stage06-20261219'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    proposal_path = REPORT / 'proposed-legacy-temporal-repairs.v2.json'
    proposal = json.loads(proposal_path.read_text())
    assert hashlib.sha256(proposal_path.read_bytes()).hexdigest() == '484d54f09e4f01414e05d5473719d1a532d977c2adc90e6bdd661d21f624c3a0'
    cases = {c['name']: c for c in proposal['cases'] if c['correction']['pi'] == 'George Candea'}
    owned_sha = '7b65fae5adf18e3a84bfa571c22317d86bab869f20ba77f95af8cd0af286f2fc'
    owned_url = 'http://people.epfl.ch/george.candea'
    latest_sha = '6e1a48e79c039304540433034b4da865fba5f2dee9b5adc578e1818082ec8d82'
    latest_url = 'https://dslab.epfl.ch/people/'
    edits = []; annotations = []

    def edit(case, relation, replacement=None):
        edits.append(dict(pi='George Candea', student=case['correction']['student'],
                          relation_sha256=digest(relation), replacement=replacement))

    for name, own_name, owned_year, lab_year, doi in [
        ('Solal Pirelli', 'Solal Pirelli', 2024, 2023, '10.5075/epfl-thesis-9541'),
        ('Baris Kasikci', 'Baris Can Cengiz Kasikci', 2015, 2016, '10.5075/epfl-thesis-6873'),
        ('Silviu Andrica', 'Silviu Andrica', 2014, 2013, None)]:
        case = cases[name]; relations = case['correction']['relations']
        own_quote = f'{own_name} ({owned_year})'
        if name == 'Solal Pirelli':
            lab_quote = 'Dr. Solal Pirelli (PhD 2023, Developer at Sonar )'
        elif name == 'Baris Kasikci':
            lab_quote = 'Dr. Baris Kasikci (PhD 2016, Associate Professor at the University of Washington )'
        else:
            lab_quote = 'Dr. Silviu Andrica (PhD 2013, Product Manager at Microsoft Azure )'
        evidence = [dict(url=owned_url, sha256=owned_sha, quote=own_quote),
                    dict(url=owned_url, sha256=owned_sha, quote='Past EPFL PhD Students'),
                    dict(url=latest_url, sha256=latest_sha, quote=lab_quote)]
        for proof in evidence:
            raw = (BASE / 'legacy-source-bytes' / proof['sha256']).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == proof['sha256']
            assert R.norm_text(proof['quote']) in R.page_text(raw), proof
        if name != 'Silviu Andrica':
            lab_event = next(r for r in relations if r['role'] == 'phd_alumnus' and r['years'] == [lab_year])
            edit(case, lab_event)
        if name == 'Solal Pirelli':
            owned_event = next(r for r in relations if r['role'] == 'phd_alumnus' and r['years'] == [owned_year])
            qualified = copy.deepcopy(owned_event)
            qualified.update(degree_conferral_not_asserted=True,
                             source_qualification='The PI-owned doctoral profile prints2024 and the institutional thesis issue is2024; the lab separately prints PhD2023. This active point records the owned printed alumni event only. A unique graduation/conferral year remains unresolved; the conflicting lab event is held as source provenance.')
            edit(case, owned_event, qualified)
        else:
            current = next(r for r in relations if r['years'] == [2016] and r['role'] == ('phd' if name == 'Baris Kasikci' else 'member'))
            qualified = copy.deepcopy(current)
            qualified.update(role='member', student_period_unproven=True, programme_span_not_asserted=True,
                             degree_conferral_not_asserted=True,
                             source_qualification='Preserve the exact January2016 current lab/group observation. An earlier completed doctoral year is printed on the owned profile, and the lab degree-year label differs. This generic observation does not establish a continuing student programme, a new degree or a resolved graduation year in2016.')
            edit(case, current, qualified)
        annotations.append(dict(pi='George Candea', student=case['correction']['student'],
                                reason_append=f'The owned doctoral list prints{owned_year}, while the lab former list prints PhD{lab_year}. Preserve these source-specific claims and hold a unique degree-completion/conferral-year resolution. Do not activate the conflicting lab degree-year claim or infer continuous PhD membership between these labels. Separately proven in-window current group observations and institutional issue events remain distinct.',
                                evidence=evidence,
                                held_source_events=[dict(kind='lab_reported_PhD_year', year=lab_year, source_sha256=latest_sha),
                                                    dict(kind='owned_printed_doctoral_alumni_year', year=owned_year, source_sha256=owned_sha,
                                                         outside_school_window=owned_year < 2016, doctoral_doi=doi)]))
    out = BASE / 'degree-label-conflict-supplement.json'
    out.write_text(json.dumps(dict(status='proposed_exact_qualification_revision_requires_independent_review', facts=[], holds=[],
                                   replace_pages=[], annotations=annotations, edit_prepared_relations=edits,
                                   previous_proposal_sha256=hashlib.sha256(proposal_path.read_bytes()).hexdigest()),
                               indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), cases=len(annotations), exact_prepared_relation_edits=len(edits))))


if __name__ == '__main__':
    main()
