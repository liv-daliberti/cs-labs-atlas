"""Propose complete LAMP source-cohort roles/dates; independent review required."""
import collections
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P

BASE = P.SCRATCH / 'epfl-stage06-20261219'
PI = 'Martin Odersky'


def norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()).strip()


def main():
    members = [r for r in json.loads((BASE / 'all-member-preimages-after-18-identities.json').read_text())['members'] if r['pi'] == PI]
    by_name = {}
    for row in members:
        member = row['pre_correction_member']
        for name in [member['name']] + (member.get('aliases') or []):
            by_name[norm(name)] = row
    aliases = {'Nicolas Stucki': 'Nicolas Alexander Stucki',
               'Aleksander Boruch-Gruszecki': 'Aleksander Slawomir Boruch-Gruszecki',
               'Jonathan Brachthäuser': 'Jonathan Immanuel Brachthäuser',
               'Matthieu Bovel': 'Matt Bovel', 'Nguyên Cao Pham': 'Nguyên Pham'}
    for short, full in aliases.items():
        by_name[norm(short)] = by_name[norm(full)]
    versions = {v['sha256']: v for v in json.loads((BASE / 'lamp-source-version-catalogue.json').read_text())}
    assert len(versions) == 4
    facts = []; annotations = []; touched = set(); observations = collections.defaultdict(list)

    def add(row, relation):
        touched.add(row['student'])
        facts.append(dict(pi=PI, student=row['student'], relation=relation))

    for sha, version in versions.items():
        raw = (BASE / 'legacy-source-bytes' / sha).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha
        soup = BeautifulSoup(raw, 'html.parser')
        for card in soup.select('div.card-body'):
            name_tag = card.find('h3')
            if name_tag is None:
                continue
            literal = name_tag.get_text(' ', strip=True)
            if literal in {PI, 'Natascha Fontana'}:
                continue
            row = by_name[norm(literal)]
            heading = next(h.get_text(' ', strip=True) for h in card.find_all_previous('h3') if not h.find_parent(class_='card-body'))
            first_dd = card.find('dd'); position = first_dd.get_text(' ', strip=True) if first_dd else ''
            if position == 'Doctoral Assistant':
                role = 'phd'
            elif position == 'Project Student':
                role = 'student'
            elif heading == 'Ph.D. Students':
                role = 'phd'
            elif position == 'Committee Member':
                role = 'member'
            else:
                assert heading == 'Engineers', (literal, heading, position)
                role = 'research_staff'
            quote = card.get_text(' ', strip=True)
            add(row, dict(type='researched_membership', role=role, years=[version['year']],
                          years_basis='exact_source_current_person_card', programme_span_not_asserted=True,
                          sources=[dict(url=version['url'], sha256=sha, quote=quote),
                                   dict(url=version['url'], sha256=sha, quote=heading)]))
        former = soup.find(id='former-members').find_next('ul')
        for li in former.find_all('li', recursive=False):
            quote = li.get_text(' ', strip=True)
            if ' — ' not in quote:
                # The one named postdoc entry omits the dash.
                if 'Jonathan Brachthäuser Postdoc' not in quote:
                    continue
                literal, detail = 'Jonathan Brachthäuser', 'Postdoc 2020 – 2021'
            else:
                literal, detail = quote.split(' — ', 1)
                literal = re.sub(r'^Dr\.?\s+', '', literal)
            row = by_name.get(norm(literal))
            if row is None:
                continue
            observations[row['student']].append(dict(source=version, quote=quote))
            if version['year'] != 2026:
                continue
            ys = [int(y) for y in re.findall(r'\b(?:19|20)\d{2}\b', detail)]
            assert len(ys) == 2, (literal, detail)
            if max(ys) < 2016:
                continue
            if 'Ph.D. student/Postdoc' in detail:
                # The signed original source review already represents this
                # combined span generically, with a separate doctoral event.
                continue
            if 'Ph.D. student' in detail:
                role = 'phd'
            elif 'Postdoc' in detail:
                role = 'postdoc'
            elif 'Engineer' in detail:
                role = 'research_staff'
            else:
                assert 'Administrative' in detail
                role = 'administrative_staff'
            add(row, dict(type='researched_membership', role=role,
                          years=sorted(set([max(2016, min(ys)), min(2026, max(ys))])),
                          years_basis='literal_person_local_printed_interval', source_printed_years=ys,
                          programme_span_not_asserted=role != 'phd',
                          sources=[dict(url=version['url'], sha256=sha, quote=quote)]))
    for name, reason in {
        'Manohar Jonnalagedda': 'The2020 source has two contradictory former entries2012–2017 and2011–2016; the2022/2025/2026 roster prints2011–2016. Preserve all source claims and the separately printed owned doctoral event. Do not extend an active student interval to2017 from the contradictory older entry.',
        'Nicolas Alexander Stucki': 'The latest lab roster prints PhD membership2017–2022 while the owned doctoral profile and institutional event print2023. Preserve these distinct statements; the lab span is not extended by the doctoral event.',
        'Fengyun Liu': 'The latest lab roster prints PhD membership2016–2020 while the separately owned/institutional doctoral event prints2021. Preserve both source-specific facts without inventing continued enrolment through2021.',
        'Denys Shabalin': 'The latest lab roster prints PhD membership2014–2019 while the owned/institutional doctoral event prints2020. Preserve both source-specific facts without extending the printed span to2020.',
        'Hubert Plociniczak': 'The lab former roster prints PhD membership2009–2015, outside the school window, while the owned doctoral profile and institutional event print2016. Preserve the earlier roster claim as held provenance; the2016 event is not a continuing-membership inference.'
    }.items():
        row = by_name[norm(name)]
        annotations.append(dict(pi=PI, student=row['student'], reason_append=reason,
                                evidence=[dict(url=o['source']['url'], sha256=o['source']['sha256'], quote=o['quote']) for o in observations[row['student']]]))
    # Nada's combined student/postdoc relation is supplied by the earlier signed
    # complete source review; remove its old unspecific staff span as well.
    touched.add(by_name[norm('Nada Amin')]['student'])
    replace_pages = [dict(pi=PI, student=pid, urls=[v['url'] for v in versions.values()]) for pid in sorted(touched)]
    out = dict(status='proposed_full_source_cohort_exact_review_required', facts=facts, holds=[],
               replace_pages=replace_pages, annotations=annotations,
               census_members=len(members), modified_targets=len(touched),
               unchanged_master_thesis_members=[r['student'] for r in members if r['student'] not in touched],
               source_versions=list(versions.values()))
    path = BASE / 'lamp-cohort-temporal-supplement.json'
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(output=str(path), members=len(members), targets=len(touched), facts=len(facts), annotations=len(annotations))))


if __name__ == '__main__':
    main()
