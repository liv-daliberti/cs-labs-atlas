from listing_formats import parse


def group(label, members):
    return f'<li class="funktion-ueberschrift"><label>{label}</label><ul>{members}</ul></li>'


def person(identifier, name, title=''):
    return (f'<li><span><a href="/adressbuch/adressbuch/person/{identifier}">{name}</a></span>'
            f' {title} (<a href="/adressbuch/adressbuch/orgeinheit/1">E362-01</a>)</li>')


def test_tiss_binds_each_printed_role_and_preserves_profile_identities():
    html = group('Professors', person(1, 'Same Name')
                 + person(2, 'Same Name', 'Associate Prof.\n                PhD')
                 + person(3, 'Same Name', 'Univ.Prof. Dr.techn.'))
    fmt, rows = parse(html, 'tuwien_tiss_phonebook')
    assert fmt == 'tuwien_tiss_phonebook'
    assert [r['profile'] for r in rows] == [
        '/adressbuch/adressbuch/person/2', '/adressbuch/adressbuch/person/3']
    assert [r['titles'] for r in rows] == [['Associate Prof. PhD'], ['Univ.Prof. Dr.techn.']]
    assert all(r['quote_parts'] == [r['name_listed'], r['titles'][0]] for r in rows)


def test_tiss_deduplicates_head_profile_and_rejects_retired_and_nonfaculty_roles():
    head = person(1, 'Head Example', 'Univ.Prof. Dr.sc.')
    html = (group('Head', head) + group('Division Management', head)
            + group('Scientific Staff', person(2, 'Assistant Example', 'Assistant Prof. Dr.')
                    + person(3, 'Scientist Example', 'Senior Scientist PhD')
                    + person(4, 'Student Example', 'Univ.Ass. MSc'))
            + group('Assigned', person(5, 'Retired Example', 'Ao.Univ.-Prof.i.R. Dr.')
                    + person(6, 'Private Example', 'Privatdoz. Dr.')
                    + person(7, 'Dozent Example', 'Univ.Doz. Dr.'))
            + group('Student Staff', person(8, 'Unrelated Example', 'Professor')))
    _, rows = parse(html, 'tuwien_tiss_phonebook')
    assert [r['name_listed'] for r in rows] == [
        'Head Example', 'Assistant Example', 'Private Example', 'Dozent Example']
