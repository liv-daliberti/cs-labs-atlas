"""Prepare identities from original named sources; retain every unresolved case.

This is a worker candidate. Independent review must precede native adoption.
Retrieval aliases and unique names alone never bind a profile.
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
from person_fetch import names_person
from pihier.common import norm_title

out = Path(os.environ['MBZUAI_REPORT'])
inventory = Path(os.environ.get('MBZUAI_INVENTORY_ROOT') or out)
packet = out.parent.parent / 'mbzuai-identity-independent-20261214/local109-identity-sourcefacts.json'
assert hashlib.sha256(packet.read_bytes()).hexdigest() == '228d3557a4c085e32247d96313d1f44c7e86598e547b50aa684c2fbfd3391aff'
facts = json.loads(packet.read_text())
aliases = json.loads((out / 'name-aliases.json').read_text())
persons = json.load(gzip.open(inventory / 'dblp-persons.json.gz', 'rt'))['persons']
originals = json.load(gzip.open(inventory / 'integration-dblp-xml.json.gz', 'rt'))['profiles']
bindings, pending, decisions = {}, [], []


def link_key(url):
    parsed = urlsplit(url or '')
    if parsed.scheme not in {'http', 'https'}:
        return None
    return parsed.netloc.lower() + parsed.path.rstrip('/') + ('?' + parsed.query if parsed.query else '')


def pid_link(url):
    parsed = urlsplit(url or '')
    if parsed.netloc not in {'dblp.org', 'www.dblp.org', 'dblp.uni-trier.de'} or '/pid/' not in parsed.path:
        return None
    return 'https://dblp.org/pid/' + parsed.path.split('/pid/')[1].removesuffix('.html')


for row in facts['rows']:
    name = row['pi']
    forms = list(dict.fromkeys(row['canonical_names'] + [name] + aliases.get(name, {}).get('aliases', [])))
    sources = []
    for source in row['retained_person_sources']:
        body = Path(source['raw_file']).read_bytes()
        assert hashlib.sha256(body).hexdigest() == source['sha256']
        soup = BeautifulSoup(body, 'html.parser')
        named = any(names_person(body, form, forms)[0] for form in forms)
        links = [a.get('href') for a in soup.select('a[href]') if a.get('href')]
        sources.append(dict(source=source, body=body, soup=soup, named=named, links=links,
                            title_view=norm_title(soup.get_text(' ', strip=True))))
    official = [s for s in sources if s['named'] and urlsplit(s['source']['url']).hostname in {'mbzuai.ac.ae', 'www.mbzuai.ac.ae'}
                and '/faculty/' in urlsplit(s['source']['url']).path]
    official_links = {link_key(u) for s in official for u in s['links'] if link_key(u)}
    own = [s for s in sources if s['named'] and (s in official or link_key(s['source']['url']) in official_links
           or 'mbzuai' in s['soup'].get_text(' ', strip=True).lower())]
    profiles, per_work_leads = [], []
    for pid, person in persons.items():
        if person.get('disambiguation') or not any(name_match(form, re.sub(r'\s+\d{4}$', '', n), strict=True) for form in forms for n in person['names']):
            continue
        original = originals[pid]
        assert hashlib.sha256(original['body'].encode()).hexdigest() == original['sha256']
        evidence, basis, title_matches = [], None, []
        for source in own:
            direct = next((u for u in source['links'] if pid_link(u) == pid), None)
            same_home = next((u for u in person.get('urls', []) if link_key(u) == link_key(source['source']['url'])), None)
            owned_orcid = next((u for u in source['links'] if urlsplit(u).hostname in {'orcid.org', 'www.orcid.org'}
                                and urlsplit(u).path.strip('/') in person.get('orcid', [])), None)
            if direct or same_home or owned_orcid:
                basis = ('literal_named_owned_dblp_link' if direct else 'exact_owned_homepage_on_original_dblp_profile'
                         if same_home else 'literal_owned_orcid_matches_exact_dblp_original')
                evidence.append(dict(url=source['source']['url'], sha256=source['source']['sha256'],
                                     quote=direct or owned_orcid or source['source']['url'], quote_kind='literal_href' if direct or owned_orcid else 'observed_original_source_url',
                                     source_heading_inventory=source['source']['heading_quotes'], linked_url=direct or owned_orcid or same_home,
                                     matched_dblp_url=same_home,
                                     normalization_policy='HTTP/HTTPS carrier and terminal slash only; host, path and query otherwise unchanged.'))
        for source in official:
            match = next((u for u in person.get('urls', []) if link_key(u) in {link_key(x) for x in source['links'] if link_key(x)}), None)
            if match:
                basis = basis or 'exact_named_official_homepage_bridge_to_dblp_original'
                actual_href = next(u for u in source['links'] if link_key(u) == link_key(match))
                evidence.append(dict(url=source['source']['url'], sha256=source['source']['sha256'], quote=actual_href,
                                     quote_kind='literal_href', matched_dblp_url=match,
                                     normalization_policy='HTTP/HTTPS carrier and terminal slash only; host, path and query otherwise unchanged.',
                                     source_heading_inventory=source['source']['heading_quotes']))
        if not evidence:
            for pub in person['pubs']:
                title = norm_title(pub['title'])
                if len(title) < 30 or pub.get('year') is None or not 2016 <= pub['year'] <= 2026:
                    continue
                source = next((s for s in own if title in s['title_view']), None)
                if source and title not in {p['normalized_title'] for p in title_matches}:
                    title_matches.append(dict(title=pub['title'], normalized_title=title,
                                              url=source['source']['url'], sha256=source['source']['sha256']))
            if title_matches:
                per_work_leads.append(dict(pid=pid, matches=title_matches, scope='Owned work leads only; no global author-profile binding.'))
            if len(title_matches) >= 2 and (person.get('urls') or person.get('affiliations')):
                basis = 'multiple_distinct_owned_publication_titles'
                evidence.extend(dict(url=p['url'], sha256=p['sha256'], quote=p['title'],
                                     quote_kind='normalized_title_concordance_not_verbatim') for p in title_matches[:4])
        if not evidence:
            qualified = [u for u in person.get('urls', []) if urlsplit(u).hostname in {'mbzuai.ac.ae', 'www.mbzuai.ac.ae'}]
            notes = [a for a in person.get('affiliations', []) if re.search(r'\bMBZUAI\b|Mohamed\s+bin\s+Zayed', a, re.I)]
            if qualified or notes:
                basis = 'full_named_school_qualified_dblp_original'
                evidence.append(dict(url=pid, sha256=original['sha256'], quote_parts=qualified + notes,
                                     quote_kind='literal_dblp_profile_fields'))
        if evidence:
            evidence.append(dict(url=pid, sha256=original['sha256'], name_quote_parts=person['names'],
                                 affiliation_quote_parts=person.get('affiliations', []), quote_kind='literal_dblp_profile_fields'))
            profiles.append(dict(pid=pid, basis=basis, evidence=evidence, distinct_owned_title_matches=len(title_matches)))
    decisions.append(dict(pi=name, positive_profiles=profiles, per_work_leads=per_work_leads, named_owned_sources=len(own)))
    if len(profiles) != 1:
        pending.append(dict(pi=name, reason='no_source_binding' if not profiles else 'multiple_source_positive_profiles',
                            profiles=[p['pid'] for p in profiles], named_owned_sources=len(own)))
        continue
    chosen = profiles[0]
    person = persons[chosen['pid']]
    # Multiple ORCIDs stay held until individually owner/author scoped.
    owned_orcid_evidence = {}
    for source in own:
        for href in source['links']:
            value = urlsplit(href).path.strip('/')
            if urlsplit(href).hostname in {'orcid.org', 'www.orcid.org'} and value in person.get('orcid', []):
                owned_orcid_evidence[value] = dict(orcid=value, url=source['source']['url'], sha256=source['source']['sha256'], quote=href)
    orcids = person.get('orcid', []) if len(person.get('orcid', [])) == 1 else sorted(owned_orcid_evidence)
    bindings[name] = dict(dblp=[chosen['pid']], orcid=orcids, aliases=aliases.get(name, {}).get('aliases', []),
                          reviewed_by='codex-mbzuai-1214', reviewed_on='2026-12-14',
                          dblp_orcid_review=dict(allowed=orcids,
                                                 why='Inherit only individually reviewed identifiers from this exact selected-person original; multiple auxiliary identifiers remain held.',
                                                 evidence=[owned_orcid_evidence.get(o) or dict(orcid=o, url=chosen['pid'], sha256=originals[chosen['pid']]['sha256'], quote=o) for o in orcids]),
                          dblp_identity_review=dict(decision=chosen['basis'], evidence=chosen['evidence'],
                                                    held_auxiliary_orcids=person.get('orcid', []) if not orcids else [],
                                                    why='Named original identifiers, exact owned URL bridges, school-qualified originals or distinct credited titles establish global identity. MBZUAI affiliation and dates require separate evidence.'))
assert len(bindings) + len(pending) == 109
prefix = os.environ.get('MBZUAI_BINDING_PREFIX', 'identity-bindings-worker-candidate')
(out / (prefix + '.json')).write_text(json.dumps(bindings, ensure_ascii=False, indent=2) + '\n')
(out / (prefix + '-source-decisions.json')).write_text(json.dumps(dict(decisions=decisions, pending=pending), ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(bound=len(bindings), pending=pending), ensure_ascii=False))
