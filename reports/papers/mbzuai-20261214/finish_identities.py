"""Serialize all 109 identities from sealed source facts, never name-only leads."""
import collections
import gzip
import hashlib
import html
import json
import os
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup
from pihier.common import norm_title

out = Path(os.environ['MBZUAI_REPORT'])
source_root = out.parent.parent / 'mbzuai-identity-independent-20261214'
inventory = out / 'supplemental-inventory'
persons = json.load(gzip.open(inventory / 'dblp-persons.json.gz', 'rt'))['persons']
xml = json.load(gzip.open(inventory / 'integration-dblp-xml.json.gz', 'rt'))['profiles']
base_path = out / 'identity-supplement-source-candidate.json'
assert hashlib.sha256(base_path.read_bytes()).hexdigest() == '56980db5ee0cb27bc3551d7e8b3b8e4eb1b82aa0136a682e7b5e237ba8293332'
bindings = json.loads(base_path.read_text())
baseline = json.loads((out / 'identity-first-source-candidate.json').read_text())
local_sources = {r['pi']: r for r in json.loads((source_root / 'local109-identity-sourcefacts.json').read_text())['rows']}
assert len(bindings) == 70 and len(baseline) == 69
master_path = source_root / 'pending40-sourcefacts-master-index.json'
assert hashlib.sha256(master_path.read_bytes()).hexdigest() == 'fcb9c3e72a0f6c53b9a6563d9556851833176f997d84f289e5c618f596077c23'
master = json.loads(master_path.read_text())
for row in master['rows']:
    for receipt in row['source_fact_receipts']:
        assert hashlib.sha256(Path(receipt['file']).read_bytes()).hexdigest() == receipt['sha256']

file_index = collections.defaultdict(list)
roots = [source_root, out.parent.parent / 'mbzuai-independent-dates-20261214', out.parent.parent / 'mbzuai-independent-20261214']
for filename in subprocess.check_output(['rg', '--files', '--hidden', '--no-ignore', *map(str, roots)], text=True).splitlines():
    path = Path(filename)
    match = re.match(r'^([0-9a-f]{64})\.', path.name)
    if match:
        file_index[match[1]].append(path)


def read_packet(name):
    return json.loads((source_root / name).read_text())


def original_text(sha):
    for path in file_index[sha]:
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            continue
        text = subprocess.check_output(['pdftotext', '-layout', str(path), '-'], text=True) if raw.startswith(b'%PDF') else BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
        return raw, ' '.join(text.split())
    raise AssertionError(('missing original', sha))


def primary_evidence(obj, name, forms):
    result = []
    if isinstance(obj, dict):
        url = obj.get('url') or obj.get('primary_url')
        sha = obj.get('sha256')
        if isinstance(url, str) and re.fullmatch(r'[0-9a-f]{64}', str(sha)) and file_index.get(sha):
            _, text = original_text(sha)
            quote = next((form for form in [name] + forms if form and form in text), None)
            if quote:
                result.append(dict(url=url, sha256=sha, quote=quote, quote_kind='literal_visible_name'))
        for value in obj.values():
            result.extend(primary_evidence(value, name, forms))
    elif isinstance(obj, list):
        for value in obj:
            result.extend(primary_evidence(value, name, forms))
    unique = {}
    for evidence in result:
        unique[(evidence['url'], evidence['sha256'], evidence['quote'])] = evidence
    return list(unique.values())


def add_global(name, pids, source_fact, route, receipt):
    assert name not in bindings, name
    evidence = []
    for pid in pids:
        assert pid in persons and not persons[pid]['disambiguation']
        original = xml[pid]
        assert hashlib.sha256(original['body'].encode()).hexdigest() == original['sha256']
        evidence.append(dict(url=pid, sha256=original['sha256'], quote=persons[pid]['names'][0],
                             quote_kind='literal_person_xml_name', source_names=persons[pid]['names']))
    forms = [re.sub(r'\s+\d{4}$', '', n) for pid in pids for n in persons[pid]['names']]
    evidence += primary_evidence(source_fact, name, forms)
    evidence += primary_evidence(local_sources[name]['retained_person_sources'], name, forms)
    candidates = sorted({o for pid in pids for o in persons[pid].get('orcid', [])})
    allowed = candidates if len(candidates) == 1 else []
    policy_evidence = []
    for orcid in allowed:
        pid = next(pid for pid in pids if orcid in persons[pid].get('orcid', []))
        assert orcid in xml[pid]['body']
        policy_evidence.append(dict(orcid=orcid, url=pid, sha256=xml[pid]['sha256'], quote=orcid))
    bindings[name] = dict(dblp=pids, orcid=allowed, aliases=forms,
                          reviewed_by='codex-mbzuai-1214', reviewed_on='2026-12-14',
                          dblp_orcid_review=dict(allowed=allowed, evidence=policy_evidence,
                                                 why='Exact selected-person original only; multiple auxiliary identifiers remain held unless separately owner-scoped.'),
                          dblp_identity_review=dict(decision=route, evidence=evidence,
                                                    source_fact_receipt=dict(file=receipt, sha256=hashlib.sha256((source_root / receipt).read_bytes()).hexdigest()),
                                                    held_auxiliary_orcids=[o for o in candidates if o not in allowed],
                                                    why='Original named sources and independently inspected complete profile scope establish global identity; paper genre, dates, versions and school attribution remain separate.'))


