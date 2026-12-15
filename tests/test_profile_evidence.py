"""Profile evidence (stage-1 ladder step 5): charter validation, URL candidates, robots D-0141, capture judging, rows, coverage, gate."""
import collections
import json
import sqlite3
import zlib

import pytest

import profile_evidence as PE
import profile_formats as PF
import school_config as S
import stage_gate as G

DEPT = dict(code='STAT', profile_evidence=dict(halves=['2019H1', '2024H1'], format='sfu_stat_profile', link_fields=['profile'],
                                               link_match=r'sfu\.ca/stat-actsci/'))


def row(name, listed, year, half, **kw):
    return dict(dict(homepage=None), name=name, name_listed=listed, dept='STAT', year=year, half=half, titles=['Faculty'], **kw)


ROWS = [row('Derek Bingham', 'Bingham, Derek', 2018, 'H2', homepage='http://www.stat.sfu.ca/%7Edbingham/'),
        row('Derek Bingham', 'Bingham, Derek', 2023, 'H2', profile='https://www.sfu.ca/stat-actsci/department/profiles/dbingham.html'),
        row('Derek Bingham', 'Bingham, Derek', 2024, 'H2', profile='https://www.sfu.ca/stat-actsci/department/profiles/dbingham.html'),
        row('Jean-François Bégin', 'Bégin, Jean-François', 2024, 'H2', profile='https://www.sfu.ca/stat-actsci/department/profiles/jean-francois-begin.html'),
        row('Rachel Altman', 'Altman, Rachel', 2019, 'H2'),
        row('Old Timer', 'Timer, Old', 2020, 'H2', source_kind='archived_profile')]


def test_charter_validation():
    assert S.profile_evidence_errors({'code': 'X'}) == []
    assert S.profile_evidence_errors(DEPT) == []
    bad = dict(code='X', profile_evidence=dict(halves=['2019H3'], format='nope', link_fields=['email'], link_match='(',
                                               adjacent={'2020H1': ['2019H2']},
                                               patterns=[dict(url='https://h/{slug}', slug='{middle}'), dict(url='h/x', slug='{last}', **{'from': '2020'})]))
    errs = ' | '.join(S.profile_evidence_errors(bad))
    for part in ('halves must be', 'format', 'link_fields', 'link_match does not compile', 'adjacent must map', 'pattern url', 'pattern slug', 'from/to'):
        assert part in errs, part
    assert any('needs row links' in e for e in S.profile_evidence_errors(dict(code='X', profile_evidence=dict(
        halves=['2019H1'], format='sfu_stat_profile', link_fields=[]))))


def test_slug_rules():
    assert PE.slug_of('{f}{last}', 'Bingham, Derek') == 'dbingham'
    assert PE.slug_of('{first}-{last}', 'Bégin, Jean-François') == 'jeanfrancois-begin'
    assert PE.slug_of('{first}.{last}', '', 'Rachel Altman') == 'rachel.altman'
    assert PE.slug_of('{last}', '') == ''


def test_adjacent_halves_nearest_and_override():
    avail = {'2018H2', '2019H2', '2023H2', '2024H2', '2016H1'}
    assert PE.adjacent_halves('2019H1', avail) == ['2018H2', '2019H2']
    assert PE.adjacent_halves('2024H1', avail) == ['2023H2', '2024H2']
    assert PE.adjacent_halves('2016H2', {'2016H1'}, max_gap=4) == ['2016H1']
    assert PE.adjacent_halves('2019H1', avail, override=['2019H2', '2030H1']) == ['2019H2']
    assert PE.adjacent_halves('2022H1', {'2016H1'}, max_gap=2) == []


def test_plan_people_uses_row_links_patterns_and_ignores_profile_rows():
    cfg = PE.settings(dict(DEPT, profile_evidence=dict(
        DEPT['profile_evidence'], patterns=[dict(url='www.stat.sfu.ca/people/faculty/{slug}.html', slug='{f}{last}', to='20201231')])))
    plan, adj = PE.plan_people(cfg, 'STAT', ROWS)
    assert adj == {'2019H1': ['2018H2', '2019H2'], '2024H1': ['2023H2', '2024H2']}
    assert sorted(plan['2019H1']) == ['Derek Bingham', 'Rachel Altman']          # Old Timer's profile row is no roster
    # the 2018H2 homepage does not match link_match; the pattern (valid to 2020) supplies the 2019 URL
    assert plan['2019H1']['Derek Bingham'] == [('www.stat.sfu.ca/people/faculty/dbingham.html', 'pattern')]
    assert plan['2019H1']['Rachel Altman'] == [('www.stat.sfu.ca/people/faculty/raltman.html', 'pattern')]
    # 2024: the rows' profile links, deduplicated, and the pattern is out of its window
    assert plan['2024H1']['Derek Bingham'] == [('https://www.sfu.ca/stat-actsci/department/profiles/dbingham.html', 'row')]
    assert sorted(plan['2024H1']) == ['Derek Bingham', 'Jean-François Bégin']


def test_refusal_names_only_our_crawler():
    claude = 'User-agent: ClaudeBot\nDisallow: /people/\n'
    assert PE.refuses(claude, 'https://h.edu/people/x.html')
    assert not PE.refuses(claude, 'https://h.edu/research/x.html')
    assert not PE.refuses('User-agent: GPTBot\nDisallow: /\n', 'https://h.edu/people/x.html')       # D-0141: other AI crawlers do not bind
    assert not PE.refuses('User-agent: *\nDisallow: /\n', 'https://h.edu/people/x.html')           # generic groups as before (D-0106)
    assert PE.refuses('User-agent: anthropic-ai\nDisallow: /\n', 'https://h.edu/people/x.html')
    assert not PE.refuses('', 'https://h.edu/')


