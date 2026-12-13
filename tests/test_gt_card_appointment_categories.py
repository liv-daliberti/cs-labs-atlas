"""Printed appointment categories remain meaningful when a card title is shortened."""
import listing_formats as F
import listing_rows as R


def test_gt_shortened_primary_title_keeps_source_adjunct_category():
    page = '''<div class="row profile-card__content variant-directory">
    <h4 class="card-block__title"><a href="/people/vassilis-zikas">Vassilis Zikas</a></h4>
    <h6 class="card-block__subtitle mb-2 text-muted">JPMorgan Chase Associate Professor in SCP,…</h6>
    <p class="card-block__text"><a href="/person/classification/adjunct-faculty">Adjunct Faculty</a>,
    <a href="/person/classification/faculty">Faculty</a></p></div>'''
    row = F.gt_card(page)[0]
    assert row['titles'] == ['JPMorgan Chase Associate Professor in SCP,…', 'Adjunct Faculty']
    assert R.listing_rank(row['titles'], [], 'main') == 'adjunct'


def test_gt_program_membership_does_not_supply_an_appointment_title():
    page = '''<div class="row profile-card__content variant-directory">
    <h4 class="card-block__title">Example Person</h4>
    <h6 class="card-block__subtitle">Associate Professor</h6>
    <p class="card-block__text"><a href="/person/classification/faculty">Faculty</a>,
    <a href="/person/classification/ml-phd-program-faculty">ML PhD Program Faculty</a></p></div>'''
    assert F.gt_card(page)[0]['titles'] == ['Associate Professor']
