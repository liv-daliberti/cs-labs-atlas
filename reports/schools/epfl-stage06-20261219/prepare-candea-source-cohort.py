"""Reify complete DSLAB source roles, doctoral events and historical cards."""
import hashlib
import json
import re
import unicodedata

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
PI = 'George Candea'


def norm(text):
    return re.sub(r'[^a-z]+', ' ', unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()).strip()


def main():
    members = [r for r in json.loads((BASE / 'all-member-preimages-after-18-identities.json').read_text())['members'] if r['pi'] == PI]
    by_name = {norm(r['pre_correction_member']['name']): r for r in members}
    for short, full in {'Georg Schmid': 'Georg Stefan Schmid', 'Rishabh Iyer': 'Rishabh Ramesh Iyer',
                        'Roshan Nair': 'Roshan Ramachandran Nair'}.items():
        by_name[norm(short)] = by_name[norm(full)]
    versions = [v for v in json.loads((BASE / 'candea-source-version-catalogue.json').read_text()) if v['url'].rstrip('/').endswith('people')]
    assert len(versions) == 4
    facts = []; annotations = []; touched = set(); disputed = []
    headings = {'Faculty', 'Administrative assistant', 'PhD students', 'Research scholars', 'PocketCampus team',
                'Software developers', 'Alumni', 'Current students', 'Current PhD students & Postdocs',
                'Current PhD students', 'Former PhD students', 'Former PhD students & Postdocs',
                'Former M.S. students (in construction)', 'Other alumni (in construction)', 'Overview'}
    for version in versions:
        sha = version['sha256']; raw = (BASE / 'legacy-source-bytes' / sha).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha
        section = None
        for line in R.page_text_lines(raw).splitlines():
            if line in headings:
                section = line
                continue
            literal = re.sub(r'^Dr\.\s+', '', line.split('(', 1)[0].strip())
            row = by_name.get(norm(literal))
            if row is None:
                continue
            role = None; years = None; basis = None
            if section in {'PhD students', 'Current students', 'Current PhD students & Postdocs', 'Current PhD students'}:
                if '(Postdoc)' in line:
                    assert literal == 'Diyu Zhou' and version['year'] == 2025
                    disputed.append(dict(source=version, quote=line))
                    touched.add(row['student'])
                    continue
                assert '(PhD' in line or section in {'PhD students', 'Current PhD students'}, line
                role = 'phd'; years = [version['year']]; basis = 'exact_archived_or_live_current_doctoral_roster'
            elif section in {'Research scholars', 'PocketCampus team'}:
                role = 'member'; years = [version['year']]; basis = 'exact_archived_current_group_section'
            elif version['year'] == 2026 and section == 'Former PhD students & Postdocs':
                doctoral = re.search(r'\(PhD (\d{4})', line)
                postdoc = re.search(r'\(Postdoc (\d{4})-(\d{4})', line)
                if doctoral:
                    role = 'phd_alumnus'; years = [int(doctoral[1])]; basis = 'literal_person_local_printed_doctoral_year'
                elif postdoc:
                    role = 'postdoc'; years = [int(postdoc[1]), int(postdoc[2])]; basis = 'literal_person_local_printed_postdoc_interval'
                else:
                    raise AssertionError(line)
            if role is None or max(years) < 2016:
                continue
            touched.add(row['student'])
            facts.append(dict(pi=PI, student=row['student'], relation=dict(type='researched_membership', role=role,
                              years=years, years_basis=basis, programme_span_not_asserted=role != 'postdoc',
                              sources=[dict(url=version['url'], sha256=sha, quote=line),
                                       dict(url=version['url'], sha256=sha, quote=section)])))
    assert len(disputed) == 1
    row = by_name[norm('Diyu Zhou')]
    annotations.append(dict(pi=PI, student=row['student'],
                            reason_append='The latest lab roster prints Postdoc2023–2024 and a destination faculty position at Peking University. The May2025 archived roster still calls Diyu a current postdoc. Preserve both source claims and hold a unified end-date/2025-active-postdoc decision; do not extend the printed EPFL postdoc span to2025.',
                            evidence=[dict(url=o['source']['url'], sha256=o['source']['sha256'], quote=o['quote']) for o in disputed]))
    out = dict(status='proposed_complete_source_cohort_exact_review_required', native_PI_members=len(members),
               facts=facts, holds=[], annotations=annotations,
               replace_pages=[dict(pi=PI, student=sid, urls=[v['url'] for v in versions]) for sid in sorted(touched)],
               source_versions=versions,
               omitted_new_source_member='Lucian Mogosanu (in exchange), PhD/current2016: separate independently reviewed membership proposal; never silently discarded or merged.',
               undated_alumni_policy='Undated former master/other alumni supply no capture-year membership; dated historical PocketCampus entries remain discrete2016/2020 generic observations.')
    path = BASE / 'candea-cohort-temporal-supplement.json'
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(path), targets=len(touched), facts=len(facts), native_members=len(members))))


if __name__ == '__main__':
    main()
