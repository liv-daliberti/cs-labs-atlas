"""Literal English self-names read on the prior admitted faculty's owned pages.

These spellings do not grant any bibliography identity or appointment period.
"""
import hashlib
import json
import zlib

from bs4 import BeautifulSoup
import atlas_paths as P
import school_web as W

READ = {
    '안우영': ('https://ccs-lab.github.io/', 'Woo-Young Ahn', 'directed by Dr. Woo-Young Ahn'),
    '이다빈': ('https://dabeenl.github.io/', 'Dabeen Lee', 'Dabeen Lee Assistant Professor, Department of Mathematical Sciences, Seoul National University'),
    '김아영': ('https://ayoungk.github.io/', 'Ayoung Kim', 'Professor, Mechanical Engineering, Seoul National University'),
    '오민환': ('https://minoh.io', 'Min-hwan Oh', 'Min-hwan Oh is an Associate Professor in the Graduate School of Data Science at Seoul National University'),
    '이재규': ('https://biophyschem.snu.ac.kr/', 'Jae Kyoo Lee', 'Jae Kyoo Lee Research Group Seoul National University Applied Bioscience and Engineering Lab'),
}

root = P.SCRATCH / 'snu-papers-20261209'
assert P.CODE.resolve() == (root / 'private-snu').resolve()
native = {p['pi']: p for p in json.loads((root / 'canonical-before/snu/pis.json').read_text())}
db = W.con('snu')
rows = {}
for pi, (url, spelling, quote) in READ.items():
    assert native[pi]['lab']['url'] == url
    sha, b, at = db.execute('select sha256,raw_zlib,fetched_at from live where url=? and status=200', (url,)).fetchone()
    raw = zlib.decompress(b)
    assert hashlib.sha256(raw).hexdigest() == sha
    soup = BeautifulSoup(raw, 'html.parser')
    for tag in soup(['script', 'style', 'noscript']):
        tag.decompose()
    text = ' '.join(soup.get_text(' ', strip=True).split())
    assert spelling in text and quote in text, pi
    rows[pi] = dict(aliases=[spelling], evidence=dict(url=url, sha256=sha, quote=quote, name_quote=spelling, observed=at),
                    reviewed_by='codex-snu-source-20261209', meaning='Literal self-name on the owned page, not a guessed transliteration. Additional owned identifier evidence is still required.')
(root / 'self-spellings-review.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(literal_self_spellings=len(rows))))
