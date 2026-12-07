"""Read-only exact-source checks; scientific judgment remains a separate record."""
import hashlib
import json
from pathlib import Path
import sqlite3
import zlib

import pymupdf

q = Path('/n/fs/resemble/homogenizing-science/scratch/first40-stage05-20261203/ntu-wang-podno-1207')
r = Path('/n/fs/resemble/homogenizing-science/scratch/stage5-ntu-wang-currentwork-independent-20261207')
sha = lambda b: hashlib.sha256(b).hexdigest()
space = lambda t: ' '.join(t.split())
p = q / 'wang-podno-single-work-proposal-v2.json'
assert sha(p.read_bytes()) == '18daa62723f4bbf971d4f3c50c7efbead63826d8a55267b20e16750e700d1fa4'
a = json.loads(p.read_text())
old = q / 'wang-podno-single-work-proposal.json'
assert sha(old.read_bytes()) == 'd5eea51f9ab4795e86acdef8c43c6cd5d2e6cbf46d38d4a4e65fddcc65563afc'
old_a = json.loads(old.read_text())
for key in old_a:
    if key != 'proposed_publication_entry':
        assert a[key] == old_a[key]
for key, value in old_a['proposed_publication_entry'].items():
    if key not in {'quote', 'representation'}:
        assert a['proposed_publication_entry'][key] == value
index = json.loads((r / 'podno-fresh-original-checks.json').read_text())
sources = {e['role']: e for e in index}
for e in index:
    assert sha(Path(e['original']).read_bytes()) == e['sha256']
    assert sha(Path(e['view']).read_bytes()) == e['view_sha256']
d = pymupdf.open(sources['actual_primary_pdf']['original'])
page = space(d[0].get_text())
recorded_quote = space(a['proposed_publication_entry']['quote'])
literal_quote = recorded_quote
assert literal_quote in page
assert old_a['proposed_publication_entry']['quote'].replace(' ,', ',') == recorded_quote
assert '‡Division of Mathematical Sciences' in page
assert space(a['individual_author_evidence']['quote']) in page
assert '†Corresponding author.' in page and 'zhongjian.wang@ntu.edu.sg' in page
assert 'arXiv:2504.18513v1' in page and '25 Apr 2025' in page
assert a['proposed_publication_entry']['year'] == 2025
assert 'doi' not in a['proposed_publication_entry']
abstract = Path(sources['actual_primary_abs']['view']).read_text()
assert 'Submitted on 25 Apr 2025' in abstract and '[v1] Fri, 25 Apr 2025' in abstract
assert 'https://doi.org/10.48550/arXiv.2504.18513' in abstract
official = Path(sources['official_owner_source']['view']).read_text()
at = official.index('WANG Li-Lian')
assert 'Email: lilian@ntu.edu.sg' in official[at:at + 450]
home = Path(sources['owned_owner_source']['view']).read_text()
assert 'WANG Li-Lian' in home and 'Email: lilian@ntu.edu.sg' in home
assert 'Sept. 2021 Professor of Applied Mathematics' in home
assert 'Last updated on September 2021.' in home
captures = []
c = sqlite3.connect('file:' + str(q / 'captures.sqlite') + '?mode=ro', uri=True)
for key in ['actual_primary_abs', 'actual_primary_pdf']:
    e = a[key]
    row = c.execute('select status,sha256,raw_zlib,fetched_at from live where url=?', (e['url'],)).fetchone()
    assert row and row[0] == 200 and row[1] == e['sha256']
    assert zlib.decompress(row[2]) == Path(e['original']).read_bytes()
    captures.append(dict(url=e['url'], status=row[0], sha256=row[1], fetched_at=row[3], original_byte_equal=True))
c.close()
raw_receipt = a['raw_match_receipt']
assert sha(Path(raw_receipt['path']).read_bytes()) == raw_receipt['sha256']
c = sqlite3.connect('file:' + raw_receipt['source'] + '?mode=ro', uri=True)
blob = c.execute('select body from pages where year=2026 and page=1').fetchone()[0]
assert sha(blob) == a['secondary_existing_raw_match']['source_page']['compressed_blob_sha256']
works = json.loads(zlib.decompress(blob))
if isinstance(works, dict):
    works = works['results']
w = next(x for x in works if x['id'] == 'https://openalex.org/W4416382351')
semantic = sha(json.dumps(w, ensure_ascii=False, sort_keys=True).encode())
assert semantic == a['secondary_existing_raw_match']['source_page']['complete_work_semantic_sha256']
assert w == json.loads((r / 'podno-complete-existing-raw-work.json').read_text())
assert w['publication_year'] == 2026 and w['publication_date'] == '2026-05-11'
assert [x['raw_author_name'] for x in w['authorships']] == ['Zilan Cheng', 'Zhongjian Wang', 'Li-Lian Wang', 'Mejdi Azaiez']
target = w['authorships'][2]
assert target['institutions'][0]['id'] == 'https://openalex.org/I172675005'
assert 'Nanyang Technological University' in target['raw_affiliation_strings'][0]
assert abs(a['proposed_publication_entry']['year'] - w['publication_year']) == 1
c.close()
result = dict(proposal_sha256=sha(p.read_bytes()), originals=index, captures=captures,
              pdf_pages=len(d), exact_page1=page, actual_header=literal_quote,
              proposed_quote_literal_match=recorded_quote in page,
              superseded_v1_quote_discrepancy='V1 had three pre-comma spaces absent in PyMuPDF normalized original. V2 exact header verified; v1 retained as history.',
              complete_raw_semantic_sha256=semantic,
              raw_page_compressed_sha256=sha(blob), raw_target_authorship=target,
              source_year=2025, raw_year=2026, raw_date=w['publication_date'],
              stock_rule='tools/pihier/identity.py:_authorship_identity exact owned-title source/raw year difference <=1',
              scientific_and_canonical_writes=[], scope='Integrity and literal source checks; finite ownership verdict separate.')
(r / 'podno-exact-original-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('Verified four originals, two byte-equal HTTP200 captures, exact four-author primary, and complete existing raw work.')
