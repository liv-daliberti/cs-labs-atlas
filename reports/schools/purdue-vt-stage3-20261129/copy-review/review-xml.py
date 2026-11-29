"""Read-only same-DOI XML asset reuse review for missing Purdue/VT papers."""
import datetime
import hashlib
import json
import os
import runpy
import sqlite3
from collections import defaultdict
from pathlib import Path


def metadata(etree, raw):
    root = etree.fromstring(raw, parser=etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))

    def local(el):
        return etree.QName(el).localname if isinstance(el.tag, str) else ''

    def text(el):
        return ' '.join(''.join(el.itertext()).split())

    article = next((el for el in root.iter() if local(el) == 'article-meta'), None)
    if article is not None:
        titles = [text(el) for el in article.iter() if local(el) == 'article-title']
        dois = [text(el) for el in article.iter() if local(el) == 'article-id'
                and (el.get('pub-id-type') or '').lower() == 'doi']
        author = next((el for el in article.iter() if local(el) == 'contrib'
                       and (el.get('contrib-type') or '').lower() == 'author'), None)
        surname = next((text(el) for el in author.iter() if local(el) == 'surname'), '') if author is not None else ''
        return dict(format='jats', titles=titles, own_dois=dois, first_author_surname=surname)
    header = next((el for el in root.iter() if local(el) == 'teiHeader'), None)
    if header is not None:
        analytic = next((el for el in header.iter() if local(el) == 'analytic'), None)
        if analytic is not None:
            titles = [text(el) for el in analytic if local(el) == 'title']
            author = next((el for el in analytic if local(el) == 'author'), None)
            surname = next((text(el) for el in author.iter() if local(el) == 'surname'), '') if author is not None else ''
            dois = [text(el) for el in header.iter() if local(el) == 'idno'
                    and (el.get('type') or '').lower() == 'doi']
            return dict(format='tei', titles=titles, own_dois=dois, first_author_surname=surname)
    return dict(format='unsupported', titles=[], own_dois=[], first_author_surname='')


def main():
    source_code = Path(os.environ['CS_ATLAS_FULLTEXT_PUSH'])
    module = runpy.run_path(str(source_code / 'local-reuse' / 'reuse_import.py'))
    identity = runpy.run_path(str(source_code / 'identity_rule.py'))
    ftp = module['F']
    paths = ftp.P
    out = Path(os.environ['XML_REVIEW_DATA'])
    out.mkdir(parents=True, exist_ok=True)
    targets = defaultdict(list)
    for school in ('purdue', 'vt'):
        copies = json.loads(paths.data('copies.json', school).read_text())
        native = ftp.lab_papers(school)
        missing = defaultdict(list)
        for key, row in copies['papers'].items():
            if key in native and row.get('status') not in module['LOCAL'] and row.get('catalog'):
                missing[row['catalog']].append(key)
        for wid, row in module['catalog_rows'](school, missing).items():
            doi = ftp.ndoi(row.get('doi'))
            if doi:
                first, authoritative = identity['first_author'](paths.CODE, school, wid, row['title'], row.get('doi'))
                targets[doi].append(dict(school=school, work_id=wid, title=row['title'], doi=doi,
                                         paper_keys=missing[wid], first_author=first,
                                         first_author_authoritative=authoritative, status=row['status']))
    accepted, held, scanned = [], [], []
    for school in sorted(p.name for p in ftp.FT.iterdir() if p.is_dir() and (paths.store(p.name) / 'catalog.sqlite').is_file()):
        con = sqlite3.connect((paths.store(school) / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        source_rows = [(wid, doi, title) for wid, doi, title, status in ftp.works_rows(con, 'id,doi,title,status')
                       if status == 'fulltext_xml' and ftp.ndoi(doi) in targets]
        checked = 0
        for wid, doi, source_title in source_rows:
            for asset_row in con.execute("select * from assets where work_id=? and kind='xml'", (wid,)).fetchall():
                asset = dict(asset_row)
                src = paths.store(school) / (asset.get('path') or '')
                evidence = dict(source_school=school, source_work_id=wid, source_catalog_title=source_title,
                                source_asset={k: asset.get(k) for k in ('kind', 'url', 'path', 'sha256', 'bytes', 'version', 'license', 'metadata_source', 'downloaded_at', 'identity_check')},
                                source_path=str(src))
                checked += 1
                if not src.is_file() or not src.resolve().is_relative_to(paths.store(school).resolve()):
                    held.append(dict(evidence, reason='source XML absent or outside its store'))
                    continue
                raw = src.read_bytes()
                digest = hashlib.sha256(raw).hexdigest()
                if digest != asset.get('sha256') or len(raw) != asset.get('bytes'):
                    held.append(dict(evidence, reason='XML asset SHA/size mismatch'))
                    continue
                quality = ftp.CQ.xml_quality(raw)
                if not quality.get('ok'):
                    held.append(dict(evidence, reason='XML body fails current copy-quality guard', quality=quality))
                    continue
                try:
                    own = metadata(ftp.CQ.ET, raw)
                except Exception as exc:
                    held.append(dict(evidence, reason='XML metadata unreadable: ' + str(exc)))
                    continue
                source_dois = {ftp.ndoi(d) for d in own['own_dois']}
                for target in targets[ftp.ndoi(doi)]:
                    if target['school'] == school and target['work_id'] == wid:
                        continue
                    proof = dict(evidence, target=target, metadata=own, quality=quality)
                    if target['doi'] not in source_dois:
                        held.append(dict(proof, reason='target DOI absent from XML own article metadata'))
                        continue
                    first = identity['fam'](own['first_author_surname'])
                    if not target['first_author_authoritative'] or not first or first != target['first_author']:
                        held.append(dict(proof, reason='XML first author differs or native first author is unproven'))
                        continue
                    title_ok = any(ftp.nt(t) == ftp.nt(target['title']) or identity['own_doi_title_ok'](target['doi'], target['title'], t)
                                   for t in own['titles'] if len(ftp.nt(t)) >= 20)
                    if not title_ok:
                        held.append(dict(proof, reason='XML own title does not confirm target title'))
                        continue
                    if not asset.get('identity_check') or asset['identity_check'] == identity['PENDING']:
                        held.append(dict(proof, reason='XML asset own identity remains unconfirmed'))
                        continue
                    accepted.append(dict(proof, outcome='positive_XML_metadata_identity_and_substantive_body',
                                         actual_sha256=digest, actual_bytes=len(raw)))
        con.close()
        scanned.append(dict(school=school, matching_xml_work_rows=len(source_rows), checked_xml_assets=checked))
        doc = dict(reviewed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), imports_performed=0,
                   source_catalogs_scanned=scanned, accepted=accepted, held=held,
                   unique_eligible_targets=len({(r['target']['school'], r['target']['work_id']) for r in accepted}))
        (out / 'xml-review.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(dict(school=school, matching_xml_work_rows=len(source_rows), checked_xml_assets=checked,
                              unique_eligible_targets=doc['unique_eligible_targets'])), flush=True)


if __name__ == '__main__':
    main()
