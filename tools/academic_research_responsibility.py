"""Qualified research responsibility from an owned HTML profile or thesis list.

A thesis title is a research object, never a student identity. A group role is
research responsibility, never sole ownership of the enclosing laboratory.
Every result is a single source point and retains the original academic rank.
"""
import copy
import datetime
import hashlib
import json
import re
import zlib
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

from bs4 import BeautifulSoup

import school_config as S
import atlas_paths as P
from pi_hierarchy import toks
from research_group_leadership import INTERVAL_FIELDS
from role_observations import _literal_date

THESIS = 'owned_html_titled_research_thesis_advising_v1'
GROUP = 'owned_html_research_group_leadership_v1'
PROOF = 'academic_research_responsibility'
THESIS_KIND = 'advises_research_theses'
GROUP_KIND = 'academic_research_group_leadership'
NAMED_GROUP_HEADER = 'owned_casia_named_academic_group_header_v1'
NAMED_GROUP_HEADER_SHA = '114db07198e8a911ce0f6db02b3159ddd3a7649028c2cd0df92add4835e35381'
NAMED_GROUP_PUBLIC_SHA = 'edfd1bad992f072cdbbce181039cdd6afdd5fac9a0db435c628d4213d262a0e0'
NAMED_GROUP_EMP_SHA = '4e76e5c2c431c8bab30b06e328e3d5675afa2a0751839637fe3183822011f737'
NAMED_GROUP_QUOTE = 'Neural Computation and Brain-Computer Interaction Group'
NAMED_GROUP_LEADERSHIP_QUOTE = '——Leaded by Dr. Huiguang He'
FUNDING = 'orcid_self_public_current_personal_research_funding_host_v1'
FUNDING_KIND = 'personal_research_funding_responsibility'
HTML_FUNDING = 'owned_html_current_personal_research_funding_host_v1'
HTML_FUNDING_SHA = '32a9ef9019ec58cdc857a91025783e14a5b4a5ad54aab4df9a7577003d145330'
HTML_FUNDING_PUBLIC_SHA = '0dfab5d60e0f3e72a213b128d40a387d3c45d163a1d63846b5a60bf1d29340b9'
HTML_FUNDING_ROLE_QUOTE = '中国科学院自动化研究所副研究员，北京中关村学院兼职导师，国家级青年人才，小米青年学者。'
HTML_FUNDING_QUOTE = '主持国家自然科学基金青年基金（B类）(原国家优青)，面上项目、专项项目，国家科技重大专项子课题等项目。'
FUNDING_PUBLIC_SHA = 'cd56ec5300b0a10efe158a11254e1910886a25e3261d4ca8561d9d9ae61b8f3d'
FUNDING_XML_SHA = 'fd086fb3e4340d85398ad2455f75e5bf4571237f7e35926c7e4872c023a4f244'
FUNDING_ROLE_QUOTE = ('Ning Yang has been a research assistant professor at the Institute of Automation, '
                      'Chinese Academy of Sciences (CASIA) from 2020.10 to now.')
FUNDING_QUOTE = ('In addition, she hosts two fundings about operational research with reinforcement learning '
                 'supported by the Beijing Municipal Natural Science Foundation and the National Science and Technology Ministry.')
RESEARCH_ROLES = ('postdoctoral researcher', 'postdoctoral research associate',
                  'research associate', 'researcher', 'research scientist', 'research fellow')


def flat(value):
    return ' '.join(value.split())


def fail(reason):
    raise SystemExit('academic research responsibility: ' + reason)


def original(connection, receipt):
    if (not isinstance(receipt, dict) or set(receipt) != {'url', 'sha256', 'observed'}
            or not isinstance(receipt['url'], str)
            or urlsplit(receipt['url']).scheme not in {'http', 'https'}
            or not re.fullmatch(r'[0-9a-f]{64}', receipt.get('sha256', ''))):
        fail('needs an exact original URL, hash and retrieval receipt')
    row = connection.execute('select status,raw_zlib,fetched_at from live where url=? and sha256=?',
                             (receipt['url'], receipt['sha256'])).fetchone()
    if not row or row[0] != 200 or not row[1] or row[2] != receipt['observed']:
        fail('exact successful original source receipt is absent')
    try:
        raw = zlib.decompress(row[1])
    except zlib.error:
        fail('invalid retained original bytes')
    if hashlib.sha256(raw).hexdigest() != receipt['sha256']:
        fail('retained source bytes have a different hash')
    return raw


def soup(raw):
    document = BeautifulSoup(raw, 'html.parser')
    for node in document(['script', 'style', 'template', 'svg']):
        node.decompose()
    return document


def one(document, selector):
    if not isinstance(selector, str) or not selector.strip():
        fail('needs one explicit source element selector')
    try:
        nodes = document.select(selector)
    except (ValueError, TypeError) as exc:
        raise SystemExit('academic research responsibility: invalid source selector') from exc
    if len(nodes) != 1:
        fail('source selector must identify exactly one original element')
    return nodes[0]


def same_name(left, right):
    a, b = toks(left or ''), toks(right or '')
    return len(a) >= 2 and a == b


