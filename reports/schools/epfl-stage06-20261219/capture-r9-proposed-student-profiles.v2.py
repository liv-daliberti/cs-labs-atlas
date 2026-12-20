"""Capture only exact institutional profile links from the frozen48-name class."""
import datetime
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit, urljoin

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
OUT = BASE / 'proposed-student-profile-captures.r9.v2.json'
REPORT = Path(__file__).resolve().parent


def main():
    source = REPORT / 'r9-owned-current-profile-source-facts.json'
    expected = '397c55ca7dc68c11bc1aae9e55e077ad639d5fb123cd62b500358693bbbf549a'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
    assert Path(R.captures_path('epfl')).resolve().is_relative_to((BASE / 'candidate').resolve())
    facts = json.loads(source.read_text())
    targets = {}
    skipped = []
    for case in facts['cases']:
        for obs in case['observations']:
            for url in obs['person_hrefs']:
                original_href = url
                url = urljoin(obs['source']['source_url'], url)
                parsed = urlsplit(url)
                if parsed.scheme not in ('http', 'https') or parsed.hostname != 'people.epfl.ch':
                    skipped.append(dict(pi=case['pi'], name=case['name'], original_href=original_href, resolved_url=url, qualification='Not an exact institutional profile URL; no request made.'))
                    continue
                targets.setdefault(url, []).append(dict(pi=case['pi'], name=case['name'], parent_source=obs['source']))
    state = json.loads(OUT.read_text()) if OUT.exists() else dict(source_sha256=expected, results=[])
    assert state['source_sha256'] == expected
    state['skipped_noninstitutional_links'] = skipped
    done = {r['requested_url'] for r in state['results']}
    for url, contexts in sorted(targets.items()):
        if url in done:
            continue
        try:
            result = R.capture('epfl', contexts[0]['pi'], url)
            row = dict(requested_url=url, contexts=contexts, result=result)
        except (SystemExit, OSError, ValueError) as exc:
            row = dict(requested_url=url, contexts=contexts, status='not_readable_or_refused', reason=str(exc))
        state['results'].append(row)
        state.update(school='epfl', status='source_capture_only_no_admissions', total_exact_URLs=len(targets), updated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_inputs_changed=False, native_changed=False, qualification='Existing originals are reused under student_recall.capture; their actual original timestamps remain unchanged. Every live fetch uses the standard robots/host/refusal/redirect/politeness route. Capture is not role, school, identity or admission approval.')
        OUT.write_text(json.dumps(state, indent=2, ensure_ascii=False) + '\n')
        print(json.dumps(dict(requested_url=url, result=row.get('result'), status=row.get('status'), reason=row.get('reason'))), flush=True)
    print('Exact institutional profile capture inventory complete.', flush=True)


if __name__ == '__main__':
    main()
