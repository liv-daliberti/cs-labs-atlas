"""Index all retained titles, DOIs and raw ORCIDs without granting identity."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import sqlite3
import tempfile
import zlib

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
from pihier.common import ndoi, norm_title

task = P.SCRATCH / 'michigan-stage5-close-20261209'
out = task / 'root' / ('corpus-' + os.environ['SLURM_JOB_ID'])
out.mkdir()
expected = json.loads((task / 'source-index-32795555/retained-receipt.json').read_text())


def stat(path):
    s = path.stat()
    return dict(bytes=s.st_size, modified_ns=s.st_mtime_ns)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def blocks(original, path, logical):
    if logical == 'openalex-sweep.sqlite':
        for year, page, compressed in original.execute('SELECT year,page,body FROM pages ORDER BY year,page'):
            body = json.loads(zlib.decompress(compressed))
            yield dict(source=str(path), kind='sweep', year=year, page=page,
                       compressed_sha256=hashlib.sha256(compressed).hexdigest()), body['results'] if isinstance(body, dict) else body
    else:
        for work, compressed in original.execute('SELECT id,body FROM works ORDER BY id'):
            yield dict(source=str(path), kind='pi_works', work=work,
                       compressed_sha256=hashlib.sha256(compressed).hexdigest()), [json.loads(zlib.decompress(compressed))]


def index():
    with tempfile.TemporaryDirectory(prefix='michigan-corpus-') as temporary:
        target = Path(temporary) / 'lookup.sqlite'
        db = sqlite3.connect(target)
        db.executescript('CREATE TABLE locations(id INTEGER PRIMARY KEY, location TEXT);'
                         'CREATE TABLE works(id INTEGER PRIMARY KEY,work TEXT,location INTEGER,ordinal INTEGER,title TEXT,doi TEXT,year INTEGER);'
                         'CREATE TABLE orcids(orcid TEXT,work_row INTEGER,position INTEGER);')
        sources = []
        total = 0
        for logical in ('openalex-sweep.sqlite', 'pi-works.sqlite'):
            path = P.data(logical, 'michigan')
            before = stat(path)
            prior = next(s for s in expected['sources'] if s['logical_name'] == logical)
            assert before == prior['signature'], ('Retained source changed', logical)
            original = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
            count = 0
            for location, works in blocks(original, path, logical):
                location_id = db.execute('INSERT INTO locations(location)VALUES(?)', (json.dumps(location),)).lastrowid
                for ordinal, work in enumerate(works):
                    row_id = db.execute('INSERT INTO works(work,location,ordinal,title,doi,year)VALUES(?,?,?,?,?,?)',
                                        (work['id'], location_id, ordinal, norm_title(work.get('title') or work.get('display_name')),
                                         ndoi(work.get('doi')), work.get('publication_year'))).lastrowid
                    for position, authorship in enumerate(work.get('authorships') or []):
                        orcid = (authorship.get('author') or {}).get('orcid')
                        if orcid:
                            db.execute('INSERT INTO orcids VALUES(?,?,?)', (orcid.rstrip('/').rsplit('/', 1)[-1], row_id, position))
                    count += 1
                    if count % 25000 == 0:
                        db.commit()
                        print('CORPUS_ROWS', logical, count, flush=True)
                db.commit()
            original.close()
            assert before == stat(path) and count == prior['rows'], ('Input drift', logical)
            sources.append(dict(logical_name=logical, path=str(path), signature=before, rows=count, unchanged=True))
            total += count
        db.executescript('CREATE INDEX title_lookup ON works(title);CREATE INDEX doi_lookup ON works(doi);CREATE INDEX orcid_lookup ON orcids(orcid);')
        assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        orcid_rows = db.execute('SELECT count(*)FROM orcids').fetchone()[0]
        assert db.execute('SELECT count(*)FROM works').fetchone()[0] == expected['total_retained_records'] == total
        db.close()
        destination = out / 'lookup.sqlite'
        shutil.copy2(target, destination)
        assert digest(destination) == digest(target)
        receipt = dict(school='michigan', sources=sources, total_retained_records=total,
                       indexed_orcid_authorships=orcid_rows, database=str(destination), database_sha256=digest(destination),
                       code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                       qualification='All retained versions indexed by title/DOI/ORCID without name filtering. No identity or date approval.')
        (out / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
        print('COMPLETE_CORPUS_LOOKUP_READY', out, total, orcid_rows, flush=True)


if __name__ == '__main__':
    index()