def official_profile_ownership(key, entry, connection, binding):
    """An individually named official profile, reached from its own directory card."""
    fields = {'format', 'directory', 'card_selector', 'name_selector', 'name_as_printed',
              'literal_href', 'heading_selector', 'heading_quote'}
    if (key != 'sydney' or not isinstance(binding, dict) or set(binding) != fields
            or binding['format'] != 'official_named_profile_literal_directory_link_v1'):
        fail('unsupported official individual-profile ownership proof')
    directory_url = binding['directory'].get('url', '')
    profile_url = entry['url']
    directory_parts, profile_parts = urlsplit(directory_url), urlsplit(profile_url)
    if (directory_parts.scheme != 'https' or profile_parts.scheme != 'https'
            or directory_parts.netloc != 'profiles.sydney.edu.au'
            or profile_parts.netloc != directory_parts.netloc
            or not directory_parts.path.startswith('/groups/')
            or not re.fullmatch(r'/[a-z]+(?:[.-][a-z]+)+', profile_parts.path)):
        fail('official ownership needs this institution\'s directory and individual profile')
    card = one(soup(original(connection, binding['directory'])), binding['card_selector'])
    name = one(card, binding['name_selector'])
    printed = binding['name_as_printed']
    if (flat(name.get_text(' ', strip=True)) != printed or name.name != 'a'
            or name.get('href') != binding['literal_href']
            or urljoin(directory_url, binding['literal_href']) != profile_url
            or not same_name(re.sub(r'^(?:Dr|Professor|Associate Professor)\s+', '', printed), entry['name'])):
        fail('exact named directory card must link literally to this same person\'s profile')
    document = soup(original(connection, {k: entry.get(k) for k in ('url', 'sha256', 'observed')}))
    heading = one(document, binding['heading_selector'])
    if (heading.name != 'h1' or flat(heading.get_text(' ', strip=True)) != binding['heading_quote']
            or binding['heading_quote'] != printed):
        fail('official profile must have this same individual as its own heading')
    return None


def ownership(entry, connection, binding, key=None):
    if isinstance(binding, dict) and binding.get('format') == 'official_named_profile_literal_directory_link_v1':
        return official_profile_ownership(key, entry, connection, binding)
    fields = {'format', 'source_orcid', 'source_name', 'public_record', 'website_index', 'links'}
    if (not isinstance(binding, dict) or set(binding) != fields
            or binding['format'] != 'orcid_self_public_literal_site_v1'
            or not same_name(binding['source_name'], entry['name'])
            or not re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', binding.get('source_orcid', ''))
            or type(binding.get('website_index')) is not int or binding['website_index'] < 0
            or not isinstance(binding['links'], list) or len(binding['links']) > 3):
        fail('needs the same fully named public self-source and literal owned website')
    oid = binding['source_orcid']
    if binding['public_record'].get('url') != 'https://orcid.org/' + oid + '/public-record.json':
        fail('public self-source endpoint differs')
    try:
        public = json.loads(original(connection, binding['public_record']))
        website = public['website']['websites'][binding['website_index']]
    except (ValueError, KeyError, IndexError, TypeError):
        fail('literal public website record is absent')
    if (not same_name(public.get('displayName'), entry['name'])
            or website.get('source') != oid
            or not same_name(website.get('sourceName'), entry['name'])
            or (website.get('visibility') or {}).get('visibility') != 'PUBLIC'):
        fail('website must be this person\'s own named PUBLIC self-assertion')
    url = (website.get('url') or {}).get('value')
    if not isinstance(url, str) or urlsplit(url).scheme not in {'http', 'https'}:
        fail('literal owned website URL is missing')
    for link in binding['links']:
        if (not isinstance(link, dict) or set(link) != {'source', 'literal_href', 'target_url'}
                or link['source'].get('url') != url):
            fail('owned-page chain does not continue from its actual source')
        if ((urlsplit(url).scheme, urlsplit(url).netloc)
                != (urlsplit(link['target_url']).scheme, urlsplit(link['target_url']).netloc)):
            fail('an owned-page child must remain on the same origin; an outbound colleague link transfers no ownership')
        document = soup(original(connection, link['source']))
        if (not any(a.get('href') == link['literal_href'] for a in document.select('a[href]'))
                or urljoin(url, link['literal_href']) != link['target_url']):
            fail('child URL must be an actual literal link in the same retained source')
        url = link['target_url']
    if url != entry['url']:
        fail('owned source chain must end at this exact evidence URL')
    return oid


def point(proof, observed, text, *, current=False):
    if not isinstance(proof, dict) or set(proof) != {'date', 'date_quote', 'precision', 'kind'}:
        fail('needs one qualified source observation, without interval fields')
    value, literal = proof['date'], proof['date_quote']
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?', value):
        fail('invalid source point')
    precision = {4: 'year', 7: 'month', 10: 'day'}[len(value)]
    try:
        datetime.date.fromisoformat(value + {4: '-01-01', 7: '-01', 10: ''}[len(value)])
        observation = datetime.datetime.fromisoformat(observed.replace('Z', '+00:00'))
    except (ValueError, TypeError, AttributeError):
        fail('invalid source calendar/retrieval date')
    if (proof['precision'] != precision or not 2016 <= int(value[:4]) <= 2026
            or value.replace('-', '') > re.sub(r'\D', '', observed)[:len(value.replace('-', ''))]):
        fail('point must preserve source precision, study window and retrieval order')
    if current:
        if (proof['kind'] != 'observed_current_role' or literal is not None
                or value != str(observation.year) or precision != 'year'):
            fail('explicit current role supplies only its actual observation year')
    else:
        if (proof['kind'] not in {'explicit_research_supervision_record', 'explicit_role_end', 'explicit_role_start'}
                or not isinstance(literal, str) or not re.search(r'(?<![\w/.-])' + re.escape(literal)
                    + r'(?![\w]|[/.-]\d)', text)):
            fail('role/research-supervision date must be literal in its own source block')
        normalized = _literal_date(literal, role_endpoint=proof['kind'] != 'explicit_research_supervision_record')
        slash = re.fullmatch(r'(\d{4})/(\d{2})/(\d{2})', literal)
        if slash:
            normalized = '-'.join(slash.groups())
        if normalized != value:
            fail('source point must retain the complete printed calendar precision')
    return copy.deepcopy(proof)


