"""The all-paper pass preserves identity, resumability, and evidence boundaries."""
import gzip
import hashlib
import json
import sqlite3

import pytest

import paper_code as C
import paper_code_collect as K


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setattr(K.P,'school_part',lambda school,part:tmp_path/part)
    monkeypatch.setattr(K.P,'store',lambda school:tmp_path/'store')
    monkeypatch.setattr(K.P,'data',lambda name,school:tmp_path/name)
    (tmp_path/'pis.json').write_text(json.dumps([dict(pi='A'),dict(pi='B')]))
    rows=[dict(work='w1',oa='https://openalex.org/W1',pi=pi,title='Exact Rendering Research Paper',doi='10.1/exact',year=2026) for pi in ['A','B']]
    with gzip.open(tmp_path/'lab_papers.jsonl.gz','wt') as stream:
        stream.writelines(json.dumps(r)+'\n' for r in rows)
    return tmp_path


def test_sync_tracks_every_paper_and_reopens_only_changed_identity(case):
    papers,_=C.inventory('s')
    with K.connection('s') as db:
        K.sync(db,papers)
        db.execute("update papers set scan_state='local_scanned'");db.commit()
        K.sync(db,papers)
        assert db.execute('select scan_state from papers').fetchone()[0]=='local_scanned'
        assert json.loads(db.execute('select payload from papers').fetchone()[0])['pis']==['A','B']
        papers['w1']['fingerprint']='new'
        K.sync(db,papers)
        assert db.execute('select scan_state from papers').fetchone()[0]=='queued'
        K.sync(db,{})
        assert db.execute('select active from papers').fetchone()[0]==0


def test_framework_and_bibliography_urls_are_candidates_not_outcomes(case):
    text='Our code is available at https://github.com/author/research.git. We use https://github.com/pytorch/pytorch.'
    hits=K.find_links(text)
    assert {h['url'] for h in hits}=={'https://github.com/author/research','https://github.com/pytorch/pytorch'}
    assert len(K.find_links('https://github.com/search?q=exact'))==0
    paper=C.inventory('s')[0]['w1']
    with K.connection('s') as db:
        K.sync(db,{'w1':paper})
        K.put_candidates(db,paper,text,'https://example.edu/paper.pdf');db.commit()
        assert db.execute('select count(*) from candidates').fetchone()[0]==2
    assert C.compute('s')['summary']['searched']==0


def repo_page(title='Exact Rendering Research Paper',source=True):
    return ('<html><meta property="og:url" content="https://github.com/author/research">'
            +( '<a href="/author/research/blob/main/train.py">train.py</a>' if source else '')
            +f'<article><h1>{title}</h1><p>This repository contains the implementation of {title}.</p></article></html>').encode()


def test_repository_requires_exact_identity_and_real_source_navigation(case):
    paper=C.inventory('s')[0]['w1']
    assert K.repo_match(repo_page(),paper)
    assert K.repo_match(repo_page('Unrelated Rendering Paper'),paper) is None
    assert K.repo_match(repo_page(source=False),paper) is None
    assert K.repo_match(repo_page().replace(b'<a href=',b'<article><a href=').replace(b'train.py</a>',b'train.py</a></article>'),paper) is None


def test_title_only_in_bibliography_does_not_establish_implementation(case):
    paper=C.inventory('s')[0]['w1']
    page=repo_page('Other Software')
    page=page.replace(b'</article>',b'<p>'+b'x'*4000+b' References: Exact Rendering Research Paper</p></article>')
    assert K.repo_match(page,paper) is None


def test_local_pass_never_marks_missing_copy_not_found(case):
    result=K.scan('s')
    assert result['scan']=={'needs_web':1}
    assert C.compute('s')['summary']['searched']==0
    assert K.scan('s')['scan']=={'needs_web':1}


def test_canonical_match_does_not_use_title_or_pending_identity():
    paper=dict(work='w1',oa='https://openalex.org/W1',doi='10.1/x',title='Same Title')
    assert K.local_id('s',paper,{'unrelated':'downloaded'},{},{}) is None
    assert K.local_id('s',paper,{'w1':'identity_unconfirmed'},{},{}) is None
    assert K.local_id('s',paper,{'canonical':'downloaded'},{'10.1/x':'alias'},{'alias':'canonical'})=='canonical'


