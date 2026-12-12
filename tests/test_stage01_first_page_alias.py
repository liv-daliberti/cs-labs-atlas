import listing_rows as R


def test_one_based_first_page_is_the_unqueried_page_but_keeps_other_filters():
    root = 'https://u.edu/faculty/'
    assert R.roster_page_url(root) == R.roster_page_url(root + '?pg=1')
    assert R.roster_page_url(root + '?area=AI') == R.roster_page_url(root + '?pg=1&area=AI')
    assert R.roster_page_url(root) != R.roster_page_url(root + '?pg=2')
    assert R.roster_page_url(root) != R.roster_page_url(root + '?page=1')


def test_saved_first_and_last_pages_can_prove_their_complete_numeric_traversal():
    root = 'https://u.edu/faculty/'
    slot = dict(slot='Faculty', url=root)
    cfg = dict(departments=[dict(code='CS', listings=[slot])])
    first = '<ul class="pagination"><a href="?pg=2">2</a><a href="?pg=3">3</a></ul>'
    second = '<ul class="pagination"><a href="?pg=1">1</a><a href="?pg=3">3</a></ul>'
    third = '<ul class="pagination"><a href="?pg=1">1</a><a href="?pg=2">2</a></ul>'
    proofs = [R.archived_page_proof(source, root + suffix, [slot], '20261201120000')
              for source, suffix in [(first, ''), (second, '?pg=2'), (third, '?pg=3')]]
    cov = {'CS': {2026: {'Faculty H2': R.PAGED_PARTIAL}}}
    R.reconcile_archived_pagers(cfg, cov, {('CS', 'Faculty', 2026, 'H2'): proofs})
    assert cov['CS'][2026]['Faculty H2'] == 'ok'
    cov['CS'][2026]['Faculty H2'] = R.PAGED_PARTIAL
    R.reconcile_archived_pagers(cfg, cov, {('CS', 'Faculty', 2026, 'H2'): proofs[:2]})
    assert cov['CS'][2026]['Faculty H2'] == R.PAGED_PARTIAL
