"""Whole-document coverage: no page caps, dropped token tails, or stale vector joins."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location('wholepaper', Path(__file__).resolve().parents[1] / 'ai-writing/embeddings/wholepaper.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)


class Tokenizer:
    def __call__(self, text, **kwargs):
        assert kwargs['truncation'] is False
        return {'input_ids': list(range(int(text)))}

    def num_special_tokens_to_add(self, pair=False):
        return 2

    def build_inputs_with_special_tokens(self, ids):
        return [-1] + ids + [-2]


def test_all_tokens_past_old_cap_and_final_short_tail():
    seqs, count = W.all_windows(Tokenizer(), str(510 * 80 + 1))
    assert len(seqs) == 81 and len(seqs[-1]) == 3
    assert max(map(len, seqs)) == 512
    assert [i for s in seqs for i in s[1:-1]] == list(range(count))


def test_extract_every_pdf_page_and_keep_references_appendix(tmp_path, monkeypatch):
    path = tmp_path / 'paper.pdf'
    path.write_bytes(b'pdf')
    text = 'The paper title\n' + ' '.join(f'page {i}\f' for i in range(100)) + '\nReferences\na citation\nAppendix\nfinal proof'

    def run(args, **kwargs):
        assert '-l' not in args
        assert args[-2:] == [str(path), '-']
        return type('Result', (), {'returncode': 0, 'stdout': text.encode()})()

    monkeypatch.setattr(W.subprocess, 'run', run)
    pid, body, status, flags = W.extract_one(('p', str(path), 'pdf', 'The paper title'))
    assert status == 'ready' and 'final proof' in body and 'a citation' in body
    assert flags['pages'] == 100 and flags['page_cap'] is None


def test_xml_keeps_front_body_back_and_does_not_resolve_external_entities(tmp_path):
    path = tmp_path / 'paper.xml'
    path.write_text('<!DOCTYPE a [<!ENTITY secret SYSTEM "file:///etc/passwd">]><article><front>Paper title abstract and introduction</front>'
                    '<body>method results and discussion &secret;</body><back>References and Appendix final proof</back></article>')
    _, text, status, flags = W.extract_one(('p', str(path), 'xml', 'Paper title'))
    assert status == 'ready' and 'References and Appendix final proof' in text
    assert 'root:' not in text


def test_wrong_paper_title_never_gets_an_embedding(tmp_path):
    path = tmp_path / 'paper.xml'
    path.write_text('<article>This is the wrong document with enough words for an otherwise valid text extraction example.</article>')
    _, text, status, _ = W.extract_one(('p', str(path), 'xml', 'The expected scientific paper'))
    assert status == 'title_mismatch' and text == ''


def test_export_rejects_stale_text_hash_before_replacing_csv(tmp_path):
    run = tmp_path / 'run'
    d = W.connect(run / 'inputs.sqlite')
    d.executescript('create table meta(key text,value text); create table abstracts(paper_id text,text_hash text);')
    d.execute('insert into abstracts values(?,?)', ('p', 'new'))
    d.commit()
    d.close()
    d = W.result_db(run / 'vectors/vectors-000.sqlite')
    d.execute('insert into vectors values(?,?,?,?,?,?)', ('p', 'abstract', 'old', np.ones(768, np.float16).tobytes(), 1, 5))
    d.commit()
    d.close()
    out = tmp_path / 'csv'
    out.mkdir()
    (out / 'papers.csv').write_text('previous completed export')
    args = type('Args', (), {'run': run, 'csv_dir': out})()
    pytest.importorskip('orjson')
    with pytest.raises(RuntimeError, match='stale text hash'):
        W.export(args)
    assert (out / 'papers.csv').read_text() == 'previous completed export'
