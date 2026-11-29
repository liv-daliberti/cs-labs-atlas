"""Import three final full PDFs after independent and root physical review."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    reuse = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'local-reuse/reuse_import.py'))
    F = reuse['F']
    source = runpy.run_path(str(Path(__file__).parents[1] / 'apply-site-repairs.py'))['source']
    report = Path(__file__).with_name('vt-five-pdf-fetch.json')
    report_sha = 'f38b6f89892d93add59ea5dcb006df231f3d80d8f3c2ecd10325a28238eab29d'
    assert sha(report) == report_sha
    doc = json.loads(report.read_text())
    for r in doc['source_receipts']:
        assert sha(r['path']) == r['sha256'], r['path']
    base = F.P.SCRATCH / 'purdue-vt-stage3-20261129/copy-review/vt-five-pdf-fetch'
    native = F.P.data('lab_papers.jsonl.gz', 'vt')
    assert sha(native) == 'b3fed34ecbeb711c821cf5bfe9e9bcd7a04e02064f8bf0371b1f97096039d962'
    lines = {hashlib.sha256(x).hexdigest(): json.loads(x) for x in gzip.decompress(native.read_bytes()).splitlines(keepends=True)}
    accepted = []
    store = F.P.store('vt')
    con = sqlite3.connect((store / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    manual_path = base / 'redroid-manual-accepted-row.json'
    assert sha(manual_path) == '6487e33150cf5489371de31eb652cb15c200246bb55bb91b363106914209446c'
    for r in doc['rows']:
        kind = r.get('physical_review', {}).get('recommendation')
        if kind not in {'standard_reuse_import_proposal', 'manual_exact_work_reuse_proposal'}:
            continue
        work = r['lead']['catalog_work_id']
        record = lines[r['native']['record_line_sha256']]
        assert record == r['native_complete']['record']
        assert 'vt_oa_' + (record['oa'].rsplit('/', 1)[-1]) == work
        before = r['catalog_recheck']
        current = dict(con.execute('select * from works where id=?', (work,)).fetchone())
        assert all(current[k] == v for k, v in before.items()), work
        assert current['status'] not in reuse['LOCAL']
        pdf = Path(r['source_path'])
        assert sha(pdf) == r['sha256'] and pdf.stat().st_size == r['bytes']
        assert F.CQ.file_quality(pdf, 'pdf')['ok']
        for image in r['rendered_receipts']:
            assert sha(image['path']) == image['sha256']
        # Rehash primary publication HTML independently of the rendered PDF.
        for context in r['primary_contexts']:
            src = source('vt', context['sha256'])
            assert src is not None
        if kind == 'standard_reuse_import_proposal':
            pages, identity, size = reuse['check']('vt', current, pdf, r['sha256'])
            a = dict(school='vt', work_id=work, key=r['lead']['native_key'], origin='disk', rule='doi+title',
                     src_path=str(pdf), sha256=r['sha256'], pages=pages, identity=identity, bytes=size,
                     file_path='objects/' + r['sha256'] + '.pdf', detail=dict(report_sha256=report_sha,
                     source_url=r['requested_url'], physical_review=r['physical_review']))
        else:
            assert work == 'vt_oa_W2765164728'
            a = json.loads(manual_path.read_text())
            assert a['work_id'] == work and a['sha256'] == r['sha256']
            assert a['identity'] == 'reviewed_exact_work_title_author_edition_20261129'
            assert F.ndoi(current['doi']) == F.ndoi(r['physical_review']['physical_doi']) == F.ndoi(record['doi'])
            assert len(record['byline']) == len(r['physical_review']['physical_ordered_authors']) == 4
            # The unchanged automatic importer rejection is preserved. The
            # separate manual attestation concerns the exact FEAST2017 paper.
            try:
                reuse['check']('vt', current, pdf, r['sha256'])
            except ValueError as exc:
                assert 'Embedded first-page article title differs' in str(exc)
            else:
                raise AssertionError('expected preserved short-title rejection')
            assert a['pages'] == 7 and a['bytes'] == len(pdf.read_bytes())
        a['placed'] = reuse['place'](pdf, store / a['file_path'], r['sha256'])
        accepted.append(a)
    con.close()
    assert len(accepted) == 3
    count = reuse['write_school']('vt', accepted, 'purdue-vt-final-reviewed-20261129', False)
    assert count == 3, count
    (base / 'root-import-receipt.json').write_text(json.dumps(dict(report_sha256=report_sha,
        imported=count, rows=accepted, root_visual_review=True,
        method='Unchanged reuse_import check/place/write_school for two; separate exact edition manual identity for ReDroid; normal locks/backups.'), indent=2) + '\n')


if __name__ == '__main__':
    main()
