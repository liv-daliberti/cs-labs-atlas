"""Replay original HTML, PDF and API bytes before accepting eight Brown appointment-year facts."""
import hashlib
import json
import re
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import pymupdf
import atlas_paths as P
import school_web as W
import stage_audit as SA
import stage_gate as G

REPORT = Path(__file__).resolve().parent
SESSION = 'codex-brown-s34-20261214'


def original(spec):
    con = sqlite3.connect(P.data('school-captures.sqlite', 'brown').as_uri() + '?mode=ro', uri=True)
    if spec.get('method') == 'POST':
        row = con.execute('select raw_zlib,content_type,observed,request_body from stage4_http_sources where method=? and url=? and request_sha256=? and status=200 and sha256=?',
                          ('POST', spec['url'], spec['request_sha256'], spec['sha256'])).fetchone()
        assert row and hashlib.sha256(row[3]).hexdigest() == spec['request_sha256']
        assert json.loads(row[3]) == spec['request_body']
    else:
        row = con.execute('select raw_zlib,content_type,fetched_at from live where status=200 and url=? and sha256=?', (spec['url'], spec['sha256'])).fetchone()
    con.close()
    assert row, spec['name']
    raw, ct, captured = zlib.decompress(row[0]), row[1], row[2]
    assert hashlib.sha256(raw).hexdigest() == spec['sha256']
    metadata = None
    if raw.startswith(b'%PDF'):
        with pymupdf.open(stream=raw, filetype='pdf') as doc:
            texts = [' '.join(' '.join(p.get_text(sort=sort) for p in doc).split()) for sort in (False, True)]
            metadata = doc.metadata
    elif spec.get('method') == 'POST':
        texts = [raw.decode('utf-8')]
        data = json.loads(raw)
        assert len(data['results']) == 1
        project = data['results'][0]
        assert project['appl_id'] == 9919647 and project['fiscal_year'] == 2020
        assert project['award_notice_date'] == '2020-03-12T00:00:00'
        assert project['organization']['org_name'] == 'BROWN UNIVERSITY'
        pis = [pi for pi in project['principal_investigators'] if pi['is_contact_pi']]
        assert len(pis) == 1 and pis[0]['first_name'] == 'WILSON' and pis[0]['last_name'] == 'TRUCCOLO'
        assert pis[0]['title'] == 'ASSOCIATE PROFESSOR (TENURED)'
    else:
        texts = [W.flat(W.extract.blocks(raw, ct, spec['url']))]
    for part in spec['quote_parts']:
        assert any(part in t for t in texts), (spec['name'], part)
    if spec.get('date_quote'):
        assert any(spec['date_quote'] in t for t in texts), spec['name']
    for key, value in (spec.get('pdf_metadata') or {}).items():
        assert metadata and metadata[key] == value, spec['name']
    if spec.get('same_news_card'):
        soup = BeautifulSoup(raw, 'html.parser')
        links = [a for a in soup.find_all('a', href=True) if 'Professor Roberto Serrano Featured' in a.get_text()]
        assert any(all(part in ' '.join(parent.stripped_strings) for part in spec['quote_parts']) and len(' '.join(parent.stripped_strings).split()) < 150
                   for a in links for parent in a.parents), 'News title and 2020 date must belong to the same local item'
    return dict(url=spec['url'], sha256=spec['sha256'], fetched_at=captured,
                quote_parts=spec['quote_parts'], quote=' [...] '.join(spec['quote_parts']),
                **{k:spec[k] for k in ['method','request_sha256','request_body','project_detail_url','pdf_metadata','date_quote'] if k in spec})


def apply():
    assert P.overlay_main() is not None
    specs = json.loads((REPORT / 'appointment-decisions.json').read_text())
    path = P.data_w('census-overrides-school.json', 'brown')
    overrides = json.loads(path.read_text())
    census = {r['name']:r for r in G.pis_of('brown')}
    population = {cls:SA.population('brown', cls) for cls in ['homes','websites','excluded']}
    receipts = []
    for spec in specs:
        assert spec['year'] in G.span_gaps(census[spec['name']]), spec['name']
        source = original(spec)
        proof = dict(source, supported_appointment_year=spec['year'], proves_years=[spec['year']],
                     observed=source['fetched_at'], kind=spec['kind'], rank=spec['rank'], reviewed_by=SESSION,
                     reviewed_on='2026-12-14', qualification=spec['qualification'])
        entry = overrides.setdefault(spec['name'], {})
        assert not any(p.get('supported_appointment_year') == spec['year'] for p in entry.get('year_proofs', [])), 'Already applied; inspect preimage before rerunning'
        entry.setdefault('year_proofs', []).append(proof)
        entry.setdefault('gap_year_evidence', []).append(proof)
        receipts.append(dict(spec, source=source, original_bytes_sha256_verified=True, literal_parts_verified=True,
                             applied_only_to_required_gap_year=True))
    path.write_text(json.dumps(overrides, indent=1, ensure_ascii=False) + '\n')
    assert population == {cls:SA.population('brown', cls) for cls in population}, 'Existing audited populations must be unchanged'
    (REPORT / 'source-review.json').write_text(json.dumps(receipts, indent=2, ensure_ascii=False) + '\n')
    bad, counts = G.g4('brown')
    print(json.dumps(dict(stage4_open=bad, counts=counts)))
    assert not bad


if __name__ == '__main__':
    apply()
