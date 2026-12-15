"""A dated faculty assertion is one observation, never employment endpoints."""
import datetime
import re


MONTHS = {part.lower(): i for i, name in enumerate((
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'), 1)
    for part in (name, name[:3])}
MONTHS['sept'] = 9
LOCAL_ROLE_KINDS = frozenset(('explicit_role_start', 'explicit_role_end',
                              'explicit_research_supervision_record',
                              'explicit_research_project_record',
                              'explicit_research_group_founding_record'))


def _valid_ordinal(day, suffix):
    if suffix is None:
        return True
    day = int(day)
    expected = 'th' if 11 <= day % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th')
    return suffix.lower() == expected


def _literal_date(text, *, role_endpoint=False):
    if re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?', text):
        return text
    numeric_month = re.fullmatch(r'(0[1-9]|1[0-2])/(\d{4})', text)
    if numeric_month:
        return f'{numeric_month[2]}-{numeric_month[1]}'
    if role_endpoint:
        chinese_year = re.fullmatch(r'(\d{4})年', text)
        if chinese_year:
            return chinese_year[1]
        month_of = re.fullmatch(r'([A-Za-z]+) of (\d{4})', text)
        if month_of and month_of[1].lower() in MONTHS:
            return f'{month_of[2]}-{MONTHS[month_of[1].lower()]:02d}'
        numeric_month = re.fullmatch(r'(\d{4})(?:\.(\d{1,2})|年(\d{1,2})月)', text)
        if numeric_month:
            return f'{numeric_month[1]}-{int(numeric_month[2] or numeric_month[3]):02d}'
    month_first = re.fullmatch(r'([A-Za-z]+)\.?\s+(?:(\d{1,2})((?i:st|nd|rd|th))?,?\s+)?(\d{4})', text)
    day_first = re.fullmatch(r'(\d{1,2})((?i:st|nd|rd|th))?\s+([A-Za-z]+)\.?\s+(\d{4})', text)
    if month_first and month_first[1].lower() in MONTHS:
        if month_first[2] and not _valid_ordinal(month_first[2], month_first[3]):
            return None
        result = f'{month_first[4]}-{MONTHS[month_first[1].lower()]:02d}'
        return result + (f'-{int(month_first[2]):02d}' if month_first[2] else '')
    if day_first and day_first[3].lower() in MONTHS and _valid_ordinal(day_first[1], day_first[2]):
        return f'{day_first[4]}-{MONTHS[day_first[3].lower()]:02d}-{int(day_first[1]):02d}'
    return None


def validate(entry, *, original_texts=None):
    """Check a reviewed source or local role-date witness without an interval.

    The ordinary hand reader separately verifies the entire role quote against
    original bytes. Publication/snapshot dates can be elsewhere in that same
    hash-verified document; start/end and research-supervision witnesses stay
    in this person's own role quote. A dated supervision record observes that
    research responsibility, never the start or end of employment.
    Source authors still judge whether that dated source asserts this role.
    """
    proof = entry.get('dated_role_observation')
    if proof is None:
        return None

    def fail(reason):
        raise SystemExit(f"{entry.get('name', 'faculty')}: dated role observation {reason}")

    if (not isinstance(proof, dict) or set(proof) - {
            'date', 'date_quote', 'kind', 'precision', 'date_evidence_quote', 'date_evidence_page'}
            or entry.get('historical_appointment')
            or entry.get('dated_listing') or entry.get('dated_roster')
            or any(k in proof for k in ('start', 'end', 'start_quote', 'end_quote'))):
        fail('needs one observation, not employment bounds or another date mode')
    if proof.get('kind') not in {'publication', 'institutional_snapshot'} | LOCAL_ROLE_KINDS:
        fail('needs an explicit reviewed source-date kind')
    if (proof.get('kind') == 'explicit_research_group_founding_record'
            and (entry.get('research_group_leadership') or {}).get('format')
                != 'named_owned_group_founding_with_archived_academic_role_v1'):
        fail('group-founding date needs its distinct named academic research responsibility proof')
    if proof.get('kind') == 'explicit_research_project_record':
        from duke_named_grant_pi_point import FORMAT as DUKE_GRANT
        if (entry.get('academic_research_responsibility') or {}).get('format') != DUKE_GRANT:
            fail('project-record date needs its distinct named qualified research grant proof')
    point, literal = proof.get('date'), proof.get('date_quote')
    if (not isinstance(point, str) or not re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?', point)
            or not isinstance(literal, str) or not literal.strip()
            or _literal_date(literal, role_endpoint=proof['kind'] in {
                'explicit_role_start', 'explicit_role_end'}) != point):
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
    separate = proof.get('date_evidence_quote')
    page = proof.get('date_evidence_page')
    if separate is not None:
        if proof['kind'] in LOCAL_ROLE_KINDS:
            witness = 'an employment-start witness' if proof['kind'] == 'explicit_role_start' else 'a local role-date witness'
            fail(witness + ' must stay in this person\'s own role quote')
        if not isinstance(separate, str) or not separate.strip() or not original_texts:
            fail('a separate date witness needs the verified same-source original')
        if page is not None and (type(page) is not int or page < 1):
            fail('date page must be a positive physical page number')
        quote = ' '.join(separate.split())
        texts = original_texts
        if page is not None:
            texts = [text.split('\f')[page - 1] for text in texts if len(text.split('\f')) >= page]
        if not any(quote in ' '.join(text.split()) for text in texts):
            fail('separate date witness is absent from that original source/page')
    elif page is not None:
        fail('a date page needs its literal date witness')
    literal = ' '.join(literal.split())
    # A real raised PDF footnote is separated by the hand reader's explicitly
    # selected glyph mode; an ordinary fifth year digit is never accepted.
    right = r'(?!\w)'
    left = r'(?<!\d)'
    if (proof['kind'] in {'explicit_role_start', 'explicit_role_end'}
            and re.fullmatch(r'\d{4}年', literal)):
        # Keep the complete Chinese year token. Neither a fifth year digit nor
        # a following numeric/Chinese-number month may be clipped to a year.
        right = r'(?!\s*(?:\d|[一二三四五六七八九十〇零年月日]|[正腊臘冬]\s*月))'
    elif re.fullmatch(r'\d{4}\.\d{1,2}', literal):
        # A dotted month must not be clipped from a longer numeric date.
        left, right = r'(?<![\w.])', r'(?![\w.]|\s*\.\s*\d)'
    elif (proof['kind'] in {'explicit_role_start', 'explicit_role_end'}
          and re.fullmatch(r'[A-Za-z]+ of \d{4}', literal)):
        left, right = r'(?<!\w)', r'(?!\w|\s*\.\s*\d)'
    if re.match(r'[A-Za-z]', literal) and ' of ' not in literal:
        months = '|'.join(re.escape(m) for m in MONTHS)
        right = r'(?:' + right + r'|(?=(?i:' + months + r')\.?\s+\d{1,2},\s+\d{4}(?!\d)))'
    if re.fullmatch(r'(?:0[1-9]|1[0-2])/\d{4}', literal):
        left, right = r'(?<![\d/])', r'(?![\w/]|\s*\.\s*\d)'
        role = entry.get('role') or ''
        if (proof['kind'] in {'explicit_role_start', 'explicit_role_end'}
                and re.fullmatch(r'(?:(?:Visiting|Adjunct|Research|Clinical|Honorary|Emeritus|Tenured|Assistant|Associate|Full)\s+)*Professor', role, re.I)):
            # Some own HTML timeline cards join their date and title text nodes.
            # Only the same explicitly recorded literal professor title may
            # follow the date without whitespace; arbitrary suffixes fail.
            right = r'(?:' + right + r'|(?=' + re.escape(role) + r'(?!\w)))'
    if not re.search(left + re.escape(literal) + right, quote):
        fail('date witness is absent from the original role quote')
    return dict(proof)