# Replay the documented exact-coauthor rule, including zero scores for every
# competing candidate. Only the independently reviewed original69 anchor names
# enter this computation; newly accepted candidates do not bootstrap one another.
anchor_names = {n for b in baseline.values() for pid in b['dblp'] for n in persons[pid]['names']}
coauthor_file = 'pending40-exact-coauthor-sourcefacts.json'
for row in read_packet(coauthor_file)['rows']:
    if not row['passes_documented_exact_coauthor_rule']:
        continue
    computed = {}
    for candidate in row['all_candidate_counts']:
        pid = candidate['dblp']
        own_names = set(persons[pid]['names'])
        keys = [pub['key'] for pub in persons[pid]['pubs'] if pub.get('year') and 2016 <= pub['year'] <= 2026
                and any(author[0] in anchor_names and author[0] not in own_names for author in pub['authors'])]
        assert len(keys) == candidate['count'], (row['pi'], pid, len(keys), candidate['count'])
        assert set(keys) == set(candidate['all_publication_keys'])
        computed[pid] = len(keys)
    selected = [pid for pid, count in computed.items() if count >= 5]
    assert len(selected) == 1 and all(count == 0 for pid, count in computed.items() if pid != selected[0])
    add_global(row['pi'], selected, row, 'reviewed_exact_school_coauthors_with_zero_competitors', coauthor_file)
    bindings[row['pi']]['dblp_identity_review']['coauthor_counts'] = computed

for filename in ['pending-contextual-three-sourcefacts.json', 'coherent-three-profile-scope-sourcefacts.json',
                 'single-work-complete-profile-source-reviews.json']:
    for row in read_packet(filename)['rows']:
        if row['pi'] in bindings:
            continue
        add_global(row['pi'], [row['candidate_dblp']], row, 'named_primary_context_and_complete_profile_scope', filename)

cv_file = 'retained-cv-identity-sourcefacts.json'
for name, pids in [('Gus Xia', ['https://dblp.org/pid/217/2241', 'https://dblp.org/pid/349/5421']),
                   ('Alla Mikheenko', ['https://dblp.org/pid/177/8373'])]:
    row = next(r for r in read_packet(cv_file)['rows'] if r['pi'] == name)
    raw, text = original_text(row['sha256'])
    assert raw.startswith(b'%PDF')
    for pid in pids:
        concordance = next(c for c in row['candidate_publication_concordances'] if c['dblp'] == pid)
        assert concordance['distinct_title_matches'] >= 2
        assert all(norm_title(p['title']) in norm_title(text) for p in concordance['examples'])
    add_global(name, pids, row, 'literal_owned_cv_and_distinct_self_credited_works', cv_file)

arnak_file = 'arnak-primary-project-identity-sourcefacts.json'
arnak = read_packet(arnak_file)
add_global('Arnak Dalalyan', [arnak['candidate_original']['dblp']], arnak,
           'named_primary_investigator_and_distinct_self_credited_primary_project_works', arnak_file)

split_file = 'split-two-complete-profile-sourcefacts.json'
for row in read_packet(split_file)['rows']:
    pids = ([r['dblp'] for r in row['selected_profile_sourcefacts']] if row['pi'] == 'Ian Reid'
            else [row['main_profile']['dblp'], row['secondary_profile']['dblp']])
    add_global(row['pi'], pids, row, 'independently_source_verified_complete_split_profiles', split_file)

orcid_file = 'pending-six-exact-owned-orcid-sourcefacts.json'
retrieval_aliases = json.loads((out / 'name-aliases.json').read_text())
matches = json.loads((inventory / 'dblp-profile-matches.json').read_text())
for row in read_packet(orcid_file)['rows']:
    name, orcid = row['pi'], row['orcid']
    assert name not in bindings and row['orcid_checksum_valid']
    raw, text = original_text(row['sha256'])
    assert row['literal_identifier_href'].encode() in raw or html.escape(row['literal_identifier_href']).encode() in raw
    assert row['literal_h1_owner'] in text and row['all_orcid_ids_on_source_page'] == [orcid]
    evidence = dict(orcid=orcid, url=row['primary_url'], sha256=row['sha256'], quote=row['literal_identifier_href'])
    bindings[name] = dict(dblp=[], orcid=[orcid], aliases=retrieval_aliases.get(name, {}).get('aliases', []),
                          dblp_drop=matches[name]['candidate_profiles'],
                          reviewed_by='codex-mbzuai-1214', reviewed_on='2026-12-14',
                          dblp_orcid_review=dict(allowed=[orcid], evidence=[evidence], why='Exact individually named official profile identifier; no unresolved global DBLP expansion.'),
                          dblp_identity_review=dict(decision='exact_named_official_orcid_only', evidence=[evidence],
                                                    source_fact_receipt=dict(file=orcid_file, sha256=hashlib.sha256((source_root / orcid_file).read_bytes()).hexdigest()),
                                                    why='The primary individual profile has exactly one owner-scoped ORCID. Unreviewed DBLP containers are held from global expansion, not declared different people.'))