def personal_funding_host(key, entry, connection, proof):
    """One self-PUBLIC personal funding-host assertion, retaining research rank.

    The two funders are source facts, never project identifiers or a grant
    calendar. The collective laboratory website transfers no ownership.
    """
    fields = {'format', 'source_orcid', 'source_name', 'selected_person_record', 'original_WWW',
              'point', 'role_quote', 'funding_quote', 'funding_count', 'funders', 'research_topic'}
    oid = '0000-0003-2316-3526'
    if (key != 'cas' or entry.get('unit') != 'CASIA' or not isinstance(proof, dict)
            or set(proof) != fields or proof.get('format') != FUNDING
            or entry.get('name') != proof.get('source_name') or proof['source_name'] != 'Ning Yang'
            or proof['source_orcid'] != oid or entry.get('appointment_rank') != 'research'
            or entry.get('ladder') is not False or entry.get('role') != 'research assistant professor'
            or entry.get('quote') != FUNDING_ROLE_QUOTE or proof['role_quote'] != FUNDING_ROLE_QUOTE
            or entry.get('json_pointer') != '/biography/biography/value'
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or any(k in entry for k in ('project_identifier', 'source_asserted_grant_period',
                'appointment_overlap_supported_years', 'grant_start', 'grant_end', 'current_project_evidence',
                'structured_role_observation', 'dated_role_observation', 'research_group_leadership',
                'academic_project_leadership', 'qualified_academic_professorship', 'teaching_role_observation'))):
        fail('personal funding host needs its distinct same-person qualified research point without grant or appointment bounds')
    if (entry.get('pi') is not None and (entry['pi'] != entry['name']
            or entry.get('kind') != FUNDING_KIND or entry.get('stage2_review') is not True)):
        fail('personal funding basis must bind the same person and distinct responsibility kind')
    receipt = {k: entry.get(k) for k in ('url', 'sha256', 'observed')}
    if receipt != dict(url=f'https://orcid.org/{oid}/public-record.json', sha256=FUNDING_PUBLIC_SHA,
                       observed='2026-12-15T05:40:30'):
        fail('personal funding host needs its exact original self-PUBLIC endpoint and receipt')
    try:
        public = json.loads(original(connection, receipt))
        names = public['names']
        biography = public['biography']
        text = biography['biography']['value']
        valid = (public.get('displayName') == entry['name']
                 and names['visibility']['visibility'] == 'PUBLIC'
                 and names['givenNames']['value'] == 'Ning' and names['familyName']['value'] == 'Yang'
                 and biography['visibility']['visibility'] == 'PUBLIC'
                 and isinstance(text, str) and FUNDING_ROLE_QUOTE in text and FUNDING_QUOTE in text)
    except (ValueError, KeyError, TypeError):
        fail('personal funding host needs the original fully named public biography')
    if (not valid or not S.aff_rx(key).search(FUNDING_ROLE_QUOTE)
            or proof['funding_quote'] != FUNDING_QUOTE or type(proof['funding_count']) is not int
            or proof['funding_count'] != 2
            or proof['funders'] != ['Beijing Municipal Natural Science Foundation',
                                    'National Science and Technology Ministry']
            or proof['research_topic'] != 'operational research with reinforcement learning'):
        fail('the same personal biography must preserve the current research role and literal hosting/funders/count')
    xml = proof['original_WWW']
    if (proof['selected_person_record'] != 'https://dblp.org/pid/67/1751-5'
            or not isinstance(xml, dict) or set(xml) != {'path', 'sha256'}
            or xml.get('sha256') != FUNDING_XML_SHA or not isinstance(xml.get('path'), str)):
        fail('personal funding ownership needs its selected original WWW receipt')
    try:
        path = Path(xml['path']).resolve(strict=True)
        if not path.is_relative_to(P.SCRATCH.resolve()) or path.stat().st_size > 8192:
            fail('personal funding WWW must remain a bounded immutable private original')
        raw = path.read_bytes()
        if (hashlib.sha256(raw).hexdigest() != FUNDING_XML_SHA
                or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper()):
            fail('personal funding original WWW differs or declares entities')
        www = ElementTree.fromstring(raw)
    except (OSError, ValueError, ElementTree.ParseError) as exc:
        fail(f'personal funding original WWW cannot be read: {exc}')
    if (www.tag != 'www' or www.get('key') != 'homepages/67/1751-5'
            or [n.text for n in www.findall('author')] != ['Ning Yang 0005']
            or f'https://orcid.org/{oid}' not in [n.text for n in www.findall('url')]):
        fail('personal funding source must belong to this exact WWW subject and account')
    checked = point(proof['point'], entry['observed'], text, current=True)
    if entry.get('source_role_observation_point') != checked['date']:
        fail('personal funding source and entry current point differ')
    return copy.deepcopy(proof)


