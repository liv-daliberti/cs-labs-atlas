"""Apply only a root-approved finite manifest of named, physically reviewed PDFs.

PREPARED ONLY by the source reviewer; root reviews the exact manifest SHA and runs
this adapter. Automatic identity rules and native/scientific metadata are never
changed. Queued copies first enter the ordinary backed-up reuse writer as PENDING;
existing review_identity.cmd_apply then confirms only the exact approved IDs/SHA.
Anonymous/blinded manuscripts, cover offsets and generic provider links are not
eligible. Use the complete named printed byline on physical page 1.
"""
import argparse
import datetime
import gzip
import hashlib
import importlib.util
import json
import os
import re
import runpy
import sqlite3
import tempfile
import unicodedata
from pathlib import Path

TAG = 'reviewed_full_title_complete_ordered_byline_edition'
ROOT_REVIEWER = 'codex-cambridge-stage3-stage5-1129'
COPY_FIELDS = {'status', 'file_path', 'sha256', 'byte_count', 'pages',
               'download_url', 'downloaded_at', 'identity_check'}
IDENTITY_FIELDS = ('title', 'doi', 'year', 'byline')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bound_file(path, expected):
    assert re.fullmatch(r'[0-9a-f]{64}', expected), 'Invalid explicit SHA256'
    path = Path(path)
    assert path.is_file() and digest(path) == expected, ('Changed proof', str(path))
    return path


def compact(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z]', '', text)


def person_key(name):
    # Native may use "Family, Given"; this is formatting, never a name merge.
    name = name.split(';', 1)[0]
    if ',' in name:
        family, given = name.split(',', 1)
        name = given + ' ' + family
    return compact(name)


