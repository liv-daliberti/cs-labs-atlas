"""Rehash both exact evidence-reference schemas in the signed SJTU ledgers."""
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def recheck(checker):
    checked = {}
    for relative, expected in checker.APPROVALS.items():
        path = checker.HERE / relative
        assert digest(path) == expected
        document = json.loads(path.read_text())
        references = []
        for key, value in document['evidence'].items():
            if isinstance(value, dict):
                references.append((value['path'], value['sha256']))
            else:
                assert isinstance(value, str) and Path(key).is_absolute()
                references.append((key, value))
        if document.get('source_checks'):
            value = document['source_checks']
            references.append((value['path'], value['sha256']))
        assert references
        for original, checksum in references:
            assert digest(original) == checksum, ('Changed signed review evidence', original)
            checked[original] = checksum
    return checked