def owned_html_personal_funding_host(key, entry, connection, proof):
    """One owned personal biography's research funding responsibility, as observed.

    The literal grant categories provide no count, identifiers or calendar.
    Research rank and the separate outside teaching role are retained.
    """
    fields = {'format', 'source_name', 'ownership', 'heading_selector', 'heading_quote',
              'context_selector', 'role_quote', 'funding_quote', 'point'}
    if (key != 'cas' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != HTML_FUNDING or proof['source_name'] != 'Changde Du'
            or entry.get('name') != proof['source_name'] or entry.get('unit') != 'CASIA'
            or entry.get('role') != '副研究员' or entry.get('ladder') is not False
            or entry.get('appointment_rank') != 'research'
            or entry.get('quote') != HTML_FUNDING_ROLE_QUOTE
            or proof['role_quote'] != HTML_FUNDING_ROLE_QUOTE
            or proof['funding_quote'] != HTML_FUNDING_QUOTE
            or proof['heading_selector'] != 'h3.author__name'
            or proof['heading_quote'] != 'Changde Du (杜长德)'
            or proof['context_selector'] != 'section.page__content > p:first-of-type'
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or any(k in entry for k in ('json_pointer', 'project_identifier', 'source_asserted_grant_period',
                'appointment_overlap_supported_years', 'grant_start', 'grant_end', 'current_project_evidence',
                'structured_role_observation', 'dated_role_observation', 'research_group_leadership',
                'academic_project_leadership', 'qualified_academic_professorship', 'teaching_role_observation'))):
        fail('owned personal funding needs its exact named research-role point without grant or appointment bounds')
    if (entry.get('pi') is not None and (entry['pi'] != entry['name']
            or entry.get('kind') != FUNDING_KIND or entry.get('stage2_review') is not True)):
        fail('owned personal funding basis must retain the same person and distinct responsibility kind')
    receipt = {k: entry.get(k) for k in ('url', 'sha256', 'observed')}
    if receipt != dict(url='https://changdedu.github.io/', sha256=HTML_FUNDING_SHA,
                       observed='2026-12-15T08:21:52'):
        fail('owned personal funding needs its exact successful original profile receipt')
    binding = proof['ownership']
    if (not isinstance(binding, dict) or binding.get('source_orcid') != '0000-0002-0084-433X'
            or binding.get('source_name') != entry['name'] or binding.get('links') != []
            or binding.get('public_record') != dict(
                url='https://orcid.org/0000-0002-0084-433X/public-record.json',
                sha256=HTML_FUNDING_PUBLIC_SHA, observed='2026-12-15T08:21:48')):
        fail('owned personal funding needs its same-account original literal self-PUBLIC website')
    ownership(entry, connection, binding, key)
    try:
        public = json.loads(original(connection, binding['public_record']))
        names = public['names']
        valid = (public.get('displayName') == 'Changde Du'
                 and names['visibility']['visibility'] == 'PUBLIC'
                 and names['givenNames']['value'] == 'Changde' and names['familyName']['value'] == 'Du')
    except (ValueError, KeyError, TypeError):
        fail('owned personal funding needs its exact full public subject')
    if not valid:
        fail('owned personal funding cannot borrow another account or name')
    document = soup(original(connection, receipt))
    heading = one(document, proof['heading_selector'])
    context = one(document, proof['context_selector'])
    title = one(document, 'h1.page__title')
    text = flat(context.get_text(' ', strip=True))
    if (flat(heading.get_text(' ', strip=True)) != proof['heading_quote']
            or flat(title.get_text(' ', strip=True)) != 'About me'
            or title.parent.parent is not context.parent.parent
            or not text.startswith(HTML_FUNDING_ROLE_QUOTE)
            or HTML_FUNDING_QUOTE not in [s.strip() for s in re.split(r'(?<=。)', text)]
            or not S.aff_rx(key).search(HTML_FUNDING_ROLE_QUOTE)):
        fail('same bounded personal biography must show the scoped research role and personal funding hosting')
    checked = point(proof['point'], entry['observed'], text, current=True)
    if entry.get('source_role_observation_point') != checked['date']:
        fail('owned personal funding point differs from its current source observation')
    return copy.deepcopy(proof)


