"""Export source-bound bibliographies separately from provisional school links."""
import collections
import csv
import gzip
import json
import os
import re
import sqlite3
import unicodedata
import zlib
from pathlib import Path
import atlas_paths as P
from pihier.common import ndoi, norm_title
from pihier.papers import not_a_paper
from oa_identity_candidates import name_match, toks

out = Path(os.environ['MBZUAI_REPORT'])
target = Path(os.environ['MBZUAI_EXPORT_DIR'])
labs = target / 'linked-labs'
labs.mkdir(parents=True, exist_ok=True)
pis = json.loads(P.data('pis.json', 'mbzuai').read_text())
original = json.loads((out / 'before-pis.json').read_text())
bindings = json.loads(P.data('identity-bindings-school.json', 'mbzuai').read_text())
websites = {r['pi']: r for r in json.loads(P.data('lab-websites.json', 'mbzuai').read_text())['labs']}
paper_audit = json.loads((Path(__file__).parent / 'independent-review/paper-round1.json').read_text())
assert paper_audit['accepted'] is False
hold = f"held: independent paper20 weighted error {paper_audit['weighted_error']} exceeds {paper_audit['scoring']['maximum_accepted_weight']}"
if os.environ.get('MBZUAI_REPAIRED_EXPORT') == '1':
    verification = json.loads((out / 'repair-r2/final-private-verification.json').read_text())
    assert not verification['paper_accuracy_accepted'] and not verification['unrepaired_prior_failed_cases']
    hold = 'held: rebuilt population awaits fresh independent accuracy review; predecessor paper20 failed with weighted error ' + str(paper_audit['weighted_error'])
inventory = Path(os.environ.get('MBZUAI_INVENTORY_ROOT') or out)
persons = json.load(gzip.open(inventory / 'dblp-persons.json.gz', 'rt'))['persons']
with gzip.open(P.data('lab_papers.jsonl.gz', 'mbzuai'), 'rt') as stream:
    native = [json.loads(line) for line in stream if line.strip()]
rows = {}


def add(pi, title, year, doi, url, source, source_url, work=''):
    if not title or not year or not 2016 <= int(year) <= 2026 or not url:
        return
    doi = ndoi(doi)
    key = pi, doi, norm_title(title), int(year)
    row = rows.setdefault(key, dict(pi=pi, title=title, year=int(year), doi=doi, paper_url=url,
                                   source_basis=[], source_urls=[], native_work_ids=[]))
    for value, field in [(source, 'source_basis'), (source_url, 'source_urls'), (work, 'native_work_ids')]:
        if value and value not in row[field]:
            row[field].append(value)


for pi in pis:
    name = pi['pi']
    for pid in bindings.get(name, {}).get('dblp', []):
        assert pid in persons, (name, pid)
        for pub in persons[pid]['pubs']:
            if pub['type'] not in {'article', 'inproceedings', 'incollection', 'book'}:
                continue
            doi = next(iter(pub.get('dois', [])), '')
            if not_a_paper(dict(title=pub['title'], year=pub.get('year'), doi=doi, type=pub['type'])):
                continue
            add(name, pub['title'], pub.get('year'), doi, 'https://dblp.org/rec/' + pub['key'],
                'source_bound_author_bibliography_school_affiliation_not_asserted', pid)
for row in native:
    doi = ndoi(row.get('doi'))
    add(row['pi'], row['title'], row.get('year'), doi,
        'https://doi.org/' + doi if doi else row.get('paper_url') or row.get('oa') or row.get('work'),
        'provisional_native_school_link', row.get('oa') or row.get('work'), row.get('work') or row.get('oa'))
if os.environ.get('MBZUAI_REPAIRED_EXPORT') == '1':
    # Keep discovery evidence visible when a school claim is withheld. These
    # citations do not inherit a native identifier or claim accepted authorship.
    with gzip.open(out / 'repair-r2/original-native-rows.jsonl.gz', 'rt') as stream:
        for line in stream:
            row = json.loads(line)
            doi = ndoi(row.get('doi'))
            add(row['pi'], row['title'], row.get('year'), doi,
                'https://doi.org/' + doi if doi else row.get('paper_url') or row['oa'],
                'retained_predecessor_citation_school_claim_requires_review', row['oa'])
# A source-owned citation is attributable without expanding an unresolved
# global namesake container. Preserve every independently reviewed credit.
publication_lists = json.loads(P.data('pi-publication-lists.json', 'mbzuai').read_text())
for name, credits in publication_lists.items():
    for credit in credits:
        add(name, credit['title'], credit.get('year'), credit.get('doi'), credit['paper_url'],
            'source_owned_citation_school_affiliation_not_asserted', credit['url'])
supplement = json.loads(Path(__file__).with_name('owned-bibliography-supplement.json').read_text())
assert supplement['school'] == 'mbzuai' and supplement['scope'] == 'bibliography_only_no_native_admission'
for credit in supplement['citations']:
    assert credit['pi'] in bindings and credit['evidence']['url'] and credit['evidence']['sha256']
    add(credit['pi'], credit['title'], credit['year'], credit.get('doi'), credit['paper_url'],
        'independently_reviewed_owned_citation_school_affiliation_not_asserted', credit['evidence']['url'])
