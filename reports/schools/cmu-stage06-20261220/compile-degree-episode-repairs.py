"""Compile proposed source-local degree corrections; never write science or native data.

The independent metadata inventory establishes selected fields, not programme
intervals. Exceptions remain explicit until a separate source judgment resolves
them. Every mutation uses the actual before-corrections member guard.
"""
import argparse
import collections
import copy
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import zlib

from bs4 import BeautifulSoup
import atlas_paths as P


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def binding(path):
    return dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def read(path):
    return json.loads(path.read_text())


class Originals:
    def __init__(self):
        self.connections = {}
        self.cache = {}

    def get(self, sha, receipt):
        if sha in self.cache:
            return self.cache[sha]
        path, table = receipt['store'], receipt['table']
        assert re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', table)
        if path not in self.connections:
            db = sqlite3.connect(Path(path).as_uri() + '?mode=ro', uri=True)
            db.row_factory = sqlite3.Row
            self.connections[path] = db
        for row in self.connections[path].execute('SELECT * FROM ' + table + ' WHERE sha256=?', (sha,)):
            for key in ('content', 'raw_zlib', 'body'):
                blob = dict(row).get(key)
                if not blob:
                    continue
                blob = blob.encode() if isinstance(blob, str) else bytes(blob)
                choices = [blob]
                for decode in (gzip.decompress, zlib.decompress):
                    try:
                        choices.append(decode(blob))
                    except (OSError, EOFError, ValueError, zlib.error):
                        pass
                for raw in choices:
                    if hashlib.sha256(raw).hexdigest() == sha:
                        self.cache[sha] = raw
                        return raw
        raise ValueError('Original response bytes unavailable: ' + sha)


def literal_selected_field(raw, name, value):
    """Select the actual value adjacent to this field name, never settings.options."""
    text = raw.decode('utf-8')
    decoder = json.JSONDecoder()
    for match in re.finditer(r'"name"\s*:\s*' + re.escape(json.dumps(name)) + r'\s*,\s*"value"\s*:\s*', text):
        actual, length = decoder.raw_decode(text[match.end():])
        if actual == value:
            return text[match.start():match.end() + length]
    raise ValueError('Literal selected field not found: ' + name)


