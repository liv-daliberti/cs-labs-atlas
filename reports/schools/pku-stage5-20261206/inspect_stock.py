"""Retain every original candidate and distinct publication for stock proposals."""
import collections
import gzip
import hashlib
import json
import re
import sys

import atlas_paths as P
from pi_hierarchy import Name, norm_title, toks

ROOT = P.SCRATCH / 'stage5-pku-20261206'
RUN = ROOT / 'protocol-refresh'
OUT = ROOT / 'stock-original-candidate-inspection'
OUT.mkdir(exist_ok=True)
expected = json.loads((RUN / 'fresh-stock-dblp-ids.json').read_text())
prior = json.loads((RUN / 'pre-stock-dblp-ids.json').read_text())
queries = {n: v for n, v in expected.items() if v.get('pid') and v.get('pid') != (prior.get(n) or {}).get('pid')}
census = json.loads(P.data('census-faculty.json', 'pku').read_text())
aliases = {r['name']: r['reviewed_aliases'] for r in json.loads((RUN / 'existing-reviewed-alias-targets.json').read_text())}
for row in census['faculty']:
    row['aliases'] = list(dict.fromkeys(list(row.get('aliases') or []) + aliases.get(row['name'], [])))
census_path = OUT / 'exact-reviewed-alias-query-census.json'
census_path.write_text(json.dumps(census, ensure_ascii=False) + '\n')
sys.argv = ['inspect-stock']
import dblp_ids_school as I  # noqa: E402
import dblp_dump_persons as D  # noqa: E402

original_data = P.data
original_write = P.data_w
P.data = lambda name, school=None, **kw: census_path if name == 'census-faculty.json' and school == 'pku' else original_data(name, school, **kw)
P.data_w = lambda name, school=None, **kw: OUT / 'reproduced-stock-decisions.json' if name == 'dblp-ids.json' and school == 'pku' else original_write(name, school, **kw)
people = census['faculty'] + json.loads(P.data('census-additions.json', 'pku').read_text())
forms = {r['name']: Name([r['name']] + list(r.get('aliases') or [])) for r in people if r['name'] in queries}
family = collections.defaultdict(list)
for name, matcher in forms.items():
    for first, last in matcher.forms:
        family[last].append((name, matcher))
candidates = collections.defaultdict(list)
persons = {}
publications = {}
owners = collections.defaultdict(set)
pass_number = 0


def records():
    global pass_number
    pass_number += 1
    for typ, key, body in D.records():
        if pass_number == 1 and typ == 'www' and key.startswith('homepages/'):
            names = [D.text(a) for _, a in D.AUTH.findall(body)]
            matches = set()
            for n in names:
                base = re.sub(r'\s+\d{4}$', '', n)
                tokens = toks(base)
                if len(tokens) < 2:
                    continue
                for fam in {tokens[-1], tokens[0]}:
                    matches.update(person for person, matcher in family.get(fam, ()) if matcher.match(base))
            if matches:
                pid = 'https://dblp.org/pid/' + key.split('/', 1)[1]
                persons[pid] = dict(names=names, raw_person_xml=body, sha256=hashlib.sha256(body.encode()).hexdigest(), publication_keys=[])
                for name in matches:
                    candidates[name].append(pid)
                for n in names:
                    owners[n].add(pid)
        elif pass_number == 2 and typ not in ('www', 'data'):
            authors = [[D.text(a), (D.ORC.search(attr) or [None, None])[1]] for attr, a in D.AUTH.findall(body)]
            hit = {pid for name, orcid in authors for pid in owners.get(name, ())}
            if hit:
                title = D.TITLE.search(body)
                year = D.YEAR.search(body)
                publications[key] = dict(key=key, type=typ, title=D.text(title.group(1)) if title else None,
                                         year=int(year.group(1)) if year else None, authors=authors,
                                         dois=D.DOI.findall(body), raw_record_xml=body, sha256=hashlib.sha256(body.encode()).hexdigest())
                for pid in hit:
                    persons[pid]['publication_keys'].append(key)
        yield typ, key, body


I.records = records
I.main('pku')
actual = json.loads((OUT / 'reproduced-stock-decisions.json').read_text())
assert actual == expected, 'Stock replay differs: inspect exact inputs before judging candidates'
colleagues = {n for v in expected.values() if v.get('basis') in ('homepage_url', 'school_affiliation') for n in v.get('names') or []}
post_coauthor_colleagues = colleagues | {n for v in expected.values() if v.get('basis') == 'school_coauthors' for n in v.get('names') or []}
findings = []
for name, decision in queries.items():
    rows = []
    round_colleagues = colleagues if decision['basis'] == 'school_coauthors' else post_coauthor_colleagues
    for pid in candidates[name]:
        p = persons[pid]
        window = [publications[k] for k in p['publication_keys'] if 2016 <= (publications[k]['year'] or 0) <= 2026]
        shared = [r for r in window if {a[0] for a in r['authors']} & (round_colleagues - set(p['names']))]
        research = [r for r in shared if r['type'] in ('article', 'inproceedings', 'incollection', 'book', 'phdthesis', 'mastersthesis') and not r['key'].startswith('journals/corr/')]
        rows.append(dict(pid=pid, names=p['names'], window_records=len(window), window_keys=[r['key'] for r in window],
                         all_shared_original_keys=[r['key'] for r in shared], research_shared_original_keys=[r['key'] for r in research],
                         distinct_research_titles=len({norm_title(r['title']) for r in research})))
    assert len(rows) == decision['candidates'], (name, len(rows), decision['candidates'])
    selected = next(r for r in rows if r['pid'] == decision['pid'])
    need = 5 if decision['basis'] == 'school_coauthors' else 3
    weak = decision['basis'] in ('school_coauthors', 'unique_name', 'unique_exact_name')
    guard = not weak or (len(selected['research_shared_original_keys']) >= need and selected['distinct_research_titles'] >= need and
                        (decision['basis'] != 'school_coauthors' or all(not r['all_shared_original_keys'] for r in rows if r['pid'] != decision['pid'])))
    findings.append(dict(name=name, stock_decision=decision, complete_candidates=rows, weak_distinct_record_guard=guard,
                         primary_context_independent_review='PENDING; no numerical check overrides contrary primary evidence'))
bundle = dict(dump=P.DBLP_DUMP_FILE, all_stock_proposals_reproduced_exactly=True, persons=persons, publications=publications, findings=findings)
(OUT / 'all-original-candidates.json.gz').write_bytes(gzip.compress(json.dumps(bundle, ensure_ascii=False).encode(), mtime=0))
(OUT / 'findings.json').write_text(json.dumps(findings, ensure_ascii=False, indent=2) + '\n')
print('EXACT_STOCK_CANDIDATES_FINISHED', len(queries), len(persons), len(publications), flush=True)
