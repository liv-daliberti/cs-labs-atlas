"""Recover the 2016-2026 bibliography for every currently listed MBZUAI PI.

Run with the repository tools on PYTHONPATH; outputs remain in this report directory.
This inventory deliberately retains unresolved identities and appointment years as
candidates. It never changes canonical evidence, packages, catalogs or gates.
"""
import collections
import csv
import gzip
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import atlas_paths as P
from cs_related_candidates import school_test, works
from oa_identity_candidates import name_match, propose, toks
from pihier.common import NOT_PAPERS, norm_title, ndoi
from pihier.papers import not_a_paper

SCHOOL = 'mbzuai'
import os
OUT = Path(os.environ['MBZUAI_REPORT'])
ALIASES = json.loads((OUT / 'name-aliases.json').read_text()) if (OUT / 'name-aliases.json').exists() else {}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(4 << 20), b''):
            h.update(block)
    return h.hexdigest()


def jhash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def dump_json(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def write_csv(name, rows, fields):
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for row in rows:
            w.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v for k, v in row.items() if k in fields})


def read_native():
    pis = json.loads(P.data('pis.json', SCHOOL).read_text())
    with gzip.open(P.data('lab_papers.jsonl.gz', SCHOOL), 'rt') as f:
        native = [json.loads(line) for line in f]
    binding_path = P.data('identity-bindings-school.json', SCHOOL)
    bindings = json.loads(binding_path.read_text()) if binding_path.exists() else {}
    for pi in pis:
        binding = bindings.get(pi['pi'], {})
        pi['orcid'] = list(dict.fromkeys(pi.get('orcid', []) + binding.get('orcid', [])))
        pi['dblp'] = list(dict.fromkeys(pi.get('dblp', []) + binding.get('dblp', [])))
        pi['names'] = list(dict.fromkeys(pi.get('names', []) + ALIASES.get(pi['pi'], {}).get('aliases', [])))
    return pis, native


def collect_dblp():
    # Reuse the official-dump reader and target selection without writing its
    # normal school-local output. Only OUT is changed; inputs stay routed.
    sys.argv = ['dblp_dump_persons.py', SCHOOL]
    import dblp_dump_persons as D
    D.OUT = OUT / 'dblp-persons.json.gz'
    exact_base = D.base
    def first_family_base(name):
        words = exact_base(name).split()
        return ' '.join([words[0], words[-1]]) if len(words) >= 2 else ' '.join(words)
    # Broaden discovery to middle-name variants. This only collects candidate
    # profiles; attribution below still checks full name compatibility and
    # retains identity-review labels.
    D.base = first_family_base
    old_targets = D.source_targets
    def targets(school):
        pids, names = old_targets(school)
        names.update(D.base(n) for v in ALIASES.values() for n in v['aliases'])
        pids.update(pid for v in ALIASES.values() for pid in v.get('pids', []))
        return pids, names
    D.source_targets = targets
    signature = OUT / 'dblp-targets.sha256'
    wanted = jhash(dict(aliases=ALIASES, target_rule='first_given_and_family_v2'))
    if not D.OUT.exists() or not signature.exists() or signature.read_text().strip() != wanted:
        # Retain the exact profile XML and publication page metadata during the
        # same two official-dump passes, avoiding another full-dump replay.
        import html
        from dblp_dump_pages import PAGES
        pids, names = D.source_targets(SCHOOL)
        want = {'homepages/' + pid.split('/pid/', 1)[1] for pid in pids}
        persons, by_name, xml, page_ranges = {}, {}, {}, {}
        for typ, key, body in D.records():
            if typ != 'www' or not key.startswith('homepages/'):
                continue
            ns = [D.text(a) for _, a in D.AUTH.findall(body)]
            hit = [n for n in ns if D.base(n) in names]
            if key not in want and not hit:
                continue
            pid = 'https://dblp.org/pid/' + key.split('/', 1)[1]
            notes = D.NOTE.findall(body); urls = [D.text(u) for u in D.URL.findall(body)]
            persons[pid] = dict(names=ns, urls=urls,
                orcid=sorted({m.group(1) for u in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})', u)] if m}),
                affiliations=[D.text(v) for t, v in notes if t == 'affiliation'],
                disambiguation=any(t == 'disambiguation' for t, _ in notes), pubs=[])
            xml[pid] = dict(sha256=hashlib.sha256(body.encode()).hexdigest(), body=body)
            for n in hit: by_name.setdefault(D.base(n), []).append(pid)
        owner = collections.defaultdict(set)
        for pid, per in persons.items():
            for n in per['names']: owner[n].add(pid)
        print('Official-dump selected profiles', len(persons), flush=True)
        for typ, key, body in D.records():
            if typ in ('www', 'data'): continue
            auths = [(D.text(a), (D.ORC.search(attr) or [None, None])[1]) for attr, a in D.AUTH.findall(body)]
            hit = {pid for a, _ in auths for pid in owner.get(a, ())}
            if not hit: continue
            title = D.TITLE.search(body); year = D.YEAR.search(body); pages = PAGES.search(body)
            rec = dict(key=key, type=typ, title=D.text(title.group(1)) if title else '',
                year=int(year.group(1)) if year else None,
                dois=sorted({html.unescape(d).strip().lower() for d in D.DOI.findall(body)}), authors=[list(a) for a in auths])
            for pid in hit: persons[pid]['pubs'].append(rec)
            if pages: page_ranges[key] = html.unescape(pages.group(1)).strip()
        with gzip.open(D.OUT, 'wt') as f:
            json.dump(dict(dump=D.DUMP.name, persons=persons, by_name=by_name), f, ensure_ascii=False)
        with gzip.open(OUT / 'integration-dblp-xml.json.gz', 'wt') as f:
            json.dump(dict(profiles=xml, pages=page_ranges), f)
        signature.write_text(wanted + '\n')


