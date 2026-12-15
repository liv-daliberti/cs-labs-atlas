"""Record the four manually inspected owned-publication identity bridges.

The selected works below are explicit review choices. They prove identity,
not a Brown appointment or the eligibility of any particular paper.
"""
import gzip
import hashlib
import json
import os
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
from lab_websites import capture_body_view
from pihier.common import norm_title

out = Path(os.environ['BROWN_REPORT'])
worktree = Path(os.environ['BROWN_WORKTREE']).resolve()
proposals = json.loads((out / 'owned-identity-proposals.json').read_text())
chosen = {
    'Nora Ayanian': ['conf/icra/PreissHSA17', 'conf/atal/HonigKTDA18'],
    'Randall Balestriero': ['journals/corr/abs-2304-12210', 'journals/corr/abs-2110-09485'],
    'Serena Booth': ['conf/aaai/BoothZ0S21', 'conf/aaai/ZhouBRS22'],
}


def owned_soup(sha):
    for name in ['school-captures.sqlite', 'labpage-audit-captures.sqlite']:
        with sqlite3.connect(P.data(name, 'brown').as_uri() + '?mode=ro', uri=True) as con:
            sql = ('select raw_zlib from live where sha256=? and status=200' if name == 'school-captures.sqlite'
                   else 'select content from captures where sha256=? and status=200')
            row = con.execute(sql, (sha,)).fetchone()
            if row:
                try:
                    raw = zlib.decompress(row[0])
                except zlib.error:
                    raw = row[0]
                assert hashlib.sha256(raw).hexdigest() == sha
                return BeautifulSoup(capture_body_view(raw), 'html.parser')
    raise ValueError('Missing owned source ' + sha)


def quote(soup, title):
    key = norm_title(title)
    texts = [' '.join(node.stripped_strings) for node in soup.find_all(['a', 'h1', 'h2', 'h3', 'h4', 'p', 'li', 'div', 'article'])]
    text = min((text for text in texts if key in norm_title(text)), key=len)
    assert len(text) < 2000, 'Use a more precise literal source quotation'
    return text


decisions = {}
for name, keys in chosen.items():
    proposal = proposals[name]
    bridge = proposal['dblp_bridge']
    source_path = Path(bridge['source_path'])
    assert hashlib.sha256(source_path.read_bytes()).hexdigest() == bridge['source_sha256']
    persons = json.load(gzip.open(source_path, 'rt'))['persons']
    person = persons[bridge['pid']]
    assert not person.get('disambiguation') and name in person['names']
    selected = [next(pub for pub in person['pubs'] if pub['key'] == key) for key in keys]
    assert len({norm_title(pub['title']) for pub in selected}) == 2
    assert all(any(author[0] == name for author in pub['authors']) for pub in selected)
    soup = owned_soup(proposal['source']['sha256'])
    evidence = [dict(proposal['source'], quote=quote(soup, pub['title']), title=pub['title'],
                     dblp_key=pub['key'], dois=pub.get('dois') or []) for pub in selected]
    evidence.append(dict(url=bridge['pid'], sha256=bridge['source_sha256'], quote=name,
                         hash_scope=bridge['hash_scope'], source_path=str(source_path)))
    decisions[name] = dict(dblp=[bridge['pid']], dblp_identity_review=dict(
        decision='accepted_owned_publication_bridge', reviewed_by='codex-brown-stage4-20261214', reviewed_on='2026-12-14',
        evidence=evidence, why='Two distinct works explicitly credited on the retained PI-owned publication page occur under this exact full author name on the non-disambiguation DBLP profile. The publication bridge resolves the name-only hold; it grants no appointment dates.'))

name = 'Karianne Bergen'
proposal = proposals[name]
soup = owned_soup(proposal['source']['sha256'])
selected = [m for m in proposal['matches'] if m['doi'] and m['doi'].lower() in {
    'https://doi.org/10.1029/2023ms003899', 'https://doi.org/10.1029/2024jh000281'}]
assert len(selected) == 2 and all(m['match'] == 'owned DOI link' for m in selected)
records = json.load(gzip.open(out / 'owned-identity-snapshot-records.json.gz', 'rt'))
evidence = []
for match in selected:
    work = records[match['work']]
    assert hashlib.sha256(json.dumps(work, sort_keys=True, ensure_ascii=False).encode()).hexdigest() == match['sha256']
    assert all(a['author']['id'] == proposal['author'] and a['author']['orcid'] == 'https://orcid.org/0000-0003-2474-9115'
               for a in match['authorships'])
    evidence.append(dict(proposal['source'], quote=quote(soup, match['title']), title=match['title'], doi=match['doi']))
    evidence.append(dict(url=match['work'], sha256=match['sha256'], hash_scope=match['hash_scope'],
                         quote=' | '.join(a.get('raw_author_name') or '' for a in match['authorships']), title=match['title']))
decisions[name] = dict(openalex=[proposal['author']], openalex_identity_review=dict(
    decision='accepted_owned_publication_bridge', reviewed_by='codex-brown-stage4-20261214', reviewed_on='2026-12-14',
    primary_evidence=evidence, why='Two exact DOI links on the named PI-owned homepage match retained original snapshot works under one author identifier and consistent full-name/initial bylines. No ORCID is promoted as a separately self-declared person identifier; no appointment dates are inferred.'))

target = P.reviewed_path('identity-bindings-school.json', 'brown', code=worktree)
assert target.resolve().is_relative_to(worktree)
bindings = json.loads(target.read_text())
for name, decision in decisions.items():
    assert name not in bindings or bindings[name] == decision, 'Preserve an existing reviewed identity: ' + name
    bindings[name] = decision
target.write_text(json.dumps(bindings, indent=2, ensure_ascii=False) + '\n')
(out / 'owned-identity-decisions.json').write_text(json.dumps(decisions, indent=2, ensure_ascii=False) + '\n')
print('Recorded owned-publication identity bridges:', ', '.join(decisions), flush=True)
