"""The automatic identity rule (fulltext-push/identity_rule.py) and its use at download time in the vendored collector
wrapper (vendor/cmu_tools/collector_wrapper.py check_identity): pass, reject and undecided (2026-10-31)."""
import json
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
import identity_rule as IR  # noqa: E402

TITLE = 'Learning Fixture Representations for Channel Plugins'
PAGE_OK = 'arXiv:2101.00001v2 [cs.LG]  Learning Fixture Representations for Channel Plugins  Ada Lovelace1, Charles Babbage2 ' + 'x' * 200
PAGE_OTHER = 'Privacy statement of the repository. This document describes how personal data of users is processed. ' * 3


def test_judge_pass_fail_undecided():
    assert IR.judge(PAGE_OK, TITLE, 'lovelace', None, None, None)[0] == 'pass_title'
    assert IR.judge(PAGE_OTHER, TITLE, 'lovelace', '10.5555/x', None, None)[0] == 'fail'
    assert IR.judge('', TITLE, 'lovelace', None, None, None)[0] == 'undecided'               # no text layer
    assert IR.judge(PAGE_OTHER, TITLE, '', None, None, None)[0] == 'fail'                    # nothing of the title: another document
    partly = 'Learning Fixture Representations  Grace Hopper ' + 'w' * 200                          # retitled or abbreviated, no author known
    assert IR.judge(partly, TITLE, '', '10.5555/x', None, None)[0] == 'undecided'
    caps = 'Published as a conference paper  L EARNING F IXTURE R EPRESENTATIONS FOR C HANNEL P LUGINS  Ada Lovelace ' + 'v' * 200
    assert IR.judge(caps, TITLE, 'lovelace', None, None, None)[0] == 'pass_title'             # small caps split by pdftotext
    ru = 'Экономическая социология. Рынок труда соискателей и трения в поиске работы на современных онлайн-платформах ' * 2
    assert IR.judge(ru, 'Рынок труда соискателей и трения в поиске работы', 'braverman', None, None, None, author_authoritative=False)[0] != 'fail'
    cover = 'Peer review status: This is a non-peer-reviewed preprint submitted to EarthArXiv. ' * 2
    assert IR.judge(cover, TITLE, '', '10.5555/x', None, None, p12=cover + TITLE + ' Ada Lovelace')[0] == 'undecided'   # title on page 2
    assert IR.judge(PAGE_OTHER, TITLE, 'lovelace', None, None, None, author_authoritative=False)[0] == 'fail'      # no title word at all
    retitled = 'arXiv:2101.00001v2 [cs.LG]  Something Else Entirely  Ada Lovelace, Department of Physics, University of the North ' + 'y' * 200
    assert IR.judge(retitled, TITLE, 'lovelace', '10.5555/x', 'https://x/2101.00001v2.pdf', '2101.00001')[0] == 'pass_arxiv'
    assert IR.judge(retitled, TITLE, 'lovelace', '10.5555/x', 'https://x/2101.00009v1.pdf', '2101.00001')[0] == 'fail'
    assert IR.judge('Queueing Delay Minimization in Overloaded Networks  Xinyu Wu, Dan Wu ' + 'z' * 100, 'Queueing Delay Minimization in Overloaded Networks', 'wu',
                    None, None, None)[0] == 'pass_title'                                            # a two-letter family name


@pytest.fixture
def store(tmp_path, monkeypatch):
    st = tmp_path / 'mit'
    (st / 'objects').mkdir(parents=True)
    db = sqlite3.connect(str(st / 'catalog.sqlite'))
    db.execute('CREATE TABLE works (id TEXT, file_path TEXT, status TEXT, graph_json TEXT)')
    db.execute("INSERT INTO works VALUES ('w1', 'objects/a.pdf', 'queued', '{}')")
    db.commit(); db.close()
    (st / 'objects' / 'a.pdf').write_bytes(b'%PDF-1.4 fixture')
    import collector_wrapper as W
    monkeypatch.setattr(W, '_check_identity', lambda row, path: IR.PENDING)
    monkeypatch.setattr(IR, 'first_author', lambda *a, **k: ('lovelace', True))
    monkeypatch.setattr(IR, 'mapped_arxiv', lambda *a, **k: None)
    return st, W


ROW = dict(id='w1', title=TITLE, doi='10.5555/x')


def test_wrapper_pass(store, monkeypatch):
    st, W = store
    monkeypatch.setattr(IR, 'page_text', lambda *a: PAGE_OK)
    assert W.check_identity(ROW, st / 'objects' / 'a.pdf') == 'auto_title_author_page1'
    assert (st / 'objects' / 'a.pdf').exists()


