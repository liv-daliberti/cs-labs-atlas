"""stage_gate.pis_of counts persons as the builder groups them (CUHK 2026-11-24: 167 census rows for 133 PIs)."""
import atlas_paths as P
import stage_gate as G


def census_row(name, **kw):
    return dict(name=name, aliases=[], is_pi=True, dblp=kw.pop('dblp', []), orcid=[], sources=[], pi_basis=None, **kw)


def setup(monkeypatch, rows, merges=()):
    files = {'census-faculty.json': dict(faculty=rows), 'census-additions.json': [], 'dblp-ids.json': {},
             'census-name-aliases.json': dict(school='t', rows=[], native_pi_merges=list(merges))}
    monkeypatch.setattr(G, 'read', lambda p, default=None: files.get(p, default))
    monkeypatch.setattr(P, 'data', lambda name, school=None, **kw: name)
    monkeypatch.setattr(G.CO, 'section', lambda *a, **k: {})


def test_shared_dblp_pid_merges_name_order_variants(monkeypatch):
    pid = ['https://dblp.org/pid/c/LeizhenCai']
    setup(monkeypatch, [census_row('CAI Leizhen', dblp=pid, collection_person_id='a'), census_row('Leizhen Cai', dblp=pid, collection_person_id='b')])
    out = G.pis_of('t')
    assert [x['name'] for x in out] == ['CAI Leizhen'] and out[0]['aliases'] == ['Leizhen Cai']


def test_reviewed_native_merge_applies_and_name_only_does_not(monkeypatch):
    ev = [dict(url='u', sha256='a' * 64, quote='q')]
    rows = [census_row('YAO Chi Chih Andrew', collection_person_id='a'), census_row('Andrew Chi Chih Yao', collection_person_id='b'),
            census_row('Wei Chen', collection_person_id='c'), census_row('CHEN Wei Ming', collection_person_id='d')]
    setup(monkeypatch, rows, [dict(canonical='Andrew Chi Chih Yao', aliases=['YAO Chi Chih Andrew'], reviewed_by='r', why='w', evidence=ev)])
    names = sorted(x['name'] for x in G.pis_of('t'))
    assert names == ['Andrew Chi Chih Yao', 'CHEN Wei Ming', 'Wei Chen']


def test_a_broken_reviewed_merge_keeps_census_rows(monkeypatch):
    ev = [dict(url='u', sha256='a' * 64, quote='q')]
    setup(monkeypatch, [census_row('A One', collection_person_id='a')], [dict(canonical='A One', aliases=['Gone Name'], reviewed_by='r', why='w', evidence=ev)])
    assert [x['name'] for x in G.pis_of('t')] == ['A One']


def test_reviewed_is_pi_row_joins_its_reviewed_merge(monkeypatch):
    # ASU 2026-12-17: 'Mojdeh Hedman' is a PI only by a reviewed is_pi override; the gate must admit it as the build does, or the
    # reviewed native merge is refused and every unmerged row comes back (319 gate PIs for the build's 311)
    ev = [dict(url='u', sha256='a' * 64, quote='q')]
    basis = dict(url='u', sha256='b' * 64, quote='Hedman, Mojdeh Associate Professor')
    rows = [census_row('Mojdeh Khorsand', collection_person_id='a'), dict(name='Mojdeh Hedman', aliases=[], is_pi=False, dblp=[], orcid=[], sources=[], pi_basis=None, collection_person_id='b'),
            census_row('Wei Chen', collection_person_id='c')]
    setup(monkeypatch, rows, [dict(canonical='Mojdeh Khorsand', aliases=['Mojdeh Hedman'], reviewed_by='r', why='w', evidence=ev)])
    monkeypatch.setattr(G.CO, 'section', lambda *a, **k: {'Mojdeh Hedman': dict(is_pi=True, pi_basis=basis)})
    out = {x['name']: x for x in G.pis_of('t')}
    assert sorted(out) == ['Mojdeh Khorsand', 'Wei Chen'] and out['Mojdeh Khorsand']['aliases'] == ['Mojdeh Hedman']


def test_a_merged_person_has_every_spelling_listing_years(monkeypatch):
    # TAMU 2026-12-18: the graduate catalog prints the legal name ('Shaoming Huang' 2018, 2021, 2023) of the feed's 'Jeff Huang'; after the
    # reviewed merge the person's 2021 is listed, so span_gaps must not report it
    ev = [dict(url='u', sha256='a' * 64, quote='q')]
    rows = [census_row('Jeff Huang', collection_person_id='a', years_listed=[2016, 2017, 2018, 2019, 2020, 2022],
                       ranks_by_year={'2016': ['ladder'], '2022': ['ladder']}),
            census_row('Shaoming Huang', collection_person_id='b', years_listed=[2018, 2021, 2023], ranks_by_year={'2021': ['ladder'], '2023': ['ladder']})]
    setup(monkeypatch, rows, [dict(canonical='Jeff Huang', aliases=['Shaoming Huang'], reviewed_by='r', why='w', evidence=ev)])
    import pihier.names
    monkeypatch.setattr(pihier.names, '_nick_pairs', lambda: set())   # no nickname table in the test (same-surname rows consult it)
    (x,) = G.pis_of('t')
    assert x['years_listed'] == [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023]
    assert G.pi_years(x) == list(range(2016, 2024)) and G.span_gaps(x) == []


def test_a_reviewed_basis_replaces_a_census_placeholder(monkeypatch):
    rb = dict(kind='advises_phd', url='u', sha256='a' * 64, quote='Advisor(s): A One')
    row = census_row('A One', collection_person_id='a')
    row['pi_basis'] = {'kind': 'none'}
    setup(monkeypatch, [row])
    monkeypatch.setattr(G.CO, 'section', lambda *a, **k: {'A One': dict(is_pi=True, pi_basis=rb)})
    assert G.pis_of('t')[0]['pi_basis'] == rb


def test_a_reviewed_basis_without_evidence_keeps_the_census_one(monkeypatch):
    cb = dict(kind='own_group', url='c', sha256='b' * 64, quote='A One Principal Investigator')
    row = census_row('A One', collection_person_id='a')
    row['pi_basis'] = cb
    setup(monkeypatch, [row])
    monkeypatch.setattr(G.CO, 'section', lambda *a, **k: {'A One': dict(pi_basis={'kind': 'advises_phd'})})
    assert G.pis_of('t')[0]['pi_basis'] == cb
