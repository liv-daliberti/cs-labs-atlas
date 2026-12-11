"""Offline evidence review of school gates 0 and 1, in ordered batches of three.

This supplements the correctness gates; it never turns missing historical years
into passes. Every finding names the school, source and repair needed. It reads
saved bytes only and never changes a charter, reviewed decision or raw source.
"""
import argparse
import collections
import contextlib
import hashlib
import json
import re
import sqlite3
import subprocess
import zlib
from pathlib import Path

import atlas_paths as P
import school_config as S
import stage_gate as G
import listing_rows as LR
import oa_snapshot as O
import profile_evidence as PE


def read(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def host_findings(cfg, receipt):
    """Compare the evidence to today's charter rather than trusting consistent."""
    out = []
    saved = {h['host']: h for h in (receipt or {}).get('hosts', [])}
    for spec in cfg.get('hosts', []):
        host = spec['host']
        row = saved.get(host)
        if row is None:
            out.append(dict(host=host, issue='missing_host_receipt'))
            continue
        for field in ('use', 'probe'):
            if (spec.get(field) or ('live' if field == 'use' else '')) != (row.get(field) or ''):
                out.append(dict(host=host, issue='receipt_differs_from_charter', field=field))
        if spec.get('use', 'live') == 'live' and row.get('probe_result') != 'ok':
            out.append(dict(host=host, issue='live_probe_not_successful', result=row.get('probe_result')))
        if not row.get('consistent'):
            out.append(dict(host=host, issue='inconsistent_host', problems=row.get('problems', [])))
    return out


def snapshot_evidence(key):
    """Verify local institution/ROR records and actual work presence, without API calls."""
    db, date = O.conn()
    iid = S.inst(key)
    row = db.execute('select name,ror,body from institutions where id in (?,?)', (iid, 'https://openalex.org/' + iid)).fetchone()
    has_work = False
    for con, _ in [(db, date)] + O.exts():
        if con.execute('select 1 from work_inst where inst=? limit 1', (iid,)).fetchone():
            has_work = True
            break
    result = dict(snapshot=date, primary_id=iid, primary_record_found=row is not None, works_present=has_work,
                  note='Local OpenAlex institution record only; live ROR relationships were not reverified.')
    if row:
        body = O.unpack(row[2])
        result.update(name=row[0], ror=row[1], charter_ror_matches=row[1] == S.get(key)['ids'].get('ror'),
                      associated_institutions=body.get('associated_institutions', []))
    return result


def dated_row_key(row):
    """The exact dated assertion, including excerpts and its original receipt."""
    return tuple(row.get(k) for k in ('dept', 'slot', 'year', 'half', 'observed', 'name_listed',
                                     'capture_url', 'sha256', 'source_kind', 'quote', 'academic_year',
                                     'date_text', 'fetched_at', 'source_encoding')) + (tuple(row.get('titles') or []),)


def verified_academic_rows(key):
    """Recheck reviewed edition and encoding assertions through the source importer.

    An academic_year label attached to a row cannot exempt it by itself. The
    native importer verifies the retained bytes, printed edition, quotes and
    supported halves before these exact assertions are accepted.
    """
    try:
        cfg = S.get(key)
        rw = (cfg.get('census') or {}).get('rank_words') or {}
        tm = {d['code']: re.compile(d.get('title_match') or r'.', re.I) for d in S.listing_units(cfg)}
        rows, _, _ = LR.dated_evidence(key, cfg, rw, tm)
        return {dated_row_key(r) for r in rows if r.get('academic_year') or r.get('source_encoding')}
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, sqlite3.Error):
        return set()


def literal_source_quotes(original, content_type, url, quotes):
    """Check excerpts against text rebuilt from this verified original.

    This checks literal support, not whether a role belongs to a named person.
    Raw source-code excerpts remain valid (some reviewed directories embed their
    roster data in scripts). No cached extraction or newly fetched page is used.
    """
    normalize = lambda text: ' '.join(text.split())
    if original.startswith(b'%PDF-'):
        texts = [normalize(subprocess.run(['pdftotext', mode, '-', '-'], input=original,
                                         capture_output=True, check=True).stdout.decode('utf8', 'replace'))
                 for mode in ('-layout', '-raw')]
    else:
        html, flat = LR.archived_source_text(zlib.compress(original), content_type, url)
        texts = [flat, normalize(html)]

    def matches(quote):
        parts = [normalize(p) for p in re.split(r'\s*\[\s*(?:\.\.\.|…)\s*\]\s*', quote)]
        return bool(parts) and all(parts) and any(all(p in text for p in parts) for text in texts)

    texts += [LR.public_quote(t) for t in texts]
    unmatched = {q for q in quotes if not matches(q)}
    if unmatched and original.startswith(b'%PDF-'):
        import pymupdf
        with pymupdf.open(stream=original, filetype='pdf') as doc:
            texts.append(normalize('\n'.join(page.get_text() for page in doc)))
        texts.append(LR.public_quote(texts[-1]))
        unmatched = {q for q in unmatched if not matches(q)}
        if unmatched:
            import toronto_calendar_listings as T
            if hashlib.sha256(original).hexdigest() == T.CID_SOURCE_SHA:
                # Only this reviewed original has a known broken Unicode map.
                # Its parser validates every excerpt within the faculty section.
                entries = T.parse_pdf(original, 2019)['entries']
                reviewed = {normalize(e['quote']) for e in entries}
                reviewed |= {LR.public_quote(q) for q in reviewed}
                unmatched = {q for q in unmatched if normalize(q) not in reviewed}
    return set(quotes) - unmatched


