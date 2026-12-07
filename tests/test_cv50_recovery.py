"""Recovery must not borrow another author's affiliation or a namesake's CV."""
import gzip
import json
import sqlite3
import zlib

import pytest

import cv50_recovery as R


@pytest.fixture
def case(tmp_path, monkeypatch):
    school = 'mit'
    pid = 'https://dblp.org/pid/t/JoshuaBTenenbaum'
    title = 'Learning useful representations of complex motion'
    key = 'conf/icml/Example24'
    ref = dict(title=title, doi='10.1000/example', year=2024, key=key, sources=[{'source_kind': 'dblp'}])
    pi = dict(pi='Joshua Tenenbaum', names=['Joshua Tenenbaum'], dblp=[pid],
              periods=[dict(start='2020', end=None, asof='2026-12-07')], listings=[])
    packet = dict(rank=12, school=school, pi=pi['pi'], pi_record=pi, shortlist={'candidates': [ref]})
    monkeypatch.setattr(R, 'packets', lambda: [packet])
    monkeypatch.setattr(R, 'OUT', tmp_path / 'out')
    monkeypatch.setattr(R, 'BASE', tmp_path / 'base')
    (R.BASE / 'first50').mkdir(parents=True)
    (R.BASE / 'first50/reviews.json').write_text(json.dumps([{'rank': 12, 'category': 'recovery_priority'}]))
    R.OUT.mkdir()
    original = R.P.data
    native = tmp_path / 'native.gz'
    native.write_bytes(gzip.compress(b''))
    people = tmp_path / 'people.gz'
    people.write_bytes(gzip.compress(json.dumps({'persons': {pid: {'pubs': [dict(key=key, title=title, type='inproceedings', authors=[['Joshua Tenenbaum', None]])]}}}).encode()))

    def data(name, school=None, root=None, layout=None):
        if name == 'lab_papers.jsonl.gz':
            return native
        if name.startswith('dblp-dump-persons'):
            return people
        return original(name, school, root=root, layout=layout)

    monkeypatch.setattr(R.P, 'data', data)
    connection = sqlite3.connect(':memory:')
    connection.executescript('create table references_(rank int,key text,body text); create table works(school text,id text,doi text,title text,body blob);')
    connection.execute('insert into references_ values(?,?,?)', (12, key, json.dumps(ref)))
    work = dict(id='https://openalex.org/W123456', doi=ref['doi'], title=title, publication_year=2024,
                publication_date='2024-07-01', type='proceedings-article', authorships=[
                    dict(raw_author_name='Joshua Tenenbaum', author={'display_name': 'Joshua Tenenbaum'},
                         institutions=[dict(id='https://openalex.org/' + R.INST[school], display_name='MIT', lineage=[])],
                         raw_affiliation_strings=['Massachusetts Institute of Technology'])])

    def run(value=work):
        connection.execute('delete from works')
        connection.execute('insert into works values(?,?,?,?,?)', (school, value['id'], R.ndoi(value['doi']), R.norm_title(value['title']), zlib.compress(json.dumps(value).encode())))
        R.emit(connection)
        file = original('dblp-recovered.jsonl.gz', school, root=R.OUT / 'inputs', layout='flat')
        return [json.loads(line) for line in gzip.open(file, 'rt')] if file.exists() else []

    return dict(run=run, work=work, packet=packet, native=native)


def test_materializes_a_source_bound_school_paper(case):
    rows = case['run']()
    assert len(rows) == 1
    assert rows[0]['evidence']['openalex_work'] == case['work']
    assert rows[0]['dblp_key'] == 'conf/icml/Example24'


def test_does_not_borrow_coauthors_school(case):
    author = case['work']['authorships'][0]
    author['institutions'] = []
    author['raw_affiliation_strings'] = ['Harvard University']
    case['work']['authorships'].append(dict(raw_author_name='Some Coauthor', institutions=[{'id': 'https://openalex.org/' + R.INST['mit']}], raw_affiliation_strings=['Massachusetts Institute of Technology']))
    assert case['run']() == []


def test_ambiguous_identity_stays_closed(case):
    (R.BASE / 'first50/reviews.json').write_text(json.dumps([{'rank': 12, 'category': 'identity_review'}]))
    assert case['run']() == []


def test_held_doi_is_not_new_even_with_different_title(case):
    row = dict(pi='Joshua Tenenbaum', title='Previously indexed title', doi=case['work']['doi'], oa='held')
    case['native'].write_bytes(gzip.compress((json.dumps(row) + '\n').encode()))
    assert case['run']() == []


def test_initial_only_author_cannot_resolve_identity(case):
    case['work']['authorships'][0]['raw_author_name'] = 'J. Tenenbaum'
    assert case['run']() == []


def test_outside_appointment_stays_closed(case):
    case['packet']['pi_record']['periods'][0]['start'] = '2025'
    assert case['run']() == []


def test_future_publication_is_not_recovered(case):
    case['work']['publication_date'] = '2026-12-20'
    assert case['run']() == []
