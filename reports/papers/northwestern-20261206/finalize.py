"""Build the readable Northwestern bibliography report and validate preservation."""
import collections
import csv
import gzip
import hashlib
import json
import re
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
from pihier.common import norm_title

OUT = Path(__file__).resolve().parent


def read_csv(name):
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(4 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    receipt = json.loads((OUT / 'receipt.json').read_text())
    papers = read_csv('papers.csv')
    labs = read_csv('lab-summary.csv')
    pis = {p['pi']: p for p in json.loads(P.data('pis.json', 'northwestern').read_text())}
    pages = read_csv('primary-source-pages.csv')
    citations = read_csv('primary-publication-citations.csv')
    assert len({r['pi'] for r in labs}) == 127
    assert len({r['pi'] for r in pages}) == 127, 'Primary source pass is incomplete'
    assert sum(int(r['recovered_records']) for r in labs) == len(papers)
    for name, old in receipt['inputs'].items():
        assert digest(P.data(name, 'northwestern')) == old['sha256'], f'Canonical input changed: {name}'
    source_rows = read_csv('source-paper-records.csv')
    native = [json.loads(line) for line in gzip.open(P.data('lab_papers.jsonl.gz', 'northwestern'), 'rt')]
    found_native = {(r['pi'], r['openalex']) for r in source_rows if r['native'] == 'True'}
    expected_native = {(r['pi'], r.get('oa') or '') for r in native}
    assert found_native == expected_native, ('Native inventory not fully retained', expected_native - found_native)
    db = sqlite3.connect(f'file:{OUT / "primary-captures.sqlite"}?mode=ro', uri=True)
    page_text = {}
    for r in pages:
        if r['status'] != '200':
            continue
        row = db.execute('select raw_zlib,sha256 from live where url=?', (r['url'],)).fetchone()
        if row:
            from bs4 import BeautifulSoup
            text = BeautifulSoup(zlib.decompress(row[0]), 'html.parser').get_text(' ', strip=True)
            page_text[(r['pi'], r['url'])] = (norm_title(text), row[1])
    primary_matches = []
    for p in papers:
        title = norm_title(p['title'])
        if len(title) < 30:
            continue
        for (pi, url), (text, sha) in page_text.items():
            if pi == p['pi'] and title in text:
                primary_matches.append(dict(pi=pi, title=p['title'], year=p['year'], doi=p['doi'], openalex=p['openalex'],
                                            source_url=url, source_sha256=sha, basis='Exact normalized title appears on the official profile, retained faculty-basis page or a linked own page; association is not a manual authorship review.'))
    with (OUT / 'primary-title-matches.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['pi', 'title', 'year', 'doi', 'openalex', 'source_url', 'source_sha256', 'basis'])
        w.writeheader()
        w.writerows(primary_matches)
    unique_citations = {(r['pi'], r['citation_text']): r for r in citations}
    with (OUT / 'primary-publication-citations-deduplicated.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['pi', 'years', 'citation_text', 'paper_links', 'source_url', 'source_sha256'])
        w.writeheader()
        w.writerows(unique_citations.values())
    def slug(name):
        return re.sub(r'[^a-z0-9]+', '-', norm_title(name)).strip('-')
    def clean(s):
        return str(s).replace('|', '\\|').replace('\n', ' ')
    by_lab = collections.defaultdict(list)
    for p in papers:
        by_lab[p['pi']].append(p)
    lines = ['# Northwestern papers by listed lab', '',
             '2016–2026 bibliographic inventory. Identity, affiliation and appointment flags are retained in [papers.csv](papers.csv). These are research leads and source-supported bibliography records, not newly admitted canonical lab papers.', '',
             'Records can include preprints and publication versions of the same research. DOI and unambiguous same-year title matches are merged; different DOI versions remain visible.', '']
    for lab in labs:
        pi = lab['pi']
        lines.extend([f'<a id="{slug(pi)}"></a>', '', f'## {pi}', '', f"{lab['recovered_records']} bibliographic records; {lab['northwestern_authorship_records']} with Northwestern authorship in OpenAlex; {lab['native_papers']} currently admitted native PI–paper links.", '',
                      f"[Faculty profile or retained evidence source]({lab['profile'] or (pis[pi].get('piBasis') or {}).get('url', '')})", '', '| Year | Paper | Identity status | Affiliation |', '| --- | --- | --- | --- |'])
        for p in by_lab[pi]:
            url = p['landing'] or p['openalex'] or p['dblp']
            lines.append(f"| {p['year']} | [{clean(p['title'])}]({url}) | {p['identity_status']} | {p['affiliation_status']} |")
        if not by_lab[pi]:
            lines.extend(['', 'No normalized bibliographic records were recovered from these sources. This does not establish that the PI has no papers.'])
        own = [r for r in unique_citations.values() if r['pi'] == pi]
        if own:
            lines.extend(['', 'Additional retained citations from primary pages (can overlap the normalized inventory):', ''])
            for r in own:
                lines.append(f"- {clean(r['citation_text'])} ([source]({r['source_url']}))")
        lines.append('')
    (OUT / 'papers-by-lab.md').write_text('\n'.join(lines))
    zero = [r for r in labs if not int(r['recovered_records'])]
    summary = dict(baseline_preserved=True, all_127_labs_searched=True, source_page_statuses=dict(collections.Counter(r['status'] for r in pages)),
                   primary_pages=sum(r['status'] != 'no_usable_live_profile' for r in pages), primary_pages_ok=sum(r['status'] == '200' for r in pages),
                   primary_citations=len(unique_citations), primary_exact_title_mentions=len(primary_matches),
                   labs_with_primary_citations=len({r['pi'] for r in unique_citations.values()}),
                   labs_without_bibliographic_records=[r['pi'] for r in zero])
    (OUT / 'validation.json').write_text(json.dumps(summary, indent=2) + '\n')
    n = receipt['pi_paper_records']
    status = receipt['identity_statuses']
    supported = sum(status.get(s, 0) for s in ['native_package', 'existing_identifier', 'dblp_bibliography_match', 'northwestern_linked_dblp_profile'])
    readme = ['# Northwestern listed-lab paper recovery — December 6, 2026', '',
              f"Searched all **127 listed PI labs**, recovering **{n:,} PI–bibliographic-record associations** across **{receipt['labs_with_records']} labs**, representing {receipt['distinct_bibliographic_keys']:,} distinct DOI/OpenAlex/DBLP keys. The starting native package contains {receipt['baseline_pi_paper_links']} PI–paper links ({receipt['baseline_unique_works']} unique works) across {receipt['baseline_labs_with_papers']} labs.", '',
              '[Read papers by lab](papers-by-lab.md) · [All paper metadata and links](papers.csv) · [All 127 lab counts](lab-summary.csv) · [Primary-page citations](primary-publication-citations-deduplicated.csv) · [Source pages](primary-source-pages.csv)', '',
              f"The normalized inventory includes **{receipt['records_with_northwestern_authorship']:,} associations with Northwestern authorship evidence** and **{receipt['records_with_pdf_links']:,} associations with recorded direct PDF URLs**. PDF URLs are discovery metadata; this pass did not download or verify those PDFs. {supported:,} associations have an existing identifier, a selected Northwestern-linked DBLP author profile, a matching selected DBLP bibliography, or an existing native assignment. The remaining {n-supported:,} retain proposed or unresolved identity labels.", '',
              f"The primary-page pass recorded source outcomes for all 127 labs and examined {summary['primary_pages']} pages; {summary['primary_pages_ok']} returned HTTP 200. It retained {len(unique_citations):,} distinct PI/citation-text pairs across {summary['labs_with_primary_citations']} labs and {len(primary_matches):,} exact normalized title mentions on official profiles, faculty-basis pages or linked own pages. These citations overlap the normalized inventory and are not added to its count. A title mention is supplementary evidence, not a hand-certified authorship decision.", '',
              '## Scope and attribution', '',
              'The collection window is 2016–2026, matching the charter. The main sources are the retained October 14, 2026 Northwestern OpenAlex snapshot, the September 1, 2026 official DBLP dump, and current official faculty profiles and their linked homepages/publication pages. The sweep is a snapshot, not a complete live bibliography through December 6. Recent primary-page citations are retained separately; not every citation could be normalized into a paper record.', '',
              'A row with `northwestern_authorship` has a matching PI name on a school-affiliated OpenAlex authorship. A DBLP-only row has `not_asserted_by_bibliography`: it may precede the Northwestern appointment or belong to a different institution. Proposed or unique-name identities still require review. Shared papers appear once for each associated PI; preprint/published versions with different DOIs may remain separate. Counts describe bibliographic records, not deduplicated research projects.', '',
              'Most PIs currently have sparse appointment evidence centered on the 2026 roster. Four PIs already have reviewed periods, and a small set have historical listing years; many historical faculty windows remain unresolved. `needs_period_review` records cannot be admitted as historical Northwestern lab papers until their identity, affiliation and faculty dates satisfy the existing builder rules. The recovery preserves every original native link and leaves canonical reviewed evidence, built packages, catalogs, progress scores and gates unchanged.', '',
              '## Remaining gaps', '']
    if zero:
        readme.extend(['No normalized record was recovered for these labs; primary-page citations may still be available in the lab report:', ''] + [f"- {r['pi']}" for r in zero] + [''])
    else:
        readme.extend(['Every listed lab has at least one bibliography record or candidate. This is coverage of the listed labs, not proof that every paper has been found.', ''])
    readme.extend(['Access denials, robots restrictions, redirects and transport errors are retained in `primary-source-pages.csv` and the raw capture database. No denied host was bypassed. Some linked pages redirected to new addresses; those initial requests remain explicit gaps in this pass.', '',
                   '## Files and reproducibility', '',
                   '- `papers.csv`: merged PI/paper records with title, year, venue, DOI, source URLs, PDF URLs and review flags.',
                   '- `source-paper-records.csv`: original matched source rows before merging; `source_evidence` on the merged rows preserves both sources.',
                   '- `lab-summary.csv`: every listed PI, including zero results, with coverage counts and official profile links.',
                   '- `identity-proposals.json`, `dblp-profile-matches.json`, `name-aliases.json`: proposed identities, selected dump profiles and source-supported publication names.',
                   '- `receipt.json`, `validation.json`, `artifact-manifest.json`: source hashes, counts, preservation checks and output hashes.',
                   '- `dblp-persons.json.gz`, `openalex-source-works.jsonl.gz`, `primary-captures.sqlite`: retained local source evidence; these large generated containers are not tracked in git.',
                   '- `collect.py` and `primary_sources.py`, with their Slurm wrappers: restartable collection from pinned commits. `finalize.py`: report construction and integrity checks.', '',
                   'Validation checks all 127 lab rows, row totals, every original native PI/work link, unchanged canonical source hashes, and title-evidence bindings. Both recovery scripts pass Ruff and Python compilation; Slurm scripts pass shell syntax and submission preflight.', ''])
    readme.extend(['| Lab / PI | Bibliographic records | Northwestern authorship | Existing native links |', '| --- | ---: | ---: | ---: |'])
    for r in labs:
        readme.append(f"| [{r['pi']}](papers-by-lab.md#{slug(r['pi'])}) | {r['recovered_records']} | {r['northwestern_authorship_records']} | {r['native_papers']} |")
    (OUT / 'README.md').write_text('\n'.join(readme) + '\n')
    files = ['papers.csv', 'source-paper-records.csv', 'lab-summary.csv', 'receipt.json', 'validation.json', 'primary-title-matches.csv',
             'primary-source-pages.csv', 'primary-publication-citations-deduplicated.csv', 'publication-source-links.csv',
             'dblp-persons.json.gz', 'openalex-source-works.jsonl.gz', 'native-baseline.jsonl.gz', 'primary-captures.sqlite']
    (OUT / 'artifact-manifest.json').write_text(json.dumps({f: dict(bytes=(OUT/f).stat().st_size, sha256=digest(OUT/f)) for f in files}, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
