"""Resolve exact primary citations or personal ORCIDs to saved original records."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import zlib

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
from pihier.common import ndoi, norm_title


def lookup(database, *, title=None, doi=None, orcid=None):
    assert sum(bool(v) for v in (title, doi, orcid)) == 1, 'Use one exact discovery query'
    with sqlite3.connect(Path(database).resolve().as_uri() + '?mode=ro', uri=True) as index:
        if title:
            assert len(norm_title(title)) >= 20, 'A short generic title is not an exact discovery query'
            where, value = 'w.title=?', norm_title(title)
        elif doi:
            where, value = 'w.doi=?', ndoi(doi)
        else:
            where, value = 'w.id IN(SELECT work_row FROM orcids WHERE orcid=?)', orcid.rstrip('/').rsplit('/', 1)[-1]
        rows = index.execute('SELECT w.work,w.ordinal,w.title,w.doi,l.location FROM works w JOIN locations l ON l.id=w.location WHERE ' + where + ' ORDER BY w.id', (value,)).fetchall()
    results, cached = [], collections.OrderedDict()
    for work_id, ordinal, expected_title, expected_doi, loc in rows:
        location = json.loads(loc)
        key = json.dumps(location, sort_keys=True)
        if key not in cached:
            with sqlite3.connect(Path(location['source']).resolve().as_uri() + '?mode=ro', uri=True) as original:
                if location['kind'] == 'sweep':
                    found = original.execute('SELECT body FROM pages WHERE year=?AND page=?', (location['year'], location['page'])).fetchall()
                else:
                    found = original.execute('SELECT body FROM works WHERE id=?', (location['work'],)).fetchall()
            assert len(found) == 1
            compressed = found[0][0]
            assert hashlib.sha256(compressed).hexdigest() == location['compressed_sha256'], 'Original source version changed'
            payload = json.loads(zlib.decompress(compressed))
            cached[key] = ([payload] if location['kind'] == 'pi_works' else payload['results'] if isinstance(payload, dict) else payload)
            if len(cached) > 8:
                cached.popitem(last=False)
        cached.move_to_end(key)
        work = cached[key][ordinal]
        assert work['id'] == work_id and norm_title(work.get('title') or work.get('display_name')) == expected_title and ndoi(work.get('doi')) == expected_doi
        positions = [i for i, a in enumerate(work.get('authorships') or []) if str((a.get('author') or {}).get('orcid') or '').rstrip('/').rsplit('/', 1)[-1] == value] if orcid else []
        results.append(dict(location=location, original_ordinal=ordinal, matching_orcid_positions=positions, original_work=work))
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', required=True, type=Path)
    query = parser.add_mutually_exclusive_group(required=True)
    query.add_argument('--title')
    query.add_argument('--doi')
    query.add_argument('--orcid')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    assert not args.out.exists()
    rows = lookup(args.database, title=args.title, doi=args.doi, orcid=args.orcid)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    print('ORIGINAL_RECORD_MATCHES', len(rows), args.out, flush=True)
