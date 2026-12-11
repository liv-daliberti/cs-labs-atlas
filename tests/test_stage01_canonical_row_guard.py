import json

import pytest

import listing_rows as R


def setup_rosters(tmp_path, monkeypatch):
    old = [dict(dept='CS',year=2026,half='H1',capture_url='https://u.edu/ada',name_listed='Ada Able',name='Ada Able'),
           dict(dept='CS',year=2026,half='H1',capture_url='https://u.edu/bob',name_listed='Bob Baker',name='Bob Baker')]
    path = tmp_path/'rows.json'
    path.write_text(json.dumps(old))
    coverage = tmp_path/'coverage.json'
    coverage.write_text('{"CS":{"2026":{"Faculty H1":"ok"}}}')
    monkeypatch.setattr(R.P,'data',lambda name,*a,**kw: tmp_path/name)
    monkeypatch.setattr(R.S,'get',lambda key: dict(departments=[dict(code='CS',listings=[])]))
    monkeypatch.setattr(R.S,'listing_slots',lambda key: [])
    monkeypatch.setattr(R,'live_listing_rows',lambda *a,**kw: ([old[0]],{},[]))
    monkeypatch.setattr(R,'profile_evidence_rows',lambda *a: ([],[],{}))
    monkeypatch.setattr(R,'dated_evidence',lambda *a: ([],[],{}))
    for name in ['catalog_listing_coverage','washu_catalog_listing_coverage','ucla_catalog_listing_coverage',
                 'catalog_person_rows','washu_bulletin_person_rows','ucla_catalog_person_rows','vt_paired_directory_rows']:
        monkeypatch.setattr(R,name,lambda *a: [])
    return old,path,coverage


def test_incomplete_rebuild_leaves_both_canonical_files_untouched(tmp_path, monkeypatch):
    _,path,coverage=setup_rosters(tmp_path,monkeypatch)
    before=(path.read_bytes(),coverage.read_bytes())
    with pytest.raises(ValueError,match='discard 1 retained source identities'):
        R.main('fixture')
    assert (path.read_bytes(),coverage.read_bytes())==before


def test_incomplete_replay_remains_available_for_review_without_changing_canonical_data(tmp_path, monkeypatch):
    old,path,coverage=setup_rosters(tmp_path,monkeypatch)
    before=(path.read_bytes(),coverage.read_bytes())
    trial=tmp_path/'review'
    R.main('fixture',out_dir=trial)
    assert json.loads((trial/'rows.json').read_text())==old[:1]
    assert (path.read_bytes(),coverage.read_bytes())==before


def test_retained_identity_can_receive_corrected_quote_metadata(tmp_path, monkeypatch):
    old,_,_=setup_rosters(tmp_path,monkeypatch)
    R.check_retained_source_identities('fixture',[dict(row,quote='corrected literal excerpt') for row in old])
