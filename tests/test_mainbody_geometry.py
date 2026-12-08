"""Main-text admission and pooling invariants for the repaired paper analysis."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location('mainbody', Path(__file__).parents[1]/'ai-writing/embeddings/mainbody.py')
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


def test_supplement_title_does_not_establish_article_admission():
    title='Solar Modulation of Cosmic Nuclei over a Solar Cycle'
    text=title+'\n- SUPPLEMENTAL MATERIAL -\nTables\n'+('1.0 2.0 3.0\n'*100)
    body,status=M.article_scope(text,title)
    assert not body and status['status']=='supplement_only'


def test_reference_to_supplement_in_real_article_is_not_supplement_only():
    title='A Method for Discovering Stable Solutions'
    text=title+'\nAbstract\nWe describe a method.\n1 Introduction\nSupplementary material is online.'
    assert M.article_scope(text,title)[1]['admitted']


def test_title_cover_sheet_does_not_admit_entire_book():
    title='A Dashboard to Support Teachers During Practice'
    head=title+'\nISBN 123\nEditors\nLecture Notes in Computer Science\nProceedings'
    text='\f'.join([head]+['Chapter text']*40)
    assert not M.article_scope(text,title,'10.1007/book_2')[1]['admitted']


def test_recover_chapter_requires_title_abstract_doi_and_next_boundary():
    title='A Dashboard to Support Teachers During Practice'
    pages=[title+'\nISBN 123\nEditors\nProceedings']+['Front matter']*31
    pages += [title+'\nAbstract. We test a method.\n10.1007/book_2', 'Article body and references',
              'Different chapter\nAbstract. Other results.\n10.1007/book_3']
    text,status=M.article_scope('\f'.join(pages),title,'10.1007/book_2')
    assert status['first_pdf_page']==33 and status['last_pdf_page']==34
    assert 'Article body' in text and 'Different chapter' not in text


def test_short_tail_is_token_weighted_and_fixed_budget_never_pads():
    x=np.array([[1.,0.],[0.,1.]])
    pooled=M.pool(x,[510,1])
    np.testing.assert_allclose(pooled['mean'],[510/511,1/511])
    assert M.fixed_indices([510,510,509]) is None
    np.testing.assert_array_equal(M.fixed_indices([510]*8+[2]),[0,2,5,7])


def test_cross_window_distance_matches_explicit_distinct_paper_pairs():
    docs=[np.array([[1.,0.],[0.,1.]]),np.array([[2.,0.],[0.,2.]]),np.array([[2.,1.],[1.,2.]])]
    pooled=[M.pool(x,[510,510]) for x in docs]
    result=M.pairwise_metrics([p['mean'] for p in pooled],[p['second_moment'] for p in pooled],
                              [p['unit_mean'] for p in pooled])
    distances=[];cosines=[]
    for i in range(3):
        for j in range(i+1,3):
            distances.extend(np.sum((docs[i][:,None,:]-docs[j][None,:,:])**2,axis=2).ravel()/2)
            a=docs[i]/np.linalg.norm(docs[i],axis=1)[:,None]
            b=docs[j]/np.linalg.norm(docs[j],axis=1)[:,None]
            cosines.extend((1-a@b.T).ravel())
    np.testing.assert_allclose(result['cross_window_pair_half_squared'],np.mean(distances))
    np.testing.assert_allclose(result['cross_window_pair_cosine'],np.mean(cosines))


def test_score_and_embedding_prose_use_same_eligible_passages():
    texts=['good prose','bad extraction']
    selected,counts=M.eligible_prose('body',lambda _:texts,
        lambda p:{'midcap':1 if p.startswith('bad') else 0},str.upper,
        {'abstain_words':2,'midcap_cut':.3})
    assert selected==['GOOD PROSE'] and counts['abstained']==1


def test_invalid_window_weights_fail():
    with pytest.raises(ValueError):M.pool([[1.,2.]],[0])


def test_repository_title_cover_does_not_verify_a_different_attached_article():
    title='A Study of Reliable Learning Algorithms'
    raw=title+'\nIMPORTANT NOTE\nCitation for published version\fDifferent Research Article\nAbstract\nOther work.'
    assert M.article_scope(raw,title)[1]['status']=='repository_cover_without_matching_article'


def test_monograph_without_article_abstract_is_held_separately():
    title='The Principles of Computing and Learning'
    raw='\f'.join([title+'\nISBN 123456']+['Textbook prose']*80)
    assert not M.article_scope(raw,title)[1]['admitted']