class FakeWB:
    """Stands in for listings/scripts/wb.py: canned CDX answers, canned bodies, no network."""
    def __init__(self, cdx_rows, bodies):
        self.cdx_rows, self.bodies, self.calls = cdx_rows, bodies, []

    def cdx(self, params, con, refresh=False):
        self.calls.append(('cdx', params['url'], params.get('from'), params.get('to')))
        r = self.cdx_rows.get(params['url'])
        if r is not None and params.get('from'):
            r = [x for x in r if params['from'] <= x['timestamp'][:8] + '' <= params['to'] or params['from'][:4] == x['timestamp'][:4]]
        return None if r is None else r

    def fetch_capture(self, ts, original, page_url, dept, con, refresh=False):
        self.calls.append(('fetch', original))
        cap = f'https://web.archive.org/web/{ts}id_/{original}'
        body = self.bodies[(ts, original)]
        con.execute('insert or replace into captures(capture_url,page_url,department,wayback_timestamp,final_url,http_status,fetched_at,sha256,nbytes,content_type,raw_zlib) '
                    'values(?,?,?,?,?,?,?,?,?,?,?)', (cap, page_url, dept, ts, cap, 200, 'now', 'sha-' + ts, len(body), 'text/html', zlib.compress(body.encode())))
        return cap

    def text(self, b):
        return b.decode('utf-8', 'replace')

    def body(self, raw):
        return zlib.decompress(raw)


@pytest.fixture
def con():
    c = sqlite3.connect(':memory:')
    c.execute('create table cdx(query text primary key, fetched_at text, status integer, body text)')
    c.execute('create table captures(capture_url text primary key, page_url text, department text, wayback_timestamp text, final_url text, http_status integer, '
              'fetched_at text, sha256 text, nbytes integer, content_type text, raw_zlib blob, blocks_json text, text text, note text)')
    c.execute('create table meta(k text primary key, v text)')
    PE.ensure_tables(c)
    return c


def test_robots_archived_group_naming_our_crawler_refuses(con, monkeypatch):
    monkeypatch.setattr(S, 'host_use', lambda key, host: 'wayback-only')           # live robots not read
    wb = FakeWB({'www.x.edu/robots.txt': [dict(timestamp='20190401000000', original='http://www.x.edu/robots.txt', statuscode='200', digest='d')]},
                {('20190401000000', 'http://www.x.edu/robots.txt'): 'User-agent: ClaudeBot\nDisallow: /people\n'})
    ok, why = PE.robots_ok(con, None, wb, 'k', 'www.x.edu/people/a.html', 2019)
    assert not ok and 'archived robots.txt 20190401000000 names our crawler' in why
    # the decision is cached: no second CDX call
    n = len(wb.calls)
    assert PE.robots_ok(con, None, wb, 'k', 'www.x.edu/people/a.html', 2019)[0] is False and len(wb.calls) == n
    # a year with no archived robots.txt, and a host that names only another AI crawler, both pass
    assert PE.robots_ok(con, None, wb, 'k', 'www.x.edu/people/a.html', 2024)[0] is False   # host-level: the refusal bars every year
    wb2 = FakeWB({'www.w.edu/robots.txt': []}, {})
    assert PE.robots_ok(con, None, wb2, 'k', 'www.w.edu/people/a.html', 2024)[0] is True
    wb3 = FakeWB({'www.y.edu/robots.txt': [dict(timestamp='20190401000000', original='http://www.y.edu/robots.txt', statuscode='200', digest='d')]},
                 {('20190401000000', 'http://www.y.edu/robots.txt'): 'User-agent: GPTBot\nDisallow: /\n'})
    assert PE.robots_ok(con, None, wb3, 'k', 'www.y.edu/people/a.html', 2019)[0] is True


def test_robots_are_host_level_a_later_group_bars_every_year(con, monkeypatch):
    """2019 archived robots allow, 2025 archived robots name ClaudeBot: the 2019 page is refused (owner rule 2026-11-05, D-0141)."""
    monkeypatch.setattr(S, 'host_use', lambda key, host: 'wayback-only')
    rows = [dict(timestamp='20190401000000', original='http://www.x.edu/robots.txt', statuscode='200', digest='a'),
            dict(timestamp='20250401000000', original='http://www.x.edu/robots.txt', statuscode='200', digest='b')]
    wb = FakeWB({'www.x.edu/robots.txt': rows},
                {('20190401000000', 'http://www.x.edu/robots.txt'): 'User-agent: *\nAllow: /\n',
                 ('20250401000000', 'http://www.x.edu/robots.txt'): 'User-agent: ClaudeBot\nDisallow: /people\n'})
    ok, why = PE.robots_ok(con, None, wb, 'k', 'www.x.edu/people/a.html', 2019)
    assert not ok and 'host barred for every year' in why and '20250401000000' in why
    # cached: another year of the same host is barred without any new request
    n = len(wb.calls)
    assert PE.robots_ok(con, None, wb, 'k', 'www.x.edu/people/b.html', 2024)[0] is False and len(wb.calls) == n
    # a cached 'allowed' is re-checked against a refusal that is recorded later
    con.execute('delete from profile_robots')
    assert PE.robots_ok(con, None, FakeWB({'www.z.edu/robots.txt': []}, {}), 'k', 'www.z.edu/p/a', 2019)[0] is True
    con.execute("insert into profile_robots values('www.z.edu',2024,'archived',200,1,'archived robots.txt X names our crawler with a matching Disallow',null,'t')")
    assert PE.robots_ok(con, None, FakeWB({}, {}), 'k', 'www.z.edu/p/a', 2019)[0] is False


