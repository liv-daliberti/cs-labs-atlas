"""Paper-code progress uses exact current identities and evidenced outcomes."""
import gzip
import hashlib
import json
import sqlite3

import pytest

import paper_code as C


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setattr(C.P, 'data', lambda name, school: tmp_path / name)
    monkeypatch.setattr(C.P, 'store', lambda school: tmp_path / 'store')
    monkeypatch.setattr(C.P, 'school_part', lambda school, part: tmp_path / 'reports')
    (tmp_path / 'pis.json').write_text(json.dumps([{'pi': 'A'}, {'pi': 'B'}, {'pi': 'Empty'}]))
    return tmp_path


def native(case, rows=None):
    if rows is None:
        rows = [dict(pi='A', work=None, oa='https://openalex.org/W1', doi='10.1/one', title='One', year=2026),
                dict(pi='B', work=None, oa='https://openalex.org/W1', doi='10.1/one', title='One', year=2026)]
    with gzip.open(case / 'lab_papers.jsonl.gz', 'wt') as stream:
        stream.writelines(json.dumps(r) + '\n' for r in rows)


def review(case, status='found'):
    result = C.compute('u')
    paper = next(iter(result['papers'].values()))
    url = 'https://github.com/author/one'
    text = f'Code for One (10.1/one): {url}'
    path = case / 'source.txt'
    path.write_text(text)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(paper=paper['paper'], fingerprint=paper['fingerprint'], status=status,
                reviewed_by='test-reviewer', note='Read the original project and repository.',
                evidence=[dict(url='https://example.edu/one', file=str(path), sha256=sha, quote=text)],
                repositories=[dict(url=url, relationship='official', evidence_sha256=sha,
                                   match_basis='The project names the exact title and DOI.')] if status == 'found' else [])


def test_inventory_counts_unique_papers_and_all_containing_labs(case):
    native(case)
    result = C.compute('u')
    assert result['summary']['papers'] == result['summary']['pending'] == 1
    assert result['labs']['A']['papers'] == result['labs']['B']['papers'] == 1
    assert result['labs']['Empty']['papers'] == 0
    assert result['labs']['Empty']['search_share'] is None
    assert result['gate'] == 'fail'
    assert C.gate_findings('u')[0]


def test_candidates_never_count_as_found_and_support_other_hosts(case):
    rows = [dict(pi='A', work='w1', oa='oa1', title='One', year=2026,
                 landing='https://github.com/author/one',
                 code_url='https://example.edu/code/one.zip',
                 appointment={'url': 'https://github.com/unrelated/roster'})]
    native(case, rows)
    result = C.compute('u')
    item = result['papers']['w1']
    assert item['status'] == 'candidate'
    assert item['candidate_urls'] == ['https://example.edu/code/one.zip', 'https://github.com/author/one']
    assert result['summary']['found'] == result['summary']['searched'] == 0
    assert C.queue(result, 'B') == []
    assert 'github.com/search?' in C.queue(result, 'A')[0]['search_urls']['github']


def test_found_stores_original_bytes_and_resolves_all_labs(case):
    native(case)
    entry = review(case)
    C.record('u', entry)
    (case / 'source.txt').unlink()
    result = C.compute('u')
    assert result['gate'] == 'pass'
    assert result['summary']['searched'] == result['summary']['found'] == 1
    assert result['labs']['B']['found'] == 1
    assert C.queue(result) == []
    assert C.gate_findings('u')[0] == []
    with sqlite3.connect(C.db_path('u')) as db:
        assert db.execute('select raw from sources').fetchone()[0].startswith(b'Code for One')


@pytest.mark.parametrize('mutation', ['hash', 'quote', 'url', 'fingerprint', 'match', 'empty', 'relation'])
def test_rejects_unverified_or_unbound_positive_results(case, mutation):
    native(case)
    entry = review(case)
    if mutation == 'hash': entry['evidence'][0]['sha256'] = '0' * 64
    if mutation == 'quote': entry['evidence'][0]['quote'] = 'fabricated quote'
    if mutation == 'url': entry['repositories'][0]['url'] = 'https://github.com/other/unrelated'
    if mutation == 'fingerprint': entry['fingerprint'] = 'old'
    if mutation == 'match': entry['repositories'][0].pop('match_basis')
    if mutation == 'empty': entry['repositories'] = []
    if mutation == 'relation': entry['repositories'][0]['relationship'] = 'guessed'
    with pytest.raises(ValueError):
        C.record('u', entry)
    assert not C.db_path('u').exists()


def test_negative_requires_all_search_routes_and_does_not_count_code(case):
    native(case)
    entry = review(case, 'not_found')
    with pytest.raises(ValueError, match='requires paper'):
        C.record('u', entry)
    entry['searches'] = [dict(route=route, url='https://example.edu/search', query='One code',
                              outcome='No associated source code located') for route in ('paper', 'github', 'web')]
    C.record('u', entry)
    result = C.compute('u')
    assert result['gate'] == 'pass'
    assert result['summary']['searched'] == result['summary']['not_found'] == 1
    assert result['summary']['found'] == 0


