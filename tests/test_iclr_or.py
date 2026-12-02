"""iclr_or / iclr_labs: decision classes, v1/v2 row parsing, name keys (no network, no data)."""
import importlib.util
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'ai-writing' / 'entropy32'


def load(name):
    sys.path.insert(0, str(D))
    spec = importlib.util.spec_from_file_location(name, D / f'{name}.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_classify_and_rows():
    o = load('iclr_or')
    assert o.classify('ICLR 2023 notable top 5%') == 'accept-oral'
    assert o.classify('ICLR 2023 notable top 25%') == 'accept-spotlight'
    assert o.classify('Submitted to ICLR 2023') == 'reject'
    assert o.classify('ICLR 2020') == 'accept-unspecified'
    assert o.classify('Accept (Poster)') == 'accept-poster'
    assert o.classify('Invite to Workshop Track') == 'invite-workshop'
    x = {'id': 'abc', 'forum': 'abc', 'number': 1, 'tcdate': 1, 'cdate': 2, 'content': {
        'title': {'value': 'T'}, 'abstract': {'value': 'A'}, 'keywords': {'value': ['k']}, 'pdf': {'value': '/pdf/h.pdf'},
        'venue': {'value': 'Submitted to ICLR 2025'}, 'venueid': {'value': 'ICLR.cc/2025/Conference/Rejected_Submission'}, 'authors': {'value': ['A B']}}}
    r = o.row_of(x, 2025, 'v2', 'rejected')
    assert r['decision'] == 'reject' and r['pdf_url'].endswith('/pdf?id=abc') and 'email' not in r['pdf_url']
    y = {'id': 'q', 'forum': 'q', 'content': {'title': 't', 'venue': 'ICLR 2022 Spotlight', 'pdf': '/pdf/x.pdf'}}
    assert o.row_of(y, 2022, 'v1', 'blind')['decision'] == 'accept-spotlight'


def test_name_keys():
    L = load('iclr_labs')
    assert L.keys_of('Jia-Wang Li') & L.keys_of('Jiawang Li') or L.keys_of('Jia-Wang Li') == {'jia wang li'}
    assert L.keys_of('Inderjit S Dhillon') & L.keys_of('Inderjit Dhillon')
    assert not L.keys_of('Madonna')
