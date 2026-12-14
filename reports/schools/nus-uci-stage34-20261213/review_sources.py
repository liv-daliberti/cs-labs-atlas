"""Verify original source bytes before recording the NUS ownership and UCI year reviews."""
import hashlib
import json
import sqlite3
import sys
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P
import lab_websites as LW
import school_web as W
import stage_audit as SA
import stage_gate as G

SESSION = 'codex-nus-uci-s34-20261213'
REPORT = Path(__file__).resolve().parent


def original(school, url, sha):
    found = []
    with sqlite3.connect(P.data('school-captures.sqlite', school).as_uri() + '?mode=ro', uri=True) as con:
        found += list(con.execute('select url,sha256,raw_zlib,content_type from live where status=200 and url=? and sha256=?', (url, sha)))
        found += list(con.execute('select capture_url,sha256,raw_zlib,content_type from captures where http_status=200 and capture_url=? and sha256=?', (url, sha)))
    with sqlite3.connect(P.data('labpage-audit-captures.sqlite', school).as_uri() + '?mode=ro', uri=True) as con:
        found += list(con.execute('select coalesce(capture_url,url),sha256,content,content_type from captures where status=200 and (url=? or capture_url=?) and sha256=?', (url, url, sha)))
    listing_db = P.school_part(school, 'listings-raw') / 'captures.sqlite'
    if listing_db.exists():
        with sqlite3.connect(listing_db.as_uri() + '?mode=ro', uri=True) as con:
            found += list(con.execute('select capture_url,sha256,raw_zlib,content_type from captures where http_status=200 and capture_url=? and sha256=?', (url, sha)))
    assert found, (school, url, sha)
    _, digest, blob, ct = found[0]
    raw = zlib.decompress(blob)
    assert hashlib.sha256(raw).hexdigest() == digest
    return raw, W.flat(W.extract.blocks(raw, ct, url))


def nus():
    register = P.data_w('lab-websites.json', 'nus')
    doc = json.loads(register.read_text())
    before = SA.pop_websites('nus')
    review_path = P.data_w('person-website-review.json', 'nus')
    reviews = json.loads(review_path.read_text())
    specs = [dict(person='Jane E', url='https://ejane.me/', sha256='58e542b4b183d3d8a9eb3bc0b7d061b29575be83e6c7bea9c07cc23b505e27c1',
                  official_url='https://www.comp.nus.edu.sg/cs/people/ejane', official_sha='5854a5c3b900c42140dedf9ab0a74afedcc11119591604015ef305c3c03497c3',
                  name_quote='jane l. e (鄂小简)', tie_quote='nus assistant professor in cs',
                  why='The official NUS profile links ejane.me. The captured homepage identifies Jane L. E (鄂小简), NUS assistant professor in CS, and her ejane@nus.edu.sg address; the middle initial is a name variant of census Jane E.'),
             dict(person='WONG Lim Soon', url='https://www.comp.nus.edu.sg/~wongls', sha256='142d52826960288b5239e324a601db02d725d5b6c482ff34b5bf9648dc6c241f',
                  official_url='https://web.archive.org/web/20180402090502id_/http://www.comp.nus.edu.sg:80/about/depts/cs/faculty/', official_sha='12fbc1ae0b172e226a6b08b31f92946ffad006936f4b295a626c4dc1b4a87f84',
                  name_quote='WONG Limsoon', tie_quote='School of Computing and Deputy Dean NUS Graduate School National University of Singapore',
                  why='The official archived CS faculty listing links ~wongls under WONG Lim Soon. The captured homepage names WONG Limsoon, the same given name joined, and his NUS School of Computing professorship. It is a substantive owned page, with no meta-refresh redirect.')]
    receipts = []
    for spec in specs:
        raw, text = original('nus', spec['url'], spec['sha256'])
        assert spec['name_quote'] in text and spec['tie_quote'] in text, spec['person']
        assert not BeautifulSoup(raw, 'html.parser').find('meta', attrs={'http-equiv': lambda x: x and x.lower() == 'refresh'})
        official, _ = original('nus', spec['official_url'], spec['official_sha'])
        links = [dict(url=a.get('href'), quote=' '.join(a.stripped_strings)) for a in BeautifulSoup(official, 'html.parser').find_all('a', href=True)
                 if LW.normalized_link(a['href']) == LW.normalized_link(spec['url'])]
        assert links, spec['person']
        if spec['person'] == 'WONG Lim Soon':
            assert any(x['quote'] == spec['person'] for x in links)
        row = next(r for r in doc['labs'] if r['pi'] == spec['person'])
        assert row['url'] == spec['url'] and row['sha256'] == spec['sha256']
        decision = dict(person=spec['person'], role='pi', kind='pi_home', url=spec['url'], decision='verified', sha256=spec['sha256'],
                        name_quote=spec['name_quote'], tie_quote=spec['tie_quote'], reason=spec['why'], reviewer=SESSION, reviewed_on='2026-12-13',
                        sources=[dict(url=spec['url'], sha256=spec['sha256'], quote=spec['name_quote']),
                                 dict(url=spec['official_url'], sha256=spec['official_sha'], quote=links[0]['quote'], linked_url=links[0]['url'])])
        assert not any(r['person'] == spec['person'] and r['url'] == spec['url'] for r in reviews['rows']), 'Already reviewed; inspect before rerunning'
        reviews['rows'].append(decision)
        row.update(verified=True, verified_by='hand_review', verification_reason=spec['why'])
        row.pop('unverified_reason', None)
        receipts.append(dict(decision, original_bytes_sha256_verified=True, literal_quotes_verified=True, official_anchor_verified=True,
                             retained_kind=row['kind'], linked_lab_leads=[dict(url=a['href'], quote=' '.join(a.stripped_strings))
                                 for a in BeautifulSoup(raw, 'html.parser').find_all('a', href=True) if 'lab' in a.get_text().lower()]))
    reviews['decisions'] = len(reviews['rows'])
    review_path.write_text(json.dumps(reviews, indent=1, ensure_ascii=False) + '\n')
    register.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    assert before == SA.pop_websites('nus'), 'Ownership-only review changed audited population'
    (REPORT / 'nus-source-review.json').write_text(json.dumps(receipts, indent=2, ensure_ascii=False) + '\n')
    bad, counts = G.g3('nus')
    print(json.dumps(dict(school='nus', stage3_open=bad, counts=counts)))
    assert not bad