def test_robots_charter_none_and_live_group(con, monkeypatch):
    monkeypatch.setattr(S, 'host_use', lambda key, host: 'none' if host == 'n.edu' else 'live')
    assert PE.robots_ok(con, None, FakeWB({}, {}), 'k', 'https://n.edu/p', 2019) == (False, 'charter host n.edu has use = none')
    monkeypatch.setattr(PE, 'sc_robots', lambda sc, host: (200, 'User-agent: Claude-User\nDisallow: /p\n'))
    wb = FakeWB({}, {})
    ok, why = PE.robots_ok(con, None, wb, 'k', 'https://l.edu/p/x', 2019)
    assert not ok and 'live robots.txt names our crawler' in why and wb.calls == []   # refused before any Wayback request


PAGE = '<html><body><h1>Derek Bingham</h1><p>Professor</p><p>Email: someone@sfu.ca</p><p>Office: K 10551</p></body></html>'


def fake_format(html):
    import re
    m = re.search(r'<h1>([^<]+)</h1><p>([^<]+)</p>', html)
    return dict(name_listed=m.group(1), titles=[m.group(2)]) if m else None


@pytest.fixture
def pe_env(con, monkeypatch):
    import school_web as sw
    monkeypatch.setitem(PF.FORMATS, 'test_profile', fake_format)
    monkeypatch.setattr(S, 'host_use', lambda key, host: 'wayback-only')
    return sw, con


def run_url(sw, con, wb, items, url='www.sfu.ca/p/dbingham.html'):
    PE.seed_plan(con, 'STAT', dict(PE.DEFAULTS), {f'{y}{h}': {'Derek Bingham': [(url, 'row')]} for y, h, _ in items})
    real = sw.wb
    sw.wb = wb
    try:
        PE.process_url(sw, con, None, 'k', 'STAT', dict(format='test_profile'), url, items, {'Derek Bingham': 'Bingham, Derek'}, lambda *a: None)
    finally:
        sw.wb = real


def cdx_rows(*stamps):
    return [dict(timestamp=t, original='https://www.sfu.ca/p/dbingham.html', statuscode='200', digest='d') for t in stamps]


def test_process_url_one_cdx_call_covers_all_halves(pe_env):
    sw, con = pe_env
    wb = FakeWB({'www.sfu.ca/p/dbingham.html': cdx_rows('20190220000000', '20190228000000', '20240301000000'),
                 'www.sfu.ca/robots.txt': []},
                {(t, 'https://www.sfu.ca/p/dbingham.html'): PAGE for t in ('20190228000000', '20240301000000')})
    run_url(sw, con, wb, [(2019, 'H1', 'Derek Bingham'), (2024, 'H1', 'Derek Bingham')])
    person_cdx = [c for c in wb.calls if c[0] == 'cdx' and 'robots' not in c[1]]
    assert person_cdx == [('cdx', 'www.sfu.ca/p/dbingham.html', '20190101', '20240630')]       # ONE call over both halves
    got = {(y, h): (s, ts) for y, h, s, ts in con.execute('select year, half, status, wayback_timestamp from profile_plan')}
    assert got == {(2019, 'H1'): ('ok', '20190228000000'), (2024, 'H1'): ('ok', '20240301000000')}   # nearest the half's middle (1 April)
    assert json.loads(con.execute("select quote from profile_plan where year=2019").fetchone()[0]) == ['Derek Bingham', 'Professor']
    assert PE.summary(con)[('STAT', '2019H1')] == dict(people=1, found=1, by_status={'ok': 1})


def test_process_url_records_why_a_capture_does_not_count(pe_env):
    sw, con = pe_env
    stamp = '20190228000000'
    cases = {'challenge': '<html><title>Just a moment...</title></html>',
             'unusable': '<html><body><h1>Someone Else</h1><p>Professor</p></body></html>'}
    for status, page in cases.items():
        con.execute('delete from profile_plan')
        wb = FakeWB({'www.sfu.ca/p/dbingham.html': cdx_rows(stamp), 'www.sfu.ca/robots.txt': []}, {(stamp, 'https://www.sfu.ca/p/dbingham.html'): page})
        run_url(sw, con, wb, [(2019, 'H1', 'Derek Bingham')])
        assert con.execute('select status from profile_plan').fetchone()[0] == status
    con.execute('delete from profile_plan')
    run_url(sw, con, FakeWB({'www.sfu.ca/p/dbingham.html': cdx_rows('20181201000000'), 'www.sfu.ca/robots.txt': []}, {}), [(2019, 'H1', 'Derek Bingham')])
    assert con.execute('select status, reason from profile_plan').fetchone()[0] == 'nocapture'      # a capture outside the half does not count


def test_process_url_cdx_failure_leaves_work_for_the_next_run(pe_env):
    sw, con = pe_env
    wb = FakeWB({'www.sfu.ca/robots.txt': []}, {})                      # the person URL's CDX answer is None (failed)
    run_url(sw, con, wb, [(2019, 'H1', 'Derek Bingham')])
    assert con.execute('select status from profile_plan').fetchone()[0] == 'todo' and PE.pending(con) == 1


