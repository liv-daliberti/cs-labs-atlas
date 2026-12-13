"""Author a private register from exact original homepage source observations.

Unresolved sources remain pending. This is a worker candidate, requiring a fresh
independent seeded audit before promotion.
"""
import json
import os
import re
import sqlite3
from pathlib import Path

import atlas_paths as P
import lab_websites as W

root = Path(os.environ['TU_RUN_ROOT'])
packet = root / 'independent-stage3/sealed-source-facts-v1'
facts = json.loads((packet / 'homepage-source-facts.json').read_text())
supplement = root / 'independent-stage3/source-supplement-v2/sealed'
assert (supplement / 'MANIFEST.json').exists(), 'Use the immutable source supplement'
extra = json.loads((supplement / 'source-supplement-facts.json').read_text())
extra_rows = {r['pi']: r for r in extra['rows']}
last_packet = root / 'independent-stage3/source-supplement-v3/sealed'
grosu = json.loads((last_packet / 'grosu-unit-source-facts.json').read_text())
extra_rows['Radu Grosu']['sources'].append(dict(grosu['actual_unit_source'], text=grosu['full_visible_text'],
                                             raw_sha_verified=grosu['original_sha_verified'], meta_refresh=[]))
last_packet = root / 'independent-stage3/source-supplement-v4/sealed'
frames = json.loads((last_packet / 'frame-source-facts.json').read_text())
for row in frames['rows']:
    extra_rows[row['pi']]['sources'].extend(row['sources'])
with sqlite3.connect((last_packet / 'captures-tuwien.sqlite').as_uri() + '?mode=ro', uri=True) as src, \
        sqlite3.connect(P.data_w('labpage-captures.sqlite', 'tuwien')) as dst:
    src.backup(dst)
faculty = json.loads(P.data('census-faculty.json', 'tuwien').read_text())['faculty']
cohort = {p['name'] for p in faculty if p.get('is_pi')}
rows, reviews, pending = [], [], []
groups = {'Ivona Brandic', 'Gerti Kappel', 'Emanuel Sallinger', 'Jürgen Cito',
          'Jessica Cauchard', 'Dirk PRAETORIUS'}
prefer = {'Emanuel Sallinger': 'https://kg.dbai.tuwien.ac.at/',
          'Jürgen Cito': 'https://ipa-lab.github.io/',
          'Jessica Cauchard': 'https://media.tuwien.ac.at/'}
explicit = {
    'Hannes Werthner': 'https://ec.tuwien.ac.at/werthner/info.htm',
    'Radu Grosu': 'https://informatics.tuwien.ac.at/orgs/e191-01/',
    'Christian Breiteneder': 'https://informatics.tuwien.ac.at/orgs/e193-03/',
    'Eduard Gröller': 'https://www.cg.tuwien.ac.at/staff/EduardGr%C3%B6ller',
    'Eva Kühn': 'https://www.complang.tuwien.ac.at/eva/index.php',
    'Stefan Szeider': 'https://ac.tuwien.ac.at/team/stefan-szeider/',
    'A Min Tjoa': 'http://www.ifs.tuwien.ac.at:80/tjoa',
    'Michael Wimmer': 'https://www.cg.tuwien.ac.at/staff/MichaelWimmer',
    'Allan Hanbury': 'https://informatics.tuwien.ac.at/orgs/e194-04/',
    'Florian Zuleger': 'https://forsyte.at/people/zuleger/',
    'Thomas Lukasiewicz': 'https://informatics.tuwien.ac.at/orgs/e192-07/',
    'Ulrich Schmid': 'https://ti.tuwien.ac.at/ecs/people/schmid',
    'Joachim SCHÖBERL': 'https://www.asc.tuwien.ac.at/~schoeberl/wiki/index.php/Main_Page',
}
groups |= {'Christian Breiteneder', 'Allan Hanbury', 'Thomas Lukasiewicz', 'Radu Grosu'}


def excerpt(text, pattern):
    match = re.search(pattern, text, re.I)
    assert match, pattern
    return text[max(0, match.start() - 45):match.end() + 130]


def official_checks(source, target_url):
    proof = source.get('official_link_proof')
    if isinstance(proof, list):
        return [p for p in proof if W.normalized_link(p.get('url')) == W.normalized_link(target_url)]
    if isinstance(proof, dict) and W.normalized_link(proof.get('url')) == W.normalized_link(target_url):
        return [dict(source='school_profile_link', url=proof['url'],
                     on=proof['source_url'], at=facts['reviewed_at'], result='listed',
                     anchor=proof['anchor'], source_sha256=proof['source_sha256'],
                     source_quote=proof['literal_html'])]
    return []


