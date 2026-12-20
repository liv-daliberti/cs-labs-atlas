"""Reify the complete four-version Brbic roster without backward role borrowing."""
import hashlib
import json
import re
import unicodedata

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
PI = 'Maria Brbic'


def norm(text):
    text = re.sub(r'\([^)]*\)', '', text)
    return re.sub(r'[^a-z]+', ' ', unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()).strip()


def main():
    probe = json.loads((BASE / 'all-member-preimages-final-repair-inputs.json').read_text())
    members = [r for r in probe['members'] if r['pi'] == PI]
    names = {norm(r['pre_correction_member']['name']): r for r in members}
    names[norm('Jérémy Baffou')] = names[norm('Jérémy Jean Philippe Baffou')]
    versions = json.loads((BASE / 'brbic-source-version-catalogue.json').read_text())
    assert len(versions) == 4
    roles = {'phd students': 'phd', 'master students': 'masters', 'student researchers': 'student',
             'postdoctoral researchers': 'postdoc', 'visiting phd students': 'visiting',
             'interns': 'intern', 'research engineers': 'research_staff'}
    boundaries = {'faculty', 'administration', 'administrative assistant', 'lab alumni', 'administrative staff'}
    facts = []; touched = set(); new_names = set(); annotations = []
    for version in versions:
        raw = (BASE / 'legacy-source-bytes' / version['sha256']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == version['sha256']
        role = None; heading = None
        for line in R.page_text_lines(raw).splitlines():
            folded = line.casefold()
            if folded in roles:
                heading = line; role = roles[folded]
                continue
            if folded in boundaries:
                role = None
                continue
            if role is None:
                continue
            row = names.get(norm(line))
            if row is None:
                if line in {'Arghavan Kassraie', 'Oyindamola Olatunji'}:
                    new_names.add(line)
                continue
            touched.add(row['student'])
            facts.append(dict(pi=PI, student=row['student'], relation=dict(type='researched_membership', role=role,
                              years=[version['year']], years_basis='exact_source_current_role_heading',
                              programme_span_not_asserted=True,
                              sources=[dict(url=version['url'], sha256=version['sha256'], quote=heading),
                                       dict(url=version['url'], sha256=version['sha256'], quote=line)])))
    current = next(v for v in versions if v['year'] == 2026)
    raw = (BASE / 'legacy-source-bytes' / current['sha256']).read_bytes()
    for name, quote, explanation in [
        ('Artyom Gadetsky', 'Artyom Gadetsky ML Research Scientist, Apple', 'The current source puts the person in Lab Alumni and prints an external destination. Keep actual earlier PhD roster points; no EPFL research-staff period is established by the destination. No identity merge with the separate Artem Gadetskii record is asserted.'),
        ('Ramon Vinas Torné', 'Ramon Vinas Torné Research Scientist, Isomorphic Labs', 'Keep the actual2025 Postdoctoral Researchers observation; the later undated alumni destination is not an EPFL research-staff title or an active2026 EPFL membership.'),
        ('Myeongho Jeon', 'Myeongho Jeon Researcher, KAIST', 'Keep the actual2025 Postdoctoral Researchers observation under the explicit parenthetical Andy name form. The later alumni destination supplies no EPFL research-staff period.'),
        ('Chanakya Ekbote', 'Chanakya Ekbote (EPFL) – Master’s Student', 'The actual2024 current Student Researchers entry establishes a student membership point with degree unspecified. Preserve the separate undated master-alumni label without borrowing its degree role into2024.'),
        ('Jan Sobotka', 'Jan Sobotka (EPFL) – MSc Student', 'The actual2025 current Student Researchers entry establishes a student membership point with degree unspecified. Preserve the separate undated MSc-alumni label without assigning a master year from it.')]:
        row = names[norm(name)]
        assert row['student'] in touched
        assert R.norm_text(quote) in R.page_text(raw), quote
        annotations.append(dict(pi=PI, student=row['student'], reason_append=explanation,
                                evidence=[dict(url=current['url'], sha256=current['sha256'], quote='Lab Alumni'),
                                          dict(url=current['url'], sha256=current['sha256'], quote=quote)]))
    assert new_names == {'Arghavan Kassraie', 'Oyindamola Olatunji'}
    out = BASE / 'brbic-cohort-temporal-supplement.json'
    out.write_text(json.dumps(dict(status='proposed_complete_source_cohort_exact_review_required', native_members=len(members),
                                   facts=facts, holds=[], annotations=annotations,
                                   replace_pages=[dict(pi=PI, student=sid, urls=[v['url'] for v in versions]) for sid in sorted(touched)],
                                   source_versions=versions, separately_proposed_current_memberships=sorted(new_names),
                                   undated_alumni_policy='No capture year is assigned to an undated former member. Existing separately sourced institution/profile episodes remain independent.'),
                               indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), targets=len(touched), source_bound_points=len(facts), current_omissions=len(new_names))))


if __name__ == '__main__':
    main()
