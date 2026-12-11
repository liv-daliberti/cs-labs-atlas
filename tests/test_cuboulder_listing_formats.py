"""CU Boulder Computer Science listing formats. Fixtures are rows cut from real stored Wayback captures of www.colorado.edu/cs (20160613 /cs/our-people,
20170519 and 20200621 /cs/faculty, 20210516 and 20240804 /cs/faculty-staff-directory, 20260713 /cs/jsonapi/node/ucb_person, and the 20250323 catalog.colorado.edu undergraduate CS page); photo, contact and e-mail cells are stripped."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

FACULTY_2017 = '<h2 class="people-list-group-title people-list-table-group-title">Faculty</h2><table class="people-list-table sticky-enabled">\n <thead><tr><th><span class="element-invisible">Photo</span></th><th>Name</th><th>Contact Information</th> </tr></thead>\n<tbody><tr class="odd"><td class="person-table-photo"></td><td class="person-table-name"><a name="ken++anderson" id="ken++anderson"></a>\n<strong><a href="/cs/ken-anderson">Ken  Anderson</a></strong>\n<div class="person-job-titles">\n  Professor</div>\n<div class="person-departments">\n  </div>\n</td><td class="person-table-contact"></td> </tr><tr class="even"><td class="person-table-photo"></td><td class="person-table-name"><a name="john+bennett" id="john+bennett"></a>\n<strong><a href="/cs/john-bennett">John Bennett</a></strong>\n<div class="person-job-titles">\n  Professor</div>\n<div class="person-departments">\n  </div>\n</td><td class="person-table-contact"></td> </tr><tr class="odd"><td class="person-table-photo"></td><td class="person-table-name"><a name="john+black" id="john+black"></a>\n<strong><a href="/cs/john-black">John Black</a></strong>\n<div class="person-job-titles">\n  Associate Professor</div>\n<div class="person-departments">\n  </div>\n</td><td class="person-table-contact"></td> </tr></tbody></table>'

FACULTY_2020 = '<h2 class="people-list-group-title people-list-table-group-title">Faculty</h2><div class="people-list-wrapper-table"><table class="people-list-table sticky-enabled">\n <thead><tr><th><span class="element-invisible">Photo</span></th><th>Name</th><th>Contact Information</th> </tr></thead>\n<tbody><tr class="odd"><td class="person-table-photo">\n  <a href="/cs/mirela-alistar"></a></td><td class="person-table-name"><a name="mirela++alistar" id="mirela++alistar"></a>\n<strong><a href="/cs/mirela-alistar">Mirela  Alistar</a></strong>\n<div class="person-job-titles">\n  Assistant Professor</div>\n<div class="person-departments">\n  </div>\n</td><td class="person-table-contact"></td> </tr><tr class="even"><td class="person-table-photo">\n  <a href="/cs/ken-anderson"></a></td><td class="person-table-name"><a name="ken++anderson" id="ken++anderson"></a>\n<strong><a href="/cs/ken-anderson">Ken  Anderson</a></strong>\n<div class="person-job-titles">\n  Department Chair &bull; Professor</div>\n<div class="person-departments">\n  ECOT 726</div>\n</td><td class="person-table-contact"></td> </tr><tr class="odd"><td class="person-table-photo"></td><td class="person-table-name"><a name="asa+ashraf" id="asa+ashraf"></a>\n<strong><a href="/cs/asa-ashraf">Asa Ashraf</a></strong>\n<div class="person-job-titles">\n  Instructor</div>\n<div class="person-departments">\n  ECOT 538</div>\n</td><td class="person-table-contact"></td> </tr></tbody></table>'

DIRECTORY_2021 = '<h2 class="people-list-group-title people-list-table-group-title">Faculty</h2><div class="people-list-wrapper-table"><table class="people-list-table sticky-enabled">\n <thead><tr><th><span class="element-invisible">Photo</span></th><th>Name</th><th>Contact Information</th> </tr></thead>\n<tbody><tr class="odd"><td class="person-table-photo">\n  <a href="/cs/hunter-albright"></a></td><td class="person-table-name"><a name="hunter+albright" id="hunter+albright"></a>\n<strong><a href="/cs/hunter-albright">Hunter Albright</a></strong>\n<div class="person-job-titles">\n  Lecturer - Executive Director, University of Colorado Blockchain Alliance</div>\n<div class="person-departments">\n  </div>\n</td><td class="person-table-contact"></td> </tr><tr class="even"><td class="person-table-photo">\n  <a href="/cs/mirela-alistar"></a></td><td class="person-table-name"><a name="mirela++alistar" id="mirela++alistar"></a>\n<strong><a href="/cs/mirela-alistar">Mirela  Alistar</a></strong>\n<div class="person-job-titles">\n  Assistant Professor</div>\n<div class="person-departments">\n  </div>\n</td><td class="person-table-contact"></td> </tr><tr class="odd"><td class="person-table-photo">\n  <a href="/cs/ken-anderson"></a></td><td class="person-table-name"><a name="ken++anderson" id="ken++anderson"></a>\n<strong><a href="/cs/ken-anderson">Ken  Anderson</a></strong>\n<div class="person-job-titles">\n  Department Chair &bull; Professor</div>\n<div class="person-departments">\n  ECOT 726</div>\n</td><td class="person-table-contact"></td> </tr></tbody></table>'

DIRECTORY_2024 = '<h2 class="people-list-group-title people-list-table-group-title">Faculty</h2><div class="people-list-wrapper-table"><table class="people-list-table sticky-enabled">\n <thead><tr><th><span class="element-invisible">Photo</span></th><th>Name</th><th>Contact Information</th> </tr></thead>\n<tbody><tr class="odd"><td class="person-table-photo">\n  <a href="/cs/daniel-acuna"></a></td><td class="person-table-name"><a name="daniel++acu%C3%B1a" id="daniel++acu%C3%B1a"></a>\n<strong><a href="/cs/daniel-acuna">Daniel  Acuña</a></strong>\n<div class="person-job-titles">\n  Associate Professor &bull; On Leave (AY 24-25)</div>\n<div class="person-departments">\n  ECOT 826</div>\n</td><td class="person-table-contact"></td> </tr><tr class="even"><td class="person-table-photo"></td><td class="person-table-name"><a name="fruzsina+agocs" id="fruzsina+agocs"></a>\n<strong><a href="/cs/fruzsina-agocs">Fruzsina Agocs</a></strong>\n<div class="person-job-titles">\n  Assistant Professor &bull; Starting Fall 2024</div>\n<div class="person-departments">\n  </div>\n</td><td class="person-table-contact"></td> </tr><tr class="odd"><td class="person-table-photo">\n  <a href="/cs/mirela-alistar"></a></td><td class="person-table-name"><a name="mirela++alistar" id="mirela++alistar"></a>\n<strong><a href="/cs/mirela-alistar">Mirela  Alistar</a></strong>\n<div class="person-job-titles">\n  Assistant Professor</div>\n<div class="person-departments">\n  ATLAS Institute</div>\n</td><td class="person-table-contact"></td> </tr></tbody></table>'

OUR_PEOPLE_2016 = '<table><tbody><tr class="odd">\n                  <td class="views-field views-field-name" >\n            <a href="/cs/users/atkinsol"><div class="field field-name-field-first-name field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">Bobbie</div></div></div> <div class="field field-name-field-last-name field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">Atkinson</div></div></div>\n<div class="field field-name-field-job-title field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">Grant Administrator</div></div></div></a>          </td>\n                  <td class="views-field views-field-field-office-address" >\n            ECOT 723          </td>\n                  \n              </tr><tr class="even">\n                  <td class="views-field views-field-name" >\n            <a href="/cs/users/jbk"><div class="field field-name-field-first-name field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">John</div></div></div> <div class="field field-name-field-last-name field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">Bennett</div></div></div>\n<div class="field field-name-field-job-title field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">Professor </div></div></div></a>          </td>\n                  <td class="views-field views-field-field-office-address" >\n                      </td>\n                  \n              </tr><tr class="odd">\n                  <td class="views-field views-field-name" >\n            <a href="/cs/users/jrblack"><div class="field field-name-field-first-name field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">John</div></div></div> <div class="field field-name-field-last-name field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">Black</div></div></div>\n<div class="field field-name-field-job-title field-type-text field-label-hidden"><div class="field-items"><div class="field-item even">Associate Professor</div></div></div></a>          </td>\n                  <td class="views-field views-field-field-office-address" >\n            ECOT 627          </td>\n                  \n              </tr></tbody></table>'

JSONAPI_2026 = '{"data": [{"type": "node--ucb_person", "attributes": {"title": "Daniel Acuña", "field_ucb_person_first_name": "Daniel ", "field_ucb_person_last_name": "Acuña", "field_ucb_person_title": ["Associate Professor"], "path": {"alias": "/daniel-acuna", "pid": 426, "langcode": "und"}}, "relationships": {"field_ucb_person_job_type": {"data": [{"type": "taxonomy_term--ucb_person_job_type", "meta": {"drupal_internal__target_id": 2}}]}}}, {"type": "node--ucb_person", "attributes": {"title": "Daniel Adams", "field_ucb_person_first_name": "Daniel", "field_ucb_person_last_name": "Adams", "field_ucb_person_title": ["Graduate Program Specialist"], "path": {"alias": "/daniel-adams", "pid": 1421, "langcode": "en"}}, "relationships": {"field_ucb_person_job_type": {"data": [{"type": "taxonomy_term--ucb_person_job_type", "meta": {"drupal_internal__target_id": 351}}]}}}, {"type": "node--ucb_person", "attributes": {"title": "Fruzsina Agocs", "field_ucb_person_first_name": "Fruzsina", "field_ucb_person_last_name": "Agocs", "field_ucb_person_title": ["Assistant Professor"], "path": {"alias": "/fruzsina-agocs", "pid": 468, "langcode": "und"}}, "relationships": {"field_ucb_person_job_type": {"data": [{"type": "taxonomy_term--ucb_person_job_type", "meta": {"drupal_internal__target_id": 2}}]}}}], "links": {"next": {"href": ".../jsonapi/node/ucb_person?...&page%5Boffset%5D=50&page%5Blimit%5D=50"}}}'

CATALOG_2024_25 = '<div class="sc_faculty clearfix">\n<p class="keeptogether"><a href="https://experts.colorado.edu/display/fisid_153237">Ahmed, Nisar R. </a> <br/>Associate Professor; PhD, Cornell University</p><p class="keeptogether"><a href="https://experts.colorado.edu/display/fisid_164177">Alistar, Mirela </a> <br/>Assistant Professor; PhD, Technical University of Denmark</p><p class="keeptogether"><a href="https://experts.colorado.edu/display/fisid_113566">Anderson, Kenneth M. </a> <br/>Chair, Professor; PhD, University of California, Irvine</p></div>'


def _names(rows):
    return [r['name_listed'] for r in rows]


def test_our_people_2016_views_table():
    rows = F.cuboulder_cs_people_table(OUR_PEOPLE_2016)
    assert len(rows) == 3
    assert rows[0]['name_listed'] == 'Bobbie Atkinson' and rows[0]['titles'] == ['Grant Administrator']
    assert rows[0]['profile'] == '/cs/users/atkinsol'
    assert '@' not in str(rows) and 'ECOT' not in str(rows)
    assert not F.is_paged(OUR_PEOPLE_2016)


def test_faculty_tables_2017_2020_keep_group_and_split_bullets():
    for html in (FACULTY_2017, FACULTY_2020):
        rows = F.cuboulder_cs_people_table(html)
        assert len(rows) == 3 and all(r['division'] == 'Faculty' for r in rows)
        assert all(r['profile'].startswith('/cs/') for r in rows)
        assert '@' not in str(rows)
        assert not F.is_paged(html)


def test_directory_tables_2021_2024_same_markup():
    for html in (DIRECTORY_2021, DIRECTORY_2024):
        rows = F.cuboulder_cs_people_table(html)
        assert len(rows) == 3 and rows[0]['division'] == 'Faculty'
        assert all(r['titles'] for r in rows)
        assert not F.is_paged(html)
    assert F.cuboulder_cs_people_table('<p>Faculty news</p>') == []


def test_jsonapi_2026_pages_read_names_titles_and_groups():
    import json
    rows = F.cuboulder_cs_jsonapi(JSONAPI_2026)
    assert [r['name_listed'] for r in rows] == [n for n in ('Daniel Acuña', 'Daniel Adams', 'Fruzsina Agocs')]
    assert rows[0]['titles'] == ['Associate Professor'] and rows[0]['division'] == 'Faculty'
    assert rows[1]['division'] == 'Staff' and rows[0]['profile'] == '/daniel-acuna'
    assert '@' not in str(rows) and json.loads(JSONAPI_2026)
    assert F.cuboulder_cs_jsonapi('<html>not json</html>') == []


def test_catalog_faculty_list_is_given_first_with_titles_before_degree():
    rows = F.cuboulder_catalog_faculty(CATALOG_2024_25)
    assert len(rows) == 3 and rows[0]['name_listed'] == 'Nisar R. Ahmed' and rows[0]['quote_name'] == 'Ahmed, Nisar R.'
    assert rows[0]['titles'] == ['Associate Professor'] and 'PhD' not in str(rows)
    assert rows[0]['profile'].startswith('https://experts.colorado.edu/display/')
    assert not F.is_paged(CATALOG_2024_25)
