"""Reviewed listing quotes may be recorded in their public form (contact details replaced) instead of the literal quote."""
from listing_rows import public_quote, quote_matches

LITERAL = 'Ada Kim Associate Professor Visual Computing Lab (02) 880-1234 ada.kim@example.ac.kr Bo Lee Professor Systems Lab'


def test_public_quote_removes_contacts():
    q = public_quote(LITERAL)
    assert '880-1234' not in q and '@' not in q
    assert q == 'Ada Kim Associate Professor Visual Computing Lab [phone removed] [email removed] Bo Lee Professor Systems Lab'


def test_dashed_korean_number_removed():
    assert '880-1234' not in public_quote('Office 02-880-1234 Room 301')


def test_quote_matches_literal_or_public_only():
    assert quote_matches(LITERAL, LITERAL)
    assert quote_matches(public_quote(LITERAL), LITERAL)
    assert not quote_matches('Ada Kim Associate Professor Visual Computing Lab', LITERAL)   # a trimmed quote is not the entry's quote
    assert not quote_matches(LITERAL, None)
