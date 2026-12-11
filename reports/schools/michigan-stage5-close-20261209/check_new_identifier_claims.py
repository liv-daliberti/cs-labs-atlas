"""Mechanically replay all new claims for Michigan's complete 84-person repair batch.

This is exhaustive metadata/source reconciliation, not a human paper-accuracy
review. It never draws audits, rebuilds, changes inputs, or promotes a package.
A successful terminal native job is required, and each run is immutable.
"""
import argparse
import collections
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import zlib

PEOPLE = ()  # exact source-repair population is read from the candidate's sealed board
ATOM = ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date')


def read(path):
    path = Path(path)
    if path.name.endswith('.jsonl.gz'):
        with gzip.open(path, 'rt', encoding='utf-8') as stream:
            return [json.loads(line) for line in stream if line.strip()]
    if path.name.endswith('.gz'):
        with gzip.open(path, 'rt', encoding='utf-8') as stream:
            return json.load(stream)
    return json.loads(path.read_text())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def atom(row):
    return encoded({key: row.get(key) for key in ATOM})


def complete_claim_population(identity_people, baseline, candidate, native_people):
    """Keep the full identity batch and inspect every additional new school claim."""
    if len(identity_people) != 84 or len(set(identity_people)) != 84:
        raise ValueError('Expected the entire sealed 84-person identity source batch')
    old = {atom(row) for row in baseline}
    changed = {row['pi'] for row in candidate if atom(row) not in old}
    if not changed <= set(native_people):
        raise ValueError('A new paper claim has no native PI record')
    return tuple(identity_people) + tuple(sorted(changed - set(identity_people)))


def authorship_projection(author):
    return dict(position=author.get('author_position'), raw_name=author.get('raw_author_name'),
                author_id=(author.get('author') or {}).get('id'),
                institutions=[i.get('display_name') for i in author.get('institutions') or []],
                raw_affiliations=author.get('raw_affiliation_strings') or [])


def recovered_dblp_route(row, person, ctx, common, papers, appointment_check, cache):
    """Check native DBLP/page-one recoveries without inventing OpenAlex authors.

    The accepted recovery is a sealed native input. Its exact owned publication,
    full native projection and original extracted page-one observation must all
    agree. PDF hashes are retained provenance, not a new PDF-byte verification.
    """
    from pihier.names import given, toks
    from pi_fulltext_affiliation import tie

    failures, source_records = [], []
    page = (row.get('authorship') or {}).get('page1') or {}
    key = re.sub(r'^https?://dblp[.]org/rec/', '', str(row.get('oa') or ''))
    eligible = (row.get('identity') == 'dblp_person_page'
                and str(row.get('source') or '').startswith('dblp_recover:page1_')
                and row.get('oa') == 'https://dblp.org/rec/' + key
                and page.get('dblp_key') == key)
    sources = [x for x in papers.recovered_source(ctx, 'dblp')
               if x.get('pi') == row.get('pi') and x.get('dblp_key') == key] if eligible else []
    if len(sources) != 1:
        failures.append('DBLP recovery must select one exact retained PI/key source')
    else:
        source = sources[0]
        evidence = source.get('evidence') or {}
        trial = common.Ctx(ctx.school, here=ctx.here)
        trial.pis, trial.pid0 = [person], {person['pi']: person}
        trial.cwork, trial.dblp_persons = ctx.cwork, ctx.dblp_persons
        binding = papers.recovered_publication_binding(trial, person, source, evidence, 'dblp')
        if not binding['compatible'] or len(binding['compatible']) != len(binding['publications']):
            failures.append('Owned DBLP publication identity/title/DOI/byline is absent or conflicting')
        replayed = []
        papers.recovered_rows(trial, replayed, set())
        selected = [x for x in replayed if x['oa'] == row['oa']]
        fields = ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date', 'type', 'venue',
                  'landing', 'byline', 'byline_school', 'authorship', 'identity', 'appointment', 'source')
        if len(selected) != 1 or any(selected[0].get(k) != row.get(k) for k in fields):
            failures.append('Stock recovered-paper replay differs from the complete native claim')
        observations = []
        if Path(cache).is_file():
            with sqlite3.connect(Path(cache).resolve().as_uri() + '?mode=ro', uri=True) as connection:
                observations = connection.execute(
                    'select url,status,pdf_sha256,page1,accepted,evidence,at from tries where pi=? and dblp_key=?',
                    (row['pi'], key)).fetchall()
        exact = [r for r in observations if r[0] == evidence.get('url') and r[1] == 'ok'
                 and r[2] == evidence.get('pdf_sha256') and r[4] == 1
                 and json.loads(r[5]) == evidence and r[6] == evidence.get('fetched_at') and r[3]]
        text_sha, tie_result = None, None
        if len(exact) != 1:
            failures.append('Exact accepted original extracted page-one observation is unavailable')
        else:
            text = zlib.decompress(exact[0][3]).decode()
            text_sha = digest(text.encode())
            names = [(given(t[0]), t[-1]) for name in person.get('names') or [person['pi']]
                     if len(t := toks(name)) > 1]
            how, quotes = tie(re.sub(r'\s+', ' ', text), names, re.compile(common.AFF[ctx.school], re.I))
            tie_result = dict(how=how, quotes=quotes)
            if not how or how != evidence.get('how') or quotes != evidence.get('quotes'):
                failures.append('Stock page-one replay does not reproduce the individual school tie')
        source_records.append(dict(kind='retained_dblp_recovery', source=source,
                                   source_record_sha256=digest(encoded(source).encode()),
                                   owned_publications=binding['compatible'],
                                   native_recovery_fields_equal=not failures,
                                   page_one_cache=str(cache), page_one_text_sha256=text_sha,
                                   source_pdf_sha256=evidence.get('pdf_sha256'), page_one_tie=tie_result,
                                   pdf_bytes_rehashed=False))
    if not appointment_check['pass']:
        failures.extend('stock appointment: ' + f for f in appointment_check['failures'])
    valid = not failures
    return dict(source_records=source_records, raw_source_versions=[],
                supported_identity_groups=int(valid), matched_raw_authorship_positions=[],
                supported_positions=[], exact_native_projection_positions=[],
                individual_school_affiliated=valid,
                date_check=dict(checked=bool(source_records), replayed_date=row.get('date'),
                                replayed_year=row.get('year'), **{'pass': valid}),
                appointment_check=appointment_check, failures=failures,
                raw_authorship_checked=valid, raw_authorship_position_not_applicable=True,
                sweep_hit_suppresses_pi_works=False)


