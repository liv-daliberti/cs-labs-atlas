"""Exact profile-bound new roster receipts; reject a bulletin research-topic fragment."""
import collections
import hashlib
import json
from pathlib import Path
import urllib.parse

import atlas_paths as P
import census_build as C
import school_config as S

REPO = Path(__file__).resolve().parents[3]
RUN = P.SCRATCH / 'stage2-five-1213'


def absolute(url, profile):
    return urllib.parse.urljoin(C.wayback_original(url), profile) if profile else None


def key(url, sha, name, profile, quote):
    return url, sha, name, C.profile_key(profile) or profile or None, quote


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')


def main():
    school = 'pku'
    path = P.reviewed_path('census-name-aliases.json', school, code=REPO)
    doc = json.loads(path.read_text())
    rows = json.loads(P.data('rows.json', school).read_text())
    mapping, by_profile, by_name = {}, collections.defaultdict(set), collections.defaultdict(set)
    binding_by_name = {r['canonical_name']: r for r in doc['source_names']}
    assert len(binding_by_name) == len(doc['source_names'])
    for binding in doc['source_names']:
        for ev in binding['evidence']:
            profile = absolute(ev['url'], ev.get('profile'))
            mapping[key(ev['url'], ev['sha256'], ev['name_listed'], profile, ev['quote'])] = binding['canonical_name']
            by_name[ev['name_listed']].add(binding['canonical_name'])
            if profile:
                by_profile[C.profile_key(profile) or profile].add(binding['canonical_name'])
    slots = {s['slot']: s for unit in S.listing_units(S.get(school)) for s in unit.get('listings') or []}
    additions = []
    for row in rows:
        fingerprint = key(row['capture_url'], row['sha256'], row['name_listed'], row.get('profile'), row['quote'])
        if fingerprint in mapping or (row['name_listed'] not in by_name and row['name'] not in binding_by_name):
            continue
        matches = by_profile.get(C.profile_key(row.get('profile')) or row.get('profile'), set())
        assert len(matches) == 1, (row['name_listed'], row.get('profile'), matches)
        canonical = next(iter(matches))
        # The existing parsed source binding names this exact unchanged person URL.
        # The builder independently replays every new receipt against the actual saved bytes.
        evidence = dict(url=row['capture_url'], sha256=row['sha256'], name_listed=row['name_listed'],
                        profile=row.get('profile'), quote=row['quote'], format=slots[row['slot']]['format'])
        binding_by_name[canonical]['evidence'].append(evidence)
        additions.append(dict(canonical_name=canonical, method='unchanged_exact_source_person_URL', evidence=evidence))
    assert len(additions) == 92
    doc['source_row_refresh_20261213'] = dict(reviewed_by='codex-stage2-five-1213', rows=len(additions),
        scope='Only enumerated original observations at a uniquely existing exact profile URL; no bibliographic or employment-period inference.')
    write(path, doc)
    write(REPO / 'reports/schools/stage2-five-20261213/pku-source-row-repairs.json', additions)

    school = 'stonybrook'
    path = P.reviewed_path('dated-evidence.json', school, code=REPO)
    doc = json.loads(path.read_text())
    removed = []
    for source in doc['sources']:
        entries = source.get('entries') or []
        rejected = [e for e in entries if e.get('name') == 'Imaging, Detector Modeling']
        if not rejected:
            continue
        assert len(rejected) == 1 and source['dept'] == 'ECE'
        source['entries'] = [e for e in entries if e not in rejected]
        assert source['expected_entries'] == len(entries)
        source['expected_entries'] -= 1
        source.setdefault('rejected_non_person_fragments', []).append(dict(entry=rejected[0],
            reason="Continuation of Amir H. Goldan's research-topic text ('Imaging, Detector Modeling, Fabrication, Characterization and Instrumentation'), not a faculty name.",
            reviewed_by='codex-stage2-five-1213', independently_reviewed_by='codex-verify-five-1213'))
        removed.append(dict(capture_url=source.get('capture_url'), url=source['url'], sha256=source['sha256'],
                            evidence_date=source['evidence_date'], rejected_entry=rejected[0]))
    assert len(removed) == 13
    write(path, doc)
    write(REPO / 'reports/schools/stage2-five-20261213/stonybrook-non-person-fragments.json', removed)
    manifest = json.loads((RUN / 'input-manifest.json').read_text())
    for school, filename in [('pku', 'census-name-aliases.json'), ('stonybrook', 'dated-evidence.json')]:
        proposed = P.reviewed_path(filename, school, code=REPO)
        dest = RUN / school / 'overlay/hierarchy' / school / 'reviewed' / filename
        assert not dest.is_symlink()
        dest.write_bytes(proposed.read_bytes())
        for item in manifest['schools'][school]['reviewed']:
            if item['source'] == str(P.data(filename, school)):
                item['proposed_sha256'] = hashlib.sha256(proposed.read_bytes()).hexdigest()
    write(RUN / 'input-manifest.json', manifest)
    print('Peking: 92 exact-profile source bindings. Stony Brook: 13 research-topic artifacts retained in rejection receipts, removed from faculty entries.')


if __name__ == '__main__':
    main()
