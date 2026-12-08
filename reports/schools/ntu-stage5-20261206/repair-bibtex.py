"""Extract only complete, explicitly authored Title fields from Jordan's source."""
import hashlib
import json
import re
import sqlite3
import zlib
from bs4 import BeautifulSoup
import atlas_paths as P


def field(text, key):
    match = re.search(r'(?<![A-Za-z])' + re.escape(key) + r'\s*=\s*\{', text, re.I)
    if not match:
        return None
    depth, cursor = 1, match.end()
    while cursor < len(text) and depth:
        depth += int(text[cursor] == '{') - int(text[cursor] == '}')
        cursor += 1
    if depth:
        raise ValueError(f'Unclosed {key} field')
    return text[match.end():cursor - 1].strip(), match.start(), cursor


def extract(raw, evidence):
    text = BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
    result = []
    for block in re.split(r'(?=@[A-Za-z]+\{)', text):
        if not re.match(r'@[A-Za-z]+\{', block):
            continue
        title, author = field(block, 'title'), field(block, 'author')
        if not title or not author:
            raise ValueError('Publication lacks a complete Title or Author field')
        if not re.search(r'(?:Jordan\s+(?:L\.\s+|Lee\s+)?Boyd[ -]Graber|Boyd[ -]Graber,\s*Jordan)', author[0], re.I):
            raise ValueError(f'Publication credits another author: {author[0]}')
        value, start, end = title
        result.append(dict(url=evidence['url'], sha256=evidence['sha256'], artifact=evidence['artifact'], title=value, year=None,
                           quote=block[max(0, start - 70):end + 140], kind='literal_owned_publication_title',
                           note='Exact complete BibTeX Title field in the faculty-owned bibliography; Booktitle and Journal fields are excluded. No year or institution inferred from this citation.'))
    return result


def main():
    # This finite regression guards both causes found by independent review.
    assert field('Booktitle = {Venue}, Title = {Actual {Nested} Title}', 'title')[0] == 'Actual {Nested} Title'
    assert field('Booktitle = {Venue}', 'title') is None
    root = P.SCRATCH / 'stage5-ntu-20261206'
    receipt = json.loads((root / 'jordan-bibtex-parser-review.json').read_text())
    evidence = receipt['corrected_title_fields'][0]
    db = sqlite3.connect('file:' + str(P.data('labpage-audit-captures.sqlite', 'ntu')) + '?mode=ro', uri=True)
    row = db.execute('SELECT status,content FROM captures WHERE url=? AND sha256=?', (evidence['url'], evidence['sha256'])).fetchone()
    db.close()
    assert row and row[0] == 200
    raw = zlib.decompress(row[1])
    assert hashlib.sha256(raw).hexdigest() == evidence['sha256']
    result = extract(raw, evidence)
    (root / 'reproduced-jordan-titles.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    assert len(result) == 208
    assert [x['title'] for x in result] == [x['title'] for x in receipt['corrected_title_fields']]
    print(f'Verified {len(result)} exact Title fields with explicit Jordan author fields; Booktitle fields excluded.')


if __name__ == '__main__':
    main()
