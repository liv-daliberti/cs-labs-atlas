"""Profile-page formats: ONE person's archived profile page -> name and titles, for tools/profile_evidence.py (stage-1 ladder step 5).

A format is a function html -> dict(name_listed, titles) or None, registered in FORMATS under a name that a charter's
[departments.profile_evidence].format names. Rules (as for tools/listing_formats.py):
  * the name and the titles are the page's own words, verbatim (the evidence quote is cut from them);
  * contact details (e-mail, phone, office, address) are never returned and never read;
  * return None when the page is not a profile of one person (a navigation page, an error page, a list).
New formats are appended at the end of this file, one per school, named <key>_...; a fixture test cut from a real archived page goes in
tests/test_profile_evidence.py (or the school's own test file).

formats
  sfu_stat_profile   SFU Statistics and Actuarial Science, www.sfu.ca/stat-actsci/department/profiles/<id>.html (Adobe CQ / CLF 6-7 template)
  bu_profile_single  BU WordPress profile (www.bu.edu/cs/profiles/<slug>/, /cds-faculty/profile/<slug>/): h1.page-title + h2.profile-single-title
"""
import html as H
import re
import unicodedata

from bs4 import BeautifulSoup

FORMATS = {}

TITLE_WORDS = re.compile(r'\b(?:professor|lecturer|instructor|chair|director|scientist|fellow|emerit\w*)\b', re.I)


def squash(s):
    return ' '.join(H.unescape(s or '').split())


def fold(s):
    return re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower())


def caps_family_first(name):
    """A literal all-capitals leading family name followed by mixed-case given names."""
    words = squash(name).split()
    if (len(words) < 2 or not re.fullmatch(r"[A-Z][A-Z'’-]+", words[0])
            or re.fullmatch(r"[A-Z][A-Z'’-]+", words[1])):
        return None
    return words[1:], words[0]


def same_person(found, person, name_listed='', *, family_first_caps=False):
    """True when the name a profile page prints is the roster person: the family-name tokens agree and one given name agrees or is an initial of it.
    `person` is the roster's given-first name, `name_listed` its 'Last, First' form (either may name the family name)."""
    def tokens(n):
        n = squash(n)
        if ',' in n:
            last, first = (x.strip() for x in n.split(',', 1))
        else:
            words = n.split()
            family_first = caps_family_first(n) if family_first_caps else None
            first, last = (' '.join(family_first[0]), family_first[1]) if family_first else (
                ' '.join(words[:-1]), (words[-1] if words else ''))
        return [fold(w) for w in first.split() if fold(w)], fold(last)
    a_first, a_last = tokens(found)
    for ref in (person, name_listed):
        if not ref:
            continue
        b_first, b_last = tokens(ref)
        if a_last and a_last == b_last and (not a_first or not b_first or a_first[0] == b_first[0]
                                            or a_first[0][:1] == b_first[0][:1] and (len(a_first[0]) == 1 or len(b_first[0]) == 1)):
            return True
    return False


def parse(html, fmt):
    fn = FORMATS[fmt]
    try:
        out = fn(html)
    except Exception:  # noqa: BLE001 (a format that cannot read a page found nothing)
        return None
    if not out or not out.get('name_listed') or not out.get('titles'):
        return None
    return dict(name_listed=squash(out['name_listed']), titles=[squash(t) for t in out['titles'] if squash(t)])


# ---- SFU (append new schools' formats below) -----------------------------------------------------------------------------------------

PERSONAL_RANK = re.compile(r'\b((?:Assistant |Associate |Adjunct |Emeritus |Senior |University |Research )?(?:Professor|Lecturer)(?: Emerit\w+)?)\b'
                           r'[^.\n|]{0,100}?\b(Statistics(?: and| &) Actuarial Science|Statistics|Actuarial Science)', re.I)


