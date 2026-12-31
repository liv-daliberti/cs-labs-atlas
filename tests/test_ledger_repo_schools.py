"""2026-11-05: the unavailability ledger runs over every charter school (onboarding ones too); release 20261105c's ledger stage crashed with
KeyError 'uchicago' because the repository table and its link patterns covered only the released schools."""
import re

import school_config as C
import unavailable_ledger as U


def test_every_charter_school_has_a_repository_name_and_pattern():
    schools = set(C.released()) | set(C.onboarding()) if hasattr(C, 'released') else set(C.onboarding()) | {'princeton', 'cmu', 'epfl', 'mit', 'berkeley', 'stanford', 'michigan'}
    samples = {'uchicago': 'knowledge.uchicago.edu/record/1', 'gatech': 'repository.gatech.edu/entities/publication/x',
               'berkeley': 'escholarship.org/uc/item/1', 'michigan': 'deepblue.lib.umich.edu/handle/1', 'stanford': 'purl.stanford.edu/ab1'}
    for s in schools:
        # 2026-11-06: a school needs a repository name and pattern from the table OR its charter's [repository] (repo_name/repo_pattern fall back),
        # so an onboarding school needs no code edit; the four harvested schools are matched by their own harvest, not a link pattern
        assert U.repo_name(s) != 'the school repository', s
        if s in ('princeton', 'mit', 'cmu', 'epfl'):
            continue
        pat = re.compile(U.repo_pattern(s), re.I)
        if s in samples:
            assert pat.search('https://' + samples[s]), s


def test_load_school_reads_the_catalog_where_ftp_common_does_and_a_missing_one_sets_every_field(tmp_path, monkeypatch):
    """2026-12-31: rice/unc/asu ledgers died with KeyError 'all_urls' in the PMC stage; the ledger looked for <STORES>/<school>/catalog.sqlite
    while add_works (P.store) had written schools/<school>/store, and the no-catalog branch left all_urls/untried unset."""
    import json
    F = U.F
    (tmp_path / 'copies.json').write_text(json.dumps(dict(papers={'k1': dict(status='queued', catalog='W1')})))
    monkeypatch.setattr(F.P, 'data', lambda name, school: tmp_path / name)
    monkeypatch.setattr(F, 'lab_papers', lambda school: {'k1': dict(title='A paper title long enough', doi=None)})
    asked = []
    monkeypatch.setattr(F.P, 'store', lambda school: asked.append(school) or tmp_path / 'store')
    p = U.load_school('newu')['k1']
    assert asked == ['newu']
    assert p['all_urls'] == set() and p['untried'] == [] and p['group'] == [] and p['catalog_present'] is False and p['quarantined'] is False