def test_robots_refusal_requests_nothing_from_the_host(pe_env):
    sw, con = pe_env
    wb = FakeWB({'www.sfu.ca/robots.txt': cdx_rows('20190301000000')}, {('20190301000000', 'https://www.sfu.ca/p/dbingham.html'): 'User-agent: ClaudeBot\nDisallow: /p/\n'})
    wb.cdx_rows['www.sfu.ca/robots.txt'][0]['original'] = 'https://www.sfu.ca/robots.txt'
    wb.bodies[('20190301000000', 'https://www.sfu.ca/robots.txt')] = 'User-agent: ClaudeBot\nDisallow: /p/\n'
    run_url(sw, con, wb, [(2019, 'H1', 'Derek Bingham')])
    assert con.execute('select status from profile_plan').fetchone()[0] == 'robots_refused'
    assert not [c for c in wb.calls if c[0] == 'cdx' and 'robots' not in c[1]]      # no person CDX call, no profile fetch


def test_seed_plan_caps_and_nourl(con):
    cfg = dict(PE.DEFAULTS, max_people_per_half=2)
    PE.seed_plan(con, 'STAT', cfg, {'2019H1': {'A A': [('u1', 'row')], 'B B': [], 'C C': [('u3', 'row')]}})
    st = dict(con.execute('select person, status from profile_plan'))
    assert st == {'A A': 'todo', 'B B': 'nourl', 'C C': 'capped'}
    assert PE.summary(con)[('STAT', '2019H1')]['people'] == 3        # capped people still count in M


def test_rows_and_coverage(con):
    for person, status, ts in (('Derek Bingham', 'ok', '20190228000000'), ('Rachel Altman', 'nocapture', None), ('Gone Person', 'nourl', None)):
        con.execute('insert into profile_plan(dept,year,half,person,url,origin,status,capture_url,wayback_timestamp,name_found,titles_json,quote,sha256) values(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    ('STAT', 2019, 'H1', person, 'u', 'row', status, 'https://web.archive.org/web/20190228000000id_/http://x/', ts, 'Derek Bingham',
                     json.dumps(['Professor of Statistics']), json.dumps(['Derek Bingham', 'Professor of Statistics']), 'abc'))
    con.execute("insert into profile_plan(dept,year,half,person,url,origin,status) values('STAT',2024,'H1','Z Z','u','row','nocapture')")
    cfg = {'departments': [DEPT]}
    import listing_rows as R
    rows, cov, counts = PE.rows_and_coverage(cfg, con, {}, {'STAT': __import__('re').compile('statistics', 2)}, R.listing_rank, R.given_first, R.public_quote)
    assert len(rows) == 1 and counts['profile_rows'] == 1
    r = rows[0]
    assert (r['source_kind'], r['observed'], r['year'], r['half'], r['rank'], r['profile']) == ('archived_profile', '20190228000000', 2019, 'H1', 'ladder', 'u')
    assert r['quote'] == 'Derek Bingham [...] Professor of Statistics' and r['dept_title'] == ['Professor of Statistics']
    assert cov == [('STAT', 2019, 'profile evidence H1', 'partial: profile evidence (1 of 3 adjacent-roster people found)'),
                   ('STAT', 2024, 'profile evidence H1', 'nocapture: profile evidence found 0 of 1 adjacent-roster people')]
    # a school without the table: nothing at all
    assert PE.rows_and_coverage({'departments': [{'code': 'STAT'}]}, con, {}, {}, None, None, None) == ([], [], collections.Counter())


@pytest.fixture
def tree(tmp_path, monkeypatch):
    import atlas_paths as P
    cfg = {'status': 'onboarding', 'window': [2018, 2020], 'hosts': [{'host': 'a'}], 'departments': [dict(code='STAT', coverage='affiliated', listings=[])]}
    monkeypatch.setattr(P, 'data', lambda name, school=None, **k: tmp_path / (school or '_') / name)
    monkeypatch.setattr(G.S, 'get', lambda key: cfg)
    (tmp_path / 'u').mkdir()
    return lambda cov: (tmp_path / 'u' / 'coverage.json').write_text(json.dumps(cov))


def test_gate_counts_profile_evidence_as_covered_partial(tree):
    tree({'STAT': {'2018': {'STAT faculty H1': 'ok'}, '2019': {'STAT faculty H1': 'nocapture: none', 'STAT faculty H2': 'nocapture: none',
                                                                'profile evidence H1': 'partial: profile evidence (12 of 59 adjacent-roster people found)'},
                   '2020': {'STAT faculty H1': 'nocapture: none'}}})
    bad, counts = G.g1('u')
    rep = counts['roster_coverage']['STAT']
    assert rep['partial_or_uncovered'] == ['2020: nocapture: none']          # 2019 is covered-partial, 2020 stays open
    assert rep['profile_evidence_halves'] == ['2019H1: partial 12 of 59 adjacent-roster people'] and rep['profile_evidence_years'] == [2019]
    assert counts['profile_evidence_halves'] == ['STAT 2019H1: partial 12 of 59 adjacent-roster people'] and counts['roster_years_open'] == 1
    assert counts['roster_years_partial'] == 1   # the headline: open 1 / partial 1, never 'complete'
    assert bad == []