def sfu_stat_profile(html):
    """SFU Statistics and Actuarial Science.
    1. The department profile (www.sfu.ca/stat-actsci/department/profiles/<id>.html, 2021-): div.faculty-profile-container--position-info holds
       h1 (name), div.position-info--position (the title) and div.position-info--department. The contact list, the biography and the courses
       beside it are not read.
    2. A personal page of the person (www.sfu.ca/people/<id>, www.stat.sfu.ca/~<id>/, 2016-2020 rosters linked these): the page's own <h1> or
       <title> names the person, and the first sentence of the visible text that pairs a Professor/Lecturer title with the department names the title.
       Anything less returns None."""
    soup = BeautifulSoup(html, 'html.parser')
    box = soup.select_one('div.faculty-profile-container--position-info')
    if box is not None:
        name, pos, dept = box.find('h1'), box.select_one('.position-info--position'), box.select_one('.position-info--department')
        titles = [squash(x.get_text(' ')) for x in (pos, dept) if x is not None]
        return dict(name_listed=squash(name.get_text(' ')), titles=[t for t in titles if t]) if name is not None and pos is not None else None
    for tag in soup(['script', 'style', 'template', 'noscript', 'nav', 'footer', 'header']):
        tag.decompose()
    h1 = soup.find('h1')
    name = squash(h1.get_text(' ')) if h1 is not None else ''
    if not name and soup.title is not None:
        name = squash(re.split(r'\s[-|\u2013]\s', soup.title.get_text(' '))[0])
    name = re.sub(r"(?i)[\u2019']s\s+(?:home\s*page|web\s*(?:page|site)|page)\b.*$|^(?:home\s*page|welcome)\s+(?:of|to)\s+|^dr\.?\s+", '', name).strip()
    m = PERSONAL_RANK.search(squash(soup.get_text(' ')))
    if not name or not m or len(name.split()) > 5:
        return None
    return dict(name_listed=name, titles=[squash(m.group(0))[:160]])


FORMATS['sfu_stat_profile'] = sfu_stat_profile


# ---- CU Boulder (Web Express Drupal 7, www.colorado.edu/cs/<first>-<last>) -----------------------------------------------------------

def cuboulder_cs_profile(html):
    """CU Boulder CS person page (Drupal 7 Web Express): the page's h1.page-title is the name and div.person-job-titles the title line ('Department Chair &bull; Professor').
    The office, e-mail, phone and biography beside it are not read."""
    soup = BeautifulSoup(html, 'html.parser')
    h1, job = soup.select_one('h1#page-title'), soup.select_one('div.person-job-titles')
    if h1 is None or job is None:
        return None
    return dict(name_listed=squash(h1.get_text(' ')), titles=[t for t in (squash(x) for x in job.get_text('•').split('•')) if t])


FORMATS['cuboulder_cs_profile'] = cuboulder_cs_profile


# ---- BU (append new schools' formats below) ------------------------------------------------------------------------------------------

def bu_profile_single(html):
    """BU WordPress profile page (www.bu.edu/cs/profiles/<slug>/, www.bu.edu/cds-faculty/profile/<slug>/): <h1 class="page-title"> is the person, the
    <h2 class="profile-single-title"> (CS site: class "profile-title"; or the `Title` item of ul.profile-details-list) the title line. The details list's Office, Email and Website items
    and the biography are never read."""
    soup = BeautifulSoup(html, 'html.parser')
    art = soup
    h1 = art.find('h1', class_='page-title') or art.find('h1')
    if h1 is None:
        return None
    title = art.find('h2', class_=re.compile(r'^profile(?:-single)?-title$'))
    titles = [squash(title.get_text(' '))] if title is not None else []
    if not titles:
        item = art.select_one('li.profile-details-title')
        if item is not None:
            for lab in item.select('.label'):
                lab.extract()
            titles = [squash(item.get_text(' '))]
    return dict(name_listed=squash(h1.get_text(' ')), titles=[t for t in titles if t])


FORMATS['bu_profile_single'] = bu_profile_single


# ---- CityU (append new schools' formats below) ---------------------------------------------------------------------------------------

