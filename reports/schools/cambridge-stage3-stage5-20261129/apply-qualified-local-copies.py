"""Import a finite reviewed PDF proposal through the unchanged local-reuse writer."""
import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('proposal', type=Path)
parser.add_argument('--sha256', required=True)
parser.add_argument('--collector-identity', action='store_true', help='Use the unchanged collector identity rule for a physically reviewed title variant when the older literal-title local importer holds it')
a = parser.parse_args()
assert hashlib.sha256(a.proposal.read_bytes()).hexdigest() == a.sha256
proposal = json.loads(a.proposal.read_text())
ft = Path(os.environ['CS_ATLAS_FULLTEXT_PUSH'])
reuse = runpy.run_path(str(ft / 'local-reuse/reuse_import.py'))
F = reuse['F']
P = F.P
rule = runpy.run_path(str(ft / 'identity_rule.py'))
base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
os.environ['COPY_QUALITY_CACHE_DIR'] = str(base / 'copy-apply-quality')
current = [json.loads(line) for line in gzip.open(P.data('lab_papers.jsonl.gz', 'cambridge'), 'rt')]
by_key = {r['work'] or r['oa']: r for r in current}
output = base / 'qualified-copy-imports' / (a.sha256 + '.json')
output.parent.mkdir(exist_ok=True)
assert not output.exists()
accepted, skipped = [], []
with sqlite3.connect((P.store('cambridge') / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True) as db:
    db.row_factory = sqlite3.Row
    for item in proposal['positives']:
        native = by_key[item['paper_key']]
        assert all(native.get(k) == item['native'].get(k) for k in ('title', 'doi', 'year', 'byline'))
        row = dict(db.execute('select * from works where id=?', (item['work_id'],)).fetchone())
        assert all(row.get(k) == item['target_catalog'].get(k) for k in ('title', 'doi', 'year'))
        if row['status'] in reuse['LOCAL']:
            skipped.append(item['work_id'])
            continue
        src = Path(item['source_path'])
        sha = item['source_sha256']
        assert hashlib.sha256(src.read_bytes()).hexdigest() == sha
        first = rule['fam'](native['byline'][0])
        p1 = rule['page_text'](src, 1, 1)
        front = rule['page_text'](src, 1, 3)
        decision = rule['judge'](p1, native['title'], first, native.get('doi'), '', None,
                                 p12=front, author_authoritative=True)
        assert decision[0] in ('pass_title', 'pass_arxiv'), (item['work_id'], decision)
        legacy_error = None
        try:
            pages, identity, size = reuse['check']('cambridge', row, src, sha)
        except ValueError as exc:
            assert a.collector_identity and str(exc) == 'identity not positive: provider_link_only_review_pending'
            import collect_princeton_fulltext as collector
            with tempfile.TemporaryDirectory() as directory:
                pages = collector.validate_pdf(src.read_bytes(), Path(directory) / 'copy.pdf')
            assert F.CQ.file_quality(src, 'pdf')['ok']
            identity = rule['TAGS'][decision[0]]
            size = src.stat().st_size
            legacy_error = str(exc)
        relative = 'objects/' + sha + '.pdf'
        destination = P.store('cambridge') / relative
        placed = reuse['place'](src, destination, sha)
        accepted.append(dict(work_id=item['work_id'], src_path=str(src), sha256=sha, origin=item['origin'],
            rule='reviewed_exact_native_title_byline_and_complete_edition', placed=placed,
            pages=pages, identity=identity, bytes=size, file_path=relative,
            detail=dict(proposal=str(a.proposal), proposal_sha256=a.sha256, native=native,
                        first_author_rule=decision, legacy_local_importer_error=legacy_error,
                        physical_review=item['physical_review'], observed_edition=item.get('edition_metadata_required'),
                        source_version_as_listed=(item.get('source') or {}).get('version'))))
stamp = 'cambridge-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')
count = reuse['write_school']('cambridge', accepted, stamp, False)
output.write_text(json.dumps(dict(imported=count, already_local=skipped, proposal_sha256=a.sha256,
    accepted=accepted), indent=2, ensure_ascii=False) + '\n')
print(output, count)
