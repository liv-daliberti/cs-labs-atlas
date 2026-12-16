import dblp_pinyin_binding_school as B


def rec(pid, *names):
    return dict(pid=pid, names=list(names), school_note='Wuhan University', orcid=[], sha256='s')


def test_keys_cover_both_orders():
    k = B.keys_of('何德彪')
    assert 'debiaohe' in k and 'hedebiao' in k


def test_unique_on_both_sides_binds():
    got = B.bind([dict(name='何德彪', evidence=None)], [rec('p1', 'Debiao He')])
    assert [(p, r['pid']) for p, r in got] == [('何德彪', 'p1')]


def test_two_dblp_records_bind_nobody():
    assert B.bind([dict(name='何德彪', evidence=None)], [rec('p1', 'Debiao He'), rec('p2', 'Debiao He 0002')]) == []


def test_roster_homophones_bind_nobody():
    people = [dict(name='李艳', evidence=None), dict(name='李燕', evidence=None)]
    assert B.bind(people, [rec('p1', 'Yan Li')]) == []


def test_openalex_extension_needs_unique_candidate_and_share():
    c = dict(name='Hang Tu', aliases=[], source='openalex_rule', openalex=['https://openalex.org/A1'], oa_cs_share=1.0, oa_works=9)
    people = [dict(name='涂航')]
    assert [(p, x['openalex'][0]) for p, x in B.oa_bind(people, [c])] == [('涂航', 'https://openalex.org/A1')]
    assert B.oa_bind(people, [c, dict(c, source='dblp_affiliation')]) == []
    assert B.oa_bind(people, [dict(c, oa_cs_share=0.5)]) == []


def test_alias_spellings_of_one_candidate_do_not_block():
    c = dict(name='Zongpeng Li', aliases=['Li Zongpeng', 'Zongpeng  Li'], source='openalex_rule', openalex=['https://openalex.org/A9'], oa_cs_share=0.9, oa_works=83)
    assert len(B.oa_bind([dict(name='李宗鹏')], [c])) == 1


def test_added_english_middle_name_binds_when_unique_d0013():
    assert [(p, r['pid']) for p, r in B.bind([dict(name='李升波', evidence=None)], [rec('p1', 'Shengbo Eben Li')])] == [('李升波', 'p1')]
    assert B.bind([dict(name='李升波', evidence=None)], [rec('p1', 'Shengbo Eben Li'), rec('p2', 'Shengbo Li')]) == []


def test_qualified_han_homonym_blocks_both_provider_routes():
    people = [dict(name='吴俊军'), dict(name='吴俊军 [CYBER context d7ba859c1bce]')]
    candidate = dict(name='Junjun Wu', aliases=[], source='openalex_rule',
                     openalex=['https://openalex.org/A1'], oa_cs_share=1.0, oa_works=9)
    assert B.bind(people, [rec('p1', 'Junjun Wu')]) == []
    assert B.oa_bind(people, [candidate]) == []


def test_already_bound_roster_person_still_blocks_a_homophone():
    target = dict(name='李艳')
    roster = [target, dict(name='李燕', dblp=['existing-pid'])]
    candidate = dict(name='Yan Li', aliases=[], source='openalex_rule',
                     openalex=['https://openalex.org/A2'], oa_cs_share=1.0, oa_works=9)
    assert B.bind([target], [rec('p1', 'Yan Li')], roster=roster) == []
    assert B.oa_bind([target], [candidate], roster=roster) == []


def test_literal_han_alias_of_another_person_blocks_a_binding():
    target = dict(name='李艳')
    roster = [target, dict(name='Jane Li', aliases=['李燕'])]
    assert B.bind([target], [rec('p1', 'Yan Li')], roster=roster) == []


def test_repeated_han_forms_of_one_person_do_not_create_a_homonym():
    person = dict(name='李艳', aliases=['李艳', '李艳 [CS]'])
    assert [(name, r['pid']) for name, r in B.bind([person], [rec('p1', 'Yan Li')])] == [('李艳', 'p1')]


def test_dblp_driver_checks_complete_roster_not_only_unbound_names(tmp_path, monkeypatch):
    import json
    import re
    paths = {name: tmp_path / name for name in ['census-faculty.json', 'census-additions.json', 'rows.json', 'dblp-ids.json']}
    paths['census-faculty.json'].write_text(json.dumps({'faculty': [{'name': '李艳'}, {'name': '李燕'}]}))
    paths['census-additions.json'].write_text('[]')
    paths['rows.json'].write_text('[]')
    existing = {'李燕': {'pid': 'kept'}}
    paths['dblp-ids.json'].write_text(json.dumps(existing))
    monkeypatch.setattr(B.P, 'data', lambda name, school=None: paths[name])
    monkeypatch.setattr(B.P, 'data_w', lambda name, school=None: paths[name])
    monkeypatch.setattr(B.S, 'get', lambda school: {'window': [2016, 2026], 'web': {'domains': []}})
    monkeypatch.setattr(B.S, 'aff_rx', lambda school: re.compile('Wuhan University'))
    records = [('www', 'homepages/p1', '<author>Yan Li</author><note type="affiliation">Wuhan University</note>')]
    records += [('article', str(i), '<author>Yan Li</author><year>2020</year>') for i in range(5)]
    monkeypatch.setattr(B, 'records', lambda: iter(records))
    B.main(['whu'])
    assert json.loads(paths['dblp-ids.json'].read_text()) == existing


def test_openalex_driver_counts_source_qualified_roster_people(tmp_path, monkeypatch):
    import json
    paths = {name: tmp_path / name for name in ['census-faculty.json', 'census-additions.json', 'cs-related-candidates.json', 'openalex-identity-review.json']}
    paths['census-faculty.json'].write_text(json.dumps({'faculty': [{'name': '吴俊军'}, {'name': '吴俊军 [CYBER context]'}]}))
    paths['census-additions.json'].write_text('[]')
    paths['cs-related-candidates.json'].write_text(json.dumps([dict(name='Junjun Wu', aliases=[], source='openalex_rule', openalex=['https://openalex.org/A1'], oa_cs_share=1.0, oa_works=9)]))
    monkeypatch.setattr(B.P, 'data', lambda name, school=None: paths[name])
    monkeypatch.setattr(B.P, 'data_w', lambda name, school=None: paths[name])
    B.oa_main(['hust'])
    assert json.loads(paths['openalex-identity-review.json'].read_text())['decisions'] == {}
