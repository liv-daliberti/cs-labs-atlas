"""Restore named excerpts from hash-verified, already retained faculty sources."""
import hashlib
import json
import sqlite3
import subprocess
import tempfile
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P

OUT = Path(__file__).resolve().parent
FRAGMENTS = {
    'Anthony J. Weiss': ['Anthony Weiss Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering'],
    'George Weiss': ['George Weiss Professor Full Professor (Emeritus) , Faculty of Engineering , School of Electrical Engineering'],
    'Rami Katz': ['DR. RAMI KATZ', 'Current Affiliation: Assistant Professor (Senior Lecturer) at the School of Electrical and Computer Engineering, Tel-Aviv University, Israel.'],
    'Omer Levy': ['Dr. Omer Levy School of Computer Science', 'Senior Lecturer, School of Computer Science, Tel-Aviv University, 2020'],
    'Jonatan Ostrometzky': ['Dr. Jonatan Ostrometzky', 'I am a senior academic staff member at the Faculty of Engineering at Tel Aviv University .'],
    'Wojciech Samotij': ['Wojciech Samotij Professor School of Mathematical Sciences Tel Aviv University'],
    'Tom Schonberg': ['Prof. Tom Schonberg', 'Tom opened his lab at Tel Aviv University in October 2014, where he is now an Associate Professor in the School of Neurobiology, Biochemistry and Biophysics in the Faculty for Life Science and the Sagol School of Neuroscience.'],
    'Noam Shamir': ['Prof. Noam Shamir Coller School of Management', 'I am an Associate Professor of Operations Strategy at the Coller School of Management, Tel Aviv University.'],
}


def main():
    con = sqlite3.connect(P.data('school-captures.sqlite', 'tau').as_uri() + '?mode=ro', uri=True)
    additions = {p['name']: p for p in json.loads(P.data('census-additions.json', 'tau').read_text())}
    path = P.reviewed_path('census-overrides-school.json', 'tau', code=OUT.parents[2])
    overrides = json.loads(path.read_text())
    receipt = []
    for name, fragments in FRAGMENTS.items():
        source = additions[name]['sources'][0]
        row = con.execute('select raw_zlib,content_type from live where sha256=?', (source['sha256'],)).fetchone()
        assert row, name
        raw = zlib.decompress(row[0])
        assert hashlib.sha256(raw).hexdigest() == source['sha256'], name
        if 'pdf' in (row[1] or ''):
            with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
                f.write(raw)
                f.flush()
                text = subprocess.check_output(['pdftotext', f.name, '-'], text=True)
        else:
            text = BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
        text = ' '.join(text.split())
        assert all(fragment in text for fragment in fragments), name
        proof = dict(source, quote=' ... '.join(fragments), kind='stored_official_faculty_listing',
                     reviewed_by='codex-tau-papers-20261206', reviewed_on='2026-12-06',
                     why='Original abbreviated quote omitted the named faculty heading. Restore verified excerpts from the same captured page; prove only its original recorded year, with no inferred appointment interval.')
        target = overrides.setdefault(name, {}).setdefault('year_proofs', [])
        if not any(p.get('sha256') == proof['sha256'] and p.get('quote') == proof['quote'] for p in target):
            target.append(proof)
        receipt.append(dict(pi=name, source=proof, verified_fragments=fragments, raw_hash_verified=True))
    path.write_text(json.dumps(overrides, ensure_ascii=False, indent=1) + '\n')
    (OUT/'named-year-source-review.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print('Verified and restored', len(receipt), 'named dated faculty quotes:', path)


if __name__ == '__main__':
    main()
