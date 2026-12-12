import hashlib
import json
import re
import sqlite3
import zlib

import pytest

import listing_rows as R
import stage01_quality as Q


def table_pdf():
    stream = (b'BT /F1 12 Tf 50 750 Td (Faculty 2022) Tj ET\n'
              b'BT /F1 12 Tf 100 700 Td (Ada) Tj 0 -20 Td (Able) Tj ET\n'
              b'BT /F1 12 Tf 300 700 Td (Other column) Tj 0 -20 Td (Other text) Tj ET\n')
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'endstream']
    data = b'%PDF-1.4\n'
    offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += f'{i} 0 obj\n'.encode() + obj + b'\nendobj\n'
    xref = len(data)
    data += b'xref\n0 6\n0000000000 65535 f \n'
    data += b''.join(f'{offset:010d} 00000 n \n'.encode() for offset in offsets[1:])
    return data + f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()


@pytest.fixture
def source(tmp_path, monkeypatch):
    raw = table_pdf()
    url = 'https://example.edu/faculty2022.pdf'
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as c:
        c.execute('create table live(url,fetched_at,status,sha256,content_type,raw_zlib)')
        c.execute('insert into live values(?,?,?,?,?,?)',
                  (url, '2026-12-12T10:00:00', 200, hashlib.sha256(raw).hexdigest(), 'application/pdf', zlib.compress(raw)))
    path = tmp_path / 'dated-evidence.json'
    item = dict(dept='CS',slot='Faculty handbook',source_kind='official_faculty_handbook',
                url=url,sha256=hashlib.sha256(raw).hexdigest(),fetched_at='2026-12-12T10:00:00',
                evidence_date=dict(year=2022,half='H2'),date_text='Faculty 2022',
                complete=True,expected_entries=1,entries=[dict(name='Ada Able',quote_parts=['Ada Able','Faculty 2022'])])
    cfg = dict(window=[2016,2026],departments=[dict(code='CS',listings=[])])
    monkeypatch.setattr(R.P,'data',lambda name,*a,**kw: db)
    monkeypatch.setattr(R.P,'reviewed_path',lambda name,*a,**kw: path)
    return path,item,cfg,raw


def test_reviewed_raw_pdf_preserves_a_wrapped_name_and_unknown_rank(source):
    path,item,cfg,raw = source
    path.write_text(json.dumps(dict(sources=[item])))
    with pytest.raises(ValueError,match='not verbatim'):
        R.dated_evidence('fixture',cfg,{},dict(CS=re.compile('.')))
    item['pdf_text_mode'] = 'raw'
    path.write_text(json.dumps(dict(sources=[item])))
    rows,coverage,_ = R.dated_evidence('fixture',cfg,{},dict(CS=re.compile('.')))
    assert [(r['name'],r['year'],r['half'],r['titles'],r['pdf_text_mode']) for r in rows] == [('Ada Able',2022,'H2',[],'raw')]
    assert coverage[0][3] == 'ok'
    assert Q.literal_source_quotes(raw,'application/pdf',item['url'],{rows[0]['quote']}) == {rows[0]['quote']}


def test_pdf_modes_are_bounded_and_consistent_for_one_original(source):
    path,item,cfg,_ = source
    for items in [[dict(item,pdf_text_mode='other')], [item,dict(item,pdf_text_mode='raw')]]:
        path.write_text(json.dumps(dict(sources=items)))
        with pytest.raises(ValueError,match='text modes|pdf_text_mode'):
            R.dated_evidence('fixture',cfg,{},dict(CS=re.compile('.')))