def read_catalog(store, work_id):
    with sqlite3.connect((store / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        row = db.execute('select * from works where id=?', (work_id,)).fetchone()
        assert row is not None, work_id
        return dict(row)


def named_byline_guard(item, approval):
    evidence = item['manual_source_evidence']
    actual = evidence.get('actual_ordered_titlepage_byline',
                          evidence.get('actual_full_ordered_author_byline'))
    stated_native = evidence.get('native_ordered_byline',
                                 evidence.get('native_full_ordered_byline'))
    native = item['native']['byline']
    assert isinstance(actual, list) and len(actual) == len(native) > 0
    assert stated_native == native
    variants = approval.get('byline_variant_approvals', {}).get(item['work_id'], [])
    used = []
    for index, (printed, admitted) in enumerate(zip(actual, native), 1):
        assert printed.strip() and admitted.strip()
        if person_key(printed) == person_key(admitted):
            continue
        matches = [v for v in variants if v['position_1based'] == index and
                   v['native'] == admitted and v['actual'] == printed]
        assert len(matches) == 1, ('Unapproved named byline difference', item['work_id'], index)
        variant = matches[0]
        # This exact institutional identifier bridge is individually approved;
        # it cannot act as a reusable alias/global person-merge rule.
        assert index == 3 and admitted == 'Moy Yuan' and printed == 'Zhangdie Yuan'
        bridge = evidence['third_author_identity_bridge']
        assert bridge['native_spelling'] == admitted and bridge['pdf_spelling'] == printed
        assert bridge['common_institutional_crsid'] == 'zy317'
        assert bridge['common_profile_url'] == 'https://www.cst.cam.ac.uk/people/zy317'
        path = bound_file(variant['receipt_path'], variant['receipt_sha256'])
        assert str(path) == bridge['source_receipt_path']
        assert variant['receipt_sha256'] == bridge['source_receipt_sha256']
        body = path.read_text()
        assert 'Moy Yuan' in body and 'Zhangdie Yuan' in body and 'zy317' in body
        originals = bridge['official_original_source_rows']
        assert originals
        for original in originals:
            path = bound_file(original['retained_original_path'], original['source_sha256'])
            assert original['http_status'] == 200
            original_bytes = path.read_bytes()
            decoded_original = gzip.decompress(original_bytes) if original_bytes.startswith(b'\x1f\x8b') else original_bytes
            assert b'/people/zy317' in decoded_original
        used.append(variant)
    assert len(used) == len(variants), 'Unused byline approval is not permitted'
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--sha256', required=True, help='Root-approved exact complete manifest SHA256')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report_path = bound_file(args.report, args.sha256)
    report = json.loads(report_path.read_text())
    approval = report['manual_approval']
    assert approval['approved_by'] == ROOT_REVIEWER
    assert approval['decision'] == TAG
    cases = report['proposals']
    ids = [item['work_id'] for item in cases]
    assert cases and len(ids) == len(set(ids))
    assert sorted(approval['work_ids']) == sorted(ids)
    assert len(approval['work_ids']) == len(set(approval['work_ids']))
    assert not args.out.exists(), 'A fresh output directory is required'
    receipts = report['source_receipts']
    assert receipts, 'The original immutable independent source packet must be bound'
    for receipt in receipts:
        bound_file(receipt['path'], receipt['sha256'])

    ft = Path(os.environ['CS_ATLAS_FULLTEXT_PUSH'])
    reuse = runpy.run_path(str(ft / 'local-reuse/reuse_import.py'))
    F, P = reuse['F'], reuse['F'].P
    spec = importlib.util.spec_from_file_location('_manual_copy_review_identity', ft / 'review_identity.py')
    RI = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RI)
    rule = runpy.run_path(str(ft / 'identity_rule.py'))
    import collect_princeton_fulltext as collector
    store = P.store('cambridge')
    assert (F.FT / 'cambridge').resolve() == store.resolve()
    assert (RI.STORES / 'cambridge').resolve() == store.resolve()  # route-ok: verify the legacy cmd_apply writer's actual STORES join equals atlas_paths.store before allowing a write
    os.environ['COPY_QUALITY_CACHE_DIR'] = str(P.SCRATCH / 'cambridge-stage3-stage5-20261129/copy-apply-quality')
    current_native = P.data('lab_papers.jsonl.gz', 'cambridge')
    native_before = digest(current_native)
    by_key = {}
    for line in gzip.decompress(current_native.read_bytes()).splitlines():
        native = json.loads(line)
        by_key.setdefault(native['work'] or native['oa'], []).append(native)
    validated = []
    native_sources = {}
    for item in cases:
        assert item['school'] == 'cambridge'
        work_id, key = item['work_id'], item['paper_key']
        assert key in by_key and key.rsplit('/', 1)[-1] == work_id.rsplit('_oa_', 1)[-1]
        native = item['native']
        assert any(all(row.get(field) == native.get(field) for field in IDENTITY_FIELDS)
                   for row in by_key[key]), ('Current native identity changed', work_id)
        path = item.get('native_source_path', report.get('native_source_path'))
        sha = item.get('native_source_sha256', report.get('native_source_sha256'))
        source_path = bound_file(path, sha)
        if str(source_path) not in native_sources:
            native_sources[str(source_path)] = gzip.decompress(source_path.read_bytes()).splitlines(keepends=True)
        lines = [line for line in native_sources[str(source_path)] if
                 hashlib.sha256(line).hexdigest() == item['native_record_line_sha256_including_lf']]
        assert len(lines) == 1 and json.loads(lines[0]) == native
        row = read_catalog(store, work_id)
        expected = item.get('target_catalog', item.get('catalog_before'))
        assert expected and all(row.get(field) == value for field, value in expected.items()
                                if field not in COPY_FIELDS), ('Catalog metadata changed', work_id)
        assert row['title'] == native['title'] and F.ndoi(row['doi']) == F.ndoi(native.get('doi'))
        assert row['year'] == native['year']
        pdf = bound_file(item['source_path'], item['source_sha256'])
        assert pdf.stat().st_size == item['bytes']
        assert item['quality']['ok'] and F.CQ.file_quality(pdf, 'pdf')['ok']
        with tempfile.TemporaryDirectory() as temporary:
            pages = collector.validate_pdf(pdf.read_bytes(), Path(temporary) / 'complete.pdf')
        assert pages == item['pages']
        evidence = item['manual_source_evidence']
        actual = named_byline_guard(item, approval)
        if evidence.get('source_sha256'):
            assert evidence['source_sha256'] == item['source_sha256']
        image_path = evidence.get('titlepage_image', item.get('page1_image'))
        image_sha = evidence.get('titlepage_image_sha256', evidence.get('actual_titlepage_image_sha256'))
        bound_file(image_path, image_sha)
        assert evidence.get('actual_titlepage_visually_read') or item.get('physical_review')
        if evidence.get('full_layout_text_path'):
            bound_file(evidence['full_layout_text_path'], evidence['full_layout_text_sha256'])
        p1, front = rule['page_text'](pdf, 1, 1), rule['page_text'](pdf, 1, 3)
        last = rule['page_text'](pdf, pages, pages)
        assert len(p1) > 200 and len(last.strip()) > 80
        assert compact(native['title']) in compact(p1), ('Exact printed title missing', work_id)
        assert all(person_key(name) in compact(p1) for name in actual), ('Printed named page1 author missing', work_id)
        if approval.get('byline_variant_approvals', {}).get(work_id):
            assert 'zy317' in p1 and 'cam.ac.uk' in p1
        recorded_last = evidence.get('last_page_literal_text', evidence.get('actual_last_page_literal_text'))
        assert recorded_last and len(compact(recorded_last)) > 80 and compact(recorded_last) in compact(last), ('Final extent proof changed', work_id)
        first, authoritative = rule['first_author'](F.SCHOOLS, 'cambridge', work_id, row['title'], row['doi'],
            graph_json=row.get('graph_json'), catalog=store / 'catalog.sqlite')
        assert authoritative and first == rule['fam'](native['byline'][0])
        original_rule = item.get('original_rule', item.get('rule'))
        assert original_rule and original_rule[0] == 'undecided'
        mapped = item.get('mapped_arxiv', original_rule[1].get('arxiv_mapped'))
        fresh_rule = rule['judge'](p1, row['title'], first, row['doi'], (item.get('source') or {}).get('download_url'),
            mapped, p12=front, author_authoritative=True)
        assert fresh_rule[0] == 'undecided', ('Automatic verdict changed; use its ordinary path', work_id)
        assert fresh_rule[1]['first_author'] == original_rule[1]['first_author']
        assert fresh_rule[1].get('title_words_found', 0) == 1.0
        assert evidence.get('outcome', '').startswith('manual_exact_title') or evidence.get('edition')
        legacy_error = None
        try:
            legacy_pages, legacy_identity, size = reuse['check']('cambridge', row, pdf, item['source_sha256'])
            assert (legacy_pages, size) == (pages, item['bytes'])
        except ValueError as error:
            assert str(error) == 'identity not positive: ' + RI.PENDING
            legacy_identity, legacy_error = RI.PENDING, str(error)
        already_confirmed = row['status'] == 'downloaded' and row['identity_check'] == TAG
        if row['status'] in reuse['LOCAL']:
            assert row['status'] == 'downloaded' and row['sha256'] == item['source_sha256']
            assert row['identity_check'] in (RI.PENDING, TAG)
            assert row['file_path'] and digest(store / row['file_path']) == item['source_sha256']
        else:
            assert all(row.get(field) == value for field, value in expected.items()), ('Catalog state changed', work_id)
        validated.append(dict(item=item, before=row, native=native, pages=pages, pdf=pdf,
            original_rule=original_rule, fresh_rule=fresh_rule, legacy_identity=legacy_identity,
            legacy_error=legacy_error, already_confirmed=already_confirmed))

    # All source/native/catalog/PDF/printed-name/image guards pass before any write.
    args.out.mkdir(parents=True, exist_ok=False)
    pending, scores = [], []
    for value in validated:
        item, before = value['item'], value['before']
        if value['already_confirmed']:
            continue
        relative = 'objects/' + item['source_sha256'] + '.pdf'
        if before['status'] not in reuse['LOCAL']:
            destination = store / relative
            placed = reuse['place'](value['pdf'], destination, item['source_sha256'])
            assert digest(destination) == item['source_sha256']
            pending.append(dict(work_id=item['work_id'], src_path=str(value['pdf']), sha256=item['source_sha256'],
                origin='explicit_root_reviewed_named_full_pdf', rule=TAG, placed=placed, pages=value['pages'],
                identity=RI.PENDING, bytes=item['bytes'], file_path=relative,
                detail=dict(manifest=str(report_path), manifest_sha256=args.sha256,
                    explicit_root_manual_approval=approval, original_automatic_rule=value['original_rule'],
                    fresh_unchanged_automatic_rule=value['fresh_rule'], legacy_importer_identity=value['legacy_identity'],
                    legacy_importer_error=value['legacy_error'], manual_source_evidence=item['manual_source_evidence'],
                    source=item.get('source'), native=value['native'])))
    stamp = 'cambridge-manual-' + args.sha256[:12] + '-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')
    staged = reuse['write_school']('cambridge', pending, stamp, False)
    assert staged == len(pending)
    for value in validated:
        item = value['item']
        now = read_catalog(store, item['work_id'])
        assert all(now.get(field) == val for field, val in value['before'].items() if field not in COPY_FIELDS)
        assert now['status'] == 'downloaded' and now['sha256'] == item['source_sha256']
        if value['already_confirmed']:
            continue
        assert now['identity_check'] == RI.PENDING
        norm_title = ' '.join(RI.words(now['title']))
        norm_head = ' '.join(RI.words(rule['page_text'](value['pdf'], 1, 1))[:400])
        scores.append(dict(id=item['work_id'], verdict='confirm', sha256=item['source_sha256'], new_identity=TAG,
            reason='Explicit root SHA-approved exact named physical-page1 title/full ordered byline/edition/full-extent review. '
                'Manifest SHA256=' + args.sha256 + '; original automatic verdict remains ' +
                json.dumps(value['original_rule'], ensure_ascii=False) + '; no automatic rule or native metadata change. '
                'Manual source proof=' + json.dumps(item['manual_source_evidence'], ensure_ascii=False),
            download_url=now['download_url'], fuzz1=RI.fuzz.partial_ratio(norm_title, norm_head) if norm_head else 0,
            recall1=value['fresh_rule'][1].get('title_words_found', 0),
            author_hits1=[value['fresh_rule'][1]['first_author']] if value['fresh_rule'][1].get('author_on_page1') else []))
    RI.OUT = args.out
    (args.out / 'scores-cambridge.jsonl').write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in scores))
    if scores:
        F.backup_catalog(store, 'before-cambridge-explicit-manual-copy-identities')
        with F.catalog_lock(store):
            RI.cmd_apply('cambridge', only_ids={row['id'] for row in scores})
    for value in validated:
        item = value['item']
        now = read_catalog(store, item['work_id'])
        assert now['status'] == 'downloaded' and now['sha256'] == item['source_sha256'] and now['identity_check'] == TAG
        assert all(now.get(field) == val for field, val in value['before'].items() if field not in COPY_FIELDS)
        with sqlite3.connect((store / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True) as db:
            assert db.execute("select 1 from assets where work_id=? and kind='pdf' and sha256=? and identity_check=?",
                (item['work_id'], item['source_sha256'], TAG)).fetchone()
    assert digest(current_native) == native_before
    receipt = dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(), report=str(report_path),
        report_sha256=args.sha256, explicit_root_approval=approval, staged_pending=staged,
        confirmed=[row['id'] for row in scores], already_confirmed=[v['item']['work_id'] for v in validated if v['already_confirmed']],
        original_and_fresh_automatic_verdicts=[dict(id=v['item']['work_id'], original=v['original_rule'], fresh=v['fresh_rule'],
            legacy_identity=v['legacy_identity'], legacy_error=v['legacy_error']) for v in validated],
        native_sha256_unchanged=native_before, metadata_unchanged=True,
        method='Ordinary backed-up local-reuse.write_school staging as RI.PENDING, then backed-up catalog-locked RI.cmd_apply exact scoped IDs/SHA',
        automatic_rules_changed=False, native_or_scientific_writes=0)
    (args.out / 'apply-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print('Confirmed', len(scores), 'explicitly approved complete named PDFs; staged', staged, 'through ordinary writers.')


if __name__ == '__main__':
    main()