def test_gate_is_unchanged_without_profile_evidence(tree):
    tree({'STAT': {'2018': {'STAT faculty H1': 'ok'}, '2019': {'STAT faculty H1': 'nocapture: none'},
                   '2020': {'STAT faculty H1': 'nocapture: none', 'profile evidence H1': 'nocapture: profile evidence found 0 of 5 adjacent-roster people'}}})
    bad, counts = G.g1('u')
    assert counts['roster_coverage']['STAT']['partial_or_uncovered'][0] == '2019: nocapture: none' and counts['roster_years_open'] == 2
    assert counts['roster_years_partial'] == 0
    assert 'profile_evidence_halves' not in counts and 'profile_evidence_halves' not in counts['roster_coverage']['STAT']
    assert PE.PARTIAL.fullmatch('partial: profile evidence (1 of 2 adjacent-roster people found)')


# ---- the SFU format on a real archived page (www.sfu.ca/stat-actsci/department/profiles/rachelm.html, Wayback 20240228104856; scripts, e-mail and
# the footer address stripped) ----

def test_sfu_stat_profile_reads_name_and_titles_only():
    from pathlib import Path
    html = (Path(__file__).parent / 'fixtures' / 'sfu_stat_profile_20240228.html').read_text()
    got = PF.parse(html, 'sfu_stat_profile')
    assert got == dict(name_listed='Rachel Altman', titles=['Associate Professor', 'Statistics & Actuarial Science'])
    assert '@' not in json.dumps(got)
    assert PF.same_person(got['name_listed'], 'Rachel Altman', 'Altman, Rachel')
    assert PF.same_person('Rachel MacKay Altman', 'Rachel Altman')
    assert not PF.same_person('Derek Bingham', 'Rachel Altman', 'Altman, Rachel')
    assert PF.parse('<html><body><h1>Faculty profiles</h1><ul><li>Altman</li></ul></body></html>', 'sfu_stat_profile') is None   # the navigation page


def test_sfu_stat_profile_personal_page_needs_name_and_department_title():
    page = ('<html><head><title>Derek Bingham - SFU</title></head><body><h1>Derek Bingham</h1>'
            '<p>I am a Professor in the Department of Statistics and Actuarial Science at Simon Fraser University.</p></body></html>')
    got = PF.parse(page, 'sfu_stat_profile')
    assert got['name_listed'] == 'Derek Bingham' and got['titles'][0].startswith('Professor in the Department of Statistics')
    assert PF.parse('<html><body><h1>Derek Bingham</h1><p>Research notes on designs.</p></body></html>', 'sfu_stat_profile') is None


def test_quote_parts_are_verbatim_and_contact_free():
    import school_web as sw
    html = (__import__('pathlib').Path(__file__).parent / 'fixtures' / 'sfu_stat_profile_20240228.html').read_text()
    flat = PE.flat_text(sw, zlib.compress(html.encode()), 'text/html', 'https://web.archive.org/web/20240228104856id_/x')
    parts = PE.quote_parts(flat, PF.parse(html, 'sfu_stat_profile'))
    assert parts == ['Rachel Altman', 'Associate Professor', 'Statistics & Actuarial Science']
    assert PE.quote_parts('Rachel Altman Associate Professor', dict(name_listed='Rachel Altman', titles=['Full Professor'])) is None


def test_prefix_mode_one_cdx_call_for_a_shared_directory(pe_env):
    sw, con = pe_env
    base = 'https://www.sfu.ca/stat-actsci/department/profiles/'
    urls = [f'{base}p{i}.html' for i in range(5)]
    assert PE.prefix_groups(urls + ['http://www.stat.sfu.ca/~x/'], 4) == {'www.sfu.ca/stat-actsci/department/profiles/': urls}
    assert PE.norm_url('http://www.stat.sfu.ca:80/%7Edb/') == 'stat.sfu.ca/~db'
    listed = [dict(timestamp='20240228000000', original=u, statuscode='200', digest='d') for u in urls[:3]]
    wb = FakeWB({'www.sfu.ca/stat-actsci/department/profiles/': listed}, {})
    got = PE.prefix_answers(wb, con, 'www.sfu.ca/stat-actsci/department/profiles/', {u: [(2024, 'H1', 'x')] for u in urls})
    assert len(wb.calls) == 1 and sorted(got) == sorted(PE.norm_url(u) for u in urls[:3])
    assert PE.prefix_answers(FakeWB({'d/': None}, {}), con, 'd/', {'u': [(2024, 'H1', 'x')]}) is None     # failure: exact URLs instead


def test_sfu_personal_page_name_furniture_is_dropped():
    page = ('<html><body><h1>Brad McNeney’s Homepage</h1><p>Associate Professor, Department of Statistics and Actuarial Science</p></body></html>')
    assert PF.parse(page, 'sfu_stat_profile')['name_listed'] == 'Brad McNeney'


# ---- reviewed dated evidence (ladder steps 3 and 5 share one row path) ----

OUTLINE = '<html><body><h1>Data science</h1><p>Academic unit Computer Science</p><p>Teaching staff Coordinator Ali Anaissi, ali.anaissi@example.edu</p><p>Semester 1, 2020</p></body></html>'


def dated_env(tmp_path_factory=None):
    import hashlib
    c = sqlite3.connect(':memory:')
    c.execute('create table live (url text primary key, fetched_at text, status int, sha256 text, content_type text, raw_zlib blob, text text)')
    raw = OUTLINE.encode()
    url = 'https://www.example.edu/units/COMP5310/2020-S1C'
    sha = hashlib.sha256(raw).hexdigest()
    c.execute('insert into live values(?,?,?,?,?,?,?)', (url, '2026-12-10T14:57:21', 200, sha, 'text/html', zlib.compress(raw), ''))
    src = dict(dept='CS', slot='unit outlines', source_kind='unit_outline_coordinator', url=url, sha256=sha, fetched_at='2026-12-10T14:57:21',
               evidence_date=dict(year=2020, half='H1'), date_text='Semester 1, 2020',
               entries=[dict(name='Ali Anaissi', title='Coordinator', quote='Coordinator Ali Anaissi')])
    return c, src


