"""Author identity candidates only from literal owned links or a school-qualified DBLP original.

The output remains a worker candidate until independently reviewed. Unique
names alone never bind an author, and global bibliographies prove no appointment.
"""
import gzip
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from bs4 import BeautifulSoup

from oa_identity_candidates import name_match

run = Path(os.environ['CISPA_REPORT']).parent
out = run / 'report'
facts = json.loads((run.parent / 'cispa-identity-independent-20261214/local82-identity-sourcefacts.json').read_text())
sites = json.loads((run.parent / 'cispa-independent-20261214/remaining49-retained-source-facts.json').read_text())
site_rows = {r['pi']: r for r in sites['rows']}
inventory = Path(os.environ.get('CISPA_INVENTORY_ROOT') or out)
persons = json.load(gzip.open(inventory / 'dblp-persons.json.gz', 'rt'))['persons']
xml = json.load(gzip.open(inventory / 'integration-dblp-xml.json.gz', 'rt'))['profiles']
bindings, pending = {}, []


def link_key(url):
    p = urlsplit(url or '')
    return p.netloc.lower() + p.path.rstrip('/') + ('?' + p.query if p.query else '') if p.scheme in ('http', 'https') else None


for row in facts['rows']:
    name = row['pi']
    if name == 'Georgeta-Cristina Gârbacea':
        continue  # exact official source-card alias, represented by Cristina Garbacea
    links = []
    direct = []
    for target in site_rows.get(name, {}).get('candidate_target_observations', []):
        proof = target.get('literal_official_link_proof') or {}
        if proof.get('source_url') and proof.get('source_sha256') and proof.get('literal_anchor_html'):
            links.append((target['url'], dict(url=proof['source_url'], sha256=proof['source_sha256'],
                                             quote=proof['literal_anchor_html'], linked_url=target['url'])))
    for source in row['retained_person_sources']:
        raw = Path(source['raw_file']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source['sha256']
        manual_bio = (name, source['sha256']) in {
            ('Jane Im', '01ebeefc8e564d38f976dd148cb4c035b8d9685650e9b518cf4f2679d25aeb6f'),
            ('Pierre Meyer', '943e696d522773bf78d627bb2b30c0fc6584348657c00cabef005dcdaa05ae50'),
        }
        if manual_bio:
            visible = BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
            assert name in visible and 'CISPA' in visible and 'tenure-track faculty' in visible
        if not source.get('heading_matches_canonical_name') and not manual_bio:
            continue
        for link in source.get('homepage_links', []) + source.get('identity_links', []):
            href = link['href']
            assert href.encode() in raw or href.replace('&', '&amp;').encode() in raw
            ev = dict(url=source['url'], sha256=source['sha256'], quote=href,
                      name_quote=name if manual_bio else source['heading_quotes'][0], linked_url=href)
            links.append((href, ev))
            if '/pid/' in href and 'dblp' in urlsplit(href).netloc:
                direct.append(('https://dblp.org/pid/' + href.split('/pid/', 1)[1].removesuffix('.html'), ev))
    choices = []
    for pid, person in persons.items():
        if person.get('disambiguation') or not any(name_match(name, re.sub(r'\s+\d{4}$', '', n), strict=True) for n in person['names']):
            continue
        original = xml[pid]
        assert hashlib.sha256(original['body'].encode()).hexdigest() == original['sha256']
        original_ev = dict(url=pid, sha256=original['sha256'], quote='', name_quote_parts=person['names'])
        evidence, kind = [], None
        for target, ev in direct:
            if target == pid:
                evidence = [ev]
                kind = 'literal_named_owned_dblp_link'
                break
        if not evidence:
            for target, ev in links:
                match = next((u for u in person.get('urls', []) if link_key(u) and link_key(u) == link_key(target)), None)
                if match:
                    original_ev['quote'] = match
                    evidence = [ev, original_ev]
                    kind = 'same_scheme_normalized_owned_homepage_path_on_official_source_and_dblp'
                    break
        if not evidence:
            notes = [a for a in person.get('affiliations', []) if re.search(r'\bCISPA\b|Helmholtz Center for Information Security', a, re.I)]
            school_links = [u for u in person.get('urls', []) if re.search(r'^https?://(?:[^/]+\.)?cispa\.(?:de|saarland)(?:/|$)', u)]
            if notes or school_links:
                original_ev['quote'] = (notes + school_links)[0]
                evidence = [original_ev, row['canonical_basis']]
                kind = 'exact_name_school_qualified_original_dblp_profile'
        if evidence:
            choices.append(dict(pid=pid, kind=kind, evidence=evidence))
    if len(choices) != 1:
        pending.append(dict(pi=name, reason='no unique source-qualified binding', choices=choices))
        continue
    choice = choices[0]
    person = persons[choice['pid']]
    bindings[name] = dict(dblp=[choice['pid']], orcid=person.get('orcid', []),
                          reviewed_by='codex-cispa-1214', reviewed_on='2026-12-14',
                          dblp_identity_review=dict(decision=choice['kind'], evidence=choice['evidence'],
                                                    why='Original named source or school-qualified DBLP profile supplies an exact identifier bridge; no appointment or school-paper claim is inferred.'))
    if name == 'Cristina Garbacea':
        bindings[name]['aliases'] = ['Georgeta-Cristina Gârbacea']
(out / 'identity-bindings-worker-candidate.json').write_text(json.dumps(bindings, ensure_ascii=False, indent=2) + '\n')
(out / 'identity-bindings-pending.json').write_text(json.dumps(pending, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(bound=len(bindings), pending=[p['pi'] for p in pending])), flush=True)