lists = {}
mixed_file = 'mixed-profile-class-sourcefacts-v3.json'
for row in read_packet(mixed_file)['rows']:
    name, pid = row['pi'], row['unsafe_global_container']
    if name not in bindings:
        assert name in {'Yuanzhi Li', 'Zhiqiang Xu'}
        credits = []
        for lead in row['genuine_owned_matching_work_leads']:
            work = lead['record']
            assert hashlib.sha256(json.dumps(work, sort_keys=True, ensure_ascii=False).encode()).hexdigest() == lead['structured_record_sha256']
            source = lead['owned_normalized_title_source_evidence'][0]
            _, text = original_text(source['sha256'])
            assert norm_title(work['title']) in norm_title(text)
            words = re.findall(r'\w+', work['title'], re.UNICODE)
            pattern = r'[\W_]+'.join(re.escape(w) for w in words)
            found = re.search(pattern, text, re.I)
            assert found, (name, work['title'], 'literal citation excerpt')
            excerpt = text[max(0, found.start() - 100):found.end() + 180]
            credit = dict(title=work['title'], year=work['year'], doi=next(iter(work.get('dois', [])), ''),
                          url=source['url'], sha256=source['sha256'], quote=excerpt,
                          quote_kind='literal_visible_citation_excerpt', paper_url='https://dblp.org/rec/' + work['key'],
                          metadata_source=dict(dump='official frozen DBLP dump', key=work['key'], structured_record_sha256=lead['structured_record_sha256']))
            if name in excerpt:
                credit['credited_name'] = name
            credits.append(credit)
        assert credits
        lists[name] = credits
        bindings[name] = dict(dblp=[], orcid=[], reviewed_by='codex-mbzuai-1214', reviewed_on='2026-12-14',
                              dblp_orcid_review=dict(allowed=[], evidence=[], why='No unresolved global-container identifiers inherited.'),
                              source_owned_publication_review=dict(decision='owned_per_work_only', reviewed_by='codex-mbzuai-1214', reviewed_on='2026-12-14',
                                                                   why='Positive self-credited source works remain attributable individually; the mixed global container is not expanded.',
                                                                   evidence=[dict(url=c['url'], sha256=c['sha256'], quote=c['quote']) for c in credits[:2]]),
                              dblp_identity_review=dict(decision='owned_per_work_only', evidence=[dict(url=c['url'], sha256=c['sha256'], quote=c['quote']) for c in credits[:2]],
                                                        source_fact_receipt=dict(file=mixed_file, sha256=hashlib.sha256((source_root / mixed_file).read_bytes()).hexdigest())))
    assert pid not in bindings[name]['dblp']
    bindings[name]['dblp_drop'] = sorted(set(bindings[name].get('dblp_drop', []) + [pid]))
    bindings[name]['dblp_identity_review'].setdefault('global_scope_holds', []).append(dict(pid=pid, why=row['scope_reason'], source_fact_receipt=mixed_file))

tim = read_packet('timothy-tim-owned-alias-sourcefacts.json')
bindings['Timothy Baldwin']['aliases'] = sorted(set(bindings['Timothy Baldwin'].get('aliases', []) + tim['reviewed_aliases']))
bindings['Timothy Baldwin']['dblp_identity_review']['evidence'] += primary_evidence(tim, 'Timothy Baldwin', tim['reviewed_aliases'])

assert len(bindings) == 109 and len(lists) == 2
assert all(set(bindings[n]['dblp']) == set(b['dblp']) for n, b in json.loads(base_path.read_text()).items())
assert all(not b.get('no_identity') and not b.get('no_papers') for b in bindings.values())
for name, binding in bindings.items():
    assert not (set(binding.get('dblp_drop', [])) & set(binding['dblp'])), name
    for policy in [binding['dblp_orcid_review']]:
        assert set(policy['allowed']) == {e['orcid'] for e in policy['evidence']}
for filename, document in [('identity-bindings-worker-candidate.json', bindings), ('pi-publication-lists-worker-candidate.json', lists)]:
    (out / filename).write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(people=len(bindings), global_dblp_pis=sum(bool(b['dblp']) for b in bindings.values()),
                      dblp_profiles=sum(len(b['dblp']) for b in bindings.values()), orcid_pis=sum(bool(b['orcid']) for b in bindings.values()),
                      orcids=len({o for b in bindings.values() for o in b['orcid']}), per_work_only=list(lists))))
