import listing_rows as L
from pathlib import Path
import tomllib


def test_uva_general_faculty_tracks_preserve_their_original_status():
    words = tomllib.loads((Path(__file__).parents[1] / 'schools/uva.toml').read_text())['census']['rank_words']
    assert L.rank_of(['Assistant Professor, Academic General Faculty, Teaching Track Computer Science'], words) == 'teaching'
    assert L.rank_of(['Associate Professor, Academic General Faculty, Research Track'], words) == 'research'
    assert L.rank_of(['Associate Professor, Computer Science'], words) == 'ladder'
