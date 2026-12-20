"""Propose literal Mathis doctoral-alumni facts instead of adjacent staff roles."""
import hashlib
import json

from bs4 import BeautifulSoup

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
PI = 'Alexander Mathis'
SHA = '154571a3d1eddbc48a985bdf5cee038c13ebc231114b15124008f7c61d9875dc'
URL = 'https://cnai.epfl.ch/people/'


def main():
    raw = (BASE / 'legacy-source-bytes' / SHA).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA
    soup = BeautifulSoup(raw, 'html.parser')
    members = [r for r in json.loads((BASE / 'all-member-preimages-after-18-identities.json').read_text())['members'] if r['pi'] == PI]
    facts = []; pages = []
    for literal, canonical in [('Lucas Stoffl', 'Lucas Stoffl'),
                               ('Alessandro Marin Vargas', 'Alessandro Marin Vargas'),
                               ('Alberto Chiappa', 'Alberto Silvio Chiappa'), ('Mu Zhou', 'Mu Zhou')]:
        row = next(r for r in members if r['pre_correction_member']['name'] == canonical)
        node = soup.find(string=lambda text: text and text.strip() == literal)
        card = next(p for p in node.parents if 'Graduated' in p.get_text(' ', strip=True))
        quote = card.get_text(' ', strip=True)
        assert literal + ' PhD' in quote and 'Graduated' in quote and '2025' in quote
        assert len(quote) < 700 and R.norm_text(quote) in R.page_text(raw)
        facts.append(dict(pi=PI, student=row['student'], relation=dict(type='researched_membership',
                          role='phd_alumnus', years=[2025], years_basis='literal_person_local_printed_doctoral_graduation',
                          programme_span_not_asserted=True,
                          sources=[dict(url=URL, sha256=SHA, quote=quote), dict(url=URL, sha256=SHA, quote='Lab Alumni')])))
        pages.append(dict(pi=PI, student=row['student'], urls=[URL]))
    result = dict(status='proposed_complete_source_cohort_rework_exact_review_required',
                  source_sha256=SHA, native_PI_members=len(members), facts=facts, holds=[],
                  replace_pages=pages, annotations=[],
                  whole_roster_reconciliation='All12current doctoral students,3current masters and4printed2025doctoral alumni are represented in the native PI census. The4alumni have their own PhD/Graduated2025cards, not research-staff roles inherited from preceding staff entries. Explicit staff/postdoc and undated alumni blocks are distinct; no capture date is assigned to an undated former member.',
                  source_version_catalogue=json.loads((BASE / 'mathis-source-version-catalogue.json').read_text()))
    out = BASE / 'mathis-cohort-temporal-supplement.json'
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), cases=len(facts), full_native_census=len(members))))


if __name__ == '__main__':
    main()