def reconcile_source_witnesses(row, originals, evaluate):
    """Reconcile a complete native claim, retaining every alternative original.

    Date/title/appointment evidence selects a claim witness rather than a whole
    JSON hash or an arbitrary source version. Identity facts and the complete
    byline remain separate guards: contradictory supported views do not merge.
    ``evaluate`` runs the pinned stock date, school and appointment helpers.
    """
    native_author = row.get('authorship') or {}
    expected_projection = {k: native_author.get(k) for k in authorship_projection({})}
    candidates, versions = [], []
    for ref, work in originals:
        work_hash = digest(encoded(work).encode())
        byline = [(a.get('raw_author_name') or (a.get('author') or {}).get('display_name'))
                  for a in work.get('authorships') or []]
        versions.append(dict(raw_page=ref, original_work_sha256=work_hash,
                             raw_publication_date=work.get('publication_date'), raw_publication_year=work.get('publication_year'),
                             raw_title=work.get('title'), raw_byline=byline,
                             raw_authorship_positions=[dict(index=i, authorship=a) for i, a in enumerate(work.get('authorships') or [])]))
        for position, author in enumerate(work.get('authorships') or []):
            projection = authorship_projection(author)
            same_name = projection['raw_name'] and projection['raw_name'] == native_author.get('raw_name')
            same_id = projection['author_id'] and projection['author_id'] == native_author.get('author_id')
            if same_name or same_id or projection == expected_projection:
                candidates.append((ref, work, work_hash, position, author, projection, byline))
    # identity.hits reads the sweep first, suppressing pi-works for a work that
    # already supplied a sweep hit. Here an exact native tuple is the witness
    # for that hit; mere work-ID presence in a sweep is not sufficient.
    sweep_hit = any(ref.get('kind') != 'pi_works' and projection == expected_projection
                    for ref, _, _, _, _, projection, _ in candidates)
    records, supported, groups = [], [], set()
    for ref, work, work_hash, position, author, projection, byline in candidates:
        result = evaluate(work, position, author)
        reasons = list(result.get('metadata_failures') or [])
        if sweep_hit and ref.get('kind') == 'pi_works':
            reasons.append('stock pi-works source suppressed by an exact sweep hit')
        if work.get('title') != row.get('title'):
            reasons.append('raw source title differs from this native claim')
        if not result['date_check']['pass']:
            reasons.append('stock replayed date/year/dated_by differs from this native claim')
        if not result['appointment_check']['pass']:
            reasons.extend('stock appointment: ' + f for f in result['appointment_check']['failures'])
        if result.get('school_route_failure'):
            reasons.append(result['school_route_failure'])
        record = dict(raw_page=ref, original_work_sha256=work_hash, authorship_index_zero_based=position,
                      raw_authorship=author, raw_publication_date=work.get('publication_date'),
                      raw_publication_year=work.get('publication_year'), raw_title=work.get('title'),
                      raw_full_byline=byline, native_full_byline_match=byline == row.get('byline'),
                      native_authorship_projection_match=projection == expected_projection,
                      stock_individual_school_via=result['school_via'],
                      date_check=result['date_check'], appointment_check=result['appointment_check'],
                      eligible_complete_witness=not reasons, nonselected_reasons=reasons)
        records.append(record)
        if reasons:
            continue
        identity = {k: v for k, v in author.items() if k not in {'author_position', 'is_corresponding'}}
        aid = (author.get('author') or {}).get('id')
        author_key = ('provider', aid, encoded(identity)) if aid else ('position', position, encoded(identity))
        # Date/title are already checked against the complete claim. Raw
        # metadata such as locations does not create a second identity, while
        # changed author/ORCID facts, byline order and school evidence do.
        key = encoded(dict(author=author_key, full_byline=byline, school_via=result['school_via']))
        groups.add(key)
        record['supported_identity_group_sha256'] = digest(key.encode())
        supported.append(record)
    failures = []
    if len(groups) != 1:
        failures.append('complete supported claim witnesses select ' + str(len(groups)) + ' distinct identity groups, expected one')
    if not any(r['native_authorship_projection_match'] for r in supported):
        failures.append('no supported source reproduces the exact native authorship tuple')
    if any(not r['native_full_byline_match'] for r in supported):
        failures.append('supported source full byline differs from the native claim')
    # Duplicate positions may vary only in annotations. Every actual position
    # is retained; no min(position), matches[0], or latest-source tie breaker.
    date_values = {encoded({k: v for k, v in r['date_check'].items() if k != 'raw_date'}) for r in supported}
    appointment_values = {encoded(r['appointment_check']) for r in supported}
    if len(date_values) != 1:
        failures.append('supported sources do not establish one exact stock date replay')
    if len(appointment_values) != 1:
        failures.append('supported sources do not establish one exact stock appointment replay')
    date_check = json.loads(next(iter(date_values))) if len(date_values) == 1 else dict(checked=bool(records), **{'pass': False})
    app = json.loads(next(iter(appointment_values))) if len(appointment_values) == 1 else dict(checked=bool(records), failures=['no unique supported appointment replay'], **{'pass': False})
    return dict(source_records=records, raw_source_versions=versions, supported_identity_groups=len(groups),
                matched_raw_authorship_positions=sorted({r['authorship_index_zero_based'] for r in records}),
                supported_positions=sorted({r['authorship_index_zero_based'] for r in supported}),
                exact_native_projection_positions=sorted({r['authorship_index_zero_based'] for r in supported if r['native_authorship_projection_match']}),
                individual_school_affiliated=bool(supported) and all(bool(r['stock_individual_school_via']) for r in supported),
                date_check=date_check, appointment_check=app, failures=failures,
                raw_authorship_checked=not failures, sweep_hit_suppresses_pi_works=sweep_hit)