def test_verify_crash_leaves_positive_retryable_until_evidence_is_committed(case,monkeypatch):
    paper=C.inventory('s')[0]['w1']
    with K.connection('s') as db:
        K.sync(db,{'w1':paper})
        K.put_candidates(db,paper,'Exact Rendering Research Paper. Our code is available at https://github.com/author/research','https://example.edu/paper.pdf')
        db.commit()
    class FakeFetcher:
        def __init__(self,school):self.db=sqlite3.connect(':memory:')
        def fetch(self,url):return repo_page(),None
    monkeypatch.setattr(K,'Fetcher',FakeFetcher)
    def crash(*args):raise RuntimeError('simulated interruption')
    original=C.record_many
    monkeypatch.setattr(C,'record_many',crash)
    with pytest.raises(RuntimeError,match='interruption'):K.verify('s')
    with K.connection('s') as db:
        assert db.execute('select state from candidates').fetchone()[0]=='ready'
    assert C.compute('s')['summary']['found']==0
    monkeypatch.setattr(C,'record_many',original)
    K.verify('s')
    assert C.compute('s')['summary']['found']==1
    with K.connection('s') as db:
        assert db.execute('select state from candidates').fetchone()[0]=='found'
        assert db.execute('select scan_state from papers').fetchone()[0]=='resolved'


def test_batch_is_atomic_when_any_evidence_is_invalid(case):
    paper=C.inventory('s')[0]['w1']
    text='Code: https://github.com/author/research'
    path=case/'proof.txt';path.write_text(text)
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    review=dict(paper='w1',fingerprint=paper['fingerprint'],status='found',reviewed_by='test',note='Read source',
                evidence=[dict(url='https://example.edu/paper',file=str(path),sha256=sha,quote=text)],
                repositories=[dict(url='https://github.com/author/research',relationship='author',evidence_sha256=sha,match_basis='Exact paper code statement')])
    invalid=dict(review,fingerprint='stale')
    with pytest.raises(ValueError,match='fingerprint'):C.record_many('s',[review,invalid])
    assert not C.db_path('s').exists()
    assert C.record_many('s',[])==[]
    C.record_many('s',[review])
    assert C.compute('s')['summary']['found']==1


def test_xml_asset_is_used_with_own_integrity_and_external_entities_disabled(case):
    store=case/'store';store.mkdir()
    secret=case/'private.txt';secret.write_text('DO_NOT_RESOLVE_EXTERNAL_ENTITY')
    raw=(f'<!DOCTYPE article [<!ENTITY example SYSTEM "{secret.as_uri()}">]>'
         '<article><front><article-title>Exact Rendering Research Paper</article-title></front>'
         '<body><p>'+('Substantive research content and methods. '*20)+'&example;</p></body></article>').encode()
    path=store/'paper.xml';path.write_bytes(raw)
    sha=hashlib.sha256(raw).hexdigest()
    cat=sqlite3.connect(':memory:')
    cat.execute('create table works(id,status,file_path,sha256,byte_count,download_url,identity_check)')
    cat.execute('insert into works values(?,?,?,?,?,?,?)',('w1','downloaded','missing.pdf','stale',100,'https://example.edu/stale','confirmed'))
    cat.execute('create table assets(work_id,kind,path,sha256,bytes,identity_check,url,version,license)')
    cat.execute('insert into assets values(?,?,?,?,?,?,?,?,?)',('w1','xml','paper.xml',sha,len(raw),'confirmed','https://example.edu/paper.xml','published','CC-BY'))
    with K.connection('s') as cache:
        text,url,error=K.read_local(cat,cache,'s','w1')
    assert error is None and url=='https://example.edu/paper.xml'
    assert 'Exact Rendering Research Paper' in text
    assert secret.read_text() not in text


def test_charter_host_hold_prevents_any_request(case,monkeypatch):
    fetcher=K.Fetcher.__new__(K.Fetcher);fetcher.school='s'
    monkeypatch.setattr(K.S,'host_use',lambda *args:'wayback-only')
    def denied(*args,**kwargs):raise AssertionError('A held host must not be contacted')
    monkeypatch.setattr(K.W,'live',denied)
    raw,error=fetcher.fetch('https://example.edu/paper')
    assert raw is None and 'hold' in error
