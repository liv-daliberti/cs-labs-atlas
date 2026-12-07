"""Read-only source comparisons for a single exact primary-authored work."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)
P = boot.P
from bs4 import BeautifulSoup
import dblp_dump_persons as D
from pihier.common import ndoi, norm_title

scratch = P.SCRATCH / 'stage5-pku-sun-simamc-independent-20261206'
packet_path = P.SCRATCH / 'stage5-pku-20261206/sun-simamc-exact-positive-work-proposal.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(packet_path) == 'd4b043fa98c7242488ff986c981a483fb4bb1d29e85f8ac1b798e5d369c748f3'
packet = json.loads(packet_path.read_text())
sources = {}
for row in packet['sources']:
    path = Path(row['path'])
    assert sha(path) == row['sha256']
    sources[row['role']] = {'url': row['url'], 'artifact': str(path), 'sha256': sha(path)}
official = BeautifulSoup(Path(sources['official_named_faculty']['artifact']).read_bytes(), 'html.parser').get_text(' ', strip=True)
owned = BeautifulSoup(Path(sources['individually_owned_bilingual_faculty']['artifact']).read_bytes(), 'html.parser').get_text(' ', strip=True)
assert '孙仲' in official and 'http://scholar.pku.edu.cn/zhong_sun' in official
assert '孙仲（Zhong Sun）' in owned
assert all('zhong.sun@pku.edu.cn' in text for text in [official, owned])
assert 'Institute for Artificial Intelligence & School of Integrated Circuits' in owned
pdf = Path(sources['original_research_preprint']['artifact'])
subprocess.run(['pdftotext', '-layout', str(pdf), str(scratch / 'original-full-paper.txt')], check=True)
paper = (scratch / 'original-full-paper.txt').read_text()
page1 = paper.split('\f')[0]
proposed = packet['proposed_work']
authors = proposed['byline']
unit = 'Institute for Artificial Intelligence, and School of Integrated Circuits, Peking University, Beijing, China'
positions = [page1.index(name) for name in authors]
assert positions == sorted(positions) and len(set(positions)) == 5
for name in authors:
    assert page1.split(name, 1)[1].lstrip().startswith(unit)
assert norm_title(proposed['title']) in norm_title(page1.split(authors[0], 1)[0])
assert len(paper.split('\f')) - 1 == 16
assert not re.findall(r'[^\s<>]+@[^\s<>]+', paper)
assert not re.search(r'corresponding\s+author', paper, re.I)
abstract_path = Path(sources['same_v1_abstract_date_and_complete_byline']['artifact'])
soup = BeautifulSoup(abstract_path.read_bytes(), 'html.parser')
text = soup.get_text(' ', strip=True)
meta = {}
for tag in soup.find_all('meta'):
    if str(tag.get('name', '')).startswith('citation'):
        meta.setdefault(tag['name'], []).append(tag.get('content'))
meta_authors = [' '.join(reversed(name.split(', ', 1))) for name in meta['citation_author']]
assert meta_authors == authors
assert norm_title(meta['citation_title'][0]) == norm_title(proposed['title'])
assert meta['citation_date'] == meta['citation_online_date'] == ['2026/06/13']
assert meta['citation_arxiv_id'] == ['2606.15322']
assert 'Submitted on 13 Jun 2026' in text and '[v1] Sat, 13 Jun 2026 14:31:34 UTC' in text
assert 'From: Junbin Long' in text
assert ndoi(proposed['doi']) == '10.48550/arxiv.2606.15322'
assert proposed['date'] == '2026-06-13' and proposed['year'] == 2026 and proposed['type'] == 'preprint'
authority_path = Path(packet['original_authority']['path'])
assert sha(authority_path) == packet['original_authority']['sha256']
bundle = json.load(gzip.open(authority_path))
key = proposed['metadata_source']['record_key']
record = bundle['publications'][key]
assert record == packet['original_authority']['original_record']
body = record['raw_record_xml']
assert hashlib.sha256(body.encode()).hexdigest() == record['sha256'] == proposed['metadata_source']['record_sha256']
assert [D.text(name) for _, name in D.AUTH.findall(body)] == authors
assert norm_title(D.text(D.TITLE.search(body).group(1))) == norm_title(proposed['title'])
assert int(D.YEAR.search(body).group(1)) == 2026
assert [ndoi(d) for d in D.DOI.findall(body)] == [ndoi(proposed['doi'])]
assert '<journal>CoRR</journal>' in body
publication_path = P.SCRATCH / 'stage5-pku-20261206/original-sources/9860b49552f17526b25137c14f855a4a114cfebd317c4d4b9c3552061c056d38.raw'
assert sha(publication_path) == '9860b49552f17526b25137c14f855a4a114cfebd317c4d4b9c3552061c056d38'
publication_text = BeautifulSoup(publication_path.read_bytes(), 'html.parser').get_text(' ', strip=True)
assert 'simamc' not in norm_title(publication_text)
old_review_path = P.ROOT / 'worktrees/ucsd-stage5-review-20261206/reports/schools/pku-five-primary-review-20261206/casewise-verdicts.json'
old_review = json.loads(old_review_path.read_text())
old_sun = next(c for c in old_review['cases'] if c['person'] == '孙仲')
assert old_sun['verdict'] == 'HOLD_GLOBAL_RECORD_SCOPE'
out = {'proposal_sha256': sha(packet_path), 'original_sources_rehashed': sources,
       'original_PDF_pages': 16, 'PDF_five_complete_authors_and_individual_unit_attribution_verified': authors,
       'exact_primary_unit': unit, 'PDF_author_email_proof': False, 'PDF_corresponding_author_proof': False,
       'arxiv_first_submission_date': '2026-06-13', 'arxiv_first_version': 'v1', 'arxiv_submitter': 'Junbin Long',
       'abstract_meta_author_order_exact': True, 'arxiv_DOI': ndoi(proposed['doi']),
       'original_DBLP_work_key': key, 'original_DBLP_inner_body_sha256': record['sha256'],
       'original_DBLP_full_byline_title_year_DOI_exact': True,
       'retained_own_publication_page_has_no_SimAMC_self_citation': True,
       'retained_own_publication_page_sha256': sha(publication_path),
       'prior_global_PID_hold_receipt_sha256': sha(old_review_path), 'prior_global_PID_hold_unchanged': old_sun['verdict'],
       'scientific_or_canonical_writes': False}
(scratch / 'exact-source-checks.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
print('EXACT_PRIMARY_SOURCE_CHECKS_PASS', key, proposed['date'], 'five authors; no email/corresponding/self-list claim')
print('RESULT_SHA', sha(scratch / 'exact-source-checks.json'))
