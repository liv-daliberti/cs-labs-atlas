"""Apply eight independently reviewed, root visually confirmed exact-work copies.

Run with python -I from the pinned fulltext snapshot. Keep original title variants,
versions, native bibliographic records, source bytes and failed automatic verdicts.
"""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
import runpy
import sqlite3
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--report', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
raw = a.report.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'bec0961fe6bbf3a5be38332553f5924d2ce6b602cbd03da5e30c6ef7cf9363a1'
report = json.loads(raw)
assert len(report['positives']) == 8
ft = Path(os.environ['CS_ATLAS_FULLTEXT_PUSH'])
F = runpy.run_path(str(ft / 'local-reuse/reuse_import.py'))['F']
spec = importlib.util.spec_from_file_location('identity_review', ft / 'review_identity.py')
RI = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RI)
rule = runpy.run_path(str(ft / 'identity_rule.py'))
a.out.mkdir(parents=True, exist_ok=False)
for receipt in report['source_receipts']:
    assert hashlib.sha256(Path(receipt['path']).read_bytes()).hexdigest() == receipt['sha256']
scores = []
store = F.P.store('cambridge')
for fix in report['positives']:
    assert fix['school'] == 'cambridge'
    pdf = Path(fix['source_path'])
    assert pdf.resolve().is_relative_to(store.resolve())
    original = pdf.read_bytes()
    assert hashlib.sha256(original).hexdigest() == fix['source_sha256'] and len(original) == fix['bytes']
    assert fix['quality']['ok'] and fix['first_author_authoritative']
    for receipt in fix['rendered_receipts']:
        assert hashlib.sha256(Path(receipt['path']).read_bytes()).hexdigest() == receipt['sha256']
    native_path = Path(fix['native_source_path'])
    assert hashlib.sha256(native_path.read_bytes()).hexdigest() == fix['native_source_sha256']
    line = next(x for x in gzip.decompress(native_path.read_bytes()).splitlines(keepends=True)
                if hashlib.sha256(x).hexdigest() == fix['native_record_line_sha256_including_lf'])
    native = json.loads(line)
    assert native == fix['native'] and native['oa'].rsplit('/', 1)[-1] == fix['work_id'].rsplit('_oa_', 1)[-1]
    with sqlite3.connect((store / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True) as c:
        c.row_factory = sqlite3.Row
        current = dict(c.execute('select * from works where id=?', (fix['work_id'],)).fetchone())
    assert current['status'] == 'downloaded' and current['identity_check'] == RI.PENDING
    assert all(current.get(k) == v for k, v in fix['catalog_before'].items())
    assert current['title'] == fix['catalog_title'] and F.ndoi(current['doi']) == F.ndoi(fix['catalog_doi'])
    first, authoritative = rule['first_author'](F.SCHOOLS, 'cambridge', fix['work_id'], current['title'], current['doi'],
        graph_json=current.get('graph_json'), catalog=store / 'catalog.sqlite')
    assert authoritative and first == rule['fam'](fix['native_first_author'])
    p1 = RI.pdftext(pdf, 1, 1)
    verdict, evidence = rule['judge'](p1, current['title'], first, current['doi'], current['download_url'], None,
        p12=RI.pdftext(pdf, 1, 2), author_authoritative=True)
    norm_title, norm_head = ' '.join(RI.words(current['title'])), ' '.join(RI.words(p1)[:400])
    scores.append(dict(id=fix['work_id'], verdict='confirm', sha256=fix['source_sha256'],
        new_identity='reviewed_exact_work_title_author_edition_20261129',
        reason='Independent complete physical-source review and root visual title-page review. ' + fix['physical_review']['basis'] +
               ' Edition: ' + fix['physical_review']['edition'] + '; original automatic verdict=' + verdict +
               '; decision receipt SHA256=' + hashlib.sha256(raw).hexdigest() + '. Existing automatic rules are unchanged.',
        download_url=current['download_url'], fuzz1=RI.fuzz.partial_ratio(norm_title, norm_head) if norm_head else 0,
        recall1=evidence.get('title_words_found', 0), author_hits1=[first] if evidence.get('author_on_page1') else []))
RI.OUT = a.out
(a.out / 'scores-cambridge.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in scores))
F.backup_catalog(store, 'before-cambridge-reviewed-physical-identities')
with F.catalog_lock(store):
    RI.cmd_apply('cambridge', only_ids={r['id'] for r in scores})
with sqlite3.connect((store / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True) as c:
    for row in scores:
        assert c.execute('select identity_check,sha256 from works where id=?', (row['id'],)).fetchone() == (row['new_identity'], row['sha256'])
        assert c.execute("select 1 from assets where work_id=? and kind='pdf' and sha256=? and identity_check=?",
                         (row['id'], row['sha256'], row['new_identity'])).fetchone()
(a.out / 'apply-receipt.json').write_text(json.dumps(dict(report_sha256=hashlib.sha256(raw).hexdigest(),
    method='Existing review_identity.cmd_apply, exact scoped IDs, SHA/state/native guards, catalog lock and backup',
    reviewed_by=['codex-cambridge-copy-prep-1129', 'codex-cambridge-stage3-stage5-1129'],
    confirmed=[r['id'] for r in scores]), indent=2) + '\n')
print('Confirmed', len(scores), 'complete exact-work PDFs through the existing locked identity workflow.')