def dated(c, src, **kw):
    import listing_rows as R
    import school_web as sw
    flat = lambda raw, ct, url: ' '.join(' '.join(t for _, t in sw.extract.blocks(sw.body(raw), ct, url)).split())  # noqa: E731
    return PE.dated_evidence_rows(dict(sources=[src]), c, {'CS'}, {}, {'CS': __import__('re').compile('.')}, R.listing_rank, R.public_quote, flat, **kw)


def test_dated_evidence_rows_keep_evidence_date_and_fetch_date_apart():
    c, src = dated_env()
    rows, cov, counts = dated(c, src)
    r = rows[0]
    assert (r['source_kind'], r['observed'], r['year'], r['half'], r['fetched_at'], r['name']) == (
        'unit_outline_coordinator', '20200101', 2020, 'H1', '2026-12-10T14:57:21', 'Ali Anaissi')
    assert r['quote'] == 'Coordinator Ali Anaissi' and r['titles'] == ['Coordinator'] and '@' not in r['quote']
    assert cov == [('CS', 2020, 'unit_outline_coordinator H1', 'partial: unit_outline_coordinator (1 names)')]
    src['complete'], src['expected_entries'] = True, 1
    assert dated(c, src)[1][0][3] == 'ok'


def test_collective_dated_document_keeps_receipt_without_person_pointer():
    c, src = dated_env()
    legacy = dated(c, src)[0][0]
    assert legacy['profile'] == src['url']
    src['entries'][0]['profile'] = None
    row = dated(c, src)[0][0]
    assert row['profile'] is None
    assert {k: v for k, v in row.items() if k != 'profile'} == {k: v for k, v in legacy.items() if k != 'profile'}
    # Removing an invented document pointer is not authority to merge opaque names.
    import census_build as C
    a = dict(row, name='이성환')
    b = dict(a, observed='20210101', year=2021, url='https://www.example.edu/handbook/2021')
    assert len(C.merge_people([a, b])) == 2


def test_dated_document_cannot_invent_an_unreceipted_person_pointer():
    c, src = dated_env()
    src['entries'][0]['profile'] = 'https://www.example.edu/people/ali'
    with pytest.raises(ValueError, match='profile must be null or the receipted source URL'):
        dated(c, src)


@pytest.mark.parametrize('change,msg', [(dict(sha256='0' * 64), 'receipt'), (dict(fetched_at='2026-12-11T00:00:00'), 'receipt'),
                                        (dict(date_text='Semester 2, 2020'), 'date_text'), (dict(evidence_date=dict(year=2020)), 'exactly one of'),
                                        (dict(entries=[dict(name='Ali Anaissi', quote='Coordinator Someone Else')]), 'not verbatim'),
                                        (dict(source_kind='Bad Kind'), 'source_kind'), (dict(complete=True, expected_entries=3), 'expected_entries')])
def test_dated_evidence_refuses_what_it_cannot_prove(change, msg):
    c, src = dated_env()
    with pytest.raises(ValueError, match=msg):
        dated(c, dict(src, **change))


def test_gate_counts_dated_evidence_as_covered_partial_and_reports_it_apart(tree):
    tree({'STAT': {'2018': {'STAT faculty H1': 'ok'}, '2019': {'STAT faculty H1': 'nocapture: none', 'unit_outline_coordinator H1': 'partial: unit_outline_coordinator (30 names)'},
                   '2020': {'STAT faculty H1': 'nocapture: none'}}})
    bad, counts = G.g1('u')
    rep = counts['roster_coverage']['STAT']
    assert rep['partial_or_uncovered'] == ['2020: nocapture: none'] and rep['dated_evidence_halves'] == ['2019 H1: partial unit_outline_coordinator (30 names)']
    assert counts['dated_evidence_halves'] == ['STAT 2019 H1: partial unit_outline_coordinator (30 names)'] and 'profile_evidence_halves' not in counts
    assert counts['roster_years_open'] == 1 and counts['roster_years_partial'] == 1   # dated partial years count in the headline too


# ---- edition-dated captures (catalog pages that print their edition); snippets are real stored text of catalog.unc.edu 2019 and catalog.uic.edu 2016 captures ----

UNC_FOOTER = 'Feedback? Contact the catalog office © 2019-2020 Copyright Back to Top Print Options'
UIC_FOOTER = 'Questions about this site? Contact the Webmaster. © 2015-2017 The Board of Trustees of the University of Illinois. Download PDF of the 2015-2017 Undergraduate Catalog'
ED_RX = __import__('re').compile(r'©\s*(\d{4})\s*[-–]\s*(\d{2,4})')


def test_edition_label_and_halves():
    assert PE.parse_edition(UNC_FOOTER, ED_RX) == '2019-2020' and PE.edition_halves('2019-2020') == [(2019, 'H2'), (2020, 'H1')]
    assert PE.parse_edition(UIC_FOOTER, ED_RX) == '2015-2017'
    assert PE.edition_halves('2015-2017') == [(2015, 'H2'), (2016, 'H1'), (2016, 'H2'), (2017, 'H1')]          # a two-year edition: four halves
    assert PE.parse_edition('© 2017-19 published and archived Summer 2017', ED_RX) == '2017-2019'
    assert PE.parse_edition('© 2099-2020', ED_RX) is None and PE.parse_edition('no label here', ED_RX) is None   # no match: no extension
    assert PE.parse_edition('© 2019-2030', ED_RX) is None                                                      # not a 1-3 year span


