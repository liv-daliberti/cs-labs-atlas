"""Freeze the native frame and exact source decisions before the next private stage."""
import argparse
import datetime
import hashlib
import json
import shutil

import atlas_paths as P


def checkpoint(school, stage):
    root = P.SCRATCH / 'penn-uci-papers-20261208'
    out = root / f'{stage}-frames' / school
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for name in ('pis.json', 'lab_papers.jsonl.gz', 'students.json', 'student_papers.jsonl.gz',
                 'report.json', 'proposals.json', 'census-faculty.json', 'dblp-ids.json',
                 'homepage-identity.json', 'openalex-identity-review.json', 'census-overrides.json',
                 'dblp-dump-persons-school.json.gz', 'dblp-dump-pages-school.json.gz',
                 'dblp-recovered.jsonl.gz', 'labpage-recovered.jsonl.gz'):
        source = P.data(name, school) if name != 'census-overrides.json' else P.data(name)
        if source.exists():
            destination = out / name
            shutil.copy2(source, destination)
            files.append(dict(source=str(source), frozen=str(destination),
                              sha256=hashlib.sha256(destination.read_bytes()).hexdigest(), bytes=destination.stat().st_size))
    reviewed = P.school_part(school, 'reviewed')
    for source in reviewed.rglob('*.json'):
        destination = out / 'reviewed' / source.relative_to(reviewed)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        files.append(dict(source=str(source), frozen=str(destination),
                          sha256=hashlib.sha256(destination.read_bytes()).hexdigest(), bytes=destination.stat().st_size))
    manifest = dict(school=school, stage=stage, created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    status='Provisional source review frame; no independent audit or canonical promotion', files=files)
    (out / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(school=school, stage=stage, frozen_files=len(files), out=str(out))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['upenn', 'uci'])
    parser.add_argument('--stage', choices=['first', 'extended', 'final'], required=True)
    args = parser.parse_args()
    checkpoint(args.school, args.stage)