def write(path, value):
    # Exclusive creation preserves failures and earlier runs.
    with Path(path).open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def original_paths(value, out):
    """Only declared paths associated with exact SHA references; no guessed sources."""
    if isinstance(value, dict):
        h = value.get('sha256')
        if isinstance(h, str) and re.fullmatch('[0-9a-f]{64}', h):
            for key in ('original_source_file', 'path', 'source_file', 'original', 'local_original', 'artifact'):
                p = value.get(key)
                if isinstance(p, str) and Path(p).is_absolute():
                    out[h].add(p)
        for item in value.values():
            original_paths(item, out)
    elif isinstance(value, list):
        for item in value:
            original_paths(item, out)


def sealed_source_documents(candidate, seal):
    """Follow exact JSON provenance and explicitly sealed original byte leaves.

    Scientific exports keep url/SHA/quote but may omit local original paths.
    The already approved source plan and signed source receipts retain those
    declarations. A filename guessed from a missing SHA is never a source.
    """
    board_path = Path(candidate) / 'repair-board.json'
    if sha(board_path) != seal['repair_board_sha256']:
        raise ValueError('Repair board differs from the native input seal')
    board = read(board_path)
    roots = [board['source_plan']] + list(board.get('receipts') or [])
    roots.extend((board.get('independent_source_review') or {}).get('receipts', {}).values())
    pending, seen, documents = list(roots), {}, []

    def references(value):
        if isinstance(value, dict):
            h = value.get('sha256')
            if isinstance(h, str) and re.fullmatch('[0-9a-f]{64}', h):
                # These are provenance document references, not original
                # response paths or a directory to scan for matching names.
                for key in ('path', 'receipt'):
                    name = value.get(key)
                    if isinstance(name, str) and Path(name).is_absolute() and Path(name).suffix == '.json':
                        yield dict(path=name, sha256=h)
            for child in value.values():
                yield from references(child)
        elif isinstance(value, list):
            for child in value:
                yield from references(child)

    while pending:
        reference = pending.pop(0)
        # The roots and every transitive edge must declare an exact digest.
        refs = list(references(reference))
        if not refs:
            name, expected = reference.get('path'), reference.get('sha256')
            if (not isinstance(name, str) or not Path(name).is_absolute() or Path(name).suffix == '.json'
                    or not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected)):
                raise ValueError('Sealed provenance reference lacks an absolute path and SHA')
            if name in seen:
                if seen[name] != expected:
                    raise ValueError('Conflicting sealed source document hashes: ' + name)
                continue
            path = Path(name)
            if not path.is_file() or sha(path) != expected:
                raise ValueError('Sealed original missing or changed: ' + name)
            seen[name] = expected
            documents.append((reference, dict(sha256=expected, original_source_file=name)))
            continue
        for ref in refs:
            name, expected = ref['path'], ref['sha256']
            if name in seen:
                if seen[name] != expected:
                    raise ValueError('Conflicting sealed source document hashes: ' + name)
                continue
            path = Path(name)
            if not path.is_file() or sha(path) != expected:
                raise ValueError('Sealed source document missing or changed: ' + name)
            doc = read(path)
            if not isinstance(doc, (dict, list)):
                raise ValueError('Sealed source document is not a JSON object/list: ' + name)
            seen[name] = expected
            documents.append((ref, doc))
            pending.extend(references(doc))
    return documents


