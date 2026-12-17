"""Native work scans reuse one review while subsequent scans see new decisions."""
import copy
import re

from pihier import common as C


def test_scan_keeps_joint_and_excluded_scope_without_repeated_review_reads(monkeypatch):
    primary = 'https://openalex.org/I1'
    related = 'https://openalex.org/I2'
    excluded = 'https://openalex.org/I3'
    gate = ({'I2', 'I3'}, re.compile('Primary University'), primary, {'I3'})
    decisions = {'Ada Lovelace': {'joint_appointments': [
        dict(institution=related, url='https://example.edu/ada', quote='Joint appointment'),
        dict(institution=excluded, url='https://example.edu/ada', quote='Other appointment'),
    ]}}
    reads = []
    import census_overrides as CO

    def section(school):
        reads.append(school)
        return copy.deepcopy(decisions)

    monkeypatch.setattr(CO, 'section', section)
    monkeypatch.setattr(C, 'related_gate', lambda school: gate)
    original = dict(authorships=[dict(raw_author_name='Ada Lovelace', institutions=[
        dict(id=related, lineage=[related, primary]),
        dict(id=excluded, lineage=[excluded, primary]),
    ])])
    before = copy.deepcopy(original)
    view = C.school_work_view('school')
    for _ in range(3):
        result = view(original)
        institutions = result['authorships'][0]['institutions']
        assert primary in institutions[0]['lineage']
        assert primary not in institutions[1]['lineage']
    assert reads == ['school']
    assert original == before

    # A source change is visible to the next scan, without mutating an existing
    # scan or lending a related-only institution the primary school's identity.
    decisions.clear()
    result = C.school_work_view('school')(original)
    assert all(primary not in institution['lineage']
               for institution in result['authorships'][0]['institutions'])
    assert primary in view(original)['authorships'][0]['institutions'][0]['lineage']
    assert reads == ['school', 'school']
    assert original == before