def uci():
    quote = 'Mizuko “Mimi” Ito, Professor in Residence of Anthropology; Education; Informatics'
    specs = [(2021, '20210412205600', 'http://catalogue.uci.edu/faculty/', '5ad09b521fd1b24b6b9bc00d6656346cd324b3e511b146b0f9f2a23c61657724'),
             (2022, '20220302010310', 'https://catalogue.uci.edu/faculty/', '1b3ef929dc05e591b55376afec6837f8a850b9d83d0d670a06d086a849085b04'),
             (2023, '20230411081146', 'https://catalogue.uci.edu/faculty/', '904577e30ca7a6d53a27e837af09b88e63ffed9e779879d9c75f65d6c82d8544'),
             (2024, '20240520221520', 'https://catalogue.uci.edu/faculty/', '154fe4dc644517705020e2b10559d84ea4b72d55786f47a429d2d4daa6f43c79'),
             (2025, '20250402231612', 'https://catalogue.uci.edu/faculty/', '63840d68f25e6569adfafdd4f19ddb5ca6bb9b0de9acb460fb2c4b54279dfa7a')]
    path = P.data_w('census-overrides-school.json', 'uci')
    overrides = json.loads(path.read_text())
    ito = overrides['Mizuko Ito']
    assert ito['unproven_years'] == [2021, 2022, 2025]
    receipts = []
    for year, stamp, page, sha in specs:
        url = f'https://web.archive.org/web/{stamp}id_/{page}'
        _, text = original('uci', url, sha)
        assert quote in text and int(stamp[:4]) == year
        i = text.index(quote)
        assert 'MacArthur Foundation Chair in Digital Media and Learning' in text[max(0, i-120):i]
        source = dict(url=url, sha256=sha, quote=quote, observed=f'{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}', kind='official_catalog_capture',
                      year=year, proves_years=[year], rank='Professor in Residence', reviewer=SESSION, reviewed_on='2026-12-13')
        ito.setdefault('year_proofs', []).append(source)
        ito.setdefault('gap_year_evidence', []).append(source)
        receipts.append(dict(source, name='Mizuko Ito', source_name_as_listed='Mizuko “Mimi” Ito', section='Endowed Chairs',
                             original_bytes_sha256_verified=True, literal_quote_verified=True, exact_capture_url_verified=True,
                             qualification='Same-calendar-year official listing; proves only the captured year. The embedded nickname does not change the named person.'))
    ito['superseded_gap_review_20261213'] = {k: ito.pop(k) for k in ('unproven_years', 'why_unproven', 'gap_ladder') if k in ito}
    ito['why_year_proofs'] = 'Original all-campus faculty catalogue captures name Mizuko “Mimi” Ito in the endowed-chair section, with the full Professor in Residence title in each missing calendar year. Earlier searches missed the embedded nickname. All five interior gap years are directly evidenced; no interpolation or inferred career span.'
    path.write_text(json.dumps(overrides, indent=1, ensure_ascii=False) + '\n')
    (REPORT / 'uci-source-review.json').write_text(json.dumps(receipts, indent=2, ensure_ascii=False) + '\n')
    bad, counts = G.g4('uci')
    print(json.dumps(dict(school='uci', stage4_open=bad, counts=counts)))
    assert not bad


if __name__ == '__main__':
    {'nus': nus, 'uci': uci}[sys.argv[1]]()
