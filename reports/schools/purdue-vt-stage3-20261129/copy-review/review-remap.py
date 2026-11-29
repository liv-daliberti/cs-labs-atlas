"""Review held local assets against other missing native papers, without import."""
import datetime
import hashlib
import json
import os
import re
import runpy
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path


def main():
    module = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'local-reuse' / 'reuse_import.py'))
    identity = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'identity_rule.py'))
    paths = module['F'].P
    out = Path(os.environ['REMAP_DATA'])
    out.mkdir(parents=True, exist_ok=True)
    for school in ('purdue', 'vt'):
        con = sqlite3.connect((paths.store(school) / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        measured = json.loads(paths.data('copies.json', school).read_text())
        held = {r['catalog'] for r in measured['papers'].values()
                if r.get('status') == 'identity_unconfirmed' and r.get('catalog')}
        missing = defaultdict(list)
        for key, row in measured['papers'].items():
            if row.get('status') not in module['LOCAL'] and row.get('catalog'):
                missing[row['catalog']].append(key)
        target_rows = module['catalog_rows'](school, missing)
        title_forms = {wid: module['F'].nt(r['title']) for wid, r in target_rows.items()}
        word_sets = {wid: {w for w in identity['norm_words'](r['title'])
                          if len(w) >= 3 and w not in identity['STOP']}
                     for wid, r in target_rows.items()}
        reviewed, accepted, seen = [], [], set()
        for source_id in sorted(held):
            work = con.execute('select * from works where id=?', (source_id,)).fetchone()
            if not work:
                continue
            work = dict(work)
            assets = [dict(a) for a in con.execute("select * from assets where work_id=? and kind='pdf'", (source_id,))]
            if work.get('file_path') and work.get('sha256'):
                assets.append(dict(path=work['file_path'], sha256=work['sha256']))
            for asset in assets:
                sig = (asset.get('path'), asset.get('sha256'))
                if sig in seen or not all(sig):
                    continue
                seen.add(sig)
                src = paths.store(school) / asset['path']
                record = dict(source_work_id=source_id, source_path=str(src), source_sha256=asset['sha256'],
                              original_title=work['title'], original_doi=work.get('doi'), candidates=[])
                if not src.is_file():
                    record['source_error'] = 'file missing'
                    reviewed.append(record)
                    continue
                with src.open('rb') as fh:
                    digest = hashlib.sha256()
                    for block in iter(lambda: fh.read(8 << 20), b''):
                        digest.update(block)
                if digest.hexdigest() != asset['sha256']:
                    record['source_error'] = 'source SHA differs from asset metadata'
                    reviewed.append(record)
                    continue
                p1 = identity['page_text'](src, 1, 1)
                p123 = identity['page_text'](src, 1, 3)
                (out / f"{asset['sha256']}-page1.txt").write_text(p1)
                flat = module['F'].nt(p123)
                words = set(identity['norm_words'](re.sub(r'\s+', ' ', p1)[:1500]))
                candidates = []
                for wid, row in target_rows.items():
                    if wid == source_id:
                        continue
                    title = title_forms[wid]
                    significant = word_sets[wid]
                    doi = str(row.get('doi') or '').lower()
                    exact = len(title) > 20 and title in flat
                    doi_hit = bool(doi and doi in p1.lower())
                    word_share = len(significant & words) / max(1, len(significant))
                    if exact or doi_hit or (len(significant) >= 4 and word_share >= 0.65):
                        candidates.append((not exact, not doi_hit, -word_share, wid))
                for _exact, _doi, _share, wid in sorted(candidates):
                    row = target_rows[wid]
                    first, authoritative = identity['first_author'](paths.CODE, school, wid, row['title'], row.get('doi'))
                    primary, primary_evidence = identity['judge'](p1, row['title'], first, row.get('doi'),
                                                               '', None, p12=p123,
                                                               author_authoritative=authoritative)
                    result = dict(target_work_id=wid, paper_keys=missing[wid], target_title=row['title'],
                                  target_doi=row.get('doi'), target_status=row['status'],
                                  page1_verdict=primary, page1_evidence=primary_evidence,
                                  first_author_authoritative=authoritative)
                    if primary != 'pass_title' or not authoritative:
                        result['outcome'] = 'held_primary_title_author_not_confirmed'
                        record['candidates'].append(result)
                        continue
                    try:
                        pages, ident, size = module['check'](school, row, src, asset['sha256'])
                        result.update(importer_identity=ident, pages=pages, bytes=size,
                                      outcome='positive_physical_identity')
                    except Exception as exc:
                        result.update(outcome='held', reason=str(exc))
                    record['candidates'].append(result)
                    if result['outcome'] == 'positive_physical_identity':
                        accepted.append(dict(school=school, source_work_id=source_id, source_path=str(src),
                                             source_sha256=asset['sha256'], **result))
                reviewed.append(record)
                # Each physical source is independently checkpointed; a restart
                # can re-evaluate it against the current still-missing targets.
                (out / f'remap-{school}.json').write_text(json.dumps(dict(
                    school=school, reviewed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    imports_performed=0, held_catalog_works=len(held), checked_assets=len(reviewed),
                    positive_target_works=len({r['target_work_id'] for r in accepted}),
                    accepted=accepted, rows=reviewed), ensure_ascii=False, indent=2) + '\n')
        con.close()
        print(json.dumps(dict(school=school, checked_assets=len(reviewed),
                              positive_target_works=len({r['target_work_id'] for r in accepted}),
                              outcomes=dict(Counter(c['outcome'] for r in reviewed for c in r['candidates'])))), flush=True)


if __name__ == '__main__':
    main()
