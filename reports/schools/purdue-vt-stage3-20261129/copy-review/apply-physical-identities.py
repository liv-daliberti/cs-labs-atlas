"""Apply only the nine independently and visually reviewed exact-work PDF attestations."""
import gzip
import hashlib
import importlib.util
import json
import os
import runpy
import sqlite3
from pathlib import Path


def main():
    code = Path(os.environ['CS_ATLAS_FULLTEXT_PUSH'])
    boot = runpy.run_path(str(code / 'local-reuse/reuse_import.py'))
    F = boot['F']
    spec = importlib.util.spec_from_file_location('reviewed_manual_identity', code / 'review_identity.py')
    RI = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RI)
    rule = runpy.run_path(str(code / 'identity_rule.py'))
    report_path = Path(os.environ['PHYSICAL_IDENTITY_REPORT'])
    report_bytes = report_path.read_bytes()
    assert hashlib.sha256(report_bytes).hexdigest() == 'a3c67bea99dbc4f724799a0ab37f92015ba1796d57b26218587b2202c634dda5'
    report = json.loads(report_bytes)
    assert len(report['positives']) == 9 and report['recommendations']['remaining_held'] == 74
    output = Path(os.environ['PHYSICAL_IDENTITY_OUT'])
    output.mkdir(parents=True, exist_ok=True)
    scores = {}
    for receipt in report['source_receipts']:
        assert hashlib.sha256(Path(receipt['path']).read_bytes()).hexdigest() == receipt['sha256']
    for fix in report['positives']:
        school, work_id = fix['school'], fix['work_id']
        store = F.P.store(school)
        assert (RI.STORES / school).resolve() == store.resolve()  # route-ok: Assert the existing review_identity legacy API agrees with P.store; all task paths use the helper.
        pdf = Path(fix['source_path'])
        assert pdf.resolve().is_relative_to(store.resolve())
        original = pdf.read_bytes()
        assert hashlib.sha256(original).hexdigest() == fix['source_sha256'] and len(original) == fix['bytes']
        assert fix['quality']['ok'] and fix['first_author_authoritative']
        quality = F.CQ.file_quality(pdf, 'pdf', store)
        assert quality['ok'] and quality['actual_sha256'] == fix['source_sha256']
        for image in fix['rendered_receipts']:
            assert hashlib.sha256(Path(image['path']).read_bytes()).hexdigest() == image['sha256']
        native = fix['native_first_author']
        assert hashlib.sha256(Path(native['source']['path']).read_bytes()).hexdigest() == native['source']['sha256']
        lines = gzip.decompress(Path(native['source']['path']).read_bytes()).splitlines(keepends=True)
        line = next(x for x in lines if hashlib.sha256(x).hexdigest() == native['record_line_sha256'])
        record = json.loads(line)
        assert record['oa'].rsplit('/', 1)[-1] == work_id.rsplit('_oa_', 1)[-1]
        # The exact native OpenAlex record can omit its DOI. Never borrow a
        # byline from a DOI sibling, and reject any positive native DOI conflict.
        assert not F.ndoi(record.get('doi')) or F.ndoi(record['doi']) == F.ndoi(fix['catalog_doi'])
        con = sqlite3.connect((store / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        current = dict(con.execute('select * from works where id=?', (work_id,)).fetchone())
        con.close()
        assert current['identity_check'] == RI.PENDING and current['status'] == 'downloaded'
        assert current['sha256'] == fix['source_sha256'] and current['title'] == fix['catalog_title']
        assert F.ndoi(current['doi']) == F.ndoi(fix['catalog_doi'])
        first, authoritative = rule['first_author'](F.SCHOOLS, school, work_id, current['title'], current['doi'],
            graph_json=current.get('graph_json'), catalog=store / 'catalog.sqlite')
        assert authoritative and first == rule['fam'](native['first_author'])
        p1 = RI.pdftext(pdf, 1, 1)
        verdict, evidence = rule['judge'](p1, current['title'], first, current['doi'], current['download_url'], None,
            p12=RI.pdftext(pdf, 1, 2), author_authoritative=True)
        # These numeric fields describe unmodified PDF-page-1 extraction only.
        # The decision below is explicitly a reviewed physical edition attestation,
        # not a fabricated automatic page-1 or arXiv-mapping result.
        norm_title = ' '.join(RI.words(current['title']))
        norm_head = ' '.join(RI.words(p1)[:400])
        score = dict(id=work_id, verdict='confirm', sha256=fix['source_sha256'],
            new_identity='reviewed_exact_work_title_author_edition_20261129',
            reason='Independent physical review plus root visual title-page review; ' + fix['physical_review']['basis'] +
                   ' Edition: ' + fix['physical_review']['edition'] + ' PDF SHA256=' + fix['source_sha256'] +
                   '; decision receipt SHA256=' + hashlib.sha256(report_bytes).hexdigest() +
                   '; automatic original-page-1 verdict=' + verdict + '. No automated threshold or edition rule changed.',
            download_url=current['download_url'], fuzz1=RI.fuzz.partial_ratio(norm_title, norm_head) if norm_head else 0,
            recall1=evidence.get('title_words_found', 0), author_hits1=[first] if evidence.get('author_on_page1') else [])
        scores.setdefault(school, []).append(score)
    RI.OUT = output
    for school, rows in scores.items():
        (output / f'scores-{school}.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in rows))
        store = F.P.store(school)
        F.backup_catalog(store, 'before-reviewed-physical-identities')
        with F.catalog_lock(store):
            RI.cmd_apply(school, only_ids={x['id'] for x in rows})
        con = sqlite3.connect((store / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
        for row in rows:
            current = con.execute('select identity_check,sha256 from works where id=?', (row['id'],)).fetchone()
            assert current == (row['new_identity'], row['sha256']), row['id']
            assert con.execute("select 1 from assets where work_id=? and kind='pdf' and sha256=? and identity_check=?",
                               (row['id'], row['sha256'], row['new_identity'])).fetchone()
        con.close()
    (output / 'apply-receipt.json').write_text(json.dumps(dict(report_sha256=hashlib.sha256(report_bytes).hexdigest(),
        method='Existing review_identity.cmd_apply, exact scoped IDs, SHA/state guards, collector locks and backups',
        new_identity='reviewed_exact_work_title_author_edition_20261129',
        reviewed_by=['codex-purdue-campus-second-look-1129', 'codex-purdue-vt-stage3-1129'],
        confirmed_candidates={s: [r['id'] for r in rows] for s, rows in scores.items()}), indent=1) + '\n')


if __name__ == '__main__':
    main()
