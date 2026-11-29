"""Read-only review of held PDF identities using exact original arXiv metadata."""
import datetime
import gzip
import hashlib
import json
import os
import re
import runpy
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path


def main():
    code = Path(os.environ['CS_ATLAS_FULLTEXT_PUSH'])
    module = runpy.run_path(str(code / 'local-reuse' / 'reuse_import.py'))
    rule = runpy.run_path(str(code / 'identity_rule.py'))
    ftp = module['F']
    paths = ftp.P
    out = Path(os.environ['OAI_IDENTITY_DATA'])
    source_review = Path(os.environ['SOURCE_PDF_REVIEW'])
    out.mkdir(parents=True, exist_ok=True)
    pending, wanted = [], set()
    for school in ('purdue', 'vt'):
        review = json.loads((source_review / f'remap-{school}.json').read_text())
        con = sqlite3.connect((paths.store(school) / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        for source in review['rows']:
            work = dict(con.execute('select * from works where id=?', (source['source_work_id'],)).fetchone())
            text_path = source_review / f"{source['source_sha256']}-page1.txt"
            page1 = text_path.read_text()
            stamp = re.search(r'arXiv:(\d{4}\.\d{4,5})', page1)
            ident = stamp[1] if stamp else None
            if ident:
                wanted.add(ident)
            pending.append(dict(school=school, work=work, source=source,
                                page1=page1, observed_arxiv=ident))
        con.close()
    records = defaultdict(list)
    source_errors = []
    raw_root = paths.SWEEPS / 'claude-cmu-20261017' / 'raw' / 'arxiv_oai'
    pattern = re.compile(b'|'.join(re.escape(x.encode()) for x in sorted(wanted))) if wanted else None
    for file in sorted(raw_root.glob('*.jsonl.gz')):
        compressed = file.read_bytes()
        try:
            body = gzip.decompress(compressed)
        except (OSError, EOFError) as exc:
            source_errors.append(dict(path=str(file), error=str(exc)))
            continue
        if pattern is None or not pattern.search(body):
            continue
        file_sha = hashlib.sha256(compressed).hexdigest()
        for line in body.splitlines(keepends=True):
            if not pattern.search(line):
                continue
            try:
                record = json.loads(line)
            except ValueError as exc:
                source_errors.append(dict(path=str(file), error=str(exc)))
                continue
            if record.get('id') in wanted:
                records[record['id']].append(dict(record=record, path=str(file),
                    compressed_source_sha256=file_sha,
                    record_line_sha256=hashlib.sha256(line).hexdigest(),
                    original_endpoint='https://oaipmh.arxiv.org/oai'))
    results = []
    for row in pending:
        school, work, source = row['school'], row['work'], row['source']
        src = Path(source['source_path'])
        digest = hashlib.sha256()
        with src.open('rb') as fh:
            for block in iter(lambda: fh.read(8 << 20), b''):
                digest.update(block)
        result = dict(school=school, work_id=work['id'], title=work['title'], doi=work['doi'],
                      current_identity=work['identity_check'], current_status=work['status'],
                      source_path=str(src), source_sha256=source['source_sha256'],
                      observed_arxiv=row['observed_arxiv'], page1=row['page1'][:2500])
        if digest.hexdigest() != source['source_sha256'] or work['sha256'] != source['source_sha256']:
            results.append(dict(result, outcome='held_source_changed'))
            continue
        own_doi = ftp.ndoi(work.get('doi'))
        proof = [r for r in records.get(row['observed_arxiv'], [])
                 if own_doi and (own_doi in {ftp.ndoi(d) for d in str(r['record'].get('doi') or '').split()}
                                 or own_doi == '10.48550/arxiv.' + r['record']['id'])]
        mapped = row['observed_arxiv'] if proof else None
        first, authoritative = rule['first_author'](paths.CODE, school, work['id'], work['title'],
                                                    work['doi'], graph_json=work['graph_json'])
        verdict, evidence = rule['judge'](row['page1'], work['title'], first, work['doi'],
                                          work['download_url'], mapped,
                                          author_authoritative=authoritative)
        quality = ftp.CQ.file_quality(src, 'pdf')
        result.update(rule_verdict=verdict, rule_evidence=evidence,
                      primary_mapping_records=proof, first_author_authoritative=authoritative,
                      quality=quality)
        if verdict in ('pass_title', 'pass_arxiv') and authoritative and quality['ok']:
            result['outcome'] = 'automatic_rule_positive_pending_manual_review'
        else:
            result['outcome'] = 'held'
        results.append(result)
    doc = dict(reviewed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               imports_performed=0, observed_arxiv_ids=len(wanted),
               primary_arxiv_ids_found=len(records), source_errors=source_errors,
               outcomes=dict(Counter(r['outcome'] for r in results)),
               rows=results)
    (out / 'identity-review.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in doc.items() if k != 'rows'}), flush=True)


if __name__ == '__main__':
    main()