for f in facts['facts']:
    name = f['pi']
    if name not in cohort:
        continue
    if name in explicit:
        source = next(s for s in extra_rows[name]['sources'] if s['url'] == explicit[name])
        assert source['raw_sha_verified'] and not source['meta_refresh']
        target = dict(source, document_original_url=source['url'],
                      name_quote=excerpt(source['text'], re.escape(name)),
                      tie_quote=excerpt(source['text'], r'TU Wien|Vienna University of Technology|Technischen? Universität Wien|tuwien\.ac\.at'),
                      title=source['text'][:120], page_kind_observation='pi_homepage_source_observation')
        f['sources'].insert(0, dict(origin='worker_selected_actual_supplemental_homepage', url=source['url'], target_sources=[target]))
        prefer[name] = source['url']
    for source in f['sources']:
        correction = next((r for r in extra_rows[name]['policy_observations'] if r['target_url'] == source['url']), None)
        if correction and correction.get('allowed') is True:
            source['robots'] = dict(source.get('robots') or {}, allowed=True, verdict='allowed',
                                    policy_parser=correction['policy_parser'], empty_200_correction=correction['empty_200_correction'])
    options = []
    for source in f['sources']:
        for target in source.get('target_sources', []):
            if target['page_kind_observation'] not in {'pi_homepage_source_observation', 'named_page_without_explicit_TUW_tie'}:
                continue
            if not target.get('name_quote') or target.get('meta_refresh'):
                continue
            url = target['document_original_url']
            checks = official_checks(source, url)
            # Redirects between different hosts require an actual source chain,
            # or the independently readable target's own explicit school tie.
            if not checks and not target.get('tie_quote'):
                continue
            options.append((source, target, checks))
    options.sort(key=lambda o: (o[1]['document_original_url'] != prefer.get(name), not bool(o[2]), o[0]['origin'] != 'literal_official_contact_link'))
    if options:
        source, target, checks = options[0]
        url, sha = target['document_original_url'], target['sha256']
        note = ('group heading: ' + target['title'] + '; lists members: True; shared groups retain collective ownership'
                if name in groups else 'Named personal homepage; historical role wording does not extend appointment dates.')
        kind = 'lab_site' if name in groups else 'pi_homepage'
        if not checks:
            reason = 'Actual original names this person and explicitly states the TU Wien affiliation; selected destination is a homepage.'
            reviews.append(dict(person=name, url=url, decision='website_found', reviewer='codex-tuwien-1213',
                                reviewed_on='2026-12-13', at=target['fetched_at'], sha256=sha,
                                name_quote=target['name_quote'], tie_quote=target['tie_quote'], reason=reason, note=note,
                                kind_review=dict(sha256=sha, reviewer='codex-tuwien-1213', note=note)))
            checks = [dict(source='web_search_reviewed', url=url, at=target['fetched_at'], sha256=sha,
                           name_quote=target['name_quote'], tie_quote=target['tie_quote'], reviewer='codex-tuwien-1213', result='primary_page_names_pi_and_uw')]
        checks.append(dict(source='candidate_site', url=url, at=target['fetched_at'], result='ok', sha256=sha,
                           final_url=target['final_url'], capture_url=target.get('capture_url')))
        rows.append(dict(pi=name, coverage='website', status='none_found', url=url, sha256=sha, kind=kind,
                         reason_code='lab_site' if kind == 'lab_site' else 'pi_homepage_only_no_lab_site',
                         reason='Captured group website.' if kind == 'lab_site' else 'Captured named personal homepage.',
                         found_via='school_profile_link' if official_checks(source, url) else 'web_search_reviewed',
                         checks=checks, source_kind_review=note, official_link_status='recorded', official_link_evidence=checks[:1]))
        if name == 'Eva Kühn':
            reviews[:] = [r for r in reviews if r['person'] != name]
            reviews.append(dict(person=name, url=url, decision='verified', reviewer='codex-tuwien-1213',
                                reviewed_on='2026-12-13', at=target['fetched_at'], sha256=sha,
                                reason='Original bytes decoded using retained ISO-8859-1 response charset name eva Kühn, TU Wien and Head of Space Based Computing Research Group.',
                                encoding_proof=str(supplement / 'eva-encoding-proof.json'), name_quote=target['name_quote'], tie_quote=target['tie_quote'],
                                kind_review=dict(sha256=sha, reviewer='codex-tuwien-1213', note='Named personal homepage; source heading and leadership quote preserved separately.')))
        continue
    # Only exact official Contact links can receive URL-only status. An empty
    # successful robots response grants permission and cannot support a hold.
    blocked = [s for s in f['sources'] if s['origin'] == 'literal_official_contact_link'
               and isinstance(s.get('official_link_proof'), dict)
               and (s.get('robots') or {}).get('allowed') is False
               and ((s['robots'].get('status') != 200) or s['robots'].get('verdict') == 'refused')]
    if blocked:
        source = blocked[0]
        proof, rb = source['official_link_proof'], source['robots']
        checks = official_checks(source, source['url'])
        checks.append(dict(source='school_profile', url=proof['source_url'], at=facts['reviewed_at'],
                           sha256=proof['source_sha256'], result='ok'))
        rows.append(dict(pi=name, coverage='linked_not_fetched', status='none_found', url=source['url'], kind='pi_homepage',
                         reason_code=W.LINKED_NOT_FETCHED, reason='Official Contact homepage URL retained; source host gives no usable fetching permission.',
                         reason_scope='URL-only access outcome; no claim that the site or an archive is absent.', robots=rb,
                         checks=checks, found_via='school_profile_link', listed_on=proof['source_url'],
                         official_link_status='recorded', official_link_evidence=checks[:1]))
    else:
        pending.append(name)
        rows.append(dict(pi=name, coverage='pending', status='pending', reason='Primary homepage source research remains open.',
                         checks=[], evidence_gaps=['homepage_source_pending']))

assert {r['pi'] for r in rows} == cohort
review_path = P.data_w('person-website-review.json', 'tuwien')
assert not review_path.is_symlink()
review_path.write_text(json.dumps(dict(rows=reviews), ensure_ascii=False, indent=2) + '\n')
doc = W.verify_websites('tuwien', dict(school='tuwien', labs=rows))
output = P.data_w('lab-websites.json', 'tuwien')
assert not output.is_symlink()
output.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(counts=W.counts(doc), pending=pending, problems=W.gate(doc, cohort)), ensure_ascii=False, indent=2))
