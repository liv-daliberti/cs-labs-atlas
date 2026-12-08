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


def test_pdf_abstract_recovery_requires_explicit_boundaries():
    text = 'Paper title\nAbstract—This is the actual abstract explaining our method and results for the study.\n1 Introduction\nBody text'
    assert W.explicit_abstract(text) == 'This is the actual abstract explaining our method and results for the study.'
    assert W.explicit_abstract('Paper title\nHere are some opening paragraphs without an abstract heading.\n1 Introduction\nBody') == ''
    assert W.explicit_abstract('Abstract\nUnbounded text without a known next section') == ''


def test_export_two_kinds_roundtrip_and_unavailable_rows(tmp_path):
    import csv
    import json
    pytest.importorskip('orjson')
    run, out = tmp_path / 'run', tmp_path / 'out'
    d = W.connect(run / 'inputs.sqlite')
    d.executescript('create table meta(key text,value text); create table abstracts(paper_id text,text_hash text);'
                   'create table papers(paper_id text,title text,amount_ai text,year int,lab text,department text,university text,PI text,copy_path text);')
    d.execute('insert into meta values(?,?)', ('created_utc', json.dumps('earlier')))
    d.execute('insert into abstracts values(?,?)', ('p1', 'ab'))
    d.executemany('insert into papers values(?,?,?,?,?,?,?,?,?)', [('p1', 'First paper', '0.25', 2020, '["Lab"]', '[["CS"]]', '["Uni"]', '["PI"]', 'copy.pdf'),
                  ('p2', 'Missing paper', '', 2021, '[]', '[]', '[]', '[]', '')])
    d.commit()
    d.close()
    d = W.connect(run / 'texts/texts-000.sqlite')
    d.execute('create table texts(paper_id text,text_hash text,status text,flags text)')
    d.execute('insert into texts values(?,?,?,?)', ('p1', 'body', 'ready', json.dumps(dict(
        source_admission_version=W.M.ADMISSION_VERSION, article_scope={'admitted': True}))))
    d.commit()
    d.close()
    d = W.result_db(run / 'vectors/vectors-000.sqlite')
    v = np.random.default_rng(2).normal(size=768).astype(np.float16)
    d.executemany('insert into vectors values(?,?,?,?,?,?)', [('p1', 'abstract', 'ab', v.tobytes(), 1, 200), ('p1', 'whole_paper', 'body', (-v).tobytes(), 100, 50999)])
    d.commit()
    d.close()
    args = type('Args', (), {'run': run, 'csv_dir': out, 'allow_pending': False})()
    # advance() preserves prior files with hard links. Replacing metadata must
    # leave those old inodes intact, just as replacing CSV/gzip does.
    import os
    out.mkdir()
    for name in ('manifest.json', 'README.txt'):
        (out / name).write_text('previous ' + name)
        os.link(out / name, out / (name + '.backup'))
    W.export(args)
    for name in ('manifest.json', 'README.txt'):
        assert (out / (name + '.backup')).read_text() == 'previous ' + name
        assert not os.path.samefile(out / name, out / (name + '.backup'))
    with (out / 'papers.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2 and rows[0]['vector'] == rows[0]['abstract_vector']
    assert np.asarray(json.loads(rows[0]['whole_paper_vector']), np.float16).tobytes() == (-v).tobytes()
    assert rows[1]['abstract_status'] == 'abstract_unavailable' and rows[1]['whole_paper_status'] == 'full_text_unavailable'
    assert json.loads((out / 'manifest.json').read_text())['complete_for_available_text'] is True


def test_new_abstract_after_worker_completion_is_scheduled(tmp_path):
    run = tmp_path / 'run'
    d = W.connect(run / 'inputs.sqlite')
    d.execute('create table abstracts(paper_id text primary key,text_hash text)')
    d.execute('insert into abstracts values(?,?)', ('old', 'hash-old'))
    d.commit()
    d.close()
    d = W.result_db(run / 'vectors/vectors-000.sqlite')
    d.execute('insert into vectors values(?,?,?,?,?,?)', ('old', 'abstract', 'hash-old', np.ones(768,np.float16).tobytes(),1,20))
    d.commit()
    d.close()
    assert W.pending_gpu_shards(run,4) == []
    # An approved provider response arrives after the worker wrote its completion marker.
    d = W.connect(run / 'inputs.sqlite')
    d.execute('insert into abstracts values(?,?)', ('new', 'hash-new'))
    d.commit()
    d.close()
    assert W.pending_gpu_shards(run,4) == [W.shard_of('new',4)]
    # A changed input hash also invalidates the old completion state.
    d = W.connect(run / 'inputs.sqlite')
    d.execute('update abstracts set text_hash=? where paper_id=?', ('changed','old'))
    d.commit()
    d.close()
    assert W.pending_gpu_shards(run,4) == sorted({W.shard_of('new',4),W.shard_of('old',4)})


def test_supplement_only_copy_is_not_full_paper_even_with_matching_title(tmp_path,monkeypatch):
    path=tmp_path/'supplement.pdf';path.write_bytes(b'pdf')
    title='Solar Modulation of Cosmic Nuclei over a Solar Cycle'
    text=title+'\n- SUPPLEMENTAL MATERIAL -\nTables\n'+('1.0 2.0 3.0\n'*100)
    monkeypatch.setattr(W.subprocess,'run',lambda *a,**kw:type('Result',(),{'returncode':0,'stdout':text.encode()})())
    _,body,status,flags=W.extract_one(('p',str(path),'pdf',title))
    assert not body and status=='supplement_only'
    assert flags['source_admission_version']==W.M.ADMISSION_VERSION