def inspect_sources(key, rows):
    """Hash each distinct cited original once, preserving unresolved legacy paths."""
    by_source = collections.defaultdict(list)
    for row in rows:
        by_source[(row.get('capture_url'), row.get('sha256'))].append(row)
    dbs = []
    # Historical roster imports also retained originals in the registered lab
    # capture stores (for example Michigan's 2016 CSE directory). A receipt must
    # still match the exact URL, status and verified original bytes.
    for name in ('listings-captures.sqlite', 'school-captures.sqlite',
                 'labpage-captures.sqlite', 'labpage-audit-captures.sqlite', 'catalog-captures.sqlite'):
        path = P.data(name, key)
        if path.exists():
            con = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
            tables = {r[0]: {c[1] for c in con.execute(f'pragma table_info({r[0]})')}
                      for r in con.execute("select name from sqlite_master where type='table' and name in ('captures','live','js_render')")}
            dbs.append((con, tables))
    findings, verified, academic_rows = [], 0, None
    try:
        for (url, sha), people in by_source.items():
            if not url or not sha:
                findings.append(dict(issue='row_missing_source_receipt', rows=len(people), url=url))
                continue
            found, original, content_type = False, None, None
            for con, tables in dbs:
                for table, urlfield, statusfield in [('captures', 'capture_url', 'http_status'), ('live', 'url', 'status'),
                                                   ('js_render', 'url', 'status')]:
                    if table not in tables:
                        continue
                    columns = tables[table]
                    if urlfield not in columns:
                        urlfield = 'url'
                    if statusfield not in columns:
                        statusfield = 'status'
                    shafield = 'dom_sha256' if table == 'js_render' else 'sha256'
                    bodyfield = ('dom_zlib' if table == 'js_render' else
                                 next((f for f in ('raw_zlib', 'body_zlib', 'content') if f in columns), None))
                    if not {urlfield, statusfield, shafield, bodyfield} <= columns:
                        continue
                    ct = 'content_type' if 'content_type' in columns else 'NULL'
                    raw = con.execute(f'select {statusfield},{shafield},{bodyfield},{ct} from {table} where {urlfield}=? and {shafield}=?', (url, sha)).fetchone()
                    if raw is None:
                        continue
                    found = True
                    valid = False
                    expected_status = 'ok' if table == 'js_render' else 200
                    if raw[0] == expected_status and raw[1] == sha and raw[2]:
                        # Legacy lab stores used plain `content`; later writes
                        # compressed it. In either case the original must hash
                        # to this exact cited receipt, never just exist.
                        valid = bodyfield == 'content' and hashlib.sha256(raw[2]).hexdigest() == sha
                        if valid:
                            original = raw[2]
                        if not valid:
                            try:
                                decoded = zlib.decompress(raw[2])
                                valid = hashlib.sha256(decoded).hexdigest() == sha
                                if valid:
                                    original = decoded
                            except zlib.error:
                                pass
                    if valid:
                        verified += 1
                        content_type = raw[3]
                    else:
                        findings.append(dict(issue='capture_bytes_or_status_invalid', url=url, sha256=sha, rows=len(people)))
                    break
                if found:
                    break
            if not found:
                findings.append(dict(issue='receipt_not_in_current_capture_stores', url=url, sha256=sha, rows=len(people),
                                     action='Locate the retained legacy, catalog or rendered source; do not infer it is invalid.'))
            literal_by_encoding = {}
            for encoding in (None, 'windows-1252'):
                selected = [r for r in people if r.get('source_encoding') == encoding]
                if encoding is not None:
                    if academic_rows is None:
                        academic_rows = verified_academic_rows(key)
                    for row in selected:
                        if dated_row_key(row) not in academic_rows:
                            findings.append(dict(issue='row_source_encoding_not_verified', url=url, sha256=sha,
                                                 name=row.get('name_listed')))
                    selected = [r for r in selected if dated_row_key(r) in academic_rows]
                quotes = {r['quote'] for r in selected if r.get('name_listed') and r.get('quote')}
                if original is not None and quotes:
                    try:
                        reader_type = PE.reviewed_html_content_type(original, content_type, encoding)
                        literal_by_encoding[encoding] = literal_source_quotes(original, reader_type, url, quotes)
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                        findings.append(dict(issue='source_quote_text_unreadable', url=url, sha256=sha, rows=len(selected),
                                             error=f'{type(exc).__name__}: {exc}'))
            for row in people:
                encoding = row.get('source_encoding')
                if encoding not in (None, 'windows-1252'):
                    findings.append(dict(issue='row_source_encoding_not_verified', url=url, sha256=sha,
                                         name=row.get('name_listed')))
                    continue
                literal = literal_by_encoding.get(encoding)
                observed = str(row.get('observed') or '')
                if observed[:4].isdigit() and int(observed[:4]) != row.get('year'):
                    if row.get('academic_year') and academic_rows is None:
                        academic_rows = verified_academic_rows(key)
                    if dated_row_key(row) not in (academic_rows or set()):
                        findings.append(dict(issue='row_year_differs_from_observation', url=url, year=row.get('year'), observed=observed))
                if row.get('name_listed'):
                    quote = row.get('quote') or ''
                    shown = row.get('quote_name') or row['name_listed']
                    if shown not in quote or any(t not in quote for t in row.get('titles', [])):
                        findings.append(dict(issue='row_quote_missing_name_or_title', url=url, sha256=sha, name=row['name_listed']))
                    if quote and literal is not None and quote not in literal:
                        findings.append(dict(issue='row_quote_not_literal_in_original', url=url, sha256=sha, name=row['name_listed']))
    finally:
        for con, _ in dbs:
            con.close()
    return dict(distinct_sources=len(by_source), verified_sources=verified, findings=findings)


