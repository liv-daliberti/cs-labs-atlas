"""Capture the exact owned BioRob past-project roster link using the existing polite route."""
import datetime
import json
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
OUT = BASE / 'biorob-past-project-capture.r9.json'
URLS = ['https://www.epfl.ch/labs/biorob/students/past/']


def main():
    assert not OUT.exists(), 'Preserve every capture attempt'
    assert Path(R.captures_path('epfl')).resolve().is_relative_to((BASE / 'candidate').resolve())
    results = []
    for url in URLS:
        try:
            captured = R.capture('epfl', 'Auke Ijspeert', url)
            results.append(dict(requested_url=url, result=captured))
        except (SystemExit, OSError, ValueError) as exc:
            results.append(dict(requested_url=url, outcome='not_readable_or_refused', reason=str(exc)))
        payload = dict(school='epfl', pi='Auke Ijspeert', status='source_capture_only', parent_url='https://www.epfl.ch/labs/biorob/people/#content', parent_sha256='77d7dbcef96b31b72a13533a02b98882a7a156a53e16cfd14910e14028670d11', updated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), results=results, scientific_inputs_changed=False, native_changed=False, qualification='Original response bytes/status/timestamps are retained by student_recall.capture. No redirect approval, roster acceptance, student admission or final recall verdict is supplied here.')
        OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
        print(json.dumps(results[-1]))
    print('Capture attempts complete; independently read the originals before use.')


if __name__ == '__main__':
    main()
