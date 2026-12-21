"""Read-only independent checks of the frozen degree metadata class; never approve repairs."""
import argparse
import collections
import datetime
import gzip
import hashlib
import html
import json
import re
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P
from pihier.names import Name, middle_conflict, name_toks


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def bind(path):
    return dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def clean_advisers(value):
    chunks = re.split(r'[\n;,/]|\band\b|\s+&\s+', str(value or ''), flags=re.I)
    return [re.sub(r'^(?:(?:Dr\.|Dr\s|Prof\.|Professor\s)\s*)+', '', s.strip())
            for s in chunks if s.strip()]


def name_match(names, raw):
    if not Name(names).match(raw) or middle_conflict(names, raw):
        return 'unmatched_or_middle_conflict'
    rt = name_toks(raw)
    if len(rt) < 2 or len(rt[0]) < 2:
        return 'initial_or_partial_requires_review'
    if not any(len(t := name_toks(n)) >= 2 and len(t[0]) >= 2 for n in names):
        return 'initial_or_partial_requires_review'
    return 'existing_matcher_full_given_name'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    inventory = json.loads(args.inventory.read_text())
    pis_path = P.data('pis.json', 'cmu')
    pis = {r['pi']: r for r in json.loads(pis_path.read_text())}
    connections = {}

    def original(sha, receipt):
        path, table = receipt['store'], receipt['table']
        assert re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', table)
        if path not in connections:
            connections[path] = sqlite3.connect('file:' + path + '?mode=ro', uri=True)
            connections[path].row_factory = sqlite3.Row
        db = connections[path]
        records = db.execute('SELECT * FROM ' + table + ' WHERE sha256=?', (sha,)).fetchall()
        for row in records:
            for field in ('content', 'raw_zlib', 'body'):
                blob = dict(row).get(field)
                if blob is None:
                    continue
                blob = blob.encode() if isinstance(blob, str) else bytes(blob)
                choices = [('raw', blob)]
                for kind, decode in [('gzip', gzip.decompress), ('zlib', zlib.decompress)]:
                    try:
                        choices.append((kind, decode(blob)))
                    except (OSError, ValueError, EOFError, zlib.error):
                        pass
                for kind, raw in choices:
                    if hashlib.sha256(raw).hexdigest() == sha:
                        return raw, dict(store=path, table=table, id=dict(row).get('id'),
                                         decoded_from=kind, raw_sha256_verified=True)
        raise ValueError('Exact original not recovered: ' + sha)

    output_sources, raw_failures = {}, []
    totals = collections.Counter()
    for sha, supplied in inventory['sources'].items():
        try:
            raw, receipt = original(sha, supplied['receipt'])
        except ValueError as error:
            raw_failures.append(dict(sha256=sha, error=str(error)))
            continue
        totals['originals_independently_rehashed'] += 1
        if supplied['source_type'] == 'structured_repository_degree_record':
            doc = json.loads(raw)
            fields = doc.get('custom_fields') or []
            selected = {f['name']: f.get('value') for f in fields if f.get('name') in
                        {'Date', 'Degree Name', 'Degree Type', 'Thesis Department', 'Advisor(s)'}}
            comparisons = dict(authors=doc.get('authors') or [], actual_date=selected.get('Date', ''),
                               degree_name=selected.get('Degree Name', []),
                               degree_type=selected.get('Degree Type', []),
                               thesis_department=selected.get('Thesis Department', []),
                               advisors=selected.get('Advisor(s)', ''))
            disagreements = {k: dict(actual=v, inventory=supplied.get(k))
                             for k, v in comparisons.items() if supplied.get(k) != v}
            date = str(selected.get('Date') or '')
            try:
                academic_date = datetime.date.fromisoformat(date)
                year = academic_date.year
            except ValueError:
                academic_date, year = None, None
            degree_names = selected.get('Degree Name') or []
            if isinstance(degree_names, str):
                degree_names = [degree_names]
            levels = set()
            unknown = []
            for label in degree_names:
                if re.search(r'\bPh\.?\s*D\.?\b|Doctor of Philosophy', label, re.I):
                    levels.add('phd')
                elif re.search(r'^Master|^MS\b', label, re.I):
                    levels.add('masters')
                else:
                    unknown.append(label)
            source_exceptions = []
            if disagreements:
                source_exceptions.append('inventory_selected_fields_disagree_with_original')
            if len(comparisons['authors']) != 1:
                source_exceptions.append('not_exactly_one_named_degree_author')
            if len(levels) != 1 or unknown:
                source_exceptions.append('ambiguous_or_unmapped_selected_degree_name')
            if academic_date is None:
                source_exceptions.append('missing_or_invalid_academic_Date')
            if year and year < 2016:
                source_exceptions.append('academic_degree_point_before_school_window')
            if year and year > 2026:
                source_exceptions.append('academic_degree_point_after_school_window')
            if not comparisons['advisors']:
                source_exceptions.append('no_named_typed_adviser')
            degree_type = selected.get('Degree Type') or []
            if 'phd' in levels and degree_type != ['Dissertation']:
                source_exceptions.append('doctoral_name_type_needs_review')
            if 'masters' in levels and degree_type != ["Master's Thesis"]:
                source_exceptions.append('masters_name_type_needs_review')
            result = dict(sha256=sha, original_receipt=receipt,
                          source_type='independently_verified_structured_degree_metadata',
                          selected_fields=selected, authors=doc.get('authors') or [],
                          defined_type_name=doc.get('defined_type_name'),
                          actual_academic_date=date or None, actual_academic_year=year,
                          neutral_degree_levels=sorted(levels),
                          published_date=doc.get('published_date'), timeline=doc.get('timeline'),
                          inventory_field_disagreements=disagreements,
                          exceptions=source_exceptions,
                          rule='A named academic Date is a degree-level point, not a programme interval, current student role, conferral or deposit/capture year.')
            totals['structured_originals_verified'] += 1
            totals['academic_date_' + str(year)] += 1
        else:
            soup = BeautifulSoup(raw, 'html.parser')
            for node in soup.select('script,style,noscript,nav,footer'):
                node.decompose()
            visible = re.sub(r'\s+', ' ', html.unescape(soup.get_text(' ', strip=True))).strip()
            url = supplied['receipt'].get('url') or supplied['receipt'].get('capture_url') or ''
            is_alumni = 'lti.' in url and '/alumni/' in url
            points = []
            if is_alumni:
                for match in re.finditer(r'(?P<label>Ph\.?D\.?[^\d]{0,100}|Master[^\d]{0,100})[,\s]+(?P<year>20\d{2})', visible):
                    label = match.group('label').strip()
                    points.append(dict(literal=match.group(), degree_label=label,
                                       year=int(match.group('year')),
                                       neutral_role='phd' if re.match(r'Ph\.?D', label, re.I) else 'masters'))
            adviser = re.search(r'Academic Advisor\s*:\s*(.*?)(?:Employer Upon Graduation|Current Employer|$)', visible)
            cohort = re.search(r'Class of (20\d{2})', visible)
            result = dict(sha256=sha, original_receipt=receipt,
                          source_type='LTI_alumni_person_local_metadata' if is_alumni else 'other_exact_original_requires_person_local_judgment',
                          title=soup.title.get_text(' ', strip=True) if soup.title else '',
                          subject_h1=[h.get_text(' ', strip=True) for h in soup.select('h1')],
                          printed_degree_points=points,
                          printed_academic_adviser=adviser.group(1).strip() if adviser else None,
                          printed_cohort_year=int(cohort.group(1)) if cohort else None,
                          multi_degree_global_adviser_scope_requires_review=len(points) > 1,
                          metadata_visible=visible[:3500] if is_alumni else None,
                          no_date_or_degree_claim_approved=True)
            totals['LTI_alumni_raw_verified' if is_alumni else 'other_raw_verified'] += 1
        output_sources[sha] = result

    output_cases, exceptions = [], []
    for case in inventory['cases']:
        assert digest(case['before_native']) == case['before_native_sha256']
        assert digest(case['actual_gather_before']) == case['actual_gather_before_sha256']
        names = [case['name']] + list(case['before_native'].get('aliases') or [])
        pi_names = list((pis.get(case['pi']) or {}).get('names') or [case['pi']])
        source_facts = []
        for sha in sorted({s['sha256'] for s in case['source_refs']}):
            source = output_sources.get(sha)
            if not source:
                source_facts.append(dict(sha256=sha, interpretation='original_unavailable_no_degree_date_inference'))
                continue
            kind = source['source_type']
            if kind == 'independently_verified_structured_degree_metadata':
                authors = source['authors']
                author_matches = [(a.get('full_name'), name_match(names, a.get('full_name') or '')) for a in authors]
                advisers = clean_advisers(source['selected_fields'].get('Advisor(s)'))
                adviser_matches = [(a, name_match(pi_names, a)) for a in advisers]
                valid_authors = [n for n, status in author_matches if status == 'existing_matcher_full_given_name']
                valid_advisers = [n for n, status in adviser_matches if status == 'existing_matcher_full_given_name']
                problems = list(source['exceptions'])
                if len(valid_authors) != 1:
                    problems.append('member_not_uniquely_bound_as_full_given_degree_author')
                if not valid_advisers:
                    problems.append('target_PI_not_positively_named_as_full_given_typed_adviser')
                sf = dict(sha256=sha, source_type=kind, actual_academic_date=source['actual_academic_date'],
                          actual_academic_year=source['actual_academic_year'],
                          neutral_degree_levels=source['neutral_degree_levels'],
                          author_matches=author_matches, adviser_matches=adviser_matches,
                          raw_adviser_field=source['selected_fields'].get('Advisor(s)'),
                          source_exceptions=problems,
                          point_support='positive_named_author_adviser_academic_degree_point' if not problems else 'manual_source_exception_no_automatic_PI_degree_point')
                if problems:
                    exceptions.append(dict(pi=case['pi'], person=case['person'], name=case['name'], **sf))
                totals['typed_member_source_pairs_verified'] += 1
            else:
                sf = dict(sha256=sha, source_type=kind,
                          printed_degree_points=source.get('printed_degree_points'),
                          printed_academic_adviser=source.get('printed_academic_adviser'),
                          interpretation='person_local_role_date_adviser_review_required_not_schema_approval')
            source_facts.append(sf)
        output_cases.append(dict(pi=case['pi'], person=case['person'], name=case['name'],
                                 before_native_sha256=case['before_native_sha256'],
                                 actual_postgather_sha256_not_correction_guard=case['actual_gather_before_sha256'],
                                 mixed_global_roles=case['mixed_global_roles'],
                                 source_facts=source_facts))
    for db in connections.values():
        db.close()
    report = dict(school='cmu', reviewer='codex-cmu-homes-review-20261220',
                  inventory_binding=bind(args.inventory), existing_PI_alias_binding=bind(pis_path),
                  reviewed_on=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  counts=dict(totals), raw_recovery_failures=raw_failures,
                  inventory_unavailable_originals=inventory['missing_original_sha256'],
                  sources=output_sources, cases=output_cases, typed_pair_exceptions=exceptions,
                  no_abstract_description_methods_or_math_fields_used=True,
                  no_source_science_native_audit_or_identity_writes=True,
                  machine_metadata_verification_only_not_mutation_approval=True,
                  guard_qualification='Actual mutation guards must be captured before S.corrections, not this inventory postgather digest. Preserve independent own-role episodes and all preimages.')
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=bind(args.out), counts=dict(totals),
                          typed_pair_exceptions=len(exceptions), raw_failures=len(raw_failures))))


if __name__ == '__main__':
    main()
