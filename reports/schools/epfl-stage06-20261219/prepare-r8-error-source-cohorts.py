"""Freeze complete original roster blocks behind the two failed R8 cases."""
import hashlib
import json
import re
import runpy
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def main():
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())
    output = REPORT / 'proposed-r8-error-source-cohort-facts.json'
    assert not output.exists(), 'Preserve earlier source-fact versions'
    specifications = [
        ('Mark Pauly', 'https://www.epfl.ch/labs/gcm/team/',
         '8dd20f149b9a8dea54ba900ea6aaddf3515e0ce392da154c7408cc23ff18a10d',
         ['Visitors', 'Summer Interns'], 'Other Past Members'),
        ('Pascal Frossard', 'https://www.epfl.ch/labs/lts4/people/people-former/',
         '8c87f93bbc50b1f5ebfb904e911b0bbde7ab4c8dbd93f859edfabf81cf1890df',
         ['Alumni', 'Researchers', 'Visiting Faculty', 'Students', 'Visitors & Research interns'],
         'About'),
    ]
    sources = []
    for pi, url, sha, headings, stop in specifications:
        version = H['original'](url, sha)
        assert version and hashlib.sha256(version['raw']).hexdigest() == sha
        lines = version['text'].splitlines()
        start = lines.index(headings[0])
        end = next(i for i in range(start + 1, len(lines)) if lines[i] == stop)
        entries = []
        section = None
        for line in lines[start:end]:
            if line in headings:
                section = line
                continue
            if pi == 'Mark Pauly' and re.search(r'\b20\d\d\b', line):
                assert entries and entries[-1]['section'] == section
                entries[-1]['literal_date'] = line
                entries[-1]['quote'] += ' ' + line
                continue
            name = line if pi == 'Mark Pauly' else re.split(r'\s*,\s*', line, maxsplit=1)[0]
            entries.append(dict(section=section, source_name=name, quote=line))
        for entry in entries:
            assert R.norm_text(entry['quote']) in R.page_text(version['raw'])
            entry['literal_years'] = [int(y) for y in re.findall(r'\b(?:19|20)\d{2}\b', entry['quote'])]
            entry['native_matches'] = [row for row in native[pi]
                                       if R.name_match(entry['source_name'], row['name'])]
            entry['name_matching_is_not_identity_approval'] = True
        sources.append(dict(pi=pi, source=H['summary'](version), entries=entries))

    # Same retained-native format class: a short PhD credential quote selected
    # as an automatic doctoral role without its complete role/school context.
    credential_cases = []
    for pi, rows in native.items():
        for member in rows:
            for relation in member['relations']:
                if not relation.get('auto') or relation.get('role') != 'phd':
                    continue
                for source in relation.get('sources', []):
                    quote = source.get('quote', '')
                    if not re.search(r'\bPh\.?D\.?\b', quote, re.I):
                        continue
                    if re.search(r'student|candidate|doctoral|thesis|dissertation|advisor|adviser|supervis|Since|Alumn|Graduat', quote, re.I):
                        continue
                    url, sha = source['url'], source['sha256']
                    assert not R.THESIS_URL.search(url)
                    version = H['original'](url, sha)
                    assert version
                    lines = version['text'].splitlines()
                    indices = [i for i, line in enumerate(lines)
                               if R.norm_text(quote) in R.norm_text(line)]
                    assert indices, (pi, member['name'])
                    contexts = ['\n'.join(lines[max(0, i - 2):i + 3]) for i in indices]
                    credential_cases.append(dict(pi=pi, name=member['name'], member=member,
                                                 source=H['summary'](version), contexts=contexts))
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='source_facts_pending_independent_review_not_repair_approval',
                  native_job=33026033,
                  students_sha256=hashlib.sha256(native_path.read_bytes()).hexdigest(),
                  qualification='Complete literal source blocks and retained native comparisons. No admission, identity merge, scientific mutation, repair approval or audit pass is granted. Literal years include unrelated later jobs and must be individually scoped. Existing programme episodes must survive any later typed membership correction.',
                  sources=sources, credential_quote_cases=credential_cases)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), source_entries=sum(len(x['entries']) for x in sources),
                          credential_cases=len(credential_cases))))


if __name__ == '__main__':
    main()
