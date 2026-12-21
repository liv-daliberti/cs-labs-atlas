"""Propose source-local LTI observations from the finite mixed-degree source list.

Produces facts for independent review, never native or scientific writes. A
generic student profile after a separate doctoral record is retained as dated
source provenance, without inventing a new doctoral phase.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from bs4 import BeautifulSoup
import atlas_paths as P
from pihier.names import Name, middle_conflict


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def norm(value):
    return re.sub(r'\s+', ' ', value).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('inspection', 'inventory', 'degree-facts', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    inspection = json.loads(args.inspection.read_text())
    inventory = json.loads(args.inventory.read_text())
    degree_facts = json.loads(args.degree_facts.read_text())
    native_path = P.data('students.json', 'cmu')
    assert hashlib.sha256(native_path.read_bytes()).hexdigest() == inventory['native_students_sha256']
    native = {(pi, m['person']): m for pi, rows in json.loads(native_path.read_text()).items() for m in rows}
    pis = {p['pi']: p for p in json.loads(P.data('pis.json', 'cmu').read_text())}
    doctoral_years = {}
    for fact in degree_facts['typed_pair_dispositions']:
        # A known earlier doctoral phase is a person-local fact even when that
        # degree named a different adviser. Reusing the same existing person ID
        # is not permission to join a new person or invent a later doctorate.
        if (fact['neutral_degree_levels'] == ['phd'] and type(fact['actual_academic_year']) is int
                and 'member_not_uniquely_bound_as_full_given_degree_author' not in fact['remaining_exceptions']):
            doctoral_years.setdefault(fact['person'], []).append(fact['actual_academic_year'])
    cases = {}
    for sha, entry in inspection.items():
        raw = Path(entry['raw_path']).read_bytes() if entry['original_verified'] else None
        if raw:
            assert hashlib.sha256(raw).hexdigest() == sha
            soup = BeautifulSoup(raw, 'html.parser')
        for member in entry['members']:
            key = (member['pi'], member['person'])
            before = native[key]
            case = cases.setdefault(key, dict(**member, before_native_sha256=digest(before),
                                             source_episodes=[], source_judgments=[], unresolved=[]))
            judgment = dict(original_sha256=sha, url=entry['url'], original_verified=bool(raw))
            case['source_judgments'].append(judgment)
            if not raw:
                judgment['disposition'] = 'withhold_unverified_source_claim_preserve_original_provenance_not_absence'
                continue
            url = entry['url']
            archived = re.search(r'/web/(\d{4})\d{4,10}', url)
            names = [before['name']] + list(before.get('aliases') or [])
            pi_names = pis[key[0]].get('names') or [key[0]]
            block = None
            if '/directory/' in url:
                candidates = soup.select('div.views-field-nothing')
                own = [node for node in candidates if any(norm(node.get_text(' ', strip=True)).casefold() == norm(n).casefold() for n in names)]
                if len(own) == 1:
                    block = norm(own[0].parent.get_text(' ', strip=True))
            elif '/people/students/' in url and not url.rstrip('/').endswith('index.html'):
                headings = [norm(h.get_text(' ', strip=True)) for h in soup.select('h1')]
                own = [h for h in headings if Name(names).match(h) and not middle_conflict(names, h)]
                if len(own) == 1:
                    chunks = []
                    for node in soup.find_all(['div', 'p']):
                        text = norm(node.get_text(' ', strip=True))
                        if 'Academic Advisor:' in text and len(text) < 1500:
                            chunks.append(text)
                    if chunks:
                        block = own[0] + ' … ' + min(chunks, key=len)
            judgment['literal_person_block'] = block
            if not block or 'Academic Advisor:' not in block:
                judgment['disposition'] = 'no_positive_target_PI_tie_in_this_local_block_preserve_institutional_provenance'
                continue
            adviser = re.split(r'Academic Advisor:\s*', block, maxsplit=1)[1]
            adviser = re.split(r'Employer Upon Graduation|Current Employer|Language Technologies Institute|School of Computer Science', adviser)[0].strip()
            parts = re.split(r'\s+and\s+|[,;&]', adviser)
            matching = [a.strip() for a in parts if Name(pi_names).match(a.strip()) and not middle_conflict(pi_names, a.strip())]
            judgment['literal_adviser'] = adviser
            judgment['registered_PI_matches'] = matching
            if not matching:
                judgment['disposition'] = 'local_block_does_not_positively_name_target_PI_no_new_alias'
                continue
            proof = dict(url=url, sha256=sha, quote=block, kind='reviewed_LTI_person_local_programme_adviser_block',
                         names_pi=True, quote_basis='Actual flattened local person card; ellipsis separates person heading from programme/adviser block.')
            # Source lists without a local adviser never reach this branch.
            # Archive year is a roster observation, never a span from capture.
            level = 'phd' if re.search(r'Ph\.?\s*D\.?', block, re.I) else 'masters' if re.search(r'Master', block, re.I) else 'student'
            year = int(archived.group(1)) if archived else entry['receipt']['year']
            previous_doctorate = [y for y in doctoral_years.get(key[1], []) if y < year]
            if not archived and previous_doctorate:
                episode = dict(original_sha256=sha, source=proof, role='member', years=[],
                               student_period_unproven=True, relationship='membership',
                               year_basis='generic_profile_phase_qualified_after_separate_doctoral_record',
                               qualification='Positive same-person named advising profile retained. Undated programme labels on a generic Students profile do not independently establish a new doctoral phase after the separately dated doctoral record; no absence or ended association inferred.')
                judgment['disposition'] = 'positive_advising_history_generic_profile_phase_held'
            else:
                episode = dict(original_sha256=sha, source=proof, role=level, years=[year],
                               relationship='advising', year_basis='actual_archived_roster_observation' if archived else 'owned_current_student_section_observation',
                               qualification='One actual source-year observation with an own named adviser, not an inherited interval or degree-conferral year.')
                judgment['disposition'] = 'positive_person_local_named_adviser_programme_observation'
            case['source_episodes'].append(episode)
    result = dict(school='cmu', author='codex-epfl-stage06-20261219', approval=False,
                  cases=list(cases.values()),
                  bindings=[dict(path=str(p.resolve()), sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in
                            (args.inspection, args.inventory, args.degree_facts, native_path)],
                  scientific_inputs_changed=False, native_written=False,
                  qualification='Proposed source-local facts, requiring separate exact source review before use as scientific repairs.')
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(cases=len(cases), sources=len(inspection),
                          episodes=sum(len(c['source_episodes']) for c in cases.values()))))


if __name__ == '__main__':
    main()