def source_proofs(wanted, declared, seal, formats=None):
    """Rehash declared originals and original capture blobs, using read-only DBs."""
    result = {h: [] for h in wanted}
    formats = formats if formats is not None else []
    for h in wanted:
        for name in sorted(declared.get(h, ())):
            path = Path(name)
            if path.is_file() and sha(path) == h:
                result[h].append(dict(path=str(path), sha256=h, kind='declared_original_file'))
    for name, fingerprint in seal['canonical_inputs'].items():
        path = Path(name)
        if not fingerprint or path.suffix != '.sqlite' or not path.is_file():
            continue
        con = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
        try:
            tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
            if 'cdx' in tables:
                cols = {r[1] for r in con.execute('pragma table_info(cdx)')}
                if {'query', 'status', 'body'} <= cols:
                    formats.append(dict(path=str(path), table='cdx', supported=True, body_column='body', encoding='utf-8-text', annotation_only=True))
                    for query, status, body in con.execute('select query,status,body from cdx'):
                        if status != 200 or not isinstance(body, str):
                            continue
                        h = digest(body.encode())
                        if h not in wanted:
                            continue
                        counts = collections.Counter(str(r[0])[:4] for r in json.loads(body)[1:] if r[2] == '200')
                        result[h].append(dict(path=str(path), table='cdx', query=query, sha256=h, status=status,
                                              capture_200_counts=dict(counts), kind='rehashed_cdx_response', accepted_as_primary=False))
            for table in ('live', 'captures'):
                if table not in tables:
                    continue
                cols = {r[1] for r in con.execute('pragma table_info(' + table + ')')}
                if 'sha256' not in cols:
                    continue
                urls = [c for c in ('url', 'capture_url', 'page_url', 'final_url') if c in cols]
                if 'raw_zlib' in cols:
                    blob_col, encoding = 'raw_zlib', 'zlib'
                elif 'content' in cols and 'copied_from' in cols:
                    blob_col, encoding = 'content', 'zlib'  # tools/mpcap.py original-byte format
                elif 'content' in cols and {'method', 'original_sha256'} <= cols:
                    blob_col, encoding = 'content', 'gzip'  # tools/relation_recapture.py
                else:
                    formats.append(dict(path=str(path), table=table, supported=False, columns=sorted(cols)))
                    continue
                status_col = 'http_status' if 'http_status' in cols else 'status' if 'status' in cols else None
                formats.append(dict(path=str(path), table=table, supported=bool(urls and status_col),
                                    body_column=blob_col, encoding=encoding, status_column=status_col,
                                    url_columns=urls, columns=sorted(cols)))
                if not urls or not status_col:
                    continue
                selector = ','.join(urls + [blob_col, status_col])
                for h in wanted:
                    for row in con.execute('select ' + selector + ' from ' + table + ' where sha256=?', (h,)):
                        raw, status = row[-2:]
                        if raw is None or status != 200:
                            continue
                        # Hash the original stored bytes. If an HTTP body itself
                        # was gzip encoded, do not additionally decode that body.
                        try:
                            body = zlib.decompress(raw) if encoding == 'zlib' else gzip.decompress(raw)
                        except (zlib.error, gzip.BadGzipFile, EOFError):
                            continue
                        if digest(body) == h:
                            result[h].append(dict(path=str(path), table=table,
                                                  urls={key: value for key, value in zip(urls, row[:-2])},
                                                  status=status, sha256=h, body_column=blob_col, encoding=encoding,
                                                  kind='rehashed_original_capture_blob'))
        finally:
            con.close()
    return result



def gap_certificates(repository, commit, paths):
    """Read the exact historical review certificates bound by the producer commit."""
    files = {'department': paths.data('cs-related-hand.json', 'michigan', root=repository, layout='split').parent / 'department-gap-years.json',
             'people': paths.data('gap-year-evidence.json', 'michigan', root=repository, layout='split')}
    out = {}
    for kind, path in files.items():
        relative = str(path.relative_to(repository))
        raw = subprocess.run(['git', '-C', str(repository), 'show', commit + ':' + relative], capture_output=True)
        if raw.returncode:
            out[kind] = dict(missing=True, tracked_path=relative, code_commit=commit)
        else:
            out[kind] = dict(repository=str(repository), tracked_path=relative, code_commit=commit,
                             sha256=digest(raw.stdout), record=json.loads(raw.stdout))
    return out


def derived_gap_proof(evidence, person, proofs, certificates):
    """Validate an existing D-0080 annotation; it is never a primary faculty quote."""
    result = dict(original_hash_verified=False, accepted_as_primary=False, derived_annotation_verified=False,
                  certificates={k: {f: v[f] for f in v if f != 'record'} for k, v in certificates.items()})
    try:
        year = int(str(evidence['observed'])[:4])
        gap = certificates['people']['record'][person['pi']]
        exact = gap['evidence'][str(year)]
        assert gap['closed'] and year in gap['gap_years']
        assert all(exact.get(k) == evidence.get(k) for k in ('url', 'sha256', 'quote', 'kind', 'observed'))
        dept = certificates['department']['record'][exact['page']][str(year)]
        assert dept['named_captures'] == 0 and dept['pages']
        assert any(p['url'] == evidence['url'] and p['sha256'] == evidence['sha256'] for p in dept['pages'])
        responses = []
        for page in dept['pages']:
            assert page['captures_200'] == 0
            refs = [r for r in proofs.get(page['sha256'], []) if r['kind'] == 'rehashed_cdx_response'
                    and r['query'] == page['query'] and r['capture_200_counts'].get(str(year), 0) == 0]
            assert refs, 'missing exact rehashed CDX response'
            responses.extend(refs)
        listings = person.get('listings') or []
        before = [l for l in listings if l['year'] < year]
        after = [l for l in listings if l['year'] > year]
        assert before and after
        brackets = [max(before, key=lambda l: l['year']), min(after, key=lambda l: l['year'])]
        assert all(any(r['kind'] != 'rehashed_cdx_response' for r in proofs.get(l.get('sha256'), [])) for l in brackets)
        result.update(derived_annotation_verified=True, department_record=dept, person_record=gap,
                      rehashed_cdx_responses=responses, dated_bracketing_listings=brackets)
    except (AssertionError, KeyError, TypeError, ValueError) as error:
        result['failure'] = 'Existing interpolation certificate/source/brackets unavailable or inconsistent: ' + str(error)
    return result


