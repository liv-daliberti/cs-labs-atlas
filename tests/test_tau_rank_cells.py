from pathlib import Path
import listing_formats as LF

def test_tau_archived_rank_cells_are_not_ladder_prefixes():
    fixture = Path(__file__).with_name('tau-ee-2022-rank-cells.html')
    rows = {r['name_listed']: r for r in LF.tau_phonebook(fixture.read_text())}
    for name in ('Nadav Levanon', 'Moshe Tur', 'Anthony Weiss'):
        assert 'Emeritus' in rows[name]['titles']
        assert 'Emeritus' in rows[name]['quote_parts']
    assert rows['Dana Ron-Goldreich']['titles'] == ['Prof.']