def named_academic_group_header(key, entry, connection, proof):
    """A named CASIA academic group header, not a doctorate alone or an interval."""
    fields = {'format', 'source_name', 'ownership', 'group_selector', 'group_quote',
              'leadership_selector', 'leadership_quote', 'school_context', 'point'}
    oid = '0000-0002-0684-1711'
    quote = NAMED_GROUP_QUOTE + ' ' + NAMED_GROUP_LEADERSHIP_QUOTE + ' CASIA'
    if (key != 'cas' or not isinstance(proof, dict) or set(proof) != fields
            or proof.get('format') != NAMED_GROUP_HEADER or proof['source_name'] != 'Huiguang He'
            or entry.get('name') != proof['source_name'] or entry.get('unit') != 'CASIA'
            or entry.get('role') != 'Dr.' or entry.get('ladder') is not False
            or entry.get('appointment_rank') != 'other' or entry.get('quote') != quote
            or proof['group_selector'] != '#header #logo > h3'
            or proof['leadership_selector'] != '#header #logo > p'
            or proof['group_quote'] != NAMED_GROUP_QUOTE
            or proof['leadership_quote'] != NAMED_GROUP_LEADERSHIP_QUOTE
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or any(k in entry for k in ('json_pointer', 'project_identifier', 'source_asserted_grant_period',
                'appointment_overlap_supported_years', 'grant_start', 'grant_end', 'current_project_evidence',
                'structured_role_observation', 'dated_role_observation', 'research_group_leadership',
                'academic_project_leadership', 'qualified_academic_professorship', 'teaching_role_observation'))):
        fail('named academic group header needs its literal same-person leadership and original rank other, without bounds')
    if (entry.get('pi') is not None and (entry['pi'] != entry['name']
            or entry.get('kind') != GROUP_KIND or entry.get('stage2_review') is not True)):
        fail('named group basis must retain the same person and academic group responsibility kind')
    receipt = {k: entry.get(k) for k in ('url', 'sha256', 'observed')}
    if receipt != dict(url='http://nica.net.cn', sha256=NAMED_GROUP_HEADER_SHA,
                       observed='2026-12-15T08:03:45'):
        fail('named group header needs its exact successful original source receipt')
    binding = proof['ownership']
    if (not isinstance(binding, dict) or binding.get('source_orcid') != oid
            or binding.get('source_name') != entry['name'] or binding.get('links') != []
            or binding.get('public_record') != dict(url=f'https://orcid.org/{oid}/public-record.json',
                sha256=NAMED_GROUP_PUBLIC_SHA, observed='2026-12-15T08:03:39')):
        fail('named group header needs the same account\'s original self-PUBLIC literal website')
    ownership(entry, connection, binding, key)
    school_context = proof['school_context']
    school_receipt = dict(url=f'https://orcid.org/{oid}/affiliationGroups.json',
                          sha256=NAMED_GROUP_EMP_SHA, observed='2026-12-15T08:03:48')
    if (not isinstance(school_context, dict) or set(school_context) != {'original', 'record_pointer'}
            or school_context['original'] != school_receipt
            or school_context['record_pointer'] != '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'):
        fail('named group needs its exact same-account scoped institution context, never an employment calendar')
    try:
        public = json.loads(original(connection, binding['public_record']))
        names = public['names']
        job = json.loads(original(connection, school_receipt))['affiliationGroups']['EMPLOYMENT'][0]['defaultAffiliation']
        value = lambda k: (job.get(k) or {}).get('value')
        valid = (public.get('displayName') == 'Huiguang He' and names['visibility']['visibility'] == 'PUBLIC'
                 and names['givenNames']['value'] == 'Huiguang' and names['familyName']['value'] == 'He'
                 and job['source'] == oid and job['sourceName'] == 'Huiguang He'
                 and job['visibility']['visibility'] == 'PUBLIC' and value('affiliationType') == 'employment'
                 and value('affiliationName') == 'Institute of Automation' and value('roleTitle') is None
                 and value('departmentName') is None and value('city') == 'Beijing' and value('country') == 'CN'
                 and value('disambiguationSource') == 'ROR'
                 and value('disambiguatedAffiliationSourceId') == 'https://ror.org/022c3hy66'
                 and all((job.get(k) or {}).get(c) == '' for k in ('startDate', 'endDate') for c in ('year', 'month', 'day')))
    except (ValueError, KeyError, IndexError, TypeError):
        fail('named group same-subject institution context is absent or malformed')
    units = [u for u in S.get(key).get('departments') or [] if u.get('code') == 'CASIA']
    if (not valid or len(units) != 1 or units[0].get('name') != 'Institute of Automation (自动化研究所)'
            or 'Institute of Automation I4210112150 (ROR 022c3hy66;' not in S.field(S.get(key), 'ids.ids_note', '')):
        fail('named academic group must retain the exact scoped CASIA institution identity')
    document = soup(original(connection, receipt))
    group = one(document, proof['group_selector'])
    leader = one(document, proof['leadership_selector'])
    header = one(document, '#header')
    anchors = {(a.get_text(' ', strip=True), a['href']) for a in header.select('a[href]')}
    needed = {('CASIA', 'http://www.ia.cas.cn'), ('Research Staff', 'http://nica.net.cn/people#staff'),
              ('Graduate Students', 'http://nica.net.cn/people#student'),
              ('Publications', 'http://nica.net.cn/achievements?cat=publication')}
    if (group.parent is not leader.parent or flat(group.get_text(' ', strip=True)) != NAMED_GROUP_QUOTE
            or flat(leader.get_text(' ', strip=True)) != NAMED_GROUP_LEADERSHIP_QUOTE
            or not needed <= anchors):
        fail('same original header must bind the personally named academic research group, leader and scoped school')
    checked = point(proof['point'], entry['observed'], flat(header.get_text(' ', strip=True)), current=True)
    if entry.get('source_role_observation_point') != checked['date']:
        fail('named academic group point must be its current header observation')
    return copy.deepcopy(proof)