_CITYU_HONORIFIC = re.compile(r'^(?:prof(?:essor)?|dr|mr|ms|mrs|miss|ir)\.?\s+', re.I)
_CJK = re.compile(r'[⺀-鿿豈-﫿＀-￯()（）]+')


def cityu_staff_profile(html):
    """CityU staff profile (www6.cityu.edu.hk/stfprofile/<id>.htm and www.cs.cityu.edu.hk/profile/<id>.html, 2016-2019 template): the page's <h1> is the
    person ('Prof. JIA Xiaohua (CJK)', 'Prof LI, Qing CJK'), the first <h2> after it the title ('Head & Chair Professor of CS', 'Professor'). The honorific and
    the Chinese characters are dropped. A printed family-first form remains verbatim; profile_evidence opts into the explicit uppercase-family marker when matching this format. The Contact Information
    block, the research text and the publications are never read."""
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup(['script', 'style']):
        tag.decompose()
    h1 = soup.find('h1')
    if h1 is None:
        return None
    name = squash(_CJK.sub(' ', _CITYU_HONORIFIC.sub('', squash(h1.get_text(' '))))).strip()
    h2 = h1.find_next('h2')
    title = squash(h2.get_text(' ')) if h2 is not None else ''
    if not name or not title or re.match(r'(?i)contact', title):
        return None
    return dict(name_listed=name, titles=[title])


FORMATS['cityu_staff_profile'] = cityu_staff_profile


# ---- UMN (append new schools' formats below) ------------------------------------------------------------------------------------------

UMN_RANK = re.compile(r'\b((?:Assistant |Associate |Adjunct |Emeritus |Distinguished |McKnight |Regents |University |Senior |Research )*'
                      r'(?:Professor|Lecturer|Instructor)(?: Emerit\w+)?)\b', re.I)


def umn_personal_profile(html):
    """UMN CS&E personal pages (www-users.cs.umn.edu/~<id>/, 2016-2020 rosters link them as 'Homepage'): the page's own <h1> or <title> names the
    person; the title is the first Professor/Lecturer/Instructor phrase within the first 400 characters of the visible text (these pages open with
    'Name Professor interests: ...'). Contact lines (email, office, address, phone) are never read: the title is cut before them. Anything less
    returns None."""
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup(['script', 'style', 'template', 'noscript', 'nav', 'footer', 'header']):
        tag.decompose()
    h1 = soup.find('h1')
    name = squash(h1.get_text(' ')) if h1 is not None else ''
    if not name and soup.title is not None:
        name = squash(re.split(r'\s[-|–]\s|,', soup.title.get_text(' '))[0])
    name = re.sub(r"(?i)[’']s\s+(?:home\s*page|web\s*(?:page|site)|page)\b.*$|^(?:home\s*page|welcome)\s+(?:of|to)\s+|^(?:prof(?:essor)?|dr)\.?\s+", '', name).strip()
    head = squash(soup.get_text(' '))[:400]
    m = UMN_RANK.search(head)
    if not name or not m or len(name.split()) > 5:
        return None
    return dict(name_listed=name, titles=[squash(m.group(0))[:160]])


FORMATS['umn_personal_profile'] = umn_personal_profile


# ---- UCSC (append new schools' formats below) -----------------------------------------------------------------------------------------

def ucsc_soe_profile(html):
    """UCSC Baskin School profile (www.soe.ucsc.edu/people/<id>, Drupal 7, 2016-2021): the page's <h1> is the person, the `Title` form item
    (div#edit-title) the title line ('Assistant Professor, Computer Science and Engineering'). The e-mail, office, phone, research, publication
    and student blocks are never read."""
    soup = BeautifulSoup(html, 'html.parser')
    h1 = soup.find('h1')
    box = soup.find(id='edit-title')
    if h1 is None or box is None:
        return None
    name = squash(h1.get_text(' '))
    titles = [squash(li.get_text(' ')) for li in box.find_all('li')]
    return dict(name_listed=name, titles=[t for t in titles if t]) if name and any(titles) else None


FORMATS['ucsc_soe_profile'] = ucsc_soe_profile