def review(key, position, replay=None):
    cfg = S.get(key)
    bad, coverage = G.g1(key)
    rows = read(P.data('rows.json', key), [])
    if isinstance(rows, dict):
        rows = rows.get('rows', [])
    host_issues = host_findings(cfg, read(P.data('hosts.json', key), {}))
    affiliation = cfg.get('affiliation', {})
    result = dict(position=position, school=key, charter_errors=S.check(key), host_findings=host_issues,
                affiliation_cases=dict(positive=len(affiliation.get('must_match', [])), negative=len(affiliation.get('must_not_match', []))),
                stage1_errors=bad, coverage=coverage, roster_rows=len(rows),
                source_integrity=inspect_sources(key, rows))
    try:
        result['snapshot_evidence'] = snapshot_evidence(key)
    except (OSError, ValueError, sqlite3.Error) as exc:
        result['snapshot_evidence'] = dict(error=f'{type(exc).__name__}: {exc}')
    charter = S.DIR / f'{key}.toml'
    result['charter_sha256'] = hashlib.sha256(charter.read_bytes()).hexdigest()
    if replay is not None:
        replay.mkdir(parents=True, exist_ok=True)
        try:
            with (replay / 'extraction.log').open('w') as log, contextlib.redirect_stdout(log):
                manifest = P.reviewed_path('live-listing-sources.json', key, code=Path(__file__).resolve().parents[1])
                LR.main(key, out_dir=replay, live_manifest=manifest if manifest.exists() else None)
            new_rows = read(replay / 'rows.json', [])
            new_bad, new_counts = G.g1(key, coverage=read(replay / 'coverage.json', {}))
            result['replay'] = dict(rows=len(new_rows), stage1_errors=new_bad, coverage=new_counts,
                                    source_integrity=inspect_sources(key, new_rows))
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
            result['replay'] = dict(error=f'{type(exc).__name__}: {exc}')
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--first', type=int, default=100)
    ap.add_argument('--batch-size', type=int, default=3, choices=[3])
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--replay', action='store_true', help='re-extract saved originals into isolated trial outputs')
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    keys = S.keys()[:args.first]
    results = []
    for start in range(0, len(keys), args.batch_size):
        batch = []
        for pos, key in enumerate(keys[start:start + args.batch_size], start + 1):
            try:
                result = review(key, pos, replay=args.out / 'replay' / key) if args.replay else review(key, pos)
            except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
                result = dict(position=pos, school=key, review_error=f'{type(exc).__name__}: {exc}')
            batch.append(result)
            print(json.dumps(dict(position=pos, school=key, done='review_error' not in result)), flush=True)
        results.extend(batch)
        (args.out / f'batch-{start // 3 + 1:02d}.json').write_text(json.dumps(batch, indent=1, ensure_ascii=False) + '\n')
    (args.out / 'summary.json').write_text(json.dumps(results, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