def main():
    if '--reuse-dblp' not in sys.argv or not (OUT / 'dblp-persons.json.gz').exists():
        collect_dblp()
    pis, native = read_native()
    baseline = {p['pi']: p for p in pis}
    census = {p['name']: p for p in json.loads(P.data('census-faculty.json', SCHOOL).read_text())['faculty']}
    with gzip.open(OUT / 'dblp-persons.json.gz', 'rt') as f:
        db = json.load(f)
    with gzip.open(P.data('oa-author-stats.json.gz', SCHOOL), 'rt') as f:
        stats = json.load(f)['authors']
    target_rows = [dict(name=p['pi'], aliases=p.get('names', []) + p.get('latinAliases', []),
                        orcid=p.get('orcid', []), years_listed=[r['year'] for r in p.get('listings', [])]) for p in pis]
    auto, amb, unmatched = propose(target_rows, stats)
    dump_json('identity-proposals.json', dict(auto=auto, ambiguous=amb, unmatched=unmatched))
    fields = ['pi', 'year', 'title', 'doi', 'openalex', 'dblp', 'venue', 'type', 'landing', 'pdf_urls',
              'identity_status', 'affiliation_status', 'appointment_status', 'native', 'author_id', 'raw_name',
              'raw_affiliations', 'byline', 'source', 'source_sha256', 'source_evidence']
    rows = []
    excluded = collections.Counter()
    native_ids = {(r['pi'], r.get('oa')) for r in native}
    db_dois, db_titles = collections.defaultdict(set), collections.defaultdict(set)
    selected_profiles = {}
    anchored_ids = {p['pi']: set(p.get('oaAuthorIds', []) + p.get('reviewedOpenAlex', []) + p.get('openalexIds', [])) for p in pis}
    by_family = collections.defaultdict(set)
    for p in pis:
        for nm in p.get('names', []) + p.get('latinAliases', []) + [p['pi']]:
            ts = toks(nm)
            if ts:
                by_family[ts[-1]].add(p['pi'])
        selected = []
        candidates = []
        for pid, per in db['persons'].items():
            if per.get('disambiguation'):
                continue
            exact_owned_orcid = bool(set(per.get('orcid', [])) & {o.rsplit('/', 1)[-1] for o in p.get('orcid', [])})
            if not exact_owned_orcid and not any(name_match(n, re.sub(r'\s+\d{4}$', '', s), strict=True) for n in p.get('names', []) + p.get('latinAliases', []) + [p['pi']] for s in per['names']):
                continue
            candidates.append(pid)
            known_pid = pid in p.get('dblp', []) + p.get('dblpPids', [])
            known_orcid = bool(set(per.get('orcid', [])) & {s.rsplit('/', 1)[-1] for s in p.get('orcid', [])})
            school_link = any(re.search(r'^https?://(?:[^/]+\.)?mbzuai\.ac\.ae(?:/|$)', u, re.I) for u in per.get('urls', []))
            school_note = any(re.search(r'\b(?:MBZUAI|Mohamed\s+bin\s+Zayed\s+University\s+of\s+Artificial\s+Intelligence)\b', a, re.I) for a in per.get('affiliations', []))
            if known_pid or known_orcid or school_link or school_note:
                selected.append((pid, 'existing_identifier' if known_pid or known_orcid else 'mbzuai_linked_dblp_profile'))
        orcid_selected = [(pid, 'owned_orcid_matched_dblp_profile') for pid in candidates if set(db['persons'][pid].get('orcid', [])) & {o.rsplit('/', 1)[-1] for o in p.get('orcid', [])}]
        if orcid_selected:
            selected = orcid_selected
        if not selected and len(candidates) == 1:
            selected = [(candidates[0], 'unique_dblp_name_needs_review')]
        selected_profiles[p['pi']] = dict(selected=selected, candidate_profiles=candidates)
        for pid, basis in selected:
            for pub in db['persons'][pid]['pubs']:
                yr = pub.get('year')
                if not yr or not 2016 <= yr <= 2026:
                    continue
                byline = [a[0] for a in pub['authors']]
                typ = {'article': 'article', 'inproceedings': 'conference-paper', 'incollection': 'book-chapter', 'book': 'book'}.get(pub['type'])
                if not typ:
                    excluded['dblp_' + pub['type']] += 1
                    continue
                doi = next(iter(pub['dois']), '')
                row = dict(pi=p['pi'], year=yr, title=pub['title'], doi=doi, openalex='',
                           dblp='https://dblp.org/rec/' + pub['key'], venue='', type=typ,
                           landing='https://doi.org/' + doi if doi else 'https://dblp.org/rec/' + pub['key'], pdf_urls=[],
                           identity_status=basis, affiliation_status='not_asserted_by_bibliography', appointment_status='needs_period_review',
                           native=False, author_id=pid, raw_name='', raw_affiliations=[], byline=byline,
                           source='official DBLP dump; selected author profile', source_sha256=jhash(pub))
                why = not_a_paper(row)
                if why:
                    excluded['dblp_' + why] += 1
                    continue
                for d in pub['dois']:
                    db_dois[p['pi']].add(ndoi(d))
                db_titles[p['pi']].add((norm_title(pub['title']), yr))
                rows.append(row)
    dump_json('dblp-profile-matches.json', selected_profiles)
    at_school = school_test(SCHOOL)
    scanned = matched = 0
    with gzip.open(OUT / 'openalex-source-works.jsonl.gz', 'wt') as evidence:
        for w in works(SCHOOL):
            scanned += 1
            yr = w.get('publication_year')
            if not yr or not 2016 <= yr <= 2026 or w.get('type') in NOT_PAPERS:
                continue
            title = w.get('title') or w.get('display_name') or ''
            if not title.strip():
                excluded['openalex_missing_title'] += 1
                continue
            doi = ndoi(w.get('doi'))
            venue = ((w.get('primary_location') or {}).get('source') or {}).get('display_name') or ''
            byline = [a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '' for a in w.get('authorships', [])]
            found = False
            for a in w.get('authorships', []):
                if not at_school(a):
                    continue
                au = a.get('author') or {}
                raw = a.get('raw_author_name') or au.get('display_name') or ''
                ts = toks(raw)
                if not ts:
                    continue
                for pi in by_family.get(ts[-1], set()):
                    p = baseline[pi]
                    nms = p.get('names', []) + p.get('latinAliases', []) + [pi]
                    if not any(name_match(n, raw, strict=True) for n in nms):
                        continue
                    aid = au.get('id')
                    orcid = (au.get('orcid') or '').rsplit('/', 1)[-1]
                    known = aid in anchored_ids[pi] or bool(orcid and orcid in {s.rsplit('/', 1)[-1] for s in p.get('orcid', [])})
                    db_hit = bool(doi and doi in db_dois[pi]) or any((norm_title(title), yr + off) in db_titles[pi] for off in [-1, 0, 1])
                    status = 'existing_identifier' if known else 'dblp_bibliography_match' if db_hit else 'proposed_openalex_identity' if aid in auto.get(pi, {}).get('openalex', []) else 'name_match_needs_review'
                    is_native = (pi, w['id']) in native_ids
                    if is_native:
                        status = 'native_package'
                    locations = [w.get('best_oa_location') or {}, w.get('primary_location') or {}] + (w.get('locations') or [])
                    row = dict(pi=pi, year=yr, title=title, doi=doi, openalex=w['id'], dblp='', venue=venue,
                               type=w.get('type'), landing=(w.get('primary_location') or {}).get('landing_page_url') or w['id'],
                               pdf_urls=sorted({loc['pdf_url'] for loc in locations if loc.get('pdf_url')}),
                               identity_status=status, affiliation_status='mbzuai_authorship',
                               appointment_status='native_admitted' if is_native else 'listed_year_only' if yr in {r['year'] for r in p.get('listings', [])} else 'needs_period_review',
                               native=is_native, author_id=aid, raw_name=raw, raw_affiliations=a.get('raw_affiliation_strings', []),
                               byline=byline, source='OpenAlex school sweep', source_sha256=jhash(w))
                    why = not_a_paper(dict(row, authorship={'position': a.get('author_position')}))
                    if why:
                        excluded['openalex_' + why] += 1
                        continue
                    rows.append(row)
                    found = True
            if found:
                evidence.write(json.dumps(w, ensure_ascii=False) + '\n')
                matched += 1
    # The existing builder admits some initial-only or reordered bylines using
    # identifiers. Preserve those reviewed native rows even when the discovery
    # pass's strict spelled-out-name search intentionally does not rediscover them.
    found_native = {(r['pi'], r['openalex']) for r in rows if r['native']}
    with gzip.open(OUT / 'native-baseline.jsonl.gz', 'wt') as baseline_file:
        for r in native:
            baseline_file.write(json.dumps(r, ensure_ascii=False) + '\n')
            if (r['pi'], r.get('oa')) in found_native:
                continue
            a = r.get('authorship') or {}
            rows.append(dict(pi=r['pi'], year=r['year'], title=r['title'], doi=ndoi(r.get('doi')),
                             openalex=r.get('oa') or '', dblp='', venue=r.get('venue') or '', type=r.get('type') or '',
                             landing=r.get('landing') or r.get('oa') or '', pdf_urls=[], identity_status='native_package',
                             affiliation_status='mbzuai_authorship', appointment_status='native_admitted', native=True,
                             author_id=a.get('author_id') or '', raw_name=a.get('raw_name') or '',
                             raw_affiliations=a.get('raw_affiliations') or [], byline=r.get('byline') or [],
                             source='existing native package; retained assignment', source_sha256=jhash(r)))
    # Keep original source rows and merge exact DOIs, or an unambiguous normalized
    # title in the same calendar year, into one PI/bibliographic-record row.
    write_csv('source-paper-records.csv', rows, fields)
    grouped = {}
    title_dois = collections.defaultdict(set)
    for r in rows:
        if r['doi']:
            title_dois[(r['pi'], norm_title(r['title']), r['year'])].add(r['doi'])
    rank = {'native_package': 0, 'existing_identifier': 1, 'owned_orcid_matched_dblp_profile': 1, 'dblp_bibliography_match': 2,
            'mbzuai_linked_dblp_profile': 3, 'proposed_openalex_identity': 4, 'name_match_needs_review': 5, 'unique_dblp_name_needs_review': 6}
    for r in sorted(rows, key=lambda r: rank[r['identity_status']]):
        ds = title_dois[(r['pi'], norm_title(r['title']), r['year'])]
        key = (r['pi'], 'doi:' + r['doi'] if r['doi'] else 'doi:' + next(iter(ds)) if len(ds) == 1 else 'title:' + norm_title(r['title']) + ':' + str(r['year']))
        if key not in grouped:
            grouped[key] = dict(r, source_evidence=[{k: r[k] for k in ['source', 'source_sha256', 'openalex', 'dblp', 'identity_status']}])
            continue
        old = grouped[key]
        old['source_evidence'].append({k: r[k] for k in ['source', 'source_sha256', 'openalex', 'dblp', 'identity_status']})
        for k in ['openalex', 'dblp', 'venue', 'doi']:
            old[k] = old[k] or r[k]
        old['pdf_urls'] = sorted(set(old['pdf_urls']) | set(r['pdf_urls']))
        old['native'] = old['native'] or r['native']
        if r['affiliation_status'] == 'mbzuai_authorship':
            for k in ['affiliation_status', 'appointment_status', 'raw_affiliations', 'raw_name']:
                old[k] = r[k]
    inventory = sorted(grouped.values(), key=lambda r: (r['pi'].lower(), -r['year'], r['title']))
    write_csv('papers.csv', inventory, fields)
    summaries = []
    for p in sorted(pis, key=lambda p: p['pi'].lower()):
        rs = [r for r in inventory if r['pi'] == p['pi']]
        summaries.append(dict(pi=p['pi'], departments='; '.join(p['departments']),
                              native_papers=sum(r['pi'] == p['pi'] for r in native), recovered_records=len(rs),
                              mbzuai_authorship_records=sum(r['affiliation_status'] == 'mbzuai_authorship' for r in rs),
                              identifier_supported_records=sum(rank[r['identity_status']] <= 3 for r in rs),
                              proposed_identity_records=sum(rank[r['identity_status']] >= 4 for r in rs),
                              records_with_pdf_links=sum(bool(r['pdf_urls']) for r in rs),
                              first_year=min((r['year'] for r in rs), default=''), last_year=max((r['year'] for r in rs), default=''),
                              profile=(census.get(p['pi']) or {}).get('profile_url') or (p.get('lab') or {}).get('url', ''),
                              status='found' if rs else 'no_records_found_in_sources'))
    write_csv('lab-summary.csv', summaries, list(summaries[0]))
    identities = collections.Counter(r['identity_status'] for r in inventory)
    receipt = dict(school=SCHOOL, collected_at=datetime.now(timezone.utc).isoformat(), window=[2016, 2026],
                   labs=len(pis), baseline_pi_paper_links=len(native), baseline_labs_with_papers=len({r['pi'] for r in native}),
                   baseline_unique_works=len({r.get('oa') or r.get('doi') for r in native}),
                   labs_with_records=sum(bool(s['recovered_records']) for s in summaries),
                   labs_without_records=[s['pi'] for s in summaries if not s['recovered_records']],
                   pi_paper_records=len(inventory), source_records=len(rows), identity_statuses=dict(identities),
                   distinct_bibliographic_keys=len({r['doi'] or r['openalex'] or r['dblp'] for r in inventory}),
                   records_with_mbzuai_authorship=sum(r['affiliation_status'] == 'mbzuai_authorship' for r in inventory),
                   records_with_pdf_links=sum(bool(r['pdf_urls']) for r in inventory), sweep_works_scanned=scanned,
                   matched_openalex_works=matched, excluded=dict(excluded),
                   inputs={name: dict(path=str(P.data(name, SCHOOL)), sha256=digest(P.data(name, SCHOOL))) for name in ['pis.json', 'lab_papers.jsonl.gz', 'census-faculty.json', 'oa-author-stats.json.gz', 'openalex-sweep.sqlite']},
                   name_aliases=ALIASES,
                   dblp_dump=dict(path=str(P.DBLP_DUMP_XML), sha256=digest(P.DBLP_DUMP_XML)))
    dump_json('receipt.json', receipt)
    assert len(summaries) == len(pis) == 109
    assert all(2016 <= r['year'] <= 2026 and r['pi'] in baseline and r['title'] for r in inventory)
    assert len(inventory) == len(grouped)
    print(json.dumps({k: v for k, v in receipt.items() if k not in ['inputs', 'dblp_dump']}, indent=2), flush=True)


if __name__ == '__main__':
    main()