def appointment(row, person, own_school, proofs, periods, certificates=None):
    failures, checks = [], {}
    date = row.get('date')
    bounds = periods.datebounds(date)
    checks['publication_date_bounds'] = bounds
    if not bounds or periods.before_window(date):
        failures.append('missing/unparseable or pre-window claim date')
    if not periods.independent_pi_date_supported(person, date):
        failures.append('independent PI date outside reviewed overlap')
    ap = row.get('appointment') or {}
    evidence = []
    if ap.get('periodId'):
        matches = [p for p in person.get('periods', []) if p.get('id') == ap['periodId']]
        checks['matching_period_count'] = len(matches)
        if len(matches) != 1:
            failures.append('appointment periodId does not select exactly one native PI period')
        else:
            p = matches[0]
            status = periods.contains(p.get('start'), p.get('end'), date, p.get('asof') or periods.TODAY)
            checks.update(period=p, contains=status)
            bridge_ok = p.get('reviewed') != periods.LISTING_BRIDGE or own_school
            if status != 'supported' and not (status == 'boundary_unresolved' and own_school):
                failures.append('date does not fit recorded period under stock supported/boundary-affiliated rule')
            if not bridge_ok:
                failures.append('listing-continuity period requires individual school affiliation')
            evidence = p.get('evidence') or []
    elif ap.get('listing'):
        listing = ap['listing']
        checks.update(listing=listing, same_year=periods.same_year(date),
                      transition_status=periods.transition_status(person, listing, date))
        if listing not in person.get('listings', []):
            failures.append('admitting listing is absent from native PI listings')
        if periods.same_year(date) != listing.get('year'):
            failures.append('listing year differs from claim calendar year')
        if periods.not_faculty_row(listing.get('quote')):
            failures.append('listing text is a stock nonfaculty/incoming row')
        via = (row.get('authorship') or {}).get('school_via') or []
        if via and via[0].startswith('advisee on an unaffiliated byline') and periods.transition_side(person, listing, date) == 'outside':
            failures.append('unaffiliated claim outside dated transition listing')
        evidence = [listing]
    else:
        failures.append('missing appointment period/listing proof')
    checks['source_proofs'] = []
    if not evidence:
        failures.append('appointment has no source evidence')
    for e in evidence:
        h = e.get('sha256')
        valid = bool(e.get('url') and e.get('quote') and isinstance(h, str) and re.fullmatch('[0-9a-f]{64}', h))
        refs = [r for r in proofs.get(h, []) if r['kind'] != 'rehashed_cdx_response']
        if e.get('kind') == 'interpolated_department_gap':
            derived = derived_gap_proof(e, person, proofs, certificates or {})
            checks['source_proofs'].append(dict(evidence=e, metadata_complete=valid, **derived))
            if not valid or not derived['derived_annotation_verified']:
                failures.append('existing derived appointment-gap annotation could not be verified: ' + str(h))
        else:
            checks['source_proofs'].append(dict(evidence=e, original_receipts=refs,
                                               metadata_complete=valid, original_hash_verified=bool(refs), accepted_as_primary=bool(refs)))
            if not valid or not refs:
                failures.append('appointment source missing citation metadata or rehashable original: ' + str(h))
    checks['failures'] = failures
    checks['checked'] = True
    checks['pass'] = not failures
    return checks


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', required=True, type=Path)
    ap.add_argument('--run-label', default='v1', help='New immutable scratch receipt directory suffix')
    args = ap.parse_args()
    candidate = args.candidate.resolve()
    match = re.fullmatch(r'native-(\d+)', candidate.name)
    if not match or not re.fullmatch(r'[A-Za-z0-9_-]+', args.run_label):
        raise ValueError('Expected native-JOB and a simple immutable run label')
    # One terminal-accounting lookup only; the coordinator decides when to invoke.
    account = subprocess.run(['sacct', '-j', match[1], '--noheader', '--parsable2',
                              '--format=JobIDRaw,State,ExitCode'], check=True, capture_output=True, text=True)
    terminal = [line.split('|')[:3] for line in account.stdout.splitlines() if line.split('|')[0] == match[1]]
    if terminal != [[match[1], 'COMPLETED', '0:0']]:
        raise ValueError('Native candidate is not terminal COMPLETED 0:0: ' + repr(terminal))
    seal = read(candidate / 'input-seal.json')
    manifest = read(candidate / 'native-output-manifest.json')
    native = read(candidate / 'output-receipt.json')
    ready = dict(school='michigan', overlay=seal['overlay'])
    global PEOPLE
    PEOPLE = tuple(read(candidate / 'repair-board.json')['allowed_changed_people'])
    if len(PEOPLE) != 84 or len(set(PEOPLE)) != 84:
        raise ValueError('Expected the entire sealed 84-person source batch')
    overlay = Path(seal['overlay']).resolve()
    if candidate not in overlay.parents or not all(d.get('school') == 'michigan' for d in (seal, native, ready)):
        raise ValueError('Candidate/seal/native/ready school or overlay mismatch')
    if not native.get('canonical_unchanged'):
        raise ValueError('Canonical input guards did not pass')
    # Literal preservation differences remain explicit findings requiring a
    # separate exact independent reconciliation; this checker never waives them.
    if manifest != native.get('complete_native_outputs') or Path(ready['overlay']).resolve() != overlay:
        raise ValueError('Complete native manifest/ready mismatch')
    # Bootstrap from this pinned checker checkout, but route all school reads to
    # the producer's private overlay exactly as native_stage5.py did.
    tools = Path(os.environ['CS_ATLAS_TOOLS']).resolve()
    repository = Path(os.environ.get('SNAPSHOT_REPO') or os.environ['CS_ATLAS_CODE']).resolve()
    subprocess.run(['git', '-C', str(repository), 'cat-file', '-e', seal['code_commit'] + '^{commit}'], check=True)
    os.environ.update(CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
                      CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
                      CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
                      CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
                      CS_ATLAS_SCHOOL_CONFIGS=str(tools.parent / 'schools'))
    spec = importlib.util.spec_from_file_location('school_web', tools / 'school_web.py')
    bootstrap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bootstrap)
    import atlas_paths as P
    import school_closeout as C
    from pihier import common, papers, periods, publisher_issue_dates

    out = P.SCRATCH / 'michigan-stage5-close-20261209/mechanical-checks' / (candidate.name + '-' + args.run_label)
    if out.exists():
        raise FileExistsError('Retain previous mechanical results; select a new run label: ' + str(out))
    bindings = dict(school='michigan', candidate=str(candidate),
                    input_seal_sha256=sha(candidate / 'input-seal.json'),
                    native_output_manifest_sha256=sha(candidate / 'native-output-manifest.json'),
                    output_receipt_sha256=sha(candidate / 'output-receipt.json'))
    for logical, entry in manifest.items():
        path = Path(entry['path'])
        if overlay not in path.resolve().parents or C.fingerprint(path) != entry['fingerprint']:
            raise ValueError('Native output path/hash mismatch: ' + logical)
    controls = {}
    for rel in ('pihier/common.py', 'pihier/census.py', 'pihier/identity.py', 'pihier/periods.py', 'pihier/papers.py',
                'pihier/names.py', 'pihier/recovered_dates.py', 'pi_fulltext_affiliation.py',
                'pihier/publication_dates.py', 'pihier/publisher_issue_dates.py', 'school_config.py', 'source_role_corrections.py'):
        h = sha(tools / rel)
        original = subprocess.run(['git', '-C', str(repository), 'show', seal['code_commit'] + ':tools/' + rel],
                                  check=True, capture_output=True).stdout
        if digest(original) != h:
            raise ValueError('Checker stock helper differs from native producer: ' + rel)
        controls[rel] = h
    private = {n: Path(manifest[n]['path']) for n in ('pis.json', 'lab_papers.jsonl.gz')}
    baseline = candidate / 'admitted/lab_papers.jsonl.gz'
    if C.fingerprint(baseline) != seal['canonical_output_preimages']['lab_papers.jsonl.gz']['fingerprint']:
        raise ValueError('Baseline is not the sealed admitted native package')
    pis = {p['pi']: p for p in read(private['pis.json'])}
    if not set(PEOPLE) <= set(pis):
        raise ValueError('Native PI output is missing a requested person')
    old = read(baseline)
    rows = read(private['lab_papers.jsonl.gz'])
    identity_people = PEOPLE
    PEOPLE = complete_claim_population(identity_people, old, rows, pis)
    old_atoms = {atom(r) for r in old}
    additions = {n: [r for r in rows if r['pi'] == n and atom(r) not in old_atoms] for n in PEOPLE}
    # Every new atomic claim is retained, including changes to known PI/work pairs.
    old_pairs = {(r['pi'], r.get('work'), r.get('oa')) for r in old}
    wanted_ids = {r.get('oa') for group in additions.values() for r in group if r.get('oa')}
    source = P.data('openalex-sweep.sqlite', 'michigan').resolve()
    before = C.fingerprint(source, content=False)
    if before != seal['canonical_inputs'].get(str(source)):
        raise ValueError('Raw sweep no longer matches the native input seal')
    originals, page_receipts = collections.defaultdict(list), []
    count = 0
    con = sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)
    try:
        for year, page, body in con.execute('select year,page,body from pages order by year,page'):
            works = json.loads(zlib.decompress(body))
            if isinstance(works, dict):
                works = works['results']
            ref = dict(year=year, page=page, compressed_sha256=digest(body), rows=len(works))
            page_receipts.append(ref)
            count += len(works)
            for ordinal, work in enumerate(works):
                if work.get('id') in wanted_ids:
                    originals[work['id']].append((dict(ref, ordinal_in_page=ordinal), work))
            if len(page_receipts) % 100 == 0:
                print('RAW_PAGES', len(page_receipts), 'WORKS', count, flush=True)
    finally:
        con.close()
    pi_works = P.data('pi-works.sqlite', 'michigan').resolve()
    pi_work_receipts = []
    with sqlite3.connect(pi_works.as_uri() + '?mode=ro', uri=True) as database:
        for work_id, body in database.execute('SELECT id,body FROM works'):
            if work_id in wanted_ids:
                work = json.loads(zlib.decompress(body))
                ref = dict(source=str(pi_works), work=work_id, compressed_sha256=digest(body), kind='pi_works')
                originals[work_id].append((ref, work))
                pi_work_receipts.append(ref)
    # Bind actual original faculty evidence: declared primary files plus retained
    # capture blobs. Old interpolation notes remain annotations, not literal source quotes.
    declared = collections.defaultdict(set)
    for logical in ('census-overrides-school.json', 'pi-publication-lists.json', 'identity-bindings-school.json', 'lab-coverage-reasons.json'):
        path = P.data(logical, 'michigan')
        if path.is_file():
            original_paths(read(path), declared)
            expected = seal['private_reviewed_sha256'].get(logical)
            if expected and sha(path) != expected:
                raise ValueError('Reviewed private input changed: ' + logical)
    original_paths([pis[n] for n in PEOPLE], declared)
    reviewed_source_documents = sealed_source_documents(candidate, seal)
    for _, document in reviewed_source_documents:
        original_paths(document, declared)
    evidence_shas = set()
    for n in PEOPLE:
        for r in additions[n]:
            a = r.get('appointment') or {}
            ev = [a['listing']] if a.get('listing') else [e for p in pis[n].get('periods', [])
                                                          if p.get('id') == a.get('periodId') for e in p.get('evidence') or []]
            evidence_shas.update(e.get('sha256') for e in ev if e.get('sha256'))
    certificates = gap_certificates(repository, seal['code_commit'], P)
    for n in PEOPLE:
        evidence_shas.update(l['sha256'] for l in pis[n].get('listings', []) if l.get('sha256'))
    for dept in certificates.get('department', {}).get('record', {}).values():
        for gap in dept.values():
            evidence_shas.update(p['sha256'] for p in gap.get('pages', []) if p.get('sha256'))
    source_formats = []
    proofs = source_proofs(evidence_shas, declared, seal, source_formats)
    dblp = {}
    dblp_receipts = []
    for logical, school in (('dblp-dump-persons.json.gz', None), ('dblp-dump-persons-school.json.gz', 'michigan')):
        path = P.data(logical, school) if school else P.data(logical)
        if path.is_file():
            doc = read(path)
            dblp.update(doc.get('persons', {}))
            dblp_receipts.append(dict(path=str(path.resolve()), sha256=sha(path)))
    ctx = common.Ctx('michigan', here=overlay)
    ctx.pis, ctx.pid0, ctx.dblp_persons = [pis[n] for n in PEOPLE], pis, {'persons': dblp}
    ctx.cwork = common.collection_work_matcher(common.read(P.data('collection.json.gz', 'michigan'))['works'])
    recovery = P.data('dblp-recovered.jsonl.gz', 'michigan')
    recovery_key = str(P.data('dblp-recovered.jsonl.gz', 'michigan', root=P.ROOT))
    recovery_sha = sha(recovery) if recovery.is_file() else None
    if recovery_sha != (seal['canonical_inputs'].get(recovery_key) or {}).get('sha256'):
        raise ValueError('Retained DBLP recoveries differ from the native input seal')
    papers.venue_tables(ctx)
    aff = re.compile(common.AFF['michigan'], re.I)
    # census.load gives the builder the complete institution URL, not its bare
    # charter token. The exact same value is required for derived lineage ties.
    ctx.inst, ctx.aff = 'https://openalex.org/' + common.INST['michigan'], aff
    cases = {}
    for n in PEOPLE:
        checks = []
        for r in additions[n]:
            failures = []
            au = r.get('authorship') or {}
            def evaluate_source(w, pos, a):
                scoped = common.school_scope_work(w, 'michigan')
                a_scoped = scoped['authorships'][pos]
                own = papers._authorship_school_via(scoped, a_scoped, ctx.inst, ctx.aff, school='michigan')
                rawdate = w.get('publication_date') or str(w.get('publication_year') or '')
                date_check = dict(checked=True, raw_date=rawdate, claim_date=r.get('date'),
                                  dated_by=r.get('dated_by'), **{'pass': False})
                replay_row = dict(r)
                try:
                    date, proof = papers.venue_version_date(w, ctx.dblp_venue[n], ctx)
                    date, proof = publisher_issue_dates.resolve(ctx, n, w, date, proof)
                    year = int(date[:4]) if proof else w.get('publication_year')
                    date_check.update(replayed_date=date, replayed_dated_by=proof, replayed_year=year)
                    date_check['pass'] = date == r.get('date') and proof == r.get('dated_by') and r.get('year') == year
                    replay_row.update(date=date, year=year)
                except (ValueError, KeyError, TypeError) as error:
                    date_check['parser_error'] = str(error)
                try:
                    app = appointment(replay_row, pis[n], bool(own), proofs, periods, certificates)
                except (ValueError, KeyError, TypeError) as error:
                    app = dict(checked=True, failures=['stock appointment parser failed: ' + str(error)], **{'pass': False})
                via = au.get('school_via') or []
                school_failure = None
                if papers.direct_via(via) and via != own[:3]:
                    school_failure = 'declared direct school basis differs from individual raw authorship'
                metadata_failures = []
                if common.ndoi(w.get('doi')) != common.ndoi(r.get('doi')):
                    metadata_failures.append('raw DOI differs from this native claim')
                if w.get('type') != r.get('type'):
                    metadata_failures.append('raw publication type differs from this native claim')
                return dict(school_via=own, date_check=date_check, appointment_check=app,
                            school_route_failure=school_failure, metadata_failures=metadata_failures)

            if r.get('identity') == 'dblp_person_page' and str(r.get('oa') or '').startswith('https://dblp.org/rec/'):
                app_check = appointment(r, pis[n], True, proofs, periods, certificates)
                reconciled = recovered_dblp_route(
                    r, pis[n], ctx, common, papers, app_check,
                    P.data('dblp-recover.sqlite', 'michigan', root=P.ROOT))
            else:
                reconciled = reconcile_source_witnesses(r, originals.get(r.get('oa'), []), evaluate_source)
            failures.extend(reconciled['failures'])
            exact_positions = reconciled['exact_native_projection_positions']
            checks.append(dict(claim={k: r.get(k) for k in ATOM}, claim_sha256=digest(atom(r).encode()),
                               known_pair_metadata_change=(n, r.get('work'), r.get('oa')) in old_pairs,
                               native_identity=r.get('identity'), native_authorship=au,
                               selected_raw_position=exact_positions[0] if len(exact_positions) == 1 else None,
                               equivalent_duplicate_positions_collapsed=reconciled['supported_positions']
                                   if not failures and len(reconciled['supported_positions']) > 1 else [],
                               native_school_route=au.get('school_via') or [], **reconciled,
                               verdict='fail' if failures else 'pass'))
        failures = [dict(claim_sha256=x['claim_sha256'], reasons=x['failures']) for x in checks if x['failures']]
        cases[n] = dict(verdict='fail' if failures else 'pass',
                        all_new_claims_checked=len(checks) == len(additions[n]),
                        all_dates_checked=all(x['date_check']['checked'] and x['appointment_check']['checked'] for x in checks),
                        all_raw_author_positions_checked=all(x['raw_authorship_checked'] for x in checks),
                        failures=failures, baseline_claim_count=sum(r['pi'] == n for r in old),
                        candidate_claim_count=sum(r['pi'] == n for r in rows), new_claim_count=len(additions[n]),
                        zero_new_claims=not additions[n], checked_claim_count=len(checks),
                        individual_school_affiliated_count=sum(x['individual_school_affiliated'] for x in checks),
                        other_school_route_count=sum(not x['individual_school_affiliated'] for x in checks),
                        checkrows=checks, held_leads=[x for x in checks if x['failures']])
    if C.fingerprint(source, content=False) != before:
        raise ValueError('Original sweep changed during mechanical scan')
    if recovery_sha != (sha(recovery) if recovery.is_file() else None):
        raise ValueError('Retained DBLP recoveries changed during mechanical replay')
    for logical, entry in manifest.items():
        if C.fingerprint(entry['path']) != entry['fingerprint']:
            raise ValueError('Native output changed during check: ' + logical)
    for logical, expected in (('input-seal.json', bindings['input_seal_sha256']),
                              ('native-output-manifest.json', bindings['native_output_manifest_sha256']),
                              ('output-receipt.json', bindings['output_receipt_sha256'])):
        if sha(candidate / logical) != expected:
            raise ValueError('Candidate binding changed during check: ' + logical)
    out.mkdir(parents=True)
    receipt = dict(**bindings, producer='codex-michigan-new-claims-mechanical-1209',
                   checker_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'), native_producer_commit=seal['code_commit'],
                   checker_source_sha256=sha(Path(__file__)), stock_helper_sha256=controls, source_repository=str(repository),
                   appointment_source_formats=source_formats,
                   reviewed_source_documents=[ref for ref, _ in reviewed_source_documents],
                   native_terminal_accounting=dict(job=match[1], state='COMPLETED', exit_code='0:0', raw=account.stdout),
                   baseline=dict(path=str(baseline), sha256=sha(baseline)),
                   pi_work_originals=pi_work_receipts,
                   raw_sweep=dict(path=str(source), input_seal_fingerprint=before, source_unchanged=True,
                                  pages_scanned=len(page_receipts), records_scanned=count, page_receipts=page_receipts),
                   dblp_inputs=dblp_receipts, per_person=cases, mechanical_only=True,
                   dblp_recovery_input=dict(path=str(recovery), sha256=recovery_sha,
                                            native_input_seal_path=recovery_key),
                   identity_source_people=list(identity_people),
                   additional_new_claim_people=sorted(set(PEOPLE) - set(identity_people)),
                   limits='Exact original metadata, affiliation projections, cited-source hashes and stock date/appointment rules only. No independent human per-paper accuracy or global identity acceptance is asserted. Non-direct affiliation routes remain explicitly labeled; this does not reapprove their scientific basis. Editions are identifiers associated with the admitted lead; only the actual new lead claim carries an appointment assertion.',
                   completed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                   verdict='pass' if all(c['verdict'] == 'pass' for c in cases.values()) else 'fail')
    case_receipts = {}
    for index, n in enumerate(PEOPLE, 1):
        path = out / ('person-' + str(index) + '.json')
        write(path, dict(**bindings, person=n, mechanical_only=True, **cases[n]))
        case_receipts[n] = dict(path=str(path), sha256=sha(path))
    receipt['per_person_receipts'] = case_receipts
    path = out / 'receipt.json'
    write(path, receipt)
    print(json.dumps(dict(path=str(path), sha256=sha(path), verdict=receipt['verdict'],
                          cases={n: {k: c[k] for k in ('verdict', 'new_claim_count', 'checked_claim_count')} for n, c in cases.items()}), ensure_ascii=False), flush=True)
    if receipt['verdict'] != 'pass':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
