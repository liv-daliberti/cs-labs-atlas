"""Author remaining exact source-qualified identities; never name-only decisions."""
import gzip
import hashlib
import json
import os
import subprocess
from pathlib import Path
from bs4 import BeautifulSoup
from pihier.common import norm_title

out = Path(os.environ['CISPA_REPORT'])
packet = out.parent.parent / 'cispa-identity-independent-20261214/pending28-identity-sourcefacts.json'
assert hashlib.sha256(packet.read_bytes()).hexdigest() == '319c67a11c303b13b7bfae9db67570b6ff9f1756f38531028b0b90bbdeda92ec'
facts = json.loads(packet.read_text())
persons = json.load(gzip.open(out / 'dblp-persons.json.gz', 'rt'))['persons']
xml = json.load(gzip.open(out / 'integration-dblp-xml.json.gz', 'rt'))['profiles']
path = out / 'identity-bindings-worker-candidate.json'
bindings = json.loads(path.read_text())
assert len(bindings) == 53
for row in facts['rows']:
    name = row['pi']
    sources, views = {}, {}
    for s in row['primary_sources']:
        raw = Path(s['raw_file']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == s['sha256']
        sources[s['sha256']] = s
        view = subprocess.check_output(['pdftotext', '-layout', s['raw_file'], '-'], text=True) if raw.startswith(b'%PDF') else BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
        views[s['sha256']] = norm_title(view)
    accepted, evidence, rejected = [], [], []
    for c in row['candidate_source_concordances']:
        pid = c['dblp']
        original = xml[pid]
        assert hashlib.sha256(original['body'].encode()).hexdigest() == c['original_xml_sha256'] == original['sha256']
        direct, owned_orcid, examples = c['literal_owned_direct_pid_links'], c['exact_owned_orcid_matches'], c['matching_publication_examples']
        thesis_alias = name == 'Cristina Garbacea' and pid.endswith('/396/3503')
        if not (direct or owned_orcid or c['distinct_matching_title_count'] >= 2 or thesis_alias):
            rejected.append(pid)
            continue
        assert thesis_alias or not examples or len({norm_title(p['title']) for p in examples}) >= 2 or direct or owned_orcid
        for pub in examples[:4]:
            for ev in pub['primary_title_evidence']:
                assert ev['sha256'] in sources
                assert norm_title(pub['title']) in views[ev['sha256']], (name, pub['title'], 'original title replay')
                evidence.append(dict(url=ev['url'], sha256=ev['sha256'], quote=pub['title'], publication_dois=pub.get('dois', []), source_kind=ev['byline_source']))
        if direct or owned_orcid:
            evidence.extend(dict(url=s['url'], sha256=s['sha256'], quote=(s.get('visible_quote') or '')[:160], direct_dblp_links=direct, exact_owned_orcid_matches=owned_orcid)
                            for s in row['primary_sources'] if s.get('identity_links') or s.get('identifier_links'))
        evidence.append(dict(url=pid, sha256=original['sha256'], name_quote_parts=c['literal_dblp_names'], affiliation_quote_parts=c['literal_dblp_affiliations']))
        accepted.append(pid)
    assert accepted and (len(accepted) == 1 or name == 'Cristina Garbacea'), (name, accepted)
    bindings[name] = dict(dblp=accepted, orcid=sorted({o for pid in accepted for o in persons[pid]['orcid']}), reviewed_by='codex-cispa-1214', reviewed_on='2026-12-14',
                          dblp_identity_review=dict(decision='exact_named_owned_identifiers_or_distinct_owned_publications', evidence=evidence, rejected_candidate_profiles=rejected,
                                                    why='Named primary identifiers or multiple distinct credited works agree with exact DBLP originals. Global identity only; CISPA dates/affiliation remain separate.', source_review_notes=row['manual_source_notes']))
bindings['Cristina Garbacea']['aliases'] = ['Cristina Gârbacea', 'Georgeta-Cristina Gârbacea']
bindings['Abdullah Giray Yağlıkçı']['aliases'] = ['Giray Yağlıkçı', 'A. Giray Yağlıkçı', 'Abdullah Giray Yaglikçi']
assert len(bindings) == 81
path.write_text(json.dumps(bindings, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(bound=len(bindings), worker_candidate_sha256=hashlib.sha256(path.read_bytes()).hexdigest())), flush=True)