def test_edition_extension_covers_the_halves_without_a_capture_of_their_own():
    cap = 'https://web.archive.org/web/20190815000000id_/https://catalog.unc.edu/cs/'
    rows = [dict(name='A B', dept='CS', slot='Catalog', kind='main', year=2019, half='H2', observed='20190815000000', capture_url=cap),
            dict(name='C D', dept='CS', slot='Catalog', kind='main', year=2019, half='H2', observed='20190815000000', capture_url=cap),
            dict(name='E F', dept='CS', slot='Other', kind='main', year=2019, half='H2', observed='20190815000000', capture_url='x')]
    new, covered = PE.edition_extension(rows, {'Catalog': None}, {cap: '2019-2020'}, lambda dept, slot, y, h: (y, h) == (2019, 'H2'))
    assert [(r['name'], r['year'], r['half'], r['observed'], r['edition_extended_from']) for r in new] == [('A B', 2020, 'H1', '20190815000000', '2019H2'), ('C D', 2020, 'H1', '20190815000000', '2019H2')]
    assert all(r['edition'] == '2019-2020' and r['evidence_basis'] == 'printed_edition' for r in rows[:2]) and 'edition' not in rows[2]    # other slots untouched
    assert covered == [('CS', 2020, 'H1', 'Catalog', '2019-2020', 'main')]
    assert PE.edition_coverage(covered, {}) == [('CS', 2020, 'Catalog edition 2019-2020 H1', 'ok')]
    # an own capture of that half wins; a non-roster slot is partial
    assert PE.edition_extension(rows, {'Catalog': None}, {cap: '2019-2020'}, lambda *a: True)[0] == []
    assert PE.edition_coverage([('CS', 2020, 'H1', 'Emeriti', '2019-2020', 'emeritus')], {('CS', 2020, 'H1', 'Emeriti'): 4}) == [
        ('CS', 2020, 'Emeriti edition 2019-2020 H1', 'partial: edition_dated (4 names)')]
    assert PE.edition_extension(rows, {'Catalog': None}, {cap: None}, lambda *a: False)[0] == []             # no label: capture date only


def test_charter_edition_validation():
    ok = dict(slot='Catalog', url='u', edition=dict(regex=r'©\s*(\d{4})-(\d{4})', covers='academic_year'))
    assert S.edition_errors('CS', ok) == [] and S.edition_errors('CS', {'slot': 's'}) == []
    for bad in (dict(regex='(\\d{4})', covers='academic_year'), dict(regex='(', covers='academic_year'), dict(regex='(a)(b)', covers='calendar')):
        assert S.edition_errors('CS', dict(ok, edition=bad))


def test_gate_counts_edition_dated_halves_as_covered_not_partial(tree):
    tree({'STAT': {'2018': {'STAT faculty H1': 'ok'}, '2019': {'STAT faculty H1': 'nocapture: none', 'STAT faculty H2': 'ok'},
                   '2020': {'STAT faculty H1': 'nocapture: none', 'STAT faculty edition 2019-2020 H1': 'ok'}}})
    bad, counts = G.g1('u')
    rep = counts['roster_coverage']['STAT']
    assert rep['partial_or_uncovered'] == [] and counts['roster_years_open'] == 0 and bad == []
    assert rep['edition_dated_halves'] == ['2020H1: edition 2019-2020 (STAT faculty)'] and counts['edition_dated_halves'] == ['STAT 2020H1: edition 2019-2020 (STAT faculty)']
    assert 'profile_evidence_halves' not in counts and 'dated_evidence_halves' not in counts


def test_sfu_personal_page_web_site_furniture():
    page = '<html><body><h1>Jean-François Bégin’s Web Site</h1><p>Assistant Professor, Statistics and Actuarial Science</p></body></html>'
    assert PF.parse(page, 'sfu_stat_profile')['name_listed'] == 'Jean-François Bégin'


# ---- ASU acceptance fixes: academic-year sources, given-first names, PDF text, the DATA_FILES entry ----

def test_dated_academic_year_source_becomes_halves_and_given_first_names():
    import hashlib
    import listing_rows as R
    c = sqlite3.connect(':memory:')
    c.execute('create table live (url text primary key, fetched_at text, status int, sha256 text, content_type text, raw_zlib blob, text text)')
    raw = b'<html><body><p>Instructional Faculty List 2018-2019</p><p>Ahn, Gail-Joon Professor Sch of Computing</p></body></html>'
    sha = hashlib.sha256(raw).hexdigest()
    c.execute('insert into live values(?,?,?,?,?,?,?)', ('https://x.edu/f.html', '2026-12-10T16:11:34', 200, sha, 'text/html', zlib.compress(raw), ''))
    src = dict(dept='CS', slot='faculty', source_kind='catalog_faculty_list', url='https://x.edu/f.html', sha256=sha, fetched_at='2026-12-10T16:11:34',
               evidence_date=dict(year=2019, academic_year='2018-2019'), date_text='Instructional Faculty List 2018-2019',
               entries=[dict(name='Ahn, Gail-Joon', title='Professor', quote='Ahn, Gail-Joon Professor Sch of Computing')])
    import school_web as sw
    flat = lambda r, ct, u: ' '.join(' '.join(t for _, t in sw.extract.blocks(sw.body(r), ct, u)).split())  # noqa: E731
    rows, cov, _ = PE.dated_evidence_rows(dict(sources=[src]), c, {'CS'}, {}, {'CS': __import__('re').compile('.')}, R.listing_rank, R.public_quote, flat, given_first=R.given_first)
    assert [(r['year'], r['half'], r['name'], r['name_listed']) for r in rows] == [(2018, 'H2', 'Gail-Joon Ahn', 'Ahn, Gail-Joon'), (2019, 'H1', 'Gail-Joon Ahn', 'Ahn, Gail-Joon')]
    assert [x[1:] for x in cov] == [(2018, 'catalog_faculty_list H2', 'partial: catalog_faculty_list (1 names)'), (2019, 'catalog_faculty_list H1', 'partial: catalog_faculty_list (1 names)')]


