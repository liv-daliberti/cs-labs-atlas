"""Retain all local DBLP person candidates for UESTC's remaining source class.

Pinyin matches are discovery leads only. Every homonym, affiliation note and
literal homepage URL survives; no identifier, ORCID, alias or paper is admitted.
"""
import argparse
import collections
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--board', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    tools = Path(os.environ['CS_ATLAS_TOOLS'])
    spec = importlib.util.spec_from_file_location('school_web', tools / 'school_web.py')
    bootstrap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bootstrap)
    import atlas_paths as P
    import dblp_dump_persons as D
    import dblp_pinyin_binding_school as B
    import school_config as S

    board = json.loads(args.board.read_text())
    keys = collections.defaultdict(set)
    for case in board['cases']:
        name = case['pi']
        terms = B.keys_of(name) if B.HAN.fullmatch(name) else B.name_keys(name)
        if not B.HAN.fullmatch(name):
            terms |= {B.fold(''.join(reversed(name.split())))}
        for term in terms:
            keys[term].add(name)
    args.output.mkdir(parents=True, exist_ok=False)
    database = sqlite3.connect(args.output / 'originals.sqlite')
    database.execute('create table person_sources (pid text primary key, source_sha256 text, xml_body text, parsed_json text)')
    candidates = collections.defaultdict(list)
    affiliations = S.aff_rx('uestc')
    original = P.DBLP_DUMP_XML.stat()
    total, matches = 0, 0
    for kind, key, body in D.records():
        if kind != 'www' or not key.startswith('homepages/'):
            continue
        total += 1
        names = [D.text(value) for _, value in D.AUTH.findall(body)]
        hit = {person for name in names for term in B.name_keys(name) for person in keys.get(term, ())}
        if not hit:
            continue
        digest = hashlib.sha256(body.encode()).hexdigest()
        notes = [dict(kind=kind, text=D.text(value)) for kind, value in D.NOTE.findall(body)]
        urls = [D.text(value) for value in D.URL.findall(body)]
        entry = dict(pid='https://dblp.org/pid/' + key.split('/', 1)[1], names=names,
                     notes=notes, urls=urls, source_sha256=digest,
                     school_affiliation_notes=[n for n in notes if n['kind'] == 'affiliation' and affiliations.search(n['text'])],
                     school_urls=[url for url in urls if (urlsplit(url).hostname or '') == 'uestc.edu.cn'
                                  or (urlsplit(url).hostname or '').endswith('.uestc.edu.cn')],
                     candidate_for=sorted(hit), identity_accepted=False)
        database.execute('insert into person_sources values (?,?,?,?)',
                         (entry['pid'], digest, body, json.dumps(entry, ensure_ascii=False)))
        for person in hit:
            candidates[person].append(entry)
        matches += 1
        if matches % 100 == 0:
            database.commit()
            print(json.dumps(dict(person_records_scanned=total, matches=matches)), flush=True)
    database.commit()
    database.close()
    actual = P.DBLP_DUMP_XML.stat()
    if (original.st_size, original.st_mtime_ns) != (actual.st_size, actual.st_mtime_ns):
        raise ValueError('Local DBLP source changed during the read-only pass')
    result = dict(school='uestc', prepared_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  source=dict(path=str(P.DBLP_DUMP_XML), bytes=original.st_size, mtime_ns=original.st_mtime_ns),
                  source_board_sha256=hashlib.sha256(args.board.read_bytes()).hexdigest(),
                  person_records_scanned=total, matched_person_records=matches,
                  candidates={c['pi']: candidates[c['pi']] for c in board['cases']},
                  canonical_writes=0, identities_accepted=0)
    with (args.output / 'candidates.json').open('x') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'candidates'}), flush=True)


if __name__ == '__main__':
    main()
