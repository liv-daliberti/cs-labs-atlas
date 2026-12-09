"""Account for every SJTU output, including exact absent-to-absent aliases."""
from pathlib import Path


def account(manifest, preimages, delivered, canonical, candidate):
    expected_names = {'pis.json', 'students.json', 'lab_papers.jsonl.gz',
                      'student_papers.jsonl.gz', 'report.json', 'report.md',
                      'home-departments-school.json', 'census-faculty.json',
                      'collection.json.gz', 'listings.json', 'census-report.md'}
    assert set(manifest) == set(preimages) == expected_names
    physical, present, absent = set(), set(), {}
    for name, output in manifest.items():
        destination = canonical(name).resolve()
        assert destination == Path(preimages[name]['path']).resolve()
        physical.add(str(destination))
        if output['fingerprint'] is not None:
            present.add(str(destination))
            continue
        assert preimages[name]['fingerprint'] is None, ('A prior output disappeared', name)
        original = Path(output['path'])
        assert candidate.resolve() in original.resolve().parents
        assert not original.exists() and not original.is_symlink()
        assert not destination.exists() and not destination.is_symlink(), ('Unexpected absent-target file', name)
        record = absent.setdefault(str(destination), dict(destination=str(destination),
            logical_names=[], sources=[], baseline_fingerprint=None, native_fingerprint=None,
            canonical_absent=True))
        record['logical_names'].append(name)
        record['sources'].append(str(original))
    assert len(physical) == 10
    assert present.isdisjoint(absent), 'Aliases disagree about output presence.'
    assert present | set(absent) == physical
    actual = [str(Path(row['destination']).resolve()) for row in delivered]
    assert len(actual) == len(set(actual)) and set(actual) == present
    return list(absent.values())