def test_dated_evidence_manifest_is_a_registered_data_file_and_pdf_needs_pdftotext(tmp_path, monkeypatch):
    import hashlib
    import atlas_paths as P
    import listing_rows as R
    assert 'dated-evidence.json' in {r[0] for r in P.DATA_FILES}
    raw = b'%PDF-1.4 fake'
    sha = hashlib.sha256(raw).hexdigest()
    db = tmp_path / 'school-captures.sqlite'
    c = sqlite3.connect(db)
    c.execute('create table live (url text primary key, fetched_at text, status int, sha256 text, content_type text, raw_zlib blob, text text)')
    c.execute('insert into live values(?,?,?,?,?,?,?)', ('https://x.edu/a.pdf', 't', 200, sha, 'application/pdf', zlib.compress(raw), ''))
    c.commit()
    c.close()
    man = tmp_path / 'dated-evidence.json'
    src = dict(dept='CS', slot='s', source_kind='annual_report', url='https://x.edu/a.pdf', sha256=sha, fetched_at='t', evidence_date=dict(year=2020, half='H1'),
               date_text='2020', entries=[dict(name='A B', quote='A B')])
    man.write_text(json.dumps(dict(sources=[src])))
    monkeypatch.setattr(R.P, 'data', lambda name, school=None, **k: man if name == 'dated-evidence.json' else db)
    monkeypatch.setattr(R.P, 'reviewed_path', lambda *a, **k: man)
    monkeypatch.setattr(R.S, 'listing_units', lambda cfg: [{'code': 'CS'}])
    def fake_run(cmd, **kw):
        assert cmd[0] == 'pdftotext' and cmd[1] == '-layout' and kw['input'] == raw
        return __import__('types').SimpleNamespace(stdout=b'Annual report 2020  A B  Professor')
    monkeypatch.setattr(R.subprocess, 'run', fake_run)
    rows, cov, _ = R.dated_evidence('k', {'window': [2016, 2026]}, {}, {'CS': __import__('re').compile('.')})
    assert rows[0]['name'] == 'A B' and cov[0][3] == 'partial: annual_report (1 names)'
    def missing(cmd, **kw):
        raise FileNotFoundError('pdftotext')
    monkeypatch.setattr(R.subprocess, 'run', missing)
    with pytest.raises(RuntimeError, match='pdftotext'):
        R.dated_evidence('k', {'window': [2016, 2026]}, {}, {'CS': __import__('re').compile('.')})


def test_dated_evidence_capture_backed_pdf_source():
    """A Wayback-only source (OSU Trustees PDF, live host behind a challenge): receipt = sha256 + wayback_timestamp of the stored capture; the date is the printed one."""
    import shutil
    import listing_rows as R
    import school_web as sw
    import atlas_paths as P
    db = P.data('school-captures.sqlite', 'osu')
    if not db.exists() or not shutil.which('pdftotext'):
        pytest.skip('needs the OSU stage-1 capture store and pdftotext')
    c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    row = c.execute("select capture_url, sha256, fetched_at from captures where wayback_timestamp='20220826164916' and content_type like '%pdf%'").fetchone()
    if not row:
        pytest.skip('capture not stored')
    import subprocess

    def flat(raw, ct, url):
        return ' '.join(subprocess.run(['pdftotext', '-layout', '-', '-'], input=sw.body(raw), capture_output=True, check=True).stdout.decode('utf8', 'replace').split())
    src = dict(dept='CS', slot='trustees', source_kind='trustees_resolutions', capture_url=row[0], wayback_timestamp='20220826164916', sha256=row[1],
               evidence_date=dict(year=2022, half='H2'), date_text='held August 18, 2022',
               entries=[dict(name='ERIC M. ANDERMAN', title='Professor (Interim Dean and Director)', quote='Name: ERIC M. ANDERMAN Title: Professor (Interim Dean and Director)')])
    args = (c, {'CS'}, {}, {'CS': __import__('re').compile('.')}, R.listing_rank, R.public_quote, flat)
    rows, cov, _ = PE.dated_evidence_rows(dict(sources=[src]), *args)
    assert (rows[0]['year'], rows[0]['half'], rows[0]['wayback_timestamp'], rows[0]['source_kind'], rows[0]['capture_url']) == (2022, 'H2', '20220826164916', 'trustees_resolutions', row[0])
    assert cov[0][3] == 'partial: trustees_resolutions (1 names)'
    for change, msg in ((dict(sha256='0' * 64), 'receipt'), (dict(wayback_timestamp='20220826164917'), 'receipt'), (dict(date_text='held August 19, 2022'), 'date_text')):
        with pytest.raises(ValueError, match=msg):
            PE.dated_evidence_rows(dict(sources=[dict(src, **change)]), *args)