def academic_role(key, entry, connection, role):
    if (not isinstance(role, dict) or set(role) != {'format', 'source', 'record_pointer',
            'role_quote', 'school_quote', 'context_selector', 'context_quote', 'qualification_start_observation',
            'qualification_end_observation'}
            or role['role_quote'] != entry.get('role')
            or role['role_quote'].casefold() not in RESEARCH_ROLES):
        fail('needs a literal qualified academic research-staff role, not a student or invented professor title')
    if not S.aff_rx(key).search(role['school_quote']):
        fail('academic research role must name the charter school')
    raw = original(connection, role['source'])
    if role['format'] == 'own_public_self_employment_qualification':
        binding = entry[PROOF]['ownership'];oid = binding['source_orcid']
        if (role['source']['url'] != 'https://orcid.org/' + oid + '/affiliationGroups.json'
                or role['context_selector'] is not None or role['context_quote'] is not None):
            fail('self employment qualification needs its exact original endpoint and pointer')
        match = re.fullmatch(r'/affiliationGroups/EMPLOYMENT/(0|[1-9]\d*)/defaultAffiliation', role['record_pointer'] or '')
        try:
            record = json.loads(raw)['affiliationGroups']['EMPLOYMENT'][int(match[1])]['defaultAffiliation'] if match else None
        except (ValueError, KeyError, IndexError, TypeError):
            record = None
        if (not isinstance(record, dict) or record.get('source') != oid
                or not same_name(record.get('sourceName'), entry['name'])
                or (record.get('visibility') or {}).get('visibility') != 'PUBLIC'
                or (record.get('affiliationType') or {}).get('value') != 'employment'
                or (record.get('roleTitle') or {}).get('value') != role['role_quote']
                or (record.get('affiliationName') or {}).get('value') != role['school_quote']):
            fail('qualification must be the same person\'s exact public self-entered school role')
        start = record.get('startDate') or {}
        pieces = [start.get(k, '') for k in ('year', 'month', 'day')]
        expected_start = pieces[0] + ''.join('-' + str(int(v)).zfill(2) for v in pieces[1:] if v) if pieces[0] else None
        if role['qualification_start_observation'] != expected_start:
            fail('original explicit qualification start must be preserved; blank components supply no start')
        end = record.get('endDate') or {}
        pieces = [end.get(k, '') for k in ('year', 'month', 'day')]
        expected_end = pieces[0] + ''.join('-' + str(int(v)).zfill(2) for v in pieces[1:] if v) if pieces[0] else None
        if role['qualification_end_observation'] != expected_end:
            fail('original explicit qualification end must be preserved; blank components supply no end')
    elif role['format'] == 'same_owned_html_academic_role':
        if role['record_pointer'] is not None or role['source']['url'] != entry['url']:
            fail('HTML role qualification must stay on this same owned source')
        text = flat(one(soup(raw), role['context_selector']).get_text(' ', strip=True))
        if (not isinstance(role['context_quote'], str) or flat(role['context_quote']) not in text
                or role['role_quote'] not in role['context_quote'] or role['school_quote'] not in role['context_quote']):
            fail('original owned role block must contain its qualified role and school')
        since = re.search(r'\bSince\s+([A-Za-z]+\.?\s+\d{4}),?\s+I am a\s+'
                          + re.escape(role['role_quote']), role['context_quote'])
        expected_start = _literal_date(since[1], role_endpoint=True) if since else None
        if role['qualification_start_observation'] != expected_start:
            fail('same-source explicit qualification start must remain one exact observation')
        if role['qualification_end_observation'] is not None:
            fail('a since statement does not provide a qualification end')
    else:
        fail('unsupported academic-role qualification format')
    # Original blank employment endpoints supply no date/current status here.
    return copy.deepcopy(role)