def test_wrapper_reject_moves_the_file_out_of_objects(store, monkeypatch):
    st, W = store
    monkeypatch.setattr(IR, 'page_text', lambda *a: PAGE_OTHER)
    with pytest.raises(ValueError, match='identity unconfirmed'):
        W.check_identity(ROW, st / 'objects' / 'a.pdf')
    assert not (st / 'objects' / 'a.pdf').exists()
    assert (st / 'quarantine' / 'identity-rejected' / 'a.pdf').exists()
    m = [json.loads(l) for l in open(st / 'quarantine' / 'identity-rejected' / 'manifest.jsonl')]
    assert m[0]['work_id'] == 'w1' and m[0]['kept_as'] == 'quarantine/identity-rejected/a.pdf'


def test_wrapper_undecided_keeps_pending(store, monkeypatch):
    st, W = store
    monkeypatch.setattr(IR, 'page_text', lambda *a: '')
    assert W.check_identity(ROW, st / 'objects' / 'a.pdf') == IR.PENDING
    assert (st / 'objects' / 'a.pdf').exists()


def test_review_access_reads_the_rejection():
    from review_access import cause
    assert cause(dict(url='https://x/a.pdf', status='unavailable', detail='identity unconfirmed: 10% of the title')) == ('identity_mismatch', False)


RETITLED_PAGE = 'arXiv:2101.00001v2 [cs.LG]  Something Else Entirely  Ada Lovelace, Department of Physics, University of the North ' + 'y' * 200
GCS = 'https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/2101/2101.00001v2.pdf'


def _retitled(W, monkeypatch, final, mapped, page=RETITLED_PAGE, author=('lovelace', True)):
    def base(row, path):
        raise ValueError(W.RETITLED)
    monkeypatch.setattr(W, '_check_identity', base)
    monkeypatch.setattr(IR, 'mapped_arxiv', lambda *a, **k: mapped)
    monkeypatch.setattr(IR, 'first_author', lambda *a, **k: author)
    monkeypatch.setattr(IR, 'page_text', lambda *a: page)
    W._TIER.final = final


def test_renamed_preprint_passes_only_when_url_stamp_and_doi_mapping_agree_with_the_author(store, monkeypatch):
    """Owner 2026-12-11: a retitled arXiv preprint counts when its id is the paper's own (URL = page-1 stamp = the id the
    work's DOI maps to) and the first author is on page 1; every weaker case keeps the base refusal."""
    st, W = store
    pdf = st / 'objects' / 'a.pdf'
    _retitled(W, monkeypatch, GCS, '2101.00001')
    assert W.check_identity(ROW, pdf) == 'auto_arxiv_id_doi_mapping_retitled'
    _retitled(W, monkeypatch, 'https://arxiv.org/pdf/2101.00001v2', '2101.00001v2')
    assert W.check_identity(ROW, pdf) == 'auto_arxiv_id_doi_mapping_retitled'
    arxiv_doi = dict(ROW, doi='10.48550/arXiv.2101.00001')
    _retitled(W, monkeypatch, GCS, None)
    assert W.check_identity(arxiv_doi, pdf) == 'auto_arxiv_id_doi_mapping_retitled'      # the work's own DOI is the arXiv DOI
    refused = [
        dict(final=GCS, mapped=None),                                              # the DOI maps to no arXiv id
        dict(final=GCS, mapped='2101.00002'),                                      # the DOI maps to another id
        dict(final='https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/2101/2101.00003v1.pdf', mapped='2101.00003'),  # stamp != URL
        dict(final='https://eprint.iacr.org/2021/001.pdf', mapped='2101.00001'),   # not an arXiv URL
        dict(final=None, mapped='2101.00001'),                                     # final URL unknown
        dict(final=GCS, mapped='2101.00001', author=('babbage', True)),            # first author not on page 1
        dict(final=GCS, mapped='2101.00001', author=('lovelace', False)),          # first author not authoritative
        dict(final=GCS, mapped='2101.00001', author=('', True)),                   # no first author
        dict(final=GCS, mapped='2101.00001', page=RETITLED_PAGE.replace('arXiv:2101.00001v2 [cs.LG]', '')),  # no stamp
    ]
    for case in refused:
        _retitled(W, monkeypatch, **case)
        with pytest.raises(ValueError, match='Embedded first-page article title differs'):
            W.check_identity(ROW, pdf)
    assert pdf.exists()


def test_other_base_refusals_are_untouched(store, monkeypatch):
    st, W = store
    def base(row, path):
        raise ValueError('Primary arXiv identifier differs from catalog DOI')
    monkeypatch.setattr(W, '_check_identity', base)
    monkeypatch.setattr(IR, 'mapped_arxiv', lambda *a, **k: '2101.00001')
    monkeypatch.setattr(IR, 'page_text', lambda *a: RETITLED_PAGE)
    W._TIER.final = GCS
    with pytest.raises(ValueError, match='Primary arXiv identifier differs'):
        W.check_identity(ROW, st / 'objects' / 'a.pdf')
