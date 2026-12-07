"""Integrate source-reviewed Edinburgh identities through existing builder rules.

Run against a private overlay first. No faculty eligibility or periods are edited.
"""
import collections
import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

import atlas_paths as P
import census_overrides as CO
import school_config as S
from cs_related_candidates import school_test
from oa_identity_candidates import name_match
from pihier.common import as_list

KEY = 'edinburgh'
OUT = Path(os.environ['EDINBURGH_REPORT'])
REVIEWER = 'codex-edinburgh-papers-20261206'


def read_json(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')


def jhash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def rows(name):
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def prepare():
    baseline = read_json(OUT / 'receipt.json')['inputs']['pis.json']
    original = Path(baseline['path'])
    assert hashlib.sha256(original.read_bytes()).hexdigest() == baseline['sha256'], 'Original canonical PI package changed during identity review'
    pis = read_json(original)
    aliases = read_json(OUT / 'name-aliases.json')
    assert all(v.get('review_status')=='reviewed_publication_name' for v in aliases.values()), 'Discovery aliases require explicit source review'
    archive = json.load(gzip.open(OUT / 'dblp-persons.json.gz', 'rt'))
    proposals = read_json(OUT / 'identity-proposals.json')
    bindings = read_json(P.data('identity-bindings-school.json', KEY)) if P.data('identity-bindings-school.json', KEY).exists() else {}
    before = CO.section(KEY)
    for p in pis:
        p['names'] = list(dict.fromkeys(p['names'] + aliases.get(p['pi'], {}).get('aliases', [])))
    pages = rows('primary-source-pages.csv')
    homes = collections.defaultdict(set)
    def normalized_url(url):
        return re.sub(r'^https?://(?:www\.|web\.)?', '', url.lower()).rstrip('/')
    for page in pages:
        if page['kind'] in ['official_profile', 'official_linked_homepage', 'linked_publication_list']:
            homes[page['pi']].add(normalized_url(page['url']))
    for p in pis:
        if p['lab'].get('url'):
            homes[p['pi']].add(normalized_url(p['lab']['url']))
    # Extract exact original XML hashes and page ranges in one official-dump pass.
    args = sys.argv[:]
    sys.argv = ['dblp_dump_persons.py', KEY]
    import dblp_dump_persons as D
    sys.argv = args
    from dblp_dump_pages import PAGES
    wanted = {pub['key'] for person in archive['persons'].values() for pub in person['pubs']}
    xml, page_ranges = {}, {}
    cache = OUT / 'integration-dblp-xml.json.gz'
    if cache.exists():
        data = json.load(gzip.open(cache, 'rt'))
        xml, page_ranges = data['profiles'], data['pages']
    else:
        for typ, key, body in D.records():
            pid = 'https://dblp.org/pid/' + key.split('/', 1)[1] if key.startswith('homepages/') else ''
            if typ == 'www' and pid in archive['persons']:
                xml[pid] = dict(sha256=hashlib.sha256(body.encode()).hexdigest(), body=body)
            if key in wanted:
                match = PAGES.search(body)
                if match:
                    import html
                    page_ranges[key] = html.unescape(match.group(1)).strip()
        with gzip.open(cache, 'wt') as f:
            json.dump(dict(profiles=xml, pages=page_ranges), f)
    print('DBLP original XML and page metadata', len(xml), len(page_ranges), flush=True)
    shutil.copy2(OUT / 'dblp-persons.json.gz', P.data_w('dblp-dump-persons-school.json.gz', KEY))
    with gzip.open(P.data_w('dblp-dump-pages-school.json.gz', KEY), 'wt') as f:
        json.dump(dict(dump=P.DBLP_DUMP_XML.name, pages=page_ranges), f)
    chosen, candidate_profiles = {}, {}
    aff = S.aff_rx(KEY)
    def school_profile(person):
        return any(aff.search(note) for note in person['affiliations']) or any(
            re.match(r'^https?://(?:[^/]+\.)?ed\.ac\.uk(?:/|$)', url, re.I) for url in person['urls'])
    for p in pis:
        cs = [(pid, person) for pid, person in archive['persons'].items() if not person.get('disambiguation') and any(
            name_match(n, re.sub(r'\s+\d{4}$', '', s), strict=True) for n in p['names'] for s in person['names'])]
        candidate_profiles[p['pi']] = cs
        current = [(pid, person) for pid, person in cs if pid in p['dblp']]
        hp = [(pid, person) for pid, person in cs if any(normalized_url(u) in homes[p['pi']] for u in person['urls'])]
        school = [(pid, person) for pid, person in cs if school_profile(person)]
        if current:
            chosen[p['pi']] = (current[0][0], 'existing_identifier')
        elif len(hp) == 1:
            chosen[p['pi']] = (hp[0][0], 'homepage_url')
        elif len(school) == 1:
            chosen[p['pi']] = (school[0][0], 'school_affiliation')
    for _ in range(3):
        decided_names = {name for pid, _ in chosen.values() for name in archive['persons'][pid]['names']}
        changed = False
        for p in pis:
            if p['pi'] in chosen:
                continue
            cs = candidate_profiles[p['pi']]
            counts = {pid: sum(any(a[0] in decided_names for a in pub['authors']) for pub in person['pubs']
                               if pub.get('year') and 2016 <= pub['year'] <= 2026) for pid, person in cs}
            ranked = sorted(counts, key=counts.get, reverse=True)
            if len(ranked) == 1 and counts[ranked[0]] >= 3:
                chosen[p['pi']] = (ranked[0], 'unique_name_with_school_coauthors')
                changed = True
            elif ranked and counts[ranked[0]] >= 5 and all(counts[c] == 0 for c in ranked[1:]):
                chosen[p['pi']] = (ranked[0], 'school_coauthors')
                changed = True
        if not changed:
            break
    # Reviewed against each PI's department, source profile and publication field.
    # Older last-publication years do not prove a namesake or a faculty period.
    decisions = read_json(OUT / 'review-decisions.json')
    for name, pid in decisions.get('dblp_accepted', {}).items():
        assert any(q==pid for q,_ in candidate_profiles[name]), (name,pid)
        assert decisions.get('dblp_review_evidence',{}).get(name), name
        chosen[name]=(pid,'owned_publication_list_review')
    manual = decisions.get('accepted', {})
    mixed_names = set(decisions.get('mixed', {}))
    held_names = set(decisions.get('held', []))
    assert decisions.get('auto_review_completed'), 'Review every automatic author proposal before integration'
    accepted = {n: v['openalex'] for n, v in proposals['auto'].items() if n not in mixed_names | held_names}
    accepted.update({n: ['https://openalex.org/' + a if not a.startswith('https://') else a for a in ids] for n, ids in manual.items()})
    want = {a for ids in accepted.values() for a in ids}
    at_school = school_test(KEY)
    evidence = {}
    with gzip.open(OUT / 'openalex-source-works.jsonl.gz', 'rt') as stream:
        for line in stream:
            work = json.loads(line)
            for a in work.get('authorships', []):
                aid = (a.get('author') or {}).get('id')
                if aid in want and aid not in evidence and at_school(a):
                    raw_aff = next(iter(a.get('raw_affiliation_strings') or []), '')
                    evidence[aid] = dict(url=work['id'].replace('https://openalex.org/', 'https://api.openalex.org/works/'),
                                         sha256=jhash(work), quote=(a.get('raw_author_name') or '')+' | '+raw_aff,
                                         observed=work.get('publication_date'), source='retained Edinburgh OpenAlex snapshot record; identity and field reviewed')
    review = []
    # Exact owned-bibliography DOI bylines establish publication identity even
    # when the cited older paper was written before the Edinburgh appointment.
    for name, proofs in decisions.get('openalex_primary_evidence',{}).items():
        originals=json.load(gzip.open(OUT/'adriana-identity-doi-originals.json.gz','rt'))
        original_by_id={w['id']:w for w in originals['results']}
        for proof in proofs:
            w=original_by_id[proof['work']]
            from pihier.common import work_sha
            assert work_sha(w)==proof['sha256']
            assert any((a.get('author') or {}).get('id')==proof['author_id'] and a.get('raw_author_name')==proof['raw_name'] for a in w.get('authorships',[]))
            evidence.setdefault(proof['author_id'],dict(url=proof['work'].replace('https://openalex.org/','https://api.openalex.org/works/'),
                sha256=proof['sha256'],quote=proof['raw_name']+' | '+proof['doi'],primary_bibliography=proof['primary_bibliography'],
                source='exact owned publication DOI and original author byline; identity only, no Edinburgh appointment inference'))
    for p in pis:
        name = p['pi']
        old = before.get(name, {})
        b = bindings.setdefault(name, {})
        b['reviewed_by'], b['reviewed_on'] = REVIEWER, '2026-12-06'
        b['why'] = 'Publication identity review only; no faculty eligibility or appointment dates inferred. Per-record school and date checks remain in the native builder.'
        if name in aliases:
            b['aliases'] = list(dict.fromkeys(list(old.get('aliases') or []) + aliases[name]['aliases']))
            b['publication_name_alias_source'] = aliases[name]
        if name in chosen:
            pid, basis = chosen[name]
            person = archive['persons'][pid]
            x = xml[pid]
            url_match = next((u for u in person['urls'] if normalized_url(u) in homes[name]), None)
            note = next((n for n in person['affiliations'] if aff.search(n)), None)
            quote = '<url>'+url_match+'</url>' if basis == 'homepage_url' and url_match else note or person['names'][0]
            ev = dict(url=pid, dump=P.DBLP_DUMP_XML.name, sha256=x['sha256'], quote=quote, basis=basis)
            b['dblp'] = list(dict.fromkeys(as_list(old.get('dblp')) + p['dblp'] + [pid]))
            policy = old.get('dblp_orcid_review')
            inherited = [o for o in person.get('orcid', []) if policy is None or o in policy.get('allowed', [])]
            b['orcid'] = list(dict.fromkeys(as_list(old.get('orcid')) + p['orcid'] + inherited))
            b['dblp_evidence'] = ev
            if name in decisions.get('dblp_review_evidence',{}):
                b['dblp_primary_evidence']=decisions['dblp_review_evidence'][name]
            b['why_dblp'] = f'Reviewed original official DBLP XML: {basis}; exact source profile and coauthor rules retained.'
        ids = [a for a in accepted.get(name, []) if a in evidence]
        if ids:
            b['openalex'] = list(dict.fromkeys(as_list(old.get('openalex')) + p['reviewedOpenAlex'] + ids))
            b['openalex_evidence'] = list({(e['url'], e['sha256']): e for e in list(old.get('openalex_evidence') or []) + [evidence[a] for a in ids]}.values())
            b['why_openalex'] = ('Reviewed PI field, full byline names, school authorship and ORCID/bibliographic context. ' +
                                  proposals['auto'].get(name, {}).get('why', 'Manually resolved candidate; previous publication year is not an appointment inference.'))
            if name in decisions.get('openalex_primary_evidence',{}):
                b['why_openalex']='Exact publication DOI links on the owned personal bibliography and original matching full bylines establish identity. Older outside-school papers establish no Edinburgh affiliation or faculty dates; each native paper still requires both.'
        if name in mixed_names:
            b['mixed_openalex'] = list(dict.fromkeys(list(old.get('mixed_openalex') or []) + decisions['mixed'][name]))
            b['why_mixed_openalex'] = 'Conflicting provider and raw-source ORCIDs; hold global cluster anchoring. Per-work evidence is required.'
            b['mixed_openalex_review'] = decisions.get('mixed_review_evidence', {}).get(name, {})
        if name in decisions.get('rejected', {}):
            b['not_openalex'] = list(dict.fromkeys(a if a.startswith('https://') else 'https://openalex.org/'+a for a in list(old.get('not_openalex') or []) + decisions['rejected'][name]))
            b['why_not_openalex'] = 'Reviewed full byline or source-owned identifier contradicts this candidate.'
        if name in decisions.get('orcid_accepted',{}):
            assert decisions.get('orcid_review_evidence',{}).get(name),name
            b['orcid']=list(dict.fromkeys(as_list(b.get('orcid'))+decisions['orcid_accepted'][name]))
            b['orcid_primary_evidence']=decisions['orcid_review_evidence'][name]
        if not ids and name not in chosen and not p['reviewedOpenAlex'] and not p['dblp'] and not b.get('orcid') and not b.get('not_openalex') and not b.get('mixed_openalex'):
            bindings.pop(name, None)
        review.append(dict(pi=name, dblp=chosen.get(name), openalex_added=ids,
                           status='source_supported_identity' if ids or name in chosen or b.get('orcid') else 'identity_unresolved',
                           mixed_cluster=bool(b.get('mixed_openalex')), appointment='unchanged; builder must check each paper'))
    dst=P.data('identity-bindings-school.json', KEY)
    private=Path(os.environ['EDINBURGH_PRIVATE_ROOT'])
    assert dst.is_relative_to(private) and dst.parent.resolve().is_relative_to(private)
    if dst.is_symlink():dst.unlink()
    save(P.data_w('identity-bindings-school.json', KEY), bindings)
    save(OUT / 'identity-integration-review.json', review)
    print(json.dumps(dict(dblp_bound=len(chosen), openalex_bound=sum(bool(r['openalex_added']) for r in review),
                          unresolved=[r['pi'] for r in review if r['status']=='identity_unresolved'])), flush=True)


if __name__ == '__main__':
    prepare()
