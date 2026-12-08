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


def test_native_prose_retains_scientific_citations_for_encoder_preprocessing():
    p='The result [14] follows from equation $x=2$ in this study.'
    selected,_=M.eligible_prose(p,lambda _:[p],lambda _:{'midcap':0},None,
                              {'abstain_words':1,'midcap_cut':.3})
    assert selected==[p]


def test_abstract_end_mapping_skips_front_matter_and_preserves_original_offsets():
    abstract='We study '+('reliable scientific measurement '*6)+'with reproducible methods and careful validation.'
    layout='Article title\nMany Authors and Affiliations\n'+abstract.replace('scientific','scien-\ntific')+'\nDOI: 10.1/test\nMain research begins.'
    offset=M.abstract_end_offset(layout,abstract)
    assert layout[offset:].lstrip().startswith('.\nDOI:')
    assert M.abstract_end_offset(layout+'\n'+abstract,abstract) is None


def test_cosine_matches_squared_euclidean_on_unit_vectors_and_ignores_paper_scale():
    x=np.array([[1.,2.,3.],[3.,2.,1.],[1.,3.,2.]])
    z=x/np.linalg.norm(x,axis=1)[:,None]
    r=M.pairwise_metrics(z,np.ones(3),z)
    np.testing.assert_allclose(r['centroid_pair_half_squared'],r['centroid_pair_cosine'])
    scaled=x*np.array([.1,10.,100.])[:,None]
    a=M.pairwise_metrics(x,np.sum(x*x,axis=1),z)
    b=M.pairwise_metrics(scaled,np.sum(scaled*scaled,axis=1),z)
    np.testing.assert_allclose(a['centroid_pair_cosine'],b['centroid_pair_cosine'])
    assert not np.isclose(a['centroid_pair_euclidean'],b['centroid_pair_euclidean'])


def test_whole_abstract_match_disambiguates_a_repeated_conclusion_sentence():
    abstract='We study '+('careful measurement '*10)+'with reproducible methods and a validated scientific conclusion.'
    layout=abstract+'\nMain research text.\nConclusion: '+abstract[-120:]
    offset=M.abstract_end_offset(layout,abstract)
    assert offset is not None and offset<len(abstract)+1


def test_window_normalization_before_pooling_is_not_normalization_after_pooling():
    pooled=M.pool([[10.,0.],[0.,1.]],[510,510])
    raw_direction=pooled['mean']/np.linalg.norm(pooled['mean'])
    unit_window_direction=pooled['unit_mean']/np.linalg.norm(pooled['unit_mean'])
    assert not np.allclose(raw_direction,unit_window_direction)


def test_unheaded_bibliography_needs_sequential_dated_author_entries():
    body='Research prose with an isolated citation [1]. '*80
    refs='\n'+''.join(f'[{i}] A. Author, Scientific work, Journal (2020).\n' for i in range(1,6))
    assert M.numbered_bibliography_start(body+refs)==len(body)+1
    assert M.numbered_bibliography_start(body+'\n[1] We discuss one result in detail.') is None


def test_running_headers_removed_but_reference_and_appendix_boundaries_kept():
    pages=[f'JOURNAL OF SCIENTIFIC METHODS\nResearch prose page {i}\nReferences\nAppendix\n{i}' for i in range(1,5)]
    text,flags=M.strip_running_page_matter('\f'.join(pages))
    assert 'JOURNAL OF SCIENTIFIC METHODS' not in text
    assert text.count('References')==4 and text.count('Appendix')==4
    assert 'Research prose page 2' in text and flags['page_edge_lines_removed']>=8