def test_blocked_stays_open_and_rereview_retains_history(case):
    native(case)
    C.record('u', review(case, 'blocked'))
    assert C.compute('u')['summary']['open'] == 1
    C.record('u', review(case))
    assert C.compute('u')['gate'] == 'pass'
    with sqlite3.connect(C.db_path('u')) as db:
        assert db.execute('select count(*) from reviews').fetchone()[0] == 2


def test_inventory_changes_reopen_only_changed_and_new_papers(case):
    native(case)
    C.record('u', review(case))
    native(case, [dict(pi='New lab', work=None, oa='https://openalex.org/W1', doi='10.1/one', title='One', year=2026)])
    assert C.compute('u')['labs']['New lab']['found'] == 1
    native(case, [dict(pi='A', work=None, oa='https://openalex.org/W1', doi='10.1/changed', title='Other', year=2026),
                  dict(pi='A', work='new', oa='oa2', title='New', year=2026)])
    result = C.compute('u')
    assert result['summary']['papers'] == result['summary']['open'] == 2
    assert result['papers']['https://openalex.org/W1']['stale_review']
    native(case, [])
    assert C.compute('u')['summary']['found'] == 0
    assert C.compute('u')['gate'] == 'fail'


def test_missing_inventory_is_unmeasured_and_progress_cannot_turn_stale_into_credit(case):
    assert C.compute('u')['gate'] == 'unmeasured'
    assert C.progress('u')['summary'] is None
    native(case)
    C.write(C.compute('u'))
    assert C.cells(C.progress('u'))['Code searched (papers)'] == '0/1'
    C.record('u', review(case))
    assert C.progress('u')['gate'] == 'stale'
    C.write(C.compute('u'))
    assert C.cells(C.progress('u'))['Code found (papers)'] == '1/1'
    assert 'Empty' in (case / 'reports' / 'STAGE-11.md').read_text()
    native(case, [])
    assert C.progress('u')['gate'] == 'stale'
    assert C.cells(C.progress('u'))['Code found (papers)'] == 'stale'


def test_numbered_stage_and_closeout_include_parallel_code_track(case, monkeypatch):
    import stage_gate as G
    import school_closeout as S
    native(case)
    monkeypatch.setattr(G, 'traps_for', lambda *args: [])
    monkeypatch.setattr(G, 'exceptions', lambda *args: {})
    assert G.evaluate('u', 11)['gate'] == 'fail'
    C.record('u', review(case))
    assert G.evaluate('u', 11)['gate'] == 'pass'
    assert 11 in S.STAGES
    assert 11 not in S.STAGES[10][1]


@pytest.mark.parametrize('full_refresh', [False, True])
def test_renderer_adds_code_columns_without_counting_stage11_in_existing_score(tmp_path, monkeypatch, full_refresh):
    import csv
    from pathlib import Path
    import runpy

    renderer = Path(__file__).resolve().parents[1] / 'reports' / 'schools' / 'easy-wins-20261126' / 'render.py'
    # Use the recipe's fixed publication roster, with fixture-only measurements.
    schools = json.loads(renderer.with_name('website-publication.json').read_text())['schools']
    rows = [dict(school=s, label=s, copies=dict(local_share=0.5, local=5, lab_papers=10),
                 stage3_done=1, stage3_total=1, student_percent=100, paper_percent=100,
                 gates={str(i): dict(gate='pass') for i in range(12)}, pis=1,
                 inputs_changed_during_read=False, pis_student_count_agrees=True) for s in schools]
    snapshot = dict(rows=rows, started_at_utc='2026-12-04T12:00:00+00:00',
                    generated_at_eastern='2026-12-04T07:00:00-05:00', main_commit='fixture', release='fixture')
    if full_refresh:
        snapshot['refresh_scope'] = dict(all_configured_schools=schools)
        for row in rows:
            row['paper_code'] = dict(gate='fail', summary=dict(papers=10, searched=3, found=2))
    (tmp_path / 'snapshot.json').write_text(json.dumps(snapshot))
    monkeypatch.setenv('ATLAS_PROGRESS_OUT_DIR', str(tmp_path))
    monkeypatch.setattr(C, 'progress', lambda school: dict(gate='fail', summary=dict(papers=10, searched=2, found=1)))
    runpy.run_path(str(renderer), run_name='__main__')
    ranked = json.loads((tmp_path / 'snapshot-ranked.json').read_text())['rows']
    assert all(row['completion_score'] == 95 for row in ranked)
    assert all(row['gates']['11']['gate'] == 'pass' for row in ranked)
    table = list(csv.DictReader((tmp_path / 'table.csv').open()))
    searched, found = ('3/10', '2/10') if full_refresh else ('2/10', '1/10')
    assert all(row['Code searched (papers)'] == searched and row['Code found (papers)'] == found for row in table)
    assert all(row['Gates passed'] == '0–9' for row in table)
    assert 'Code searched (papers)' in (tmp_path / 'table.md').read_text()