# Retained author-query metadata supplements the frozen DBLP source. Exact
# reviewed ORCID plus compatible full name, or an already source-bound DOI/
# sufficiently specific title, supports a bibliography candidate. It does not
# admit a post-snapshot record into the school package.
cache = out / 'author-source-records.sqlite'
if cache.exists():
    by_orcid, by_doi, by_title = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    for pi in pis:
        for orcid in bindings[pi['pi']].get('orcid', []):
            by_orcid[orcid.rsplit('/', 1)[-1]].add(pi['pi'])
    for row in rows.values():
        if row['doi']:
            by_doi[row['doi']].add(row['pi'])
        if len(norm_title(row['title'])) >= 30:
            by_title[norm_title(row['title'])].add(row['pi'])
    registry = {p['pi']: p for p in pis}
    with sqlite3.connect(cache.resolve().as_uri() + '?mode=ro', uri=True) as con:
        for (body,) in con.execute('select body from records'):
            work = json.loads(zlib.decompress(body))
            title = work.get('title') or work.get('display_name') or ''
            if not_a_paper(dict(work, title=title)):
                continue
            names = set(by_doi.get(ndoi(work.get('doi')), set())) | set(by_title.get(norm_title(title), set()))
            for a in work.get('authorships', []):
                author = a.get('author') or {}
                orcid = (author.get('orcid') or '').rsplit('/', 1)[-1]
                raw_name = a.get('raw_author_name') or ''
                name_forms = [raw_name] if raw_name else []
                if not raw_name or (toks(raw_name) and len(toks(raw_name)[0]) == 1):
                    name_forms.append(author.get('display_name') or '')
                for name in by_orcid.get(orcid, set()):
                    forms = registry[name].get('names', []) + bindings[name].get('aliases', []) + [name]
                    if any(name_match(form, raw, strict=True) for form in forms for raw in name_forms):
                        names.add(name)
            for name in names:
                doi = ndoi(work.get('doi'))
                add(name, title, work.get('publication_year'), doi, 'https://doi.org/' + doi if doi else work['id'],
                    'retained_author_query_exact_ORCID_or_source_bound_work_candidate', work['id'])
variants = collections.defaultdict(set)
for key, row in rows.items():
    if row['doi']:
        variants[(row['pi'], row['doi'])].add(key)
for row in rows.values():
    row['metadata_conflict'] = bool(row['doi'] and len(variants[(row['pi'], row['doi'])]) > 1)
    row['native_accuracy_status'] = hold if row['native_work_ids'] else 'source bibliography; no native school attribution'
fields = ['pi', 'year', 'title', 'doi', 'paper_url', 'metadata_conflict', 'source_basis', 'source_urls', 'native_work_ids', 'native_accuracy_status']
ordered = sorted(rows.values(), key=lambda r: (r['pi'].casefold(), -r['year'], r['title']))
for filename, selected in [('faculty-bibliography.csv', ordered), ('native-lab-papers.csv', [r for r in ordered if r['native_work_ids']])]:
    with (target / filename).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in selected:
            writer.writerow({k: '; '.join(row[k]) if isinstance(row[k], list) else row[k] for k in fields})


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()).strip('-')


by_pi = collections.defaultdict(list)
for row in ordered:
    by_pi[row['pi']].append(row)
counts = collections.Counter(row['pi'] for row in native)
alias = {}
assert len({slug(p['pi']) for p in original}) == len(original), 'Distinct lab pages must not overwrite one another.'
index = ['# MBZUAI: papers by lab', '',
         '2016–2026 source bibliographies and provisional native school links. Global bibliographies do not establish MBZUAI affiliation or appointment years. Metadata variants are retained and flagged; counts are citation records.', '',
         'Native school-attribution batch ' + hold + '. [Failed accuracy audit](../independent-review/paper-round1.md).', '',
         '| Original record | Canonical PI | Source citations | Native links (held) |', '| --- | --- | ---: | ---: |']
for frame in sorted(original, key=lambda p: p['pi'].casefold()):
    name = alias.get(frame['pi'], frame['pi'])
    index.append(f"| [{frame['pi']}](linked-labs/{slug(frame['pi'])}.md) | {name} | {len(by_pi[name])} | {counts[name]} |")
    lines = ['# ' + frame['pi'], '', 'Canonical PI: ' + name + '.', '',
             'Source-bound author citations; school affiliation and appointment years require separate evidence.', '',
             'Native school-attribution batch ' + hold + '. [Failed accuracy audit](../../independent-review/paper-round1.md).', '']
    website = websites[name]
    if website.get('coverage') == 'website':
        lines += [f"Lab / PI page: [{website['url']}]({website['url']}).", '']
    else:
        lines += ['Website review: ' + website['reason'], '']
    if frame['pi'] in alias:
        lines += ['This exact official-profile alias shares the same lab bibliography.', '']
    for row in by_pi[name]:
        title = row['title'].replace('[', '\\[').replace(']', '\\]')
        note = ' [metadata conflict retained]' if row['metadata_conflict'] else ''
        if row['native_work_ids']:
            note += ' [native school attribution held]'
        lines.append(f"- {row['year']}: [{title}]({row['paper_url']}){note}")
    if not by_pi[name]:
        lines.append('Source attribution remains open; zero records here does not establish no papers.')
    (labs / (slug(frame['pi']) + '.md')).write_text('\n'.join(lines) + '\n')
(target / 'all-labs.md').write_text('\n'.join(index) + '\n')
assert {(r['pi'], w) for r in ordered for w in r['native_work_ids']} == {
    (r['pi'], r.get('work') or r.get('oa')) for r in native
}, 'Every provisional native PI-work pair must survive the citation export.'
summary = dict(original_frames=len(original), canonical_pis=len(pis), citation_records=len(rows),
               frames_with_source_records=sum(bool(by_pi[alias.get(p['pi'], p['pi'])]) for p in original),
               provisional_native_links=len(native), provisional_native_labs=len(counts),
               source_research_open=[p['pi'] for p in pis if not by_pi[p['pi']]])
assert summary['frames_with_source_records'] == 109 and not summary['source_research_open'], 'Every original lab needs an attributable source bibliography.'
(target / 'bibliography-export-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(summary), flush=True)
