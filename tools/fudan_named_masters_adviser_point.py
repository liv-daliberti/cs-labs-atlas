"""One official current master's-adviser role, retaining the research qualifier."""
import copy

from research_group_leadership import INTERVAL_FIELDS

FORMAT = 'fudan_official_named_masters_adviser_current_point_v1'
KIND = 'advises_research_theses'
NAME = 'Qingyuan Gong'
SOURCE_NAME = '宫庆媛 (Gong, Qingyuan)'
ROLE = '青年副研究员'
ADVISER = '硕士生导师'
UNIT_NAME = '智能复杂体系基础理论与关键技术实验室'
QUOTE = '宫庆媛 青年副研究员 硕士生导师'
SOURCE = dict(url='https://iics.fudan.edu.cn/e9/c1/c33358a453057/page.htm',
              sha256='16aa9b7b54152c4cafbf7fb350a8a2c45e871d2cdd9fbd19fb0ffb377b4d86ce',
              observed='2026-12-11T17:21:20')
POINT = dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')
ROLE_START_CONTEXT = '2022年起在复旦大学智能复杂体系基础理论与关键技术实验室担任青年副研究员。'


def validate(key, entry, connection, proof):
    """Read this named academic degree-adviser role, without named-student claims.

    The literal master's-adviser appointment establishes this responsibility;
    it does not assert a doctoral title, a particular student/thesis, a group,
    or that advising began at the separate 2022 research-role start.
    """
    from academic_research_responsibility import original, soup, flat

    def fail(reason):
        raise SystemExit('Fudan named current masters adviser: ' + reason)

    fields = {'format', 'source_name', 'qualified_role', 'advising_role', 'unit_name',
              'point', 'research_role_start_context'}
    allowed = {'name', 'unit', 'url', 'sha256', 'observed', 'quote', 'role', 'ladder',
               'appointment_rank', 'source_role_observation_point',
               'academic_research_responsibility', 'pi', 'kind', 'stage2_review',
               'reviewed_by', 'reviewed_on', 'why', 'lab_units'}
    if (key != 'fudan' or not isinstance(proof, dict) or set(proof) != fields
            or proof['format'] != FORMAT or proof['source_name'] != SOURCE_NAME
            or proof['qualified_role'] != ROLE or proof['advising_role'] != ADVISER
            or proof['unit_name'] != UNIT_NAME or proof['point'] != POINT
            or proof['research_role_start_context'] != ROLE_START_CONTEXT
            or set(entry) - allowed or entry.get('name') != NAME or entry.get('unit') != 'IICS'
            or entry.get('role') != ROLE or entry.get('quote') != QUOTE
            or entry.get('ladder') is not False or entry.get('appointment_rank') != 'research'
            or entry.get('source_role_observation_point') != '2026'
            or entry.get('lab_units') not in (None, [])
            or any(k in entry for k in INTERVAL_FIELDS)
            or {k: entry.get(k) for k in SOURCE} != SOURCE):
        fail('needs this exact named qualified source and one observed2026 masters-adviser point')
    if entry.get('pi') is not None and (entry['pi'] != NAME or entry.get('kind') != KIND
                                       or entry.get('stage2_review') is not True):
        fail('basis must preserve this same qualified subject and academic-advising kind')
    document = soup(original(connection, SOURCE))
    text = flat(document.get_text(' ', strip=True))
    if not all(literal in text for literal in (
            SOURCE_NAME, QUOTE, '复旦大学', UNIT_NAME, ROLE_START_CONTEXT,
            '社会计算，社交网络，恶意用户发现，深度学习',
            'Detecting Malicious Accounts in Online Developer Communities Using Deep Learning')):
        fail('same actual official person source must retain its role, advising and research context')
    return copy.deepcopy(proof)
