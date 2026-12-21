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
                                    for name in ('Advisor(s)', 'Date', 'Degree Name')]
    result.update(quote=' … '.join(fragments), names_pi=True,
                  degree_date=metadata['actual_academic_date'],
                  quote_basis='Literal selected author and custom-field excerpts; ellipses separate excerpts.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('inventory', 'metadata', 'guards', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    inventory, metadata, guards = map(read, (args.inventory, args.metadata, args.guards))
    assert metadata['inventory_binding']['sha256'] == binding(args.inventory)['sha256']
    native = P.data('students.json', 'cmu')
    assert inventory['native_students_sha256'] == guards['native_students_sha256'] == binding(native)['sha256']
    facts = {(r['pi'], r['person']): r for r in metadata['cases']}
    before_guards = {(r['pi'], r['person']): r for r in guards['rows']}
    originals = Originals()
    proposed, pending, coverage = [], [], []
    counts = collections.Counter()
    for case in inventory['cases']:
        key = (case['pi'], case['person'])
        before = case['before_native']
        assert digest(before) == case['before_native_sha256']
        source_facts = {s['sha256']: s for s in facts[key]['source_facts']}
        typed = {sha: sf for sha, sf in source_facts.items()
                 if sf.get('source_type') == 'independently_verified_structured_degree_metadata'}
        if not typed:
            continue
        counts['degree_members'] += 1
        guard = before_guards[key]
        unresolved = []
        if not guard['before_corrections_sha256']:
            unresolved.append(dict(reason='Existing rename needs validation-time guard after prior rename'))
        after_relations, points, unaffected, archive_sources = [], [], [], []
        for index, relation in enumerate(before['relations']):
            other_sources = []
            for source in relation.get('sources') or []:
                sha = source['sha256']
                if sha not in typed:
                    other_sources.append(copy.deepcopy(source))
                    continue
                sf = typed[sha]
                if sf['source_exceptions']:
                    unresolved.append(dict(relation=index, sha256=sha,
                                           reason='Independent source exception requires exact judgment',
                                           exceptions=sf['source_exceptions']))
                    continue
                md = metadata['sources'][sha]
                raw = originals.get(sha, md['original_receipt'])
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
        after_relations = points + unaffected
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
        roles = sorted({r.get('role') for r in after_relations if r.get('role')})
        # An existing independently sourced nondegree role is retained for this
        # initial proposal. The full mixed-role source review must explicitly
        # approve any subsequent display-role replacement.
        if unaffected:
            roles = sorted(set(before.get('roles') or []) | set(roles))
        assert roles and after_relations
        reason = ('Whole source-family repair: selected academic degree Date replaces repository upload/capture years; '
                  'independent dated nondegree episodes and complete original preimage retained. No identity merge or inferred programme span.')
        decision = dict(school='cmu', pi=key[0], student=key[1], action='replace_relations',
                        expected_member_sha256=guard['before_corrections_sha256'],
                        relations=after_relations, roles=roles, reason=reason,
                        evidence=str(args.metadata.resolve()))
        proposed.append(dict(pi=key[0], person=key[1], name=case['name'],
                             before_native_sha256=digest(before), before_native=before,
                             before_validation_member=guard['before_corrections'],
                             after_decision=decision, point_sources=sorted(typed),
                             other_source_history=archive_sources))
        counts['proposed_member_corrections'] += 1
        counts['proposed_degree_points'] += len(points)
    result = dict(school='cmu', approval=False, scientific_inputs_changed=False,
                  bindings=[binding(p) for p in (args.inventory, args.metadata, args.guards, native)],
                  counts=dict(counts), cases=proposed, pending=pending, complete_degree_coverage=coverage,
                  qualification='This is a proposal, never an accepted source review or authorization to apply. Pending cases block whole-class closeout.')
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(result['counts']))


if __name__ == '__main__':
    main()