def point_source(source, metadata, raw):
    result = copy.deepcopy(source)
    fields = metadata['selected_fields']
    text = raw.decode('utf-8')
    author = metadata['authors'][0]['full_name']
    author_literal = None
    for match in re.finditer(r'"full_name"\s*:\s*("(?:[^"\\]|\\.)*")', text):
        if json.loads(match.group(1)) == author:
            author_literal = match.group()
            break
    assert author_literal, 'No literal author field'
    fragments = [author_literal] + [literal_selected_field(raw, name, fields[name])
                                    for name in ('Advisor(s)', 'Date', 'Degree Name') if name in fields]
    result.update(quote=' … '.join(fragments), names_pi=True,
                  degree_date=metadata['actual_academic_date'],
                  quote_basis='Literal selected author and custom-field excerpts; ellipses separate excerpts.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('inventory', 'metadata', 'source-facts', 'guards', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--episode-facts', type=Path, action='append', default=[])
    args = parser.parse_args()
    assert not args.out.exists()
    inventory, metadata, guards = map(read, (args.inventory, args.metadata, args.guards))
    judgments = read(args.source_facts)
    assert judgments['machine_facts_binding']['sha256'] == binding(args.metadata)['sha256']
    pair_judgments = {(r['pi'], r['person'], r['sha256']): r for r in judgments['typed_pair_dispositions']}
    lti_judgments = {}
    for source in judgments['LTI_source_and_member_dispositions']:
        for member in source['member_source_dispositions']:
            lti_judgments[(member['pi'], member['person'], source['sha256'])] = (source, member)
    assert metadata['inventory_binding']['sha256'] == binding(args.inventory)['sha256']
    native = P.data('students.json', 'cmu')
    assert inventory['native_students_sha256'] == guards['native_students_sha256'] == binding(native)['sha256']
    facts = {(r['pi'], r['person']): r for r in metadata['cases']}
    before_guards = {(r['pi'], r['person']): r for r in guards['rows']}
    native_members = {(pi, r['person']): r for pi, members in read(native).items() for r in members}
    episode_facts, covered_sources, episode_receipts = {}, {}, {}
    for path in args.episode_facts:
        report = read(path)
        for case in report['cases']:
            key = (case['pi'], case['person'])
            assert case['before_native_sha256'] == digest(native_members[key]), 'Episode preimage mismatch: ' + str(key)
            episode_facts.setdefault(key, []).extend(case.get('source_episodes') or [])
            refs = list(case.get('source_judgments') or []) + list(case.get('RI_source_refs') or [])
            refs += list(case.get('source_refs') or []) + list(case.get('source_episodes') or [])
            if case.get('original_sha256'):
                refs.append(dict(original_sha256=case['original_sha256'], disposition=case.get('recommended_handling')))
            for ref in refs:
                sha = ref.get('original_sha256') or ref.get('sha256')
                assert sha and re.fullmatch(r'[0-9a-f]{64}', sha), 'Source-family coverage needs an original hash'
                covered_sources.setdefault(key, set()).add(sha)
                episode_receipts.setdefault((key, sha), []).append(dict(report=binding(path), fact=ref,
                                                                       verification_limits=case.get('unresolved') or []))
    all_cases = {(c['pi'], c['person']): c for c in inventory['cases']}
    for key in episode_facts:
        all_cases.setdefault(key, dict(pi=key[0], person=key[1], name=native_members[key]['name'],
                                       before_native=native_members[key], before_native_sha256=digest(native_members[key])))
    originals = Originals()
    proposed, pending, coverage = [], [], []
    counts = collections.Counter()
    for case in all_cases.values():
        key = (case['pi'], case['person'])
        before = case['before_native']
        assert digest(before) == case['before_native_sha256']
        source_facts = {s['sha256']: s for s in facts.get(key, {}).get('source_facts', [])}
        typed = {sha: sf for sha, sf in source_facts.items()
                 if sf.get('source_type') == 'independently_verified_structured_degree_metadata'}
        lti = {sha for pi, person, sha in lti_judgments if (pi, person) == key}
        if not typed and not lti and key not in episode_facts:
            continue
        counts['degree_members'] += 1
        guard = before_guards[key]
        unresolved = []
        guard_hash = guard['before_corrections_sha256']
        guard_member = guard['before_corrections']
        if not guard_hash and guard.get('after_existing_hook_before_source_resolution_sha256'):
            guard_hash = guard['after_existing_hook_before_source_resolution_sha256']
            guard_member = guard['after_existing_hook_before_source_resolution']
        if not guard_hash:
            unresolved.append(dict(reason='Existing rename needs validation-time guard after prior rename'))
        after_relations, points, unaffected, holds, archive_sources = [], [], [], [], []
        for index, relation in enumerate(before['relations']):
            other_sources = []
            for source in relation.get('sources') or []:
                sha = source['sha256']
                if sha in covered_sources.get(key, set()):
                    archive_sources.append(dict(original_relation=index, source=source,
                                                reviewed_source_disposition=episode_receipts[(key, sha)]))
                    for episode in episode_facts.get(key, []):
                        if episode['original_sha256'] != sha:
                            continue
                        proof = copy.deepcopy(episode['source'])
                        level = {'phd_alumnus': 'phd', 'phd_student': 'phd', 'masters_alumnus': 'masters',
                                 'masters_student': 'masters'}.get(episode['role'], episode['role'])
                        replacement = dict(type='researched_advising' if 'advis' in episode['relationship'] else 'researched_membership',
                                           role=level, years=episode['years'], sources=[proof] + copy.deepcopy(episode.get('additional_sources') or []),
                                           years_basis=episode['year_basis'], qualification=episode.get('qualification') or '')
                        if episode.get('student_period_unproven'):
                            replacement['student_period_unproven'] = True
                        if episode.get('outside_2016_2026_window'):
                            replacement.update(type='researched_membership', role='member', years=[], student_period_unproven=True)
                            replacement['qualification'] += ' Printed outside-window academic date is preserved in source proof, not an in-window student period.'
                        points.append(replacement)
                    continue
                if sha in lti:
                    sj, mj = lti_judgments[(*key, sha)]
                    archive_sources.append(dict(original_relation=index, source=source,
                                                reviewed_source_disposition=mj))
                    profile_raw = originals.get(sha, sj['original_receipt'])
                    if not mj['existing_person_matches_subject'] or not mj['existing_PI_matches_literal_adviser']:
                        continue
                    quote_parts = list(sj['subject_h1']) + [el['text'] for el in sj['original_HTML_elements']
                                                          if re.search(r'Academic Advis(?:or|er)s?\s*:', el['text'])]
                    if len(quote_parts) == len(sj['subject_h1']):
                        # Some old profiles put the adviser outside the degree
                        # divs retained by the source-review excerpt inventory.
                        # Use actual verified original text, never synthesize a
                        # quote from the parsed adviser value.
                        soup = BeautifulSoup(profile_raw, 'html.parser')
                        for node in soup.select('script,style,noscript,nav,footer'):
                            node.decompose()
                        visible = re.sub(r'\s+', ' ', soup.get_text(' ', strip=True)).strip()
                        match = re.search(r'Academic Advis(?:or|er)s?\s*:', visible, re.I)
                        assert match, 'Reviewed adviser literal not found in original: ' + sha
                        quote_parts.append(visible[match.start():match.end() + len(sj['literal_academic_adviser']) + 40])
                        for label in sj['literal_degree_labels']:
                            literal = label['literal_label']
                            position = visible.find(literal)
                            assert position >= 0, 'Reviewed degree label not found in original: ' + sha
                            quote_parts.append(visible[position:position + len(literal) + 12])
                    assert len(quote_parts) > len(sj['subject_h1'])
                    proof = copy.deepcopy(source)
                    proof.update(quote=' … '.join(quote_parts), names_pi=True,
                                 quote_basis='Literal person heading and degree/adviser block; ellipses separate excerpts.')
                    dp = mj['degree_point']
                    if dp:
                        points.append(dict(type='researched_advising', years=[dp['year']], role=dp['neutral_role'],
                                           sources=[proof], years_basis='literal_single_degree_record_point',
                                           qualification='One printed degree-record point, not capture year, programme interval or current status.'))
                    else:
                        holds.append(dict(type='researched_membership', years=[], role='member',
                                          student_period_unproven=True, sources=[proof],
                                          qualification='Positive named advising history retained; multiple or undated degree labels do not establish a target-PI student period.'))
                    continue
                if sha not in typed:
                    other_sources.append(copy.deepcopy(source))
                    continue
                sf = pair_judgments[(*key, sha)]
                archive_sources.append(dict(original_relation=index, source=source,
                                            reviewed_source_disposition=sf))
                md = metadata['sources'][sha]
                raw = originals.get(sha, md['original_receipt'])
                if sf['disposition'] != 'positive_named_author_adviser_academic_degree_point':
                    date_only = {'missing_or_invalid_academic_Date', 'academic_degree_point_before_school_window',
                                 'academic_degree_point_after_school_window'}
                    problems = set(sf['remaining_exceptions'])
                    if problems and problems <= date_only:
                        proof = point_source(source, md, raw)
                        holds.append(dict(type='researched_membership', years=[], role='member',
                                          student_period_unproven=True, sources=[proof],
                                          qualification='Positive named degree-advising history, without a proven student period inside 2016–2026. Exact source date retained; upload and capture dates confer no student year.'))
                    # A source naming another author/adviser is retained in the
                    # journal, never silently attributed to this PI/person.
                    continue
                proof = point_source(source, md, raw)
                level, = sf['neutral_degree_levels']
                point = dict(type='researched_advising', years=[sf['actual_academic_year']], role=level,
                             sources=[proof], years_basis='stated_academic_degree_date_point',
                             qualification='The repository academic Date is one degree-record year, not a continuous programme, current status, conferral, deposit or capture year.')
                if digest(point) not in {digest(r) for r in points}:
                    points.append(point)
            if other_sources:
                # Bare or undated alumni index references are not independent
                # dated student observations. They remain in the immutable
                # preimage and explicit source journal while a positive source
                # review determines their own role and period.
                alumni = [s for s in other_sources if '/alumni' in (s.get('url') or '')]
                quoted = [s for s in other_sources if s not in alumni and (s.get('quote') or '').strip()]
                bare = [s for s in other_sources if s not in alumni and s not in quoted]
                if alumni or bare:
                    unresolved.append(dict(relation=index, reason='Nondegree source needs independent source-local episode qualification',
                                           sources=alumni + bare))
                if quoted:
                    kept = copy.deepcopy(relation)
                    kept['sources'] = quoted
                    unaffected.append(kept)
        after_relations = points + unaffected + holds
        unique = []
        for relation in after_relations:
            if digest(relation) not in {digest(r) for r in unique}:
                unique.append(relation)
        after_relations = unique
        coverage.append(dict(pi=key[0], person=key[1], name=case['name'],
                             typed_sources=sorted(typed), unresolved=unresolved,
                             point_count=len(points), independent_episode_count=len(unaffected)))
        if unresolved:
            pending.append(coverage[-1])
            counts['pending_member_judgments'] += 1
            continue
        if not after_relations and covered_sources.get(key):
            # A missing original or source-local adviser gap is not a positive
            # contradiction of the old documented association. Keep the old
            # quoted history, explicitly outside every student time window,
            # rather than deleting the person to improve an accuracy sample.
            old_sources = [copy.deepcopy(s) for rel in before['relations'] for s in rel.get('sources') or []
                           if (s.get('quote') or '').strip() and s.get('names_pi') is True and s['sha256'] not in typed]
            if old_sources:
                after_relations = [dict(type='researched_membership', role='member', years=[],
                                        student_period_unproven=True, sources=old_sources,
                                        qualification='Preserved previously documented association with an explicit source verification limit. No current student status, doctoral phase, in-window student year, new own-adviser claim or absence conclusion is asserted. Complete source-specific findings remain in the reviewed repair journal.')]
            else:
                coverage[-1]['unresolved'].append(dict(reason='No quoted historical proof remains; source verification gap cannot authorize pair deletion'))
                pending.append(coverage[-1])
                counts['pending_member_judgments'] += 1
                continue
        if not after_relations:
            coverage[-1]['unresolved'].append(dict(reason='No positively reviewed surviving episode: every proposed pair withdrawal requires separate exact source judgment, not a missing/variant metadata inference'))
            pending.append(coverage[-1])
            counts['pending_member_judgments'] += 1
            continue
        roles = sorted({r.get('role') for r in after_relations if r.get('role')})
        # An existing independently sourced nondegree role is retained for this
        # initial proposal. The full mixed-role source review must explicitly
        # approve any subsequent display-role replacement.
        if unaffected:
            roles = sorted(set(before.get('roles') or []) | set(roles))
        assert roles or not after_relations
        reason = ('Whole source-family repair: selected academic degree Date replaces repository upload/capture years; '
                  'independent dated nondegree episodes and complete original preimage retained. No identity merge or inferred programme span.')
        decision = dict(school='cmu', pi=key[0], student=key[1], action='replace_relations' if after_relations else 'drop',
                        expected_member_sha256=guard_hash,
                        reason=reason,
                        evidence=str(args.metadata.resolve()))
        if after_relations:
            decision.update(relations=after_relations, roles=roles)
        else:
            decision['reason'] = ('Withhold this own-PI member assertion: every claimed source fails positive same-author/target-adviser binding. '
                                  'All source metadata and preimages remain in the reviewed journal; no global person exclusion or absence finding.')
        proposed.append(dict(pi=key[0], person=key[1], name=case['name'],
                             before_native_sha256=digest(before), before_native=before,
                             before_validation_member=guard_member,
                             after_decision=decision, point_sources=sorted(typed),
                             other_source_history=archive_sources))
        counts['proposed_member_corrections'] += 1
        counts['proposed_degree_points'] += len(points)
    result = dict(school='cmu', approval=False, scientific_inputs_changed=False,
                  bindings=[binding(p) for p in (args.inventory, args.metadata, args.source_facts, args.guards, native, *args.episode_facts)],
                  counts=dict(counts), cases=proposed, pending=pending, complete_degree_coverage=coverage,
                  qualification='This is a proposal, never an accepted source review or authorization to apply. Pending cases block whole-class closeout.')
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(result['counts']))


if __name__ == '__main__':
    main()
