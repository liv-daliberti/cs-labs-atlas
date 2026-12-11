import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_rows_dedupe_test', Path(__file__).resolve().parents[1] / 'tools' / 'listing_rows_dedupe.py')
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)


def row(name, slot, rank='ladder', half='H1'):
    return dict(name=name, dept='CS', year=2020, half=half, rank=rank, slot=slot)


def test_same_person_on_both_pages_collapses_and_variants_match():
    rows = [row('Stan Ahalt', 'ug'), row('Stanley Ahalt', 'grad'), row('Frederick P. Brooks Jr.', 'ug', 'emeritus'), row('Fred Brooks', 'grad', 'emeritus'),
            row('Ming C. Lin', 'ug', 'research'), row('Ming C. Lin', 'grad', 'ladder'), row('Stan Ahalt', 'ug', half='H2')]
    out = D.dedupe(rows)
    assert [(r['name'], r['rank'], r['half']) for r in out] == [('Stan Ahalt', 'ladder', 'H1'), ('Frederick P. Brooks Jr.', 'emeritus', 'H1'), ('Ming C. Lin', 'research', 'H1'),
                                                                 ('Ming C. Lin', 'ladder', 'H1'), ('Stan Ahalt', 'ladder', 'H2')]
    assert out[0]['also_slots'] == ['grad']