def validate(key, entry, connection):
    proof = entry.get(PROOF)
    if proof is None:
        return None
    from fudan_named_masters_adviser_point import FORMAT as FUDAN_MASTERS, validate as fudan_masters
    if isinstance(proof, dict) and proof.get('format') == FUDAN_MASTERS:
        return fudan_masters(key, entry, connection, proof)
    from imperial_owned_research_point import CASES as IMPERIAL_OWNED, validate as imperial_owned
    if isinstance(proof, dict) and proof.get('format') in IMPERIAL_OWNED:
        return imperial_owned(key, entry, connection, proof)
    from imperial_clinical_programme_point import FORMAT as IMPERIAL_PROGRAMME, validate as imperial_programme
    if isinstance(proof, dict) and proof.get('format') == IMPERIAL_PROGRAMME:
        return imperial_programme(key, entry, connection, proof)
    from imperial_causal_programme_point import FORMAT as IMPERIAL_CAUSAL, validate as imperial_causal
    if isinstance(proof, dict) and proof.get('format') == IMPERIAL_CAUSAL:
        return imperial_causal(key, entry, connection, proof)
    from imperial_doctoral_comentorship_point import FORMAT as IMPERIAL_MENTOR, validate as imperial_mentor
    if isinstance(proof, dict) and proof.get('format') == IMPERIAL_MENTOR:
        return imperial_mentor(key, entry, connection, proof)
    from cuhksz_joint_lab_point import FORMAT as CUHKSZ_JOINT_LAB, validate as cuhksz_joint_lab
    if isinstance(proof, dict) and proof.get('format') == CUHKSZ_JOINT_LAB:
        return cuhksz_joint_lab(key, entry, connection, proof)
    from duke_named_grant_pi_point import FORMAT as DUKE_GRANT, validate as duke_grant
    if isinstance(proof, dict) and proof.get('format') == DUKE_GRANT:
        return duke_grant(key, entry, connection, proof)
    from ucsb_research_directorship_point import FORMAT as UCSB_DIRECTOR, validate as ucsb_director
    if isinstance(proof, dict) and proof.get('format') == UCSB_DIRECTOR:
        return ucsb_director(key, entry, connection, proof)
    from duke_gcb_director_end_point import FORMAT as DUKE_GCB_END, validate as duke_gcb_end
    if isinstance(proof, dict) and proof.get('format') == DUKE_GCB_END:
        return duke_gcb_end(key, entry, connection, proof)
    if isinstance(proof, dict) and proof.get('format') == FUNDING:
        return personal_funding_host(key, entry, connection, proof)
    if isinstance(proof, dict) and proof.get('format') == HTML_FUNDING:
        return owned_html_personal_funding_host(key, entry, connection, proof)
    if isinstance(proof, dict) and proof.get('format') == NAMED_GROUP_HEADER:
        return named_academic_group_header(key, entry, connection, proof)
    fields = {'format', 'ownership', 'point', 'context_selector', 'context_quote',
              'heading_selector', 'heading_quote', 'academic_role', 'thesis', 'group'}
    if (not isinstance(proof, dict) or set(proof) != fields or proof['format'] not in {THESIS, GROUP}
            or entry.get('ladder') is not False or entry.get('unit') != key
            or any(k in entry for k in INTERVAL_FIELDS)
            or entry.get('source_year') is not None or entry.get('years_listed') not in (None, [])
            or any(entry.get(k) is not None for k in ('structured_role_observation', 'dated_role_observation',
                'qualified_academic_professorship', 'research_group_leadership', 'academic_project_leadership',
                'teaching_role_observation', 'source_asserted_grant_period', 'current_project_evidence'))):
        fail('needs its distinct exact owned-HTML proof and one qualified point without bounds')
    expected = THESIS_KIND if proof['format'] == THESIS else GROUP_KIND
    if not isinstance(proof['ownership'], dict):
        fail('needs an explicit original person-ownership proof')
    if (proof['ownership'].get('format') == 'official_named_profile_literal_directory_link_v1'
            and proof['format'] != GROUP):
        fail('official-profile route is scoped to the reviewed academic research-program leadership')
    if (not isinstance(entry.get('name'), str) or len(toks(entry['name'])) < 2
            or entry.get('pi') is not None and (entry['pi'] != entry['name']
                or entry.get('kind') != expected or entry.get('stage2_review') is not True)):
        fail('PI basis must bind the same full subject and exact responsibility kind')
    ownership(entry, connection, proof['ownership'], key)
    receipt = {k: entry.get(k) for k in ('url', 'sha256', 'observed')}
    document = soup(original(connection, receipt))
    context = one(document, proof['context_selector'])
    text = flat(context.get_text(' ', strip=True))
    if (not isinstance(proof['context_quote'], str) or flat(proof['context_quote']) not in text
            or flat(entry.get('quote', '')) not in flat(proof['context_quote'])):
        fail('same exact owned source block must contain the evidence quote')
    if proof['format'] == THESIS:
        if entry.get('appointment_rank') != 'research' or proof['group'] is not None:
            fail('titled research advising retains a qualified research-staff rank')
        qualification = academic_role(key, entry, connection, proof['academic_role'])
        heading = one(context, proof['heading_selector'])
        if (flat(heading.get_text(' ', strip=True)) != proof['heading_quote']
                or not re.search(r'(?i)supervis|mentorship|advis', proof['heading_quote'])
                or not re.search(r'(?i)thes(?:is|es)', proof['heading_quote'])):
            fail('needs the personally owned explicit thesis-supervision heading')
        thesis = proof['thesis']
        if (not isinstance(thesis, dict) or set(thesis) != {'selector', 'title', 'degree_quote', 'degree_heading_selector',
                'school_quote', 'student_institution_status'} or thesis['student_institution_status'] != 'unasserted'
                or not isinstance(thesis['title'], str) or len(thesis['title'].strip()) < 12
                or not re.search(r'(?i)(?:master|bachelor|[MB]\.Sc\.).*thes(?:is|es)', thesis['degree_quote'])):
            fail('needs an actual titled research thesis; a title is never a student name')
        item = one(context, thesis['selector']);item_text = flat(item.get_text(' ', strip=True))
        if thesis['degree_heading_selector'] is None:
            degree_matches = thesis['degree_quote'] in item_text
        else:
            degree_heading = one(context, thesis['degree_heading_selector'])
            degree_matches = (flat(degree_heading.get_text(' ', strip=True)) == thesis['degree_quote']
                              and item.find_previous(re.compile(r'^h[1-6]$')) is degree_heading
                              and any(node is heading for node in degree_heading.previous_elements))
        if (flat(thesis['title']) not in item_text or not degree_matches
                or thesis['school_quote'] is not None and (not S.aff_rx(key).search(thesis['school_quote'])
                    or thesis['school_quote'] not in item_text)):
            fail('same original thesis item must supply its title, research degree and any stated school')
        if not any(node is heading for node in item.previous_elements):
            fail('research thesis item must follow its own supervision heading')
        checked_point = point(proof['point'], entry['observed'], item_text)
        minimum = qualification['qualification_start_observation']
        maximum = qualification['qualification_end_observation']
        if minimum is not None and (checked_point['date'] < minimum
                or len(checked_point['date']) < len(minimum) and minimum.startswith(checked_point['date'])):
            fail('dated research supervision cannot precede the actual explicit qualified-role start')
        if maximum is not None and (checked_point['date'] > maximum
                or len(checked_point['date']) < len(maximum) and maximum.startswith(checked_point['date'])):
            fail('dated research supervision cannot follow the actual explicit qualified-role end')
    else:
        if (proof['thesis'] is not None or proof['academic_role'] is not None
                or proof['heading_selector'] is not None or proof['heading_quote'] is not None
                or entry.get('appointment_rank') not in {'other', 'research'}):
            fail('research-group leadership retains its distinct qualified rank and proof')
        group = proof['group']
        official_program = (key == 'sydney' and proof['ownership'].get('format')
                            == 'official_named_profile_literal_directory_link_v1')
        if (not isinstance(group, dict) or set(group) != {'role_quote', 'group_quote', 'school_quote', 'record_heading'}
                or not all(isinstance(group.get(k), str) and group[k].strip()
                           for k in ('role_quote', 'group_quote', 'school_quote'))
                or group['record_heading'] is not None and (not isinstance(group['record_heading'], str)
                    or not group['record_heading'].strip())
                or group['role_quote'] != entry.get('role') or group['role_quote'] not in proof['context_quote']
                or group['group_quote'] not in proof['context_quote'] or group['school_quote'] not in proof['context_quote']
                or not S.aff_rx(key).search(group['school_quote'])
                or not official_program and (not re.search(r'(?i)research\s+group\s+leader|head of .{1,40}?group', group['role_quote'])
                    or not re.search(r'(?i)research|lab|hci|network', group['group_quote']))):
            fail('needs the actual same-block academic research-group leadership, unit and school')
        if official_program:
            sentence = ('Dr ' + entry['name'] + ' is Program Lead of the Rio Tinto Sydney Innovation Hub '
                        'in the Faculty of Engineering at the University of Sydney, where he leads multidisciplinary research programs')
            if (entry['appointment_rank'] != 'other' or group['role_quote'] != 'Program Lead'
                    or group['group_quote'] != 'Rio Tinto Sydney Innovation Hub'
                    or group['school_quote'] != 'University of Sydney' or group['record_heading'] is not None
                    or sentence not in proof['context_quote']
                    or proof['point']['kind'] != 'observed_current_role'):
                fail('official program role needs its same named academic research hub and explicit current research leadership')
        if proof['point']['kind'] in {'explicit_role_start', 'explicit_role_end'} and not group['record_heading']:
            fail('a historical group role needs its bounded original role-record heading')
        # A role record is bounded by its next peer heading; dates in adjacent jobs cannot qualify it.
        if group['record_heading']:
            headings = [n for n in context.find_all(re.compile(r'^h[1-6]$'))
                        if flat(n.get_text(' ', strip=True)) == group['record_heading']]
            if len(headings) != 1:
                fail('needs one exact original named-role record heading')
            record = [headings[0].get_text(' ', strip=True)]
            for sibling in headings[0].next_siblings:
                if getattr(sibling, 'name', None) == headings[0].name:
                    break
                record.append(sibling.get_text(' ', strip=True) if hasattr(sibling, 'get_text') else str(sibling))
            record_text = flat(' '.join(record))
            if flat(proof['context_quote']) not in record_text:
                fail('role/date/unit must belong to the same bounded job record')
            date_heading = headings[0].find_next_sibling(re.compile(r'^h[1-6]$'))
            if date_heading is None or date_heading.name == headings[0].name:
                fail('bounded role record has no own original date heading')
            endpoints = re.split(r'\s+[-–—]\s+', flat(date_heading.get_text(' ', strip=True)))
            selected_date = (endpoints[-1] if proof['point']['kind'] == 'explicit_role_end'
                             else endpoints[0] if proof['point']['kind'] == 'explicit_role_start' else None)
            if len(endpoints) != 2 or proof['point']['date_quote'] != selected_date:
                fail('one selected original role endpoint must retain its complete printed precision')
        current = proof['point']['kind'] == 'observed_current_role'
        if current and not official_program and not re.search(re.escape(entry['name']) + r'\s+is\s+a\s+research group leader\b',
                                     proof['context_quote'], re.I):
            fail('a current point needs this named person\'s explicit present-tense leadership statement')
        if entry['appointment_rank'] == 'other' and not official_program and not re.search(r'(?i)research\s+group\s+leader', group['role_quote']):
            fail('other rank needs its explicit research-group-leader title, not an administrative group head')
        if entry['appointment_rank'] == 'research' and not re.search(r'(?i)postdoctoral researcher|research scientist|research fellow', group['role_quote']):
            fail('research rank cannot replace an unqualified group-head title')
        checked_point = point(proof['point'], entry['observed'], proof['context_quote'], current=current)
    if entry.get('source_role_observation_point') != checked_point['date']:
        fail('entry and validated responsibility point differ')
    return copy.deepcopy(proof)
