"""A dated faculty assertion is one observation, never employment endpoints."""
import datetime
import re


MONTHS = {part.lower(): i for i, name in enumerate((
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'), 1)
    for part in (name, name[:3])}
MONTHS['sept'] = 9


def _literal_date(text):
    if re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?', text):
        return text
    month_first = re.fullmatch(r'([A-Za-z]+)\.?\s+(?:(\d{1,2}),?\s+)?(\d{4})', text)
    day_first = re.fullmatch(r'(\d{1,2})\s+([A-Za-z]+)\.?\s+(\d{4})', text)
    if month_first and month_first[1].lower() in MONTHS:
        result = f'{month_first[3]}-{MONTHS[month_first[1].lower()]:02d}'
        return result + (f'-{int(month_first[2]):02d}' if month_first[2] else '')
    if day_first and day_first[2].lower() in MONTHS:
        return f'{day_first[3]}-{MONTHS[day_first[2].lower()]:02d}-{int(day_first[1]):02d}'
    return None


def validate(entry):
    """Check a reviewed publication/snapshot/start witness without an interval.

    The ordinary hand reader separately verifies the entire role quote against
    original bytes. Its date witness must occur literally in that same quote.
    Source authors still judge whether that dated source asserts this role.
    """
    proof = entry.get('dated_role_observation')
    if proof is None:
        return None

    def fail(reason):
        raise SystemExit(f"{entry.get('name', 'faculty')}: dated role observation {reason}")

    if (not isinstance(proof, dict) or set(proof) - {'date', 'date_quote', 'kind', 'precision'}
            or entry.get('historical_appointment')
            or entry.get('dated_listing') or entry.get('dated_roster')
            or any(k in proof for k in ('start', 'end', 'start_quote', 'end_quote'))):
        fail('needs one observation, not employment bounds or another date mode')
    if proof.get('kind') not in ('publication', 'institutional_snapshot', 'explicit_role_start'):
        fail('needs an explicit reviewed source-date kind')
    point, literal = proof.get('date'), proof.get('date_quote')
    if (not isinstance(point, str) or not re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?', point)
            or not isinstance(literal, str) or not literal.strip() or _literal_date(literal) != point):
        fail('needs the literal date at its stated precision')
    if proof.get('precision', {4: 'year', 7: 'month', 10: 'day'}[len(point)]) != {4: 'year', 7: 'month', 10: 'day'}[len(point)]:
        fail('precision does not match the literal source date')
    try:
        datetime.date.fromisoformat(point + {4: '-01-01', 7: '-01', 10: ''}[len(point)])
    except ValueError:
        fail('has an invalid calendar date')
    observed = re.sub(r'\D', '', entry.get('observed') or '')
    digits = point.replace('-', '')
    if not 2016 <= int(point[:4]) <= 2026 or len(observed) < len(digits) or digits > observed[:len(digits)]:
        fail('must be in the study window and no later than the source observation')
    if entry.get('source_role_observation_point', point) != point:
        fail('conflicts with its recorded role point')
    quote = ' '.join((entry.get('quote') or '').split())
    literal = ' '.join(literal.split())
    # A real raised PDF footnote is separated by the hand reader's explicitly
    # selected glyph mode; an ordinary fifth year digit is never accepted.
    right = r'(?!\w)'
    if re.match(r'[A-Za-z]', literal):
        months = '|'.join(re.escape(m) for m in MONTHS)
        right = r'(?:' + right + r'|(?=(?i:' + months + r')\.?\s+\d{1,2},\s+\d{4}(?!\d)))'
    if not re.search(r'(?<!\d)' + re.escape(literal) + right, quote):
        fail('date witness is absent from the original role quote')
    return dict(proof)
