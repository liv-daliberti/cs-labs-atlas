import pytest

import listing_rows as R


ROOT = 'https://u.edu/faculty'
ALPHABET = tuple('abcdefghijklmnopqrstuvwxyz')
INDEX = '<ul class="pager"><li><a href="?page=1">2</a></li></ul>' + ''.join(
    f'<a href="/faculty/{letter}">{letter.upper()}</a>' for letter in ALPHABET)


def reconciled(*, letters=ALPHABET, numeric=False, wrong_half=False, html=INDEX):
    slot = dict(slot='Faculty', url=ROOT)
    cfg = dict(departments=[dict(code='CS', listings=[slot])])
    proof = R.archived_page_proof(html, ROOT, [slot], '20261201120000')
    own = [proof]
    others = []
    for letter in letters:
        page = R.archived_page_proof('', ROOT + '/' + letter, [slot], '20261201120000')
        (others if wrong_half and letter == 'b' else own).append(page)
    if numeric:
        own.append(R.archived_page_proof('<ul class="pager"><a href="/faculty">1</a></ul>', ROOT + '?page=1', [slot], '20261201120000'))
    cov = {'CS': {2026: {'Faculty H2': R.PAGED_PARTIAL}}}
    proofs = {('CS', 'Faculty', 2026, 'H2'): own}
    if others:
        proofs[('CS', 'Faculty', 2026, 'H1')] = others
        cov['CS'][2026]['Faculty H1'] = 'ok'
    R.reconcile_archived_pagers(cfg, cov, proofs)
    return cov['CS'][2026]['Faculty H2']


def test_every_saved_letter_can_prove_the_complete_alternative_traversal():
    assert reconciled() == 'ok'


@pytest.mark.parametrize('options', [dict(letters=('a',)), dict(wrong_half=True)])
def test_missing_or_other_half_letters_cannot_complete_the_directory(options):
    assert reconciled(**options) == R.PAGED_PARTIAL


def test_complete_numeric_traversal_does_not_require_the_letter_alternative():
    assert reconciled(letters=(), numeric=True) == 'ok'


def test_incidental_letter_links_do_not_prove_a_complete_alphabet_traversal():
    html = '<ul class="pager"><a href="?page=1">2</a></ul><a href="/faculty/a">A</a><a href="/faculty/b">B</a>'
    assert reconciled(letters=('a', 'b'), html=html) == R.PAGED_PARTIAL


@pytest.mark.parametrize('href', ['https://u.edu:99999/faculty/b', 'https://[broken/faculty/b'])
def test_malformed_unrelated_links_cannot_abort_a_valid_saved_traversal(href):
    assert reconciled(html=INDEX + f'<a href="{href}">Unrelated</a>') == 'ok'


@pytest.mark.parametrize('url', ['https://other.edu/faculty/b', '/other-unit/b', '/faculty/b?area=AI', '/faculty/bio'])
def test_foreign_unit_filtered_or_profile_links_cannot_replace_a_letter(url):
    html = INDEX.replace('href="/faculty/b"', 'href="' + url + '"')
    # A foreign link cannot supply B; the remaining linked A still needs a saved page.
    assert reconciled(letters=(), html=html) == R.PAGED_PARTIAL
