"""Faculty-listing page formats: HTML -> person entries (name as listed, titles, homepage), for tools/listing_rows.py.

A format is a function html -> [dict(name_listed, titles, homepage)] registered in FORMATS with a detector. A charter
listing slot may name its format (`format = "..."`); otherwise the first detector that matches the page is used. A new
school whose pages match no format adds one function here (with a fixture test), never a school-specific script.
Contact details on the page (email, phone, office) are never returned.

formats
  eecs_table   Michigan EECS site 2016-2019 (eecs.umich.edu/eecs/faculty/{cse,ece}faculty.html): one table row per person,
               the name in a bold span inside the homepage link ('Abernethy, Jacob'), the titles as <br>-separated lines
               up to '<b>Division:</b>'
  eecs_wp      Michigan EECS WordPress 2019-2026 (cse/ece.engin.umich.edu people pages): div.eecs_person_wrapper, the
               name in <h4> ('Ackerman, Mark S.'; from 2025 <p class=eecs_person_name>), each title in span.person_title_section (several titles may share one
               span, '; '-separated), the homepage as a.person_web
  uc_cs_table  UChicago CS Drupal site 2016-2018 (www.cs.uchicago.edu/directories/table/{faculty,Other-Academic-Appointments}): tr.odd/even, name in
               the first cell, the titles as <br>-separated lines of the second up to 'Research Interests:', the homepage as the 'Personal website' link
  uc_people_li UChicago CS 2018-2022 (people/faculty/) and Statistics 2019- (stat.uchicago.edu/people/): li.mix, the class tokens name the group
               (only 'faculty'-bearing tokens are kept: Statistics lists students, staff and visitors on the same page), name in h3 (a link or
               span), title in <small> or <b>, the department profile as `profile`
  uc_card      UChicago CS WordPress 2022- (people/uchicago-faculty/...): div.card--person, h3.card__title, div.card__position, a.card__url (profile)
  galton_cells Statistics 2016-2019 (galton.uchicago.edu/people/faculty.shtml, emeriti.shtml): table cells with <a href="/faculty/x.shtml"><strong>Name</strong></a>,
               then a span with a script-written email (dropped), 'Office: ...' (dropped) and the title lines
  ttic_media   TTIC 2017- (www.ttic.edu/faculty/): div.media-body, h2.media-heading name, h3 title(s), the 'Home Page' link
  ttic_table   TTIC 2016-2017 (www.ttic.edu/faculty.php): <td><strong>Name</strong>, Title<br />, the 'Home Page' link
  gt_people    Georgia Tech College of Computing Drupal 7 sites 2016-2023 (scs/ic/cse.gatech.edu people/faculty): div.gt-person-box, name in h4.name.fn, the
               titles ';'-separated in div.gt-people-content up to the first <br> (Research Areas and the e-mail link are dropped). 2016 captures are page 1 of 4
  gt_card      Georgia Tech Drupal 9 sites 2023- (scs/ic/cse/scp, ECE-style profile-card): h4.card-block__title name, h6.card-block__subtitle title(s). IC and CSE
               list everyone on one page; SCS and SCP page it 12 per page (?page=N), so a capture is partial there
  ece_old      Georgia Tech ECE 2016-2023-03 (www.ece.gatech.edu/faculty-staff-directory): div.field-full-name link, div.field-jobtitle
  ece_new      Georgia Tech ECE 2023-04- (ece.gatech.edu/directory): field-person-name item and field-person-official-job-title item; paged (partial)
  isye_old     Georgia Tech ISyE 2016-2023 (www.isye.gatech.edu/people): h4.name link, div.field-content under field-emp-title; every category of person
  isye_card    Georgia Tech ISyE 2023- (www.isye.gatech.edu/people/faculty): div.person-name link, div.person-type
  wu_teaser    WashU McKelvey School of Engineering sites 2023/24- (cse/ese/bme.washu.edu/faculty-research/directory.html): article.faculty-directory__teaser,
               h3.faculty-directory__teaser-name, p.faculty-directory__teaser-title, the profile on engineering.washu.edu as the link (data-shortdept names the department)
  uw_allen_cards   UW Paul G. Allen School 2025- (www.cs.washington.edu/people/{faculty-members,emeritus,adjunct}/): Elementor cards, p.elementor-heading-title; the name is the
               link labelled "Read the bio for ..." (the profile), the following heading paragraphs are the title(s) and, for adjuncts, the home unit (kept as a title line)
  uw_ece_staff UW ECE WordPress (www.ece.uw.edu/people/faculty/): div.stafftemplate--entry, span.stafftemplate--name (link), span.stafftemplate--title; interests, office, phone and
               e-mail spans are dropped
  uw_ischool_card UW Information School Drupal (ischool.uw.edu/people/faculty): article.card, h2 link name, p.small em title; ONE page lists every group (data-type: faculty,
               visitingguest, phd, staff, ...), kept as `division`; a rank still needs the title
  uw_amath_directory UW Applied Mathematics Drupal (amath.washington.edu/people/faculty): h2.directory-item__name link, strong.directory-item__title ('<br>'-separated lines)
  uw_hcde_columns UW HCDE Drupal (www.hcde.washington.edu/faculty): div.column holding h2 > a > strong name and the <p> title that follows
"""

import html as H
import json
import re
from bs4 import BeautifulSoup, Comment
from urllib.parse import urljoin, urlsplit

TAG = re.compile(r'<[^>]+>')


def clean(s):
    s = re.sub(r'<script.*?</script>', ' ', s, flags=re.S | re.I)
    return ' '.join(H.unescape(TAG.sub(' ', s)).split())


def illinois_campus_faculty(h):
    """Campus-wide Illinois faculty listing, preserving unit and source userid.

    A person can occur in several units. Keep each source occurrence; the
    directory userid supports cross-checking without merging people by name.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for group in soup.select('ul.faculty-list'):
        heading = group.find_previous(['h2', 'h3'])
        unit = clean(str(heading)) if heading else ''
        for row in group.find_all('li', recursive=False):
            link = row.find('a', href=True)
            title = row.select_one('.notes, .ws-a-z-notes')
            if not link or not title:
                continue
            name, role = clean(str(link)), clean(str(title))
            if not name or not role:
                continue
            from urllib.parse import parse_qs
            userid = parse_qs(urlsplit(link['href']).query).get('netID', [''])[0].split('@')[0]
            out.append(dict(name_listed=name, titles=[role], profile=link['href'],
                            division=unit, source_key=userid, quote_parts=[name, role]))
    return out


def illinois_directory_cards(h, categories=None):
    """Illinois directory cards, with category supplied by the reviewed listing slot.

    Use the separate school/affiliate/emeritus pages: numeric CSS categories on
    the combined directory do not establish a person's appointment category.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.directory-list .item.person'):
        if categories is not None and not categories.intersection(card.get('class', [])):
            continue
        name = card.select_one('.details .name a[href]')
        title = card.select_one('.details .title')
        if not name or not title:
            continue
        listed, text = clean(str(name)), clean(str(title))
        if not listed or not text:
            continue
        out.append(dict(name_listed=listed, titles=[text], profile=name['href']))
    return out


def stanford_cs_legacy(h):
    """Unpaged CS directory tables: names and faculty categories, without contacts.

    The section heading supplies a category, not an individual professor rank.
    Some faculty have no link; their printed first-cell name still counts.
    """
    soup = BeautifulSoup(h, 'html.parser')
    categories = {'Regular Faculty', 'Lecturers', 'Emeritus Faculty',
                  'Courtesy Faculty', 'Adjunct Faculty', 'Visiting and Acting Faculty'}
    out = []
    for table in soup.select('table'):
        heading = table.find_previous(['h1', 'h2', 'h3', 'h4'])
        category = clean(heading.get_text(' ', strip=True)) if heading else ''
        if category not in categories:
            continue
        for tr in table.select('tr'):
            cells = tr.find_all('td', recursive=False)
            if len(cells) != 4:
                continue
            name = clean(cells[0].get_text(' ', strip=True))
            if not name:
                continue
            link = cells[0].select_one('a[href]')
            out.append(dict(name_listed=name, titles=[], division=category,
                            homepage=link['href'] if link else None))
    return out


def ucsd_cse_cards(h):
    """UC San Diego CSE faculty-profiles page (Drupal 8, 2017-2026): section headings with name cards, no per-person rank.

    The heading ('Faculty', 'Emeritus', 'Adjunct', 'Affiliated', 'Lecturer', 'Researcher', 'Continuing Lecturer') is the only category the page prints,
    so it is the title; the quote is the card name plus that heading (verbatim excerpts). Leadership repeats faculty and 'Alumni' lists
    former members (not an appointment), so both are skipped. 2020-era pages put the name in <h4>, 2024-era pages in <p><strong>.
    """
    soup = BeautifulSoup(h, 'html.parser')
    keep = {'Full': 'Faculty', 'Faculty': 'Faculty', 'Adjunct': 'Adjunct', 'Lecturer': 'Lecturer', 'Lecturers': 'Lecturer', 'Emeritus': 'Emeritus',
            'Emeritus Faculty': 'Emeritus', 'Affiliated': 'Affiliated', 'Researcher': 'Researcher', 'Researchers': 'Researcher',
            'Continuing Lecturer': 'Continuing Lecturer', 'Continuing Lecturers': 'Continuing Lecturer'}
    out, seen, heading, label = [], set(), None, None
    for el in soup.find_all(['h3', 'a']):
        if el.name == 'h3':
            heading = clean(el.get_text(' ', strip=True))
            label = keep.get(heading)
            continue
        href = el.get('href') or ''
        if not re.search(r'/people/faculty-profiles/[a-z0-9-]+/?$', href) or label is None:
            continue
        nm = el.find(['h4', 'h5', 'strong'])
        name = clean(nm.get_text(' ', strip=True)) if nm else ''
        if not name or (label, href) in seen:
            continue
        seen.add((label, href))
        out.append(dict(name_listed=name, titles=[heading], profile=href, homepage=None, division=None, quote_parts=[name, heading]))
    return out


def ucsd_cse_info_cols(h):
    """UC San Diego CSE faculty page, 2017H2-2019 (Drupal 8 'faculty__info__col' blocks): name in <h2>, then the printed title.

    Contact lines (e-mail, phone, office) follow the title in the same block and are never kept.
    Faculty Alumni is historical employment, not an appointment in the capture year.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for col in soup.select('div.faculty__info__col'):
        section = col.find_previous(lambda t: t.name in ('h2', 'h3') and 'block-title' in (t.get('class') or []))
        if section and re.fullmatch(r'Faculty Alumni|Alumni|Former Faculty', clean(section.get_text(' ', strip=True)), re.I):
            continue
        h2 = col.find('h2')
        if h2 is None:
            continue
        name = clean(h2.get_text(' ', strip=True))
        link = h2.find_parent('a', href=True)
        title = ''
        for node in h2.find_parent('a').next_siblings if h2.find_parent('a') else h2.next_siblings:
            if getattr(node, 'name', None) == 'br':
                break
            if isinstance(node, str) and node.strip():
                title = clean(node)
                break
        if not name or not title:
            continue
        out.append(dict(name_listed=name, titles=[title], profile=None, homepage=link['href'] if link else None, division=None))
    return out


def ucsd_jacobs_findprofile(h):
    """Jacobs School faculty search results (findprofile.sfe?department=<code>, 2016-2017): one table row per person.

    The name is 'Last, First M.'; each <p class=profiledept> holds one appointment, 'Title , UNIT' (printed units: CSE, Calit2, ...).
    Expertise text and contact details are not kept.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table#faclist tr'):
        a = tr.select_one('p[style*="bold"] a[href]')
        if a is None:
            continue
        titles = [clean(p.get_text(' ', strip=True)) for p in tr.select('span.profiledept p')]
        titles = [t for t in titles if t]
        if not titles:
            continue
        out.append(dict(name_listed=clean(a.get_text(' ', strip=True)), titles=titles, profile=a['href'], homepage=None, division=None))
    return out


def stanford_cs_cards(h):
    """CS Faculty by Name: all faculty categories, with each card's written title."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('li'):
        name = li.select_one('.views-field-title h3')
        title = li.select_one('.views-field-su-person-short-title .field-content')
        if name is None or title is None:
            continue
        link = name.find_parent('a', href=True)
        out.append(dict(name_listed=clean(name.get_text(' ', strip=True)),
                        titles=[clean(title.get_text(' ', strip=True))],
                        profile='https://www.cs.stanford.edu' + link['href'] if link and link['href'].startswith('/') else link['href'] if link else None,
                        homepage=None, division=None))
    for card in soup.select('.su-card__contents'):
        name, title = card.select_one('h3 a[href]'), card.select_one('.su-person-short-title')
        if name is not None and title is not None:
            out.append(dict(name_listed=clean(name.get_text(' ', strip=True)),
                            titles=[clean(title.get_text(' ', strip=True))],
                            profile='https://www.cs.stanford.edu' + name['href'] if name['href'].startswith('/') else name['href'], homepage=None, division=None))
    return out


def stanford_ee_cards(h):
    """EE directory cards; administrators alongside faculty are excluded."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for heading in soup.select('h3.description, h3.orglist__display-name'):
        link, title = heading.select_one('a[href]'), heading.select_one('small')
        if link is None or title is None:
            continue
        role = clean(title.get_text(' ', strip=True))
        if not re.search(r'Professor|Faculty|Lecturer|Emerit', role, re.I):
            continue
        out.append(dict(name_listed=clean(link.get_text(' ', strip=True)),
                        titles=[role], profile=link['href'], homepage=None, division=None))
    return out


def stanford_ee_bulletin(h):
    """Official EE Bulletin faculty paragraphs, including courtesy and emeriti.

    Keep the full faculty paragraph as the quote so each printed rank is sourced
    together with its names. Administrative committee paragraphs are excluded.
    A name's asterisk denotes recall, not another person or an inferred rank.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for p in soup.select('#facultytextcontainer > p'):
        first = p.find('em')
        if first is None:
            continue
        label = clean(first.get_text(' ', strip=True))
        if not re.match(r'^(?:Emeriti|(?:Courtesy |Adjunct |Visiting |Consulting )?(?:Associate |Assistant )?Professors?|Lecturers)\b', label):
            continue
        emeriti = label.startswith('Emeriti')
        text = clean(p.get_text(' ', strip=True))[len(label):]
        text = re.sub(r'\s*\(deceased[^)]*\)', '', text, flags=re.I)
        text = re.sub(r'\(\s*\*Recalled to active duty\s*\)', '', text)
        sections = re.split(r';\s*\(\s*(Associate Professors?|Professors,\s*Research)\s*\)\s*', text) if emeriti else [text]
        for pos in range(0, len(sections), 2):
            role = label if pos == 0 else sections[pos - 1]
            for token in sections[pos].split(','):
                name = token.strip(' *;():\u00a0')
                if not name or len(name.split()) < 2:
                    continue
                out.append(dict(name_listed=name, titles=([label, role] if emeriti and role != label else [role]),
                                homepage=None, division='Emeriti' if emeriti else None, quote_raw=str(p)))
    return out


def berkeley_eecs_faculty(h):
    """Berkeley EECS's old table and later unpaged media faculty lists."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('tr'):
        link = tr.select_one('strong a[href*="/Faculty/Homepages/"]')
        if not link:
            continue
        cell = link.find_parent('td')
        if not cell:
            continue
        text = list(cell.stripped_strings)
        if len(text) < 2 or text[0] != link.get_text(' ', strip=True):
            continue
        title = text[1]
        if not re.search(r'Professor|Lecturer|Faculty', title, re.I):
            continue
        out.append(dict(name_listed=text[0], titles=[title], homepage=None,
                        division=None, profile=link['href']))
    for card in soup.select('div.media, div.cc-image-list__item'):
        head = card.select_one('h3.media-heading a[href], div.cc-image-list__item__content h3 a[href]')
        role = card.select_one('div.media-body p strong, div.cc-image-list__item__content p strong')
        if not head or not role:
            continue
        name = head.get_text(' ', strip=True)
        title = role.get_text(' ', strip=True)
        if name and re.search(r'Professor|Lecturer|Faculty', title, re.I):
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=head['href']))
    return out


def berkeley_eecs_directory(h):
    """2018 unpaged EECS directory: retain only explicitly labelled faculty roles."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table.eecs-static-table tbody tr'):
        cells = tr.find_all('td', recursive=False)
        if len(cells) != 7:
            continue
        status = cells[4].get_text(' ', strip=True)
        if status not in ('Faculty', 'Lecturer', 'Professor in Residence'):
            continue
        name = cells[0].get_text(' ', strip=True)
        link = cells[0].select_one('a[href]')
        if name:
            out.append(dict(name_listed=name, titles=[status], quote_parts=[name, status], homepage=None,
                            division=cells[5].get_text(' ', strip=True),
                            profile=link['href'] if link else None))
    return out


def _literal_named_references(h):
    """Keep punctuation in references HTML leaves literal, e.g. &Technology;."""
    return re.sub(r'&[A-Za-z][A-Za-z0-9]*;',
                  lambda m: '&amp;' + m[0][1:] if H.unescape(m[0]) == m[0] else m[0], h)


def _mit_inline_role(node):
    """Preserve real inline spacing; a closing span does not add a space."""
    for br in node.find_all('br'):
        br.replace_with('\n')
    return ' '.join(node.get_text('', strip=False).split())


def mit_csail_pi(h):
    """CSAIL PI roster: old JSON, Drupal cards, or complete Solr response."""
    try:
        data = json.loads(h)
    except (ValueError, TypeError):
        # The 2016–2017 Exhibit endpoint has one trailing comma after its last
        # item. Preserve every field and remove only that final separator.
        try:
            data = json.loads(re.sub(r',\s*\]\s*}', ']}', h))
        except (ValueError, TypeError):
            data = None
    if isinstance(data, dict):
        if isinstance(data.get('items'), list):
            return [dict(name_listed=x['label'], titles=[x['position']], homepage=None,
                         division=None, profile=x.get('url'))
                    for x in data['items'] if x.get('label') and x.get('position')]
        response = data.get('response') or {}
        docs = response.get('docs') or []
        if response.get('numFound') != len(docs):
            return []  # A truncated Solr page cannot establish full-year coverage.
        return [dict(name_listed=' '.join(x['ss_title'].split()), titles=[x['ss_field_title']], homepage=None,
                     division=x.get('ss_name'), profile=x.get('ss_url'))
                for x in docs if x.get('ss_title') and x.get('ss_field_title')]
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.info-block'):
        link = card.select_one('h2.card-heading')
        profile = link.find_parent('a', href=True) if link else None
        title = card.select_one('.field--name-field-title')
        if not link or not title:
            continue
        name = link.get_text(' ', strip=True)
        role = _mit_inline_role(title)
        if name and role:
            shown = ' '.join(name.split())
            out.append(dict(name_listed=name, quote_name=shown, quote_parts=[shown, role], titles=[role], homepage=None,
                            division=None, profile=profile['href'] if profile else None))
    return out


def nus_cs_legacy_tables(h):
    """Old NUS CS faculty tables, excluding administrators and research assistants."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for table in soup.select('table'):
        head = table.select_one('tr')
        if not head or not re.search(r'\bName\s+Designation\b', head.get_text(' ', strip=True)):
            continue
        for tr in table.select('tr')[1:]:
            cells = tr.find_all('td', recursive=False)
            if len(cells) < 2:
                continue
            name = ' '.join(cells[0].get_text(' ', strip=True).split())
            title = ' '.join(cells[1].get_text(' ', strip=True).split())
            if not re.search(r'\b(?:Professor|Lecturer|Instructor)\b', title, re.I):
                continue
            link = cells[0].select_one('a[href]')
            if name and title:
                out.append(dict(name_listed=name, titles=[title], homepage=None,
                                division=None, profile=link['href'] if link else None))
    return out


def nus_cs_inline_roster(h):
    """NUS CS page's source-embedded faculty arrays; receipts quote the raw source code."""
    out, seen = [], set()
    for suffix in ('', '_research', '_teaching', '_adjunct', '_courtesy'):
        block = re.search(r'\$scope\.allStaffs' + suffix + r'\s*=\s*\[(.*?)\n\s*\];', h, re.S)
        if not block:
            continue
        body = block.group(1)
        pat = re.compile(r'\{\s*name:\s*"(?P<name>(?:\\.|[^"\\])*)"\s*,\s*title:\s*"(?P<title>(?:\\.|[^"\\])*)"', re.S)
        matches = list(pat.finditer(body))
        for i, m in enumerate(matches):
            name = H.unescape(m.group('name')).strip()
            title = H.unescape(m.group('title')).strip()
            if not name or not re.search(r'\b(?:Professor|Lecturer|Instructor)\b', title, re.I):
                continue
            segment = body[m.end():matches[i + 1].start() if i + 1 < len(matches) else len(body)]
            dept = re.search(r'\bDept:\s*"([^"]+)"', segment)
            if dept and dept.group(1) != '252':
                continue
            bio = re.search(r'\bBio:\s*"([^"\\]*)"', segment)
            key = (name, title)
            if key in seen:
                continue
            seen.add(key)
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=bio.group(1) if bio else None,
                            quote_raw=m.group(0)))
    return out


def nus_cs_any(h):
    return nus_cs_inline_roster(h) if '$scope.allStaffs' in h else nus_cs_legacy_tables(h)


def cuhk_cse_faculty_table(h):
    """CUHK CSE's faculty table: preserve the printed name, position and profile."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table.foo-table tr'):
        cells = tr.find_all('td', recursive=False)
        if len(cells) < 6:
            continue
        name = ' '.join(cells[1].get_text(' ', strip=True).split())
        title = ' '.join(cells[5].get_text(' ', strip=True).split())
        profile = cells[1].select_one('a[href]')
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=profile['href'] if profile else None))
    return out


def cuhk_erg_cse_directory(h):
    """Engineering faculty index, restricted to its CSE department label."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.view-content .people-wrap'):
        department = card.select_one('.people-dept-wrap')
        name_el = card.select_one('.people-name-wrap')
        title_el = card.select_one('.people-title-wrap')
        if not department or not name_el or not title_el:
            continue
        dept = ' '.join(department.get_text(' ', strip=True).split())
        if dept not in {'Computer Science and Engineering', 'Computer Science & Engineering'}:
            continue
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        title = ' '.join(title_el.get_text(' ', strip=True).split())
        link = card.select_one('.people-website a[href]')
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=link['href'] if link else None,
                            quote_parts=[name, title]))
    return out


def cuhk_cse_profile_cards(h):
    """The complete 2018 CSE faculty page: one named card and position per person."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.facultyppl-container .people-list-item'):
        name_el = card.select_one('h3')
        title_el = card.select_one('.field-value.position')
        if not name_el or not title_el:
            continue
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        title = ' '.join(title_el.get_text(' ', strip=True).split())
        profile = name_el.find_parent('a', href=True)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=profile['href'] if profile else None))
    return out


def cuhk_cse_any(h):
    """One charter slot spans the Engineering directory and CSE's historical layouts."""
    if 'people-dept-wrap' in h:
        return cuhk_erg_cse_directory(h)
    if 'facultyppl-container' in h:
        return cuhk_cse_profile_cards(h)
    return cuhk_cse_faculty_table(h)


def ustc_cs_cards(h):
    """USTC CS rank pages: the heading is the appointment title, each news card is one person."""
    soup = BeautifulSoup(h, 'html.parser')
    heading = soup.select_one('li.col_title h2')
    title = heading.get_text(' ', strip=True) if heading else ''
    if not title:
        return []
    out = []
    for card in soup.select('.col_news_list.listcon li.news'):
        link = card.select_one('.news_title a[href]')
        if not link:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        if name:
            out.append(dict(name_listed=name, titles=[title], homepage=None, division=None,
                            profile=link['href'], quote_parts=[name, title]))
    return out


def uestc_college_teachers(h):
    """UESTC college-specific faculty cards; one of PAGENUM's roster pages."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.ex_img > ul > li'):
        link = card.select_one('h2 a[href]')
        title = card.select_one('span > p')
        if not link or not title:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = ' '.join(title.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], homepage=None,
                            division=None, profile=link['href']))
    return out


def pku_cs_cards(h):
    """PKU School of Computer Science 教研系列 (2023-09- cs.pku.edu.cn/szdw/jyxl/amz/ALL.htm): `ul.list15 li` cards, `h3 big` the name, `p` lines
    `职称：...` (title), `研究所：...` (institute). The ALL page lists every name on one page."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul.list15 li'):
        big = li.select_one('h3 big')
        if not big:
            continue
        a = li.find('a', href=True)
        name = re.sub(r'[\s\u3000]+', '', big.get_text())
        fields = {}
        for p in li.select('p'):
            m = re.match(r'\s*(职称|研究所)[：:]\s*(.+)', p.get_text(' ', strip=True))
            if m:
                fields[m.group(1)] = ' '.join(m.group(2).split())
        if name and fields.get('职称'):
            out.append(dict(name_listed=name, quote_name=' '.join(big.get_text().split()), titles=[fields['职称']], profile=a['href'] if a else None,
                            homepage=None, division=fields.get('研究所')))
    return out


def pku_cs_namelist(h):
    """PKU Department of Computer Science and Technology 教研系列 (2020-2023 cs.pku.edu.cn/szdw1/jyxl.htm and its letter pages): `ul#teachernamelist li`
    with `h4 a` the name, then two `p` lines, the title and the institute."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul#teachernamelist li'):
        a = li.select_one('h4 a')
        ps = [' '.join(p.get_text(' ', strip=True).split()) for p in li.select('.txt p')]
        if not a or not ps:
            continue
        name = re.sub(r'[\s\u3000]+', '', a.get_text())
        if name:
            out.append(dict(name_listed=name, quote_name=' '.join(a.get_text().split()), titles=[ps[0]], profile=a['href'], homepage=None,
                            division=ps[1] if len(ps) > 1 else None))
    return out


def uestc_scse_bands(h):
    """UESTC School of Computer Science and Engineering 师资介绍 (www.scse.uestc.edu.cn/sz.jsp?urltype=tree.TreeTempUrl&wbtreeid=1081, 2019-2020): `div.list`
    blocks, `.listHead span` the professional-title band printed (正高, 副高, 中级及以下) and `.listBody a` one link per teacher. The band is the title as printed."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for blk in soup.select('div.list'):
        head = blk.select_one('.listHead span')
        band = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
        if not band:
            continue
        for a in blk.select('.listBody a[href]'):
            name = re.sub(r'[\s\u3000]+', '', a.get_text())
            if name:
                out.append(dict(name_listed=name, quote_name=' '.join(a.get_text().split()), titles=[band], profile=a['href'], homepage=None, division=None))
    return out


def hit_cs_current_table(h):
    """HIT Faculty of Computing roster: only its explicitly headed CS school."""
    soup = BeautifulSoup(h, 'html.parser')
    heading = soup.find(string=lambda text: text and text.strip() == '计算机科学与技术学院')
    table = heading.find_next('table') if heading else None
    if table is None:
        return []
    out = []
    group = None
    for row in table.select('tr'):
        cells = row.find_all('td', recursive=False)
        if len(cells) == 1 and int(cells[0].get('colspan', 1)) > 1:
            group = ' '.join(cells[0].get_text(' ', strip=True).split())
            continue
        for cell in cells:
            if int(cell.get('colspan', 1)) > 1:
                continue
            name = ' '.join(cell.get_text('', strip=False).split())
            if name:
                out.append(dict(name_listed=name, titles=['教师'], homepage=None,
                                division=group, profile=None))
    return out


def hit_teacher_list(h):
    """HIT's 2018 Webplus all-teacher directory, one page of its six-page list.

    The directory identifies people as teachers but does not print an
    individual academic rank. Dates alongside names are article dates.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('#wp_news_w6 .wp_article_list_table tr'):
        link = next((a for cell in row.find_all('td', recursive=False)
                     if (a := cell.find('a', href=True, title=True, recursive=False))), None)
        if not link:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        if name and name == link.get('title', '').strip():
            out.append(dict(name_listed=name, titles=['教师'], homepage=None,
                            division=None, profile=link['href']))
    return out


def princeton_cs_faculty(h):
    """Princeton CS's unpaged faculty directory, preserving printed titles."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('.people-facstaff .person'):
        name_field = row.select_one('h2.person-name')
        link = name_field.select_one('a[href]') if name_field else None
        title = row.select_one('.person-title')
        if not name_field or not title:
            continue
        name = ' '.join((link or name_field).get_text(' ', strip=True).split())
        rank = ' '.join(title.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], homepage=None,
                            division=None, profile=link['href'] if link else None))
    for row in soup.select('.custom_card__container.people li.custom_card'):
        link = row.select_one('h3.custom_card__heading a[href]')
        title = row.select_one('.custom_card__snippet .position, .custom_card__snippet .title')
        if not link or not title:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = ' '.join(title.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], homepage=None,
                            division=None, profile=link['href']))
    return out


def mit_eecs_legacy_faculty(h):
    """EECS Faculty & Advisors, 2016–2021 Drupal directory."""
    # html.parser drops the semicolon of an unknown entity such as
    # '&Technology;'. A browser and our original-source text reader retain it.
    # Escape only references HTML's own decoder leaves completely unchanged.
    soup = BeautifulSoup(_literal_named_references(h), 'html.parser')
    out = []
    for row in soup.select('ul.faculty-list > li.views-row'):
        name_field = row.select_one('.views-field-title .card-title')
        link = name_field.select_one('a[href]') if name_field else None
        title = row.select_one('.views-field-field-person-title')
        if not name_field or not title:
            continue
        name = ' '.join(name_field.get_text(' ', strip=True).split())
        rank = ' '.join(title.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], quote_parts=[name, rank], homepage=None,
                            division=None, profile=link['href'] if link else None))
    return out


def mit_eecs_faculty_cards(h):
    """EECS faculty-only role page after the 2021 site redesign."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.facetwp-template .people-entry'):
        link = card.select_one('h5 a[href]')
        title = card.find('p', recursive=False)
        if not link or not title:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = _mit_inline_role(title)
        if name and rank:
            out.append(dict(name_listed=name, quote_parts=[name, rank], titles=[rank], homepage=None,
                            division=None, profile=link['href']))
    return out


def whu_cs_legacy(h):
    """2016–2018 Wuhan CS directory: named records with one printed rank."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('.j_name_num dd.j_name'):
        link = row.select_one('.name a[href]')
        rank = row.select_one('.job_name')
        if not link or not rank:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        title = ' '.join(rank.get_text(' ', strip=True).split())
        # The source also embeds empty templates and ambiguous composite
        # ranks ("教授,副教授,讲师"); neither establishes one appointment.
        if name and title in {'教授', '副教授', '讲师'}:
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=link['href']))
    return out


def whu_cs_zrjs(h):
    """2022+ Wuhan CS full-time faculty rows, excluding navigation and sex fields."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('.teacher-list-item ul.li-xinxi li'):
        link = row.select_one('.name a[href]')
        rank = row.select_one('.zhichen')
        if not link or not rank:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        title = ' '.join(rank.get_text(' ', strip=True).split())
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=link['href']))
    return out


def whu_cs_talents(h):
    """Wuhan CS high-level talents: named cards and their printed rank."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.talent-item li a[href]'):
        name_el, rank = card.select_one('.title'), card.select_one('.technical')
        if not name_el or not rank:
            continue
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        title = ' '.join(rank.get_text(' ', strip=True).split())
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            division=None, profile=card['href']))
    return out


def whu_cs_emeritus(h):
    """Retired-faculty list; the page heading supplies the role category."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for link in soup.select('.teacher-list.honored .teacher-list-item li a'):
        name = ' '.join(link.get_text(' ', strip=True).split())
        if name:
            out.append(dict(name_listed=name, titles=['退休教师'], homepage=None,
                            division=None, profile=None))
    return out


def seu_department_faculty(h):
    """SEU's embedded teachers-by-department tables; exclude staff and lab admin tables."""
    soup = BeautifulSoup(h, 'html.parser')
    tables = soup.select('.desktop-view table') or soup.select('.wp_articlecontent table')[:3]
    academic = {'计算机科学系', '计算机工程系', '影像科学与技术系'}
    legacy = not tables
    if legacy:
        tables = [table for table in soup.select('table.table-name')
                  if table.find_previous('h2') and clean(table.find_previous('h2').get_text(' ', strip=True)) in academic]
    out, seen = [], set()
    for table in tables:
        heading = table.find_previous('h2')
        division = clean(heading.get_text(' ', strip=True)) if heading else None
        if division in {'学院机关', '计算中心'}:
            continue
        for cell in table.select('td'):
            if cell.find('table'):
                continue
            name = clean(cell.get_text())
            link = cell.select_one('a[href]')
            profile = link['href'] if link else None
            if legacy and profile and profile.startswith('/'):
                profile = 'http://cse.seu.edu.cn' + profile
            if not name or (profile is not None and (name, profile) in seen):
                continue
            seen.add((name, profile))
            # The source certifies a teacher in one of the three academic
            # departments, but does not print a professor/lecturer rank.
            out.append(dict(name_listed=name, titles=['教师'], homepage=None,
                            division=division if division in academic else None, profile=profile,
                            quote_parts=[name, '教师按系别'] + ([division] if division in academic else [])))
    return out


def utaustin_cs_people(h):
    """UT Austin CS Drupal faculty/researcher cards, with the listed appointment title."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.views-row, .faculty-and-researchers'):
        link = card.select_one('.views-field-title a[href^="/people/faculty-researchers/"]')
        title = card.select_one('.views-field-field-contact-faculty-title .field-content')
        if not link or not title:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = ' '.join(title.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], homepage=None,
                            division=None, profile=link['href']))
    for card in soup.select('.node-facstaff-directory-page'):
        link = card.select_one('.field-name-title a[href^="/people/faculty-researchers/"]')
        title = card.select_one('.field-name-field-faculty-title .field-item, '
                                '.field-name-field-contact-faculty-title .field-item')
        if not link or not title:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = ' '.join(title.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], homepage=None,
                            division=None, profile=link['href']))
    return out


def purdue_cs_people(h):
    """Purdue CS faculty cards with source-stated role and profile URL."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.people-item'):
        link = card.select_one('.people-name a[href]')
        title = card.select_one('.people-title')
        if not link or not title:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        role = ' '.join(title.get_text(' ', strip=True).split())
        if name and role:
            out.append(dict(name_listed=name, titles=[role], homepage=None,
                            division=None, profile=link['href']))
    if not out:
        for tr in soup.select('table.directory tr'):
            cells = tr.find_all('td', recursive=False)
            if len(cells) < 2:
                continue
            name = ' '.join(cells[0].get_text(' ', strip=True).split())
            role = ' '.join(cells[1].get_text(' ', strip=True).split())
            profile = tr.select_one('a[href*="/people/faculty/"]')
            if name and role:
                out.append(dict(name_listed=name, titles=[role], homepage=None,
                                division=None, profile=profile['href'] if profile else None))
    return out


def utaustin_cs_faculty_legacy(h):
    """The older UT Austin CS /faculty directory exposes names, ranks and profile links."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.views-row'):
        block = card.select_one('.views-field-nothing .field-content')
        name_el = block.select_one('.prof-name') if block else None
        profile = card.select_one('.views-field-view-user a[href^="/directory/"]')
        fixed_title = card.select_one('.views-field-field-user-title .field-content')
        if name_el is None and profile is None:
            profile = card.select_one('.views-field-nothing strong a[href^="/directory/"]')
            name_el = profile.parent if profile else None
        elif name_el is not None:
            profile = block.select_one('a[href^="/directory/"]')
        if not name_el and not profile:
            continue
        name = ' '.join((name_el or profile).get_text(' ', strip=True).split())
        if fixed_title:
            title = ' '.join(fixed_title.get_text(' ', strip=True).split())
        else:
            title_parts = []
            for node in name_el.next_siblings:
                if getattr(node, 'name', None) == 'br' and title_parts:
                    break
                if getattr(node, 'name', None) != 'br':
                    part = node.get_text(' ', strip=True) if hasattr(node, 'get_text') else str(node).strip()
                    if part:
                        title_parts.append(part)
            title = ' '.join(' '.join(title_parts).split())
        home = next((a.get('href') for a in card.select('a[href]')
                     if a.get_text(' ', strip=True).lower() == 'homepage'), None)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=home,
                            division=None, profile=profile.get('href') if profile else None))
    return out


def ustc_cs_legacy_sidebar(h):
    """The 2016–2020 CS site embeds dated rank rosters beside faculty profiles."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for heading in soup.select('a.gk'):
        title = heading.get_text(' ', strip=True)
        if title not in {'院士', '大师讲席', '教授', '副教授'}:
            continue
        table = heading.find_next('table')
        if not table:
            continue
        for link in table.select('a[href]'):
            href = link.get('href') or ''
            if not re.search(r'(?:/page\.htm|\.html)$', href):
                continue
            name = ' '.join(link.get_text(' ', strip=True).split())
            if name and '名单' not in name:
                out.append(dict(name_listed=name, titles=[title], homepage=None, division=None,
                                profile=href, quote_parts=[name, title]))
    return out


def eecs_table(h):
    out = []
    for m in re.finditer(r'<td valign="top">(.*?)</td>\s*</tr>', h, re.S | re.I):
        cell = m.group(1)
        # the name opens the cell, in a bold span or <b>, inside the homepage link or (no homepage) bare (2018 'Meerkov')
        nm = re.match(r'\s*(?:<a [^>]*>\s*)?(?:<span[^>]*font-weight:\s*bold[^>]*>(.*?)</span>|<b>(.*?)</b>)', cell, re.S | re.I)
        if not nm or 'Division:' not in cell:
            continue
        link = re.search(r'<a href="([^"]+)"[^>]*>\s*(?:<span[^>]*font-weight|<b>)', cell, re.S | re.I)
        body = cell[nm.end():cell.find('<b>Division:</b>')]
        titles = [clean(x) for x in re.split(r'<br\s*/?>', body, flags=re.I)]
        div = re.search(r'<b>Division:</b>\s*([^<]*)', cell)
        out.append(dict(name_listed=clean(nm.group(1) or nm.group(2)), titles=[t for t in titles if t], homepage=link.group(1) if link else None,
                        division=clean(div.group(1)) if div else None))
    return out


def eecs_wp(h):
    out = []
    parts = re.split(r"<div class=['\"]eecs_person_wrapper['\"][^>]*>", h)
    for p in parts[1:]:
        nm = re.search(r'<h4>(.*?)</h4>|<p class=[\'"]eecs_person_name[\'"]>(.*?)</p>', p, re.S)
        if not nm:
            continue
        titles = [clean(x) for x in re.findall(r"<span class=['\"]person_title_section['\"]>(.*?)</span>", p, re.S)]
        web = re.search(r"<a href=['\"]([^'\"]+)['\"] class=['\"]person_web", p)
        out.append(dict(name_listed=clean(nm.group(1) or nm.group(2)), titles=[t for t in titles if t], homepage=web.group(1) if web else None, division=None))
    return out


def _ln(h):
    return [clean(x).strip(' ,') for x in re.split(r'<br\s*/?>', h, flags=re.I) if clean(x).strip(' ,')]


def uc_cs_table(h):
    out = []
    for m in re.finditer(r'<tr class="(?:odd|even)[^"]*">(.*?)</tr>', h, re.S | re.I):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', m.group(1), re.S | re.I)
        if len(tds) < 2 or not clean(tds[0]):
            continue
        titles = []
        for t in _ln(tds[1]):
            if t.lower().startswith('research interests'):
                break
            titles.append(t.rstrip(' ,'))
        web = re.search(r'<a href="([^"]+)"[^>]*>\s*Personal website', ''.join(tds[2:]), re.I)
        out.append(dict(name_listed=clean(tds[0]), titles=[t for t in titles if t], homepage=web.group(1) if web else None, division=None))
    return out


def uc_people_li(h):
    out = []
    for m in re.finditer(r'<li class="mix ([^"]*)">(.*?)</li>', h, re.S | re.I):
        toks, body = m.group(1).split(), m.group(2)
        if not any('faculty' in t for t in toks):
            continue
        hh = re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S | re.I)
        if not hh:
            continue
        nm = re.search(r'<(?:a|span)[^>]*>(.*?)</(?:a|span)>', hh.group(1), re.S | re.I)
        tl = re.search(r'<(?:small|b)>(.*?)</(?:small|b)>', hh.group(1), re.S | re.I)
        prof = re.search(r'<a href="([^"]*/people/profile/[^"]*)"', body, re.I)
        if nm and clean(nm.group(1)):
            out.append(dict(name_listed=clean(nm.group(1)), titles=_ln(tl.group(1)) if tl else [], homepage=None, division=None,
                            profile=prof.group(1) if prof else None, groups=toks))
    return out


def uc_card(h):
    out = []
    soup = BeautifulSoup(_literal_named_references(h), 'html.parser')
    for card in soup.select('div.card.card--person'):
        nm = card.select_one('h3.card__title')
        if not nm:
            continue
        pos = card.select_one('div.card__position')
        url = card.select_one('a.card__url[href]')
        name = clean(nm.decode_contents())
        titles = _ln(pos.decode_contents()) if pos else []
        out.append(dict(name_listed=name, titles=titles, quote_parts=[name] + titles,
                        homepage=None, division=None, profile=url['href'] if url else None))
    return out


def ttic_media(h):
    out = []
    for p in re.split(r'<div class="media-body">', h)[1:]:
        nm = re.search(r'<h2 class="media-heading">(.*?)</h2>', p, re.S)
        if not nm:
            continue
        head = p[:p.find('</div>')] if '</div>' in p else p
        web = re.search(r'<a href="([^"]+)"[^>]*>\s*Home Page', head, re.I)
        out.append(dict(name_listed=clean(nm.group(1)), titles=[clean(t) for t in re.findall(r'<h3[^>]*>(.*?)</h3>', head, re.S) if clean(t)],
                        homepage=web.group(1) if web else None, division=None))
    return out


def ttic_table(h):
    out = []
    for m in re.finditer(r'<td><strong>(.*?)</strong>,?\s*(.*?)<br\s*/?>(.*?)</td>', h, re.S | re.I):
        web = re.search(r'<a href="([^"]+)"[^>]*>\s*Home Page', m.group(3), re.I)
        out.append(dict(name_listed=clean(m.group(1)), titles=[clean(m.group(2))] if clean(m.group(2)) else [], homepage=web.group(1) if web else None, division=None))
    return out


def galton_cells(h):
    out = []
    for m in re.finditer(r'<strong>((?:(?!</strong>).)*)</strong>(?:</a>)?\s*<br\s*/?>\s*<span class="text">(.*?)</span>\s*</td>', h, re.S | re.I):
        body = re.sub(r'<script.*?</script>', ' ', m.group(2), flags=re.S | re.I)
        titles = [t for t in _ln(body) if not re.match(r'(?:office|phone|fax)\b', t, re.I)]
        out.append(dict(name_listed=clean(m.group(1)), titles=titles, homepage=None, division=None))
    return out


def _titles(t):
    """Title lines of a cell: split on <br> first, then on ';' of the decoded text ('Regents&#039; Professor' holds an entity ';'); the 'E-Mail' link text is dropped."""
    out = []
    for part in re.split(r'<br\s*/?>', t, flags=re.I):
        for x in clean(part).split(';'):
            x = re.sub(r'\s*\bE-?mail\b\s*$', '', x.strip(), flags=re.I)
            if x:
                out.append(x)
    return out


def gt_people(h):
    out = []
    for p in re.split(r'<div class="gt-person-box', h)[1:]:
        nm = re.search(r"<h4 class=['\"]name fn['\"]>(.*?)</h4>", p, re.S)
        if not nm:
            continue
        body = re.search(r"<div class=['\"]gt-people-content[^'\"]*['\"]>(.*?)</div>", p, re.S)
        first = re.split(r'<br\s*/?>|<strong>', body.group(1), maxsplit=1, flags=re.I)[0] if body else ''
        link = re.search(r'href="([^"]+)"', nm.group(1))
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(first), homepage=link.group(1) if link else None, division=None))
    return out


def gt_card(h):
    out = []
    for p in re.split(r'<div class="row profile-card__content', h)[1:]:
        nm = re.search(r'<h4 class="card-block__title">(.*?)</h4>', p, re.S)
        if not nm:
            continue
        sub = re.search(r'<h6 class="card-block__subtitle[^"]*">(.*?)</h6>', p, re.S)
        link = re.search(r'href="([^"]+)"', nm.group(1))
        titles = _titles(sub.group(1)) if sub else []
        category = re.search(r'<p[^>]+class="[^"]*card-block__text[^"]*"[^>]*>(.*?)</p>', p, re.S)
        if category:
            for label in re.findall(r'<a\b[^>]*>(.*?)</a>', category[1], re.S):
                printed = clean(label)
                if printed.casefold() == 'adjunct faculty' and printed not in titles:
                    titles.append(printed)
        out.append(dict(name_listed=clean(nm.group(1)), titles=titles, homepage=link.group(1) if link else None, division=None))
    return out


def ece_old(h):
    out = []
    for p in re.split(r'<div class="faculty-staff-information">', h)[1:]:
        nm = re.search(r'<div class="field-full-name">(.*?)</div>', p, re.S)
        if not nm:
            continue
        jt = re.search(r'<div class="field-jobtitle">(.*?)</div>', p, re.S)
        link = re.search(r'href="([^"]+)"', nm.group(1))
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(jt.group(1)) if jt else [], homepage=link.group(1) if link else None, division=None))
    return out


def ece_new(h):
    out = []
    for p in re.split(r'<div data-history-node-id=', h)[1:]:
        nm = re.search(r'field--name-field-person-name[^>]*>\s*<div class="field__item">(.*?)</div>', p, re.S)
        if not nm:
            continue
        jt = re.search(r'field--name-field-person-official-job-title[^>]*>\s*<div class="field__item">(.*?)</div>', p, re.S)
        link = re.search(r'<a href="(/directory/[^"]+)"', p)
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(jt.group(1)) if jt else [], homepage=link.group(1) if link else None, division=None))
    return out


def isye_old(h):
    out = []
    for p in re.split(r'<!-- Person -->', h)[1:]:
        nm = re.search(r'<h4 class="(?:field-content )?name">(.*?)</h4>', p, re.S)
        if not nm:
            continue
        jt = re.search(r'views-field-field-emp-title">\s*<div class="field-content">(.*?)</div>', p, re.S)
        link = re.search(r'href="([^"]+)"', nm.group(1))
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(jt.group(1)) if jt else [], homepage=link.group(1) if link else None, division=None))
    return out


def isye_card(h):
    out = []
    for m in re.finditer(r'<div class="w-100 px-0 pt-0 person-name">(.*?)</div>\s*<div class="person-type[^"]*">(.*?)</div>', h, re.S):
        link = re.search(r'href="([^"]+)"', m.group(1))
        out.append(dict(name_listed=clean(m.group(1)), titles=_titles(m.group(2)), homepage=link.group(1) if link else None, division=None))
    return out


def seas_directory(h):
    """Harvard SEAS directory (2019-): older Drupal markup prefixes field classes with `field-wrapper`."""
    out = []
    for p in re.split(r'<h2 class="node-title[^"]*person__detailed-name', h)[1:]:
        nm = re.search(r'<span class="[^"]*\bperson__name\b[^"]*">(.*?)</span>', p, re.S)
        if not nm:
            continue
        tt = re.search(r'class="[^"]*\bperson__primary-title\b[^"]*".*?<div class="field-item">(.*?)</div>', p, re.S)
        link = re.search(r'href="([^"]+)"', p.split('</h2>', 1)[0])
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(tt.group(1)) if tt else [], homepage=link.group(1) if link else None, division=None))
    return out


def seas_directory_d7(h):
    """Harvard SEAS directory before 2020 (Drupal 7: `/directory/<id>` entries, www.seas.harvard.edu/faculty-research/people/ladder and the CS people page):
    <h2><a href="/directory/jaiz">Name</a></h2> then field-primary-title."""
    out = []
    for p in re.split(r'<div class="group-header">', h)[1:]:
        nm = re.search(r'<h2><a href="([^"]*)">(.*?)</a></h2>', p, re.S)
        if not nm:
            continue
        tt = re.search(r'field-name-field-primary-title.*?<div class="field-item[^"]*">(.*?)</div>', p, re.S)
        out.append(dict(name_listed=clean(nm.group(2)), titles=_titles(tt.group(1)) if tt else [], homepage=nm.group(1) or None, division=None))
    return out


def wse_entity(h):
    """Johns Hopkins Whiting School WordPress theme ('wse'): <li class="entity_list_item"> with entity_name(_link) and entity_title (CS 2021-, other Whiting sites)."""
    out = []
    for p in re.split(r'<li class="entity_list_item">', h)[1:]:
        nm = re.search(r'<h\d class="entity_name"[^>]*>(.*?)</h\d>', p, re.S)
        if not nm:
            continue
        jt = re.search(r'<div class="entity_title">(.*?)</div>', p, re.S)
        link = re.search(r'href="([^"]+)"', nm.group(1))
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(jt.group(1)) if jt else [], homepage=link.group(1) if link else None, division=None))
    return out


def jhu_cs_faculty_card(h):
    """Johns Hopkins CS WordPress faculty cards in the stored 2016–2019 listings.

    A card's h3 names the person and its h6, when present, gives the written appointment;
    image alt text and research-group links are not faculty-list entries.
    """
    out = []
    for p in re.split(r'<div\b[^>]*class="highlight-box faculty-member-card"[^>]*>', h)[1:]:
        name = re.search(r'<h3\b[^>]*>(.*?)</h3>', p, re.S)
        title = re.search(r'<h6\b[^>]*>(.*?)</h6>', p, re.S)
        if not name:
            continue
        link = re.search(r'<a\b[^>]*href="([^"]+)"', name.group(1))
        out.append(dict(name_listed=clean(name.group(1)), titles=_titles(title.group(1)) if title else [],
                        homepage=H.unescape(link.group(1)) if link else None, division=None))
    return out


def jhu_bme_faculty(h):
    """BME's faculty directory cards; credentials are not part of person names."""
    out = []
    for card in re.split(r'<div\s+class="zn-faculty-profile\s*"[^>]*>', h)[1:]:
        name = re.search(r'<div class="zn-name">(.*?)</div>', card, re.S)
        title = re.search(r'<div class="zn-position">(.*?)</div>', card, re.S)
        if not name:
            continue
        link = re.search(r'<a\b[^>]*href="([^"]+)"', name.group(1))
        printed = clean(name.group(1))
        person = re.sub(r'(?:,\s*(?:MD|MSE|MS|PhD|ScD|MPH))+$', '', printed, flags=re.I)
        out.append(dict(name_listed=person, titles=_titles(title.group(1)) if title else [],
                        homepage=H.unescape(link.group(1)) if link else None, division=None))
    return out


def jhu_bme_complete_faculty(h):
    """BME's older complete-faculty tables, including explicit appointment groups."""
    soup = BeautifulSoup(h, 'html.parser')
    main = soup.select_one('#main-content')
    if not main or 'JHU BME complete faculty listing' not in main.get_text(' ', strip=True):
        return []
    out = []
    for table in main.select('table.stripe'):
        heading = table.find_previous('h2')
        division = heading.get_text(' ', strip=True) if heading and heading in main.descendants else None
        for tr in table.select('tr'):
            cells = tr.select('td.people')
            if len(cells) != 2:
                continue
            printed = ' '.join(cells[0].get_text(' ', strip=True).split())
            person = re.sub(r'(?:,\s*(?:MD|MSE|MS|PhD|ScD|MPH))+$', '', printed, flags=re.I)
            title = ' '.join(cells[1].get_text(' ', strip=True).split())
            if len(person.split()) < 2 or not title:
                continue
            link = cells[0].find('a', href=True)
            out.append(dict(name_listed=person, titles=[title],
                            homepage=link['href'] if link else None, division=division))
    return out


def wse_contact(h):
    """JHU Whiting contact blocks (CS secondary/research faculty): visible names and titles only.

    A section heading applies until the next heading (Research, Visiting, Part-Time Faculty).
    The JSON-LD copy of each person and the contact details are deliberately not parsed.
    """
    out, division = [], None
    for p in re.split(r'<div class="contact_block">', h)[1:]:
        heading = re.search(r'<h\d class="contact_block_title">(.*?)</h\d>', p, re.S)
        if heading:
            division = clean(heading.group(1))
        nm = re.search(r'<h\d class="contact_name">(.*?)</h\d>', p, re.S)
        if not nm:
            continue
        title = re.search(r'<div class="contact_title">(.*?)</div>', p, re.S)
        link = re.search(r'<a class="contact_link" href="([^"]+)"[^>]*>(.*?)</a>', p, re.S)
        url = H.unescape(link.group(1)) if link else None
        profile = bool(link and clean(link.group(2)).lower() in ('faculty profile', 'profile'))
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(title.group(1)) if title else [],
                        homepage=None if profile else url, division=division,
                        **({'profile': url} if profile else {})))
    return out


def wu_teaser(h):
    out = []
    for p in re.split(r'<article [^>]*class="faculty-directory__teaser"', h)[1:]:
        nm = re.search(r'<h3 class="faculty-directory__teaser-name"[^>]*>(.*?)</h3>', p, re.S)
        if not nm:
            continue
        tt = re.search(r'<p class="faculty-directory__teaser-title">(.*?)</p>', p, re.S)
        link = re.search(r'href="([^"]+)"', p)
        out.append(dict(name_listed=clean(nm.group(1)), titles=_titles(tt.group(1)) if tt else [], homepage=link.group(1) if link else None, division=None))
    return out


def uw_allen_cards(h):
    """Allen School cards: a name link (aria-label "Read the bio for ...") opens each card; heading paragraphs up to the next name link are its titles."""
    out, cur = [], None
    for m in re.finditer(r'<p class="elementor-heading-title[^"]*">(.*?)</p>', h, re.S):
        body = m.group(1)
        link = re.search(r'<a href="([^"]+)" aria-label="Read the bio for', body)
        if link:
            cur = dict(name_listed=clean(body), titles=[], homepage=H.unescape(link.group(1)), division=None)
            out.append(cur)
        elif cur is not None and clean(body):
            cur['titles'].append(clean(body))
    return out



def uw_allen_directory(h):
    """Allen School faculty directory before the 2025 redesign: 2016's Drupal view (div.people-short-listing-name) and the 2017-2024
    Bootstrap rows (div.directory-name). The page states no per-person rank; every entry sits under the page heading 'Faculty', which
    is recorded as the title (census rank 'other' unless a dated profile gives the rank)."""
    out, seen = [], set()
    matches = list(re.finditer(r"<div class=['\"](?:directory-name|people-short-listing-name)['\"]>\s*<a href=['\"]([^'\"]+)['\"]>\s*([^<]+?)\s*</a>", h))
    for i, m in enumerate(matches):
        name = clean(m.group(2))
        if not name or name in seen:
            continue
        seen.add(name)
        titles = ['Faculty']
        # The old directory put future arrivals in the office field. Keep that
        # person's cue so R-PAP-02 cannot mistake the announcement for a job.
        stop = matches[i + 1].start() if i + 1 < len(matches) else len(h)
        card = h[m.end():stop]
        office = re.search(r"<div class=['\"]directory-office['\"]>(.*?)</div>", card, re.S)
        if office and re.search(r'\b(?:arriving|incoming|will join|starting|joining)\b', clean(office.group(1)), re.I):
            titles.append(clean(office.group(1)))
        out.append(dict(name_listed=name, titles=titles, homepage=H.unescape(m.group(1)), division=None,
                        quote_parts=[name, *titles]))
    return out


def uw_ee_mainlist(h):
    """UW Electrical Engineering faculty table of 2016-17 (www.ee.washington.edu / www2.ee.washington.edu /people/faculty/, table.mainlist):
    one row per person, '<strong><a href=...>Surname, Given</a></strong>' (the link is optional). The page states no per-person rank (the
    chair table above it is not the list); 'Faculty' is recorded as the title (census rank 'other' unless a dated profile gives the rank)."""
    m = re.search(r'<table class="mainlist">(.*?)</table>', h, re.S)
    if not m:
        return []
    soup = BeautifulSoup(h, 'html.parser')
    table = soup.select_one('table.mainlist')
    heading = table.find_previous(['h1', 'h2', 'h3']) if table else None
    caption = ' '.join(heading.get_text(' ', strip=True).split()) if heading else ''
    out, seen = [], set()
    for r in re.finditer(r'<td nowrap>\s*<strong>\s*(?:<a href="([^"]+)">)?\s*([^<]+?)\s*(?:</a>)?\s*</strong>', m.group(1)):
        listed = clean(r.group(2))
        sur, _, given = listed.partition(',')
        given = re.sub(r'\s*\([^)]*\)', '', given).strip()
        name = f'{given} {sur.strip()}'.strip() if given else listed
        if not name or name in seen or len(name.split()) < 2:
            continue
        seen.add(name)
        entry = dict(name_listed=name, quote_name=listed, titles=['Faculty'], homepage=H.unescape(r.group(1)) if r.group(1) else None, division=None)
        if caption == 'Research and Teaching Faculty':
            entry['quote_parts'] = [listed, caption]
        out.append(entry)
    return out


def uw_stat_people(h):
    """UW Statistics people view (stat.uw.edu/people/faculty): span.person-name holds the name link; field-position the rank
    (plus the named position and job title as further titles)."""
    out = []
    for blk in re.split(r'<div class="faculty-column', h)[1:]:
        nm = re.search(r'<span class="field-content person-name"><a href="([^"]+)"[^>]*>(.*?)</a>', blk, re.S)
        if not nm:
            continue
        titles = []
        for fld in ('field-position', 'field-named-faculty-position', 'field-job-title'):
            m = re.search(r'views-field-' + fld + r'"><[a-z]+ class="field-content">(.*?)</(?:strong|em|div)>', blk, re.S)
            if m and clean(m.group(1)):
                titles.append(clean(m.group(1)))
        out.append(dict(name_listed=clean(nm.group(2)), titles=titles, homepage=H.unescape(nm.group(1)), division=None))
    return out

def uw_ece_staff(h):
    out = []
    for p in re.split(r'<div class="stafftemplate--entry">', h)[1:]:
        nm = re.search(r'<span class="stafftemplate--name">(.*?)</span>', p, re.S)
        if not nm:
            continue
        tt = re.search(r'<span class="stafftemplate--title">(.*?)</span>', p, re.S)
        link = re.search(r'<a href="([^"]+)"', nm.group(1))
        out.append(dict(name_listed=clean(nm.group(1)), titles=[x.strip() for x in clean(tt.group(1)).split(';') if x.strip()] if tt else [],
                        homepage=H.unescape(link.group(1)) if link else None, division=None))
    return out


def uw_ischool_card(h):
    out = []
    for m in re.finditer(r'<article aria-label="[^"]*" id="card-[^"]*" class="card clearfix" data-type="([^"]*)"(.*?)</article>', h, re.S):
        p = m.group(2)
        nm = re.search(r'<h2 class="h1">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', p, re.S)
        if not nm:
            continue
        tt = re.search(r'<p class="small">(.*?)</p>', p, re.S)
        out.append(dict(name_listed=clean(nm.group(2)), titles=_titles(tt.group(1)) if tt else [], homepage=H.unescape(nm.group(1)), division=m.group(1)))
    return out


def uw_amath_directory(h):
    out = []
    for p in re.split(r'<h2 class="directory-item__name">', h)[1:]:
        nm = re.match(r'\s*<a href="([^"]+)"[^>]*>(.*?)</a>', p, re.S)
        if not nm:
            continue
        tt = re.search(r'<strong class="directory-item__title">(.*?)</strong>', p, re.S)
        out.append(dict(name_listed=clean(nm.group(2)), titles=_titles(tt.group(1)) if tt else [], homepage=H.unescape(nm.group(1)), division=None))
    return out


def uw_hcde_columns(h):
    out = []
    for m in re.finditer(r'<h2><a href="([^"]+)"[^>]*><strong>(.*?)</strong></a></h2>\s*<p>(.*?)</p>', h, re.S):
        out.append(dict(name_listed=clean(m.group(2)), titles=_titles(m.group(3)), homepage=H.unescape(m.group(1)), division=None))
    return out


def oxford_person_index(h):
    """Oxford's semantic person list; retain written titles and no contact fields."""
    out = []
    for block in re.findall(r'<li\b[^>]*class="personIndex"[^>]*>(.*?)</li>', h, re.S):
        name = re.search(r'<span[^>]*itemprop="name"[^>]*>(.*?)</span>', block, re.S)
        title = re.search(r'<span[^>]*class="list-unbulleted-extra"[^>]*>(.*?)</span>', block, re.S)
        link = re.search(r'<a[^>]*href="([^"]+)"', block)
        if name:
            # a memorial listing carries life dates after the name ('Stephen Cameron (1958-2019)'): they are not part of the name
            nm = re.sub(r'\s*\(\d{4}\s*[-\u2013]\s*\d{4}\)\s*$', '', clean(name.group(1)))
            out.append(dict(name_listed=nm, titles=_titles(title.group(1)) if title else [],
                            homepage=H.unescape(link.group(1)) if link else None, division=None))
    return out


def cambridge_directory(h):
    """CST's public directory: role classifications stay literal; Faculty is not a guessed rank."""
    out = []
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', h, re.S):
        name = re.search(r'<td[^>]*class="views-field views-field-title"[^>]*>(.*?)</td>', row, re.S)
        role = re.search(r'<td[^>]*class="views-field views-field-field-(?:sd-classifications-ref|tax-singular)"[^>]*>(.*?)</td>', row, re.S)
        if not name or not role:
            continue
        link = re.search(r'<a[^>]*href="([^"]+)"', name.group(1))
        nm = clean(name.group(1))
        titles = [clean(x) for x in re.findall(r'<a\b[^>]*>(.*?)</a>', role.group(1), re.S)]
        if not titles and clean(role.group(1)):
            titles = [clean(role.group(1))]
        if re.search(r'\(emeritus\)', nm, re.I):
            nm = re.sub(r'\s*\(emeritus\)', '', nm, flags=re.I)
            titles.append('emeritus')
        if nm:
            out.append(dict(name_listed=nm, titles=titles, homepage=H.unescape(link.group(1)) if link else None, division=None))
    return out


def cambridge_academic_staff(h):
    """The department's 2016–2020 academic-staff directory, not its all-person list."""
    soup = BeautifulSoup(h, 'html.parser')
    title = soup.title.get_text(' ', strip=True) if soup.title else ''
    table = soup.select_one('table.directory')
    if 'Academic staff' not in title or table is None:
        return []
    out = []
    for tr in table.select('tr'):
        cell = tr.select_one('td.name')
        if cell is None:
            continue
        printed = cell.get_text(' ', strip=True)
        person = re.sub(r',\s*(?:Prof(?:essor)?|Dr)\.?\s+', ', ', printed, flags=re.I)
        if len(person.split()) < 2:
            continue
        link = cell.find('a', href=True)
        # Keep the printed spelling for exact evidence lookup: removing Dr/Prof
        # from the normalized name must not drop the whole historical row.
        rank = re.search(r',\s*(Prof(?:essor)?)\.?\s+', printed, re.I)
        entry = dict(name_listed=person, titles=[rank.group(1) if rank else 'Academic staff'],
                     homepage=link['href'] if link else None, division='Academic staff')
        if printed != person:
            entry['quote_name'] = printed
        if not rank:
            entry['quote_parts'] = [printed, 'Academic staff']
        out.append(entry)
    return out


def cambridge_profile(h):
    """The department's own profile heading and explicit job titles, without biographical guesses."""
    name = re.search(r'<h1[^>]*class="campl-sub-title"[^>]*>(.*?)</h1>', h, re.S)
    box = re.search(r'<div[^>]*class="cst-job-titles[^"]*"[^>]*>(.*?)</div>', h, re.S)
    if not name or not box:
        return []
    titles = [clean(x) for x in re.findall(r'<li\b[^>]*>(.*?)</li>', box.group(1), re.S)]
    nm = re.sub(r'^(?:Dr|Prof(?:essor)?)\.?\s+', '', clean(name.group(1)), flags=re.I)
    nm = re.sub(r'(?:\s+(?:FRS|FACM))+$', '', nm)
    return [dict(name_listed=nm, titles=titles, homepage=None, division=None)] if titles else []


def epfl_ic_legacy(h):
    """EPFL IC's 2016–2017 sectioned professor list (ic.epfl.ch/professors).

    The cards omit personal job titles. Keep the page's section as the
    appointment category, including courtesy, adjunct, scientist and honorary.
    """
    section_titles = {
        'Professors', 'Professeurs', 'Courtesy Appointments', 'Senior Scientists',
        "Maîtres d'enseignement et de recherche", 'External adjunct Professors',
        'Professeurs titulaires externes', 'Honorary Professors', 'Professeurs honoraires',
    }
    out = []
    for section in re.split(r'<div\b[^>]*class="\s*htmlBox"[^>]*>', h)[1:]:
        heading = re.search(r'<h2\b[^>]*>(.*?)</h2>', section, re.S)
        category = clean(heading.group(1)) if heading else ''
        if category not in section_titles:
            continue
        for card in re.split(r'<div\s+class="g-span-1_4"[^>]*>', section)[1:]:
            name = re.search(r'<h2\b[^>]*itemprop="name"[^>]*>(.*?)</h2>', card, re.S)
            if not name:
                continue
            link = re.search(r'<a\b[^>]*href="([^"]+)"', name.group(1))
            printed = clean(name.group(1))
            out.append(dict(name_listed=printed, titles=[category], quote_parts=[printed, category],
                            homepage=H.unescape(link.group(1)) if link else None, division=category))
    return out


def epfl_ic_contact(h):
    """EPFL IC's 2019–2026 contact list with explicit per-person job titles."""
    out = []
    for card in re.split(r'<div\b[^>]*class="contact-list-row"[^>]*>', h)[1:]:
        name = re.search(r'<a\b(?=[^>]*itemprop="name")[^>]*>(.*?)</a\s*>', card, re.S)
        title = re.search(r'<p\b(?=[^>]*itemprop="jobTitle")[^>]*>(.*?)</p\s*>', card, re.S)
        if not name:
            continue
        link = re.search(r'href="([^"]+)"', name.group(0))
        out.append(dict(name_listed=clean(name.group(1)), titles=_titles(title.group(1)) if title else [],
                        homepage=H.unescape(link.group(1)) if link else None, division=None))
    return out


def vt_directory(h, section):
    """VT CS cards in one named appointment section; ignore repeated navigation."""
    main = re.search(r'<main\b[^>]*>(.*?)</main>', h, re.S | re.I)
    if not main:
        return []
    groups = {'teaching and research faculty': 'main', 'courtesy faculty': 'courtesy',
              'affiliate faculty': 'affiliate', 'adjunct faculty': 'adjunct', 'emeritus faculty': 'emeritus'}
    parts = re.split(r'<h[23]\b[^>]*>(.*?)</h[23]>', main.group(1), flags=re.S | re.I)
    selected, out = None, []
    for i in range(1, len(parts), 2):
        heading = clean(parts[i])
        if heading.casefold() in groups:
            selected = groups[heading.casefold()]
        elif heading.casefold() != 'find faculty by research area':
            selected = None
        if selected != section:
            continue
        if selected in ('adjunct', 'emeritus'):
            for item in re.findall(r'<div\b[^>]*class=[\'\"][^\'\"]*\bvt-text\b[^\'\"]*[\'\"][^>]*>\s*<p>(.*?)</p>', parts[i + 1], re.S | re.I):
                name = clean(item)
                link = re.search(r'<a\b[^>]*href=[\'\"]([^\'\"]+)', item, re.I)
                if name:
                    out.append(dict(name_listed=name, titles=[heading],
                                    homepage=H.unescape(link.group(1)).strip() if link else None, division=None,
                                    quote_parts=[name, heading]))
            continue
        for card, role in re.findall(r'<span\b[^>]*class=[\'\"][^\'\"]*\bvt-list-title\b[^\'\"]*[\'\"][^>]*>(.*?)</span>\s*<p\b[^>]*class=[\'\"][^\'\"]*\bvt-list-description\b[^\'\"]*[\'\"][^>]*>(.*?)</p>', parts[i + 1], re.S | re.I):
            link = re.search(r'<a\b[^>]*href=[\'\"]([^\'\"]+)[\'\"][^>]*>(.*?)</a>', card, re.S | re.I)
            if not link:
                continue
            name = clean(re.sub(r'<span\b[^>]*class=[\'\"]sr-only[\'\"][^>]*>.*?</span>', '', link.group(2), flags=re.S | re.I))
            if name:
                out.append(dict(name_listed=name, titles=[clean(role)] if clean(role) else [],
                                homepage=H.unescape(link.group(1)).strip(), division=None,
                                quote=clean(card + ' ' + role)))
    return out


def toronto_directory(h, section):
    """One explicitly selected CS directory section, retaining only name and written position.

    Some source rows omit their opening tr tag. Fixed header column counts let us
    retain those entries without pulling contact or research cells into titles.
    """
    # 2021-2022 captures call the research section `tenurestream`; the current page calls it `researchstream`
    ids = ('researchstream', 'tenurestream') if section == 'researchstream' else (section,)
    m = None
    for sid in ids:
        m = re.search(r'<h2\b[^>]*id=[\'"]' + re.escape(sid) + r'[\'"][^>]*>.*?</h2>\s*<table\b[^>]*>(.*?)</table>', h, re.S | re.I)
        if m:
            break
    if not m:
        return []
    cells = re.findall(r'<td\b[^>]*>(.*?)(?=</td>|<td\b|</tr>|$)', m.group(1), re.S | re.I)
    columns = 5 if section == 'teachingstream' else 3
    if len(cells) % columns and section == 'teachingstream':
        # a teaching row may omit its phone/office cells (2025-04 capture): pair each name cell with the position cell after it
        out = []
        for i in range(len(cells) - 1):
            if '@' in cells[i] or not re.search(r'Teaching Stream|Lecturer|Instructor|Professor', cells[i + 1]) or re.search(r'Teaching Stream|Lecturer|Instructor', cells[i]):
                continue
            link = re.search(r'<a\b[^>]*href=[\'"]([^\'"]+)', cells[i], re.I)
            name = clean(re.split(r'<br\s*/?>', cells[i], flags=re.I)[0])
            if name:
                out.append(dict(name_listed=name, titles=[clean(cells[i + 1])], homepage=H.unescape(link.group(1)).strip() if link else None, division=None))
        return out
    if len(cells) % columns:
        raise ValueError(f'Toronto {section}: incomplete directory row ({len(cells)} cells)')
    out = []
    for i in range(0, len(cells), columns):
        first = re.split(r'<br\s*/?>', cells[i], flags=re.I)
        name = clean(first[0])
        link = re.search(r'<a\b[^>]*href=[\'"]([^\'"]+)', first[0], re.I)
        titles = [clean(x) for x in first[1:] if clean(x)] if section in ('researchstream', 'emeriti') else [clean(cells[i + 1])]
        if name:
            out.append(dict(name_listed=name, titles=[t for t in titles if t],
                            homepage=H.unescape(link.group(1)).strip() if link else None, division=None))
    return out


def toronto_legacy_faculty(h):
    """The pre-2019 DCS faculty.htm tables: faculty, cross appointments, status-only.

    The old page has no rank column. Preserve the section as the title instead of
    inventing a professorial rank from a name in the directory.
    """
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    out = []
    sections = {
        ('NAME', 'PHONE', 'EMAIL', 'OFFICE'): 'Faculty',
        ('NAME', 'DEPARTMENT'): 'Cross-appointed Faculty',
        ('NAME', 'AFFILIATION'): 'Status-only and Adjunct Faculty',
    }
    for table in BeautifulSoup(h, 'html.parser').find_all('table'):
        rows = table.find_all('tr')
        if not rows:
            continue
        header = tuple(clean(cell.get_text(' ', strip=True)).upper() for cell in rows[0].find_all(['td', 'th']))
        section = sections.get(header)
        if not section:
            continue
        printed = None
        for previous in table.previous_siblings:
            if getattr(previous, 'name', None) == 'table':
                break
            label = clean(previous.get_text(' ', strip=True) if hasattr(previous, 'get_text') else str(previous))
            if label.rstrip(':').casefold() == section.casefold():
                printed = label
                break
        if not printed:
            continue  # the column layout alone cannot establish a faculty category
        for row in rows[1:]:
            cells = row.find_all(['td', 'th'], recursive=False)
            if not cells:
                continue
            name = clean(cells[0].get_text(' ', strip=True))
            if not name or name.upper() == 'NAME':
                continue
            link = cells[0].find('a', href=True)
            out.append(dict(name_listed=name, titles=[printed], quote_parts=[name, printed],
                            profile=urljoin('http://web.cs.toronto.edu/', link['href']) if link else None,
                            homepage=None, division=None))
    return out


def toronto_full_directory(h):
    """One complete 2019-2021 DCS directory page across all named sections."""
    out, seen = [], set()
    for section in ('researchstream', 'teachingstream', 'emeriti', 'crossappointed', 'statusonly', 'adjunct'):
        for row in toronto_directory(h, section):
            key = (row['name_listed'].casefold(), tuple(row['titles']))
            if key not in seen:
                out.append(row)
                seen.add(key)
    if out:
        return out

    # The 2019 Squarespace layout used h2 section headings and h3 person cards
    # instead of the later tables. Keep the written rank immediately after each
    # name, and retain its section so cross appointments are not lost.
    from bs4 import BeautifulSoup
    sections = {'Teaching Stream Faculty', 'Tenure Stream Faculty', 'Professors Emeriti',
                'Cross-Appointed Faculty', 'Status-Only Faculty', 'Adjunct Faculty'}
    section = None
    for tag in BeautifulSoup(h, 'html.parser').find_all(['h2', 'h3']):
        if tag.name == 'h2':
            label = clean(tag.get_text(' ', strip=True))
            section = label if label in sections else None
            continue
        if not section:
            continue
        name = clean(tag.get_text(' ', strip=True))
        if not name:
            continue
        link = tag.find('a', href=True)
        rank = clean(str(tag.next_sibling or ''))
        titles = [rank, section] if rank and len(rank) < 100 else [section]
        key = (name.casefold(), tuple(titles))
        if key not in seen:
            out.append(dict(name_listed=name, titles=titles,
                            homepage=H.unescape(link['href']).strip() if link else None,
                            division=None))
            seen.add(key)
    return out


def hkust_faculty_table(h):
    """HKUST CSE text directory: named faculty rows, excluding contact cells.

    The named link is a department profile, not an independently verified lab
    website. Keep bilingual spellings together as written for source quotes.
    """
    from bs4 import BeautifulSoup
    out = []
    for row in BeautifulSoup(h, 'html.parser').select('tr.search'):
        cells = row.find_all('td', recursive=False)
        name = row.select_one('td.name a[href]')
        if name is None or len(cells) < 2:
            continue
        listed = name.get_text(' ', strip=True)
        titles = [clean(t) for t in re.split(r'<br\s*/?>', cells[1].decode_contents(), flags=re.I)]
        if listed:
            out.append(dict(name_listed=listed, titles=[t for t in titles if t],
                            profile=name['href'], homepage=None, division=None))
    return out


def hkust_faculty_cards(h):
    """HKUST CSE 2018-2021 card directory (www.cse.ust.hk/admin/people/faculty/): a.people-card with p.people-name and p.people-info1 (title)."""
    from bs4 import BeautifulSoup
    out = []
    for a in BeautifulSoup(h, 'html.parser').select('a.people-card'):
        nm = a.select_one('.people-name')
        if nm is None:
            continue
        titles = [clean(t.get_text(' ', strip=True)) for t in a.select('.people-info1')]
        out.append(dict(name_listed=nm.get_text(' ', strip=True), titles=[t for t in titles if t], profile=a.get('href'), homepage=None, division=None))
    seen, uniq = set(), []
    for e in out:   # the page repeats every card for the mobile layout
        if e['name_listed'] not in seen:
            seen.add(e['name_listed']); uniq.append(e)
    return uniq


def hkust_faculty_position_tables(h):
    """HKUST CSE 2016-2017 'Faculty by Position' tables: <td><a>SURNAME, Given</a></td><td>Chinese name</td> ... <td>Position</td>. Listed as the page prints it, 'SURNAME, Given Chinese', so the quote is found in the page text."""
    from bs4 import BeautifulSoup
    out = []
    for row in BeautifulSoup(h, 'html.parser').select('table.fancy tbody tr'):
        cells = row.find_all('td', recursive=False)
        a = cells[0].find('a') if cells else None
        if a is None or len(cells) < 6 or ',' not in a.get_text():
            continue
        fam, giv = [x.strip() for x in a.get_text(' ', strip=True).split(',', 1)]
        zh = cells[1].get_text(' ', strip=True).replace('\xa0', ' ').strip()
        title = clean(cells[5].get_text(' ', strip=True))
        out.append(dict(name_listed=' '.join(x for x in (f'{fam}, {giv}', zh) if x), titles=[title] if title else [], profile=a.get('href'), homepage=None, division=None))
    return out


def hkust_faculty_any(h):
    """The three HKUST CSE directory eras (2016-17 position tables, 2018-21 cards, 2022- text table): the first that parses."""
    for fn in (hkust_faculty_table, hkust_faculty_cards, hkust_faculty_position_tables):
        es = fn(h)
        if es:
            return es
    return []


def zju_cs_teacher_cards(h):
    """Zhejiang College of Computer Science 全院教师查询 (csen/qyjscx_95580, rendered: the cards are built by script): `article.teacher-card` with `h1.teacher-name`,
    one `span.badge` rank (教授, 副教授, 百人计划研究员, 讲师 ...) and the person.zju.edu.cn profile link. E-mail and research lines are contact/topic text and are not kept."""
    from bs4 import BeautifulSoup
    out = []
    for card in BeautifulSoup(h, 'html.parser').select('article.teacher-card'):
        n = card.select_one('h1.teacher-name')
        if n is None:
            continue
        a = card.select_one('a[href]')
        out.append(dict(name_listed=re.sub(r'[\s\u3000]+', '', n.get_text()), titles=[clean(b.get_text(' ', strip=True)) for b in card.select('span.badge') if clean(b.get_text(' ', strip=True))],
                        profile=a['href'] if a else None, homepage=None, division=None))
    return out


def zju_cs_zuzhi_names(h):
    """Zhejiang College of Computer Science 教师名录 (csen/27003 and its institute sub-lists 27055-27063): `ul.zuzhi` holds one `<a title=name href=profile>` per
    teacher; no rank or title is printed (names only), and the institute is the page's `span.titl`. Full-width and wide spaces inside a name are collapsed."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'html.parser')
    inst = soup.select_one('span.titl')
    division = clean(inst.get_text(' ', strip=True)) if inst else None
    out = []
    for a in soup.select('ul.zuzhi li a[href]'):
        printed = ' '.join((a.get('title') or a.get_text()).split())
        name = re.sub(r'[\s\u3000]+', '', printed)
        if name:
            out.append(dict(name_listed=name, quote_name=printed, titles=[], profile=a['href'], homepage=None, division=division))
    return out


def zju_cs_en_faculty_list(h):
    """ZJU College of Computer Science and Technology English-site Faculty Directory (www.en.cs.zju.edu.cn/{rgznyjs,jsjrjyjs,jsjxtjgywlaqyjs,gysjyjs,22164}/list.htm, one list per
    research institute, `div.tearch_class` names it; the 2023 site adds one combined page faculty_lists/list.htm with a `li.wp_sublist` per institute): each teacher is `span.Article_Title a[title]`, printed as pinyin `Family Given` (Zhuang Yueting); names only, no rank."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for sub in soup.select('li.wp_sublist'):  # the 2023 combined page "Faculty Lists (by research institutes)": one sub-list per institute
        title = sub.select_one('h3.sublist_title a')
        division = clean(title.get_text(' ', strip=True)) if title else None
        for a in sub.select('ul.t_name_list li a'):
            printed = ' '.join(a.get_text().split())
            if printed:
                out.append(dict(name_listed=printed, quote_name=printed, titles=[], profile=a.get('href'), homepage=None, division=division))
    if out:
        return out
    inst = soup.select_one('div.tearch_class')
    division = clean(inst.get_text(' ', strip=True)) if inst else None
    for a in soup.select('ul.wp_article_list span.Article_Title a'):
        printed = ' '.join((a.get('title') or a.get_text()).split())
        if printed:
            out.append(dict(name_listed=printed, quote_name=printed, titles=[], profile=a.get('href'), homepage=None, division=division))
    return out


def zju_cs_old_jiaoshiml(h):
    """Zhejiang College of Computer Science 教师名录, the 2016-2019 PHP site (redir.php?cust=jiaoshiml&id=256, served GB2312): one `<table>` per institute,
    its `<th>` is the institute and each teacher is `<td class="szdw"><div><a href=...object_id=N>name</a>`. Names only (no rank); full-width spaces collapsed."""
    from bs4 import BeautifulSoup
    out = []
    for table in BeautifulSoup(h, 'html.parser').find_all('table'):
        th = table.find('th')
        division = clean(th.get_text(' ', strip=True)) if th else None
        for a in table.select('td.szdw div a[href]'):
            printed = ' '.join(a.get_text().split())
            name = re.sub(r'[\s\u3000]+', '', printed)
            if name:
                out.append(dict(name_listed=name, quote_name=printed, titles=[], profile=a['href'], homepage=None, division=division))
    return out


def zju_cad_fixed_researchers(h):
    """ZJU State Key Lab of CAD&CG 实验室固定研究人员 (www.cad.zju.edu.cn/Agencyteam/Innovationteam/130.html, 2016-2020): one table, the first cell of each row is
    `name<full-width space>title` (a second line may add （院士）). The printed first cell is the quote; research direction and contact cells are never kept."""
    from bs4 import BeautifulSoup
    out = []
    for tr in BeautifulSoup(h, 'html.parser').select('div.zhuwenn table tr'):
        tds = tr.find_all('td')
        if len(tds) < 2:
            continue
        printed = ' '.join(tds[0].get_text(' ', strip=True).replace('\xa0', ' ').split())
        m = re.match(r'^(\S(?:[\S ]{0,6}?\S)?)\s*(副教授|教授|副研究员|研究员|助理教授|讲师|高级工程师|工程师|博士后|博士)(.*)$', printed)
        if not m:
            continue
        name = re.sub(r'\s+', '', m.group(1))
        if 1 < len(name) <= 4:
            out.append(dict(name_listed=name, quote_name=printed, quote_parts=[printed], titles=[m.group(2)], profile=None, homepage=None,
                            division='实验室固定研究人员'))
    return out


def zju_cad_fixed_researchers_2025(h):
    """ZJU State Key Lab of CAD&CG 固定研究人员 on the 2025 WordPress/Elementor site (www.cad.zju.edu.cn/innovationteam): rank headings (`h2.elementor-heading-title`:
    院士, 教授/长聘教授, 百人计划研究员, 副教授/长聘副教授, 特聘研究员、专职研究员) each followed by `|`-separated name paragraphs. A name's title is the heading above it;
    the quote is the name plus that heading (an explicit omission between them)."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'html.parser')
    out, heading, started = [], None, False
    for el in soup.select('h2.elementor-heading-title, div.elementor-widget-text-editor p'):
        text = ' '.join(el.get_text(' ', strip=True).split())
        if el.name == 'h2':
            if text == '院士':
                started = True
            if started:
                heading = text
            continue
        if not started or heading is None or not re.fullmatch(r'[\u4e00-\u9fff]{2,4}', text):
            continue
        out.append(dict(name_listed=text, quote_parts=[text, heading], titles=[heading], profile=(el.find('a') or {}).get('href'), homepage=None,
                        division='固定研究人员'))
    return out


def zju_cst_szdw_names(h):
    """ZJU College of Software Technology 师资队伍 (www.cst.zju.edu.cn/szdw/list.htm, archived from 2024-01): one table in `div.wp_articlecontent`, one `<td><a title=name>` per
    teacher, names only (no rank). Full-width spaces inside a name (伍　赛) are collapsed for name_listed and kept (normalised to one space) for the quote."""
    from bs4 import BeautifulSoup
    out = []
    for a in BeautifulSoup(h, 'html.parser').select('div.wp_articlecontent table td a[href]'):
        printed = ' '.join(a.get_text(' ', strip=True).split())
        name = re.sub(r'[\s\u3000]+', '', printed)
        if re.fullmatch(r'[\u4e00-\u9fff]{2,4}', name):
            out.append(dict(name_listed=name, quote_name=printed, titles=[], profile=a['href'], homepage=None, division=None))
    return out


def zju_isee_table(h):
    """ZJU College of Information Science and Electronic Engineering 师资队伍 (www.isee.zju.edu.cn/21034/list*.htm, the 2018-2019 paged table, 10 rows a page): each row's
    first cell is `<img alt=name>` plus the name, then rank, department (学系/研究所/院机关) and research cells. Rank '未填写' (not filled in) is no title; contact cells
    (phone, e-mail, office) are never kept. Staff rows (院机关) are kept with their printed department as the division."""
    from bs4 import BeautifulSoup
    out = []
    for tr in BeautifulSoup(h, 'html.parser').select('table tr'):
        tds = tr.find_all('td', recursive=False)
        if len(tds) < 4 or tds[0].find('img') is None:
            continue
        printed = ' '.join(tds[0].get_text(' ', strip=True).split())
        name = re.sub(r'[\s\u3000]+', '', printed)
        if not re.fullmatch(r'[\u4e00-\u9fff]{2,4}', name):
            continue
        rank = clean(tds[1].get_text(' ', strip=True))
        out.append(dict(name_listed=name, quote_name=printed, titles=[] if rank in ('', '未填写') else [rank], profile=None, homepage=None,
                        division=clean(tds[2].get_text(' ', strip=True)) or None))
    return out


def zju_ee_teach_list(h):
    """ZJU College of Electrical Engineering 教师队伍 (ee.zju.edu.cn/index.php?s=/Index/teacher/catid/17.html, 2018-2020): `div.teach-title` institute headings, each
    followed by `ul.teach-list` of `a.teach-wrap > h3` names (names only, no rank). The post-doctoral group (博士后) is not faculty and is skipped."""
    from bs4 import BeautifulSoup
    out = []
    soup = BeautifulSoup(h, 'html.parser')
    for it in soup.select('div.items div.introduce'):   # the 2018 template: name <h3>, department <dd>, printed title <dd> (the detail link is the last <dd>)
        h3 = it.find('h3')
        dds = [clean(d.get_text(' ', strip=True)) for d in it.find_all('dd') if not d.find('a')]
        printed = ' '.join(h3.get_text(' ', strip=True).split()) if h3 else ''
        m = re.match(r'^[A-Za-z\-. ]*\(?([\u4e00-\u9fff]{2,4})\)?$', printed)
        name = re.sub(r'[\s\u3000]+', '', printed) if re.fullmatch(r'[\u4e00-\u9fff\s\u3000]{2,5}', printed) else (m.group(1) if m else '')
        if name:
            out.append(dict(name_listed=name, quote_name=printed, titles=dds[1:2], profile=None, homepage=None, division=dds[0] if dds else None))
    if out:
        return out
    for ul in soup.select('ul.teach-list'):
        title = ul.find_previous('div', class_='teach-title')
        division = clean(title.get_text(' ', strip=True)) if title else None
        if division and '博士后' in division:
            continue
        for a in ul.select('a.teach-wrap'):
            h3 = a.find('h3')
            printed = ' '.join((h3 or a).get_text(' ', strip=True).split())
            name = re.sub(r'[\s\u3000]+', '', printed)
            if re.fullmatch(r'[\u4e00-\u9fff]{2,4}', name):
                out.append(dict(name_listed=name, quote_name=printed, titles=[], profile=a.get('href'), homepage=None, division=division))
    return out


def zju_math_teachers_asp(h):
    """ZJU School of Mathematical Sciences 师资队伍 (www.math.zju.edu.cn/teachers.asp, ASP site 2016-2018, GB2312): a bold centred cell names the institute, the table after it holds
    one `<a href=teacher_intro.asp?userid=N>name</a>` per teacher. Names only (no rank)."""
    out = []
    division = None
    for m in re.finditer(r'font-weight:\s*bold">([^<]{2,30})</td>|<a href=teacher_intro\.asp\?userid=(\d+)[^>]*>([^<]+)</a>', h):
        if m.group(1):
            division = clean(m.group(1))
            continue
        printed = ' '.join(m.group(3).split())
        name = re.sub(r'[\s\u3000]+', '', printed)
        if re.fullmatch(r'[\u4e00-\u9fff]{2,4}', name):
            out.append(dict(name_listed=name, quote_name=printed, titles=[], profile='teacher_intro.asp?userid=' + m.group(2), homepage=None, division=division))
    return out


def zju_cse_teacher_list(h):
    """ZJU College of Control Science and Engineering 师资队伍 (www.cse.zju.edu.cn/39568/list.htm, 2023-2025): `h3.research-name` institute headings, then `li.teacher-item > a`
    names (names only, no rank)."""
    from bs4 import BeautifulSoup
    out = []
    for h3 in BeautifulSoup(h, 'html.parser').select('h3.research-name'):
        division = clean(h3.get_text(' ', strip=True))
        ul = h3.find_next('ul', class_='teacher-list')
        for a in (ul.select('li.teacher-item a') if ul else []):
            printed = ' '.join(a.get_text(' ', strip=True).split())
            name = re.sub(r'[\s\u3000]+', '', printed)
            if re.fullmatch(r'[\u4e00-\u9fff]{2,4}', name):
                out.append(dict(name_listed=name, quote_name=printed, titles=[], profile=a.get('href'), homepage=None, division=division))
    return out


def tsinghua_cs_list(h):
    """Tsinghua CS faculty list (jzgml.htm): institute <h4>, rank band <h3>, then <li> cards `<h2><a title=NAME>` + first <p> = title.
    Phone and e-mail <p>s are contact lines and are never kept."""
    from bs4 import BeautifulSoup
    out = []
    for dl in BeautifulSoup(h, 'html.parser').select('div.people01-nr dl'):
        division = clean(dl.find('h4').get_text(' ', strip=True)) if dl.find('h4') else None
        for li in dl.select('li'):
            a = li.select_one('div.text h2 a[href]')
            if a is None:
                continue
            ps = li.select('div.text p')
            out.append(dict(name_listed=clean(a.get_text(' ', strip=True)), titles=[clean(ps[0].get_text(' ', strip=True))] if ps else [],
                            profile=a['href'], homepage=None, division=division))
    return out


def tsinghua_sw_names(h):
    """Tsinghua School of Software list (szdw/jsml.htm): `.group-title` bands (institute or 院士) with `.name-container a.name` links; no titles."""
    from bs4 import BeautifulSoup
    out, division = [], None
    for el in BeautifulSoup(h, 'html.parser').select('div.group-title, div.group-people'):
        if 'group-title' in el.get('class', []):
            division = clean(el.get_text(' ', strip=True))
            continue
        for a in el.select('div.name-container a.name[href]'):
            out.append(dict(name_listed=clean(a.get_text(' ', strip=True)), titles=[], profile=a['href'], homepage=None, division=division))
    return out


def tsinghua_iiis_cards(h):
    """Tsinghua IIIS people page (rydw.htm): `ul.ls16 li a` cards with `<h4>` name and `<p>` title line; interest text is not a title."""
    from bs4 import BeautifulSoup
    out = []
    for a in BeautifulSoup(h, 'html.parser').select('ul.ls16 li a[href]'):
        n, t = a.select_one('div.txt h4'), a.select_one('div.txt p')
        if n is not None:
            out.append(dict(name_listed=clean(n.get_text(' ', strip=True)), titles=[clean(t.get_text(' ', strip=True))] if t else [],
                            profile=a['href'], homepage=None, division=None))
    return out


def tsinghua_au_cards(h):
    """Tsinghua Automation institute pages (szdw/jsdw1/<group>/<institute>.htm): 2023+ `ul.list13 li a` cards, name in `<h3><big>`;
    the 2022 template is `div.teacher-list a div.item` under `div.research-name`. No title on either; javascript:; links have no profile."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for a in soup.select('ul.list13 li a[href]'):
        n = a.select_one('div.con h3')
        if n is not None and clean(n.get_text(' ', strip=True)):
            out.append(dict(name_listed=clean(n.get_text(' ', strip=True)), titles=[], profile=a['href'], homepage=None, division=None))
    if out:
        return out
    division = soup.select_one('div.research-name')
    division = clean(division.get_text(' ', strip=True)) if division else None
    for a in soup.select('div.teacher-list a[href]'):
        n = a.select_one('div.item')
        if n is not None and clean(n.get_text(' ', strip=True)):
            href = a['href']
            out.append(dict(name_listed=clean(n.get_text(' ', strip=True)), titles=[], profile=None if href.startswith('javascript') else href, homepage=None, division=division))
    return out


def tsinghua_air_cards(h):
    """Tsinghua AIR English team page (our_team/Research_Team.htm): `div.yjtd_tit h1` band (Professor, ...) then `li` cards with `<h2>` name and `<h3>` title."""
    from bs4 import BeautifulSoup
    out = []
    for box in BeautifulSoup(h, 'html.parser').select('div.yjtd_tit'):
        band = clean(box.get_text(' ', strip=True))
        body = box.find_next_sibling('div', class_='yjtd_nr')
        for li in (body.select('li') if body else []):
            n, t, a = li.select_one('h2'), li.select_one('h3'), li.select_one('a[href]')
            if n is not None and clean(n.get_text(' ', strip=True)):
                out.append(dict(name_listed=clean(n.get_text(' ', strip=True)), titles=[clean(t.get_text(' ', strip=True))] if t else [],
                                profile=a['href'] if a else None, homepage=None, division=band))
    return out


def tsinghua_cs_old_list(h):
    """Tsinghua CS faculty list 2011-2020 (/publish/cs/4797/index.html, 教职工名录): `div.box_detail` with an institute `<h1>` and `<li><p>` lines
    `正高：<a>name</a>， <a>name</a>` / `副高：...`; the band is the title. The page's own first `<h1>` is the list title, not an institute."""
    from bs4 import BeautifulSoup
    box = BeautifulSoup(h, 'html.parser').select_one('div.box_detail')
    out, division = [], None
    for el in (box.find_all(['h1', 'li']) if box else []):
        if el.name == 'h1':
            t = clean(el.get_text(' ', strip=True))
            division = None if '名录' in t else t
            continue
        p = el.find('p')
        if p is None:
            continue
        m = re.match(r'\s*([^：:]{1,10})[：:]', p.get_text('', strip=False).replace('\xa0', ' '))
        band = clean(m.group(1)) if m else None
        for a in p.find_all('a', href=True):
            shown = clean(a.get_text(''))
            name = shown.replace(' ', '')
            if name:
                out.append(dict(name_listed=name, quote_name=shown, titles=[band] if band else [], quote_parts=[shown] + ([band] if band else []), profile=a['href'], homepage=None, division=division))
    return out


def tsinghua_iiis_media(h):
    """Tsinghua IIIS full-time faculty list 2016-2024 (/list-324-1.html): `h4.color_danger` series heading, then `div.media-body` cards with
    `<strong><a>name</a></strong><br> title <br> interests`; the title is the first text line after the name."""
    from bs4 import BeautifulSoup
    out, series = [], None
    for el in BeautifulSoup(h, 'html.parser').select('h4.color_danger, div.media-body'):
        if el.name == 'h4':
            series = clean(el.get_text(' ', strip=True))
            continue
        a = el.select_one('strong a')
        if a is None or not clean(a.get_text(' ', strip=True)):
            continue
        lines = [clean(t) for t in el.get_text('\n', strip=True).split('\n')]
        title = lines[1] if len(lines) > 1 else None
        out.append(dict(name_listed=clean(a.get_text(' ', strip=True)), titles=[title] if title else [], profile=a.get('href'), homepage=None, division=series))
    return out


_TS_SW_EN_ROLES={
 'Guest Professor':'Guest Professor',
 'Distinguished Visiting Professors':'Distinguished Visiting Professor',
 'Visiting Professor':'Visiting Professor',
 'Professors':'Professor',
 'Associate Professors':'Associate Professor',
 'Assistant Professors':'Assistant Professor',
}
_TS_SW_EN_HONORS={'Academician of Chinese Acadamy of Engineering','NSFC Distinguished Young Scholars Program Recipients'}
_TS_SW_EN_MAIN={'Professors','Associate Professors','Assistant Professors'}
_TS_SW_EN_BASE='https://www.thss.tsinghua.edu.cn/publish/soften/3553/index.html'
def _ts_sw_source_occurrences(h):
 soup=BeautifulSoup(h,'html.parser');box=soup.select_one('div.box_detail')
 if box is None or not box.find('h2') or clean(box.find('h2').get_text(' ',strip=True))!='Faculty':
  raise ValueError('SW English source lacks the Faculty article container')
 out=[];band=None;seen_bands=set()
 for p in box.find_all('p',recursive=False):
  strong=p.find('strong')
  if strong:
   band=clean(strong.get_text(' ',strip=True))
   if band not in _TS_SW_EN_ROLES and band not in _TS_SW_EN_HONORS:raise ValueError('Unreviewed SW faculty band: '+band)
   seen_bands.add(band)
  for a in p.find_all('a',href=True):
   shown=clean(a.get_text(' ',strip=True));name=shown.rstrip(',').strip()
   if not name or band is None:raise ValueError('SW source has an unnamed or unbanded person')
   link=urljoin(_TS_SW_EN_BASE,a['href']);u=urlsplit(link)
   if u.scheme not in ('http','https'):raise ValueError('SW source profile is not a public web link')
   # Only the literal siblings after this person's link can supply its qualifier.
   tail=[]
   for sibling in a.next_siblings:
    if getattr(sibling,'find',None) and getattr(sibling,'name',None) and sibling.find('a'):break
    if getattr(sibling,'name',None)=='a':break
    tail.append(sibling.get_text(' ',strip=True) if getattr(sibling,'name',None) else str(sibling))
   qualifier='on leave' if re.match(r'^\s*\(on leave\)',clean(' '.join(tail))) else None
   out.append(dict(name_listed=name,quote_name=shown,source_band=band,profile=link,qualifier=qualifier,appointment_band=band in _TS_SW_EN_ROLES,main_rank_band=band in _TS_SW_EN_MAIN))
 if not set(_TS_SW_EN_ROLES).issubset(seen_bands):raise ValueError('SW source lost a reviewed appointment band')
 return out

def tsinghua_sw_english_bands(h):
 occurrences=_ts_sw_source_occurrences(h);by_profile={}
 for p in occurrences:
  if not p['appointment_band']:continue
  key=p['profile'];role=_TS_SW_EN_ROLES[p['source_band']]
  if key in by_profile:raise ValueError('SW source repeats an appointment profile; resolve its role explicitly')
  titles=[role]+([p['qualifier']] if p['qualifier'] else [])
  by_profile[key]=dict(name_listed=p['name_listed'],titles=titles,profile=key,homepage=None,division=p['source_band'],quote_parts=[p['quote_name'],p['source_band']]+([p['qualifier']] if p['qualifier'] else []))
 # Every honorary occurrence must independently identify a real listed appointment.
 # Same profile plus same cleaned name establishes source-local deduplication only.
 for p in occurrences:
  if p['appointment_band']:continue
  existing=by_profile.get(p['profile'])
  if existing is None or existing['name_listed']!=p['name_listed']:raise ValueError('SW honor lacks matching individual appointment/profile')
 return list(by_profile.values())



def tsinghua_sw_old_list(h):
    """Tsinghua School of Software list 2012-2020 (/publish/soft/3655/index.html, 教师名录): `div#s2_right_con` with `<p><strong>band</strong></p>` then a
    `<p>` of names, linked (`<a>`) or plain text separated by spaces. The band (院士, 杰青, 教授, 讲师/助理研究员/助理教授, ...) is the title; honour bands
    repeat people who also sit in 教授 and are kept as written."""
    from bs4 import BeautifulSoup
    root = BeautifulSoup(h, 'html.parser').select_one('div#s2_right_con')
    out, band = [], None
    for p in (root.find_all('p') if root else []):
        strong = p.find('strong')
        text = clean(p.get_text(' ', strip=True).replace('\xa0', ' '))
        if strong is not None and not p.find('a') and clean(strong.get_text(' ', strip=True)) == text:
            band = text
            continue
        if band is None or not text or text == '教师名录':
            continue
        links = p.find_all('a', href=True)
        seen = set()
        for a in links:
            shown = clean(a.get_text(''))
            name = shown.replace(' ', '')
            if name:
                out.append(dict(name_listed=name, quote_name=shown, titles=[band], quote_parts=[shown, band], profile=a['href'], homepage=None, division=None)); seen.add(name)
        rest = clean(' '.join(t for t in p.find_all(string=True) if t.find_parent('a') is None).replace('\xa0', ' '))
        for tok in rest.split():
            if tok and tok not in seen and re.search(r'[\u4e00-\u9fff]{2,4}|[A-Za-z]{2,}', tok) and tok not in ('、', '，'):
                out.append(dict(name_listed=tok, titles=[band], quote_parts=[tok, band], profile=None, homepage=None, division=None))
    return out


def tsinghua_ee_rendered(h):
    """Tsinghua EE faculty page (ryqk/teacher/xxgdzyjs/js2.htm) AFTER JavaScript (tools/js_render_capture.py): `li#yjs_N` institute (`div.type`), then `div.line` rows
    with the rank band in `div.l` (高 级 / 副高级 / 中 级) and the names as `<a>` links in `ul[id^=showdatainfo]`. The raw HTML holds the same list only as embedded JSON."""
    from bs4 import BeautifulSoup
    out = []
    for li in BeautifulSoup(h, 'html.parser').select('li[id^=yjs_]'):
        t = li.select_one('div.type')
        inst = clean(t.get_text(' ', strip=True)) if t else None
        for line in li.select('div.line'):
            band = line.select_one('div.l')
            band = clean(band.get_text('', strip=True)).replace(' ', '').rstrip('：:') if band else None
            for a in line.select('ul a[href]'):
                name = clean(a.get_text(' ', strip=True))
                if name:
                    out.append(dict(name_listed=name, titles=[band] if band else [], profile=a['href'], homepage=None, division=inst))
    return out


def tsinghua_ee_embedded(h):
    """Tsinghua EE faculty page as ARCHIVED (raw HTML, no JavaScript run): the lists are embedded as `qh_data = [{showTitle, fields, url}]` inside
    `function topage_<institute>_<band>(...)`; the institute is `li#yjs_<i>` `div.type` and the band 1/2/3 = 高级 / 副高级 / 中级 (same page as tsinghua_ee_rendered)."""
    import json as _json
    inst = dict(re.findall(r'<li id="yjs_(\d+)">\s*<div class="con">\s*<div class="type">(.*?)</div>', h, re.S))
    band = {'1': '高级', '2': '副高级', '3': '中级'}
    # Bind the data function to its own visible line and target <ul>. The
    # function suffix alone cannot establish a printed appointment category.
    bound = {}
    for line in BeautifulSoup(h, 'html.parser').select('li[id^=yjs_] div.line'):
        heading = line.select_one('div.l')
        target = line.select_one('ul[id]')
        script = line.find('script')
        if not heading or not target or not script:
            continue
        code = script.string or script.get_text()
        function = re.search(r'function topage_(\d+)_(\d+)\(keyword, yjly, szm\)', code)
        item = re.search(r'var qh_itemid = "([^"]+)"', code)
        institute = line.find_parent('li', id=re.compile(r'^yjs_\d+$'))
        printed = heading.get_text('', strip=True).rstrip('：:')
        if (function and item and institute and item[1] == target['id']
                and institute['id'] == 'yjs_' + function[1]
                and re.sub(r'\s+', '', printed) == band.get(function[2])
                and printed in h):
            bound[function.groups()] = printed
    out = []
    for m in re.finditer(r'function topage_(\d+)_(\d+)\(keyword, yjly, szm\)\s*\{\s*var qh_itemid = "[^"]+";\s*var qh_data = (\[.*?\]);', h, re.S):
        i, j, js = m.groups()
        try:
            rows = _json.loads(js)
        except ValueError:
            continue
        fields = {}
        for field in re.finditer(r'"showTitle"\s*:\s*"(?:\\.|[^"\\])*"', js):
            fields[_json.loads('{' + field.group() + '}')['showTitle']] = field.group()
        for e in rows:
            name = clean(e.get('showTitle') or '')
            if name:
                printed = bound.get((i, j))
                quote = fields.get(e.get('showTitle'))
                extra = ({'quote_raw_parts': [quote, printed]} if printed and quote and name in quote else {})
                out.append(dict(name_listed=name, titles=[printed or band.get(j, j)], profile=(e.get('url') or {}).get('asString'), homepage=None, division=clean(inst.get(i, '')) or None, **extra))
    return out


def tsinghua_au_old_list(h):
    """Tsinghua Automation faculty list 2016-2019 (/publish/au/1096/index.html, 在职教师 按研究所划分): `div.box_detail` with an institute `<p>` and tables whose text cells are
    `<div><a>name</a></div><div>title</div>` (the picture cells carry only an image link)."""
    from bs4 import BeautifulSoup
    box = BeautifulSoup(h, 'html.parser').select_one('div.box_detail')
    out, division = [], None
    for el in (box.find_all(['p', 'td']) if box else []):
        if el.name == 'p':
            t = clean(el.get_text(' ', strip=True))
            if t and len(t) <= 14 and re.search(r'所|中心|系', t):
                division = t
            continue
        divs = el.find_all('div', recursive=False)
        if len(divs) >= 2 and divs[0].find('a', href=True):
            shown = clean(divs[0].get_text(''))
            name = shown.replace(' ', '')
            if name:
                out.append(dict(name_listed=name, quote_name=shown, titles=[clean(divs[1].get_text(''))], quote_parts=[shown, clean(divs[1].get_text(''))], profile=divs[0].find('a')['href'], homepage=None, division=division))
    return out


def tsinghua_insc_bands(h):
    """Tsinghua INSC faculty page (szdw_/zzjs.htm): `<p><strong>副教授：</strong></p>` band paragraphs, then paragraphs of name links (some names are plain text)."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'html.parser')
    content = soup.select_one('#vsb_content') or soup
    out, band = [], None
    for p in content.find_all('p'):
        text = clean(p.get_text(' ', strip=True).replace('\xa0', ' '))
        st = p.find('strong')
        label = clean(st.get_text('', strip=True)) if st else ''
        if st is not None and re.fullmatch(r'[^：:]{1,12}[：:]', label):
            band = clean(st.get_text('', strip=True)).rstrip('：:')
            if text == label:
                continue
        if band is None or not text:
            continue
        seen = set()
        for a in p.find_all('a', href=True):
            shown = clean(a.get_text(' ', strip=True))
            name = shown.replace(' ', '')
            if name:
                out.append(dict(name_listed=name, quote_name=shown, titles=[band], profile=a['href'], homepage=None, division=None,
                                quote_parts=[shown, band])); seen.add(name)
        rest = clean(' '.join(t for t in p.find_all(string=True) if t.find_parent('a') is None and t.find_parent('strong') is None).replace('\xa0', ' '))
        for tok in rest.split():
            if tok not in seen and re.fullmatch(r'[\u4e00-\u9fff]{2,4}', tok):
                out.append(dict(name_listed=tok, titles=[band], profile=None, homepage=None, division=None, quote_parts=[tok, band]))
    return out


def tsinghua_me_zh(h):
    """Tsinghua Mechanical Engineering 在职教师 list (szdw/zzjs.htm): `<a word="中级" title=NAME href=...>`; the `word` attribute is the same filter bucket on every row (checked: all 160 live rows say 中级), so it is never kept as a title: names only."""
    from bs4 import BeautifulSoup
    out = []
    for a in BeautifulSoup(h, 'html.parser').select('a[word][title][href]'):
        out.append(dict(name_listed=re.sub(r'[\s\u3000]+', '', a['title']), quote_name=clean(a['title']), titles=[], profile=a['href'], homepage=None, division=None))
    return out


def tsinghua_me_en(h):
    """Tsinghua Mechanical Engineering English faculty list (en/People/Registered_Faculty): `<h2 class=sz_tit>Professor</h2>` bands, then `li.ss a[title]` cards."""
    from bs4 import BeautifulSoup
    out, band = [], None
    for el in BeautifulSoup(h, 'html.parser').select('h2.sz_tit, li.ss a[title][href]'):
        if el.name == 'h2':
            band = clean(el.get_text(' ', strip=True))
        elif band:
            out.append(dict(name_listed=clean(el['title']), titles=[band], quote_parts=[clean(el['title']), band], profile=el['href'], homepage=None, division=None))
    return out


def tsinghua_math_bands(h):
    """Tsinghua Mathematical Sciences faculty list (szdw1/js/ayjs.htm): `<div class="post">教授</div><dl class="deptList">` rank bands with `<dd><a>` name links."""
    from bs4 import BeautifulSoup
    out = []
    for post in BeautifulSoup(h, 'html.parser').select('div.post'):
        dl = post.find_next_sibling('dl')
        if dl is None:
            continue
        band = clean(post.get_text(''))
        for a in dl.select('dd a'):
            shown = clean(a.get_text(''))
            name = shown.replace(' ', '')
            if name:
                out.append(dict(name_listed=name, quote_name=shown, titles=[band], quote_parts=[shown, band], profile=a.get('href'), homepage=None, division=None))
    return out


def tsinghua_bme_cards(h):
    """Bind each BME person card to its own printed faculty-series heading.

    The series names a source category, not an individual academic rank.
    Preserve a spaced printed name separately so every quote stays literal.
    """
    from bs4 import BeautifulSoup
    out = []
    allowed_series = {'教研系列', '研究系列', '教学系列', '实验技术系列'}
    for box in BeautifulSoup(h, 'html.parser').select('div.ny-right'):
        headings = box.select('div.position h2')
        if len(headings) != 1:
            continue
        series = re.split(r'[（(]', clean(headings[0].get_text(' ', strip=True)))[0]
        if series not in allowed_series:
            continue
        for a in box.select('li a[title][href]'):
            label = a.select_one('div.info p')
            if label is None:
                continue
            shown = clean(label.get_text(' ', strip=True))
            name = shown.replace(' ', '')
            if not name or clean(a['title']).replace(' ', '') != name:
                raise ValueError('BME card name does not match its own profile label')
            href = a['href'].strip()
            if not href or re.match(r'javascript:|mailto:|#', href, re.I):
                raise ValueError('BME person card has no individual profile link')
            out.append(dict(name_listed=name, titles=[series], quote_parts=[shown, series],
                            profile=href, homepage=None, division=None,
                            **({'quote_name': shown} if shown != name else {})))
    return out


def tsinghua_dpi_archive(h):
    """DPI's 2017–2025 portal: named cards grouped by institute, including explicitly labelled staff."""
    out = []
    for group in BeautifulSoup(h, 'html.parser').select('div.home3 div.dr div.third[id]'):
        heading = group.find('h5', recursive=False)
        if heading is None:
            continue
        division = clean(heading.get_text(' ', strip=True))
        for card in group.select('ul > li'):
            name = card.find('h6', recursive=False)
            title = card.find('p', recursive=False)
            profile = card.find('a', href=True, recursive=False)
            if name is None or title is None or profile is None:
                continue
            shown = clean(name.get_text(' ', strip=True))
            name = re.sub(r'[\s\u3000]+', '', shown)
            if not re.fullmatch(r'[\u3400-\u4dbf\u4e00-\u9fff·]{2,5}', name):
                continue
            href = profile['href'].strip()
            if not href or re.match(r'javascript:|mailto:|#', href, re.I):
                continue
            role = clean(title.get_text(' ', strip=True))
            if not role or re.search(r'@|\d{5,}|电话|邮箱|\b(?:email|tel)\b', role, re.I):
                continue
            out.append(dict(name_listed=name, titles=[role], profile=href, homepage=None, division=division,
                            **({'quote_name': shown} if shown != name else {})))
    return out


def tsinghua_dpi_json(raw_text):
    """Listing format; title eligibility remains in the charter's title_filter."""
    # Use the existing source-extraction bootstrap; both paths share validation.
    from school_web import extract
    import json_people
    extract.json_blocks(raw_text.encode())  # validate the same original JSON used for quotes
    out = []
    for _group, p in json_people.dpi_teacher_records(json.loads(raw_text)):
        name, title, unit = (p[k].strip() for k in ('teacherName', 'prorank', 'unit'))
        out.append(dict(name_listed=name, titles=[title], profile=p['url'], homepage=None, division=unit,
                        quote_parts=[name, title]))
    return out


def tsinghua_dpi_rendered(h):
    """Tsinghua Precision Instruments faculty page (faculty.dpi.tsinghua.edu.cn/teacher.jsp?...wbtreeid=1052) AFTER JavaScript (tools/js_render_capture.py):
    `li > a[href] .info` cards with `<h3>NAME</h3>`, `<p>职称：TITLE</p>` and `<p>单位：UNIT</p>`. The raw HTML is a shell; the list is loaded by script."""
    from bs4 import BeautifulSoup
    out = []
    for a in BeautifulSoup(h, 'html.parser').select('li > a[href]'):
        h3 = a.select_one('div.info h3')
        if h3 is None:
            continue
        title = unit = None
        for p in a.select('div.info p'):
            t = clean(p.get_text(' ', strip=True))
            if t.startswith('职称：'):
                title = t[3:].strip()
            elif t.startswith('单位：'):
                unit = t[3:].strip()
        out.append(dict(name_listed=clean(h3.get_text(' ', strip=True)).replace(' ', ''), titles=[title] if title else [], profile=a['href'], homepage=None, division=unit))
    return out


# ---- Tsinghua older site eras (stage 1, 2026-11-14): banded text rosters and a few card layouts -------------------------------------------------------
_TS_RANK = (r'(?:[一-鿿]{0,8}(?:教授|研究员|院士|讲师|教师|工程师|实验师|编辑|正高级|副高级|正高|副高|中级|所长|副所长|教研系列|研究系列|实验员)'
            r'[一-鿿/、]{0,16})')
_TS_DIV = r'(?:[一-鿿]{2,20}(?:研究所|研究院|研究中心|中心|学院|系))'
_TS_FACULTY_BAND = re.compile(r'教授|研究员|院士|讲师|教师|教研系列|研究系列|正高|副高|中级')
_TS_NOT_FACULTY = re.compile(r'工程师|实验师|编辑|实验员|所长|博士后')
_TS_STOP = {'教授', '副教授', '讲师', '研究员', '副研究员', '院士', '博士后', '其他', '其它', '暂无', '无', '正高级', '副高级', '中级'}


def _ts_lines(fragment):
    """Text lines of an HTML fragment: block tags and <br> break lines, every link end is a name separator (\\x01); entities and nbsp are plain spaces.
    A label split over tags is joined back ('正 高 级' + '：', '中' + '级：', '设' + '计工程研究所')."""
    h = re.sub(r'(?is)<(script|style)\b.*?</\1>|<!--.*?-->', '', fragment)
    h = re.sub(r'(?i)</a>', '\x01', h)
    h = re.sub(r'(?i)<br\s*/?>|</?(?:p|div|li|ul|tr|td|th|h\d|dd|dt|dl|table)\b[^>]*>', '\n', h)
    h = H.unescape(TAG.sub('', h)).replace('\xa0', ' ').replace('\u3000', ' ')
    h = re.sub(r'(教|院|副教|研|副研|讲|正高|副高)\s+(授|士|究\s*员|师|级)(?=\s*[：:])', lambda m: re.sub(r'\s+', '', m.group(0)), h)
    h = re.sub(r'(正|副)\s*高\s*级', r'\1高级', h)
    h = re.sub(r'(?<![\u4e00-\u9fff])中\s*级(?=\s*[：:]|\s*$)', '中级', h, flags=re.M)
    lines = [ln for ln in h.split('\n') if ln.strip()]
    out = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if out and re.fullmatch(r'\s*[：:]\s*', ln):
            out[-1] = out[-1].rstrip() + '：'
        elif i + 1 < len(lines) and len(ln.strip()) == 1:
            cand = (ln.strip() + lines[i + 1].strip()).replace(' ', '')
            if re.fullmatch(_TS_DIV, cand) or re.fullmatch(_TS_RANK + r'\s*[：:]?', cand):
                out.append(ln.strip() + lines[i + 1].strip())
                i += 1
            else:
                out.append(ln)
        else:
            out.append(ln)
        i += 1
    return out


def _ts_names(text):
    """(name, as printed) pairs in a run of text: separators are 、，; / | spaces and link ends; a one-character token pairs with the next one
    ('周 明' -> 周明, printed '周 明', which is the quote the row needs)."""
    for _ in range(3):
        text = re.sub(r'[（(][^（）()]*[）)]', '', text)
    toks = [t for t in re.split(r'[\x01|、,，;；/\s]+', text) if t]
    out, i = [], 0
    while i < len(toks):
        t = shown = toks[i]
        if re.fullmatch(r'[\u4e00-\u9fff]', t) and i + 1 < len(toks) and re.fullmatch(r'[\u4e00-\u9fff]', toks[i + 1]):
            t, shown, i = t + toks[i + 1], t + ' ' + toks[i + 1], i + 1
        i += 1
        if t in _TS_STOP or re.search(r'教授|研究员|工程师|实验师|实验员|讲师|编辑|院士|所长|主任|书记|助理|博士后|教师', t):
            continue
        if re.fullmatch(r'[\u4e00-\u9fff·]{2,4}', t) or re.fullmatch(r'[A-Z][A-Za-z.\'-]{1,}', t):
            out.append((t, shown))
    return out


def tsinghua_banded_text(h):
    """Tsinghua department rosters written as rank-banded text (old /publish/<dept>/ sites 2016-2020, the VSB math jsml list): lines such as
    `教授：A、B、C`, `副教授：...`, institute headings (`摩擦学研究所`) and rank headings (`正高级`). A name list counts only under a faculty band (教授, 研究员,
    院士, 讲师, ...; 所长, 工程师, 实验师 and 博士后 bands are skipped) and a sentence (`。`) ends the band, so prose never yields names.
    The band is the title, the institute heading the division."""
    soup = BeautifulSoup(h, 'html.parser')
    box = soup.select_one('div.box_detail') or soup.select_one('div.gp-article') or soup.body or soup
    band = division = None
    source_text = clean(box.get_text(''))
    out = []

    def printed_band(label):
        pattern = r'\s*'.join(re.escape(ch) for ch in label)
        match = re.search(pattern + r'(?=\s*[：:（(])', source_text)
        return clean(match.group(0)) if match else label

    def emit(text):
        if band and _TS_FACULTY_BAND.search(band) and not _TS_NOT_FACULTY.search(band):
            for n, shown in _ts_names(text):
                out.append(dict(name_listed=n, titles=[printed_band(band)], profile=None, homepage=None, division=division, quote_parts=[shown, printed_band(band)], **({'quote_name': shown} if shown != n else {})))
    for line in _ts_lines(str(box)):
        for _ in range(3):
            line = re.sub(r'[（(][^（）()]*[）)]', '', line)   # remarks such as （按姓氏拼音排序） and award lists
        if '。' in line:
            if not re.match(r'\s*' + _TS_RANK + r'\s*[：:]', line):
                band = None   # prose, not a name list
                continue
            line = line.replace('。', '')
        line = line.strip()
        if re.fullmatch(_TS_DIV, line.replace(' ', '')):
            division = line.replace(' ', '')
            band = None
            continue
        if re.fullmatch(_TS_RANK, line.replace(' ', '')) and not re.search(r'[：:]', line):
            band = re.sub(r'\s+', '', line)
            continue
        for seg in re.split(r'(?<=[：:])', line):
            if not seg.strip():
                continue
            if seg.rstrip()[-1:] not in '：:':
                emit(seg)
                continue
            body = seg.rstrip()[:-1]
            m = re.search(r'(' + _TS_RANK + r'|' + _TS_DIV + r')\s*$', body.replace('\u0001', ' '))
            if m is None:
                band = None   # an unknown label (学术带头人, 研究方向包括): its names are not a rank band
                continue
            emit(body[:len(body) - len(m.group(0))] if body.endswith(m.group(0)) else '')
            label = re.sub(r'\s+', '', m.group(1))
            if re.fullmatch(_TS_DIV, label) and not re.search(r'教授|研究员|院士|讲师', label):
                division, band = label, None
            else:
                band = label
    return out


def tsinghua_me_column(h):
    """Tsinghua Mechanical Engineering 在职教师 list 2019-2020 (me.tsinghua.edu.cn/column/25_1.html): `<a word="C" href="../essay/..">name</a>` letter-bucket
    links, the same rows as tsinghua_me_zh without the title attribute; names only (spaced names such as '陈 恳' are joined)."""
    out = []
    for a in BeautifulSoup(h, 'html.parser').select('div.tea-text a[word][href]'):
        shown = clean(a.get_text(' ', strip=True))
        name = re.sub(r'[\s\u3000]+', '', shown)
        if name:
            out.append(dict(name_listed=name, titles=[], profile=a['href'], homepage=None, division=None, **({'quote_name': shown} if shown != name else {})))
    return out


def tsinghua_bme_person_table(h):
    """Medicine BME roster: every faculty/staff series, with its own heading.

    Research-and-teaching members sit in area tables; teaching, research and
    technical members have sibling name lists outside those tables.
    """
    out = []
    for item in BeautifulSoup(h, 'html.parser').select('div.content div.cont_item'):
        heading = item.find('h2')
        series = clean(heading.get_text('', strip=True)) if heading else None
        for a in item.select('li a[href*="perId="]'):
            printed = clean(a.get_text(''))
            name = re.sub(r'[\s　]+', '', printed)
            if not name:
                continue
            tr = a.find_parent('tr')
            area = tr.select_one('td.title') if tr else None
            titles = [series] if series else []
            out.append(dict(name_listed=name, quote_name=printed, titles=titles,
                            quote_parts=[printed, *titles], profile=a['href'], homepage=None,
                            division=clean(area.get_text(' ', strip=True)) if area else None))
    return out


_TS_BME_BANDS_BASE='https://www.med.tsinghua.edu.cn/szdw/swyxgcx.htm'
_TS_BME_BANDS={'教研系列','教学系列','研究系列','实验技术系列'}
def tsinghua_bme_med_bands(h):
 soup=BeautifulSoup(h,'html.parser');containers=soup.select('section.n_shizi div.content_li div.fl00')
 if not containers:raise ValueError('BME full faculty-series containers absent')
 out=[];seen=set();profiles=set()
 for box in containers:
  heading=box.select_one('div.title002 h3')
  if heading is None:raise ValueError('BME series container lacks heading')
  band=' '.join(heading.get_text(' ',strip=True).split())
  if band not in _TS_BME_BANDS or band in seen:raise ValueError('Unreviewed/repeated BME series: '+band)
  seen.add(band)
  for a in box.select('a[href]'):
   name=' '.join(a.get_text(' ',strip=True).split());url=urljoin(_TS_BME_BANDS_BASE,a['href']);u=urlsplit(url)
   if not name or u.scheme not in ('http','https') or u.hostname!='www.med.tsinghua.edu.cn' or not u.path.startswith('/info/'):
    raise ValueError('BME person has no literal name or own individual profile')
   if url in profiles:raise ValueError('BME person profile repeated; review source role explicitly')
   profiles.add(url)
   li=a.find_parent('li');area=li.find('h5',recursive=False) if li else None
   division=' '.join(area.get_text(' ',strip=True).split()) if area else None
   out.append(dict(name_listed=name,titles=[band],profile=url,homepage=None,division=division,quote_parts=[name,band]))
 if seen!=_TS_BME_BANDS:raise ValueError('BME complete source lost a reviewed series container')
 return out



def tsinghua_bme_med_areas(h):
    """Tsinghua School of Medicine 生物医学工程系 教研系列 sub-pages 2021-2024 (www.med.tsinghua.edu.cn/szdw/swyxgcx/jyxl/<area>.htm): `div.content_li`
    with `div.title001 h3` research area, then `li a[title][href]` cards; the area is the division, the series (教研系列) the title."""
    out = []
    for box in BeautifulSoup(h, 'html.parser').select('div.content_li'):
        area = box.select_one('div.title001 h3')
        area = clean(area.get_text(' ', strip=True)) if area else None
        for a in box.select('li a[title][href]'):
            name = re.sub(r'[\s　]+', '', a['title'])
            if name:
                out.append(dict(name_listed=name, titles=['教研系列'], profile=a['href'], homepage=None, division=area))
    return out


def tsinghua_air_zh_cards(h):
    """Tsinghua AIR Chinese team pages 2022- (air.tsinghua.edu.cn/airtd/yjtd.htm): `div.yjtd_tit h1` band, then `li` cards whose `<h2>` is `<b>name</b>` followed
    by the title text (院长/讲席教授); the biography paragraph is not kept."""
    out = []
    for box in BeautifulSoup(h, 'html.parser').select('div.yjtd_tit'):
        band = clean(box.get_text(' ', strip=True))
        body = box.find_next_sibling('div', class_='yjtd_nr')
        for li in (body.select('li') if body else []):
            h2, a = li.select_one('h2'), li.select_one('a[href]')
            b = h2.find('b') if h2 else None
            if b is None or not clean(b.get_text(' ', strip=True)):
                continue
            name = re.sub(r'[\s\u3000]+', '', clean(b.get_text(' ', strip=True)))
            title = clean(h2.get_text(' ', strip=True))[len(clean(b.get_text(' ', strip=True))):].strip()
            out.append(dict(name_listed=name, titles=[title] if title else [], profile=a['href'] if a else None, homepage=None, division=band))
    return out


def tsinghua_au_alpha(h):
    """Tsinghua Automation faculty A-Z page 2020- (szdw/jsdw1/aszmcz.htm, 按姓名首字母): `div.list-line div.n-list a div.item` names for every letter on one page,
    no titles; links that are `javascript:;` have no profile."""
    out = []
    for a in BeautifulSoup(h, 'html.parser').select('div.list-line div.n-list a'):
        item = a.select_one('div.item')
        shown = clean(item.get_text(' ', strip=True)) if item else ''
        name = re.sub(r'[\s\u3000]+', '', shown)
        if name:
            href = a.get('href')
            out.append(dict(name_listed=name, titles=[], profile=None if not href or href.startswith('javascript') else href, homepage=None, division=None,
                            **({'quote_name': shown} if shown != name else {})))
    return out


def tsinghua_iiis_people(h):
    """Tsinghua IIIS people page 2016-2025 (iiis.tsinghua.edu.cn/people/, en/people/, zh/people/): a series heading (`教研系列`, ...) then `div.list_team li`
    cards: `div.name a` and the first `div.area` line as the title (院长，教授)."""
    out = []
    for li in BeautifulSoup(h, 'html.parser').select('div.list_team li'):
        a = li.select_one('div.name a')
        if a is None:
            continue
        name = clean(a.get_text(' ', strip=True))
        area = li.select_one('div.area')
        head = li.find_parent('div', class_='list_team')
        series = head.find_previous(class_=re.compile(r'\btitle\b|\btit\b')) if head is not None else None
        out.append(dict(name_listed=name, titles=[clean(area.get_text(' ', strip=True))] if area else [], profile=a.get('href'), homepage=None,
                        division=clean(series.get_text(' ', strip=True)) if series is not None else None))
    return out


def tsinghua_ee_text(h):
    """Tsinghua EE faculty page 2022-2025 as ARCHIVED: plain text after `图片列表`: institute heading (…研究所 / …中心), then `教 授：`, `副教授：`, `讲 师：` ... bands each followed by name tokens."""
    from bs4 import BeautifulSoup
    t = BeautifulSoup(h, 'html.parser').get_text(' ')
    i = t.find('图片列表')
    area = t[i + 4:] if i >= 0 else t
    role_rx = r'((?:副\s*)?教\s*授|讲\s*师|(?:副\s*)?高\s*级|中\s*级|院\s*士|博\s*士\s*后|(?:副\s*)?研\s*究\s*员)\s*[：:]'
    printed_bands = {re.sub(r'\s+', '', m.group(1)): clean(m.group(1)) for m in re.finditer(role_rx, area)}
    area = re.sub(r'([教讲高中副助])\s+([授师级理])', r'\1\2', area)
    out, division, band = [], None, None
    for tok in area.replace('\xa0', ' ').split():
        if re.search(r'版权所有|Copyright', tok):
            break
        if re.search(r'(?:研究所|中心)$', tok) and len(tok) <= 14:
            division, band = tok, None
        elif tok.endswith(('：', ':')):
            parsed_band = tok.rstrip('：:')
            band = printed_bands.get(parsed_band, parsed_band)
        elif band and division and re.fullmatch(r'[\u4e00-\u9fff]{2,4}', tok):
            out.append(dict(name_listed=tok, titles=[band], quote_parts=[tok, band], profile=None, homepage=None, division=division))
        elif re.search(r'版权所有|Copyright', tok):
            break
    return out


def tsinghua_ee_any(h):
    """Tsinghua EE faculty page, any archived template: embedded JSON (2025-09 on), else the rendered DOM, else the 2022-2025 plain-text template."""
    return tsinghua_ee_embedded(h) or tsinghua_ee_rendered(h) or tsinghua_ee_text(h)



def ntu_moss_faculty(h):
    """SCE/SCSE moss_staffac.asp: photo rows, then a literal name and parenthesized rank.

    Keep only that heading and its linked faculty URL. Degrees, contact details and
    research-interest cells are outside the roster evidence emitted here.
    """
    from bs4 import BeautifulSoup
    out = []
    heading = re.compile(r'^(.+?)\s+\(([^()]*(?:Prof(?:essor)?|Lecturer|Research (?:Fellow|Scientist))[^()]*)\)', re.I)
    for tr in BeautifulSoup(h, 'html.parser').find_all('tr'):
        cells = tr.find_all('td', recursive=False)
        if len(cells) < 4 or cells[0].find('img') is None:
            continue
        cell = cells[1]
        match = heading.match(clean(cell.get_text(' ', strip=True)))
        if match is None:
            continue
        name, rank = match.groups()
        link = next((a.get('href') for a in cell.find_all('a', href=True)
                     if clean(a.get_text(' ', strip=True)) == name
                     and re.match(r'https?://', a['href'], re.I)), None)
        out.append(dict(name_listed=name, titles=[rank], profile=link, homepage=None,
                        division=None, quote=match.group(0)))
    return out


def ntu_img_cards(h):
    """NTU SCSE 2021 faculty list (www.ntu.edu.sg/scse/about-us/our-people/faculty, Sitefinity img-card--academic): h3.img-card__title link (honorific + name,
    the DR-NTU profile), the Appointments paragraph (one title per line). The honorific is not part of the name; the e-mail and the biography teaser are dropped."""
    from bs4 import BeautifulSoup
    out = []
    for card in BeautifulSoup(h, 'html.parser').select('.img-card--academic'):
        a = card.select_one('.img-card__title a')
        if a is None:
            continue
        name = re.sub(r'^(?:Emeritus Prof|Adj(?:unct)? (?:Assoc |Asst )?Prof|Assoc Prof|Asst Prof|Prof|Dr|Mr|Ms|Mrs)\s+', '', clean(a.get_text(' ')))
        titles = []
        quote_parts = [clean(a.get_text(' '))]
        for p in card.select('.img-card__interests, .img-card__desc'):
            if 'Appointments:' in p.get_text():
                body = re.sub(r'^.*?Appointments:\s*', '', p.decode_contents(), flags=re.S)
                titles = [clean(x) for x in re.split(r'<br\s*/?>', body, flags=re.I)]
                quote_parts.append(clean(p.get_text(' ', strip=True)))
        out.append(dict(name_listed=name, titles=[t for t in titles if t], profile=a.get('href'), homepage=None, division=None,
                        quote_parts=quote_parts))
    return out


def sjtu_cs_en_institutes(h):
    """SJTU School of Computer Science English faculty list (cs.sjtu.edu.cn/en/Faculty.aspx, archived 2016-2024): one `p.tc` per institute, then
    `div.Faculty` with `<h3>Rank:</h3>` followed by `<ul><li><a href=PeopleDetail.aspx?id=N>Family Given</a>` (pinyin, family name first). Commented-out
    blocks are ignored (the parser drops comments). The rank heading is the listed title; the institute is the division; `(Joint)` stays on the name
    as a title note. name_listed is the name as the page spells it ('Fu Yuxi': family name first)."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('div.Faculty'):
        p_ = box.find_previous_sibling('p')
        division = clean(p_.get_text(' ', strip=True)) if p_ else None
        for h3 in box.find_all('h3'):
            rank = clean(h3.get_text(' ', strip=True)).rstrip(':\uff1a').strip()  # the Chinese list ends its rank headings with a full-width colon
            ul = h3.find_next_sibling('ul')
            for a in (ul.select('li a[href]') if ul else []):
                raw = clean(a.get_text(' ', strip=True))
                note = re.search(r'\((Joint)\)', raw)
                name = re.sub(r'\s*\((?:Joint)\)', '', raw).strip()
                toks_ = name.split()
                listed = name  # as the page spells it (family name first): the row quote must be a substring of the page text
                out.append(dict(name_listed=listed, titles=[rank] + ([note.group(1)] if note else []), profile=a['href'], homepage=None, division=division))
    return out


def sjtu_cs_ajax_teachers(h):
    """SJTU School of Computer Science directory feed (cs.sjtu.edu.cn/active/ajax_teacher_list.html, 2025-): a JSON object whose `content` is HTML,
    one `div.rc-item` per institute: `div.tit .name` is the institute, `div.dt p` the leaders ('所 长：' + linked name) and `div.name-list span a`
    the other teachers. No rank is printed (names only, titles=[]; the leader labels are not kept). name_listed is the name as the page spells it
    with wide spaces folded to one space, so it is a substring of the text listings/scripts/json_people.py renders for the same capture."""
    import json
    from bs4 import BeautifulSoup
    try:
        doc = json.loads(h)
    except ValueError:
        return []
    out = []
    for item in BeautifulSoup((doc.get('content') if isinstance(doc, dict) else '') or '', 'html.parser').select('div.rc-item'):
        nm = item.select_one('div.tit .name')
        division = clean(nm.get_text(' ', strip=True)) if nm else None
        for a in item.select('div.dt a[href], div.name-list a[href]'):
            name = clean(a.get_text(' ', strip=True))
            if name:
                out.append(dict(name_listed=name, titles=[], profile=a['href'], homepage=None, division=division))
    return out

HONORIFIC = re.compile(r'^(Emeritus Prof|Adj(?:unct)? (?:Assoc |Asst )?Prof|Assoc Prof|Asst Prof|Prof|Dr|Mr|Ms|Mrs)\.?\s+')
HONOR_RANK = {'assoc prof': 'Associate Professor', 'asst prof': 'Assistant Professor', 'prof': 'Professor', 'emeritus prof': 'Emeritus Professor'}


def ntu_person(raw, designations):
    """One NTU unit-page entry as the listing row the review reads: the honorific is stripped (its rank, literal on the page, leads the titles),
    'SURNAME, Given' and an upper-case surname become 'Given Surname'."""
    raw = clean(raw.replace('\u200b', ''))
    m = HONORIFIC.match(raw)
    rank = HONOR_RANK.get(m.group(1).lower()) if m else None
    name = raw[m.end():] if m else raw
    if ',' in name:
        fam, giv = [x.strip() for x in name.split(',', 1)]
        name = f'{giv} {fam}'
    name = ' '.join(w.capitalize() if len(w) > 1 and w.isupper() else w for w in name.split())
    titles = ([rank] if rank else []) + [clean(d.replace('\u200b', '')) for d in designations if clean(d.replace('\u200b', ''))]
    return dict(name_listed=name, titles=titles, profile=None, homepage=None, division=None)


def _br_lines(el):
    return [x for x in re.split(r'<br\s*/?>', el.decode_contents(), flags=re.I) if clean(x)]


def ntu_coe_cards(h):
    """NTU College of Engineering sites (EEE, CEE 2026): article.coe-about-leadership__card, h3 name (surname in capitals) and p.__role (rank)."""
    from bs4 import BeautifulSoup
    out = []
    for card in BeautifulSoup(h, 'html.parser').select('article.coe-about-leadership__card'):
        nm = card.select_one('.coe-about-leadership__name')
        if nm is None:
            continue
        role = card.select_one('.coe-about-leadership__role')
        e = ntu_person(nm.get_text(' ', strip=True), [role.get_text(' ', strip=True)] if role else [])
        a = card.select_one('a[href*="dr.ntu.edu.sg"]')
        e['profile'] = a.get('href') if a else None
        out.append(e)
    return out


def ntu_profile_cards(h):
    """NTU profile lists (WKWSCI, ADM, SBS, MAE when rendered): div.profile-row / div.profile-card with a .name-text name and a designation block (lines split on <br>)."""
    from bs4 import BeautifulSoup
    out = []
    for card in BeautifulSoup(h, 'html.parser').select('div.profile-row, div.profile-card'):
        nm = card.select_one('.name-text')
        if nm is None:
            continue
        des = card.select_one('.profile-row-designation, .profile-card-designation')
        a = card.select_one('a[href]')
        e = ntu_person(nm.get_text(' ', strip=True), [clean(x) for x in _br_lines(des)] if des is not None else [])
        e['profile'] = a.get('href') if a else None
        out.append(e)
    return out


def ntu_spms_table(h):
    """NTU SPMS faculty tables: <td><strong>SURNAME, Given</strong><br><span>Rank</span>..."""
    from bs4 import BeautifulSoup
    out = []
    for td in BeautifulSoup(h, 'html.parser').find_all('td'):
        st = td.find('strong', recursive=False)
        sp = td.find('span', recursive=False)
        if st is None or sp is None or ',' not in st.get_text():
            continue
        a = td.find('a', string=re.compile('Profile'))
        e = ntu_person(st.get_text(' ', strip=True), [sp.get_text(' ', strip=True)])
        e['profile'] = a.get('href') if a else None
        out.append(e)
    return out


def ntu_medicine_table(h):
    """NTU Lee Kong Chian School of Medicine faculty table: first cell a link 'Prof Given SURNAME', second cell the appointments split on <br>."""
    from bs4 import BeautifulSoup
    out = []
    for tr in BeautifulSoup(h, 'html.parser').select('table tbody tr'):
        tds = tr.find_all('td', recursive=False)
        if len(tds) < 2:
            continue
        a = [x for x in tds[0].find_all('a') if clean(x.get_text())]
        if not a:
            continue
        e = ntu_person(a[-1].get_text(' ', strip=True), [clean(x) for x in _br_lines(tds[1])])
        e['profile'] = a[-1].get('href')
        out.append(e)
    return out


NTU_FORMATS = ('ntu_coe_cards', 'ntu_profile_cards', 'ntu_spms_table', 'ntu_medicine_table')


def ntu_unit_text(html):
    """Verification text of an NTU unit page read through its format (name + title rows), or None when no NTU format parses it."""
    for fmt in NTU_FORMATS:
        rows = FORMATS[fmt][0](html)
        if rows:
            return ntu_entries_text(rows)
    return None


def ntu_entries_text(rows):
    """Verification text of the parsed rows: 'Name Title Title Profile' per person, the 'Profile' marker ending each entry (cs_related_school.CUT)."""
    return ' '.join(f"{r['name_listed']} {' '.join(r['titles'])} Profile" for r in rows)


def kaist_cs_horiz(h):
    """KAIST School of Computing (cs.kaist.ac.kr/people/faculty, 2016-): li.horiz_item cards, name in p.name (soft hyphens dropped), rank in p.depart,
    the group heading (p.line > span: Professor / Joint Professor / Emeritus / Affiliated / Visiting / Research ..., or the Korean headings) kept as a
    title line and as `division`; office, e-mail and telephone are dropped. Names are as listed: Latin through about 2021, Hangul only afterwards."""
    soup = BeautifulSoup(h, 'html.parser')
    out, group = [], None
    for el in soup.select('p.line, li.horiz_item'):
        if el.name == 'p':
            group = ' '.join(el.get_text(' ', strip=True).split()) or None
            continue
        name_el, depart = el.select_one('p.name'), el.select_one('p.depart')
        if not name_el:
            continue
        printed = ' '.join(name_el.get_text(' ', strip=True).split())
        name = printed.replace('\xad', '')   # the page prints soft hyphens inside names ('Doo\xadHwan'); `quote_name` keeps the printed form for the verbatim quote
        rank = ' '.join(depart.get_text(' ', strip=True).split()) if depart else ''
        fv = el.select_one('[onclick*="facultyView"]')
        m = re.search(r'facultyView\((\d+)', fv.get('onclick', '')) if fv else None
        titles = [x for x in (rank, group) if x]
        if name and titles:
            out.append(dict(name_listed=name, titles=titles, homepage=None, division=group,
                            profile=f'/people/view?idx={m.group(1)}&kind=faculty' if m else None,
                            **({'quote_name': printed} if printed != name else {})))
    return out


def kaist_gsds_people(h):
    """KAIST Graduate School of Data Science people list (gsds.kaist.ac.kr/people): div.people-list-item, the name in the first <strong>; focus area, e-mail and phone are
    dropped. The page prints NO title, so an entry is a discovery name only (titles = []): rank comes from the person's home unit, never from this page."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for it in soup.select('.people-list-item'):
        st = it.select_one('.people-list-item-cont > strong')
        name = ' '.join(st.get_text(' ', strip=True).split()) if st else ''
        if name:
            out.append(dict(name_listed=name, titles=[], homepage=next((a['href'] for a in it.select('a[href^="http"]')), None), division=None, profile=None))
    return out


def umd_cs_faculty(h, sections=None):
    """UMD Computer Science Drupal site 2016- (www.cs.umd.edu/people/faculty): ONE page lists every category under `<h3>` section headings (CS Faculty,
    Emeritus Faculty, Visiting Faculty, Adjunct Faculty, Affiliate Faculty, Post Doctoral Scientists/Research Assistants). 2016-2017 a table grid (`td` with
    `strong.field-content > a` name and `div.views-field-field-faculty-title`), 2018- a bootstrap grid (`div.media-body`: `h4.media-heading > a` name, then the
    title lines up to the first research-area link). The listed title already carries the category ('Affiliate Professor', 'Professor Emeritus'); the section
    heading is kept as `division`. `sections` (a regex on the heading) keeps one category only, so each category is its own slot kind (a main slot would rank
    'Affiliate Professor' as ladder). Post-doc sections are never in a slot. Research areas, e-mail and phone are never returned."""
    out = []
    for part in re.split(r'<h3[^>]*>', h)[1:]:
        head, _, body = part.partition('</h3>')
        division = clean(head)
        if not division or (sections is not None and not re.search(sections, division, re.I)):
            continue
        soup = BeautifulSoup(body, 'html.parser')
        for body_div in soup.select('div.media-body'):
            a = body_div.select_one('h4.media-heading a[href]')
            if not a:
                continue
            lines, cur = [], []
            for node in a.find_parent('h4').next_siblings:
                if getattr(node, 'name', None) == 'br':
                    lines.append(clean(''.join(map(str, cur)))); cur = []
                elif getattr(node, 'name', None) == 'a':
                    break
                else:
                    cur.append(node)
            lines.append(clean(''.join(map(str, cur))))
            titles = [x for x in lines if x]
            name = clean(str(a))
            if name and titles:
                out.append(dict(name_listed=name, titles=titles, profile=a['href'], division=division))
        for cell in soup.select('td'):
            a = cell.select_one('strong.field-content a[href]')
            tt = cell.select_one('div.views-field-field-faculty-title .field-content')
            name, title = (clean(str(a)) if a else ''), (clean(str(tt)) if tt else '')
            if name and title:
                out.append(dict(name_listed=name, titles=[title], profile=a['href'], division=division))
    return out


FORMATS = {
    'ucsd_cse_info_cols': (ucsd_cse_info_cols, re.compile(r'(?!)')),
    'ucsd_jacobs_findprofile': (ucsd_jacobs_findprofile, re.compile(r'(?!)')),
    'ucsd_cse_cards': (ucsd_cse_cards, re.compile(r'(?!)')),
    'umd_cs_faculty': (umd_cs_faculty, re.compile(r'views-field-field-faculty-title|<h3[^>]*>\s*(?:CS|Emeritus|Visiting|Adjunct|Affiliate) Faculty\s*</h3>')),   # UMD section headings, not bare media-heading (TTIC pages carry it too; merge 2026-11-25)
    'umd_cs_main': (lambda h: umd_cs_faculty(h, r'^(?:CS|Emeritus|Visiting) Faculty$'), re.compile(r'(?!)')),
    'umd_cs_affiliates': (lambda h: umd_cs_faculty(h, r'^Affiliate Faculty$'), re.compile(r'(?!)')),
    'umd_cs_adjuncts': (lambda h: umd_cs_faculty(h, r'^Adjunct Faculty$'), re.compile(r'(?!)')),
    'illinois_campus_faculty': (illinois_campus_faculty, re.compile(r'(?!)')),
    'illinois_directory_cards': (illinois_directory_cards, re.compile(r'(?!)')),
    # On the CS affiliate-and-adjunct page these category groups are separate
    # source occurrences: preserve their slot kind without inventing title text.
    'illinois_cs_affiliates': (lambda h: illinois_directory_cards(h, {'cat5'}), re.compile(r'(?!)')),
    'illinois_cs_adjuncts': (lambda h: illinois_directory_cards(h, {'cat3'}), re.compile(r'(?!)')),
    'stanford_cs_legacy': (stanford_cs_legacy, re.compile(r'(?s)Regular Faculty</h3>.*post_form_nam_last')),
    'stanford_cs_cards': (stanford_cs_cards, re.compile(r'(?s)Faculty by Name.*su-person-short-title')),
    'stanford_ee_cards': (stanford_ee_cards, re.compile(r'(?s)<title>[^<]*Stanford (?:EE|Electrical Engineering).*?(?:orglist__display-name|class="description")')),
    'stanford_ee_bulletin': (stanford_ee_bulletin, re.compile(r'(?s)<title>\s*Electrical Engineering\b.*facultytextcontainer')),
    'hit_cs_current_table': (hit_cs_current_table, re.compile(r'(?!)')),
    'berkeley_eecs_faculty': (berkeley_eecs_faculty, re.compile(r'(?!)')),
    'berkeley_eecs_directory': (berkeley_eecs_directory, re.compile(r'(?!)')),
    'mit_csail_pi': (mit_csail_pi, re.compile(r'(?!)')),
    'nus_cs_any': (nus_cs_any, re.compile(r'(?!)')),
    'cuhk_cse_any': (cuhk_cse_any, re.compile(r'(?!)')),
    'cuhk_cse_profile_cards': (cuhk_cse_profile_cards, re.compile(r'class=["\'][^"\']*facultyppl-container')),
    'cuhk_erg_cse_directory': (cuhk_erg_cse_directory, re.compile(r'class="people-dept-wrap"')),
    'cuhk_cse_faculty_table': (cuhk_cse_faculty_table, re.compile(r'class="[^"]*foo-table')),
    'purdue_cs_people': (purdue_cs_people, re.compile(r'class="people-item"')),
    'kaist_cs_horiz': (kaist_cs_horiz, re.compile(r'class="horiz_item"')),
    'kaist_gsds_people': (kaist_gsds_people, re.compile(r'class="people-list-item"')),
    'utaustin_cs_people': (utaustin_cs_people, re.compile(r'views-field-field-contact-faculty-title')),
    'utaustin_cs_faculty_legacy': (utaustin_cs_faculty_legacy, re.compile(r'class="prof-name"')),
    'ustc_cs_cards': (ustc_cs_cards, re.compile(r'class="col_news_list listcon"')),
    'pku_cs_cards': (pku_cs_cards, re.compile(r'class="list15 list15s')),
    'pku_cs_namelist': (pku_cs_namelist, re.compile(r'id="teachernamelist"')),
    'uestc_scse_bands': (uestc_scse_bands, re.compile(r'class="listHead"')),
    'uestc_college_teachers': (uestc_college_teachers, re.compile(r'urltype=tsites\.CollegeTeacherList.*?class="ex_img"', re.S)),
    'whu_cs_legacy': (whu_cs_legacy, re.compile(r'class="j_name_num"')),
    'whu_cs_zrjs': (whu_cs_zrjs, re.compile(r'class="teacher-list-item".*?class="li-xinxi"', re.S)),
    'whu_cs_talents': (whu_cs_talents, re.compile(r'class="talent-item"')),
    'whu_cs_emeritus': (whu_cs_emeritus, re.compile(r'class="teacher-list honored')),
    'seu_department_faculty': (seu_department_faculty, re.compile(r'<title>教师按系别</title>')),
    'hit_teacher_list': (hit_teacher_list, re.compile(r'id="wp_news_w6"')),
    'princeton_cs_faculty': (princeton_cs_faculty, re.compile(r'class="people people-facstaff"|custom_card__container people')),
    'mit_eecs_legacy_faculty': (mit_eecs_legacy_faculty, re.compile(r'class="faculty-list"')),
    'mit_eecs_faculty_cards': (mit_eecs_faculty_cards, re.compile(r'class="facetwp-template"')),
    'ustc_cs_legacy_sidebar': (ustc_cs_legacy_sidebar, re.compile(r'(?!)')),
    'ntu_coe_cards': (ntu_coe_cards, re.compile(r'coe-about-leadership__card')),
    'ntu_profile_cards': (ntu_profile_cards, re.compile(r'ntu-profile-list')),
    'ntu_spms_table': (ntu_spms_table, re.compile(r"<strong[^>]*>[A-Z][A-Z' -]+, [A-Z]")),
    'ntu_medicine_table': (ntu_medicine_table, re.compile(r'Faculty and Joint Faculty')),
    'ntu_moss_faculty': (ntu_moss_faculty, re.compile(r'(?!)')),
    'ntu_img_cards': (ntu_img_cards, re.compile(r'img-card--academic')),
    'tsinghua_ee_any': (tsinghua_ee_any, re.compile(r'(?!)')),
    'tsinghua_banded_text': (tsinghua_banded_text, re.compile(r'(?!)')),
    'tsinghua_me_column': (tsinghua_me_column, re.compile(r'(?!)')),
    'tsinghua_bme_person_table': (tsinghua_bme_person_table, re.compile(r'(?!)')),
    'tsinghua_bme_med_bands': (tsinghua_bme_med_bands, re.compile(r'(?!)')),
    'tsinghua_bme_med_areas': (tsinghua_bme_med_areas, re.compile(r'(?!)')),
    'tsinghua_iiis_people': (tsinghua_iiis_people, re.compile(r'(?!)')),
    'tsinghua_au_alpha': (tsinghua_au_alpha, re.compile(r'(?!)')),
    'tsinghua_air_zh_cards': (tsinghua_air_zh_cards, re.compile(r'(?!)')),
    'tsinghua_ee_text': (tsinghua_ee_text, re.compile(r'图片列表.{0,3000}?(?:教\s*授|副教授)\s*[：:]', re.S)),
    'tsinghua_au_old_list': (tsinghua_au_old_list, re.compile(r'<table[^>]*uetable')),
    'tsinghua_insc_bands': (tsinghua_insc_bands, re.compile(r'(?!)')),
    'tsinghua_dpi_archive': (tsinghua_dpi_archive, re.compile(r'(?!)')),
    'tsinghua_dpi_json': (tsinghua_dpi_json, re.compile(r'(?!)')),
    'tsinghua_dpi_rendered': (tsinghua_dpi_rendered, re.compile(r'(?!)')),
    'tsinghua_me_zh': (tsinghua_me_zh, re.compile(r'(?!)')),
    'tsinghua_me_en': (tsinghua_me_en, re.compile(r'(?!)')),
    'tsinghua_math_bands': (tsinghua_math_bands, re.compile(r'(?!)')),
    'tsinghua_bme_cards': (tsinghua_bme_cards, re.compile(r'(?!)')),
    'tsinghua_ee_embedded': (tsinghua_ee_embedded, re.compile(r'function topage_\d_\d\(keyword, yjly, szm\)')),
    'tsinghua_ee_rendered': (tsinghua_ee_rendered, re.compile(r'id="showdatainfo')),
    'tsinghua_sw_english_bands': (tsinghua_sw_english_bands, re.compile(r'(?!)')),
    'tsinghua_sw_old_list': (tsinghua_sw_old_list, re.compile(r'id="s2_right_con"[^>]*>.{0,400}教师名录', re.S)),
    'tsinghua_cs_old_list': (tsinghua_cs_old_list, re.compile(r'class="box_detail"[^<]*<h1[^>]*>.{0,200}在职教师名录', re.S)),
    'tsinghua_iiis_media': (tsinghua_iiis_media, re.compile(r'class="color_danger"')),
    'vt_main': (lambda h: vt_directory(h, 'main'), re.compile(r'(?!)')),
    'vt_courtesy': (lambda h: vt_directory(h, 'courtesy'), re.compile(r'(?!)')),
    'vt_affiliate': (lambda h: vt_directory(h, 'affiliate'), re.compile(r'(?!)')),
    'vt_adjunct': (lambda h: vt_directory(h, 'adjunct'), re.compile(r'(?!)')),
    'vt_emeritus': (lambda h: vt_directory(h, 'emeritus'), re.compile(r'(?!)')),
    'hkust_faculty_any': (hkust_faculty_any, re.compile(r'(?!)')),
    'zju_cs_teacher_cards': (zju_cs_teacher_cards, re.compile(r'class="teacher-card"')),
    'sjtu_cs_en_institutes': (sjtu_cs_en_institutes, re.compile(r'class="Faculty"')),
    'sjtu_cs_ajax_teachers': (sjtu_cs_ajax_teachers, re.compile(r'rc-item')),
    'zju_cs_zuzhi_names': (zju_cs_zuzhi_names, re.compile(r'class="zuzhi"')),
    'zju_cs_en_faculty_list': (zju_cs_en_faculty_list, re.compile(r'class=.tearch_class.>[^<]*Institute|class=.tearch_class.>State Key Lab|class="sublist_title"')),
    'zju_cs_old_jiaoshiml': (zju_cs_old_jiaoshiml, re.compile(r'class="szdw"')),
    'zju_cad_fixed_researchers': (zju_cad_fixed_researchers, re.compile(r'class="zhuwenn"')),
    'zju_cad_fixed_researchers_2025': (zju_cad_fixed_researchers_2025, re.compile(r'elementor-heading-title[^>]*>院士<')),
    'zju_cst_szdw_names': (zju_cst_szdw_names, re.compile(r'class="wp_articlecontent"[^>]*>\s*<div[^>]*paging_content[^>]*>\s*<table')),
    'zju_isee_table': (zju_isee_table, re.compile(r'class="zp"')),
    'zju_ee_teach_list': (zju_ee_teach_list, re.compile(r'class="teach-list"|class="introduce">\s*<h3>')),
    'zju_math_teachers_asp': (zju_math_teachers_asp, re.compile(r'teacher_intro\.asp\?userid=')),
    'zju_cse_teacher_list': (zju_cse_teacher_list, re.compile(r'class="teacher-box1">\s*<h3 class="research-name"')),
    'tsinghua_cs_list': (tsinghua_cs_list, re.compile(r'class="people01-nr"')),
    'tsinghua_sw_names': (tsinghua_sw_names, re.compile(r'class="group-title"')),
    'tsinghua_iiis_cards': (tsinghua_iiis_cards, re.compile(r'class="ls16 flex"')),
    'tsinghua_au_cards': (tsinghua_au_cards, re.compile(r'class="list13 flex"|class="teacher-list"')),
    'tsinghua_air_cards': (tsinghua_air_cards, re.compile(r'class="yjtd_tit"')),
    'hkust_faculty_table': (hkust_faculty_table, re.compile(r'(?!)')),
    'toronto_legacy_faculty': (toronto_legacy_faculty, re.compile(r'(?!)')),
    'toronto_full_directory': (toronto_full_directory, re.compile(r'(?!)')),
    'toronto_research': (lambda h: toronto_directory(h, 'researchstream'), re.compile(r'(?!)')),
    'toronto_teaching': (lambda h: toronto_directory(h, 'teachingstream'), re.compile(r'(?!)')),
    'toronto_emeriti': (lambda h: toronto_directory(h, 'emeriti'), re.compile(r'(?!)')),
    'toronto_cross': (lambda h: toronto_directory(h, 'crossappointed'), re.compile(r'(?!)')),
    'toronto_status': (lambda h: toronto_directory(h, 'statusonly'), re.compile(r'(?!)')),
    'toronto_adjunct': (lambda h: toronto_directory(h, 'adjunct'), re.compile(r'(?!)')),
    'cambridge_profile': (cambridge_profile, re.compile(r'class="cst-job-titles')),
    'oxford_person_index': (oxford_person_index, re.compile(r'class="personIndex"')),
    'cambridge_directory': (cambridge_directory, re.compile(r'views-field-field-sd-classifications-ref')),
    'cambridge_academic_staff': (cambridge_academic_staff, re.compile(r'<title>[^<]*Academic staff')),
    'epfl_ic_legacy': (epfl_ic_legacy, re.compile(r'class="g-span-1_4"')),
    'epfl_ic_contact': (epfl_ic_contact, re.compile(r'class="contact-list-row"')),
    'eecs_table': (eecs_table, re.compile(r'<b>Division:</b>', re.I)),
    'eecs_wp': (eecs_wp, re.compile(r"class=['\"]eecs_person_wrapper['\"]")),
    'uc_cs_table': (uc_cs_table, re.compile(r'<tr class="(?:odd|even)[^"]*">.*?(?:Personal website|Research Interests)', re.S)),
    'uc_people_li': (uc_people_li, re.compile(r'<li class="mix ')),
    'uc_card': (uc_card, re.compile(r'card card--person')),
    'galton_cells': (galton_cells, re.compile(r'</strong>(?:</a>)?\s*<br\s*/?>\s*<span class="text">')),
    'ttic_media': (ttic_media, re.compile(r'class="media-heading"')),
    'ttic_table': (ttic_table, re.compile(r'<td><strong>')),
    'gt_people': (gt_people, re.compile(r'class="gt-person-box')),
    'gt_card': (gt_card, re.compile(r'class="card-block__title"')),
    'ece_old': (ece_old, re.compile(r'class="field-full-name"')),
    'ece_new': (ece_new, re.compile(r'field--name-field-person-official-job-title')),
    'isye_old': (isye_old, re.compile(r'<!-- Person -->')),
    'seas_directory': (seas_directory, re.compile(r'person__detailed-name')),
    'seas_directory_d7': (seas_directory_d7, re.compile(r'field-name-field-primary-title')),
    'wse_entity': (wse_entity, re.compile(r'class="entity_list_item"')),
    'wse_contact': (wse_contact, re.compile(r'class="contact_block"')),
    'jhu_cs_faculty_card': (jhu_cs_faculty_card, re.compile(r'class="highlight-box faculty-member-card"')),
    'jhu_bme_faculty': (jhu_bme_faculty, re.compile(r'class="zn-faculty-profile\s*"')),
    'jhu_bme_complete_faculty': (jhu_bme_complete_faculty, re.compile(r'JHU BME complete faculty listing')),
    'wu_teaser': (wu_teaser, re.compile(r'class="faculty-directory__teaser"')),
    'isye_card': (isye_card, re.compile(r'class="w-100 px-0 pt-0 person-name"')),
    'uw_allen_cards': (uw_allen_cards, re.compile(r'aria-label="Read the bio for')),
    'uw_stat_people': (uw_stat_people, re.compile(r'(?s)\A(?=.*stat\.uw\.edu)(?=.*class="field-content person-name").*views-field-field-position')),
    'uw_ee_mainlist': (uw_ee_mainlist, re.compile(r'<table class="mainlist">')),
    'uw_allen_directory': (uw_allen_directory, re.compile(r"(?s)class=['\"](?:directory-name|people-short-listing-name)['\"]>\s*<a href=['\"][^'\"]*cs\.washington\.edu")),
    'uw_ece_staff': (uw_ece_staff, re.compile(r'class="stafftemplate--entry"')),
    'uw_ischool_card': (uw_ischool_card, re.compile(r'<article aria-label="[^"]*" id="card-[^"]*" class="card clearfix" data-type=')),
    'uw_amath_directory': (uw_amath_directory, re.compile(r'class="directory-item__name"')),
    'uw_hcde_columns': (uw_hcde_columns, re.compile(r'<h2><a href="[^"]+"[^>]*><strong>')),
}


def cornell_cs_legacy(h):
    """Cornell CS site 2016-2017 (www.cs.cornell.edu/people/faculty): div.person, name in h2 (a link), the title lines of the first <p> of div.info up to the 'Ph.D.' line."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('div.person'):
        info = box.select_one('div.info')
        name_el = info.select_one('h2') if info else None
        if not name_el:
            continue
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        link = name_el.find('a', href=True)
        p = info.find('p')
        lines = []
        if p:
            for frag in re.split(r'<br\s*/?>', str(p), flags=re.I):
                t = clean(frag)
                if not t or re.match(r'(?:ph\.?d|m\.?s|b\.?s|sc\.?d|d\.?phil)\b', t, re.I) or t.lower().startswith('research'):
                    break
                lines.append(t)
        if name and lines:
            out.append(dict(name_listed=name, titles=lines, homepage=link['href'] if link else None, division=None, profile=None,
                            quote_parts=[name, *lines]))
    return out


def cornell_cis_directory(h):
    """Bowers CIS Drupal directory 2018- (cs/infosci/stat.cornell.edu people pages and /directory): div.person-listing holding h6.text-primary (the name, a link) and
    strong.inline-field (rank) followed by span.inline-field parts ('; Department, Field Member'; the '; Ph.D., ...' part is dropped). 2024- nests a second div.person-listing
    inside the first: only the outer one that owns the h6 counts."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('div.person-listing'):
        name_el = box.find('h6', recursive=False)
        if not name_el:
            continue
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        link = name_el.find('a', href=True)
        def owned(node):
            # Newer cards put fields in an extra person-listing wrapper without
            # a name. Stop at the nearest wrapper that owns a direct name.
            return next((p for p in node.parents if p.name == 'div' and 'person-listing' in (p.get('class') or [])
                         and p.find('h6', recursive=False) is not None), None) is box

        rank = next((p for p in box.select('strong.inline-field') if owned(p)), None)
        parts = []
        for sp in box.select('span.inline-field'):
            if not owned(sp):
                continue
            t = ' '.join(sp.get_text(' ', strip=True).split()).lstrip('; ').strip()
            if t and not re.match(r'(?:ph\.?d|m\.?s|b\.?s|sc\.?d|d\.?phil)\b', t, re.I):
                parts.append(t)
        title = ' '.join(rank.get_text(' ', strip=True).split()) if rank else ''
        titles = ([title] if title else []) + parts
        if name and titles:
            out.append(dict(name_listed=name, titles=titles, homepage=link['href'] if link else None, division=None, profile=None,
                            quote_parts=[name, *titles]))
    return out


def cornell_cis_index_cards(h):
    """Bowers CIS Drupal 10 faculty index 2025-08- (www.cs.cornell.edu/directory/index, one page): div.directory-card in div.directory-container--condensed; the name in div.name, the
    position titles in div.position-titles, then the 'College/Department' and 'Profile Type' values ('Faculty (Emeritus)') kept as extra title lines; e-mail (also obfuscated) is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.directory-card'):
        name_el = card.select_one('div.name')
        if not name_el:
            continue
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        titles = [' '.join(x.get_text(' ', strip=True).split()) for x in card.select('div.position-titles div.field__item')]
        for lab in card.select('div.card-content-group-subgroup'):
            label = lab.select_one('div.label')
            val = lab.select_one('div.item-content')
            if label and val and label.get_text(' ', strip=True) in ('College/Department', 'Profile Type'):
                titles.append(' '.join(val.get_text(' ', strip=True).split()))
        a = card.select_one('div.name a[href]') or card.select_one('a[href^="/people/"]')
        if name and titles:
            titles = [t for t in titles if t]
            out.append(dict(name_listed=name, titles=titles, homepage=None, division=None, profile=a['href'] if a else None,
                            quote_parts=[name, *titles]))
    return out


FORMATS.update({
    'cornell_cs_legacy': (cornell_cs_legacy, re.compile(r'<div class="people-list">\s*<div class="person">')),
    'cornell_cis_directory': (cornell_cis_directory, re.compile(r'class="person-listing"')),
    'cornell_cis_index_cards': (cornell_cis_index_cards, re.compile(r'directory-container--condensed')),
})


def parse(h, fmt=None):
    """(format name, entries); (None, []) when no format matches."""
    if fmt:
        return fmt, FORMATS[fmt][0](h)
    for name, (fn, det) in FORMATS.items():
        if det.search(h):
            return name, fn(h)
    return None, []


def _cas_pager_total(html):
    """CAS TRS pager ('共9页' beside index_N.html links): total pages when the capture is one of several, else 0 (CASIA, ICT rank pages)."""
    m = re.search(r'共\s*(\d+)\s*页', html) or re.search(r'data-pagecount="(\d+)"', html)
    return int(m.group(1)) if m and int(m.group(1)) > 1 and re.search(r"href=['\"]?index_\d+\.html", html) else 0


def is_paged(html):
    """A capture of one page of a paged directory (pager markers and a ?page=N or ?pg=N link): it parses to a few people while the rest sit on pages
    the archive may not hold (UChicago CS 2017: 5 of about 45). listing_rows.py reports it and plan_fetch.charter_usable rejects it."""
    pager_marker = re.search(r'class=["\'][^"\']*\b(?:pager|pagination)\b', html) or re.search(r'>\s*Show More\s*<', html, re.I)
    query_pager = bool(pager_marker and
                       re.search(r'(?:[?&]|&amp;)(?:page=(?:%2C|,)?[1-9]\d*|pg=(?:[2-9]|[1-9]\d+))', html))
    wp = re.search(r'<em class="all_pages">\s*(\d+)\s*</em>', html)
    uestc = re.search(r'\bPAGENUM=([2-9]|[1-9]\d+)\b', html)
    sitebuilder = 'class="p_pages"' in html and bool(re.search(r'class="p_no"><a href="[^"]+/\d+\.htm"', html))   # Webplus p_pages pager (PKU CS)
    onethink = bool(re.search(r'class="onethink pagination[^"]*"[^>]*>(?:(?!</div>).)*?<a class="num" href="index\d+\.htm"', html, re.S))   # PKU WICT cards (indexN.htm)
    smu = smu_rendered_page_proof(html) if 'smu-faculty-pagination' in html else None
    korea = 'pro_list' in html and bool(re.search(r'article\.offset=[1-9]\d*', html))
    return query_pager or korea or bool(uestc) or sitebuilder or onethink or bool(_cas_pager_total(html)) or bool('class="wp_paging' in html and wp and int(wp.group(1)) > 1) or bool(smu and smu[1] > 1)


def page_links(html, base_url):
    """{n: absolute url} of the other pages a paged directory links (`?page=N`, `?title=&amp;page=N`), n >= 1, same path as `base_url`. Pages the pager
    only elides ('1 2 3 ... last') are filled in from the largest linked number by substituting it into a linked URL, so the result covers 1..last.
    Used by plan_fetch to fetch every page of a paged slot (R3, Georgia Tech friction 10: the pipeline took one page for a whole half-year)."""
    import urllib.parse
    base_url = re.sub(r'^(https?://[^/]+?):(?:80|443)(?=/|$)', r'\1', base_url)   # Wayback keeps ':80' in the original of old captures; its CDX does not match it
    base = urllib.parse.urlsplit(base_url)
    if 'pro_list' in html and 'article.offset=' in html:
        pages = {}
        for link in BeautifulSoup(html, 'html.parser').select('.paging a[href]'):
            url = urllib.parse.urljoin(base_url, link['href'])
            parsed = urllib.parse.urlsplit(url)
            params = dict(urllib.parse.parse_qsl(parsed.query))
            if parsed.netloc != base.netloc or parsed.path != base.path or not {'article.offset', 'articleLimit'} <= params.keys():
                continue
            offset, limit = int(params['article.offset']), int(params['articleLimit'])
            if limit > 0 and offset > 0 and offset % limit == 0:
                pages[offset // limit] = url
        if pages:
            template = pages[max(pages)]
            limit = int(dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(template).query))['articleLimit'])
            return {n: re.sub(r'(?<=article.offset=)\d+', str(n * limit), template) for n in range(1, max(pages) + 1)}
        return {}
    # CAS TRS pager: page 1 is the directory, page N+1 is index_N.html (CASIA researcher lists)
    cas_total = _cas_pager_total(html)
    if cas_total:
        root = re.sub(r'index(?:_\d+)?\.html$', '', base_url)
        return {n: urllib.parse.urljoin(root, f'index_{n}.html') for n in range(1, cas_total)}
    # Visual SiteBuilder's college directory uses one-based PAGENUM; page 1
    # is the base URL and its last-page link gives the required page count.
    if 'urltype=tsites.CollegeTeacherList' in html:
        paged = re.findall(r'href="([^\"]*\bPAGENUM=(\d+)[^\"]*)"', html)
        pages = [(int(n), urllib.parse.urljoin(base_url, H.unescape(href))) for href, n in paged]
        pages = [(n, url) for n, url in pages if urllib.parse.urlsplit(url).path == base.path
                 and urllib.parse.urlsplit(url).netloc == base.netloc and n >= 2]
        if pages:
            template = pages[0][1]
            last = max(n for n, _ in pages)
            return {n - 1: re.sub(r'(?<=PAGENUM=)\d+', str(n), template, count=1)
                    for n in range(2, last + 1)}
    # Webplus `p_pages` pager with reverse-numbered files (PKU CS: page 2 of 12 is `jyxl/11.htm`, the last page `jyxl/1.htm`); the last page number K gives
    # display page n the file K - n + 1.
    wpp = re.findall(r'class="p_no"><a href="([^"]*?)(\d+)\.htm">(\d+)</a>', html)
    if 'class="p_pages"' in html and wpp:
        last = max(int(n) for _, _, n in wpp)
        prefix = wpp[0][0]
        if last > 1:
            return {n - 1: urllib.parse.urljoin(base_url, f'{prefix}{last - n + 1}.htm') for n in range(2, last + 1)}
    # PKU WICT `onethink pagination`: page 1 is index.htm, page N+1 is indexN.htm (the pager lists every page number)
    ot = re.findall(r'<a class="num" href="index(\d+)\.htm"', html) if 'onethink pagination' in html else []
    if ot:
        return {int(n): urllib.parse.urljoin(base_url, f'index{n}.htm') for n in sorted(set(ot), key=int)}
    found = {}
    for href in re.findall(r'href="([^"]*[?&;](?:page|pg)=(?:%2C|,)?\d+[^"]*)"', html):
        u = urllib.parse.urljoin(base_url, H.unescape(href))
        sp = urllib.parse.urlsplit(u)
        if sp.path.rstrip('/') != base.path.rstrip('/') or sp.netloc.lower().split(':')[0] != base.netloc.lower().split(':')[0]:
            continue
        m = re.search(r'(?:^|&)(page|pg)=(?:%2C|,)?(\d+)', sp.query)
        if m:
            n = int(m.group(2)) - (1 if m.group(1) == 'pg' else 0)
            if n >= 1:
                found.setdefault(n, u)
    # Chinese university sites built with Webplus use /list2.htm, /list3.htm
    # rather than a query parameter. The all_pages marker establishes the
    # required count even when the pager elides middle links.
    if 'class="wp_paging' in html and re.fullmatch(r'.*/list(?:\d+)?\.htm', base.path):
        m = re.search(r'<em class="all_pages">\s*(\d+)\s*</em>', html)
        if m and int(m.group(1)) > 1:
            base_dir = base.path.rsplit('/', 1)[0]
            return {n - 1: f'{base.scheme}://{base.netloc}{base_dir}/list{n}.htm'
                    for n in range(2, int(m.group(1)) + 1)}
    if not found:
        return {}
    tmpl = found[min(found)]
    return {n: found.get(n) or re.sub(r'(^|[?&])(page|pg)=((?:%2C|,)?)\d+',
                                      lambda m: f'{m.group(1)}{m.group(2)}={m.group(3)}{n + (m.group(2) == "pg")}',
                                      tmpl, count=1)
            for n in range(1, max(found) + 1)}


def letter_links(html, base_url):
    """{letter: absolute url} of an A-Z index under the listing's own path (`/people/faculty/a`, one link per letter that has people): the other way a
    Drupal 9 directory is paged. Georgia Tech's `?page=N` pages are mostly unarchived but its letter pages are, so plan_fetch falls back to them."""
    import urllib.parse
    base_url = re.sub(r'^(https?://[^/]+?):(?:80|443)(?=/|$)', r'\1', base_url)
    base = urllib.parse.urlsplit(base_url)
    out = {}
    for href in re.findall(r'href="([^"]+)"', html):
        sp = urllib.parse.urlsplit(urllib.parse.urljoin(base_url, H.unescape(href)))
        m = re.fullmatch(re.escape(base.path.rstrip('/')) + r'/([A-Za-z])/?', sp.path)
        if m and sp.netloc.lower() == base.netloc.lower() and not sp.query:
            out.setdefault(m.group(1).lower(), f'{sp.scheme}://{sp.netloc}{sp.path}')
    return out


def whu_cs_rank_table(h):
    """Wuhan CS's unpaged ASP roster: printed name and rank, no contact fields."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('table tr'):
        name_cell = row.select_one('td.w1')
        rank_cell = row.select_one('td.w4')
        link = name_cell.select_one('a[href]') if name_cell else None
        if not link or not rank_cell or not re.search(r'(?:^|/)teacherinfo\.aspx\?id=\d+', link['href']):
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = ' '.join(rank_cell.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], homepage=None,
                            division=None, profile=link['href']))
    return out


FORMATS['whu_cs_rank_table'] = (whu_cs_rank_table, re.compile(r'(?!)'))


# ---- Carnegie Mellon School of Computer Science units (Stage 1, 2026-11-13): one reader per site era -----------------------------------------
# CMU's seven SCS units changed platform two to four times between 2016 and 2026 (Drupal 7 views tables, ISR/MLD hand-built bio pages,
# a WordPress 'Connections' directory, Fusion/Toolset cards, the 2022 Hugo-style filterable cards). Slots name the era's reader in
# schools/cmu.toml; none of them auto-detects (the detector never matches), so a page is only read by the era that names it.
_CMU_LEAD = re.compile(r'^(?:Dr|Prof|Professor)\.?\s+', re.I)


def _cmu_t(node):
    return ' '.join(node.get_text(' ', strip=True).split()) if node is not None else ''


def _cmu_entry(name, titles, href=None, division=None):
    name = _CMU_LEAD.sub('', ' '.join((name or '').split())).strip(' ,')
    titles = [t for t in (' '.join(x.split()) for x in titles) if t]
    return dict(name_listed=name, titles=titles, homepage=None, division=division, profile=href) if name else None


def cmu_scs_views_table(h):
    """CSD directory/faculty (Drupal 7 views table 2016-2023, people/faculty 2024-2026) and the all-people directory.
    Name cells: 'Last' + 'First' cells (2016-2018), one 'Last, First' link (2019-2024), or the link followed by the title line (2026); the title cell
    carries 'prof-title' or 'professional-title'. Office, phone and e-mail cells are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('tbody tr'):
        cells = {}
        for td in tr.find_all('td', recursive=False):
            for c in td.get('class') or []:
                cells[c] = td
        last = next((v for k, v in cells.items() if k.endswith('field-computed-last-name')), None)
        first = next((v for k, v in cells.items() if k.endswith('field-computed-first-name')), None)
        lone = next((v for k, v in cells.items() if k.endswith('views-field-field-first-name')), None)
        title_cell = next((v for k, v in cells.items() if 'prof-title' in k or 'professional-title' in k), None)
        name_cell = last or lone
        if name_cell is None:
            continue
        link = name_cell.select_one('a[href]')
        name = _cmu_t(link) if link else _cmu_t(name_cell)
        printed = None
        if first is not None:   # two cells: the page prints 'Last First' (no comma); the entry keeps 'Last, First'
            printed = f'{name} {_cmu_t(first)}'
            name = f'{name}, {_cmu_t(first)}'
        if not name or name.lower().startswith('name'):
            continue
        titles = [_cmu_t(title_cell)] if title_cell is not None else []
        if not titles and link is not None:
            for sib in link.next_siblings:   # 2026: the link, <br>, the title, <br>, then office lines
                text = ' '.join(str(sib).split()) if isinstance(sib, str) else ''
                if text:
                    titles = [text]
                    break
        e = _cmu_entry(name, titles, link['href'] if link else None)
        if e:
            if printed:
                e['quote_name'] = ' '.join(printed.split())
            out.append(e)
    return out


def cmu_lti_directory(h):
    """LTI directory/all/154/N (Drupal 7 views grid 2016-2024): td.col-N, h2 name in a profile link, div.field-computed-prof-title."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for td in soup.select('td[class*="col-"]'):
        h2 = td.select_one('h2')
        title = td.select_one('.views-field-field-computed-prof-title')
        if h2 is None or title is None:
            continue
        a = h2.find_parent('a', href=True)
        e = _cmu_entry(_cmu_t(h2), [_cmu_t(title)], a['href'] if a else None)
        if e:
            out.append(e)
    return out


def cmu_filterable_cards(h, sections=None):
    """Hugo-style filterable cards (LTI lti.cmu.edu/people/faculty 2024-, S3D faculty-index 2022-): div.filterable, h2 > a.name, optional h3 title.
    `sections` limits the read to div.section-id ids (LTI: core-faculty-bios; its affiliated and adjunct sections are other slots' groups)."""
    soup = BeautifulSoup(h, 'html.parser')
    roots = [d for d in soup.select('div.section-id') if sections is None or d.get('id') in sections] or [soup]
    out = []
    for root in roots:
        for card in root.select('div.filterable'):
            h2 = card.select_one('h2')
            if h2 is None:
                continue
            h3 = card.select_one('h3')
            a = h2.select_one('a[href]')
            e = _cmu_entry(_cmu_t(h2), [_cmu_t(h3)] if h3 is not None else [], a['href'] if a else None)
            if e:
                out.append(e)
    return out


def cmu_lti_cards(h):
    return cmu_filterable_cards(h, {'core-faculty-bios'})


def cmu_bio_h1_h2(h):
    """ISR and MLD hand-built bio pages 2016-2017H1 (people/core-faculty.html): <h1>Name</h1><h2>Title</h2> per person after the page's own heading."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h1 in soup.select('#mainContent h1, div.content h1'):
        h2 = h1.find_next_sibling('h2')
        nxt = h1.find_next_sibling(['h1', 'h2'])
        if h2 is None or nxt is not h2:
            continue
        e = _cmu_entry(_cmu_t(h1), [_cmu_t(h2)])
        if e:
            out.append(e)
    return out


def cmu_bio_h2_h3(h):
    """ISR and MLD bio pages and cards 2017H2-2026 (people/core-faculty.html): <h2>Name</h2> (a link on the card pages) followed by <h3>Title</h3>;
    an <h2> without an <h3> right after it is page furniture."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h2 in soup.select('h2'):
        h3 = h2.find_next_sibling()
        while h3 is not None and h3.name not in ('h2', 'h3', 'h1', 'h4') and h3.name in ('p', 'span') and not _cmu_t(h3):
            h3 = h3.find_next_sibling()
        if h3 is None or h3.name != 'h3' or h3.get('class') and 'collapsed' in h3['class']:
            continue
        a = h2.select_one('a[href]')
        e = _cmu_entry(_cmu_t(h2), [_cmu_t(h3)], a['href'] if a else None)
        if e:
            out.append(e)
    return out


def cmu_ri_legacy(h):
    """RI ri_people.html?fcode=N (2016): one table per person, name in a bold link, the title in the next row's <b>; contact rows are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for font in soup.select('table font[style*="font-weight:bold"]'):
        a = font.select_one('a[href]')
        tr = font.find_parent('tr')
        nxt = tr.find_next_sibling('tr') if tr is not None else None
        b = nxt.find('b') if nxt is not None else None
        if a is None or b is None:
            continue
        e = _cmu_entry(_cmu_t(a), [_cmu_t(b)], a['href'])
        if e:
            out.append(e)
    return out


def cmu_ri_cards(h):
    """RI people/faculty (WordPress 2017-2026: a table, div.RIperson, then div.ri_person): <strong><a>Name</a></strong>, then the title line before the next <br>."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for strong in soup.select('strong'):
        a = strong.find('a', href=True)
        if a is None or not re.search(r'/ri-[a-z]+/', a['href']):
            continue
        title = ''
        for sib in strong.next_siblings:
            if isinstance(sib, str):
                if sib.strip():
                    title = ' '.join(sib.split())
                    break
            elif sib.name == 'br':
                continue
            else:
                break
        e = _cmu_entry(_cmu_t(a), [title], a['href'])
        if e:
            out.append(e)
    return out


def cmu_hcii_cards(h):
    """HCII people/faculty: Drupal 7 cards 2016-2022H1 (li.t-card-listing--card, h3 link, pane-node-field-up2-job-title) and Drupal 9 teasers 2022H2-
    (div.person-teaser, h2 link, h3.faculty-content-heading-position)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('li.t-card-listing--card'):
        h3 = li.select_one('h3 a[href]')
        t = li.select_one('.pane-node-field-up2-job-title')
        if h3 is None:
            continue
        e = _cmu_entry(_cmu_t(h3), [_cmu_t(t)] if t is not None else [], h3['href'])
        if e:
            out.append(e)
    for card in soup.select('div.person-teaser'):
        a = card.select_one('h2 a[href]')
        t = card.select_one('.faculty-content-heading-position')
        if a is None:
            continue
        e = _cmu_entry(_cmu_t(a), [_cmu_t(t)] if t is not None else [], a['href'])
        if e:
            out.append(e)
    return out


def cmu_s3d_index(h):
    """ISR/S3D people/faculty-index.html: <h1>Core Faculty</h1> / <h1>Affiliated Faculty</h1> sections of <h2>Dr. Name</h2> cards with no title line
    (the section heading is the category; Post Docs and other sections are not faculty and are skipped)."""
    soup = BeautifulSoup(h, 'html.parser')
    out, section = [], None
    for el in soup.find_all(['h1', 'h2']):
        if el.name == 'h1':
            section = _cmu_t(el)
            continue
        if section not in ('Core Faculty', 'Affiliated Faculty'):
            continue
        a = el.select_one('a[href]')
        e = _cmu_entry(_cmu_t(el), [], a['href'] if a else None, division=section)
        if e:
            out.append(e)
    return out


def cmu_cbd_connections(h):
    """CBD directory/faculty/voting-faculty (WordPress Connections, 2016-2020): div.cn-entry, span.fn.n given + family name (kept given-first, as the page prints it), span.title."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for entry in soup.select('div.cn-entry'):
        fn, family = entry.select_one('.fn'), entry.select_one('.family-name')
        title = entry.select_one('span.title')
        if fn is None or family is None:   # the .fn span prints given, additional (middle) and family names in order
            continue
        a = entry.select_one('.fn a[href]')
        e = _cmu_entry(_cmu_t(fn), [_cmu_t(title)] if title is not None else [], a['href'] if a else None)
        if e:
            out.append(e)
    return out


def cmu_cbd_cards(h):
    """CBD people/voting-faculty.html (2021-): a div per person, <h2>Name</h2>, then <p><strong>Title</strong><br>Carnegie Mellon University<br>unit</p>."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h2 in soup.select('h2'):
        strong = h2.find_next_sibling('p')
        strong = strong.find('strong') if strong is not None else None
        # the picture paragraph comes first on the card
        p = h2.find_next_sibling('p')
        while p is not None and p.find('strong') is None and p.find_next_sibling('p') is not None and p.find('img') is not None:
            p = p.find_next_sibling('p')
        strong = p.find('strong') if p is not None else None
        if strong is None:
            continue
        a = h2.select_one('a[href]')
        e = _cmu_entry(_cmu_t(h2), [_cmu_t(strong)], a['href'] if a else None)
        if e:
            out.append(e)
    return out


def _cmu_directory_feed(unit_rx):
    """The SCS-wide directory feed behind www.cs.cmu.edu/directory (JSON {data: [{n, aff, titl[], dept[]}]}, archived 2025-2026): one reader per unit, counting a
    record for the unit only when its own `dept` list names it (the record carries every department of a person; students and staff keep their `aff`)."""
    rx = re.compile(unit_rx)

    def read(h):
        try:
            data = json.loads(h)
        except ValueError:
            return []
        records = data.get('data') if isinstance(data, dict) else data
        out = []
        for r in records if isinstance(records, list) else []:
            if not isinstance(r, dict) or not isinstance(r.get('n'), str):
                continue
            depts = [' '.join(H.unescape(x).split()) for x in r.get('dept') or [] if isinstance(x, str)]
            titles = [' '.join(H.unescape(x).split()) for x in r.get('titl') or [] if isinstance(x, str)]
            if any(rx.search(d) for d in depts):
                e = _cmu_entry(r['n'], titles, division=r.get('aff'))
                if e:
                    out.append(e)
        return out
    return read


CMU_DIRECTORY_UNITS = {'csd': r'\bComputer Science Department\b', 'mld': r'\bMachine Learning Department\b', 'lti': r'\bLanguage Technologies Institute\b',
                       'ri': r'^Robotics Institute$', 'hcii': r'\bHuman-Computer Interaction Institute\b',
                       's3d': r'\b(?:Software and Societal Systems Department|Institute for Software Research)\b', 'cbd': r'\bComputational Biology Department\b'}
for _unit, _rx in CMU_DIRECTORY_UNITS.items():
    FORMATS[f'cmu_scs_directory_{_unit}'] = (_cmu_directory_feed(_rx), re.compile(r'(?!)'))

for _name, _fn in [('cmu_scs_views_table', cmu_scs_views_table), ('cmu_lti_directory', cmu_lti_directory), ('cmu_lti_cards', cmu_lti_cards),
                   ('cmu_bio_h1_h2', cmu_bio_h1_h2), ('cmu_bio_h2_h3', cmu_bio_h2_h3), ('cmu_ri_legacy', cmu_ri_legacy), ('cmu_ri_cards', cmu_ri_cards),
                   ('cmu_hcii_cards', cmu_hcii_cards), ('cmu_s3d_index', cmu_s3d_index), ('cmu_cbd_connections', cmu_cbd_connections),
                   ('cmu_cbd_cards', cmu_cbd_cards)]:
    FORMATS[_name] = (_fn, re.compile(r'(?!)'))


# ---- Peking University: Wangxuan Institute (WICT) and School of Intelligence Science and Technology (SIST), Stage 1 2026-11-18 ----------------------------
def _pku_clean(t):
    return ' '.join(t.replace('\xa0', ' ').split())


def pku_wict_team_nav(h):
    """WICT www.icst.pku.edu.cn/team/content_86.htm (2016-2018 site): the left menu `li.leftchild` links read `name_ title` (the underscore divides name and rank)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for a in soup.select('li.leftchild > a[href]'):
        printed, sep, title = _pku_clean(a.get_text('', strip=True)).partition('_')
        printed = printed.strip()
        name = printed
        name, title = name.replace(' ', ''), title.strip()
        if sep and name and title:
            entry = dict(name_listed=name, titles=[title], homepage=None, division=None, profile=a['href'])
            if printed != name:
                entry.update(quote_name=printed, quote_parts=[printed, title])
            out.append(entry)
    return out


def pku_wict_cards(h):
    """WICT www.icst.pku.edu.cn/xztd/xztd_01/index.htm (2019-): `ul.m-list > li` with `div.m-tt` holding the name link and `<em>` rank (20 per page, `indexN.htm` pager)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tt in soup.select('ul.m-list div.m-tt'):
        a, em = tt.select_one('a[href]'), tt.select_one('em')
        printed = _pku_clean(a.get_text(' ', strip=True)) if a else ''
        name = printed.replace(' ', '')
        title = _pku_clean(em.get_text(' ', strip=True)) if em else ''
        if name and title:
            entry = dict(name_listed=name, titles=[title], homepage=None, division=None, profile=a['href'])
            if printed != name:
                entry.update(quote_name=printed, quote_parts=[printed, title])
            out.append(entry)
    return out


def pku_sist_cards(h):
    """SIST sai.pku.edu.cn/szdw/zzjs.htm (Webplus, 8 per page, reverse-numbered pager): `div.ltjs_text` with `<h3>` name and `<dd><b>职称：</b>rank</dd>`; contact lines are not kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('div.ltjs_text'):
        h3 = box.select_one('h3')
        title = ''
        for dd in box.select('dd'):
            b = dd.select_one('b')
            if b and b.get_text(strip=True).rstrip('：:') == '职称':
                title = _pku_clean(dd.get_text(' ', strip=True))[len(_pku_clean(b.get_text(' ', strip=True))):].strip()
        a = box.find_parent('a')
        name = _pku_clean(h3.get_text(' ', strip=True)).replace(' ', '') if h3 else ''
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None, division=None, profile=a['href'] if a and a.get('href') else None))
    return out


def pku_cs_m_list9(h):
    """PKU CS cs.pku.edu.cn/szdw1/jyxl.htm (2020-2023, 教研系列; Webplus, 8 per page, reverse-numbered pager): `ul#teachernamelist > li` with `h4` name link, then `<p>` rank and `<p>` institute."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul#teachernamelist > li'):
        a = li.select_one('h4 a')
        ps = [_pku_clean(p.get_text(' ', strip=True)) for p in li.select('div.txt p')]
        name = _pku_clean(a.get_text(' ', strip=True)).replace(' ', '') if a else ''
        if name and ps and ps[0]:
            out.append(dict(name_listed=name, titles=[ps[0]], homepage=None, division=ps[1] if len(ps) > 1 and ps[1] else None, profile=a.get('href')))
    return out


def pku_cs_big_cards(h):
    """PKU CS cs.pku.edu.cn/szdw/jyxl/amz/ALL.htm (2023-, all series; 12 per page): `div.con` with `<h3><big>name</big>`, `<p>职称：rank</p>`, `<p>研究所：unit</p>`; contact lines are not kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h3 in soup.select('div.con > h3'):
        big = h3.select_one('big')
        name = _pku_clean(big.get_text(' ', strip=True)).replace(' ', '') if big else ''
        title = division = ''
        for p in h3.find_next_siblings('p'):
            t = _pku_clean(p.get_text(' ', strip=True))
            if t.startswith('职称') and not title:
                title = t.split('：', 1)[-1].split(':', 1)[-1].strip() if ('：' in t or ':' in t) else ''
            elif t.startswith('研究所') and not division:
                division = t.split('：', 1)[-1].strip()
        a = h3.find_parent('a') or (h3.find_parent('li').select_one('a[href]') if h3.find_parent('li') else None)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None, division=division or None, profile=a.get('href') if a else None))
    return out


for _name, _fn in [('pku_cs_m_list9', pku_cs_m_list9), ('pku_cs_big_cards', pku_cs_big_cards), ('pku_wict_team_nav', pku_wict_team_nav), ('pku_wict_cards', pku_wict_cards), ('pku_sist_cards', pku_sist_cards)]:
    FORMATS[_name] = (_fn, re.compile(r'(?!)'))


def _first_parse(*fns):
    def read(h):
        for fn in fns:
            es = fn(h)
            if es:
                return es
        return []
    return read


pku_wict_any = _first_parse(pku_wict_team_nav, pku_wict_cards)   # one slot spans both site eras
pku_cs_any = _first_parse(pku_cs_m_list9, pku_cs_big_cards)
FORMATS['pku_wict_any'] = (pku_wict_any, re.compile(r'(?!)'))
FORMATS['pku_cs_any'] = (pku_cs_any, re.compile(r'(?!)'))


def uw_hcde_h3(h):
    """UW HCDE faculty page, archived eras 2016-2025 (Wayback): an A-Z table, one cell per person: `<h3>` holding a photo and the name (as
    `<strong><a>`, `<a><strong>`, `<a><img/><strong>` or a bare `<a>`; anchors `<a id="A">` carry no text), then the first `<p>` (sometimes inside a
    `<div>`) with the title, which 2016-2019 continues after `<br/>` with Website | Email links (cut at the first `<br/><strong>` / `<strong>` / `<a`).
    A heading counts only when it holds a photo or a bold name and the name has two words (menus and sidebars: 'Helpful Links', 'People')."""
    out = []
    for m in re.finditer(r'<h3>(.*?)</h3>\s*(?:<div>\s*)?<p>(.*?)</p>', h, re.S):
        inner, p = m.group(1), m.group(2)
        if '<img' not in inner and '<strong>' not in inner:
            continue
        nm = clean(re.sub(r'<img\b[^>]*>', ' ', inner))
        if not nm or len(nm.split()) < 2 or len(nm) > 60:
            continue
        hrefs = [x for x in re.findall(r'<a\s+href="([^"#][^"]*)"', inner)]
        p = re.split(r'<br\s*/?>\s*(?:<strong>|<a\b)|<strong>|<a\b', p, maxsplit=1)[0]
        out.append(dict(name_listed=nm, titles=_titles(p), homepage=H.unescape(hrefs[-1]) if hrefs else None, division=None))
    return out


uw_hcde_any = _first_parse(uw_hcde_columns, uw_hcde_h3)   # one slot spans the archived (h3 table) and current (h2 columns) eras
FORMATS['uw_hcde_h3'] = (uw_hcde_h3, re.compile(r'(?!)'))
FORMATS['uw_hcde_any'] = (uw_hcde_any, re.compile(r'(?!)'))


def northeastern_people_directory(h):
    """Northeastern CCIS/Khoury WordPress `people-view-all` page 2018-2020: article.people-directory, name link in h3.person-name, the listed
    position(s) in span.position. The page lists students, staff and faculty together, so only rows whose position names a faculty-type
    appointment (professor, lecturer, faculty, scientist, instructor, dean, chair, emerit*) are kept. E-mail and phone are never returned."""
    soup = BeautifulSoup(h, 'html.parser')
    keep = re.compile(r'professor|lecturer|faculty|scientist|instructor|dean\b|chair\b|emerit|research\s+(?:associate|fellow)|practice', re.I)
    out = []
    for art in soup.select('article.people-directory'):
        link = art.select_one('h3.person-name a')
        if not link:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        titles = [' '.join(s.get_text(' ', strip=True).split()) for s in art.select('.position-list .position')]
        titles = [t for t in titles if t]
        if name and titles and any(keep.search(t) for t in titles):
            out.append(dict(name_listed=name, titles=titles, homepage=None, division=None, profile=link.get('href')))
    return out


FORMATS['northeastern_people_directory'] = (northeastern_people_directory, re.compile(r'<article class="people-directory"'))


def northeastern_ccs_headshots(h):
    """Northeastern CCIS WordPress faculty pages 2016- (www.ccs.neu.edu/people/faculty/ and its category subpages): div.headshot, the profile link
    (.../people/faculty/member/<slug>/), p.name and p.position. Each category page is its own slot; the page carries no contact details."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('div.headshot'):
        link = box.select_one('a[href]')
        name = box.select_one('p.name')
        if not link or not name:
            continue
        titles = [' '.join(p.get_text(' ', strip=True).split()) for p in box.select('p.position')]
        titles = [t for t in titles if t]
        nm = ' '.join(name.get_text(' ', strip=True).split())
        if nm and titles:
            # The archived card prints its role before its name. Bind the
            # excerpts here; a page-wide forward search can find another role.
            out.append(dict(name_listed=nm, titles=titles, homepage=None, division=None,
                            profile=link['href'], quote_parts=[nm, *titles]))
    return out


FORMATS['northeastern_ccs_headshots'] = (northeastern_ccs_headshots, re.compile(r'<div class="headshot">'))


def northeastern_khoury_profile(h):
    """One Khoury College people profile (www.khoury.northeastern.edu/people/<slug>/, current live pages): h1.single-people__header-title is the
    name and p.single-people__header-description the listed position(s). One entry per page; a page with no listed position yields none."""
    soup = BeautifulSoup(h, 'html.parser')
    name = soup.select_one('h1.single-people__header-title')
    titles = [' '.join(p.get_text(' ', strip=True).split()) for p in soup.select('p.single-people__header-description')]
    titles = [t for t in titles if t]
    if not name or not titles:
        return []
    nm = ' '.join(name.get_text(' ', strip=True).split())
    return [dict(name_listed=nm, titles=titles, homepage=None, division=None, profile=None)] if nm else []


FORMATS['northeastern_khoury_profile'] = (northeastern_khoury_profile, re.compile(r'class="single-people__header-title"'))


def northeastern_netsi_cards(h):
    """Northeastern Network Science Institute people page (www.networkscienceinstitute.org/people, Webflow CMS cards, current live pages): a.link-block-11 holds the
    profile link, the name in div.pub-list-title (the visible one, not w-dyn-bind-empty) and the position in div[fs-cmsfilter-field=position].pub-list-journal.
    Pages are `?<id>_page=N`. Students, staff and visitors share the page, so only faculty-type positions are kept."""
    soup = BeautifulSoup(h, 'html.parser')
    keep = re.compile(r'professor|faculty|director|scientist|researcher', re.I)
    out = []
    for a in soup.select('a.link-block-11[href^="/people/"]'):
        name = next((' '.join(d.get_text(' ', strip=True).split()) for d in a.select('div.pub-list-title') if d.get_text(strip=True) and 'w-dyn-bind-empty' not in (d.get('class') or [])), '')
        pos = [' '.join(d.get_text(' ', strip=True).split()) for d in a.select('div.pub-list-journal[fs-cmsfilter-field="position"]')]
        pos = [p for p in pos if p]
        if name and pos and any(keep.search(p) for p in pos) and not re.search(r'student|staff', ' '.join(pos), re.I):
            out.append(dict(name_listed=name, titles=pos, homepage=None, division=None, profile=a['href']))
    return out


FORMATS['northeastern_netsi_cards'] = (northeastern_netsi_cards, re.compile(r'class="link-block-11 w-inline-block"'))


# ---- ETH Zurich (Stage 1, 2026-11-24): D-INFK and D-ITET faculty pages, one reader per site era; detectors are specific to ETH markup ----------------------------------
# D-INFK moved from the 2016-2021 Adobe CQ page (inf.ethz.ch/people/faculty.html: <h4>Name</h4><p>Title</p>) to the 2021+ page
# (people/faculty/faculty.html: <p><b>Name</b> Title</p> followed by a 'More details' link). D-ITET's faculty page headlines 'Prof. Name' without a rank.
_ETH_PROF = re.compile(r'^(?:Prof\.?\s*(?:Dr\.?\s*)?(?:em\.\s*)?|Dr\.\s*)', re.I)


def _eth_norm(s):
    return ' '.join(s.replace('\xa0', ' ').replace('\u200b', '').split())


def _eth_role_text(node, remove_name=False):
    own = BeautifulSoup(str(node), 'html.parser')
    for anchor in own.find_all('a'):
        anchor.decompose()
    if remove_name:
        label = own.find('b')
        if label is not None:
            label.decompose()
    return _eth_norm(own.get_text(' ', strip=True)).strip(' ,')


def eth_infk_h4(h):
    """D-INFK 2016-2021: <h4>Name</h4> then <p>Title</p> (the person-detail link sits in the next paragraph)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h4 in soup.find_all('h4'):
        name = _eth_norm(h4.get_text(' ', strip=True))
        p = h4.find_next_sibling('p')
        title = _eth_norm(re.sub(r'(?:More details|Website|E-mail)', ' ', _eth_role_text(p))) if p else ''
        if not name or not title or len(name) > 60 or re.search(r'\bprofessor\b|\bprof\b', title, re.I) is None:
            continue
        mine = []   # the anchors of this entry only: the siblings up to the next heading
        for sib in h4.find_next_siblings():
            if sib.name == 'h4':
                break
            mine += sib.find_all('a', href=True)
        link = next((a for a in mine if re.search(r'person-detail', a['href'])), None)
        site = next((a for a in mine if re.search(r'/personal/|/~', a['href'])), None)
        row = dict(name_listed=name, titles=[title], homepage=site['href'] if site else None, division=None, profile=link['href'] if link else None)
        printed = ' '.join(h4.get_text(' ', strip=True).split())
        if printed != name:
            row['quote_name'] = printed
        out.append(row)
    return out


def eth_infk_bold(h):
    """D-INFK 2021+: <p><b>Name</b> Title</p> (or, from 2022-10, <p><span><b>Name</b></span></p><p><span>Title<br><a>More details</a></span></p>); the person-detail link marks an entry."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for p in soup.find_all('p'):
        b = p.find('b')
        nxt = p.find_next_sibling('p')
        link = nxt.find('a', href=True) if nxt and re.search(r'More details', nxt.get_text(' ', strip=True)) else None   # person-detail, who-is-who/infk/details or utils/search
        if not b or not link:
            continue
        name = _eth_norm(b.get_text(' ', strip=True))
        # More-details icons and recruiting links are actions, not appointments.
        # Remove the actual name node instead of slicing a normalized spelling.
        title = _eth_role_text(p, remove_name=True) or _eth_role_text(nxt)
        if name and len(name) < 60 and re.search(r'\bprofessor\b', title, re.I):
            printed = ' '.join(b.get_text(' ', strip=True).replace('\xa0', ' ').split())   # the page's own spelling, zero-width spaces included (El-\u200bAssady)
            href = link['href']
            own_site = not re.search(r'person-detail|who-is-who/|/utils/search|persdetail|ethz\.ch/(?:de|en)/die-eth|^/', href)   # a 'More details' link that leaves the ETH directory is the professor's own page
            row = dict(name_listed=name, titles=[title], homepage=href if own_site else None, division=None, profile=href)
            if printed != name:
                row['quote_name'] = printed
            out.append(row)
    return out


def eth_infk_emeriti(h):
    """D-INFK emeriti (2021+ accordion): one item per former professor, titled with the name; 'Faculty member from Y to Y' is the source's own tenure line."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for item in soup.find_all(attrs={'is': 'vue:eth-tab-accordion-item'}):
        name = _eth_norm(item.get('title') or '')
        if not name:
            continue
        m = re.search(r'Faculty member from \d{4} to \d{4}', item.get_text(' ', strip=True))
        out.append(dict(name_listed=name, titles=['Emeritus Faculty' + (f' ({m.group(0)})' if m else '')], homepage=None, division=None, profile=None))
    return out


def eth_infk_affiliated(h):
    """D-INFK affiliated faculty (2021+): bold names under the page heading 'Affiliated Faculty' (professors of other ETH departments)."""
    soup = BeautifulSoup(h, 'html.parser')
    head = soup.find('h1')
    out = []
    if not head or 'affiliated' not in head.get_text(' ', strip=True).lower():
        return out
    for el in head.find_all_next(['b', 'h2']):
        if el.name == 'h2':
            break
        name = _eth_norm(el.get_text(' ', strip=True))
        if name and len(name) < 60:
            out.append(dict(name_listed=name, titles=['Affiliated Faculty'], homepage=None, division=None, profile=None))
    return out


def eth_itet_h2(h):
    """D-ITET faculty page: <h2><b>Prof. Name</b></h2>, a photo and a research paragraph with 'Contact details'; the page states no rank beyond 'Prof.'."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h2 in soup.find_all('h2'):
        raw = _eth_norm(h2.get_text(' ', strip=True))
        m = _ETH_PROF.match(raw)
        if not m or not raw[m.end():].strip():
            continue
        wrap = h2.find_parent(class_='text-image') or h2.parent
        link = wrap.find('a', href=re.compile(r'person-detail'))
        lab = next((a for a in wrap.find_all('a', href=re.compile(r'^https?://')) if not re.search(r'person-detail|\.pdf|[Ff]actsheet|mailto', a['href'] + a.get_text()) and 'ethz.ch/content/dam' not in a['href']), None)
        printed = ' '.join(h2.get_text(' ', strip=True).split())
        out.append(dict(name_listed=raw[m.end():].strip(), quote_name=printed, quote_parts=[printed],
                        titles=[m.group(0).strip()], homepage=lab['href'] if lab else None,
                        division=None, profile=link['href'] if link else None))
    return out


_ETH_NAME_LINE = re.compile(r"^([^,|]{2,45}),\s+([^,|]{2,45}),\s+((?:em\.\s+)?Prof\.(?:\s+(?:Dr\.|em\.))*(?:\s+Dr\.)?)$")


def eth_itet_any(h):
    """D-ITET faculty list, every era: <h2><b>Prof. Name</b></h2> blocks (2016-) or, on the 2017 professors page, table rows 'Last, First, Prof. Dr.'."""
    rows = eth_itet_h2(h)
    if rows:
        return rows
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for el in soup.find_all(['td', 'th', 'a', 'p', 'li', 'div']):
        if el.find(['td', 'th', 'div', 'p', 'li']):
            continue
        m = _ETH_NAME_LINE.match(_eth_norm(el.get_text(' ', strip=True)))
        if m and (m.group(1), m.group(2)) not in seen:
            seen.add((m.group(1), m.group(2)))
            out.append(dict(name_listed=f'{m.group(2)} {m.group(1)}', titles=[m.group(3)], homepage=None, division=None, profile=None))
    return out


_ETH_DET = dict(
    eth_infk_h4=re.compile(r'<h4>(?:<span>)?(?:<b>)?[^<]{3,60}(?:</b>)?(?:</span>)?</h4>\s*<p>(?:<span>)?(?:Full |Titular |Associate |Assistant |Adjunct )?Professor'),
    eth_infk_bold=re.compile(r'<p>(?:<span>)?<b>[^<]{3,60}(?:<br\s*/?>\s*)?</b>(?:</span>)?(?:</p>)?\s*(?:<p>)?(?:<span>)?(?:Full|Associate|Assistant|Adjunct|Titular)(?:&nbsp;|\s)Professor'),
    eth_infk_emeriti=re.compile(r'is="vue:eth-tab-accordion-item"[^>]*title="[^"]+"(?s:.){0,3000}?Faculty member from'),
    eth_infk_affiliated=re.compile(r'<h1[^>]*>\s*Affiliated Faculty'),
    eth_itet_h2=re.compile(r'<h2><b>Prof\.\s'),
    eth_itet_any=re.compile(r'<h2><b>Prof\.\s|(?!)'),
)
for _n, _f in dict(eth_infk_h4=eth_infk_h4, eth_infk_bold=eth_infk_bold, eth_infk_emeriti=eth_infk_emeriti,
                   eth_infk_affiliated=eth_infk_affiliated, eth_itet_h2=eth_itet_h2, eth_itet_any=eth_itet_any).items():
    FORMATS[_n] = (_f, _ETH_DET[_n])


def _nyu_cs_dynamic(h, affiliated):
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for p in soup.select('p.name'):
        li = p.find_parent('li')
        if li is None:
            continue
        head = p.find_previous('h2')
        is_aff = bool(head and re.search(r'associated|affiliated', head.get_text(' ', strip=True), re.I))
        if is_aff != affiliated:
            continue
        titles = [' '.join(t.get_text(' ', strip=True).split()) for t in li.select('p.title')]
        titles = [t for t in titles if t]
        name = ' '.join(p.get_text(' ', strip=True).split())
        a = p.find('a', href=True)
        homepage = a['href'].strip() if a else None
        # A broken NYU template puts the label "Personal website" in href.
        # Keep the faculty row without manufacturing a relative profile URL.
        if homepage and re.search(r'\s', homepage):
            homepage = None
        if name and titles:
            entry = dict(name_listed=name, titles=titles, homepage=homepage,
                         division='Associated/Affiliated Faculty' if affiliated else None)
            # Retain only the literal appointment note, not the neighbouring
            # degree, contact details, or research interests in p.info.
            for info in li.select('p.info'):
                text = ' '.join(info.get_text(' ', strip=True).split())
                note = re.search(r'\bNote:\s*((?:Starting|Joining|Arriving)\s+(?:(?:January|February|March|April|May|June|July|August|September|October|November|December|Spring|Summer|Fall|Autumn|Winter)\s+)?20\d{2})\b', text, re.I)
                if note:
                    entry['appointment_note'] = note.group(1)
                    entry['quote_parts'] = [name, *titles, note.group(0)]
                    break
            out.append(entry)
    return out


def nyu_cs_dynamic(h):
    """NYU Courant CS Django site 2016- (cs.nyu.edu/dynamic/people/faculty/): li with p.name (link or plain) and p.title; the info paragraph
    (degree, e-mail, office, interests) is dropped. The 2026 page has h2 sections ('Tenure-Track Faculty', 'Associated/Affiliated Faculty'): this
    format keeps everything except the Associated/Affiliated section, which nyu_cs_affiliated returns (a courtesy slot: those people are not
    CS-listed ladder faculty, their home is another unit)."""
    return _nyu_cs_dynamic(h, False)


def nyu_cs_affiliated(h):
    """The Associated/Affiliated Faculty section of the cs.nyu.edu faculty page (empty on the pages without that h2 section)."""
    return _nyu_cs_dynamic(h, True)


def nyu_cds_wp_2017(h, sections=('CDS Faculty',)):
    """NYU Center for Data Science WordPress site 2016-2017 (cds.nyu.edu/people/): h2.post-list-title names the group, then article.hentry with
    h3.accent (name, linked to the person's page), h6 em (title) and span.research-interest (dropped). Only the named groups are kept (the page
    also lists staff, postdocs, fellows and affiliated faculty of other departments); a '(Starting Fall 2017)' note is not part of the name."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for block in soup.select('div.post-list'):
        head = block.select_one('h2.post-list-title')
        if head is None or ' '.join(head.get_text(' ', strip=True).split()) not in sections:
            continue
        for art in block.select('article.hentry'):
            n, t = art.select_one('h3'), art.select_one('h6')
            if n is None or t is None:
                continue
            name = re.sub(r'\s*\([^)]*\)\s*$', '', ' '.join(n.get_text(' ', strip=True).split()))
            a = art.find('a', href=True)
            title = ' '.join(t.get_text(' ', strip=True).split())
            if name and title:
                out.append(dict(name_listed=name, titles=[title], homepage=a['href'].strip() if a else None, division=None))
    return out


FORMATS['nyu_cs_dynamic'] = (nyu_cs_dynamic, re.compile(r'<p class="name bold">'))
FORMATS['nyu_cds_wp_2017'] = (nyu_cds_wp_2017, re.compile(r'class="post-list-title">CDS Faculty<'))


NYU_TANDON_MAIN_GROUPS = ('Core Faculty', 'Research Faculty', 'Emeritus Faculty', 'Faculty',
                          'Teaching Faculty', 'Researching Professors', 'Research Professors', 'Presidential Fellows')
NYU_TANDON_COURTESY_GROUPS = ('Associated Faculty', 'Affiliated Faculty', 'Affiliates')
NYU_TANDON_GROUPS = NYU_TANDON_MAIN_GROUPS + NYU_TANDON_COURTESY_GROUPS


def nyu_tandon_cards(h):
    """NYU Tandon department sites (engineering.nyu.edu/academics/departments/<dept>/people): article.node--type-profile cards, the name in
    h3/h4 > a, the title in div.field--name-field-title, grouped under h2 headings. The printed faculty groups are kept
    (the group is the `division`); Staff and the Global Network Faculty (NYU Shanghai / Abu Dhabi, other campuses) are not."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for art in soup.select('article.node--type-profile'):
        head = art.find_previous('h2')
        group = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
        if group not in NYU_TANDON_GROUPS:
            continue
        a, t = art.select_one('h3 a, h4 a, .h4 a'), art.select_one('.field--name-field-title')
        if a is None or t is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        title = ' '.join(t.get_text(' ', strip=True).split())
        if group == 'Presidential Fellows' and not re.search(r'\bprofessor\b', title, re.I):
            # Honorary fellows have no faculty appointment unless their own
            # printed role also states one, including professor emeritus.
            continue
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None, division=group, profile=a.get('href')))
    return out


FORMATS['nyu_tandon_cards'] = (nyu_tandon_cards, re.compile(r'node--type-profile'))


def nyu_cds_profile_cards(h):
    """NYU Center for Data Science WordPress site 2020- (cds.nyu.edu/{jointfaculty,assocfaculty,clinicalfaculty,adjunctfaculty,affilfaculty,visitingfaculty}/):
    one category per page, li > div.profile-card > article.hentry with h3.accent (name), h6 (title in a span) and the person's page as the link."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for art in soup.select('.post-list .profile-card article.hentry'):
        n, t = art.select_one('h3'), art.select_one('h6')
        if n is None or t is None:
            continue
        name = ' '.join(n.get_text(' ', strip=True).split())
        title = ' '.join(t.get_text(' ', strip=True).split())
        a = art.find('a', href=True)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=a['href'].strip() if a else None, division=None))
    return out


FORMATS['nyu_cds_profile_cards'] = (nyu_cds_profile_cards, re.compile(r'class="profile-card"'))


def _nyu_tandon_group(groups):
    return lambda h: [e for e in nyu_tandon_cards(h) if e['division'] in groups]


for _name, _groups in (('nyu_tandon_main', NYU_TANDON_MAIN_GROUPS),
                       ('nyu_tandon_courtesy', NYU_TANDON_COURTESY_GROUPS)):
    FORMATS[_name] = (_nyu_tandon_group(_groups), re.compile(r'(?!)'))
FORMATS['nyu_cs_affiliated'] = (nyu_cs_affiliated, re.compile(r'(?!)'))


_NJU_TAG = re.compile(r'\s*[(（]([^()（）]*)[)）]\s*$')
_NJU_TAG_DROP = {'博导', '博士', '院士', '硕导'}
_NJU_RANK_WORDS = re.compile(r'教授|高工|讲师|研究员|工程师|博士后|副研|助理|兼职|馆员|会计|教师|青年')


def _nju_split_name(printed):
    """'吴 楠 (博士)' -> ('吴楠', []); '周志华（教授）' -> ('周志华', ['教授']); '左志强（长聘副教授、博导）' -> ('左志强', ['长聘副教授']).
    The trailing bracket on Nanjing University pages mixes doctoral-supervisor tags (博导, 博士, 院士: dropped) with a title (kept as a title line).
    Chinese names lose their inner spaces; a Latin name keeps single spaces."""
    printed = ' '.join(H.unescape(printed).replace('​', '').replace('　', ' ').split())
    titles = []
    while True:
        m = _NJU_TAG.search(printed)
        if not m:
            break
        for tok in re.split(r'[、,，;；]', m.group(1)):
            tok = tok.strip()
            if tok and tok not in _NJU_TAG_DROP and _NJU_RANK_WORDS.search(tok):
                titles.append(tok)
        printed = printed[:m.start()].strip()
    name = printed
    if re.fullmatch(r'[一-鿿 ]+', name):
        name = name.replace(' ', '')
    return name, titles


def nju_webplus_lists(h):
    """Nanjing University WebPlus (博达) unit sites (cs/ai/is.nju.edu.cn list pages), one function for every era:
    `h3.sublist_title` is a rank/category heading (教授, 副教授, 准长聘 ...) and each `span.Article_Title a` / `span.news_title a` after it is a person,
    the printed text carrying a bracketed tag ('(博导)', '(院士、博导)': dropped; '（教授）', '（准聘助理教授、博导）': kept as a title). A category page with no
    sublist headings (cs.nju.edu.cn/2640/list.htm) takes its category from the column title (`li.col_title h2`, else <title>). Person links are the
    unit profile pages (`profile`); no homepage is listed."""
    soup = BeautifulSoup(h, 'html.parser')
    for t in soup(['script', 'style']):
        t.decompose()
    col = soup.select_one('li.col_title h2') or soup.find('title')
    category = ' '.join(col.get_text(' ', strip=True).split()) if col else ''
    heading, out = None, []
    for el in soup.select('h3.sublist_title, span.Article_Title, span.news_title'):
        if el.name == 'h3':
            a = el.find('a', title=True)
            heading = (a['title'] if a else el.get_text(' ', strip=True)).strip()
            continue
        a = el.find('a', href=True)
        if not a:
            continue
        printed = a.get('title') or a.get_text(' ', strip=True)
        name, tags = _nju_split_name(printed)
        # The English associate roster also links an aggregate article named
        # exactly like its category. It is navigation, not a faculty person.
        if not name or name.casefold() == (heading or category).casefold() or re.fullmatch(r'[\d\s]+', name):
            continue
        titles = [heading or category] + [t for t in tags if t != (heading or category)]
        out.append(dict(name_listed=name, quote_name=' '.join(printed.split()), titles=[t for t in titles if t],
                        quote_parts=[' '.join(printed.split()), *([heading or category] if heading or category else [])],
                        profile=a['href'].strip(), homepage=None, division=None))
    return out


FORMATS['nju_webplus_lists'] = (nju_webplus_lists, re.compile(r'(?!)'))


def nju_software_szdw(h):
    """Nanjing University Software Institute 专业教师 (software.nju.edu.cn/szll/szdw/index.html, wayback only): `div.con_title` headings
    ('教授（按姓氏笔画排序）', '副教授、高级工程师', '准聘助理教授', '专职科研人员') each followed by a table of name links; a bracketed '（兼职）' or
    '（兼职博导）' after a name marks an adjunct and is kept as a title line. The sort-order note in a heading is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.select('div.con_title'):
        rank = re.sub(r'[(（]按[^()（）]*[)）]', '', head.get_text(' ', strip=True)).strip()
        tbl = head.find_next_sibling('table')
        if not tbl:
            continue
        for a in tbl.select('td a[href]'):
            printed = a.get_text(' ', strip=True)
            nxt = a.parent.get_text(' ', strip=True)
            full = nxt if nxt.startswith(printed) else printed
            name, tags = _nju_split_name(full)
            if not name:
                continue
            # A mixed professor/engineer category does not identify each
            # member's individual rank. Keep its words as source context.
            titles = tags if '、' in rank else [rank] + tags
            out.append(dict(name_listed=name, quote_name=' '.join(full.split()), titles=titles, quote_parts=[' '.join(full.split()), rank],
                            profile=a['href'].strip(), homepage=None, division=rank if '、' in rank else None))
    return out


FORMATS['nju_software_szdw'] = (nju_software_szdw, re.compile(r'class="con_title"'))


def nju_is_teacher_json(h):
    """Nanjing University School of Intelligence Science and Technology faculty (is.nju.edu.cn): the 师资力量 pages are empty in every archived capture because
    the lists are loaded by script from `/_wp3services/generalQuery?queryObj=teacherHome` (JSON `{"total": N, "data": [{"exField2": rank, "title": name}]}`).
    The saved live JSON (a GET with `returnInfos` exField2 and title, rows >= total) is the roster: `title` is the person, `exField2` the rank. The quote
    is the name and rank blocks that listings/scripts/json_people.py renders for the response; an administrator (行政管理人员) is kept with that title so the stage-2 title filter can drop it."""
    try:
        doc = json.loads(h)
    except ValueError:
        return []
    out = []
    for item in doc.get('data') or []:
        name = ' '.join(str(item.get('title') or '').split())
        rank = ' '.join(str(item.get('exField2') or '').split())
        if name:
            out.append(dict(name_listed=name, titles=[rank] if rank else [], profile=None, homepage=None, division=None))
    return out


FORMATS['nju_is_teacher_json'] = (nju_is_teacher_json, re.compile(r'(?!)'))


def nju_software_joomla_faculty(h):
    """Nanjing University Software Institute 师资队伍 on the Joomla site 2016-2019 (software.nju.edu.cn/index.php?option=com_content&view=article&id=8&catid=4&Itemid=3,
    then /index.php/filing-materials/8): `div.article-content` holds bold headings (`p > strong`: 应用软件工程专业博士生导师, 其他校内任课教师, 外聘教师) each followed by a
    table of cells 'name（rank）' (the name sometimes a link, sometimes with full-width spaces). The heading is the first title line and the bracketed rank the
    second; an empty cell is skipped."""
    soup = BeautifulSoup(h, 'html.parser')
    body = soup.select_one('div.article-content')
    if not body:
        return []
    out, heading = [], ''
    for el in body.find_all(['p', 'table']):
        if el.name == 'p':
            strong = el.find('strong')
            if strong and strong.get_text(strip=True):
                heading = ' '.join(strong.get_text(' ', strip=True).split())
            continue
        for td in el.find_all('td'):
            for br in td.find_all('br'):
                br.replace_with(' ')
            text = ' '.join(td.get_text('').replace('\xa0', ' ').split())
            name, tags = _nju_split_name(text)
            if not name or not re.search(r'[一-鿿A-Za-z]', name):
                continue
            a = td.find('a', href=True)
            out.append(dict(name_listed=name, quote_name=text, titles=[t for t in [heading] + tags if t],
                            quote_parts=[text] + ([heading] if heading else []),
                            profile=a['href'].strip() if a else None, homepage=None, division=None))
    return out


FORMATS['nju_software_joomla_faculty'] = (nju_software_joomla_faculty, re.compile(r'(?!)'))


UWM_STAT_GROUPS = {'department': 'Faculty', 'emeritus': 'Emeritus', 'affiliate': 'Affiliate', 'teaching staff': 'Teaching Staff'}


def uwmadison_stat_directory(h):
    """UW-Madison Statistics Drupal 7 'Faculty Directory' 2016-2018 (www.stat.wisc.edu/faculty-directory): one table per group under h2.pane-title
    (Department, Emeritus, Affiliate, Teaching Staff), a row per person with last name, first name, phone, room, e-mail id and a home-page link.
    The page prints no rank, so the group is the title; phone, room and e-mail are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for table in soup.select('table.views-table'):
        pane = table.find_previous('h2', class_='pane-title')
        group = UWM_STAT_GROUPS.get(' '.join(pane.get_text(' ', strip=True).split()).lower()) if pane else None
        if group is None:
            continue
        for tr in table.select('tbody tr'):
            last, first = tr.select_one('td.views-field-field-lastname'), tr.select_one('td.views-field-field-firstname')
            if last is None or first is None:
                continue
            ln, fn = ' '.join(last.get_text(' ', strip=True).split()), ' '.join(first.get_text(' ', strip=True).split())
            if not ln:
                continue
            a = tr.select_one('td.views-field-field-link a[href]')
            out.append(dict(name_listed=f'{ln}, {fn}' if fn else ln, titles=[group], homepage=a['href'].strip() if a else None, division=group))
    return out


FORMATS['uwmadison_stat_directory'] = (uwmadison_stat_directory, re.compile(r'views-field-field-lastname'))


def uwmadison_engr_directory(h):
    """UW-Madison College of Engineering departmental directory 2016-2026 (directory.engr.wisc.edu/<dept>/, /<dept>/faculty/): h3.listing group
    headings (Department Chair, Faculty, Adjunct/Affiliate, Emeritus Faculty, Faculty Affiliates from Outside the College of Engineering, ...), a
    div.profileDisplay per person with the name in h3.display > a and the printed title(s) in p.title. The group is kept as `division` and, when a
    card has no printed title, as the title; contact lines, interests and courses are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.profileDisplay'):
        a = card.select_one('h3.display a')
        if a is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        t = card.select_one('p.title')
        title = ' '.join(t.get_text(' ', strip=True).split()) if t else ''
        head = card.find_previous('h3', class_='listing')
        group = ' '.join(head.get_text(' ', strip=True).split()) if head else None
        if not name or not (title or group):
            continue
        out.append(dict(name_listed=name, titles=[title or group], homepage=None, division=group, profile=a.get('href')))
    return out


FORMATS['uwmadison_engr_directory'] = (uwmadison_engr_directory, re.compile(r'class="profileDisplay"'))


def uwmadison_slis_paragraphs(h):
    """UW-Madison School of Library and Information Studies, 2016 (slis.wisc.edu/faculty-staff.htm): under the h1 'Faculty and Teaching Staff' one <p> per
    person, the name in <strong> (often inside the profile link), then <br>-separated lines: the printed title first, then office, phone and e-mail,
    which are dropped. Reading stops at the next h1 (Administrative Staff, Continuing Education Staff)."""
    soup = BeautifulSoup(h, 'html.parser')
    out, on = [], False
    for el in soup.find_all(['h1', 'p']):
        if el.name == 'h1':
            on = ' '.join(el.get_text(' ', strip=True).split()).lower().startswith('faculty and teaching staff')
            continue
        st = el.find('strong')
        if not on or st is None:
            continue
        name = ' '.join(el.find(['strong']).get_text(' ', strip=True).split()) or ''
        link = el.find('a', href=True)
        if not name and link:
            name = ' '.join(link.get_text(' ', strip=True).split())
        lines = [' '.join(x.split()) for x in el.get_text('\n').split('\n')]
        lines = [x for x in lines if x]
        title = lines[1] if len(lines) > 1 and lines[0] == name else ''
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None, profile=link['href'] if link else None))
    return out


FORMATS['uwmadison_slis_paragraphs'] = (uwmadison_slis_paragraphs, re.compile(r'<h1>Faculty and Teaching Staff</h1>'))


def uwmadison_ischool_members(h):
    """UW-Madison Information School WordPress 2017-2026 (ischool.wisc.edu/faculty-staff-directory/, from 2023 /people/faculty-staff-affiliate-emeriti/): div.faculty-member cards grouped under h2 headings
    ('Faculty & Teaching Staff', 'Affiliate Faculty', 'Part-time Instructors', ...); the name is the h3 link (the profile), the first <p> (p.position-title from 2023) the printed title(s).
    The heading is kept as `division`; only faculty, instructor, emeritus and teaching groups are returned (administrative and continuing-education staff and PhD
    students share the page); from 2023 the Emeritus Faculty accordion lists <p><strong>name</strong><br>title</p> lines instead of cards; the e-mail paragraph is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.faculty-member'):
        a = card.select_one('h3 a') or card.select_one('h3')
        p = card.select_one('p.position-title') or card.find('p')
        if a is None or p is None:
            continue
        for sr in p.select('.screen-reader-text'):
            sr.extract()
        name = ' '.join(a.get_text(' ', strip=True).split())
        title = ' '.join(p.get_text(' ', strip=True).split())
        head = card.find_previous('h2')
        group = ' '.join(head.get_text(' ', strip=True).split()) if head else None
        if name and title and '@' not in title and group and re.search(r'faculty|instructor|emerit|teaching|lecturer', group, re.I):
            out.append(dict(name_listed=name, titles=[title], homepage=None, division=group, profile=a.get('href')))
    for head in soup.select('h2.uw-accordion-header'):
        group = ' '.join(head.get_text(' ', strip=True).split())
        panel = head.find_next_sibling('div')
        if panel is None or not re.search(r'emerit', group, re.I):
            continue
        for para in panel.find_all('p'):
            st = para.find('strong')
            lines = [' '.join(x.split()) for x in para.get_text('\n').split('\n')]
            lines = [x for x in lines if x]
            name = ' '.join(st.get_text(' ', strip=True).split()) if st else ''
            title = ' '.join(lines[1:]) if len(lines) > 1 and lines[0] == name else ''
            if name and title:
                out.append(dict(name_listed=name, titles=[title], homepage=None, division=group))
    return out


FORMATS['uwmadison_ischool_members'] = (uwmadison_ischool_members, re.compile(r'class="faculty-member '))


def uwmadison_cs_people_list(h):
    """UW-Madison Computer Sciences Drupal 7 people lists 2016-2023 (www.cs.wisc.edu/people/faculty, /affiliate-faculty, /emeritus-faculty): one
    li.views-row per person with the name link in views-field-field-full-name and the printed title in views-field-field-title (the Affiliate and Emeritus pages print none, so their page heading is the title); the page heading
    (h1#page-title: 'Full-Time Faculty', ...) is kept as `division`. E-mail, phone and office fields are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    head = soup.select_one('h1#page-title')
    group = ' '.join(head.get_text(' ', strip=True).split()) if head else None
    out = []
    for li in soup.select('div.people-list li.views-row'):
        a = li.select_one('.views-field-field-full-name a')
        t = li.select_one('.views-field-field-title')
        if a is None:
            continue
        name, title = ' '.join(a.get_text(' ', strip=True).split()), ' '.join(t.get_text(' ', strip=True).split()) if t is not None else (group or '')
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None, division=group, profile=a.get('href')))
    return out


FORMATS['uwmadison_cs_people_list'] = (uwmadison_cs_people_list, re.compile(r'views-field-field-full-name'))


def uwmadison_cs_any(h):
    """UW-Madison Computer Sciences /people/faculty across its platform change: the Drupal 7 list (2016 to the 2019-20 migration) or the WordPress faculty-card
    page (2020-2023, one 'all faculty' list holding every category), whichever the capture is."""
    return uwmadison_cs_people_list(h) or uwmadison_ischool_members(h)


FORMATS['uwmadison_cs_any'] = (uwmadison_cs_any, re.compile(r'views-field-field-full-name|class="faculty-member '))


def uwmadison_info_any(h):
    """UW-Madison Information School across its sites: the 2016 SLIS paragraph page or the ischool.wisc.edu WordPress cards (2017-2026)."""
    return uwmadison_slis_paragraphs(h) or uwmadison_ischool_members(h)


def uwmadison_stat_any(h):
    """UW-Madison Statistics across its sites: the Drupal 7 faculty directory (2016-2019) or the WordPress faculty cards (2019-2026)."""
    return uwmadison_stat_directory(h) or uwmadison_ischool_members(h)


FORMATS['uwmadison_info_any'] = (uwmadison_info_any, re.compile(r'Faculty and Teaching Staff|class="faculty-member '))
FORMATS['uwmadison_stat_any'] = (uwmadison_stat_any, re.compile(r'views-field-field-lastname|class="faculty-member '))


def upenn_about_people(h):
    """Penn SEAS departmental sites 2016-2019 (www.cis.upenn.edu / www.ese.upenn.edu /about-people/index.php and /faculty-affil.php, Dreamweaver tables):
    `<strong>Name:</strong> Rajeev Alur, Zisman Family Professor, CIS<br />`: the name is the first comma part, the rest is the title line
    (';' separated when several). The 'Affiliation:' label, office, phone, e-mail and research lines are never kept; the site's own
    'Website' link is the homepage.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for st in soup.find_all('strong'):
        if clean(st.get_text(' ', strip=True)) != 'Name:':
            continue
        text, nodes = '', []
        for node in st.next_siblings:
            if getattr(node, 'name', None) == 'br':
                break
            nodes.append(node)
            text += node.get_text(' ') if hasattr(node, 'get_text') else str(node)
        text = clean(text)
        m = re.match(r'(.+?)(?:,\s*(?!(?:Jr|Sr|II|III|IV)\b)(.*))?$', text)
        if not m or not m.group(1).strip():
            continue
        titles = [t.strip() for t in (m.group(2) or '').split(';') if t.strip()]
        block = st.find_parent(['p', 'td'])
        home = None
        if block is not None:
            for a in block.find_all('a', href=True):
                if clean(a.get_text(' ', strip=True)).lower() == 'website':
                    home = a['href']
                    break
        out.append(dict(name_listed=clean(m.group(1)), titles=titles, homepage=home, division=None, profile=None))
    return out


FORMATS['upenn_about_people'] = (upenn_about_people, re.compile(r'(?!)'))


def upenn_seas_directory(h):
    """Penn SEAS directory WordPress site 2020-2026 (directory.seas.upenn.edu, from 2026 directory.engineering.upenn.edu, /<department>/): one page lists the whole
    department, each person a div.SingleStaffList (the class tokens `ft-tenure-track`, `ft-emeritus`, ... give the faculty type, kept as `division`); the name is the
    link in div.StaffListName and the titles are the divs of div.StaffListTitles (the first, often hidden with class d-none, is the rank; then the named chair and the
    department name). Photos, e-mail and social links are never kept.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.SingleStaffList'):
        a = card.select_one('div.StaffListName a, div.StaffListName')
        name = clean(a.get_text(' ', strip=True)) if a else ''
        if not name:
            continue
        titles = []
        box = card.select_one('div.StaffListTitles')
        if box is not None:
            for d in box.find_all('div'):
                t = clean(d.get_text(' ', strip=True))
                if t and t not in titles:
                    titles.append(t)
        special = card.select_one('div.StaffListSpecialTitle')
        if special is not None:
            t = clean(special.get_text(' ', strip=True))
            if t and t not in titles:
                titles.append(t)
        kinds = [c[3:] for c in (card.get('class') or []) if c.startswith('ft-') and len(c) > 4 and not re.fullmatch(r'ft-[A-Z]', c) and c != 'ft-cis']
        link = card.select_one('div.StaffListName a[href]')
        out.append(dict(name_listed=name, titles=titles, homepage=None, division=' '.join(kinds) or None, profile=link['href'] if link else None))
    return out


FORMATS['upenn_seas_directory'] = (upenn_seas_directory, re.compile(r'(?!)'))


def upenn_seas_directory_php(h):
    """Penn SEAS directory before the WordPress site, 2019-10..2020-11 (www.seas.upenn.edu/directory/departments.php?departments=<Department>): one
    <table> per person, the name in the first row's <strong>, then one row per title and a 'Departments' row (kept as a title line); the 'View Profile |
    Email | Back to the top' row, photos and the inline script's name list are never kept.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tb in soup.find_all('table'):
        rows = [r for r in tb.find_all('tr', recursive=False)] or tb.find_all('tr')
        if not rows:
            continue
        st = rows[0].find('strong')
        name = clean(st.get_text(' ', strip=True)) if st else ''
        if not name:
            continue
        titles = []
        profile = None
        for r in rows[1:]:
            text = clean(r.get_text(' ', strip=True))
            link = r.find('a', href=True, string=re.compile(r'View Profile', re.I))
            if link is not None:
                profile = link['href']
                continue
            if text:
                titles.append(text)
        out.append(dict(name_listed=name, titles=titles, homepage=None, division=None, profile=profile))
    return out


FORMATS['upenn_seas_directory_php'] = (upenn_seas_directory_php, re.compile(r'(?!)'))


# ---- Seoul National University (snu, 2026-12): the CSE Drupal list (2016-) and the Next.js card grid (2024-).
def snu_cse_drupal_rows(h):
    """SNU CSE faculty (cse.snu.ac.kr/people/faculty and /en/people/faculty, Drupal era): li.views-row, name in .views-field-title, rank in
    .views-field-field-title, the person page as `profile`; lab, telephone and the spam-spanned e-mail are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('li.views-row'):
        n = li.select_one('.views-field-title')
        t = li.select_one('.views-field-field-title')
        name = ' '.join(n.get_text(' ', strip=True).split()) if n else ''
        title = ' '.join(t.get_text(' ', strip=True).split()) if t else ''
        a = n.find('a', href=True) if n else None
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=None, division=None, profile=a['href'].strip() if a else None))
    return out


def snu_cse_next_cards(h):
    """SNU CSE faculty (cse.snu.ac.kr/en/people/faculty, 2024-): one <article> per person under an <h2>/<h3> group heading (교수진 / 객원교수) (Faculty / Adjunct ...); the name is
    the bold span of the card's text link, the rank the <p><span> under it; lab, telephone and e-mail are dropped. The group heading is kept as a title line."""
    soup = BeautifulSoup(h, 'html.parser')
    out, group = [], None
    for el in soup.find_all(['h2', 'h3', 'article']):
        if el.name != 'article':
            group = ' '.join(el.get_text(' ', strip=True).split()) or None
            continue
        link = next((a for a in el.find_all('a', href=True) if a.find('span') and not a.find('img')), None)
        if not link:
            continue
        name = ' '.join(link.find('span').get_text(' ', strip=True).split())
        p = link.find('p')
        rank = ' '.join(p.get_text(' ', strip=True).split()) if p else ''
        if name and (rank or group):   # a visiting entry may print no rank: the group heading is its title line
            out.append(dict(name_listed=name, titles=[x for x in (rank, group) if x], homepage=None, division=group, profile=link['href'].strip()))
    return out


FORMATS['snu_cse_drupal_rows'] = (snu_cse_drupal_rows, re.compile(r'class="views-field views-field-field-title"'))
FORMATS['snu_cse_next_cards'] = (snu_cse_next_cards, re.compile(r'href="/(?:en/)?people/faculty/\d+"'))


def snu_ee_dl_rows(h):
    """SNU Electrical and Computer Engineering (ee.snu.ac.kr / ece.snu.ac.kr /faculty/professor, 2016-2023): one <dl> per person, the Hangul name in
    span.name and the rank after the slash in the same <p> ('김용권 / 교수'); the person page (profid) is `profile` and the lab link under the list
    is the homepage; telephone, e-mail and research keywords are dropped. The page prints Hangul names only. Every person is on one page (no pager)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for dl in soup.find_all('dl'):
        nm = dl.select_one('dd span.name')
        if not nm:
            continue
        name = ' '.join(nm.get_text(' ', strip=True).split())
        p = nm.find_parent('p')
        title = ' '.join(p.get_text(' ', strip=True).split()) if p else ''
        title = title.split('/', 1)[1].strip() if '/' in title else ''
        a = nm.find('a', href=True)
        home = next((x['href'].strip() for x in dl.select('ul a[href^="http"]')), None)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=home, division=None, profile=a['href'].strip() if a else None))
    return out


FORMATS['snu_ee_dl_rows'] = (snu_ee_dl_rows, re.compile(r'<span class="name"><a href="/faculty/professor\?mode=view'))


def snu_ece_prof_wrap(h):
    """SNU Electrical and Computer Engineering (ece.snu.ac.kr/research-faculty/faculty/full-time, 2024-): div.prof-wrap per person, the Hangul name in
    the h3 link and the rank in its span.nocolor; a role in parentheses after the link ('(학부장)') is kept as a second title line; the lab link is
    the homepage; research keywords, telephone and e-mail are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for w in soup.select('div.prof-wrap'):
        h3 = w.find('h3')
        a = h3.find('a', href=True) if h3 else None
        if not a:
            continue
        rank_el = a.find('span')
        rank = ' '.join(rank_el.get_text(' ', strip=True).split()) if rank_el else ''
        if rank_el:
            rank_el.extract()
        name = ' '.join(a.get_text(' ', strip=True).split())
        role = ' '.join(' '.join(s.get_text(' ', strip=True) for s in h3.find_all('span', recursive=False)).split())
        home = next((x['href'].strip() for x in w.select('.homepage a[href^="http"]')), None)
        if name and rank:
            out.append(dict(name_listed=name, titles=[x for x in (rank, role) if x], homepage=home, division=None, profile=a['href'].strip()))
    return out


FORMATS['snu_ece_prof_wrap'] = (snu_ece_prof_wrap, re.compile(r'class="prof-wrap'))


def snu_cse_any(h):
    """One format for every SNU CSE era (a slot's eras share the first era's format): the Drupal list (2016-) or the Next.js card grid (2024-)."""
    return snu_cse_drupal_rows(h) if 'views-field-field-title' in h else snu_cse_next_cards(h)


def snu_ee_emeritus(h):
    """SNU Electrical and Computer Engineering emeritus and former faculty (ee.snu.ac.kr/faculty/emeritus-professor, -2023): ul.img-list-col5 cards,
    p.name '이승원 <span>명예교수</span>' and p.tit '재직기간 1948.9~1988.8' (service years, kept as the second title line); photos are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('ul.img-list-col5 div.box'):
        nm = box.select_one('p.name')
        if not nm:
            continue
        rank_el = nm.find('span')
        rank = ' '.join(rank_el.get_text(' ', strip=True).split()) if rank_el else ''
        full = ' '.join(nm.get_text(' ', strip=True).split())
        name = full[:full.rfind(rank)].strip() if rank and full.endswith(rank) else full
        tit = box.select_one('p.tit')
        tenure = ' '.join(tit.get_text(' ', strip=True).split()) if tit else ''
        if name and rank:
            out.append(dict(name_listed=name, titles=[x for x in (rank, tenure) if x], homepage=None, division=None))
    return out


def snu_ece_emeritus_cards(h):
    """SNU ECE emeritus and former faculty, new site (ece.snu.ac.kr/research-faculty/faculty/emeritus, 2024-): div.portfolio-desc.ece with
    '<h3>故 양흥석 <em>명예교수</em></h3><span>1948.09 ~ 1989.02</span>'. The deceased marker 故 stays in `quote_name` only."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for d in soup.select('div.portfolio-desc.ece'):
        h3 = d.find('h3')
        em = h3.find('em') if h3 else None
        if not em:
            continue
        rank = ' '.join(em.get_text(' ', strip=True).split())
        em.extract()
        printed = ' '.join(h3.get_text(' ', strip=True).split())
        name = printed.lstrip('故').strip()
        sp = d.find('span')
        tenure = ' '.join(sp.get_text(' ', strip=True).split()) if sp else ''
        if name and rank:
            out.append(dict(name_listed=name, titles=[x for x in (rank, tenure) if x], homepage=None, division=None,
                            **({'quote_name': printed} if printed != name else {})))
    return out


def snu_ece_any(h):
    """One format for every SNU ECE era and list: the <dl> list on ee/ece.snu.ac.kr/faculty/professor (-2023), the emeritus cards, or the prof-wrap cards (2024-)."""
    if 'class="img-list-col5' in h:
        return snu_ee_emeritus(h)
    if 'portfolio-desc ece' in h:
        return snu_ece_emeritus_cards(h)
    return snu_ece_prof_wrap(h) if 'class="prof-wrap' in h else snu_ee_dl_rows(h)


FORMATS['snu_cse_any'] = (snu_cse_any, re.compile(r'(?!)'))
FORMATS['snu_ece_any'] = (snu_ece_any, re.compile(r'(?!)'))


def snu_gsds_people(h):
    """SNU Graduate School of Data Science faculty (gsds.snu.ac.kr/people/faculty/, 2023-): an <h4> group heading ('전임 교수') over <h3> person names
    ('김태섭 Taesup Kim': Hangul name and a secondary Latin name in one heading). The page prints NO rank: the group heading is the title line,
    so a rank must come from the person's home unit later. The person page is `profile`; contact details are not on the page."""
    soup = BeautifulSoup(h, 'html.parser')
    out, group = [], None
    for el in soup.find_all(['h4', 'h3']):
        if el.name == 'h4':
            group = ' '.join(el.get_text(' ', strip=True).split()) or None
            continue
        a = el.find('a', href=True)
        name = ' '.join(el.get_text(' ', strip=True).split())
        if name and group and a and '/people-post/' in a['href']:
            out.append(dict(name_listed=name, titles=[group], homepage=None, division=group, profile=a['href'].strip()))
    return out


FORMATS['snu_gsds_people'] = (snu_gsds_people, re.compile(r'(?!)'))


def snu_gsai_cards(h):
    """SNU Interdisciplinary Program in Artificial Intelligence faculty (gsai.snu.ac.kr, the Elementor 교수진 목록 page, 2022-): one <article> per person
    whose jet-headline <h2> holds the Hangul name (first label) and the rank or role (second label: '교수', '전공주임, 교수'); the Latin name, areas,
    telephone and e-mail in the card are dropped. The Hangul name and the title are adjacent in the page text, so the quote runs name-through-title."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for art in soup.find_all('article'):
        h2 = art.find('h2')
        labels = [' '.join(x.get_text(' ', strip=True).split()) for x in h2.select('.jet-headline__label')] if h2 else []
        if len(labels) >= 2 and labels[0] and labels[1]:
            a = art.find('a', href=True)
            out.append(dict(name_listed=labels[0], titles=[labels[1]], homepage=a['href'].strip() if a and a['href'].startswith('http') else None, division=None))
    return out


FORMATS['snu_gsai_cards'] = (snu_gsai_cards, re.compile(r'(?!)'))


def snu_gsds_ko_h3(h):
    """SNU Graduate School of Data Science faculty, Drupal era (gsds.snu.ac.kr/ko/faculty, 2019-2022): '<h3>name <span>/ rank (role)</span></h3>' per person
    inside the page body, each followed by a table (photo, Homepage link, research line, career, office and e-mail: only the Homepage link is kept)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h3 in soup.find_all('h3'):
        text = ' '.join(h3.get_text(' ', strip=True).split())
        if ' / ' not in text and '/' not in text:
            continue
        name, title = (x.strip() for x in text.split('/', 1))
        tbl = h3.find_next_sibling('table')
        home = next((a['href'].strip() for a in (tbl.find_all('a', href=True) if tbl else []) if a['href'].startswith('http') and 'mailto' not in a['href']), None)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], homepage=home, division=None))
    return out


def snu_gsds_any(h):
    """One format for every SNU GSDS era: the 2023- people cards or the 2019-2022 Drupal h3 list."""
    return snu_gsds_people(h) if '/people-post/' in h else snu_gsds_ko_h3(h)


FORMATS['snu_gsds_ko_h3'] = (snu_gsds_ko_h3, re.compile(r'(?!)'))
FORMATS['snu_gsds_any'] = (snu_gsds_any, re.compile(r'(?!)'))


# ---- Max Planck computing institutes (MPG onboarding, 2026-12-02) ----
def _mpg_name(printed):
    """(name, parenthetical role or None) from a printed MPI name: leading Prof./Dr./Dr.-Ing./habil. and a trailing ', Ph.D.' are dropped."""
    s = ' '.join(printed.replace('\xa0', ' ').split())
    role = re.search(r'\(([^)]*)\)\s*$', s)
    if role:
        s = s[:role.start()].strip()
    s = re.sub(r'^(?:(?:Prof|Dr|Ing|habil|Priv)\.?[\s-]*)+', '', s)
    s = re.sub(r',?\s*Ph\.?\s*D\.?$', '', s).strip()
    return s, (role.group(1) if role else None)


def mpg_inf_departments_2017(h):
    """MPI for Informatics /departments page 2016-2021 (TYPO3, one `div.department_overview` header per department, then a
    `table.contenttable` of research groups). The header prints the director after the h1 department title ('D1 Algorithms and Complexity
    Prof. Dr. Kurt Mehlhorn'; 2020: 'Anja Feldmann, Ph.D. (Acting Director)'); each table row is a group title cell and a cell with one or
    more leader links ('Dr. He Sun'). Directors get division 'Director', group leaders 'Research group leader'. Honorifics are not kept in
    name_listed; the quote runs from the department or group title through the printed name, which is the only place the role is printed."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    clean = lambda s: ' '.join(s.replace('\xa0', ' ').split())
    for head in soup.select('div.department_overview'):
        if head.select_one('.department_title h1 a[title^="Former Department"]'):
            continue
        num = head.select_one('div.department_number')
        title = head.select_one('div.department_title h1')
        if not title:
            continue
        dept = clean((num.get_text(' ') if num else '') + ' ' + title.get_text(' '))
        for a in head.select('div.department_title > a[href]'):
            full = clean(a.get_text(' '))
            nm, role = _mpg_name(full)
            if nm:
                out.append(dict(name_listed=nm, titles=[dept] + (['Prof.'] if re.match(r'^Prof\.', full) else []) + ([f'({role})'] if role else []), homepage=a['href'], division='Research group leader' if re.match(r'RG\d', dept) else 'Director',
                                profile=None, quote=f'{dept} {full}'))
        table = head.find_next('table', class_='contenttable')
        nxt = head.find_next('div', class_='department_overview')
        if table is None or (nxt is not None and table.sourceline and nxt.sourceline and table.sourceline > nxt.sourceline):
            continue
        for tr in table.select('tr'):
            if re.search(r'\bformer group\b', tr.get_text(' ', strip=True), re.I):
                continue
            tds = tr.find_all('td')
            if len(tds) < 2:
                continue
            group = clean(tds[0].get_text(' '))
            cell = clean(tds[1].get_text(' '))
            for a in tds[1].select('a[href]'):
                full = clean(a.get_text(' '))
                nm, role = _mpg_name(full)
                if not nm or not group or full not in cell:
                    continue
                out.append(dict(name_listed=nm, titles=[group], homepage=a['href'], division='Research group leader', profile=None,
                                quote=f'{group} {cell}'.split(full)[0] + full))
    return out


FORMATS['mpg_inf_departments_2017'] = (mpg_inf_departments_2017, re.compile(r'class="box_header department_overview"'))


def mpg_inf_departments_2022(h):
    """MPI for Informatics /departments page from the 2022 TYPO3 redesign (live 2026): `div.department-header` with `__number`, `__title` and
    `__director` (plain text), followed by a `table.contenttable` whose rows are a group title cell and a leader cell (links, or plain text for
    a group the page does not link). Same output as mpg_inf_departments_2017; a department whose groups are not in a table gets its director only."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    clean = lambda s: ' '.join(s.replace('\xa0', ' ').split())
    heads = soup.select('div.department-header')
    for head in heads:
        if 'department-header--former' in (head.get('class') or []):
            continue
        num, title, dire = (head.select_one(f'.department-header__{k}') for k in ('number', 'title', 'director'))
        if not title:
            continue
        dept = clean((num.get_text(' ') if num else '') + ' ' + title.get_text(' '))
        if dire:
            full = clean(dire.get_text(' '))
            nm, role = _mpg_name(full)
            if nm:
                out.append(dict(name_listed=nm, titles=[dept] + (['Prof.'] if re.match(r'^Prof\.', full) else []) + ([f'({role})'] if role else []), homepage=None, division='Research group leader' if re.match(r'RG\d', dept) else 'Director', profile=None,
                                quote=f'{dept} {full}'))
        table = head.find_next('table', class_='contenttable')
        nxt = head.find_next('div', class_='department-header')
        if table is None or (nxt is not None and table.sourceline and nxt.sourceline and table.sourceline > nxt.sourceline):
            continue
        for tr in table.select('tr'):
            if re.search(r'\bformer group\b', tr.get_text(' ', strip=True), re.I):
                continue
            tds = tr.find_all('td')
            if len(tds) < 2:
                continue
            group = clean(tds[0].get_text(' '))
            cell = clean(tds[1].get_text(' '))
            for a in tds[1].select('a[href]'):
                full = clean(a.get_text(' '))
                nm, role = _mpg_name(full)
                if nm and group and full in cell:
                    out.append(dict(name_listed=nm, titles=[group], homepage=a['href'], division='Research group leader', profile=None,
                                    quote=f'{group} {cell}'.split(full)[0] + full))
    return out


FORMATS['mpg_inf_departments_2022'] = (mpg_inf_departments_2022, re.compile(r'class="department-header__number"'))


def mpg_sws_people_cards(h):
    """MPI for Software Systems /people/ page 2018- (WordPress theme `mpi-sws`): `h2.page__section-hd` groups (Faculty, Postdoctoral Researchers, ...)
    holding `section.section` blocks with an h3 heading (blank under 'Faculty': the faculty block itself) and `div.people__itm` cards (h4.person__name,
    the card link). The page prints no titles on the cards, so the section heading is the title: Faculty, Research Group Leaders, Affiliated Faculty, Faculty Emeriti.
    Postdocs, students, interns, visitors, staff and the undated 'Former members' list are not faculty and are skipped. The quote joins the
    printed name and the printed heading as two excerpts."""
    soup = BeautifulSoup(h, 'html.parser')
    keep = {'faculty': 'Faculty', 'research group leaders': 'Research Group Leaders', 'affiliated faculty': 'Affiliated Faculty', 'faculty emeriti': 'Faculty Emeriti'}
    out, group = [], ''
    for el in soup.find_all(['h2', 'section']):
        if el.name == 'h2':
            group = ' '.join(el.get_text(' ', strip=True).split())
            continue
        if 'section' not in (el.get('class') or []):
            continue
        ttl = el.select_one('.section__ttl')
        heading = ' '.join(ttl.get_text(' ', strip=True).split()) if ttl else ''
        label = keep.get((heading or group).lower())
        if not label or (heading and group.lower() != 'faculty'):
            continue
        for card in el.select('div.people__itm'):
            nm = card.select_one('h4.person__name')
            link = card.select_one('a[href]')
            if nm and nm.get_text(strip=True):
                name = ' '.join(nm.get_text(' ', strip=True).split())
                out.append(dict(name_listed=name, titles=[label], homepage=None, division=None, profile=link['href'] if link else None,
                                quote_parts=[name, label if heading else group]))
    return out


FORMATS['mpg_sws_people_cards'] = (mpg_sws_people_cards, re.compile(r'class="person__name"'))


def mpg_sp_faculty_bios(h):
    """MPI for Security and Privacy /4245/faculty (Faculty & RGLs; CMS page 2020-): one `<p><strong><a href=".../person/N/...">Name</a></strong> is a
    founding director of MPI-SP. ...` paragraph per person. The first sentence of the bio is the printed role ('is a tenure-track faculty member at
    MPI-SP leading the Responsible Computing group'): it is the title and the quote runs from the name through that sentence."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for a in soup.select('p > strong > a.external'):
        p = a.find_parent('p')
        name = ' '.join(a.get_text(' ', strip=True).split())
        text = ' '.join(p.get_text(' ', strip=True).split())
        if not name or not text.startswith(name):
            continue
        rest = text[len(name):].strip()
        if not re.match(r'(?:is|was)\s+(?:a|an|the)\b', rest):
            continue
        m = re.search(r'(?<=[A-Za-z]{2})\.(?=\s+[A-Z]|$)', rest)
        sentence = (rest[:m.start()] if m else rest).strip()
        if sentence:
            out.append(dict(name_listed=name, titles=[re.split(r',?\s+and\s+affiliated professor at\b', sentence, maxsplit=1, flags=re.I)[0].rstrip(', ')], homepage=None, division=None, profile=a.get('href'), quote=f'{name} {sentence}'))
    return out


FORMATS['mpg_sp_faculty_bios'] = (mpg_sp_faculty_bios, re.compile(r'<p[^>]*><strong><a class="external" href="[^"]*"[^>]*>[^<]+</a></strong>\s*(?:&nbsp;|\xa0)?\s*is a\b'))


mpg_inf_departments_any = _first_parse(mpg_inf_departments_2022, mpg_inf_departments_2017)   # one slot spans both site eras
FORMATS['mpg_inf_departments_any'] = (mpg_inf_departments_any, re.compile(r'(?!)'))


def mpg_mpgde_institute_directors(h):
    """A Max Planck Society institute page on www.mpg.de (e.g. /1342929/intelligent-systems-tuebingen), 'Directors' tab: `#members-list` holds one
    `div.teaser` per director, name link `a.h2` (a retired director prints ', em.') and `p.topic` ('Department Perceiving Systems'). Contact lines are
    never kept. Title 'Directors' is the tab's own label; the department is the division; 'em.' becomes an emeritus title. A site with one or two
    directors is normal, so its slot names `min_entries`."""
    soup = BeautifulSoup(h, 'html.parser')
    box = soup.select_one('#members-list')
    out = []
    for t in (box.select('div.teaser') if box else []):
        link = t.select_one('a.h2')
        topic = t.select_one('p.topic')
        if not link or not topic:
            continue
        printed = ' '.join(link.get_text(' ', strip=True).split())
        dept = ' '.join(topic.get_text(' ', strip=True).split())
        em = bool(re.search(r',\s*em\.?$', printed))
        name = re.sub(r',\s*em\.?$', '', printed).strip()
        if name and dept:
            out.append(dict(name_listed=name, titles=[dept, 'Directors'] + (['em.'] if em else []), homepage=None, division=re.sub(r'^Department\s+', '', dept),
                            profile=link.get('href'), quote_parts=[printed, dept, 'Directors']))
    return out


FORMATS['mpg_mpgde_institute_directors'] = (mpg_mpgde_institute_directors, re.compile(r'id="members-list"'))


def mpg_cis_institute_directors(h):
    """Computer Science Research at Max Planck Institutes portal (www.cis.mpg.de/<institute>/, 2016-): an `h3` 'Directors in the Area of Computer
    Science' followed by `<p><a>Name</a><br />Department</p>` paragraphs. Title is the printed heading, the department is the division and the
    second line of the paragraph. Only directors are listed; contact details are not on the page."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.find_all(['h2', 'h3', 'h4']):
        label = ' '.join(head.get_text(' ', strip=True).split())
        if not re.search(r'\bdirectors?\b', label, re.I):
            continue
        for sib in head.find_all_next(['p', 'h2', 'h3', 'h4']):   # the 2024+ theme wraps the heading and the paragraphs in separate modules
            if sib.name != 'p':
                break
            a = sib.find('a')
            if not a:
                continue
            name = ' '.join(a.get_text(' ', strip=True).split())
            lines = [' '.join(x.split()) for x in sib.get_text('\n', strip=True).split('\n') if x.strip()]
            dept = lines[1] if len(lines) > 1 and lines[0] == name else ''
            if name and dept:
                out.append(dict(name_listed=name, titles=[label, dept], homepage=None, division=dept, profile=a.get('href'), quote_parts=[name, dept, label]))
    return out


FORMATS['mpg_cis_institute_directors'] = (mpg_cis_institute_directors, re.compile(r'<h[234][^>]*>\s*Directors[^<]*</h[234]>'))


def columbia_cs_table(h):
    """Columbia CS faculty page 2016-2017 (www.cs.columbia.edu/people/faculty): two table.listPersons (Faculty, then 'Faculty Emeritus and Former Faculty');
    per person td[id$=-bio-N] holding the name link ('Aho, Alfred&nbsp;V.'), the title(s) as <font size=2> text ('<br>'-separated lines) and, after it,
    Office/Phone/E-mail/Research Interests (all dropped). The table order gives `division`."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for k, table in enumerate(soup.select('table.listPersons')):
        group = 'Faculty' if k == 0 else 'Faculty Emeritus and Former Faculty'
        for td in table.select('td[id*="-bio-"]'):
            a = td.find('a')
            f = td.find('font')
            if a is None:
                continue
            name = ' '.join(a.get_text(' ', strip=True).split())
            titles = [' '.join(x.split()) for x in (f.get_text('\n').split('\n') if f else []) if x.strip()]
            if name and titles:
                out.append(dict(name_listed=name, titles=titles, homepage=a.get('href'), division=group, profile=None))
    return out


FORMATS['columbia_cs_table'] = (columbia_cs_table, re.compile(r'class="listPersons"'))


def columbia_cs_wp_rows(h):
    """Columbia CS WordPress faculty page 2018- (www.cs.columbia.edu/people/faculty/): div.faculty-row, name in span.faculty-name > a ('Allen, Peter Kirby'),
    the title(s) in div.faculty-title > small; the page holds the Faculty section and, after <a id=emeritus>, 'Faculty Emeritus and Former Professors' (kept
    as `division`). The contact-info block (office, phone, e-mail) and interests are dropped."""
    cut = h.find('id="emeritus"')
    head = BeautifulSoup(h, 'html.parser').select_one('h1.entry-title')
    first = ' '.join(head.get_text(' ', strip=True).split()) if head else 'Faculty'   # /people/faculty-emeritus and /people/affiliates print their own page heading
    out = []
    for part, group in ((h if cut < 0 else h[:cut], first), ('' if cut < 0 else h[cut:], 'Faculty Emeritus and Former Professors')):
        for row in BeautifulSoup(part, 'html.parser').select('div.faculty-row'):
            a = row.select_one('span.faculty-name a')
            t = row.select_one('div.faculty-title small')
            if a is None or t is None:
                continue
            name = ' '.join(a.get_text(' ', strip=True).split())
            titles = [' '.join(x.split()) for x in t.get_text('\n').split('\n') if x.strip()]
            if name and titles:
                out.append(dict(name_listed=name, titles=titles, homepage=a.get('href'), division=group, profile=None))
    return out


FORMATS['columbia_cs_wp_rows'] = (columbia_cs_wp_rows, re.compile(r'class="faculty-name-and-title"|faculty-row'))


def columbia_cs_any(h):
    """Columbia CS /people/faculty/ across its 2017 platform change: the 2016-17 table or the WordPress faculty rows, whichever the capture is."""
    return columbia_cs_table(h) or columbia_cs_wp_rows(h)


FORMATS['columbia_cs_any'] = (columbia_cs_any, re.compile(r'class="listPersons"|faculty-row'))


def edinburgh_inf_people_list(h):
    """School of Informatics academic-staff list on the University site, 2016-2024-11 (www.ed.ac.uk/informatics/people/academic): a names-only
    <div class="inf-people"> list of links to the person's inf.ed.ac.uk staff page. The page prints no title, so the entry carries only the
    literal preceding academic heading when present (never a guessed rank).
    The category menu above the list, e-mail and phones are not read.
    """
    out = []
    soup = BeautifulSoup(h, 'html.parser')
    for box in soup.select('div.inf-people'):
        heading = box.find_previous(['h1', 'h2'])
        category = ' '.join(heading.get_text(' ', strip=True).split()) if heading else ''
        if not re.fullmatch(r'Academic(?: Staff)?', category, re.I):
            category = ''
        for li in box.select('li'):
            a = li.find('a', href=True)
            nm = ' '.join(a.get_text(' ', strip=True).split()) if a else ''
            if nm:
                out.append(dict(name_listed=nm, titles=[category] if category else [], homepage=a['href'], division=category or None,
                                quote_parts=[nm] + ([category] if category else [])))
    return out


FORMATS['edinburgh_inf_people_list'] = (edinburgh_inf_people_list, re.compile(r'<div[^>]*class="inf-people"'))


def edinburgh_inf_infotab(h):
    """School of Informatics staff tables on people.inf.ed.ac.uk, 2024-12- (academic.html): table.infotab with Name | Position | Email | Room | Phone.
    The name link and the Position text are kept; e-mail, room and phone are never read.
    """
    out = []
    for tb in re.findall(r'<table[^>]*class="[^"]*\binfotab\b[^"]*"[^>]*>(.*?)</table>', h, re.S):
        for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', tb, re.S):
            cells = re.findall(r'<td\b[^>]*>(.*?)</td>', tr, re.S)
            if len(cells) < 2:
                continue
            a = re.search(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', cells[0], re.S)
            nm = clean(a.group(2)) if a else clean(cells[0])
            if not nm:
                continue
            title = clean(cells[1])
            out.append(dict(name_listed=nm, titles=[title] if title else [], homepage=H.unescape(a.group(1)) if a else None, division=None))
    return out


FORMATS['edinburgh_inf_infotab'] = (edinburgh_inf_infotab, re.compile(r'<table[^>]*class="[^"]*\binfotab\b'))


def edinburgh_inf_any(h):
    """Both Informatics academic-staff eras under one slot name (plan_fetch takes one format per slot): the infotab table when the page has one,
    else the names-only inf-people list."""
    return edinburgh_inf_infotab(h) if re.search(r'<table[^>]*class="[^"]*\binfotab\b', h) else edinburgh_inf_people_list(h)


FORMATS['edinburgh_inf_any'] = (edinburgh_inf_any, re.compile(r'(?!)'))


# University of Waterloo (Cheriton School of Computer Science, Drupal 7 'staff-contact' directory, 2016-2024).
_UW_FACULTY_TITLE = re.compile(r'professor|lecturer|instructor|\bfaculty\b|emerit|\bchair\b|\bdirector\b|\bdean\b', re.I)


def _uw_contacts(h, title_sel):
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for div in soup.select('div.staff-contact'):
        a = div.select_one('div.entry h2 a')
        if a is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        t = div.select_one(title_sel)
        title = ' '.join(t.get_text(' ', strip=True).split()) if t is not None else ''
        g = div.select_one('.field-name-field-contact-group [rel="schema:affiliation"]')
        group = ' '.join(g.get_text(' ', strip=True).split()) if g is not None else None
        if not name or not (_UW_FACULTY_TITLE.search(title) or (group and _UW_FACULTY_TITLE.search(group))):
            continue
        if re.search(r'post[\s-]*doc|visitor|technical|administrative|specialist|laborator|lab\s+instructor|coordinator', title + ' ' + (group or ''), re.I) and not re.search(r'professor|lecturer', title, re.I):
            continue
        out.append(dict(name_listed=name, titles=[title or group], homepage=None, division=group, profile=a.get('href')))
    return out


def uwaterloo_cs_staff_contact(h):
    """Waterloo CS people directory, Drupal 7 (cs.uwaterloo.ca/about/people/faculty, 2016-2019): ONE page holds every contact (faculty, adjuncts, sessionals,
    staff, postdocs, visitors) as div.staff-contact with h2 name, a schema:jobTitle title and a taxonomy 'Group' (Faculty, Professors, Cross Appointments,
    Adjunct Professors, Emeritus, ...). Kept: contacts whose title or group is an academic appointment (professor, lecturer, instructor, emeritus, chair,
    director); staff, technical, administrative, postdoc and visitor rows are dropped. The Group is kept as `division`; e-mail, phone and office fields are dropped."""
    return _uw_contacts(h, '[property="schema:jobTitle"], .field-name-field-contact-title .field-item')


def uwaterloo_cs_contacts_list(h):
    """Waterloo CS 'Contacts' list (cs.uwaterloo.ca/about/people, 2017-2024): the same div.staff-contact cards, but the printed title sits in
    field-contact-title (no schema:jobTitle, no Group). One page lists every contact; the same academic-appointment filter applies."""
    return _uw_contacts(h, '.field-name-field-contact-title .field-item, [property="schema:jobTitle"]')


FORMATS['uwaterloo_cs_staff_contact'] = (uwaterloo_cs_staff_contact, re.compile(r'class="staff-contact clearfix"(?s:.){0,1500}schema:jobTitle'))
FORMATS['uwaterloo_cs_contacts_list'] = (uwaterloo_cs_contacts_list, re.compile(r'class="staff-contact clearfix"'))


def _uwaterloo_name(printed):
    """Separate post-nominal credentials from the source's given-first heading."""
    parts = printed.split(',')
    credentials = r'(?:FIEEE|FCAE|FRSC|PEng|P\.?\s*Eng\.?|Ph\.?D\.?|DSc|FASCE|FEIC)'
    if len(parts) > 1 and all(re.fullmatch(r'(?:' + credentials + r'(?:\s*\([A-Za-z ]+\))?\s*)+', p.strip(), re.I) for p in parts[1:]):
        return dict(name_listed=parts[0].strip(), quote_name=printed)
    return dict(name_listed=printed)


def uwaterloo_contacts_cards(h):
    """University of Waterloo Drupal 10 'Contacts' view (uwaterloo.ca/<unit>/contacts, 2024-2026; CS, C&O, STAT, SYDE, ECE, IQC share it): one
    div.uw-contact per person with the name link in h2.uw-contact__h2 and the printed appointment in span.uw-contact__position. With no group filter one
    page lists every contact of the unit (faculty, adjuncts, staff, postdocs); the academic-appointment filter of the 2016-2024 CS formats keeps professors,
    lecturers, instructors and emeriti. E-mail, phone, office, degrees and interests are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for div in soup.select('div.uw-contact'):
        a = div.select_one('h2.uw-contact__h2 a')
        p = div.select_one('.uw-contact__position')
        if a is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        title = ' '.join(p.get_text(' ', strip=True).split()) if p is not None else ''
        if not name or not title or not _UW_FACULTY_TITLE.search(title):
            continue
        if re.search(r'post[\s-]*doc|visitor|technical|administrative|specialist|laborator|lab\s+instructor|coordinator', title, re.I) and not re.search(r'professor|lecturer', title, re.I):
            continue
        out.append(dict(**_uwaterloo_name(name), titles=[title], homepage=None, division=None, profile=a.get('href')))
    return out


FORMATS['uwaterloo_contacts_cards'] = (uwaterloo_contacts_cards, re.compile(r'class="uw-contact__h2"'))


def uwaterloo_people_profiles(h):
    """University of Waterloo Drupal 7 'People profiles' view (uwaterloo.ca/<unit>/people-profiles, 2016-2024; CS, ECE, C&O, STAT, SYDE share it): one
    div.custom-listing-page per profiled person with the name link in h2.anchor-name and the printed appointment in the profile-title field. Only
    people with a profile page appear, so the list is a partial roster; the academic-appointment filter of the other Waterloo formats applies.
    Photo, body text and research-interest summaries are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for div in soup.select('div.custom-listing-page'):
        a = div.select_one('h2.anchor-name a')
        t = div.select_one('.field-name-field-profile-title .field-item')
        if a is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        title = ' '.join(t.get_text(' ', strip=True).split()) if t is not None else ''
        if name and title and _UW_FACULTY_TITLE.search(title):
            if re.search(r'specialist|laborator|lab\s+instructor|coordinator|technical|administrative', title, re.I) and not re.search(r'professor|lecturer', title, re.I):
                continue
            out.append(dict(**_uwaterloo_name(name), titles=[title], homepage=None, division=None, profile=a.get('href')))
    return out


FORMATS['uwaterloo_people_profiles'] = (uwaterloo_people_profiles, re.compile(r'class="custom-listing-page clearfix"'))


uwaterloo_any = _first_parse(uwaterloo_contacts_cards, uwaterloo_cs_staff_contact, uwaterloo_cs_contacts_list, uwaterloo_people_profiles)   # one slot spans the Drupal 7 and Drupal 10 eras
FORMATS['uwaterloo_any'] = (uwaterloo_any, re.compile(r'(?!)'))
# ---- CAS computing institutes (D-0099): Han-script rank pages of the CAS TRS sites --------------------------------------------------------
def _cas_rank_title(soup):
    """The rank the page is about: its <h2> (CASIA) or <title> (ISCAS), e.g. '研究员(正高级工程师）' -> kept whole; rank words are read from it."""
    for node in (soup.select_one('.wrap-main h2'), soup.title):
        text = ' '.join(node.get_text(' ', strip=True).split()) if node else ''
        text = re.split(r'-{2,}', text)[0].strip()
        if text:
            return text
    return ''


def cas_thumbs(h):
    """CASIA 2016-2024 rank pages (ia.cas.cn/rcjy/zgjgwry/, fgjgwry/): `div.thumbnail h5 a` is one researcher (Han name), the page heading is the rank."""
    soup = BeautifulSoup(h, 'html.parser')
    title = _cas_rank_title(soup)
    out = []
    for card in soup.select('div.thumbnail'):
        link = card.select_one('h5 a[href]')
        name = ''.join(link.get_text('', strip=True).split()) if link else ''
        if name and title:
            printed = ' '.join(link.get_text(' ', strip=True).split())
            out.append(dict(name_listed=name, quote_name=printed, quote_parts=[printed, title], titles=[title], homepage=None, division=None, profile=link['href']))
    return out


_CAS_SPACE = re.compile(r'[\xa0\u2000-\u200a\u202f\u205f\u3000]+')


def cas_text_names(h):
    """ISCAS 2016-2026 rank pages (is.cas.cn/rcdw2016/yjyzgjgcs2016/, fyjygjgcs2016/): the names are free text in `#xlmain .text` paragraphs,
    separated by no-break spaces; a two-character name is written with a space inside ('王\xa0 青'), so consecutive one-character Han pieces pair up.
    The first paragraph is the rank heading ('研究员（排名不分先后）')."""
    soup = BeautifulSoup(h, 'html.parser')
    body = soup.select_one('#xlmain .text')
    if not body:
        return []
    for st in body.find_all('style'):
        st.decompose()
    title = _cas_rank_title(soup)
    out = []
    for para in body.find_all('p'):
        # Inline font/span boundaries do not print an extra space. Preserve
        # the actual no-break spaces that separate names and name characters.
        text = para.get_text('')
        if '排名不分先后' in text or not text.strip():
            continue
        pieces = [p.strip() for p in _CAS_SPACE.split(text) if p.strip()]
        i = 0
        while i < len(pieces):
            piece = pieces[i]
            printed = ' '.join(piece.split())
            if re.fullmatch(r'[一-鿿]', piece) and i + 1 < len(pieces) and re.fullmatch(r'[一-鿿]', pieces[i + 1]):
                printed = piece + ' ' + pieces[i + 1]
                piece, i = piece + pieces[i + 1], i + 1
            i += 1
            if re.search(r'[一-鿿]{2,4}|[A-Za-z]', piece) and title:
                out.append(dict(name_listed=' '.join(piece.split()), quote_name=printed, quote_parts=[printed, title], titles=[title], homepage=None, division=None, profile=None))
    return out


def cas_td_names(h):
    """ISCAS 2023-2024 rank pages (is.cas.cn/rcdw2016/yjyzgjgcs2016/, fyjygjgcs2016/): the names sit one per <td> of an Excel-pasted table in `#xlmain .text`
    (the 2016-2022 and 2025 pages use free-text paragraphs instead, see cas_text_names); '&nbsp;' pads two-character names. The <title> is the rank."""
    soup = BeautifulSoup(h, 'html.parser')
    body = soup.select_one('#xlmain .text')
    title = _cas_rank_title(soup)
    out = []
    for cell in (body.find_all('td') if body else []):
        printed = ' '.join(_CAS_SPACE.sub(' ', cell.get_text(' ')).split())
        name = printed
        if re.fullmatch(r'[一-鿿](?: ?[一-鿿]){1,3}', name):
            name = name.replace(' ', '')
        elif not re.fullmatch(r"[A-Za-z][A-Za-z .'-]{3,40}", name):
            continue
        if title:
            out.append(dict(name_listed=name, quote_name=printed, quote_parts=[printed, title], titles=[title], homepage=None, division=None, profile=None))
    return out


def cas_sourcedb_cards(h):
    """CASIA 2016 rank pages (ia.cas.cn/rcjy/zgjgwry/, fgjgwry/, table cells of photo + name): the text link to sourcedb.ia.cas.cn/cn/iaexpert/ is one person;
    the photo link carries no text. The heading is the rank."""
    soup = BeautifulSoup(h, 'html.parser')
    title = ''
    for node in soup.select('td.blue14b'):
        text = ' '.join(node.get_text(' ', strip=True).split())
        if '研究员' in text and 'document.write' not in text and len(text) < 40:
            title = text
            break
    if not title:
        title = _cas_rank_title(soup)
    out = []
    for link in soup.find_all('a', href=re.compile(r'sourcedb\.ia\.cas\.cn/cn/iaexpert/')):
        name = ''.join(link.get_text('', strip=True).split())
        if title and re.fullmatch(r'[一-鿿]{2,4}', name):
            printed = ' '.join(link.get_text(' ', strip=True).split())
            out.append(dict(name_listed=name, quote_name=printed, quote_parts=[printed, title], titles=[title], homepage=None, division=None, profile=link['href']))
    return out



def cas_ict_table(h):
    """ICT 2016-2020 rank pages (ict.cas.cn/rcjy/zgjgwry/, fgjgwry/): table cells whose second link (text) goes to sourcedb.ict.cas.cn/cn/jssrck/ is one person; <title> is the rank."""
    soup = BeautifulSoup(h, 'html.parser')
    title = _cas_rank_title(soup)
    out, seen = [], set()
    for link in soup.select('a[href*="sourcedb.ict.cas.cn/cn/jssrck/"]'):
        name = ''.join(link.get_text('', strip=True).split())
        if name and title and link['href'] not in seen:
            seen.add(link['href'])
            printed = ' '.join(link.get_text(' ', strip=True).split())
            out.append(dict(name_listed=name, quote_name=printed, quote_parts=[printed, title], titles=[title], homepage=None, division=None, profile=link['href']))
    return out


def cas_ict_avatars(h):
    """ICT 2020-2026 rank pages (ict.cas.cn/yjdw/yjy2020/, fyjy2020/): `li.avatar-box` cards, the text link is the name; paged (index_N.html)."""
    soup = BeautifulSoup(h, 'html.parser')
    title = _cas_rank_title(soup)
    out = []
    for card in soup.select('li.avatar-box'):
        for link in card.select('a[href]'):
            name = ''.join(link.get_text('', strip=True).split())
            if name and title:
                printed = ' '.join(link.get_text(' ', strip=True).split())
                out.append(dict(name_listed=name, quote_name=printed, quote_parts=[printed, title], titles=[title], homepage=None, division=None, profile=link['href']))
                break
    return out


def cas_name_cards(h):
    """CASIA 2024-2026 rank pages (ia.cas.cn/rcdw/yjy/, fyjy/): `li > a.db[title]` cards with `div.name`; <title> is the rank; paged (data-pagecount, index_N.html)."""
    soup = BeautifulSoup(h, 'html.parser')
    title = _cas_rank_title(soup)
    out = []
    for link in soup.select('li a.db[href]'):
        node = link.select_one('div.name')
        name = ''.join((node.get_text('', strip=True) if node else link.get('title', '')).split())
        if name and title:
            printed = ' '.join((node.get_text(' ', strip=True) if node else link.get('title', '')).split())
            out.append(dict(name_listed=name, quote_name=printed, quote_parts=[printed, title], titles=[title], homepage=None, division=None, profile=link['href']))
    return out


FORMATS['cas_name_cards'] = (cas_name_cards, re.compile(r'class="img-boxs"'))
FORMATS['cas_ict_table'] = (cas_ict_table, re.compile(r'(?!)'))
FORMATS['cas_ict_avatars'] = (cas_ict_avatars, re.compile(r'class="[^"]*avatar-box'))
FORMATS['cas_thumbs'] = (cas_thumbs, re.compile(r'class="thumbnail"'))
FORMATS['cas_text_names'] = (cas_text_names, re.compile(r'(?!)'))
FORMATS['cas_td_names'] = (cas_td_names, re.compile(r'(?!)'))
FORMATS['cas_sourcedb_cards'] = (cas_sourcedb_cards, re.compile(r'(?!)'))


def cas_iscas_names(h):
    """ISCAS rank pages of every era: free-text paragraphs (2016-2022, 2025) or the Excel-pasted table (2023-2024)."""
    return cas_text_names(h) or cas_td_names(h)


def cas_casia_old(h):
    """CASIA rank pages before 2024: Bootstrap thumbnails (2017-2024) or the 2016 photo-and-name table."""
    return cas_thumbs(h) or cas_sourcedb_cards(h)


FORMATS['cas_iscas_names'] = (cas_iscas_names, re.compile(r'(?!)'))
FORMATS['cas_casia_old'] = (cas_casia_old, re.compile(r'(?!)'))


def cas_ucas_joomla(h):
    """UCAS School of Computer Science and Technology (scce.ucas.ac.cn/index.php/zh-CN/people/professors, associate-professors, 2022H2-2026): a Joomla
    `ul.b-listphoto`; each `li` has `a.bl-link` (Latin name, family name first) and `div.bl-info` lines 'Post: ...' (title) and 'Research Area: ...'."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul.b-listphoto > li'):
        link = li.select_one('a.bl-link')
        name = ' '.join(link.get_text(' ', strip=True).split()) if link else ''
        post = ''
        for info in li.select('div.bl-info'):
            text = ' '.join(info.get_text(' ', strip=True).split())
            if text.startswith('Post:'):
                post = text[5:].strip()
        if name:
            out.append(dict(name_listed=name, quote_parts=[name] + ([post] if post else []), titles=[post] if post else [], homepage=None, division=None, profile=link['href']))
    # The same official people directory uses dated article links for these
    # two categories. The active breadcrumb binds the role to this list;
    # navigation copies of a role cannot label an unrelated staff/news list.
    heading = soup.select_one('.b-pagepath.breadcrumb li.active')
    category = ' '.join(heading.get_text(' ', strip=True).split()) if heading else ''
    role = {'Associate Professors': ('associate-professors', 'Associate Professor'),
            'Lecturers': ('lecturers', 'Lecturer')}.get(category)
    if not out and role:
        for li in soup.select('.b-pagecontent ul.b-list > li'):
            link = li.find('a', href=True, recursive=False)
            if not link or not re.fullmatch(r'/index\.php/(?:zh-CN|en)/people/' + re.escape(role[0]) + r'/\d+-[^/?#]+', link['href']):
                continue
            name = ' '.join(link.get_text(' ', strip=True).split())
            if name:
                out.append(dict(name_listed=name, quote_parts=[name, category], titles=[role[1]],
                                homepage=None, division=None, profile=link['href']))
    return out


FORMATS['cas_ucas_joomla'] = (cas_ucas_joomla, re.compile(r'class="b-listphoto'))


def cas_iie_supervisors(h):
    """IIE graduate-supervisor list (iie.cas.cn/xsjy2020/dsjs2020/, 2021-2026): one article, per research room a bold room heading, then paragraphs
    '博导：name、name（共N人）' and '硕导：...'. The supervisor kind (博导 / 硕导) is the title; the room is the division.
    The earlier capture at this same URL uses the institute's supervisor-table layout."""
    soup = BeautifulSoup(h, 'html.parser')
    body = soup.select_one('#xlmain')
    out = []
    room = None
    for para in (body.find_all('p') if body else []):
        text = ''.join(para.get_text('', strip=True).split())
        m = re.match(r'(博导|硕导)[:：](.*)$', text)
        if not m:
            if text and para.find('strong') and '招生导师列表' not in text and len(text) < 30:
                room = text
            continue
        names = re.sub(r'[（(][^）)]*人[）)]\s*$', '', m.group(2))
        for name in re.split(r'[、,，;；]', names):
            if re.fullmatch(r'[一-鿿·]{2,5}', name):
                out.append(dict(name_listed=name, quote_parts=[name, m.group(1)], titles=[m.group(1)], homepage=None, division=room, profile=None))
    return out or cas_iie_supervisor_table(h)


FORMATS['cas_iie_supervisors'] = (cas_iie_supervisors, re.compile(r'(?!)'))


def cas_iie_supervisor_table(h):
    """IIE 导师列表 article (iie.cas.cn/yjsjy_101173/dsyd/201707/t20170712_4832169.html, archived 2018-2020): one table, header 姓名/专业技术职务/导师类别/...;
    a one-cell row names the research room, every other row is one supervisor. Titles are the rank (研究员, 正高级工程师, 教授) and the supervisor kind."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    room = None
    for tr in soup.select('#zoom tr, .TRS_Editor tr'):
        cells = [' '.join(td.get_text(' ', strip=True).split()) for td in tr.find_all(['td', 'th'])]
        if len(cells) == 1 and cells[0]:
            room = cells[0]
            continue
        if len(cells) < 3 or cells[0] == '姓名':
            continue
        name = cells[0].replace(' ', '')
        if re.fullmatch(r'[一-鿿·]{2,5}', name):
            titles = [t for t in cells[1:3] if t]
            out.append(dict(name_listed=name, quote_name=cells[0], quote_parts=[cells[0]] + titles, titles=titles, homepage=None, division=room, profile=None))
    return out


FORMATS['cas_iie_supervisor_table'] = (cas_iie_supervisor_table, re.compile(r'(?!)'))
def usc_viterbi_directory(h):
    """USC Viterbi faculty directory as www.cs.usc.edu/directory/faculty/ serves it (2017-2026; viterbi.usc.edu/directory/faculty/ is the same application):
    div.faculty-member per person, the name in h5.resultName, the title line(s) after it inside div.faculty-text (the 2017-2021 layout puts the link around the
    heading and the title in a plain div, the 2022- layout wraps the whole card in the link), the profile in the card's link
    (/directory/faculty/profile/?lname=..&fname=..). The e-mail link of the early layout and the photo are dropped; one page holds every faculty category."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.faculty-member'):
        head = card.select_one('h5.resultName')
        text = card.select_one('div.faculty-text')
        if head is None or text is None:
            continue
        link = head.find_parent('a') or card.find_parent('a') or card.find('a', href=re.compile(r'/directory/faculty/profile'))
        for a in text.select('a[href^="mailto:"]'):
            a.decompose()
        name = ' '.join(head.get_text(' ', strip=True).split())
        head.decompose()
        titles = [' '.join(x.split()) for x in text.get_text('\n').split('\n') if x.strip()]
        if name and titles:
            out.append(dict(name_listed=name, titles=titles, profile=link.get('href') if link else None, homepage=None, division=None))
    return out


FORMATS['usc_viterbi_directory'] = (usc_viterbi_directory, re.compile(r'class="faculty-member"'))


def usc_cs_people_views(h):
    """USC CS people page 2016-2017 (www.cs.usc.edu/people, Drupal 7 views): one page lists every person (faculty, PhD students, staff, postdocs) as li.views-row;
    the category is div.field-pfl-type ('Tenured & Tenure-Track Faculty', 'Research Faculty', 'Joint Faculty', 'Teaching Faculty', 'Adjunct & Part-Time Faculty'),
    the name is h2.title > a ('Adamchik, Victor') and the title is div.field-pfl-title. Only the faculty categories are kept (the category goes to `division`);
    students, staff and postdocs are dropped. Office, phone and e-mail are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('li.views-row'):
        kind = row.select_one('div.field-pfl-type')
        a = row.select_one('h2.title a')
        title = row.select_one('div.field-pfl-title')
        if kind is None or a is None or title is None:
            continue
        group = ' '.join(kind.get_text(' ', strip=True).split())
        name = ' '.join(a.get_text(' ', strip=True).split())
        titles = [' '.join(x.split()) for x in title.get_text('\n').split('\n') if x.strip()]
        # Some historical cards leave the category empty but print the person's
        # academic appointment in the dedicated title field.
        titled_faculty = not group and re.search(r'\b(?:professor|lecturer|instructor)\b', ' '.join(titles), re.I)
        if 'faculty' not in group.lower() and not titled_faculty:
            continue
        if name and titles:
            out.append(dict(name_listed=name, titles=titles, profile=a.get('href'), homepage=None, division=group))
    return out


FORMATS['usc_cs_people_views'] = (usc_cs_people_views, re.compile(r'class="field-pfl-type"'))
def uci_catalogue_faculty(h):
    """UC Irvine General Catalogue school faculty list, 2016-2026 (catalogue.uci.edu/<school>/, tab #facultycontainer; the all-campus /faculty/ page is the same markup).

    One entry per span.name: the name, the degree, the title span(s) ('Professor', 'Associate Professor of Teaching', endowed chairs) and the department span(s)
    ('of Computer Science', '; Informatics' for a joint appointment). Both kinds of span are kept as separate verbatim titles (a leading 'of ' / ';' dropped from the
    department spans), so the charter's title_filter selects a department by name and the rank is read from the title spans. The 2016 pages class only the first entry's div
    ('div.faculty'); the others are bare <div>, so the entry is the name span's parent either way. Research interests are not kept."""
    soup = BeautifulSoup(h, 'html.parser')
    root = soup.find(id='facultycontainer') or soup
    out = []
    for nm in root.find_all('span', class_='name'):
        row = nm.parent
        name = clean(nm.get_text(' ', strip=True))
        titles = [clean(s.get_text(' ', strip=True)) for s in row.find_all('span', class_='title')]
        depts = [clean(s.get_text(' ', strip=True)) for s in row.find_all('span', class_='department')]
        depts = [re.sub(r'^(?:of|;)\s+', '', d) for d in depts]
        titles = [t for t in titles + depts if t]
        if name and titles and any(s for s in row.find_all('span', class_='title')):
            out.append(dict(name_listed=name, titles=titles, homepage=None, profile=None, division=None, quote_parts=[name] + titles))
    return out


FORMATS['uci_catalogue_faculty'] = (uci_catalogue_faculty, re.compile(r'id="facultycontainer"'))
# ---- Technical University of Munich (TUM) Informatics and CIT listings (Stage 1, 2026-12-02): one reader per site era ----------------------------------
# The Fakultaet fuer Informatik site changed template three times before the 2022 reorganisation and the school-wide CIT lists replaced it afterwards.
# None of these auto-detect (the detector never matches): a page is only read by the era that names it in schools/tum.toml.
_TUM_LEAD = re.compile(r'^(?:(?:Prof|PD|Dr|Dipl|Hon|apl|Univ)\.?(?:[\s-]*(?:Dr|Ing|rer|nat|pol|habil|h\.c|E\.h|med|phil|techn|sc|ETH|Zürich|Prof|pd|Ph\.D|M\.Sc)\.?)*)(?:\s+|$)', re.I)


def _tum_t(node):
    return ' '.join(node.get_text(' ', strip=True).split()) if node is not None else ''


def _tum_strip_lead(printed):
    """'Prof. Dr.-Ing. habil. Markus Becherer' -> ('Markus Becherer', 'Prof. Dr.-Ing. habil.'); a trailing ', Ph.D.' is a degree, dropped from the name."""
    s = ' '.join(printed.replace('­', '').split())
    lead, rest = '', s
    while True:
        m = re.match(r'^(Prof\.|PD|Dr\.(?:-Ing\.)?|Dipl\.-\w+\.?|Hon\.-Prof\.|apl\.|pd\.|rer\.\s*nat\.|rer\.\s*pol\.|habil\.?|h\.c\.|E\.h\.|Ing\.|med\.|phil\.|Ph\.D\.|ETH|sc\.|Dr\.sc\.|Zürich|Prof)\s+', rest)
        if not m:
            break
        lead = (lead + ' ' + m.group(1)).strip()
        rest = rest[m.end():]
    rest = re.sub(r',\s*(?:Ph\.?D\.?|M\.?Sc\.?)\s*$', '', rest).strip(' ,')
    return rest, lead


def tum_infk_caption_2016(h):
    """Fakultaet fuer Informatik, TYPO3 site 2016-2017 (www.in.tum.de/metanavigation/personen-services/professorinnen-professoren.html): one dl.csc-textpic-image
    per person, dd.csc-textpic-caption = <p>Prof. S. Albers</p><p>Lehrstuhl XIV</p>&nbsp;Ordinaria; the h1 above names the group (Professorinnen & Professoren,
    Nachwuchsgruppenleiter, Privatdozenten). The printed name is an initial and a surname; the title lines are the chair and the Ordinarius/Extraordinarius word."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    main_group = next((_tum_t(x) for x in soup.find_all('h1') if re.search(r'professor', _tum_t(x), re.I)), None)
    for cap in soup.select('dd.csc-textpic-caption'):
        ps = [_tum_t(p) for p in cap.find_all('p')]
        ps = [p for p in ps if p]
        if not ps:
            continue
        printed = ps[0]
        name, lead = _tum_strip_lead(printed)
        tail = ' '.join(cap.get_text(' ', strip=True).split())
        for p in ps:
            tail = tail.replace(p, '', 1)
        extra = ' '.join(tail.split())
        if not name or not (lead or extra or len(ps) > 1):
            continue
        group = None
        for prev in cap.find_all_previous(['h1']):
            group = _tum_t(prev)
            break
        titles = ([lead] if lead else []) + ps[1:] + ([extra] if extra else []) + ([group] if group and group != main_group else [])
        link = cap.find('a', href=True)
        quote = ' '.join(' '.join(ps + ([extra] if extra else [])).split())
        entry = dict(name_listed=name, titles=titles, homepage=link['href'] if link else None, division=group, quote=quote)
        if group and group != main_group:
            entry.pop('quote')
            entry['quote_parts'] = [quote, group]   # the group heading precedes the person: a second verbatim excerpt
        out.append(entry)
    return out


def tum_infk_figure_captions(h):
    """Fakultaet fuer Informatik TYPO3 pages of 2021-2023 that show people as picture galleries (emeriti, former professors, second members):
    <figure><figcaption>Prof. F.L. Bauer &#9985;<br>Ordinarius<br>1962 - 1989</figcaption></figure>. Line 1 is the printed name, the next lines are the rank word
    and the years of service; a link around the picture is the homepage. A cross after the name marks a deceased person and is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for fig in soup.find_all('figure'):
        cap = fig.find('figcaption')
        if cap is None:
            continue
        lines = [' '.join(x.split()) for x in cap.get_text('\n').split('\n')]
        lines = [x for x in lines if x]
        if not lines:
            continue
        name, lead = _tum_strip_lead(lines[0].replace('\u2671', '').strip())
        name = name.strip(' \u2671')
        if not name or not (lead or len(lines) > 1):
            continue
        link = fig.find('a', href=True)
        titles = ([lead] if lead else []) + lines[1:]
        out.append(dict(name_listed=name, titles=titles, homepage=link['href'] if link else None, division=None, quote=' '.join(lines)))
    return out


def tum_infk_people_2018(h):
    """Department of Informatics TYPO3 site 2018-2021 (www.in.tum.de/en/the-department/people-services/professors/ and the 2021 /die-fakultaet/ pages): h2.lines per
    person ('Prof. Dr. Susanne Albers') followed by '<p>Full Professor - Chair 14</p>', a chair link and a 'Professor's Profile' link; h2.large names the group
    (TUM Junior Fellows, Adjunct Teaching Professor). The department's section menu repeats the printed names and is not read."""
    soup = BeautifulSoup(h, 'html.parser')
    out, group, main_group = [], 'Professors', None
    heads = soup.find_all(['h1', 'h2'])
    for i, hd in enumerate(heads):
        cls = hd.get('class') or []
        if hd.name == 'h1' and _tum_t(hd):
            group = _tum_t(hd)
            main_group = main_group or group
            continue
        if 'large' in cls:
            group = _tum_t(hd)
            continue
        if hd.name != 'h2' or 'lines' not in cls:
            continue
        printed = _tum_t(hd)
        name, lead = _tum_strip_lead(printed)
        if not name:
            continue
        body = []
        for el in hd.next_elements:
            if el is hd:
                continue
            if getattr(el, 'name', None) in ('h1', 'h2'):
                break
            if getattr(el, 'name', None) == 'p':
                body.append(el)
        rank = next((_tum_t(p) for p in body if not p.find('a') and not re.search(r'profil', _tum_t(p), re.I)
                     and re.search(r'professor|professur|chair|lehrstuhl|fellow|ordinari|vertretung', _tum_t(p), re.I)), '')
        chair = next((_tum_t(p) for p in body if p.find('a') and not re.search(r'profil\w*\s*$', _tum_t(p), re.I) and _tum_t(p)), '')
        prof = next((p.find('a', href=True) for p in body if re.search(r'profil', _tum_t(p), re.I) and p.find('a', href=True)), None)
        titles = [t for t in (lead, rank or chair, group if group != main_group else '') if t]
        quote = ' '.join(' '.join([printed, rank or chair]).split())
        parts = [quote] + ([group] if group != main_group else [])   # the group heading precedes the person: a second verbatim excerpt
        out.append(dict(name_listed=name, titles=titles, homepage=prof['href'] if prof else None, division=group, quote_parts=parts))
    return out


_TUM_CIT_GROUPS = re.compile(r'professor|professorium|zweitmitglied|emerit|ruhestand|honorar|adjunct|affiliated|distinguished|au(?:\u00df|ss)erplanm', re.I)


def tum_cit_memberlist(h):
    """TUM CIT school-wide lists 2022-12- (www.cit.tum.de/cit/school/personen/professuren/ and /en/cit/school/people/professors/): the members of the professorium
    are div.c-tummemberlist__name (span.title + the name; the 2022-12 template wrote div.name inside ul.group of div.tummemberlist) under 'Professors'; every other category (Affiliated, Adjunct, Honorary, Emeriti of Excellence, Retired,
    TUM Distinguished Affiliated; German: Zweitmitglieder, Aussserplanmaessige, Honorarprofessoren, im Ruhestand) is a plain ul > li name under its own h2. The page
    names no department. The TUMonline card link is not kept. The category heading is a second verbatim quote excerpt (it precedes the person)."""
    soup = BeautifulSoup(h, 'html.parser')
    root = soup.find('main') or soup
    out, group = [], ''
    for el in root.descendants:
        nm = getattr(el, 'name', None)
        if nm == 'h2':
            group = _tum_t(el)
            continue
        if nm == 'div' and ('c-tummemberlist__name' in (el.get('class') or []) or ('name' in (el.get('class') or []) and el.find_parent(class_='tummemberlist'))):
            a = el.find('a')
            title = _tum_t(el.select_one('span.title'))
            printed = _tum_t(a if a is not None else el)
            name = printed[len(title):].strip() if title and printed.startswith(title) else _tum_strip_lead(printed)[0]
            if name:
                out.append(dict(name_listed=name, titles=[x for x in (title, group) if x], homepage=None, division=group,
                                quote_parts=[printed] + ([group] if group else [])))
        elif nm == 'li' and group and _TUM_CIT_GROUPS.search(group) and not el.find('ul') and el.find_parent(class_=re.compile(r'ce-bodytext|frame-type-textmedia')):
            printed = _tum_t(el)
            name = re.sub(r'\s*\([^)]*\)\s*$', '', printed).strip()
            link = el.find('a', href=True)
            if 3 <= len(name) <= 70 and not re.search(r'[.:;]\s*$', name):
                out.append(dict(name_listed=name, titles=[group], homepage=None, division=group, profile=link['href'] if link else None,
                                quote_parts=[printed, group]))
    return out


def tum_math_cards(h):
    """Fakultaet fuer Mathematik / Department of Mathematics site 2019-2023 (www.ma.tum.de/de/personen/professoren.html and /en/people/professors.html): c-card
    blocks, each <p><strong>Prof. Dr. Ulrich Bauer</strong></p><p>Applied Topology and Geometry</p>; the page h1 names the main group and each h2 (Adjunct,
    Honorary, Emeriti of Excellence, Retired professors; German: Ausserplanmaessige, Honorar, im Ruhestand) starts another category."""
    soup = BeautifulSoup(h, 'html.parser')
    out, group, main = [], '', ''
    for el in soup.descendants:
        nm = getattr(el, 'name', None)
        if nm == 'h1' and 'c-page__headline' in (el.get('class') or []):
            main = group = _tum_t(el)
        elif nm == 'h2':
            group = _tum_t(el) or group
        elif nm == 'div' and 'c-card__body' in (el.get('class') or []):
            ps = [_tum_t(p) for p in el.find_all('p')]
            strong = el.find('strong')
            if strong is None:
                continue
            printed = _tum_t(strong)
            name, lead = _tum_strip_lead(printed)
            first = ps[0] if ps else ''
            suffix = first[len(printed):].strip() if first.startswith(printed) else ''
            acting = suffix if re.fullmatch(r'\(kommissarisch\)', suffix, re.I) else ''
            area = next((x for x in ps[1:] if x and not re.search(r'\(at\)|^secretariat$|^sekretariat$', x, re.I)), '')
            if not name:
                continue
            link = el.find_previous('a', href=True)
            link = link if link is not None and link.find('img') is not None else None
            titles = [x for x in (lead, acting, area, group if group != main else '') if x]
            quote = ' '.join(x for x in (printed, area) if x)
            entry = dict(name_listed=name, titles=titles, homepage=link['href'] if link else None, division=group)
            if acting:
                entry['quote_parts'] = [x for x in (first, area, group if group != main else '') if x]
            elif group and group != main:
                entry['quote_parts'] = [quote, group]
            else:
                entry['quote'] = quote
            out.append(entry)
    return out


def tum_math_any(h):
    """Mathematics slot across the 2019-2023 card pages and the CIT-template department page afterwards."""
    return tum_math_cards(h) or tum_cit_memberlist(h)


def tum_infk_professors_any(h):
    """One slot spans three Informatics site eras (the plan reads the first era's format for the whole slot): the 2016-2017 captions, else the 2018-2023 h2 cards."""
    return tum_infk_caption_2016(h) or tum_infk_people_2018(h)


def tum_infk_emeriti_any(h):
    """The emeriti and former-professor slot across the 2016-2017 captions and the 2021-2023 figure galleries."""
    return tum_infk_caption_2016(h) or tum_infk_figure_captions(h)


for _n, _f in (('tum_infk_caption_2016', tum_infk_caption_2016), ('tum_infk_people_2018', tum_infk_people_2018), ('tum_cit_memberlist', tum_cit_memberlist), ('tum_infk_figure_captions', tum_infk_figure_captions), ('tum_infk_professors_any', tum_infk_professors_any), ('tum_math_cards', tum_math_cards), ('tum_math_any', tum_math_any), ('tum_infk_emeriti_any', tum_infk_emeriti_any)):
    FORMATS[_n] = (_f, re.compile(r'(?!)'))
_TN_KEEP = re.compile(r'^(?:faculty|secondary[- ]appointment faculty|visiting professors|distinguished visiting professors|emeritus faculty)$', re.I)


def _tn_section(text):
    """'Emeritus Faculty (19)' -> 'Emeritus Faculty' (the page's own count and nbsp dropped)."""
    return ' '.join(re.sub(r'\(\s*\d+\s*\)\s*$', '', ' '.join((text or '').replace('\xa0', ' ').split())).split())


def technion_cs_names_list(h):
    """Taub Faculty of Computer Science /people/faculty/ as a plain name index (www.cs.technion.ac.il, 2016-2021 and again from 2023): ul.peoplelist
    under h2 section headings ('Faculty (55)', 'Secondary-Appointment Faculty', 'Visiting Professors', 'Distinguished Visiting Professors', 'Emeritus
    Faculty'); the 2016 page prints no h2 before the first list, whose section is the page's h1 'Faculty'. Each li is `<a class=homelink>` (the
    person's homepage) and `<a>Family, Given</a>` (the department info page). The page prints no rank: the section is the only title, so the quote
    is the name and the section heading as two verbatim excerpts. Sections of postdoctoral fellows, research associates, adjunct teachers,
    volunteers, visitors and 'In Memoriam' are not faculty and are left out."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for ul in soup.select('ul.peoplelist'):
        head = ul.find_previous('h2')
        heading = ' '.join(head.get_text(' ', strip=True).split()) if head else ' '.join((soup.find('h1') or soup).get_text(' ', strip=True).split()[:1]) or 'Faculty'
        section = _tn_section(heading)
        if not _TN_KEEP.match(section):
            continue
        for li in ul.find_all('li', recursive=False):
            home = li.select_one('a.homelink')
            link = next((a for a in li.find_all('a') if a is not home), None)
            if link is None:
                continue
            name = ' '.join(link.get_text(' ', strip=True).split())
            if not name:
                continue
            out.append(dict(name_listed=name, titles=[section], homepage=home.get('href') if home else None, division=section,
                            profile=link.get('href'), quote_parts=[name, heading]))
    return out


def technion_cs_cards(h):
    """Taub CS faculty cards (2022-: div.fm_card_wrapper under div.fm_position_wrapper > h2): `.fm_name` 'Shaull Almagor' and `.fm_status` the printed rank
    ('Senior Lecturer', 'Associate Professor', 'Professor', 'Associate Professor (Ret.)'); contact rows, research text and DBLP/Scholar icons are dropped.
    The section heading is a second title (a 'Professor' under 'Emeritus Faculty' is emeritus): the quote is 'name rank' and the heading."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    section = heading = None
    for el in soup.select('div.fm_position_wrapper h2, div.fm_card_wrapper'):
        if el.name == 'h2':
            heading = ' '.join(el.get_text(' ', strip=True).split())
            section = _tn_section(heading)
            continue
        if section is None or not _TN_KEEP.match(section):
            continue
        n = el.select_one('.fm_name')
        st = el.select_one('.fm_status')
        name = ' '.join(n.get_text(' ', strip=True).split()) if n else ''
        rank = ' '.join(st.get_text(' ', strip=True).split()) if st else ''
        if not name:
            continue
        site = next((a.get('href') for a in el.select('.fm_icons a') if a.find('img', alt=re.compile('website', re.I))), None)
        titles = [t for t in (rank, section) if t]
        out.append(dict(name_listed=name, titles=titles, homepage=site, division=section, profile=None,
                        quote_parts=[f'{name} {rank}'.strip(), heading]))
    return out


def technion_cs_directory(h):
    """Taub CS 'Directory with additional information' (/people/faculty/directory/, 2017-2021): h1/h2 section headings, then one div.personinfo per person:
    `<span class=personname>Hagit Attiya</span>, Prof.` (also ', Dr.', ', Associate Professor', ', Associate Professor (Ret.)'), a photo link to
    /people/<id>/, a dl with Homepage/Email/Office/Phone (the contact rows are dropped) and the research text. 'Dr.' under the main 'Faculty' heading is the
    Israeli senior-lecturer title; the section heading is a second title and the quote is 'name, rank' and the heading."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    section = heading = None
    for el in soup.select('h1, h2, div.personinfo'):
        if el.name in ('h1', 'h2'):
            heading = ' '.join(el.get_text(' ', strip=True).split())
            section = _tn_section(heading)
            continue
        name_el = el.select_one('span.personname')
        if name_el is None or section is None or not _TN_KEEP.match(section):
            continue
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        para = name_el.find_parent('p')
        text = ' '.join(para.get_text(' ', strip=True).split()) if para else name
        rank = text[len(name):].lstrip(' ,').strip() if text.startswith(name) else ''
        home = next((a.get('href') for dd in el.select('dl dd') for a in dd.find_all('a') if dd.find_previous_sibling('dt') and 'homepage' in dd.find_previous_sibling('dt').get_text().lower()), None)
        photo = para.find('a') if para else None
        titles = [t for t in (rank, section) if t]
        out.append(dict(name_listed=name, titles=titles, homepage=home, division=section,
                        profile=photo.get('href') if photo is not None else None, quote_parts=[f'{name}, {rank}' if rank else name, heading]))
    return out


def technion_cs_any(h):
    """The Taub CS faculty page across its template changes: cards (fm_card_wrapper), the 2017-2021 directory (div.personinfo) or the plain name index."""
    if 'fm_card_wrapper' in h:
        return technion_cs_cards(h)
    if 'class="personinfo"' in h:
        return technion_cs_directory(h)
    return technion_cs_names_list(h)


FORMATS['technion_cs_names_list'] = (technion_cs_names_list, re.compile(r'(?!)'))
FORMATS['technion_cs_cards'] = (technion_cs_cards, re.compile(r'(?!)'))
FORMATS['technion_cs_directory'] = (technion_cs_directory, re.compile(r'(?!)'))
FORMATS['technion_cs_any'] = (technion_cs_any, re.compile(r'(?!)'))


def _tn_family_first(printed):
    """True when a list of printed names ('Adler Robert', 'Atar Rami') is ordered family-name first: the page is alphabetical by family name, so
    the first tokens have fewer inversions than the last tokens (the Technion ECE pages flipped order between 2021 and 2022)."""
    def inversions(tokens):
        return sum(1 for a, b in zip(tokens, tokens[1:]) if a.lower() > b.lower())
    names = [n.split() for n in printed if len(n.split()) > 1]
    return inversions([n[0] for n in names]) <= inversions([n[-1] for n in names])


def _tn_given_first(printed, family_first):
    """'Adler Robert' -> 'Robert Adler' (family first: the given name is the last token, with the name before a trailing initial such as 'C.');
    'Rami Atar' stays. A name with a single token or a comma is returned as printed."""
    tokens = printed.split()
    if len(tokens) < 2 or ',' in printed or not family_first:
        return printed
    k = len(tokens) - 1
    while k > 1 and re.fullmatch(r'[A-Z]\.?', tokens[k]):
        k -= 1
    return ' '.join(tokens[k:] + tokens[:k])


def technion_ee_people(h):
    """Technion Electrical Engineering portal (webee.technion.ac.il/people/, 2016-2017): h3.title sections ('Faculty - Members', 'Faculty- Emeriti',
    'Faculty- Visitors'), one li per person with `<h4><a>Adler Robert</a>, <span>Professor</span></h4>` (family name first; emeriti are not linked),
    then Email/Phone/Office/Research (dropped). The printed rank is the title ('Professor Emeritus', 'Visiting Professor', 'Professor (Secondary
    Appoint.)'); name_listed is given-first, quote_name the printed order."""
    soup = BeautifulSoup(h, 'html.parser')
    raw = []
    for li in soup.select('li'):
        h4 = li.find('h4', recursive=False)
        span = h4.find('span') if h4 else None
        if h4 is None or span is None:
            continue
        a = h4.find('a')
        printed = ' '.join((a.get_text(' ', strip=True) if a else h4.get_text(' ', strip=True).split(',')[0]).split()).strip(' ,')
        rank = ' '.join(span.get_text(' ', strip=True).split())
        if printed and rank:
            head = li.find_previous('h3', class_='title')
            raw.append((printed, rank, a.get('href') if a else None, ' '.join(head.get_text(' ', strip=True).split()) if head else None))
    ff = _tn_family_first([r[0] for r in raw])
    return [dict(name_listed=_tn_given_first(p, ff), quote_name=p, titles=[rk], homepage=hp, division=sec, profile=None) for p, rk, hp, sec in raw]


def technion_ece_phonebook(h):
    """Technion ECE phone-book table (ece.technion.ac.il/people/ and /people/faculty-members/, 2021-): one `archive-phonebook-item-link` per person with
    `.sm-name` (given-first in 2021, family-first from 2022), the rank in `span.font-lt.lh-1` ('Professor', 'Associate Professor (Joint Affiliation with The
    Faculty of Computer Science)', 'Professor Emeritus', 'Retired Associate Professor', 'Incoming Assistant Professor'); h4.sm-name headings ('Secondary
    Affiliated Faculty', 'Emeriti') only name sections. The 2021-22 captures hold the first ten rows (ajax 'load more'): `is_paged` does not see that,
    so those half-years stay partial in the stage report. Phone, e-mail, office and research text are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    raw = []
    section = None
    for el in soup.select('h4.sm-name, div.archive-phonebook-item-link'):
        if el.name == 'h4':
            section = ' '.join(el.get_text(' ', strip=True).split())
            continue
        n = el.select_one('button .sm-name') or el.select_one('.sm-name')
        rk = el.select_one('span.font-lt')
        printed = ' '.join(n.get_text(' ', strip=True).split()) if n else ''
        rank = ' '.join(rk.get_text(' ', strip=True).split()) if rk else ''
        site = next((a.get('href') for a in el.select('a[href^="http"]') if 'ece.technion.ac.il' not in a.get('href', '') and not a.get('href', '').startswith('mailto')), None)
        if printed and rank:
            raw.append((printed, rank, site, section))
    ff = _tn_family_first([r[0] for r in raw])
    return [dict(name_listed=_tn_given_first(p, ff), quote_name=p, titles=[rk], homepage=hp, division=sec, profile=None, quote_parts=[p, rk]) for p, rk, hp, sec in raw]


def technion_ece_any(h):
    """Technion EE/ECE people pages across the portal change: the 2016-2017 webee list or the 2021- phone-book table."""
    return technion_ece_phonebook(h) if 'archive-phonebook-item-link' in h else technion_ee_people(h)


FORMATS['technion_ee_people'] = (technion_ee_people, re.compile(r'(?!)'))
FORMATS['technion_ece_phonebook'] = (technion_ece_phonebook, re.compile(r'(?!)'))
FORMATS['technion_ece_any'] = (technion_ece_any, re.compile(r'(?!)'))


# Current official rosters of the D-0099 onboarding cohort (December 2026).
def tau_phonebook(h):
    """TAU Drupal phonebook: preserve printed honorifics as titles, omit contact cells."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for table in soup.select('table.tau-person-results-table'):
        for row in table.select('tbody tr'):
            cell = row.find('td')
            link = cell.find('a', href=True) if cell else None
            if link is None:
                continue
            printed = ' '.join(link.get_text(' ', strip=True).split())
            match = re.match(r'^(Prof\.|Dr\.)\s+(.+)$', printed)
            if not match:
                continue
            heading = table.find_previous(['h2', 'h3', 'h4'])
            group = ' '.join(heading.get_text(' ', strip=True).split()) if heading else ''
            category = [group] if re.search(r'emerit|retired', group, re.I) else []
            cells = row.find_all('td', recursive=False)
            status = ' '.join(cells[1].get_text(' ', strip=True).split()) if len(cells) > 1 else ''
            if re.search(r'\b(?:emerit\w*|retired|adjunct|visiting)\b', status, re.I):
                category = list(dict.fromkeys(category + [status]))
            name = re.sub(r'\[[^]]*\]', '', match[2]).strip()
            if name.endswith(' Retired'):
                name = name[:-8].strip()
                category = list(dict.fromkeys(category + ['Retired']))
            out.append(dict(name_listed=name, quote_name=printed, titles=[match[1]] + category, profile=link['href'],
                            homepage=None, division=group or None, quote_parts=[printed] + category))
    return out


FORMATS['tau_phonebook'] = (tau_phonebook, re.compile(r'class="tau-person-results-table'))


def tau_researcher_tiles(h):
    """TAU mathematics' named faculty tiles; no ranks inferred beyond printed honorifics."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tile in soup.select('.tau-overlay-image-desc'):
        for br in tile.find_all('br'):
            br.replace_with('\n')
        lines = [' '.join(line.split()) for line in tile.get_text(' ').splitlines() if line.strip()]
        if not lines:
            continue
        printed = ' '.join(lines)
        match = re.match(r'^(Prof\.|Dr\.)\s+(.+)$', lines[0])
        if not match:
            continue
        name = match[2]
        labels = lines[1:]
        if name.endswith(' Late'):
            name = name[:-5].strip()
            labels = ['Late'] + labels
        link = tile.find_parent('a', href=True)
        out.append(dict(name_listed=name, titles=[match[1]] + labels, profile=link['href'] if link else None,
                        homepage=None, division=None, quote_parts=[printed]))
    return out


FORMATS['tau_researcher_tiles'] = (tau_researcher_tiles, re.compile(r'class="tau-overlay-image-desc"'))


def stonybrook_department_cards(h):
    """Stony Brook's department directory cards (CS and AMS); explicit title only."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('article.dept-faculty-directory__card'):
        head = card.select_one('.dept-faculty-directory__name')
        titles = [' '.join(x.get_text(' ', strip=True).split()) for x in card.select('.dept-faculty-directory__title')]
        if head is None:
            continue
        name = ' '.join(head.get_text(' ', strip=True).split())
        panel = card.find_parent('section', class_='dept-faculty-directory__panel')
        heading = panel.select_one('.dept-faculty-directory__group-title') if panel else None
        group = ' '.join(heading.get_text(' ', strip=True).split()) if heading else ''
        if not titles and re.search(r'faculty', group, re.I):
            titles = [group]
        if not titles:
            continue
        link = card.select_one('a.dept-faculty-directory__profile-link[href]')
        out.append(dict(name_listed=name, titles=titles, profile=link['href'] if link else None,
                        homepage=None, division=group or None, quote_parts=[name] + titles))
    return out


FORMATS['stonybrook_department_cards'] = (stonybrook_department_cards, re.compile(r'dept-faculty-directory__card'))


def northwestern_mccormick_faculty(h):
    """McCormick department faculty lists: name heading and position paragraphs, no contact paragraph."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.faculty-info'):
        head = card.find('h3')
        if head is None:
            continue
        name = ' '.join(head.get_text(' ', strip=True).split())
        titles = [' '.join(x.get_text(' ', strip=True).split()) for x in card.find_all('p', recursive=False)
                  if not x.select_one('a[href^="mailto:"]') and re.search(r'professor|lecturer|instructor|chair|dean|faculty', x.get_text(), re.I)]
        if not titles:
            continue
        source_titles = titles
        titles = []
        for title in source_titles:
            split = re.split(r'\s+and\s+\(by courtesy\)\s+', title, maxsplit=1, flags=re.I)
            if len(split) == 2 and (rank := re.search(r'(?:Assistant |Associate )?Professor', split[0], re.I)):
                titles.extend([split[0], '(by courtesy) ' + split[1]])
            else:
                titles.append(title)
        link = head.find('a', href=True)
        entry = dict(name_listed=name, titles=titles, profile=link['href'] if link else None,
                     homepage=None, division=None, quote_parts=[name] + source_titles)
        # A directory can announce next year's hire. Keep the date from this
        # person's own title so listing_rank can compare it with the capture year.
        for title in source_titles:
            note = re.search(r'\((beginning on [A-Za-z]+ \d{1,2},? 20\d{2})\)', title, re.I)
            if note:
                entry['appointment_note'] = note.group(1)
                break
        out.append(entry)
    return out


FORMATS['northwestern_mccormick_faculty'] = (northwestern_mccormick_faculty, re.compile(r'class="faculty-info"'))


def northwestern_people_articles(h):
    """Northwestern Statistics' article.people cards, excluding office and contact details."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('article.people'):
        head, title = card.select_one('h3'), card.select_one('p.title')
        if head is None or title is None:
            continue
        name, role = (' '.join(x.get_text(' ', strip=True).split()) for x in (head, title))
        link = head.find('a', href=True)
        if name and role:
            out.append(dict(name_listed=name, titles=[role], profile=link['href'] if link else None,
                            homepage=None, division=None, quote_parts=[name, role]))
    return out


FORMATS['northwestern_people_articles'] = (northwestern_people_articles, re.compile(r'<article class="people"'))


def rutgers_joomla_faculty(h):
    """Rutgers CS/Statistics' Joomla newsinfo cards: textual role fields, not URL/contact fields."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.newsinfo'):
        head = card.select_one('h2.newstitle')
        if head is None:
            continue
        name = ' '.join(head.get_text(' ', strip=True).split())
        titles = [' '.join(x.get_text(' ', strip=True).split()) for x in card.select('span.detail_jfield_76 .detail_data, span.detail_jfield_2 .detail_data')
                  if re.search(r'professor|lecturer|instructor|faculty|emerit|research', x.get_text(), re.I)]
        if not titles:
            continue
        link = head.find('a', href=True)
        out.append(dict(name_listed=name, titles=titles, profile=link['href'] if link else None,
                        homepage=None, division=None, quote_parts=[name] + titles))
    return out


FORMATS['rutgers_joomla_faculty'] = (rutgers_joomla_faculty, re.compile(r'class="newsinfo"'))


def rutgers_engineering_faculty(h):
    """Rutgers engineering profiles: explicit header names and position metadata."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for header in soup.select('header.title-location'):
        head = header.find('h3')
        card = header.parent
        title = card.select_one('.meta p.title')
        if head is None or title is None:
            continue
        name, role = (' '.join(x.get_text(' ', strip=True).split()) for x in (head, title))
        if not re.search(r'professor|lecturer|instructor|faculty|emerit|research', role, re.I):
            continue
        out.append(dict(name_listed=name, titles=[role], homepage=None, division=None, quote_parts=[name, role]))
    return out


FORMATS['rutgers_engineering_faculty'] = (rutgers_engineering_faculty, re.compile(r'class="title-location"'))


def uva_datascience_teasers(h):
    """UVA Data Science's server-rendered people cards: faculty labels only."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.teaser-text'):
        label = card.select_one('.teaser-label')
        head, title = card.select_one('h3.teaser-title'), card.select_one('.field--title')
        if label is None or label.get_text(' ', strip=True) != 'Faculty' or head is None or title is None:
            continue
        name, role = (' '.join(x.get_text(' ', strip=True).split()) for x in (head, title))
        link = head.find('a', href=True)
        out.append(dict(name_listed=name, titles=[role], profile=link['href'] if link else None,
                        homepage=None, division=None, quote_parts=[name, role]))
    return out


FORMATS['uva_datascience_teasers'] = (uva_datascience_teasers, re.compile(r'class="teaser-text"'))



def umass_cics_directory_cards(h):
    """CICS Drupal directory: keep explicit faculty roles, exclude staff/postdocs/advisory board."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.person--card-long'):
        head, position = card.select_one('.person__title'), card.select_one('.person__role')
        if head is None or position is None:
            continue
        name = ' '.join(head.get_text(' ', strip=True).split())
        titles = [' '.join(t.split()) for t in position.stripped_strings]
        if not any(re.search(r'professor|lecturer|instructor|teaching faculty|research faculty', t, re.I) for t in titles):
            continue
        if any(re.search(r'Advisory Board Member', t, re.I) for t in titles):
            continue
        link = card.select_one('a.person__image[href]')
        out.append(dict(name_listed=name, titles=titles, profile=link['href'] if link else None,
                        homepage=None, division=None, quote_parts=[name] + titles))
    return out


FORMATS['umass_cics_directory_cards'] = (umass_cics_directory_cards, re.compile(r'class="person--card-long"'))


def ucr_profile_embed_cards(h):
    """UCR Profiles' rendered embedded directory: header name and job titles, no contact icons."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('app-profile-card'):
        head = card.select_one('.header-details h5')
        titles = [' '.join(x.get_text(' ', strip=True).split()) for x in card.select('.header-details > ul > li') if x.get_text(strip=True)]
        if head is None or not titles:
            continue
        name = ' '.join(head.get_text(' ', strip=True).split())
        if not any(re.search(r'professor|lecturer|instructor|faculty|emerit', title, re.I) for title in titles):
            continue
        appointments = [t for t in titles if not re.search(r'visiting.+(?:19|20)\d{2}\s*[-–]\s*(?:19|20)\d{2}', t, re.I)]
        out.append(dict(name_listed=name, titles=appointments, homepage=None, division=None, quote_parts=[name] + titles))
    return out


FORMATS['ucr_profile_embed_cards'] = (ucr_profile_embed_cards, re.compile(r'<app-profile-card'))


def uva_engineering_people(h):
    """UVA Engineering department directory: each people_list_item prints its own name, profile and title spans.
    Keep the printed faculty categories (including courtesy and emeritus); biography and recruiting text do not supply ranks.
    Completeness and continuation pages are reviewed separately against each retained original.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.people_list div.people_list_item'):
        link = card.select_one('h2.people_list_item_name a[href]')
        if link is None:
            continue
        label = link.select_one('.contact_block_name_link_label') or link
        name = ' '.join(label.get_text(' ', strip=True).replace('\ufeff', '').split())
        if not name:
            continue
        titles = [' '.join(t.get_text(' ', strip=True).split()) for t in card.select('.people_list_item_title_group > .people_list_item_title')]
        titles = [t for t in titles if t]
        out.append(dict(name_listed=name, quote_name=name, titles=titles, profile=link['href'], homepage=None, division=None,
                        quote_parts=[name, *titles]))
    return out


FORMATS['uva_engineering_people'] = (uva_engineering_people, re.compile(r'people_list_item_name'))


def uva_cs_legacy_faculty(h):
    """UVA CS 2016-17 faculty cards; award footnotes are not part of names or ranks."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.select('td > h3'):
        cell = head.parent
        section = head.find_previous('h2')
        group = ' '.join(section.get_text(' ', strip=True).split()) if section else ''
        if 'Research Professionals' in group:
            continue
        clean = BeautifulSoup(str(head), 'html.parser')
        for foot in clean.select('sup,sub'):
            foot.decompose()
        name = ' '.join(clean.get_text(' ', strip=True).split())
        note = re.search(r'\{([^}]+)\}', name)
        if note:
            # A listing that still announces an appointment is not evidence that it began.
            # Keep the announcement in the capture; later appointment review can recover it.
            continue
        para = head.find_next_sibling('p')
        role = para.find('i') if para else None
        if role is None:
            continue
        title = ' '.join(role.get_text(' ', strip=True).split())
        if not re.search(r'professor|lecturer|instructor', title, re.I):
            continue
        titles = [title]
        links = [a for a in cell.select('a[href]') if not a['href'].startswith(('mailto:', '#'))]
        row = dict(name_listed=name, titles=titles, profile=links[0]['href'] if links else None,
                   homepage=None, division=group or None, quote_parts=[name] + titles)
        out.append(row)
    return out


FORMATS['uva_cs_legacy_faculty'] = (uva_cs_legacy_faculty, re.compile(r'Faculty &amp; Lecturers'))


def uva_ece_legacy_faculty(h):
    """UVA ECE's 2016-17 three-column faculty table; contact and research columns are omitted."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    courtesy = 'Courtesy appointment in Electrical and Computer Engineering'
    for tr in soup.select('table[cellpadding="6"] tr'):
        cells = tr.find_all('td', recursive=False)
        if len(cells) < 3:
            continue
        cell = cells[0]
        head = cell.find('b')
        if head is None:
            continue
        printed = ' '.join(head.get_text(' ', strip=True).split())
        name = printed.rstrip('*').strip()
        texts = list(cell.stripped_strings)
        titles = [' '.join(t.split()) for t in texts if re.search(r'professor|lecturer|instructor', t, re.I)]
        if not name or not titles:
            continue
        if '*' in printed and courtesy in soup.get_text(' ', strip=True):
            titles.append(courtesy)
        link = head.find('a', href=True)
        out.append(dict(name_listed=name, titles=titles, profile=link['href'] if link else None,
                        homepage=None, division=None, quote_parts=[name] + titles))
    return out


FORMATS['uva_ece_legacy_faculty'] = (uva_ece_legacy_faculty, re.compile(r'ECE Engineering, U\.Va\.'))


def uva_sys_legacy_faculty(h):
    """UVA Systems' 2016-17 person cells, stopping before office/phone/email fields."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for cell in soup.select('td'):
        link = cell.find('a', href=True, recursive=False)
        if link is None or link.find('img') is not None or link['href'].startswith(('mailto:', '#')):
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        pieces = []
        for text in cell.stripped_strings:
            if re.match(r'Office:|Phone:|Email:', text):
                break
            pieces.append(' '.join(text.split()))
        titles = [t for t in pieces if t != name and re.search(r'professor|lecturer|instructor', t, re.I)]
        if not name or not titles:
            continue
        heading = cell.find_previous(['h2', 'h3'])
        group = ' '.join(heading.get_text(' ', strip=True).split()) if heading else ''
        if 'Courtesy Appointments' in group:
            titles.append(group)
        out.append(dict(name_listed=name, titles=titles, profile=link['href'], homepage=None,
                        division=group or None, quote_parts=[name] + titles))
    return out


FORMATS['uva_sys_legacy_faculty'] = (uva_sys_legacy_faculty, re.compile(r'Department of Systems &amp; Information Engineering'))


def utah_cs_table(h):
    """Utah School of Computing 2016-2019 (www.cs.utah.edu/people/faculty/): table#people, one row per person, name in <h8> (a link), the title as the text after it; office/phone/e-mail rows are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.select('h8'):
        cell = head.find_parent('td')
        name = ' '.join(head.get_text(' ', strip=True).split())
        if cell is None or not name:
            continue
        titles = [' '.join(t.split()) for t in cell.stripped_strings][1:2]
        link = head.find('a', href=True)
        out.append(dict(name_listed=name, titles=titles, profile=None, homepage=link['href'] if link else None,
                        division=None, quote_parts=[name] + titles))
    return out


FORMATS['utah_cs_table'] = (utah_cs_table, re.compile(r'<h8>'))


def utah_cs_cards(h):
    """Utah Kahlert School of Computing, WordPress isotope grid (www.cs.utah.edu/people/faculty/): div.tmb cards, name in h2, title in h4.t-entry-meta.
    Adjunct cards carry the name only (no title line); contact and research-interest paragraphs are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.tmb'):
        entry = card.select_one('div.t-entry')
        if entry is None:
            continue
        head = entry.find(['h2', 'h3'])
        name = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
        if not name:
            continue
        meta = entry.select_one('h4.t-entry-meta') or entry.find('h4')
        titles = [' '.join(meta.get_text(' ', strip=True).split())] if meta and meta.get_text(strip=True) else []
        site = next((a for a in entry.find_all('a', href=True) if a.get_text(strip=True) == 'Website'), None)
        out.append(dict(name_listed=name, titles=titles, profile=None, homepage=site['href'] if site else None,
                        division=None, quote_parts=[name] + titles))
    return out


FORMATS['utah_cs_cards'] = (utah_cs_cards, re.compile(r'class="t-entry-meta"|class="tmb '))


def utah_cs_table2(h):
    """Utah School of Computing 2020-2023 (same URL, rebuilt table): table#info per person, the name link and the title in two separate colspan rows; Office/Phone/Email rows are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for info in soup.select('table#info'):
        pieces = []
        for text in info.stripped_strings:
            if re.match(r'(?:Office|Phone|Email):?$', text):
                break
            pieces.append(' '.join(text.split()))
        if not pieces:
            continue
        name = pieces[0]
        titles = [t for t in pieces[1:2] if not re.match(r'Google Scholar|Website|CV', t)]
        link = info.find('a', href=True)
        out.append(dict(name_listed=name, titles=titles, profile=None, homepage=link['href'] if link else None,
                        division=None, quote_parts=[name] + titles))
    return out


FORMATS['utah_cs_table2'] = (utah_cs_table2, re.compile(r'<table id="info"'))


def utah_cs_any(h):
    if '<h8>' in h:
        return utah_cs_table(h)
    return utah_cs_table2(h) if 'id="info"' in h else utah_cs_cards(h)


FORMATS['utah_cs_any'] = (utah_cs_any, re.compile(r'(?!)'))


PSU_KEEP = re.compile(r'professor|lecturer|instructor|department head(?! administrative)|dean|director of the school', re.I)


def psu_eecs_directory_2016(h):
    """Penn State School of EECS directory 2016-17 (www.eecs.psu.edu/departments/faculty-staff-list.aspx, ASP.NET): div#individual_text, name in
    <h3><a>, p.title, then the unit lines (CSE / EE) kept as `division`; office, e-mail, phone and interests are dropped. The whole alphabet is on one page."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for cell in soup.select('div#individual_text'):
        a = cell.select_one('h3 a')
        title = cell.select_one('p.title')
        if a is None or title is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        t = ' '.join(title.get_text(' ', strip=True).split())
        if not name or not PSU_KEEP.search(t):
            continue
        units = []
        for p in cell.find_all('p', recursive=False):
            s = ' '.join(p.get_text(' ', strip=True).split())
            if p.get('class') or not s or re.match(r'(Office|Email|Phone):', s) or s.startswith('School of'):
                continue
            if s in ('Computer Science and Engineering', 'Electrical Engineering'):
                units.append(s)
        out.append(dict(name_listed=name, titles=[t], profile=a.get('href'), homepage=None,
                        division='; '.join(units) or None, quote_parts=[name, t]))
    return out


FORMATS['psu_eecs_directory_2016'] = (psu_eecs_directory_2016, re.compile(r'id="individual_text"'))


def psu_eecs_directory_cards(h):
    """Penn State School of EECS directory 2018-2026: div.results-individual-revised, p.name link, p.title; address, phone and e-mail are dropped.
    One page lists every faculty and staff member; only rows whose own title names a professorial, teaching or head role are kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.results-individual-revised'):
        a = card.select_one('p.name a')
        title = card.select_one('p.title')
        if a is None or title is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        t = ' '.join(title.get_text(' ', strip=True).split())
        if not name or not PSU_KEEP.search(t):
            continue
        out.append(dict(name_listed=name, titles=[t], profile=a.get('href'), homepage=None,
                        division=None, quote_parts=[name, t]))
    return out


FORMATS['psu_eecs_directory_cards'] = (psu_eecs_directory_cards, re.compile(r'results-individual-revised'))


def psu_eecs_directory_any(h):
    """Dispatch between the 2016-17 and 2018- templates of the same directory page."""
    return psu_eecs_directory_2016(h) if 'id="individual_text"' in h else psu_eecs_directory_cards(h)


FORMATS['psu_eecs_directory_any'] = (psu_eecs_directory_any, re.compile(r'id="individual_text"|results-individual-revised'))


def fudan_cs_wp_pinyin(h):
    """Fudan School of Computer Science WordPress site 2016-2020 (www.cs.fudan.edu.cn/?cat=132 在职教师, `按拼音` view): `dl.ui-tch-dl` holds one `dt` per
    pinyin initial and a `dd` of `<a>` links, one per teacher (names only, no rank printed). A teacher without a page links `javascript:...`: the name is kept,
    the profile is not."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for dl in soup.select('dl.ui-tch-dl'):
        for a in dl.select('dd a'):
            name = re.sub(r'[\s　]+', '', a.get_text())
            href = a.get('href') or ''
            if name:
                out.append(dict(name_listed=name, quote_name=name, titles=[], profile=None if href.startswith('javascript') else href,
                                homepage=None, division=None))
    return out


FORMATS['fudan_cs_wp_pinyin'] = (fudan_cs_wp_pinyin, re.compile(r'class="ui-tch-dl"'))


def fudan_cs_webplus_pinyin(h):
    """Fudan School of Computer Science Webplus site 2021-2025 (cs.fudan.edu.cn/24826/list.htm 在职教师 按拼音): `li.wp_sublist` per pinyin initial, one
    `div.news_title a[title]` per teacher (names only). A teacher without a page links `javascript:...`: name kept, no profile."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for sub in soup.select('li.wp_sublist'):
        for a in sub.select('div.news_title a'):
            name = re.sub(r'[\s　]+', '', a.get('title') or a.get_text())
            href = a.get('href') or ''
            if name:
                out.append(dict(name_listed=name, quote_name=name, titles=[], profile=None if href.startswith('javascript') else href,
                                homepage=None, division=None))
    return out


FORMATS['fudan_cs_webplus_pinyin'] = (fudan_cs_webplus_pinyin, re.compile(r'class="tit">拼音排序</div>'))


def fudan_cs_wp_roster_table(h):
    """Fudan School of Computer Science WordPress site 2016-2019 (www.cs.fudan.edu.cn/?page_id=351 在职教职工名录): one table row per person, cells
    `姓名/Name` (the Chinese name, linked to the profile when one exists, then '/Pinyin name'), `职称/Title` ('讲师/Lecturer') and an advisor-type cell, which is
    not a rank and is dropped. Headers and anchor-only rows are skipped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    tables = [t for t in soup.find_all('table') if '姓名/Name' in t.get_text()[:80]]
    for tr in (tr for t in tables for tr in t.find_all('tr')):
        cells = tr.find_all('td')
        if len(cells) < 2:
            continue
        first = ' '.join(cells[0].get_text('').split())
        title = ' '.join(cells[1].get_text(' ', strip=True).split())
        if not first or first.startswith('姓名') or not title:
            continue
        name = re.sub(r'[\s　]+', '', first.split('/')[0])
        link = cells[0].find('a', href=True)
        profile = link['href'].strip() if link and link['href'].strip().startswith('http') else None
        if name:
            out.append(dict(name_listed=name, quote_name=first, titles=[title], profile=profile, homepage=None, division=None,
                            quote_parts=[first, title]))
    return out


FORMATS['fudan_cs_wp_roster_table'] = (fudan_cs_wp_roster_table, re.compile(r'姓名/Name</td>'))


def fudan_cs_any(h):
    """Dispatch for the Fudan CS slot: 2016-2019 roster table (page_id=351), 2016-2020 pinyin list (?cat=132), 2021-2025 Webplus pinyin list (24826).
    A page that is none of them (the 2025 JavaScript shells zzjs_39692 and 50021, a redirected homepage) returns []."""
    if '姓名/Name</td>' in h:
        return fudan_cs_wp_roster_table(h)
    if 'class="ui-tch-dl"' in h:
        return fudan_cs_wp_pinyin(h)
    return fudan_cs_webplus_pinyin(h)


FORMATS['fudan_cs_any'] = (fudan_cs_any, re.compile(r'class="ui-tch-dl"|姓名/Name</td>|class="tit">拼音排序</div>'))


def fudan_cs_rendered_ranked(h):
    """Fudan CS 师资队伍存档 > 在职教师 page (cs.fudan.edu.cn/zzjs_39692/list.htm, JavaScript-rendered DOM, 2025-26): `div.letter` blocks, the pinyin ones headed by a
    capital letter, the rank ones (`post1`...) headed by the rank in `.let_Tt` (教授, 研究员, 副教授, 讲师 ...); each teacher is `span.news_title a[title]`. A person under a
    rank block takes that rank as the title (the page's own word); a person only in a pinyin block is kept with no title. Hidden empty rank blocks add nothing."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    blocks = [(b, ' '.join((b.select_one('.let_Tt') or b).get_text(' ', strip=True).split()) if b.select_one('.let_Tt') else '') for b in soup.select('div.letter')]
    for ranked in (True, False):
        for block, head in blocks:
            is_rank = bool(head) and not re.fullmatch(r'[A-Z]', head)
            if is_rank != ranked:
                continue
            for a in block.select('span.news_title a'):
                name = re.sub(r'[\s　]+', '', a.get('title') or a.get_text())
                href = a.get('href') or ''
                profile = None if href.startswith('javascript') else href
                source_key = (name, profile)
                if not name or source_key in seen:
                    continue
                seen.add(source_key)
                entry = dict(name_listed=name, quote_name=name, titles=[head] if is_rank else [], profile=profile,
                             homepage=None, division=None)
                if is_rank:
                    entry['quote_parts'] = [name, head]
                out.append(entry)
    return out


FORMATS['fudan_cs_rendered_ranked'] = (fudan_cs_rendered_ranked, re.compile(r'class="let_Tt"'))


# ---- George Mason University (gmu) Computer Science ----
_GMU_SECTION_KEEP = re.compile(r'^(?:faculty|adjunct faculty|affiliated faculty|emeritus faculty)$', re.I)


def _gmu_titles(rank, section):
    """The page's own rank line, plus the section heading when the page files the person outside plain 'Faculty'."""
    titles = [rank] if rank else []
    if section and not re.fullmatch(r'faculty', section, re.I) and section.lower() not in rank.lower():
        titles.append(section)
    return titles


def gmu_cs_legacy_faculty(h):
    """GMU CS 2016 (cs.gmu.edu/faculty/): table.faculty rows, name in b.factitle, the rank in the first <p> after it; <h1> headings
    ('Affiliated Faculty', 'Emeritus Faculty') start sections, the first section has no heading. Office, phone, e-mail, bio dropped."""
    out = []
    section = 'Faculty'
    for m in re.finditer(r'<h1>(.*?)</h1>|<b class="factitle">(.*?)</b>\s*<p>([^<\n]*)', h, re.S | re.I):
        if m.group(1) is not None:
            section = clean(m.group(1)) or section
            continue
        name, rank = clean(m.group(2)), clean(m.group(3))
        if name and rank and re.search(r'professor|lecturer|instructor|faculty', rank, re.I):
            out.append(dict(name_listed=name, titles=_gmu_titles(rank, section), homepage=None, division=section, profile=None))
    return out


FORMATS['gmu_cs_legacy_faculty'] = (gmu_cs_legacy_faculty, re.compile(r'class="factitle"'))


def gmu_cs_directory(h):
    """GMU CS 2016-2025 (cs.gmu.edu/directory/): div.person under h3 section headings; name = div.name link (the /directory/detail/ profile),
    rank = div.jobtitle. One page lists Faculty, Adjunct, Affiliated and Emeritus Faculty (kept, the heading is the division) plus Postdoctoral
    Scholars and Staff (dropped). The contact block is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for div in soup.select('div.person'):
        head = div.find_previous('h3')
        section = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
        if not _GMU_SECTION_KEEP.match(section):
            continue
        link = div.select_one('div.name a[href]')
        title = div.select_one('div.jobtitle')
        if link is None or title is None:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = ' '.join(title.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=_gmu_titles(rank, section), homepage=None, division=section, profile=link['href']))
    return out


FORMATS['gmu_cs_directory'] = (gmu_cs_directory, re.compile(r'class="directory"[^>]*>(?:(?!</html>).)*class="jobtitle"', re.S))


def gmu_cs_profiles(h):
    """GMU CS 2026- (cs.gmu.edu/people/faculty, .../affiliate-faculty): Drupal view, li.profile-item, name = div.view-profile-title link,
    rank = div.view-profile-positions. Paged ten per page (?page=N, page 0 = the base URL)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('li.profile-item'):
        link = li.select_one('.view-profile-title a[href]')
        pos = li.select_one('.view-profile-positions')
        if link is None or pos is None:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        rank = ' '.join(pos.get_text(' ', strip=True).split())
        if name and rank:
            out.append(dict(name_listed=name, titles=[rank], homepage=None, division=None, profile=link['href']))
    return out


FORMATS['gmu_cs_profiles'] = (gmu_cs_profiles, re.compile(r'class="profile-item"'))


def gmu_cs_adjunct_blocks(h):
    """GMU CS 2026 adjunct page (people/faculty/adjunct-faculty): one text block per person, <p><strong>Name</strong><br>Rank, Department<br>Email..;
    the e-mail and research-interest lines are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for p in soup.select('div.field--name-body p'):
        strong = p.find('strong', recursive=False)
        if strong is None or p.find('br') is None:
            continue
        name = ' '.join(strong.get_text(' ', strip=True).split())
        lines = []
        for node in strong.next_siblings:
            if getattr(node, 'name', None) == 'br':
                continue
            text = ' '.join((node.get_text(' ', strip=True) if hasattr(node, 'get_text') else str(node)).split())
            if re.match(r'(?:Email|E-mail|Research Interests?)\b', text, re.I):
                break
            if text:
                lines.append(text)
            if lines:
                break
        if name and lines and re.search(r'professor|lecturer|instructor|faculty', lines[0], re.I):
            out.append(dict(name_listed=name, titles=lines[:1], homepage=None, division='Adjunct Faculty', profile=None))
    return out


FORMATS['gmu_cs_adjunct_blocks'] = (gmu_cs_adjunct_blocks, re.compile(r'Meet Our Adjunct Faculty'))


def gmu_cs_emeriti_list(h):
    """GMU CS 2026 emeriti page (people/faculty/emeriti-faculty): <li>[<a>Name</a>], Rank Emeritus; the name ends at the first comma outside the link."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('div.field--name-body li'):
        text = ' '.join(li.get_text(' ', strip=True).split())
        m = re.match(r'^(.+?)\s*,\s+(.*Emerit(?:us|a).*)$', text)
        if not m:
            continue
        link = li.find('a', href=True)
        name = m.group(1).strip(' ,')
        out.append(dict(name_listed=name, titles=[m.group(2).strip()], homepage=link['href'] if link else None, division='Emeritus Faculty', profile=None))
    return out


FORMATS['gmu_cs_emeriti_list'] = (gmu_cs_emeriti_list, re.compile(r'Professor emeriti</em> is a special status'))


def gmu_cs_any(h):
    """Dispatch for every GMU CS slot: legacy table (2016), /directory/ (2016-2025), 2026 profile list, adjunct blocks, emeriti list."""
    for detector, fn in ((r'class="factitle"', gmu_cs_legacy_faculty), (r'class="jobtitle"', gmu_cs_directory),
                         (r'class="profile-item"', gmu_cs_profiles), (r'Meet Our Adjunct Faculty', gmu_cs_adjunct_blocks),
                         (r'Professor emeriti</em> is a special status', gmu_cs_emeriti_list)):
        if re.search(detector, h):
            return fn(h)
    return []


FORMATS['gmu_cs_any'] = (gmu_cs_any, re.compile(r'class="factitle"|class="jobtitle"|class="profile-item"|Meet Our Adjunct Faculty|Professor emeriti</em> is a special status'))


def tamu_cse_profile_feed(h):
    """Texas A&M Engineering's college-wide profile feed (/profile-data.json, 2019-2026): the CSE directory page is an empty shell that scripts fill from this JSON.
    CSE entries carry the tag `cse` (or `csce` in a tag set); the group is the entry's own tag (Faculty, Emeritus Faculty, Affiliated Faculty), Staff is dropped.
    Contact fields (office, phone, e-mail) are never read."""
    import html as _html
    import json as _json
    try:
        data = _json.loads(h)
    except ValueError:
        return []
    out, seen = [], set()
    for e in data if isinstance(data, list) else []:
        tags = set(e.get('tag') or [])
        for ts in e.get('tagSets') or []:
            tags.update(ts)
        if not tags & {'cse', 'csce'} or '_archive' in tags:
            continue
        group = next((g for g in ('Faculty', 'Emeritus Faculty', 'Affiliated Faculty') if g in tags), None)
        raw_name = ' '.join((e.get('name') or '').split())
        name = ' '.join(_html.unescape(raw_name).split())
        if not group or not name:
            continue
        # The page text keeps the feed's HTML entities (&quot;, &#263;, &Uuml;): titles stay as printed, the name is also given decoded, and the quote runs over the printed forms.
        titles = [' '.join(t.split()) for t in e.get('titles') or [] if t and t.strip()]
        link = e.get('link') or None
        if (name, link) in seen:
            continue
        seen.add((name, link))
        out.append(dict(name_listed=name, quote_name=raw_name, titles=titles, profile=link, homepage=None, division=group, quote_parts=[raw_name] + titles))
    return out


FORMATS['tamu_cse_profile_feed'] = (tamu_cse_profile_feed, re.compile(r'"sortname"\s*:\s*"'))


def tamu_cse_people_records(h):
    """Texas A&M Engineering's old CSE faculty page (engineering.tamu.edu/cse/people/faculty, 2016-2018): one `div.record` per person, name in h4 a, title in h5.
    Office, phone and e-mail spans are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for rec in soup.select('div.record'):
        a = rec.select_one('h4 a')
        if a is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        titles = [' '.join(t.get_text(' ', strip=True).split()) for t in rec.select('h5')]
        titles = [t for t in titles if t]
        if not name or not titles:
            continue
        out.append(dict(name_listed=name, titles=titles, profile=a.get('href'), homepage=None, division='Faculty', quote_parts=[name] + titles))
    return out


FORMATS['tamu_cse_people_records'] = (tamu_cse_people_records, re.compile(r"class=['\"]record\b[^>]*>\s*<hr\s*/?>"))


def tamu_cse_any(h):
    """Dispatch for the one CSE slot: the 2016-2018 records page or the 2019-2026 profile feed."""
    return tamu_cse_profile_feed(h) if h.lstrip().startswith(('[', '{')) else tamu_cse_people_records(h)


FORMATS['tamu_cse_any'] = (tamu_cse_any, re.compile(r'"sortname"\s*:\s*"|class=[\'"]record\b[^>]*>\s*<hr\s*/?>'))


def imperial_computing_people_list(h):
    """Imperial Department of Computing academic-staff list, every era 2017-2026 (www.imperial.ac.uk/computing/people/academic-staff/, Terminalfour):
    one page of `ul.people.list > li`, each with `span.person-name` (printed with its honorific, which is not part of the name), `span.job-title`
    and the name link (a personal page). The e-mail, telephone, room and research-interest blocks are dropped. The list is not paged."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul.people.list > li'):
        nm = li.select_one('span.person-name')
        jt = li.select_one('span.job-title')
        if nm is None or jt is None:
            continue
        printed = ' '.join(nm.get_text(' ', strip=True).split())
        title = ' '.join(jt.get_text(' ', strip=True).split())
        name = re.sub(r'^(?:(?:Professor|Prof|Dr|Mr|Mrs|Ms|Miss|Sir|Dame)\b\.?\s+)+', '', printed)
        if not name or not title:
            continue
        a = nm.find_parent('a', href=True)
        out.append(dict(name_listed=name, titles=[title], profile=None, homepage=a['href'] if a else None,
                        division=None, quote_parts=[printed, title]))
    return out


FORMATS['imperial_computing_people_list'] = (imperial_computing_people_list, re.compile(r'<ul class="people list'))


def imperial_computing_photos_tabs(h):
    """Imperial Department of Computing 'Academic Staff' photo list, 2016 to Nov 2017 (www.imperial.ac.uk/computing/people/photos/academic/, Terminalfour):
    tabbed panels (`div.panel-group div.item`), each headed by the rank the page prints (Professors, Readers, Senior Lecturers, Lecturers, Fellows,
    Emeritus Professors) over a table whose rows are Image | Name (`strong`, honorific kept in the printed form only) | Contact details | Role.
    The tab heading is the title (the page's own words); contact details are never read; the Role text is a post, not a rank, and is not kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for item in soup.select('div.panel-group div.item'):
        head = item.select_one('.item-header')
        title = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
        if not title:
            continue
        for tr in item.select('tbody tr'):
            cells = tr.find_all('td', recursive=False)
            strong = cells[1].find('strong') if len(cells) > 1 else None
            if strong is None:
                continue
            printed = ' '.join(strong.get_text(' ', strip=True).split())
            name = re.sub(r'^(?:(?:Professor|Prof|Dr|Mr|Mrs|Ms|Miss|Sir|Dame)\b\.?\s+)+', '', printed)
            if not name:
                continue
            a = strong.find_parent('a', href=True)
            out.append(dict(name_listed=name, titles=[title], profile=None, homepage=a['href'] if a else None,
                            division=None, quote_parts=[printed, title]))
    return out


FORMATS['imperial_computing_photos_tabs'] = (imperial_computing_photos_tabs, re.compile(r'<h2 class="sr-only">Academic Staff</h2>\s*<div class="panel-group"'))


def imperial_computing_any(h):
    """One format for the slot's two eras: the 2016-2017 tabbed photo list, else the 2017-2026 people list."""
    return imperial_computing_photos_tabs(h) or imperial_computing_people_list(h)


FORMATS['imperial_computing_any'] = (imperial_computing_any, re.compile(r'<h2 class="sr-only">(?:Academic Staff|All Academics)</h2>'))


_UCSB_PRONOUN = re.compile(r'^(?:he|she|they|ze|xe)\s*/', re.I)
_UCSB_PHONE = re.compile(r'^\(?\d{3}\)?[\s.-]*\d{3}[\s.-]*\d{4}$')


def _ucsb_text(el):
    return ' '.join(el.get_text(' ', strip=True).split())


def ucsb_cs_table(h):
    """UCSB Computer Science Drupal 7 site 2016-2021 (cs.ucsb.edu/people and /people/faculty): table rows, name = the td.views-field-title link (the
    /people/faculty/<surname> profile), title = the job-title cell (class `field-job-title` or `field-faculty-job-title`; empty on the 2019-12
    /people/faculty capture, whose rows are then dropped), personal website = the last cell's link. The heading before each table ('Faculty',
    'Affiliated Faculty', where the title cell holds the home department) is kept as `division`. Phone, e-mail and office cells are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table tr'):
        title_cell = tr.select_one('td[class*="job-title"]')
        name_cell = tr.select_one('td.views-field-title')
        own_profile = name_cell is not None
        if name_cell is None and title_cell is not None:
            name_cell = tr.find('td')   # Affiliated Faculty table: unclassed first cell, a link to the person's own site
        if name_cell is None or title_cell is None:
            continue
        link = name_cell.find('a', href=True)
        name = _ucsb_text(name_cell)
        title = _ucsb_text(title_cell)
        if not name or not title:
            continue
        head = tr.find_parent('table').find_previous(['h1', 'h2', 'h3', 'h4'])
        division = _ucsb_text(head) if head else 'Faculty'
        if division.lower().startswith('ucsb'):
            division = 'Faculty'
        site = tr.select_one('td[class*="website"] a[href]')
        homepage = site['href'] if site else (link['href'] if link and not own_profile else None)
        out.append(dict(name_listed=name, titles=[title], homepage=homepage, division=division,
                        profile=link['href'] if link and own_profile else None))
    return out


FORMATS['ucsb_cs_table'] = (ucsb_cs_table, re.compile(r'views-field-title"[^>]*>\s*<a href="/people/faculty/|views-table cols-5'))


def ucsb_cs_cards(h):
    """UCSB Computer Science Drupal 9/10 site 2021-2026 (cs.ucsb.edu/people/faculty): div.views-row cards, name in h2 (a profile link) or h3, the
    paragraphs after it: optional pronouns (dropped), rank, phone, office, e-mail link, website link. The view header ('Affiliated Faculty',
    'Faculty Emeriti'; none for the main block) is kept as `division`. Plain faculty keep the first paragraph as the title; Affiliated Faculty keep every
    paragraph before the e-mail (the rank and 'Department of ...'), minus the phone number. Phone, office, e-mail and website text never enter titles."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('div.views-row'):
        head = row.select_one('h2, h3')
        if head is None or not _ucsb_text(head):
            continue
        link = head.find('a', href=True)
        view = row.find_parent('div', class_='view-faculty')
        vh = view.select_one('div.view-header h2') if view else None
        division = _ucsb_text(vh) if vh else 'Faculty'
        paras = []
        for p in head.find_all_next('p'):
            if p.find('a') or p.find_parent('div', class_='views-row') is not row:
                break
            text = _ucsb_text(p)
            if text and not _UCSB_PRONOUN.match(text) and not _UCSB_PHONE.match(text):
                paras.append(text)
        if not paras:
            continue
        titles = paras if division == 'Affiliated Faculty' else paras[:1]
        web = row.find('a', href=lambda x: x and x.startswith('http') and 'mailto' not in x)
        out.append(dict(name_listed=_ucsb_text(head), titles=titles, homepage=web['href'] if web else None, division=division,
                        profile=link['href'] if link else None))
    return out


FORMATS['ucsb_cs_cards'] = (ucsb_cs_cards, re.compile(r'class="person-teaser[^"]*faculty-group-type|class="views-row"'))


def ucsb_cs_any(h):
    """Dispatch for the UCSB CS faculty slot: Drupal 7 table (2016-2021) or Drupal 9/10 cards (2021-2026)."""
    if re.search(r'views-field-title"[^>]*>\s*<a href="/people/faculty/|views-table cols-5', h):
        return ucsb_cs_table(h)
    return ucsb_cs_cards(h)


FORMATS['ucsb_cs_any'] = (ucsb_cs_any, re.compile(r'views-field-title"[^>]*>\s*<a href="/people/faculty/|views-table cols-5|class="person-teaser[^"]*faculty-group-type|class="views-row"'))


def duke_cs_table(h):
    """Duke CS legacy PHP site (cs.duke.edu/people/faculty): table rows, span.PeopleName link ('Agarwal, Pankaj K.'), span.ListTitle; the section
    heading (h3.PeopleCategory: Faculty, Adjunct and Visiting Faculty, Professors Emeriti) is kept as `division`. Phone, office and e-mail spans are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for nm in soup.select('span.PeopleName'):
        link = nm.find('a')
        name = ' '.join(nm.get_text(' ', strip=True).split())
        if not name:
            continue
        entry = nm.find_parent(class_='PeopleEntry') or nm.parent
        titles = [' '.join(t.get_text(' ', strip=True).split()) for t in entry.select('span.ListTitle')]
        head = nm.find_previous('h3', class_='PeopleCategory')
        out.append(dict(name_listed=name, titles=[t for t in titles if t], homepage=None,
                        division=' '.join(head.get_text(' ', strip=True).split()) if head else None,
                        profile=link.get('href') if link else None))
    return out


FORMATS['duke_cs_table'] = (duke_cs_table, re.compile(r'class="PeopleName"'))


def duke_cs_cards(h):
    """Duke CS Drupal 8 site 2019-2023-05 (cs.duke.edu/people/faculty): div.faculty.card, h5.card-title link ('Agarwal, Pankaj K.'), h6.card-subtitle;
    the section (h2.header: Primary and Secondary Faculty, Adjunct and Visiting Faculty, Professors Emeriti) is the `division`. The dl of phone/office/e-mail is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.faculty.card'):
        link = card.select_one('.card-title a')
        name = ' '.join((link or card.select_one('.card-title') or card).get_text(' ', strip=True).split())
        sub = card.select_one('.card-subtitle')
        head = card.find_previous('h2', class_='header')
        out.append(dict(name_listed=name, titles=[' '.join(sub.get_text(' ', strip=True).split())] if sub and sub.get_text(strip=True) else [],
                        homepage=None, division=' '.join(head.get_text(' ', strip=True).split()) if head else None,
                        profile=link.get('href') if link else None))
    return [r for r in out if r['name_listed']]


FORMATS['duke_cs_cards'] = (duke_cs_cards, re.compile(r'class="faculty card"'))


def duke_cs_views(h):
    """Duke CS Drupal views grid 2023-06- (cs.duke.edu/people/{appointed-faculty/{primary,secondary}-faculty,other-faculty/{adjunct-and-visiting-faculty,emeriti}}):
    li.grid article, div.h4 link name ('Pankaj K. Agarwal', profile on scholars.duke.edu), each non-empty div.h6 is a title line, the personal website
    link in views-field-field-websites. The page's h1 (Primary Faculty, ...) is the `division`. The e-mail field is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    h1 = soup.select_one('h1.title') or soup.find('h1')
    division = ' '.join(h1.get_text(' ', strip=True).split()) if h1 else None
    out = []
    for art in soup.select('li.grid article'):
        link = art.select_one('div.h4 a')
        name = ' '.join((link or art.select_one('div.h4') or art).get_text(' ', strip=True).split()) if (link or art.select_one('div.h4')) else ''
        if not name:
            continue
        titles = [' '.join(t.get_text(' ', strip=True).split()) for t in art.select('div.h6')]
        site = art.select_one('.views-field-field-websites a[href]')
        out.append(dict(name_listed=name, titles=[t for t in titles if t], homepage=site['href'] if site else None,
                        division=division, profile=link.get('href') if link else None))
    return out


FORMATS['duke_cs_views'] = (duke_cs_views, re.compile(r'view-id-members'))


def duke_cs_any(h):
    """Duke CS dispatch: one slot spans the legacy table, the Drupal card and the views-grid eras, so the page's own markup picks the reader."""
    if 'view-id-members' in h:
        return duke_cs_views(h)
    if 'class="faculty card"' in h:
        return duke_cs_cards(h)
    return duke_cs_table(h)


FORMATS['duke_cs_any'] = (duke_cs_any, re.compile(r'(?!)'))


def duke_ece_faculty(h):
    """Duke ECE Drupal site 2016-2024 (ece.duke.edu/faculty): div.views-row, h3 link name ('Martin A. Brooke'), p.title; the nearest preceding h2
    (Chair, Primary Faculty, Secondary Faculty, Research Faculty, Adjunct Faculty, Emeritus Faculty, ...) is the `division`. Research interests are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for row in soup.select('div.views-row'):
        link = row.select_one('h3 a')
        if not link and row.select_one('.views-field-title a'):
            # Drupal 7 views rows of early 2016 (no section headings): .views-field-title name, .views-field-field-faculty-title-value title
            link = row.select_one('.views-field-title a')
            nm = ' '.join(link.get_text(' ', strip=True).split())
            tt = row.select_one('.views-field-field-faculty-title-value')
            out.append(dict(name_listed=nm, titles=[' '.join(tt.get_text(' ', strip=True).split())] if tt and tt.get_text(strip=True) else [],
                            homepage=None, division=None, profile=link.get('href')))
            continue
        if not link or not row.select_one('a.faculty-photo'):
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        title = row.select_one('p.title')
        sec = row.find_previous('h2', class_=None)
        out.append(dict(name_listed=name, titles=[' '.join(title.get_text(' ', strip=True).split())] if title and title.get_text(strip=True) else [],
                        homepage=None, division=' '.join(sec.get_text(' ', strip=True).split()) if sec else None, profile=link.get('href')))
    return [r for r in out if r['name_listed']]


FORMATS['duke_ece_faculty'] = (duke_ece_faculty, re.compile(r'class="faculty-photo"'))


def duke_stat_people(h):
    """Duke Statistical Science Drupal sites 2020- (stat.duke.edu/people/appointed-faculty/primary-faculty): the 2020-2022 grid is li.grid with views-field blocks
    (h4 or div.h4 link name, h6.field-content or div.field-content.h6 titles); the later grid is the same article markup as the CS views era (`duke_cs_views`). The page h1, when present, is the `division`."""
    if 'view-id-members' in h and 'li class="grid list-group-item"><div class="grid__content"><div class="views-field views-field-nothing"' in h:
        return duke_cs_views(h)
    soup = BeautifulSoup(h, 'html.parser')
    h1 = soup.select_one('h1.title') or soup.find('h1')
    division = ' '.join(h1.get_text(' ', strip=True).split()) if h1 else None
    out = []
    for cell in soup.select('li.grid div.grid__content'):
        link = cell.select_one('.views-field-field-profile-url-1 a') or cell.select_one('h4 a')
        if not link:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        titles = [' '.join(t.get_text(' ', strip=True).split()) for t in cell.select('.field-content.h6, h6.field-content')]
        site = cell.select_one('.views-field-field-websites a[href]')
        out.append(dict(name_listed=name, titles=[t for t in titles if t], homepage=site['href'] if site else None,
                        division=division, profile=link.get('href')))
    return [r for r in out if r['name_listed']]


FORMATS['duke_stat_people'] = (duke_stat_people, re.compile(r'(?!)'))


def duke_stat_table(h):
    """Duke Statistical Science Drupal 7 site 2016-2017 (stat.duke.edu/people/faculty-pages): table rows, td.views-field-field-url with the name link and the
    'homepage' link, the title in <em>. The page lists every person of the department (postdocs, research staff, adjuncts), kept: the title says which.
    Phone and e-mail cells are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for cell in soup.select('td.views-field-field-url'):
        link = cell.find('a')
        if not link:
            continue
        name = ' '.join(link.get_text(' ', strip=True).split())
        em = cell.find('em')
        home = [a for a in cell.select('a[href]')[1:] if not a['href'].startswith('mailto:')]
        out.append(dict(name_listed=name, titles=[' '.join(em.get_text(' ', strip=True).split())] if em and em.get_text(strip=True) else [],
                        homepage=home[0]['href'] if home else None, division=None, profile=link.get('href')))
    return [r for r in out if r['name_listed']]


FORMATS['duke_stat_table'] = (duke_stat_table, re.compile(r'views-field-field-url'))


def duke_stat_grid7(h):
    """Duke Statistical Science Drupal 7 grid 2017-2020 (stat.duke.edu/people/faculty): li.views-row div.grid-item, h4.name link, each non-empty h5 a title line;
    the nearest preceding h3 (Regular Faculty, Secondary Appointments, Adjunct Faculty, Emeritus Faculty, Visiting Faculty, Postdoctoral Associates) is the `division`.
    The e-mail block is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for item in soup.select('div.grid-item'):
        link = item.select_one('h4.name a')
        if not link:
            continue
        head = item.find_previous('h3')
        titles = [' '.join(t.get_text(' ', strip=True).split()) for t in item.find_all('h5')]
        out.append(dict(name_listed=' '.join(link.get_text(' ', strip=True).split()), titles=[t for t in titles if t], homepage=None,
                        division=' '.join(head.get_text(' ', strip=True).split()) if head else None, profile=link.get('href')))
    return out


FORMATS['duke_stat_grid7'] = (duke_stat_grid7, re.compile(r'class="grid-item"'))


def duke_stat_any(h):
    """Duke Statistical Science dispatch across the Drupal 7 table (2016-2017), the Drupal 7 grid (2017-2020) and the people grids (2020-)."""
    if 'class="grid-item"' in h:
        return duke_stat_grid7(h)
    return duke_stat_table(h) if 'views-field-field-url"' in h and 'li class="grid' not in h else duke_stat_people(h)


FORMATS['duke_stat_any'] = (duke_stat_any, re.compile(r'(?!)'))


def duke_ece_wp_cards(h):
    """Duke ECE WordPress site 2024-08- (ece.duke.edu/people/, /people/page/N/): article.faculty-overview, h3 link name, the title in the first <p> of
    div.faculty-overview__info; the e-mail link is dropped. 40 cards a page, five pages (page N is its own charter slot: the pager has no ?page=N)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for art in soup.select('article.faculty-overview'):
        link = art.select_one('.faculty-overview__info h3 a')
        info = art.select_one('.faculty-overview__info')
        if not link or info is None:
            continue
        titles = [' '.join(p.get_text(' ', strip=True).split()) for p in info.find_all('p')]
        out.append(dict(name_listed=' '.join(link.get_text(' ', strip=True).split()), titles=[t for t in titles if t], homepage=None,
                        division=None, profile=link.get('href')))
    return out


FORMATS['duke_ece_wp_cards'] = (duke_ece_wp_cards, re.compile(r'class="faculty-overview"'))


def duke_ece_any(h):
    """Duke ECE dispatch: the Drupal 7 views pages (2016-2024-08) and the WordPress cards (2024-08-)."""
    return duke_ece_wp_cards(h) if 'class="faculty-overview"' in h else duke_ece_faculty(h)


FORMATS['duke_ece_any'] = (duke_ece_any, re.compile(r'(?!)'))


def bu_profile_list(h):
    """Boston University WordPress people pages (CS www.bu.edu/cs/people/faculty/ 2016-2025 and /cs/about/people/faculty/ 2025-, CDS www.bu.edu/cds-faculty/culture-community/faculty/):
    li items of a profile list, name in a.name / .profile-name, title in span.title / p.profile-title (a <br> inside the title separates lines); the
    profile (or personal-site) link is the item's anchor. `division` is the nearest section heading ('Department Faculty', 'Affiliated Faculty', 'Professors').
    Photos, education and research lines are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    division = None
    for el in soup.find_all(['h1', 'h2', 'h3', 'li']):
        if el.name != 'li':
            if re.search(r'widget|banner', ' '.join(el.get('class', []))):
                continue
            text = ' '.join(el.get_text(' ', strip=True).split())
            if text:
                division = text
            continue
        name_el = el.select_one('.profile-name') or el.select_one('a.name')
        if name_el is None:
            continue
        title_el = el.select_one('.profile-title') or el.select_one('span.title')
        titles = []
        if title_el is not None:
            for br in title_el.find_all('br'):
                br.replace_with('\n')
            titles = [' '.join(t.split()) for t in title_el.get_text().split('\n') if t.strip()]
        link = el.find('a', href=True)
        name = ' '.join(name_el.get_text(' ', strip=True).split())
        if name:
            out.append(dict(name_listed=name, titles=titles, homepage=None, division=division, profile=link['href'] if link else None))
    return out


FORMATS['bu_profile_list'] = (bu_profile_list, re.compile(r'class="[^"]*\bprofile-(?:list|listing)\b'))


def bu_cds_founders(h):
    """BU CDS 2020 'Founding Members' page (www.bu.edu/cds-faculty/founding-members/): ul.founders, one <li><a> name per founder, NO titles on the page;
    the page's own heading 'Founding Members' is kept as the title line and the member's own-department link as `profile`."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for a in soup.select('ul.founders li a'):
        name = ' '.join(a.get_text(' ', strip=True).split())
        if name:
            out.append(dict(name_listed=name, titles=['Founding Members'], homepage=None, division='Founding Members', profile=a.get('href', '').strip() or None,
                            quote_parts=[name, 'Founding Members']))   # the heading precedes the list: two verbatim excerpts, not 'name then title'
    return out


FORMATS['bu_cds_founders'] = (bu_cds_founders, re.compile(r'<ul class="founders"'))


def bu_cds_any(h):
    """Dispatch for the CDS faculty slot: the 2020 founders list, the profile lists 2021-."""
    if re.search(r'<ul class="founders"', h):
        return bu_cds_founders(h)
    return bu_profile_list(h)


FORMATS['bu_cds_any'] = (bu_cds_any, re.compile(r'<ul class="founders"|class="[^"]*\bprofile-(?:list|listing)\b'))


# University of British Columbia (D-0135 onboarding, stage 1, December 2026).
def _ubc_t(node):
    return ' '.join(node.get_text(' ', strip=True).split())


def _ubc_first_line(td):
    """The first <br>-separated line of a cell (later lines are dates or notes, never the rank)."""
    for br in td.find_all('br'):
        br.replace_with('\n')
    lines = [' '.join(x.split()) for x in td.get_text().split('\n')]
    return next((x for x in lines if x), '')


def ubc_cs_views_table(h):
    """UBC Computer Science Drupal 7 site 2016-2019 (cs.ubc.ca/our-department/people/faculty): one table per group (caption), td.views-field-title link name,
    td.views-field-field-person-job-title-value the rank (first line). E-mail and phone cells are not read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tbl in soup.select('table.views-table'):
        cap = tbl.find('caption')
        group = _ubc_t(cap) if cap else None
        for tr in tbl.select('tbody tr'):
            a = tr.select_one('td.views-field-title a')
            t = tr.select_one('td.views-field-field-person-job-title-value')
            if a is None or t is None:
                continue
            name, title = _ubc_t(a), _ubc_first_line(t)
            if name and title:
                out.append(dict(name_listed=name, titles=[title], profile=a.get('href'), homepage=None, division=group, quote_parts=[name, title]))
    return out


def ubc_cs_contact_table(h):
    """UBC Computer Science Drupal 9 site 2020- (cs.ubc.ca/people/faculty): one table per group under an h2 (Faculty, Faculty Emeriti, Lecturer, ...),
    a.contact-content-name and span.contact-content-job-title; the e-mail/office/phone lines of the cell are not read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table tbody tr'):
        a = tr.select_one('a.contact-content-name')
        t = tr.select_one('span.contact-content-job-title')
        if a is None or t is None:
            continue
        head = tr.find_previous('h2')
        name, title = _ubc_t(a), _ubc_t(t)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], profile=a.get('href'), homepage=None, division=_ubc_t(head) if head else None,
                            quote_parts=[name, title]))
    return out


def ubc_cs_any(h):
    """The CS slot's eras share one format name: the 2020- Drupal 9 page carries a.contact-content-name, the 2016-2019 page td.views-field-title."""
    return ubc_cs_contact_table(h) if 'contact-content-name' in h else ubc_cs_views_table(h)


FORMATS['ubc_cs_views_table'] = (ubc_cs_views_table, re.compile(r'views-field-field-person-job-title-value'))
FORMATS['ubc_cs_contact_table'] = (ubc_cs_contact_table, re.compile(r'class="contact-content-name"'))
FORMATS['ubc_cs_any'] = (ubc_cs_any, re.compile(r'(?!)'))


def ubc_ece_views_table(h):
    """UBC ECE Drupal 6 site 2016-2020 (ece.ubc.ca/faculty): one view table, td.views-field-title holds the profile link, <br>, then the rank; e-mail, phone, room,
    research areas and interests are other cells and are not read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for td in soup.select('table.views-table td.views-field-title'):
        a = td.find('a')
        if a is None:
            continue
        name = _ubc_t(a)
        a.extract()
        title = _ubc_first_line(td)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], profile=None, homepage=None, division=None, quote_parts=[name, title]))
    return out


FORMATS['ubc_ece_views_table'] = (ubc_ece_views_table, re.compile(r'views-field-nodereferrer-type'))


def ubc_stat_php_table(h):
    """UBC Statistics 2016-2017 (stat.ubc.ca/People/, hand-built PHP page): <h3> group headings above a table of Name | Position Details | Email | Phone | Office.
    Student, staff and office groups are dropped; e-mail, phone and office are not read."""
    soup = BeautifulSoup(h, 'html.parser')
    keep = re.compile(r'faculty|professor|instructor|emerit|associate members|lecturer', re.I)
    out = []
    for box in soup.select('div.personTable'):
        head = box.find_previous('h3')
        group = _ubc_t(head) if head else ''
        if not keep.search(group) or re.search(r'student|postdoc', group, re.I):
            continue
        for tr in box.select('tr'):
            tds = tr.find_all('td')
            if len(tds) < 2 or tds[0].find('a') is None:
                continue
            name, title = _ubc_t(tds[0]), _ubc_t(tds[1])
            if re.match(r'(?:graduate|undergrad\w*) advis[eo]r$', name, re.I) or not name or not title:
                continue
            out.append(dict(name_listed=name, titles=[title], profile=None, homepage=None, division=group, quote_parts=[name, title]))
    return out


def ubc_stat_directory_table(h):
    """UBC Statistics Drupal 7 site 2018-2024 (stat.ubc.ca/People/): the people-directory view, one table per group (caption in 2018, the heading above it later), a.username name and
    td.views-field-field-position the rank. Student and staff tables are dropped; e-mail, phone and office cells are not read."""
    soup = BeautifulSoup(h, 'html.parser')
    keep = re.compile(r'faculty|professor|instructor|emerit|associate members|lecturer', re.I)
    out = []
    for tbl in soup.select('table.views-table'):
        cap = tbl.find('caption') or tbl.find_previous(['h2', 'h3', 'h4'])
        group = _ubc_t(cap) if cap else ''
        if not keep.search(group) or re.search(r'student|postdoc', group, re.I):
            continue
        for tr in tbl.select('tbody tr'):
            a = tr.select_one('td.views-field-name a')
            t = tr.select_one('td.views-field-field-position')
            if a is None or t is None:
                continue
            name, title = _ubc_t(a), _ubc_t(t)
            if name and title:
                out.append(dict(name_listed=name, titles=[title], profile=a.get('href'), homepage=None, division=group, quote_parts=[name, title]))
    return out


def ubc_stat_cards(h):
    """UBC Statistics Drupal 10 site 2025- (stat.ubc.ca/faculty): div.bd-custom-card, h5.card-title link name, div.card-text rank, grouped under h2/h3 headings
    (Current Faculty, Emeritus Faculty, Associate & Adjunct, In Memoriam). Cards without a printed rank are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.bd-custom-card'):
        a = card.select_one('.card-title a')
        t = card.select_one('.card-text')
        if a is None or t is None:
            continue
        head = card.find_previous(['h2', 'h3'])
        name, title = _ubc_t(a), _ubc_t(t)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], profile=a.get('href'), homepage=None, division=_ubc_t(head) if head else None,
                            quote_parts=[name, title]))
    return out


def ubc_stat_any(h):
    """Statistics' slot spans three platforms: 2016-2017 PHP page, 2018-2024 Drupal 7 directory view, 2025- Drupal 10 cards."""
    if 'bd-custom-card' in h:
        return ubc_stat_cards(h)
    return ubc_stat_directory_table(h) if 'views-field-field-position' in h else ubc_stat_php_table(h)


FORMATS['ubc_stat_php_table'] = (ubc_stat_php_table, re.compile(r'class="personTable"'))
FORMATS['ubc_stat_directory_table'] = (ubc_stat_directory_table, re.compile(r'views-field-field-position'))
FORMATS['ubc_stat_cards'] = (ubc_stat_cards, re.compile(r'bd-custom-card'))
FORMATS['ubc_stat_any'] = (ubc_stat_any, re.compile(r'(?!)'))


def ubc_ece_tablepress(h):
    """UBC ECE WordPress site 2021- (ece.ubc.ca/people/faculty/): a TablePress table, td.column-2 the profile link (name), td.column-3 the rank; the contact
    column (e-mail, phone, room) and the interests column are not read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table tbody tr'):
        n, t = tr.select_one('td.column-2'), tr.select_one('td.column-3')
        if n is None or t is None:
            continue
        a = n.find('a')
        name, title = _ubc_t(n), _ubc_t(t)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], profile=a.get('href') if a else None, homepage=None, division=None, quote_parts=[name, title]))
    return out


def ubc_ece_any(h):
    """ECE's slot spans two platforms: the 2016-2020 Drupal view table and the 2021- WordPress TablePress table."""
    return ubc_ece_tablepress(h) if 'td class="column-2"' in h else ubc_ece_views_table(h)


FORMATS['ubc_ece_tablepress'] = (ubc_ece_tablepress, re.compile(r'td class="column-2"'))
FORMATS['ubc_ece_any'] = (ubc_ece_any, re.compile(r'(?!)'))


_UBC_RANK = re.compile(r'professor|lecturer|instructor|director|dean|emerit|librarian|scholar', re.I)


def ubc_slais_table(h):
    """UBC School of Library, Archival and Information Studies (slais.ubc.ca/people/faculty/) 2016-2020: WordPress page tables, one row per person, the second
    cell opens with <strong>Name</strong>, then <br>-separated lines (degrees, rank, office, '604-... | e-mail | Website', 'Research Interests'). The rank lines are the
    ones naming a professorial/teaching post; degree, office, contact and interest lines are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for td in soup.find_all('td'):
        st = td.find(['strong', 'b'], recursive=False)
        if st is None or td.find('img') is not None:
            continue
        for br in td.find_all('br'):
            br.replace_with('\n')
        lines = [' '.join(x.split()) for x in td.get_text().split('\n')]
        lines = [x for x in lines if x]
        name = next((' '.join(x.split()) for x in st.get_text().split('\n') if x.strip()), '')
        if not name or 'Research Interests' in name:
            continue
        titles = [x for x in lines[1:] if _UBC_RANK.search(x) and '@' not in x and not re.search(r'\bIBLC\b|\bPh\.?D\b|\bM\.A\b|\bB\.A\b|Research Interests|\d{3}-\d{3}', x)]
        if titles:
            out.append(dict(name_listed=name, titles=titles, profile=None, homepage=None, division=None, quote_parts=[name] + titles))
    return out


FORMATS['ubc_slais_table'] = (ubc_slais_table, re.compile(r'slais\.ubc\.ca|slais-ischool'))


def ubc_ischool_profile_cct(h):
    """UBC School of Information 2020-2022 (ischool.ubc.ca/people/faculty/): Profile CCT WordPress plugin, one div.profile-cct-shell per person, the name in
    h2.fn (span.given-name + the middle name or initial + span.family-name, as printed; credentials suffixes are dropped), the rank(s) in span.role under div.position. Page carries every full-time faculty member."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.profile-cct-shell'):
        g, m, f = card.select_one('h2.fn .given-name'), card.select_one('h2.fn .middle'), card.select_one('h2.fn .family-name')
        name = ' '.join(x for x in (_ubc_t(g) if g else '', _ubc_t(m) if m else '', _ubc_t(f) if f else '') if x)
        titles = [_ubc_t(r) for r in card.select('div.position span.role') if _ubc_t(r)]
        if name and titles:
            out.append(dict(name_listed=name, titles=titles, profile=None, homepage=None, division=None, quote_parts=[name] + titles))
    return out


def ubc_ischool_profile_cards(h):
    """UBC School of Information 2023- (ischool.ubc.ca/people/): div.profile-card, p.name (inside the profile link) and p.title ('Rank | Role' printed
    as one line). Early captures hold the full-time faculty only; from 2024 the page also carries adjunct professors/sessional lecturers, emeriti and visiting academics (the card's parent div class names the group, kept as `division`); every card is kept with its printed title."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.profile-card'):
        n, t = card.select_one('p.name'), card.select_one('p.title')
        if n is None or t is None:
            continue
        a = card.select_one('a.profile-link')
        name, title = _ubc_t(n), _ubc_t(t)
        group = next((x for x in (card.parent.get('class') or []) if x in ('full-time-faculty', 'visiting-academics', 'adjunct-professors-sessional-lecturers', 'emeriti')), None)
        if name and title:
            out.append(dict(name_listed=name, titles=[title], profile=a.get('href') if a else None, homepage=None, division=group, quote_parts=[name, title]))
    return out


def ubc_ischool_any(h):
    """The iSchool slot spans SLAIS tables (2016-2020), the Profile CCT page (2020-2022) and the profile cards (2023-)."""
    if 'profile-cct-shell' in h:
        return ubc_ischool_profile_cct(h)
    return ubc_ischool_profile_cards(h) if 'class="profile-card"' in h else ubc_slais_table(h)


FORMATS['ubc_ischool_profile_cct'] = (ubc_ischool_profile_cct, re.compile(r'profile-cct-shell'))
FORMATS['ubc_ischool_profile_cards'] = (ubc_ischool_profile_cards, re.compile(r'class="profile-card"'))
FORMATS['ubc_ischool_any'] = (ubc_ischool_any, re.compile(r'(?!)'))


def ubc_cmps_directory(h):
    """UBC Okanagan Computer Science, Mathematics, Physics and Statistics (cmps.ok.ubc.ca/about/contact/, 2019-2026): one filterable directory, a div.element-item per person
    whose class tokens name the group (faculty, affiliatedfaculty, sessionalfaculty, gradstudent, admin, ...) and the disciplines. Text: <strong><a>Name</a></strong> | Rank | Disciplines |
    then the contact fields (e-mail, phone, office; never read). Faculty-type groups are kept (students, postdocs and staff are dropped); the rank is the title and the printed disciplines are the division."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for el in soup.select('div.element-item'):
        tokens = el.get('class', [])
        keep = [t for t in tokens if re.search(r'faculty|emerit|leadership|professor|lecturer|instructor', t, re.I)]
        if not keep or any(re.search(r'grad|student|postdoc|admin|staff', t, re.I) for t in tokens):
            continue
        box = el.select_one('.profile-info') or el
        st = box.find('strong')
        a = st.find('a') if st else None
        if a is None:
            continue
        printed = ' '.join(a.get_text().split())   # '<name>, PhD' is printed with the credential run on; the quote keeps it, name_listed does not
        name = printed.split(',')[0].strip()
        text = ''
        for sib in st.next_siblings:
            if getattr(sib, 'name', None) in ('a', 'p', 'div', 'br'):
                break
            text += sib.get_text(' ') if hasattr(sib, 'get_text') else str(sib)
        parts = [' '.join(x.split()) for x in text.split('|')]
        titles = [x for x in parts[1:2] if x]
        disc = parts[2] if len(parts) > 2 and parts[2] else None
        if name and titles:
            out.append(dict(name_listed=name, quote_name=printed, titles=titles, profile=a.get('href', '').strip() or None, homepage=None, division=disc, quote_parts=[printed] + titles + ([disc] if disc else [])))
    return out


FORMATS['ubc_cmps_directory'] = (ubc_cmps_directory, re.compile(r'class="[^"]*element-item[^"]*"[^>]*><(?:div|strong)'))


_HKU_ROOM = re.compile(r'^[A-Z]{1,3}\s?-\s?\d+[A-Za-z]?$')
_HKU_HONOR = re.compile(r'^(?:Professor|Prof\.?|Dr\.?|Mr\.?|Ms\.?|Mrs\.?)\s+')


def _hku_lines(node):
    """The <br>-separated text lines of a node, blanks and non-breaking spaces dropped."""
    for br in node.find_all('br'):
        br.replace_with('\n')
    return [' '.join(x.split()) for x in node.get_text().replace('\xa0', ' ').split('\n') if x.strip()]

_HKU_HON = re.compile(r'^([^,\-]+,\s*[^\-]+?)\s*[-\u2013]\s*((?:Honorary|Visiting|Adjunct|Emeritus|Guest|Part-time)\b.*)$')


def _hku_honorary(soup):
    """The 'Honorary and Visiting Staff' / 'Honorary Scholars' lines ('Mamoulis, N. - Honorary Professor'), in a td (2018-2019) or p (2019H2-); the link, when
    present, is the profile. Cards and person tables are not touched (they carry a <strong> or a profile_view)."""
    out = []
    for el in soup.find_all(['td', 'p']):
        if el.find(['td', 'p', 'strong']) or el.find_parent('div', class_='profile_view'):
            continue
        text = ' '.join(el.get_text(' ').replace('\xa0', ' ').split())
        m = _HKU_HON.match(text)
        if m:
            a = el.find('a', href=True)
            out.append(dict(name_listed=m.group(1).strip(), titles=[m.group(2).strip()], homepage=None, profile=a['href'] if a else None,
                            division='Honorary and visiting'))
    return out


def hku_cs_cards(h):
    """HKU Computer Science Joomla site 2024- (www.cs.hku.hk/people/academic-staff/): div.profile_view, the name in the first h4 (a profile link), the titles
    as <br>-separated lines of the next h4 (the office code 'CB-429' is dropped)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.profile_view'):
        heads = card.select('div.left h4') or card.select('h4')
        if not heads:
            continue
        a = heads[0].find('a', href=True)
        name = ' '.join(heads[0].get_text(' ').split())
        if not name:
            continue
        titles = []
        for h4 in heads[1:]:
            titles += [t for t in _hku_lines(h4) if not _HKU_ROOM.match(t)]
        if not titles:
            continue
        out.append(dict(name_listed=name, titles=titles, homepage=None, profile=a['href'] if a else None))
    return out + _hku_honorary(soup)


def hku_cs_tables(h):
    """HKU Computer Science 2018-2023, one one-row table per person: the old /people/academic.jsp (2018-2019, `Chan, H.T.H.` in <strong>, titles in <em>) and the
    Joomla list-staff blocks (2019H2-2023, the same cell, profile under /people/academic-staff/). The first line of the cell is the name; the <em> and plain lines
    after it are the titles; the office code is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for td in soup.select('div.body_content td'):
        strong = td.find('strong')
        a = strong.find_parent('a', href=True) if strong else None
        if strong is None or a is None:
            continue
        name = ' '.join(strong.get_text(' ').split())
        lines = _hku_lines(td)
        titles = [t for t in lines[1:] if not _HKU_ROOM.match(t) and t != name]
        titles = [t for t in titles if not t.lower().endswith(('.jpg', '.gif'))]
        if not name or not titles:
            continue
        out.append(dict(name_listed=name, titles=titles, homepage=None, profile=a['href']))
    return out + _hku_honorary(soup)


def hku_cs_groups(h):
    """HKU Computer Science 2016-2017 (/people/academic.jsp): one table, `td.td_title` rows name the group ('Professors', 'Associate Professors', 'Lecturer',
    'Honorary Staff'), the person cells are links to profile.jsp?teacher=.. whose text carries the honorific ('Professor D.W.L. Cheung', 'Dr. K.P. Chan'). The group
    heading is the title (the page's own word); an italic subtitle ('Deputy Head (Academic)') and a trailing ', Honorary Professor' are kept as further titles."""
    soup = BeautifulSoup(h, 'html.parser')
    table = soup.select_one('div.body_content table')
    out = []
    if table is None:
        return out
    group = None
    for tr in table.find_all('tr'):
        head = tr.find('td', class_='td_title')
        if head:
            group = ' '.join(head.get_text(' ').split())
            continue
        for td in tr.find_all('td', recursive=False):
            a = next((x for x in td.find_all('a', href=True) if 'profile' in x['href'] and x.get_text(strip=True)), None)
            if group is None:
                continue
            if a is None:
                # Honorary appointments can be plain text or link to a personal
                # homepage. Their printed qualifier, not a URL shape, identifies
                # these bounded person cells.
                raw = ' '.join(td.get_text(' ').split())
                if (group != 'Honorary Staff' or not _HKU_HONOR.match(raw)
                        or not re.search(r',\s*Honorary\s+', raw)):
                    continue
                a = next((x for x in td.find_all('a', href=True) if x.get_text(strip=True)), None)
            else:
                raw = ' '.join(a.get_text(' ').split())
            name, _, tail = raw.partition(',')
            name = _HKU_HONOR.sub('', name.strip())
            titles = [group]
            if tail.strip():
                titles.append(tail.strip())
            em = td.find('em')
            if em and em.get_text(strip=True):
                titles.append(' '.join(em.get_text(' ').split()))
            parts = [raw, group]
            if em and em.get_text(strip=True):
                parts.append(' '.join(em.get_text(' ').split()))
            out.append(dict(name_listed=name, titles=titles, homepage=None,
                            profile=a['href'] if a else None, quote_parts=parts))
    return out


def hku_cs_any(h):
    """Dispatch for the HKU CS academic-staff slot: profile_view cards (2024-), per-person tables (2018-2023, old JSP and Joomla), grouped table (2016-2017)."""
    if 'profile_view' in h:
        return hku_cs_cards(h)
    if 'td_title' in h:
        return hku_cs_groups(h)
    return hku_cs_tables(h)


FORMATS['hku_cs_cards'] = (hku_cs_cards, re.compile(r'class="profile_view"'))
FORMATS['hku_cs_tables'] = (hku_cs_tables, re.compile(r'<td[^>]*>\s*(?:<p>)?<a href="[^"]*(?:profile\.jsp\?teacher=|people/academic-staff/)[^"]*"><span[^>]*><strong>|<font size="3"><strong>'))
FORMATS['hku_cs_groups'] = (hku_cs_groups, re.compile(r'class="td_title"'))
FORMATS['hku_cs_any'] = (hku_cs_any, re.compile(r'class="profile_view"|class="td_title"|<font size="3"><strong>|list-staff'))


_MBZUAI_DEPT_SLUGS = {   # directory department slug (the "-ar"/"-ar-2" suffixes are the Arabic-site duplicates of the same department) -> charter code
    'ML': r'machine-learning', 'CV': r'computer-vision', 'NLP': r'natural-language-processing(?:-department)?',
    'ROB': r'robotics(?:-department)?', 'CS': r'computer-science', 'SDS': r'statistics-and-data-science', 'CB': r'computational-biology',
}
_MBZUAI_ENTRY = re.compile(r'sourceData\[\d+\]\s*=\s*\{(.*?)\n\s*\};', re.S)
_MBZUAI_STR = r'''(?:'((?:\\.|[^'\\])*)'|"((?:\\.|[^"\\])*)")'''


def _mbzuai_unq(m):
    s = m.group(1) if m.group(1) is not None else m.group(2)
    return H.unescape(re.sub(r'\\(.)', r'\1', s)).strip()


def _mbzuai_directory_cards(h):
    """The 2025-12/2026 directory: server-rendered `div[data-faculty-card]` with `data-depts` (comma-joined slugs, which may also hold the
    pseudo-groups new-joiners and undergraduate-faculty), the name in an h3 split by <br>, the title in p.desc-text and the bio link."""
    out = []
    for card in BeautifulSoup(h, 'html.parser').select('div[data-faculty-card]'):
        h3 = card.find('h3')
        name = ' '.join(h3.get_text(' ').split()) if h3 else ''
        if not name:
            continue
        pos = card.select_one('p.desc-text')
        link = card.find('a', href=re.compile(r'/study/faculty/'))
        title = ' '.join(pos.get_text(' ').split()) if pos else ''
        out.append(dict(name_listed=name, titles=[title] if title else [], homepage=None,
                        division=';'.join(x for x in (card.get('data-depts') or '').split(',') if x), profile=link['href'] if link else None))
    return out


def mbzuai_directory_entries(h):
    """MBZUAI faculty directory (mbzuai.ac.ae/study/faculty-directory/, 2022-08 on): the people are not in the HTML cards but in an inline script,
    `sourceData[i] = {faculty_name, faculty_position, faculty_bio, faculty_department, ...}` (the page's own client-side list; the archived HTML holds it).
    faculty_department is one slug string (2022-2024) or a list of slugs (2025-). Returns every entry with `division` = its department slugs joined by ';'
    (empty for the university leadership and honorary chairs). Image URLs and contact data are not read."""
    out = []
    if 'data-faculty-card' in h and 'sourceData[' not in h:
        return _mbzuai_directory_cards(h)
    for block in _MBZUAI_ENTRY.findall(h):
        name = re.search(r'faculty_name:\s*' + _MBZUAI_STR, block)
        pos = re.search(r'faculty_position:\s*' + _MBZUAI_STR, block)
        bio = re.search(r'faculty_bio:\s*' + _MBZUAI_STR, block)
        dep = re.search(r'faculty_department:\s*(\[[^\]]*\]|' + _MBZUAI_STR + ')', block)
        if not name:
            continue
        slugs = [_mbzuai_unq(m) for m in re.finditer(_MBZUAI_STR, dep.group(1))] if dep else []
        title = _mbzuai_unq(pos) if pos else ''
        e = dict(name_listed=_mbzuai_unq(name), titles=[title] if title else [], homepage=None,
                 division=';'.join(slugs), profile=_mbzuai_unq(bio) if bio else None)
        if pos:   # the roster is script text, not page text: the quote is the literal source span from the name to the position
            e['quote_raw'] = block[min(name.start(), pos.start()):max(name.end(), pos.end())]
        out.append(e)
    return out


def _mbzuai_dept_format(code):
    rx = re.compile(r'^(?:%s)(?:-ar(?:-\d+)?)?$' % _MBZUAI_DEPT_SLUGS[code])

    def fn(h):
        return [e for e in mbzuai_directory_entries(h) if any(rx.match(s) for s in e['division'].split(';') if s)]
    fn.__name__ = 'mbzuai_dir_' + code.lower()
    fn.__doc__ = f'MBZUAI faculty directory entries whose department slug is {code} (see mbzuai_directory_entries); a person listed in two departments appears in both.'
    return fn


for _code in _MBZUAI_DEPT_SLUGS:
    _fn = _mbzuai_dept_format(_code)
    globals()[_fn.__name__] = _fn
    FORMATS[_fn.__name__] = (_fn, re.compile(r'sourceData\[0\]\s*=\s*\{|data-faculty-card'))


def hust_cs_title_table(h):
    """HUST School of Computer Science and Technology teacher tables, two eras on one table shape: the 2016-2018 `/teacher/index` page (one whole-school
    table `table_szdw1`, a letter row between initials) and the 2017-2021 `szdw/szll*.htm` institute lists (`table.table` with `tr.tr-box`). Each person row
    is a name link, a title cell, a phone cell and an e-mail cell; only the name and the title are kept (the contact cells never are). The letter rows
    and the header row carry no name link."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table tr'):
        cells = tr.find_all('td', recursive=False)
        if len(cells) < 2:
            continue
        a = cells[0].find('a', href=True)
        if a is None:
            continue
        name = printed = ' '.join(a.get_text(' ', strip=True).split())
        title = ' '.join(cells[1].get_text(' ', strip=True).split())
        if not name or not printed:
            continue
        out.append(dict(name_listed=name, quote_parts=[printed] + ([title] if title else []), titles=[title] if title else [],
                        profile=None if a['href'].strip().startswith('#') else a['href'].strip(), homepage=None, division=None))
    return out


FORMATS['hust_cs_title_table'] = (hust_cs_title_table, re.compile(r'table_szdw1|class="tr-box"'))


def hust_cs_name_index(h):
    """HUST School of Computer Science and Technology 教师名录 (szdw/jsml/axmpyszmlb.htm, 2022H2-): one `div.munu_js` block per initial, each person a
    link to the university faculty platform; the page prints names only, no title, so titles stay empty (the page heading is the division)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for block in soup.select('div.munu_js'):
        for a in block.select('ul li a[href]'):
            name = ' '.join(a.get_text(' ', strip=True).split())
            if name:
                out.append(dict(name_listed=name, quote_name=name, titles=[],
                                profile=None if a['href'].strip().startswith('#') else a['href'].strip(),
                                homepage=None, division='教师名录'))
    return out


FORMATS['hust_cs_name_index'] = (hust_cs_name_index, re.compile(r'class="munu_js"'))


def hust_cse_team_list(h):
    """HUST School of Cyber Science and Engineering 师资队伍 (cse.hust.edu.cn/szdw/js.htm, fjs.htm, js1.htm): the page heading `h3.page_tit` (教授, 副教授,
    讲师; else the active `ul.tab_tit` tab) is the rank, and each `div.team_list li` is a name linking to the university faculty platform. Archived 2019-2020 captures have an empty team list."""
    soup = BeautifulSoup(h, 'html.parser')
    head = soup.select_one('h3.page_tit') or soup.select_one('ul.tab_tit li.hover a')
    rank = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
    out = []
    for a in soup.select('div.team_list ul li a[href]'):
        name = ' '.join(a.get_text(' ', strip=True).split())
        if name:
            out.append(dict(name_listed=name, quote_parts=[name, rank] if rank else [name], titles=[rank] if rank else [],
                            profile=a['href'].strip(), homepage=None, division=None))
    return out


FORMATS['hust_cse_team_list'] = (hust_cse_team_list, re.compile(r'class="team_list"'))


def hust_cse_dept_ranks(h):
    """HUST School of Cyber Science and Engineering department pages (cse.hust.edu.cn/szdw/wlkjaqx.htm, xxaqx.htm, mmkxyjsx.htm, jcxkpt.htm, jzjs.htm, 2024-):
    `h3.page_tit` names the department, and each `div.teacher dl` is a rank (`dt h1`, '教授/研究员（姓氏首字母排序）': the sort note in brackets is dropped)
    over a `dd ul` of name links to the university faculty platform or the school's own profile cards."""
    soup = BeautifulSoup(h, 'html.parser')
    dept = soup.select_one('h3.page_tit')
    division = ' '.join(dept.get_text(' ', strip=True).split()) if dept else None
    out = []
    for dl in soup.select('div.teacher dl'):
        head = dl.select_one('dt')
        rank = re.sub(r'[（(][^()（）]*[)）]', '', ' '.join(head.get_text(' ', strip=True).split())).strip() if head else ''
        whole = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
        for a in dl.select('dd ul li a[href]'):
            name = ' '.join((a.get('title') or a.get_text(' ', strip=True)).split())
            printed = ' '.join(a.get_text(' ', strip=True).split())
            if name and printed:
                out.append(dict(name_listed=printed, quote_parts=[printed, whole] if whole else [printed], titles=[rank] if rank else [],
                                profile=a['href'].strip(), homepage=None, division=division))
    return out


FORMATS['hust_cse_dept_ranks'] = (hust_cse_dept_ranks, re.compile(r'class="teacher"'))


_UCSC_TITLE = re.compile(r'\b(?:professor|lecturer|dean|chancellor|provost|instructor|researcher|scientist|fellow|chair|director|emerit\w*)\b', re.I)
_UCSC_CS = re.compile(r'\bComputer Science\b|(?<!Electrical and )\bComputer Engineering\b')


def _ucsc_entry(name, profile, titles):
    name = ' '.join(name.split())
    titles = [' '.join(t.split()) for t in titles if t and t.strip()]
    if not name or not titles:
        return None
    return dict(name_listed=name, titles=titles, profile=profile, homepage=None, division=None, quote_parts=[name] + titles)


def ucsc_baskin_directory(h):
    """Baskin School of Engineering people directory, Drupal 7 and 8 (soe.ucsc.edu/departments/{computer-science,computer-science-engineering}/people/faculty 2016-2021,
    engineering.ucsc.edu/departments/computer-science-and-engineering/faculty 2021-2022; soe.ucsc.edu/people/faculty lists every department): `ul#soe-people-directory-list > li`,
    name in the h3 link (the profile), then one `ul` per kind of fact (e-mail, titles, phone, room, interests). Only list items that read as titles are kept (Professor,
    Lecturer, Dean, ...); the e-mail, phone, room and interests are dropped; a person listed with no title (staff) has no entry."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul#soe-people-directory-list > li'):
        h3 = li.find('h3')
        if h3 is None:
            continue
        a = h3.find('a', href=True)
        titles = []
        for ul in li.find_all('ul')[1:]:
            for x in ul.find_all('li'):
                t = ' '.join(x.get_text(' ', strip=True).split())
                if _UCSC_TITLE.search(t) and not re.search(r'\d{3}[-\s]\d{3}', t):
                    titles.append(t)
        e = _ucsc_entry(h3.get_text(' ', strip=True), a['href'] if a else None, titles)
        if e:
            out.append(e)
    return out


def ucsc_baskin_cards(h):
    """Baskin engineering.ucsc.edu WordPress site, Oct 2022-: after `h2#faculty`, `div.section-item.h-card` cards (the leadership cards above it repeat faculty and staff and
    are skipped). Name in span.p-name inside the campus-directory link (the profile), the rank in the `Title` row's inline list; e-mail and office rows are dropped.
    The stored page is cut at 1 MiB in some 2023-2024 captures, so a capture can end mid-alphabet."""
    if '</html>' not in h.lower():
        return []   # a body cut at the archive's 1 MiB (2023-2024 captures) is a partial alphabet, not a roster: the planner then tries another capture
    soup = BeautifulSoup(h, 'html.parser')
    head = soup.find('h2', id='faculty')
    if head is None:
        return []
    out = []
    for it in head.find_all_next('div', class_='section-item'):
        nm = it.select_one('.p-name')
        if nm is None:
            continue
        a = nm.find_parent('a', href=True)
        titles = []
        for row in it.select('ul.item-info > li'):
            lab = row.find('strong')
            if lab is not None and lab.get_text(strip=True) == 'Title':
                titles += [' '.join(x.get_text(' ', strip=True).split()) for x in row.select('ul.inline-list li')]
        e = _ucsc_entry(nm.get_text(' ', strip=True), a['href'] if a else None, titles)
        if e:
            out.append(e)
    return out


def ucsc_cse_any(h):
    """One format for the CSE slot's eras: the Drupal directory 2016-2022, else the WordPress cards 2022-."""
    return ucsc_baskin_directory(h) or ucsc_baskin_cards(h)


FORMATS['ucsc_cse_any'] = (ucsc_cse_any, re.compile(r'id="soe-people-directory-list"|<h2[^>]*id="faculty"'))


def ucsc_soe_schoolwide_cse(h):
    """The school-wide Baskin faculty list (soe.ucsc.edu/people/faculty 2016-2021) reduced to the computing departments by the page's own title words (Computer Science (and
    Engineering), Computer Engineering; Electrical and Computer Engineering is not CSE)."""
    return [e for e in ucsc_baskin_directory(h) if any(_UCSC_CS.search(t) for t in e['titles'])]


FORMATS['ucsc_soe_schoolwide_cse'] = (ucsc_soe_schoolwide_cse, re.compile(r'id="soe-people-directory-list"'))


def asu_cidse_portfolio(h):
    """ASU CIDSE WordPress 'Striking' portfolio directory 2016-2021 (cidse.engineering.asu.edu/facultyandresearch/directory/{faculty,lecturers-and-research-faculty,emeritus}/,
    later /faculty/): li.portfolio_item, name in div.portfolio_title (a link, 'Acuna, Ruben'), the research-interest line is dropped. The rank is not printed in the item:
    it is the item's data-cat token, and the page's own header filter (header.sort_by_cat, a data-value="full-professor" link labelled 'Professor') gives the label.
    The title is that label; other tokens (research areas, programs) are not titles."""
    soup = BeautifulSoup(h, 'html.parser')
    labels = {}
    for a in soup.select('header.sort_by_cat a[data-value]'):
        if a['data-value'] != 'all':
            labels[a['data-value']] = ' '.join(a.get_text(' ', strip=True).split())
    heading = next((' '.join(x.get_text(' ', strip=True).split()) for x in soup.select('h1, h2, h3') if x.get_text(' ', strip=True).strip() == 'Emeritus'), None)
    out, seen = [], set()
    for li in soup.select('li.portfolio_item'):
        box = li.select_one('.portfolio_title')
        if box is None:
            continue
        a = box.find('a') or li.select_one('a.image_icon_doc')
        cats = (li.get('data-cat') or '').split(',')
        name = ' '.join(box.get_text(' ', strip=True).split())
        titles = [labels[c] for c in cats if c in labels]
        if not titles and 'emeritus' in cats and heading:
            titles = [heading]  # the emeriti page prints no per-person rank and no filter header: its own heading 'Emeritus' is the title
        profile = a.get('href') if a else None
        if not name or not titles or (name, profile) in seen:
            continue
        seen.add((name, profile))
        out.append(dict(name_listed=name, titles=titles, profile=profile, homepage=None, division='Emeritus' if titles == [heading] else 'Faculty', quote_parts=[name] + titles))
    return out


FORMATS['asu_cidse_portfolio'] = (asu_cidse_portfolio, re.compile(r'class="portfolio_item\b'))


def asu_scai_divi_posts(h):
    """ASU CIDSE/SCAI Divi site 2019-2024 (cidse.engineering.asu.edu/faculty/ 2019-2021, scai.engineering.asu.edu/{faculty,instructional-faculty,research-faculty,academic-professionals,faculty/emeritus}/): one
    article.et_pb_post per person under a rank heading; the first text block holds the name (an isearch.asu.edu profile link, in <strong> or around it) and, after the <br>,
    the title line. The research-interest paragraph, e-mail, phone and office block are never read. The first article of a page is the sub-page menu (no profile link) and is skipped."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for art in soup.select('article.et_pb_post'):
        block = art.select_one('div.et_pb_text_inner')
        if block is None:
            continue
        p = block.find('p')
        a = p.find('a', href=re.compile(r'isearch\.asu\.edu/profile/')) if p else None
        if a is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        text = [' '.join(t.split()) for t in p.stripped_strings]
        titles = [t for t in text if t and t != name]
        if not name or not titles or (name, a.get('href')) in seen:
            continue
        seen.add((name, a.get('href')))
        out.append(dict(name_listed=name, titles=titles, profile=a.get('href'), homepage=None, division='Faculty', quote_parts=[name] + titles))
    return out


FORMATS['asu_scai_divi_posts'] = (asu_scai_divi_posts, re.compile(r'class="et_pb_post clearfix'))


def asu_webdir_shell(h):
    """ASU Fulton Schools web directory 2025- (faculty.engineering.asu.edu/directory/scai/rank/): the roster is filled in the browser by the
    pfpeople web-directory widget (div#pf-directory, data-depts), so the archived page holds no people. Returns no entries; a live render supplies the roster."""
    return []


FORMATS['asu_webdir_shell'] = (asu_webdir_shell, re.compile(r'id="pf-directory"'))


def asu_scai_any(h):
    """Dispatch for every ASU slot (SCAI, formerly CIDSE, and ECEE): the 2016-2018 CIDSE Striking portfolio pages, the 2019-2024 Divi post cards (both schools), the 2016-2017 ECEE Divi
    portfolio and the 2024- web-directory shell."""
    for detector, fn in ((r'class="portfolio_item\b', asu_cidse_portfolio), (r'class="et_pb_post clearfix', asu_scai_divi_posts), (r'class="et_pb_portfolio_item project_category', asu_ecee_portfolio),
                         (r'id="pf-directory"', asu_webdir_shell)):
        if re.search(detector, h):
            return fn(h)
    return []


FORMATS['asu_scai_any'] = (asu_scai_any, re.compile(r'class="portfolio_item\b|class="et_pb_post clearfix|class="et_pb_portfolio_item project_category|id="pf-directory"'))


def asu_ecee_portfolio(h):
    """ASU ECEE Divi portfolio directory 2016-2017 (ecee.engineering.asu.edu/directory/ 'ECEE Faculty and Staff Directory'): div.et_pb_portfolio_item, the category in its
    project_category-* classes (tenure-and-tenure-track-faculty, non-tenured-faculty, lecturers, adjunct-faculty; staff items are dropped), name in h2 a, the title as the first
    line of p.excerpt up to the first <br> (the research-interest line, e-mail and office lines after it are never read; broken '</br>' tags are handled)."""
    keep = {'tenure-and-tenure-track-faculty': 'Faculty', 'non-tenured-faculty': 'Non-tenured faculty', 'lecturers': 'Lecturers', 'adjunct-faculty': 'Adjunct faculty'}
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for it in soup.select('div.et_pb_portfolio_item'):
        cats = [c[len('project_category-'):] for c in it.get('class', []) if c.startswith('project_category-')]
        group = next((keep[c] for c in cats if c in keep), None)
        a = it.select_one('h2 a')
        ex = it.select_one('p.excerpt')
        if group is None or a is None or ex is None:
            continue
        name = ' '.join(a.get_text(' ', strip=True).split())
        raw = re.split(r'<\s*/?\s*br\s*/?\s*>', ''.join(str(c) for c in ex.contents), maxsplit=1)[0]
        title = ' '.join(BeautifulSoup(raw, 'html.parser').get_text(' ').split())
        if not name or not title or '@' in title or (name, a.get('href')) in seen:
            continue
        seen.add((name, a.get('href')))
        out.append(dict(name_listed=name, titles=[title], profile=a.get('href'), homepage=None, division=group, quote_parts=[name, title]))
    return out


FORMATS['asu_ecee_portfolio'] = (asu_ecee_portfolio, re.compile(r'class="et_pb_portfolio_item project_category'))


def asu_webdir_api(h):
    """ASU web directory API JSON (search.asu.edu/api/v1/webdir-profiles/faculty-staff/filtered, the call behind the faculty.engineering.asu.edu rank pages, 2026): one result per person,
    name in display_name, the title(s) in primary_title (home_rank_description for the emeriti, which have none), the group in primary_simplified_empl_class, the person's directory profile built from eid. Every value is wrapped as {"raw": ...}.
    E-mail, phone and office fields are never read."""
    import json as _json
    try:
        data = _json.loads(h)
    except ValueError:
        return []
    out, seen = [], set()
    for r in data.get('results') or [] if isinstance(data, dict) else []:
        def raw(k):
            return (r.get(k) or {}).get('raw')
        name = ' '.join(str(raw('display_name') or '').split())
        titles = []
        for key in ('primary_title', 'home_rank_description'):   # emeriti carry only home_rank_description
            got = raw(key) or []
            titles = [' '.join(t.split()) for t in (got if isinstance(got, list) else [got]) if isinstance(t, str) and t.strip()]
            if titles:
                break
        eid = raw('eid')
        classes = raw('primary_simplified_empl_class') or []
        if not name or not titles or (name, eid) in seen:
            continue
        seen.add((name, eid))
        out.append(dict(name_listed=name, titles=titles, profile=f'https://search.asu.edu/profile/{eid}' if eid else None, homepage=None,
                        division=classes[0] if isinstance(classes, list) and classes else None, quote_parts=[name] + titles))
    return out


FORMATS['asu_webdir_api'] = (asu_webdir_api, re.compile(r'"engine"\s*:\s*\{\s*"name"\s*:\s*"meta-web-dir-faculty-staff"'))


def sydney_cs_school_staff(h):
    """University of Sydney School of Computer Science 2019-2022 (www.sydney.edu.au/engineering/schools/school-of-computer-science/school-staff.html):
    AEM page whose 'Academics' heading holds one accordion item per research group; each item is `<p>Title <a>Name</a></p>` lines. The group is kept as
    `division`; the 'Key leadership', 'Professional staff' and program-director blocks (the same people again, or administrators) are not read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for item in soup.select('div.b-accordion__item'):
        head = item.find_previous('h3')
        if head is None or clean(str(head)).lower() not in ('academics', 'academic staff'):
            continue
        link = item.select_one('a.b-accordion__link')
        division = clean(str(link)) if link else 'Academics'
        for p in item.select('div.richTextModule p'):
            a = next((x for x in p.find_all('a', href=True) if clean(str(x))), None)   # 2018 pages hold a stray empty link before some names
            if a is not None:
                name = clean(str(a))
                before = clean(str(p).split(str(a), 1)[0])
            else:   # a person without a profile link: 'Dr John Stavrakakis'
                m = re.match(r'^((?:(?:Associate|Assistant|Adjunct|Honorary|Conjoint|Senior Lecturer|Senior)\s+)*(?:Professor(?:\s+Emeritus)?|Lecturer|Dr|Mr|Ms|Mrs))\s+(\S.*)$', clean(str(p)))
                name, before = (m.group(2), m.group(1)) if m else ('', '')
            if not name or not before:
                continue
            out.append(dict(name_listed=name, titles=[before], homepage=None, division=division, profile=a['href'] if a is not None else None))
    return out


FORMATS['sydney_cs_school_staff'] = (sydney_cs_school_staff, re.compile(r'school-of-computer-science/school-staff|b-accordion__item'))


def sydney_it_tables(h):
    """University of Sydney School of Information Technologies 2016 (sydney.edu.au/engineering/it/about/people/{professors,assocprofessors,lecturers,index}.shtml):
    `table.tabledata_blue`, one row per person, the section in the table's header cell ('Professors', 'Associate Professors', 'Lecturers'; the index page
    uses a header row per post, 'Head of School'). Each person's first cell opens with an `<a name=...>` anchor, then `Name, Title<br>Chair or post`: the name
    may or may not be a link, and the lines may or may not sit in a <p>. Everything from the first paragraph boundary on (office, obfuscated e-mail, phone,
    research interests) is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for table in soup.select('table.tabledata_blue'):
        th = table.find('th')
        division = clean(str(th)) if th else 'Staff'
        for tr in table.find_all('tr'):
            td = tr.find('td')
            anchor = td.find('a', attrs={'name': True}) if td else None
            if anchor is None:
                continue
            seg = str(td).split(str(anchor), 1)[1] if str(anchor) in str(td) else ''
            cut = [m.start() for m in (re.search(r'</p>', seg, re.I), re.search(r'<p[ >]', seg, re.I)) if m]
            seg = seg[:min(cut)] if cut else seg
            lines = [clean(x) for x in re.split(r'<br\s*/?>', seg, flags=re.I)]
            lines = [x for x in lines if x]
            if not lines or ',' not in lines[0]:
                continue
            name, rest = [x.strip() for x in lines[0].split(',', 1)]
            titles = [x for x in [rest] + lines[1:] if x]
            link = re.search(r'href="([^"]+)"', seg)
            if name and titles:
                out.append(dict(name_listed=name, titles=titles, homepage=None, division=division, profile=link.group(1) if link else None))
    return out


FORMATS['sydney_it_tables'] = (sydney_it_tables, re.compile(r'class="tabledata_blue"'))


def sydney_it_staff_list(h):
    """University of Sydney School of Information Technologies late 2016-2017 (sydney.edu.au/engineering/it/about/people/list.php): the faculty CMS 'StaffList'
    module, `ul.academic-staff-list`, one `li > h2 letter` block per initial with a link per academic (`Wei BAO`, surname in capitals). The page prints no
    title, so `titles` is empty; the link is the faculty profile (`profile`)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for a in soup.select('ul.academic-staff-list ul a[href]'):
        printed = ' '.join(a.get_text(' ', strip=True).split())
        if printed:
            out.append(dict(name_listed=printed, quote_name=printed, titles=[], profile=a['href'], homepage=None, division=None))
    return out


FORMATS['sydney_it_staff_list'] = (sydney_it_staff_list, re.compile(r'academic-staff-list'))


def sydney_cs_any(h):
    """Dispatch for the Sydney CS slots: 2016 table pages, late 2016-2017 A-Z staff list, 2019-2022 accordion page."""
    if 'data-qa="profileStubLink"' in h:
        return sydney_profiles_group(h)
    if 'academic-staff-list' in h:
        return sydney_it_staff_list(h)
    if 'class="tabledata_blue"' in h:
        return sydney_it_tables(h)
    return sydney_cs_school_staff(h)


FORMATS['sydney_cs_any'] = (sydney_cs_any, re.compile(r'profileStubLink|academic-staff-list|class="tabledata_blue"|b-accordion__item'))


def sydney_profiles_group(h):
    """University of Sydney 'Research profiles' group experts list (profiles.sydney.edu.au/groups/177744/experts, the School of Computer Science group that the faculty
    academic-staff page redirects to from 2026): one `div[data-qa^="/"]` stub per person, `a[data-qa=profileStubLink]` the printed name with its honorific ('Associate
    Professor Wei Bao'), then `ul[aria-label=Positions] li.position` the position. The honorific is split off the name and kept, with the position, as titles. The `perPage=100`
    form of the URL holds the whole group in one page; the stock pager is client-side buttons, so `is_paged` is false for it."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for st in soup.select('div[data-qa^="/"]'):
        a = st.select_one('a[data-qa="profileStubLink"]')
        if a is None:
            continue
        printed = ' '.join(a.get_text(' ', strip=True).split())
        m = re.match(r'^((?:(?:Associate|Assistant|Adjunct|Emeritus|Conjoint|Clinical)\s+)?Professor|Dr|Mr|Ms|Mrs|Miss|Mx)\s+(\S.*)$', printed)
        honorific, name = (m.group(1), m.group(2)) if m else (None, printed)
        pos = st.select_one('ul[aria-label="Positions"] li[class*="position"]')
        position = ' '.join(pos.get_text(' ', strip=True).split()) if pos is not None else ''
        titles = [t for t in (honorific, position) if t]
        out.append(dict(name_listed=name, quote_name=printed, titles=titles, profile=a['href'], homepage=None, division=None))
    return out


FORMATS['sydney_profiles_group'] = (sydney_profiles_group, re.compile(r'data-qa="profileStubLink"'))


def uic_cs_profile_teaser(h):
    """UIC Computer Science WordPress directory 2019- (cs.uic.edu/faculty-staff/faculty/): one article.profile-teaser per person, one page, no pager.
    span._name link prints 'Last, First' (kept as quote_name; name_listed is 'First Last'), span._academic-title the title, div._department the unit.
    The phone/e-mail block (div._contact) is never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for art in soup.select('article.profile-teaser'):
        a = art.select_one('span._name a')
        t = art.select_one('span._academic-title')
        if a is None or t is None:
            continue
        printed = ' '.join(a.get_text(' ', strip=True).split())
        title = ' '.join(t.get_text(' ', strip=True).split())
        if ',' in printed:
            last, first = [x.strip() for x in printed.split(',', 1)]
            name = f'{first} {last}'.strip()
        else:
            name = printed
        d = art.select_one('div._department')
        dept = ' '.join(d.get_text(' ', strip=True).split()) if d else None
        if name and title:
            out.append(dict(name_listed=name, quote_name=printed, titles=[title], profile=(a.get('href') or '').strip() or None, homepage=None, division=dept,
                            quote_parts=[printed, title] + ([dept] if dept else [])))
    return out


FORMATS['uic_cs_profile_teaser'] = (uic_cs_profile_teaser, re.compile(r'<article class="profile-teaser'))


def yale_cpsc_table(h):
    """Yale Computer Science Drupal 7 site 2016-2025-04 (cpsc.yale.edu/people/faculty): one table, `td.views-field-name` per person. The name is the
    `a.username` link text; the cell text is `Name, degrees ... Joined Yale Faculty YYYY.` then <br>-separated lines: the title line (kept verbatim,
    one title), the postal address, the e-mail link and the phone (all dropped), then the 'Website' link (kept as the homepage). The whole faculty is on
    one page (an A-Z summary of /people/faculty/<letter> links is a filter, not a pager). From 2023 the picture is no longer linked; the profile is the name link."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for td in soup.select('td.views-field-name'):
        a = td.find('a', class_='username')
        if a is None:
            continue
        name = clean(a.get_text(' '))
        lines, cur = [], []
        for node in td.children:
            if getattr(node, 'name', None) == 'br':
                lines.append(clean(' '.join(cur)))
                cur = []
            elif getattr(node, 'name', None) is None:
                cur.append(str(node))
            elif node.name != 'a' or 'username' in (node.get('class') or []):
                cur.append(node.get_text(' '))
        lines.append(clean(' '.join(cur)))
        title = lines[1].replace('\xad', '') if len(lines) > 1 else ''
        if not name or not title:
            continue
        site = next((x['href'] for x in td.find_all('a', href=True) if x.get_text(strip=True) == 'Website'), None)
        out.append(dict(name_listed=name, titles=[title], homepage=site, profile=a['href']))
    return out


FORMATS['yale_cpsc_table'] = (yale_cpsc_table, re.compile(r'class="username"[^>]*>[^<]+</a>'))


def yale_engineering_cards(h):
    """Yale Engineering CS faculty (engineering.yale.edu/academic-study/departments/computer-science/faculty, 2025-04-): a Vue block fills the page in the
    browser, so only a RENDERED DOM carries people (the raw HTML holds an empty <faculty> tag). Each group is `<h2>` ('Primary Faculty', 'Secondary Faculty',
    'Instructional Faculty', 'Emeritus Faculty') followed by `a.faculty-department-item` cards: `h3` name, `h4` short title ('Professor'). The group is kept
    as `division`; the card link is the profile. Headshot, alt text and srcset are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for block in soup.select('div.facultyBlock'):
        for h2 in block.find_all('h2'):
            group = clean(h2.get_text(' '))
            grid = h2.find_parent('div', class_='bg-x-light-gray')
            grid = grid.find_next_sibling('div') if grid else None
            for a in (grid.select('a.faculty-department-item') if grid else []):
                name = a.find('h3')
                title = a.find('h4')
                name = clean(name.get_text(' ')) if name else ''
                title = clean(title.get_text(' ')) if title else ''
                if name and title:
                    out.append(dict(name_listed=name, titles=[title], homepage=None, profile=a.get('href'), division=group))
    return out


FORMATS['yale_engineering_cards'] = (yale_engineering_cards, re.compile(r'class="[^"]*\bfaculty-department-item\b'))


def _rice_text(node):
    return ' '.join(node.get_text(' ', strip=True).split()) if node is not None else ''


def rice_cs_ektron(h):
    """Rice CS 2016-2017 (cs.rice.edu/people/faculty, Ektron CMS): one `div.faculty` per person under h2 section headings (Department, Joint and Adjunct
    Faculty). Name = the strong link in div.name; titles = div.title then div.exttitle (the page's own words). The contact_info block is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for div in soup.select('div.faculty'):
        link = div.select_one('div.name strong a')
        name = _rice_text(link)
        if not name:
            continue
        titles = [t for t in (_rice_text(div.select_one('div.title')), _rice_text(div.select_one('div.exttitle'))) if t]
        head = div.find_previous('h2')
        out.append(dict(name_listed=name, titles=titles, homepage=link.get('href'), division=_rice_text(head), profile=None))
    return out


FORMATS['rice_cs_ektron'] = (rice_cs_ektron, re.compile(r'lvPeople_lblPeopleTitle|<div class="faculty">\s*<div class="photo">'))


def rice_cs_drupal7(h):
    """Rice CS 2018-2020 (cs.rice.edu/faculty, Drupal 7): under h3 sections, department faculty and part-time lecturers are `div.col-3` cards (h4 link,
    optional following p with the title; a card without one takes its section heading as the title); joint and adjunct faculty are `li` rows
    `<a><strong>Name</strong></a>, title`. The 'ACM Fellows' name list repeats people and is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h3 in soup.select('div.field-item h3'):
        section = _rice_text(h3)
        if re.search(r'fellows', section, re.I):
            continue
        for sib in h3.find_next_siblings():
            if sib.name == 'h3':
                break
            for card in sib.select('div.col-3') if sib.name == 'div' else []:
                link = card.select_one('h4 a')
                name = _rice_text(link)
                if not name:
                    continue
                p = card.find('p')
                title = _rice_text(p) if p else ''
                out.append(dict(name_listed=name, titles=[title or section], homepage=None, division=section, profile=link.get('href')))
            if sib.name == 'ul':
                for li in sib.find_all('li', recursive=False):
                    link = li.find('a')
                    name = _rice_text(link)
                    if not name:
                        continue
                    rest = _rice_text(li)
                    title = rest[len(name):].lstrip(' ,;').strip() if rest.startswith(name) else ''
                    out.append(dict(name_listed=name, titles=[title or section], homepage=None, division=section, profile=link.get('href')))
    return out


FORMATS['rice_cs_drupal7'] = (rice_cs_drupal7, re.compile(r'<h3>\s*Department Faculty</h3>'))


def rice_cs_profiles(h):
    """Rice CS 2020-09 on: the department page is an empty shell that scripts fill from profiles.rice.edu's JSON:API (`/jsonapi/node/profile`, filtered by
    the page's data-tags: 'Faculty, Computer Science', 'CS - Joint', 'CS - Adjunct'). The archived feed is parsed itself. Name = field_first_name + field_last_name,
    titles = the field_title entries; the group is the entry's own 'CS - Joint' / 'CS - Adjunct' tag, else Faculty. Contact fields are never read."""
    import json as _json
    try:
        data = _json.loads(h)
    except ValueError:
        return []
    if not isinstance(data, dict) or not isinstance(data.get('data'), list):
        return []
    tags = {i.get('id'): (i.get('attributes') or {}).get('name') for i in data.get('included') or [] if str(i.get('type', '')).startswith('taxonomy')}
    out = []
    for x in data['data']:
        if x.get('type') != 'node--profile':
            continue
        a = x.get('attributes') or {}
        name = ' '.join(' '.join(str(a.get(k) or '') for k in ('field_first_name', 'field_last_name')).split())
        if not name:
            continue
        titles = [' '.join(str(t).split()) for t in a.get('field_title') or [] if str(t).strip()]
        mine = {tags.get(r.get('id')) for r in ((x.get('relationships') or {}).get('field_tags') or {}).get('data') or []}
        group = next((g for g in ('CS - Joint', 'CS - Adjunct') if g in mine), 'Faculty')
        alias = (a.get('path') or {}).get('alias') if isinstance(a.get('path'), dict) else None
        out.append(dict(name_listed=name, titles=titles, homepage=None, division=group, profile=alias))
    return out


FORMATS['rice_cs_profiles'] = (rice_cs_profiles, re.compile(r'"type"\s*:\s*"node--profile"'))


def rice_cs_any(h):
    """Rice CS, all eras: Ektron `div.faculty` cards (2016-17), Drupal 7 col-3 cards and li rows (2018-20), the profiles.rice.edu JSON feed (2021-)."""
    if h.lstrip().startswith(('{', '[')):
        return rice_cs_profiles(h)
    if 'lvPeople_lblPeopleTitle' in h:
        return rice_cs_ektron(h)
    return rice_cs_drupal7(h)


FORMATS['rice_cs_any'] = (rice_cs_any, re.compile(r'"type"\s*:\s*"node--profile"|lvPeople_lblPeopleTitle|<h3>\s*Department Faculty</h3>'))


def rice_cs_rendered(h):
    """Rice CS 2026 (csweb.rice.edu/people/faculty, rendered DOM): `div.js-profiles` blocks keyed by data-tags ('Faculty, Computer Science', 'CS - Joint',
    'CS - Adjunct', 'CS - Emeritus'), one `div.card--bio` per person; name = div.card__title a, titles = the lines of p.body (split at <br>)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for block in soup.select('div.js-profiles'):
        tags = block.get('data-tags') or ''
        group = next((g for g in ('CS - Joint', 'CS - Adjunct', 'CS - Emeritus') if g in tags), 'Faculty')
        for card in block.select('div.card--bio'):
            link = card.select_one('div.card__title a.h6')
            name = _rice_text(link)
            if not name:
                continue
            body = card.select_one('p.body')
            titles = [' '.join(t.split()) for t in body.get_text('\n').split('\n') if t.strip()] if body else []
            out.append(dict(name_listed=name, titles=titles, homepage=None, division=group, profile=link.get('href')))
    return out


FORMATS['rice_cs_rendered'] = (rice_cs_rendered, re.compile(r'class="card card--bio"'))


_rice_cs_any_static = rice_cs_any


def rice_cs_any(h):  # noqa: F811  (extends the dispatch with the rendered 2026 DOM)
    return rice_cs_rendered(h) if 'card--bio' in h else _rice_cs_any_static(h)


FORMATS['rice_cs_any'] = (rice_cs_any, re.compile(r'"type"\s*:\s*"node--profile"|lvPeople_lblPeopleTitle|<h3>\s*Department Faculty</h3>|class="card card--bio"'))


# --- Simon Fraser University (sfu) ---------------------------------------------------------------------------------------------------------------------------
def _sfu_clean(t):
    return ' '.join((t or '').replace('\xa0', ' ').split())


def sfu_cs_text_h4(h):
    """SFU School of Computing Science 2016-2026 (www.sfu.ca/computing/people/faculty.html, from late 2024 www.sfu.ca/fas/computing/people/faculty.html): one
    `div.text` per person whose first <h4> reads 'Name, Title' (any further <h4> is a role line, e.g. 'Associate Director ...'); the 'Profile & Contact Information'
    link is the profile and 'Home Page' the homepage. Area, e-mail and phone lines are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for box in soup.select('div.text'):
        h4s = box.find_all('h4')
        link = box.find('a', string=re.compile(r'Profile'))
        if not h4s or link is None:
            continue
        first = _sfu_clean(h4s[0].get_text(' ', strip=True))
        name, sep, title = first.partition(',')
        name, title = name.strip(), title.strip()
        if not name:
            continue
        titles = ([title] if title else []) + [t for t in (_sfu_clean(x.get_text(' ', strip=True)) for x in h4s[1:]) if t]
        home = box.find('a', string=re.compile(r'Home\s*Page'))
        key = (name, link.get('href'))
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(name_listed=name, titles=titles, profile=link.get('href'), homepage=home.get('href') if home else None, division='Faculty',
                        quote_parts=[name] + titles))
    return out


FORMATS['sfu_cs_text_h4'] = (sfu_cs_text_h4, re.compile(r'Profile\s*(?:&amp;|&)\s*Contact Information'))


def sfu_clf_directory(h):
    """SFU Faculty of Applied Sciences / Science CLF directory (ENSC www.sfu.ca/fas/schools/engineering-science/faculty.html and STAT www.sfu.ca/stat-actsci/department/
    faculty/*.html, 2021-): div.clf-fdi, a.faculty-name ('Altman, Rachel', kept as printed) and span.position. The same markup is repeated inside an HTML comment
    ('old clf faculty directory item') which is ignored; phone, e-mail and office links are never read. `division` is the nearest preceding heading."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for item in soup.select('div.clf-fdi'):
        a = item.select_one('a.faculty-name')
        if a is None:
            continue
        name = _sfu_clean(a.get_text(' ', strip=True))
        pos = item.select_one('span.position')
        titles = [_sfu_clean(pos.get_text(' ', strip=True))] if pos and _sfu_clean(pos.get_text(' ', strip=True)) else []
        head = item.find_previous(['h2', 'h3'])
        division = _sfu_clean(head.get_text(' ', strip=True)) if head else 'Faculty'
        key = (name, a.get('href'))
        if not name or key in seen:
            continue
        seen.add(key)
        out.append(dict(name_listed=name, titles=titles, profile=a.get('href'), homepage=None, division=division, quote_parts=[name] + titles))
    return out


FORMATS['sfu_clf_directory'] = (sfu_clf_directory, re.compile(r'class="clf-fdi"'))


def sfu_ensc_old_rows(h):
    """SFU Engineering Science legacy site 2016-2021 (www.ensc.sfu.ca/people/faculty/): table rows with a thumbnail (images/faculty/thumb) and a cell whose first
    link is the person ('John C. Dill'); the rows are grouped under full-width heading cells ('Faculty', 'Professor Emeritus', 'Visiting, Associate, and Adjunct
    Professors'), kept as the title and division. Research-area text is never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out, group, seen = [], 'Faculty', set()
    for tr in soup.find_all('tr'):
        tds = tr.find_all('td', recursive=False)
        if len(tds) == 1 and tds[0].get('colspan') == '2':
            t = _sfu_clean(tds[0].get_text(' ', strip=True))
            if t and not t.startswith('Site by'):
                group = t
            continue
        if len(tds) != 2 or not tds[0].find('img', src=re.compile(r'faculty/thumb')):
            continue
        a = next((x for x in tds[1].find_all('a') if _sfu_clean(x.get_text(' ', strip=True))), None)
        if a is None:
            continue
        name = _sfu_clean(a.get_text(' ', strip=True))
        if name in seen:
            continue
        seen.add(name)
        out.append(dict(name_listed=name, titles=[group], profile=a.get('href'), homepage=None, division=group, quote_parts=[name, group]))
    return out


FORMATS['sfu_ensc_old_rows'] = (sfu_ensc_old_rows, re.compile(r'images/faculty/thumb/'))


def sfu_ensc_any(h):
    """Dispatch for the one ENSC slot: the legacy 2016-2021 table or the 2024- CLF directory."""
    return sfu_clf_directory(h) if 'clf-fdi' in h else sfu_ensc_old_rows(h)


FORMATS['sfu_ensc_any'] = (sfu_ensc_any, re.compile(r'class="clf-fdi"|images/faculty/thumb/'))


def sfu_stat_tables(h):
    """SFU Statistics and Actuarial Science legacy site 2016-2021 (www.stat.sfu.ca/people/faculty.html): tables headed by a <th> ('Faculty', 'Limited Term',
    'Emeritus Faculty', 'Associate Faculty', 'Visiting Professor'); the name is in the first cell ('Altman, Rachel'), the table's own heading is the title and
    division. The research-area, e-mail, phone and office columns are never read; filler rows (non-breaking spaces) are skipped."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for table in soup.find_all('table'):
        th = table.find('th')
        if th is None:
            continue
        group = _sfu_clean(th.get_text(' ', strip=True))
        if group in ('', 'NAME', 'Name'):
            prev = table.find_previous(['h3', 'h4'])
            group = _sfu_clean(prev.get_text(' ', strip=True)) if prev else 'Faculty'
        for tr in table.find_all('tr'):
            td = tr.find('td')
            if td is None:
                continue
            a = td.find('a', href=True)
            name = _sfu_clean(td.find('a').get_text(' ', strip=True) if td.find('a') and _sfu_clean(td.find('a').get_text(' ', strip=True)) else td.get_text(' ', strip=True))
            if not name or ',' not in name or (name, group) in seen:
                continue
            seen.add((name, group))
            out.append(dict(name_listed=name, titles=[group], profile=None, homepage=a.get('href') if a else None, division=group, quote_parts=[name, group]))
    return out


FORMATS['sfu_stat_tables'] = (sfu_stat_tables, re.compile(r'<th[^>]*>\s*(?:<h3>)?\s*(?:Faculty|NAME)'))


def sfu_stat_any(h):
    """Dispatch for the one STAT slot: the 2016-2021 tables or the 2021- CLF directory."""
    return sfu_clf_directory(h) if 'clf-fdi' in h else sfu_stat_tables(h)


FORMATS['sfu_stat_any'] = (sfu_stat_any, re.compile(r'class="clf-fdi"|<th[^>]*>\s*(?:<h3>)?\s*(?:Faculty|NAME)'))


def sfu_siat_any(h):
    """SFU School of Interactive Arts and Technology faculty pages, three markups: 2016-2018 (people/faculty.html) `ul.isotope` items with a .profile paragraph
    (strong name, then the title as the first text line after <br>); 2019-2021 `div.profile-item` (h2.profile-item-info-name, h3.profile-item-info-position);
    2021- a `div.text` holding <h3><a>Name</a></h3> and one or more <h5> titles. E-mail, phone and office lines are never read. `division` is the page's <h1>."""
    soup = BeautifulSoup(h, 'html.parser')
    h1 = soup.find('h1')
    division = _sfu_clean(h1.get_text(' ', strip=True)) if h1 else 'Faculty'
    out, seen = [], set()

    def add(name, titles, profile):
        name = _sfu_clean(name)
        if name and (name, profile) not in seen:
            seen.add((name, profile))
            out.append(dict(name_listed=name, titles=titles, profile=profile, homepage=None, division=division, quote_parts=[name] + titles))

    for li in soup.select('ul.isotope li'):
        strong = li.select_one('div.profile strong')
        p = li.select_one('div.profile p')
        if strong is None or p is None:
            continue
        lines = [_sfu_clean(x) for x in p.get_text('\n').split('\n')]
        lines = [x for x in lines if x and not re.match(r'(Email|Phone|Office)\b', x)]
        title = [x for x in lines if x != _sfu_clean(strong.get_text(' ', strip=True))][:1]
        a = strong.find_parent('a')
        add(strong.get_text(' ', strip=True), title, a.get('href') if a else None)
    for item in soup.select('div.profile-item'):
        nm = item.select_one('.profile-item-info-name')
        pos = item.select_one('.profile-item-info-position')
        a = item.select_one('a.profile-item-link')
        if nm is not None:
            add(nm.get_text(' ', strip=True), [_sfu_clean(pos.get_text(' ', strip=True))] if pos and _sfu_clean(pos.get_text(' ', strip=True)) else [], a.get('href') if a else None)
    for box in soup.select('div.text'):
        h3 = box.find('h3', recursive=False) or (box.find('div', recursive=False) and box.find('div', recursive=False).find('h3', recursive=False))
        if h3 is None or h3.find('a') is None or '/siat/people/' not in (h3.find('a').get('href') or ''):
            continue
        titles = [t for t in (_sfu_clean(x.get_text(' ', strip=True)) for x in h3.find_next_siblings('h5')) if t]
        add(h3.get_text(' ', strip=True), titles, h3.find('a').get('href'))
    return out


FORMATS['sfu_siat_any'] = (sfu_siat_any, re.compile(r'class="custom isotope"|profile-item-info-name|/siat/people/[a-z-]+/[a-z-]+\.html">[^<]+</a></h3>'))


def sfu_cs_any(h):
    """Dispatch for the one CS slot: the 2016-2024 `div.text` h4 page or, from the 2024-12 move to /fas/computing/, the CLF directory."""
    return sfu_clf_directory(h) if 'clf-fdi' in h else sfu_cs_text_h4(h)


FORMATS['sfu_cs_any'] = (sfu_cs_any, re.compile(r'class="clf-fdi"|Profile\s*(?:&amp;|&)\s*Contact Information'))


def sfu_ensc_people_text(h):
    """SFU Engineering Science 2016-2024-10 (www.sfu.ca/engineering/faculty-and-staff/faculty.html): one `div.text` per person with <h4><a>Name</a></h4> and a
    <p><b>Title</b> line (research area, e-mail and phone follow and are never read). `division` is the nearest preceding <h2>/<h3>, else 'Faculty'."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for box in soup.select('div.text'):
        h4 = box.find('h4', recursive=False)
        a = h4.find('a', href=True) if h4 else None
        b = box.select_one('p > b')
        if a is None or '/engineering/faculty-and-staff/faculty/' not in a['href']:
            continue
        name = _sfu_clean(''.join(x.get_text() for x in h4.find_all('a', href=True)))  # a name is sometimes split over two links ('P' + 'ierre Lane')
        titles = [_sfu_clean(b.get_text(' ', strip=True))] if b and _sfu_clean(b.get_text(' ', strip=True)) else []
        division = next((t for t in (_sfu_clean(x.get_text(' ', strip=True)) for x in box.find_all_previous(['h2', 'h3'])) if t), 'Faculty')
        if not name or (name, a['href']) in seen:
            continue
        seen.add((name, a['href']))
        out.append(dict(name_listed=name, titles=titles, profile=a['href'], homepage=None, division=division, quote_parts=[name] + titles))
    return out


FORMATS['sfu_ensc_people_text'] = (sfu_ensc_people_text, re.compile(r'<h4><a href="/engineering/faculty-and-staff/faculty/'))


def sfu_ensc_any2(h):
    """Dispatch for the ENSC slot: the 2016-2024-10 people-text page or, from 2024-11, the CLF directory."""
    return sfu_clf_directory(h) if 'clf-fdi' in h else sfu_ensc_people_text(h)


FORMATS['sfu_ensc_any2'] = (sfu_ensc_any2, re.compile(r'class="clf-fdi"|<h4><a href="/engineering/faculty-and-staff/faculty/'))


_TUDA_TITLE_TOKEN = re.compile(r'^(?:Prof\.?|Professor|Dr\.?|Dr\.-?|Dr\.?-?Ing\.?|-?\s*Ing\.?|Ph\.?|D\.|Ph\.?D\.?|techn\.?|rer\.?|nat\.?|phil\.?|sc\.?|h\.c\.?|mult\.?|E\.h\.?|Hon\.?|i\.R\.?|em\.?|PD|apl\.?|†|-)[,;]?$')


def _tuda_split_name(text):
    """'Family , Prof. Dr.- Ing. Dr. h.c. mult., Dr. E.h., Hon. Prof. mult. José Luis' (TU Darmstadt FB 20 2016-17 list) -> ('José Luis Family', [leading titles, trailing degrees]).
    The page prints the family name first, then the title tokens, then the given names, then any trailing degrees ('Prof. Jan , Ph. D.'); each title segment is a
    verbatim run of the page."""
    family, _, rest = text.partition(',')
    given, lead, trail, tail = [], [], [], False
    for tok in rest.replace(' ,', ',').split():
        if tail or tok == '†':
            trail.append(tok)
        elif _TUDA_TITLE_TOKEN.match(tok) and not given:
            lead.append(tok)
        elif tok.endswith(','):   # a comma after the given names starts trailing degrees
            given.append(tok.rstrip(','))
            tail = True
        else:
            given.append(tok)
    segs = [' '.join(x) for x in (lead, trail) if x]
    return ' '.join(given + [' '.join(family.split())]).strip(), segs


def tudarmstadt_inf_prof_lists(h):
    """TU Darmstadt Fachbereich Informatik 2016-17 TYPO3 site (www.informatik.tu-darmstadt.de/de/fachbereich/professuren-und-gruppenleitungen/): one
    div.csc-default per category (h2: Professuren, Honorarprofessoren, Emeriti und Professoren im Ruhestand, ...; kept as `division`), each li an italic
    'Family, Prof. Dr. Given' line followed by the group (<br>) and notes; everything from the first <br> on (group, institute heads) is dropped. The quote is the
    printed line plus the category heading."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for block in soup.select('div.csc-default'):
        head = block.select_one('h2')
        if head is None:
            continue
        section = ' '.join(head.get_text(' ', strip=True).split())
        for li in block.select('li'):
            parts = []
            for node in li.descendants:
                if getattr(node, 'name', None) == 'br':
                    break
                if isinstance(node, str):
                    parts.append(str(node))
            printed = ' '.join(''.join(parts).split())
            note = re.findall(r'\(([^()]*)\)', printed)
            text = ' '.join(re.sub(r'\([^()]*\)', ' ', printed).split())
            if ',' not in text:
                continue
            name, segs = _tuda_split_name(text)
            a = li.find('a', href=True)
            if name:
                out.append(dict(name_listed=name, titles=segs + [section] + note, homepage=a['href'].strip() if a else None, division=section, profile=None,
                                quote_name=printed, quote_parts=[printed, section]))
    return out


FORMATS['tudarmstadt_inf_prof_lists'] = (tudarmstadt_inf_prof_lists, re.compile(r'class="csc-default"'))


def _tuda_person_row(tr, section):
    pre = tr.select_one('[itemprop="honorificPrefix"]')
    nm = tr.select_one('[itemprop="name"]')
    if nm is None:
        return None
    printed_name = ' '.join(nm.get_text(' ', strip=True).split())
    strong = nm.find('strong')
    prefix = ' '.join(pre.get_text(' ', strip=True).split()) if pre else ''
    if strong is not None:
        family, _, extra = ' '.join(strong.get_text(' ', strip=True).split()).partition(',')
        given = ' '.join(nm.get_text(' ', strip=True).split())[:-len(' '.join(strong.get_text(' ', strip=True).split()))].strip()
        name = ' '.join((given + ' ' + family.strip()).split())
    else:
        name, _, extra = ' '.join(nm.get_text(' ', strip=True).split()).partition(',')
    dagger = ' †' if '†' in name else ''
    name = name.replace('†', '')
    titles = [t for t in (prefix, extra.strip(), dagger.strip(), section) if t]
    a = tr.find('a', itemprop='url') or tr.find('a', href=True)
    return dict(name_listed=name.strip(), quote_name=printed_name, titles=titles,
                homepage=a['href'].strip() if a else None, division=section or None, profile=None,
                quote_parts=[printed_name] + ([prefix] if prefix else []) + ([section] if section else []))


def tudarmstadt_inf_kontaktliste(h):
    """TU Darmstadt Fachbereich Informatik 2019-2020 Professuren und Gruppenleitungen (fb20/organisation_fb20/professuren_und_gruppenleitungen/): table.kontaktliste
    with tr.zwischenueberschrift_2 category rows (Professuren, Honorarprofessuren, Emeriti, ...; `division`) and one tr[itemtype=Person] per person: honorificPrefix
    ('Prof. Dr.'), name ('Christian <strong>Bischof, Ph.D.</strong>'), working area (dropped)."""
    soup = BeautifulSoup(h, 'html.parser')
    out, section = [], ''
    for tr in soup.select('table.kontaktliste tr'):
        if 'zwischenueberschrift_2' in (tr.get('class') or []) or 'zwischenueberschrift_3' in (tr.get('class') or []):
            section = ' '.join(tr.get_text(' ', strip=True).split())
        elif tr.get('itemtype'):
            row = _tuda_person_row(tr, section)
            if row and row['name_listed']:
                out.append(row)
    return out


FORMATS['tudarmstadt_inf_kontaktliste'] = (tudarmstadt_inf_kontaktliste, re.compile(r'zwischenueberschrift_2'))


def tudarmstadt_inf_az_list(h):
    """TU Darmstadt Fachbereich Informatik 2021-04 to 2026 (fb20/organisation_fb20/professuren_und_gruppenleitungen/ and, from 2025-03, fb20/professuren_und_gruppenleitungen/):
    one alphabetical table#A-Z (tbody.sublist per initial) of tr#contact_N rows: honorificPrefix, name ('Sebastian Faust, Ph.D.'), working area (dropped). No category rows,
    so the only title is the printed prefix. The Dekan contact block below the table is not a row of it."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('tr[id^="contact_"]'):
        row = _tuda_person_row(tr, '')
        if row and row['name_listed']:
            out.append(row)
    return out


FORMATS['tudarmstadt_inf_az_list'] = (tudarmstadt_inf_az_list, re.compile(r'<tr id="contact_'))


def tudarmstadt_inf_any(h):
    """TU Darmstadt FB 20 professors page across its three templates (2016-17 TYPO3 lists, 2019-20 kontaktliste table, 2021- A-Z table)."""
    return tudarmstadt_inf_az_list(h) or tudarmstadt_inf_kontaktliste(h) or tudarmstadt_inf_prof_lists(h)


FORMATS['tudarmstadt_inf_any'] = (tudarmstadt_inf_any, re.compile(r'<tr id="contact_|zwischenueberschrift_2|class="csc-default"'))


def tudarmstadt_inf_personen_professors(h):
    """TU Darmstadt Fachbereich Informatik 2016-17 staff directory (www.informatik.tu-darmstadt.de/de/fachbereich/personen/): an A-Z list of EVERY person of the
    department (professors, staff, doctoral students; one entry per group, so a person can repeat). Only entries whose printed title names a professorship are kept
    (a dt reading 'Family, Given (Prof. Dr. rer. nat.)' in 2016, 'Family, Prof. Dr.-Ing. Given' in 2017). The directory has no categories, so a year read from
    it is a PARTIAL roster (professors, with no Emeriti/Honorar split). Rooms, e-mail, telephone, fax and the group are dropped; each person is returned once."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for dt in soup.select('dt'):
        strong = dt.find('strong')
        if strong is None:
            continue
        printed = ' '.join(dt.get_text('').split())   # nodes joined without a space, as the stored page text reads ('Bender, Jan (Prof. Dr.)')
        if 'Prof' not in printed:
            continue
        paren = re.search(r'\(([^()]*Prof[^()]*)\)', printed)
        if paren:
            family = ' '.join(strong.get_text(' ', strip=True).split()).rstrip(',').strip()
            given = ' '.join(printed[printed.index(',') + 1:paren.start()].split())
            name, segs = (given + ' ' + family).strip(), [paren.group(1).strip()]
        else:
            name, segs = _tuda_split_name(printed)
        if not name or name in seen or not segs:
            continue
        seen.add(name)
        a = dt.find('a', href=True)
        out.append(dict(name_listed=name, titles=segs, homepage=a['href'].strip() if a else None, division=None, profile=None,
                        quote_name=printed, quote_parts=[printed]))
    return out


FORMATS['tudarmstadt_inf_personen_professors'] = (tudarmstadt_inf_personen_professors, re.compile(r'(?!)'))


_RICE_GA_DROP = re.compile(r'postdoc|research scientist|programmer|staff|research associate', re.I)


def rice_ga_catalog(h):
    """Rice General Announcements (ga.rice.edu, CourseLeaf; one edition per academic year, the edition printed in the page, e.g. 2017-2018) department page
    .../engineering/computer-science/: in div#facultytextcontainer each `h2` is a rank heading (Chair, Professors, Lecturers, Professors, Joint Appointments,
    Adjunct Professors, ...) followed by a `p` whose lines (split at <br>) are the names. Title = the heading; division = Joint / Adjunct / Faculty.
    Postdoctoral associates and research scientists/programmers are dropped. The quote is the name and the heading it sits under."""
    soup = BeautifulSoup(h, 'html.parser')
    box = soup.select_one('#facultytextcontainer')
    out = []
    if box is None:
        return out
    title = None
    for el in box.find_all(['h2', 'p']):
        strong = el.find('strong') if el.name == 'p' else None
        if el.name == 'h2' or (strong is not None and not el.find('br') and _rice_text(el) == _rice_text(strong)):
            title = _rice_text(el)      # a rank heading; some editions print one as <p><strong> instead of h2
            continue
        if not title or _RICE_GA_DROP.search(title):
            continue
        group = 'Joint' if re.search(r'joint', title, re.I) else 'Adjunct' if re.search(r'adjunct', title, re.I) else 'Faculty'
        for line in el.get_text('\n').split('\n'):
            name = ' '.join(line.split())
            if name:
                out.append(dict(name_listed=name, titles=[title], homepage=None, division=group, profile=None, quote_parts=[name, title]))
    return out


FORMATS['rice_ga_catalog'] = (rice_ga_catalog, re.compile(r'id="facultytextcontainer"'))


_CITYU_HONORIFIC = re.compile(r'^(?:Prof|Professor|Dr|Mr|Ms|Mrs|Miss)\.?\s+(\S.*)$')


def _cityu_person(printed, titles, profile):
    m = _CITYU_HONORIFIC.match(printed)
    return dict(name_listed=m.group(1) if m else printed, quote_name=printed, titles=[t for t in titles if t],
                profile=profile, homepage=None, division=None)


def cityu_cs_old(h):
    """CityU Department of Computer Science 2016-2022-01 (www.cs.cityu.edu.hk/people/academic_staff.html): one table cell per person inside div.cityu-staff-info,
    `<h2><a>Prof KWONG, Tak Wu Sam  <Chinese name></a></h2>` (the name as printed, honorific split off), div.cityu-staff-qualification (degrees, dropped), then a
    second `<h2>` with the position ('Head & Professor'). Email, phone and photo are dropped. Single page, no pager."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for info in soup.select('div.cityu-staff-info'):
        for td in info.find_all('td'):
            h2s = td.find_all('h2', recursive=False)
            if len(h2s) < 2 or h2s[0].find('a') is None:
                continue
            a = h2s[0].find('a')
            printed = ' '.join(a.get_text(' ', strip=True).split())
            pos = ' '.join(h2s[1].get_text(' ', strip=True).split())
            out.append(_cityu_person(printed, [pos], a.get('href')))
    return out


FORMATS['cityu_cs_old'] = (cityu_cs_old, re.compile(r'cityu-staff-qualification'))


def cityu_cs_cards(h):
    """CityU Department of Computer Science 2022-02- (www.cs.cityu.edu.hk/people/academic-staff, Drupal): article.person-card, div.name ('Prof JIA, Xiaohua 賈小華'),
    div.study (degrees, dropped), div.position ('Head & Chair Professor of Computer Science'); the scholars-profile link labelled Profile is kept as `profile`, the mailto
    link is dropped. Single page (no pager)."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('article.person-card'):
        nm = card.select_one('div.name')
        if nm is None:
            continue
        pos = card.select_one('div.position')
        prof = None
        for a in card.select('a[href]'):
            if a['href'].startswith('http') and 'Profile' in a.get_text(' ', strip=True):
                prof = a['href']
        out.append(_cityu_person(' '.join(nm.get_text(' ', strip=True).split()),
                                 [' '.join(pos.get_text(' ', strip=True).split())] if pos else [], prof))
    return out


FORMATS['cityu_cs_cards'] = (cityu_cs_cards, re.compile(r'article class="person-card'))


def cityu_cs_any(h):
    """Dispatch for the CS slot: old table pages (2016-2022-01) or Drupal person cards (2022-02-)."""
    return cityu_cs_cards(h) if 'article class="person-card' in h else cityu_cs_old(h)


FORMATS['cityu_cs_any'] = (cityu_cs_any, re.compile(r'cityu-staff-qualification|article class="person-card'))


def uic_catalog_faculty_cs(h):
    """UIC undergraduate catalog 'Faculty List' (catalog.uic.edu/ucat/the-university/faculty/), 2016-2017 captures: one page for the whole university, an <h3> per
    department, then one <p> of `<strong>Name</strong> degree line<br/>` rows. Only the `Department of Computer Science` section is read. The catalog gives no
    academic titles (names and degrees only), so titles stay empty except for a printed '(Emeritus)'; the degree line is kept as the quote."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.find_all('h3'):
        if clean(head.get_text(' ')) != 'Department of Computer Science':
            continue
        for p in head.find_next_siblings():
            if p.name == 'h3':
                break
            for strong in p.find_all('strong'):
                name = clean(strong.get_text(' '))
                rest = clean(strong.next_sibling) if strong.next_sibling is not None and isinstance(strong.next_sibling, str) else ''
                if name:
                    out.append(dict(name_listed=name, quote_name=name, titles=['Emeritus'] if 'emerit' in rest.lower() else [], profile=None, homepage=None,
                                    division='Department of Computer Science', quote_parts=[name] + ([rest] if rest else [])))
    return out


FORMATS['uic_catalog_faculty_cs'] = (uic_catalog_faculty_cs, re.compile(r'<h3>Department of Computer Science</h3>'))


def yale_ycps_faculty(h):
    """Yale College Programs of Study, Computer Science (catalog.yale.edu/ycps/subjects-of-instruction/computer-science/, one edition per academic year;
    the edition is printed in the page: footer copyright or 'Yale College Programs of Study 2026-2027'). The `FACULTY OF THE DEPARTMENT OF COMPUTER SCIENCE`
    heading is followed by one `<p><strong>Rank </strong>Name, Name (<em>Emeritus</em>), ...</p>` per rank, ending at the first paragraph without a bold rank
    (the footnote lines). Titles are the printed rank, singularised ('Professors' -> 'Professor'), plus a printed `(Emeritus|Visiting|Chair...)` qualifier.
    A leading '*' (secondary appointment, primary elsewhere) or dagger (joint appointment) is kept in `division`, not in the name. A parenthesis that is
    not a role word ('Xiuye (Sue) Chen') stays in the name."""
    soup = BeautifulSoup(h, 'html.parser')
    head = next((x for x in soup.find_all(['h4', 'h3', 'h2']) if re.search(r'faculty of the department of computer science', x.get_text(' '), re.I)), None)
    if head is None:
        return []
    out = []
    role = re.compile(r'^(?:emerit\w+|visiting|chair|acting\b.*|adjunct|associate chair|director\b.*)$', re.I)
    for p in head.find_next_siblings():
        if p.name != 'p':
            if p.name in ('h2', 'h3', 'h4', 'div'):
                break
            continue
        strong = p.find('strong')
        if strong is None:
            break
        rank = re.sub(r'\s+', ' ', strong.get_text(' ')).strip()
        if not rank or not re.match(r'[A-Z]', rank) or rank.startswith('A '):
            break
        title = rank if rank.endswith('ss') else re.sub(r's$', '', rank)
        strong.extract()
        text = clean(p.get_text(' ')).replace(' )', ')').replace('( ', '(')
        items, depth, cur = [], 0, ''
        for ch in text:
            depth += (ch == '(') - (ch == ')')
            if ch == ',' and depth == 0:
                items.append(cur)
                cur = ''
            else:
                cur += ch
        items.append(cur)
        for item in items:
            item = item.strip()
            mark = ''
            while item[:1] in ('*', '†', '‡'):
                mark += item[0]
                item = item[1:].strip()
            quals = []
            for m in list(re.finditer(r'\(([^()]*)\)', item)):
                if role.match(m.group(1).strip()):
                    quals.append(m.group(1).strip())
            for q in quals:
                item = item.replace('(' + q + ')', '')
            name = clean(item)
            if not name or len(name.split()) < 2:
                continue
            division = 'secondary appointment' if '*' in mark else ('joint appointment' if '†' in mark else None)
            out.append(dict(name_listed=name, titles=[' '.join([title] + quals) if quals else title], homepage=None, profile=None, division=division))
    return out


FORMATS['yale_ycps_faculty'] = (yale_ycps_faculty, re.compile(r'FACULTY OF THE DEPARTMENT OF COMPUTER SCIENCE', re.I))


_UBC_CS_LANDING_DROP = re.compile(r'staff|postdoc|researchers?$', re.I)


def ubc_cs_people_landing(h):
    """UBC CS 2016 H2 people landing page (cs.ubc.ca/our-department/people, capture 2016-07-30): the same views tables as the faculty page, one table per
    caption (Faculty, Adjunct Professor & Affiliates, Lecturer, Associate Member, Professor Emeriti, Sessional Lecturer) plus Admin Staff, Tech Staff, Research Staff,
    Postdoctoral Research Fellow and Researchers tables, which are dropped (the faculty page never lists them)."""
    return [e for e in ubc_cs_views_table(h) if not _UBC_CS_LANDING_DROP.search(e.get('division') or '')]


FORMATS['ubc_cs_people_landing'] = (ubc_cs_people_landing, re.compile(r'(?!)'))


def ncsu_faculty_cards(h):
    """NC State named cards; students, staff and postdocs never become faculty."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for card in soup.select('.person-card__info-container, .staff-list'):
        name = card.select_one('a.name[href], .faculty-list-name')
        title = card.select_one('p.title, .faculty-list-title')
        if not name or not title:
            continue
        shown, role = clean(str(name)), clean(str(title))
        if re.search(r'student|postdoc|business manager|administrative assistant', role, re.I):
            continue
        heading = card.find_previous(['h2', 'h3'])
        context = clean(str(heading)) if heading else ''
        faculty_context = bool(re.search(r'\bfaculty\b', context, re.I) and not re.search(r'staff|student|postdoc', context, re.I))
        ranked = bool(re.search(r'professor|lecturer|^(?:emeritus\s+)?faculty$|research scientist', role, re.I))
        if not ranked and not faculty_context:
            continue
        link = name if name.name == 'a' else name.find_parent('a', href=True)
        ident = (shown, role, link.get('href') if link else None)
        if ident in seen:
            continue
        seen.add(ident)
        titles = [role] if ranked else [role, context]
        out.append(dict(name_listed=shown, titles=titles, homepage=None, division=context or None,
                        **({'quote_parts': [shown, *titles]} if not ranked else {}),
                        **({'profile': link['href']} if link else {})))
    return out


def brown_cs_faculty(h):
    """Brown CS role sections; keep emeritus context and exclude the postdocs."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    # Some originals have malformed nested lists; each printed name still has
    # its own id-bearing card even after html.parser repairs the outer lists.
    for name in soup.select('#content .profile-name'):
        card = name.find_parent('li', id=True)
        if card is None:
            continue
        heading = name.find_previous('h2', class_='role-heading')
        division = clean(str(heading)) if heading else ''
        if re.search(r'post\s*doc|student|staff', division, re.I):
            continue
        role = card.select_one('.profile-title')
        if not role:
            continue
        shown, title = clean(str(name)), clean(str(role))
        if not re.search(r'professor|lecturer|^(?:emeritus\s+)?faculty$', title, re.I):
            continue
        titles = [title]
        if division.lower() == 'emeritus' and not re.search(r'emerit', title, re.I):
            titles.append(division)
        links = card.select('.profile-link a[href]')
        profile = next((a['href'] for a in links if clean(str(a)) == 'Profile'), None)
        home = next((a['href'] for a in links if clean(str(a)) == 'Home Page'), None)
        out.append(dict(name_listed=shown, titles=titles, homepage=home, profile=profile,
                        division=division, quote_parts=[shown, *titles]))
    return out


def brown_people_faculty(h):
    """Brown APMA/DSI named people cards with explicitly stated faculty titles."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.people_item'):
        name = card.select_one('.people_item_name a[href]')
        role = card.select_one('.people_item_title')
        if not name or not role:
            continue
        title = clean(str(role))
        if re.search(r'student|postdoc|business manager|administrative assistant', title, re.I):
            continue
        heading = card.find_previous('h2')
        context = clean(str(heading)) if heading else ''
        faculty_context = bool(re.search(r'faculty|professors', context, re.I) and not re.search(r'staff|student|postdoc', context, re.I))
        ranked = bool(re.search(r'professor|lecturer|^(?:emeritus\s+)?faculty$', title, re.I))
        if not ranked and not faculty_context:
            continue
        shown = clean(str(name))
        titles = [title] if ranked else [title, context]
        out.append(dict(name_listed=shown, titles=titles, profile=name['href'], homepage=None, division=context or None,
                        quote_parts=[shown, *titles]))
    return out


def cispa_faculty_section(h):
    """Faculty and research group leaders; neither section invents a professor rank."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for group in soup.select('.people-headline'):
        title = group.find(['h2', 'h3', 'h4'])
        section = clean(str(title)) if title else ''
        if section not in {'Faculty', 'Senior Researcher & Research Group Leader'}:
            continue
        cards = group.find_next_sibling()
        if cards is None:
            continue
        for card in cards.select('.contact-body'):
            name = card.select_one('.contact-title')
            link = card.select_one('a.contact-contact[href]')
            if name and link:
                shown = clean(str(name))
                out.append(dict(name_listed=shown, titles=[section], profile=link['href'], homepage=None,
                                division=section, quote_parts=[shown, section]))
    return out


def polyu_legacy_academic_cards(soup):
    """Retained COMP staff-post cards (2016–2021), with the role before the name."""
    out = []
    for card in soup.select('li.staff-post-inner'):
        info = card.select_one('.staff-info')
        if info is None:
            continue
        name = info.select_one('a.name-link[href]')
        role = info.select_one('p > strong')
        if name is None or role is None:
            continue
        shown, title = clean(str(name)), clean(str(role))
        if not shown or not title:
            continue
        home = card.select_one('.website-icon a[href]')
        out.append(dict(name_listed=re.sub(r'^(?:Prof\.?|Dr\.?)\s+', '', shown),
                        quote_name=shown, titles=[title], profile=name['href'],
                        homepage=home['href'] if home else None, division=None,
                        quote=f'{title} {shown}'))
    return out


def polyu_academic_cards(h):
    """PolyU named academic cards, including retained legacy COMP staff-post cards."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('.ppl-detail-blk__main'):
        name, role = card.select_one('.ppl-detail-blk__name'), card.select_one('.ppl-detail-blk__title')
        if not name or not role:
            continue
        shown, title = clean(str(name)), clean(str(role))
        link = name.find_parent('a', href=True)
        home = next((a['href'] for a in card.select('a[href]') if clean(str(a)) == 'Personal Website'), None)
        out.append(dict(name_listed=re.sub(r'^(?:Prof\.?|Dr\.?)\s+', '', shown), quote_name=shown,
                        titles=[title], homepage=home, division=None, **({'profile': link['href']} if link else {})))
    return out or polyu_legacy_academic_cards(soup)


# Explicit formats avoid broad existing detectors stealing unrelated pages.
FORMATS['ncsu_faculty_cards'] = (ncsu_faculty_cards, re.compile(r'(?!)'))
FORMATS['brown_cs_faculty'] = (brown_cs_faculty, re.compile(r'(?!)'))
FORMATS['brown_people_faculty'] = (brown_people_faculty, re.compile(r'(?!)'))
FORMATS['cispa_faculty_section'] = (cispa_faculty_section, re.compile(r'(?!)'))
FORMATS['polyu_academic_cards'] = (polyu_academic_cards, re.compile(r'(?!)'))


def gmu_cs_adjunct_table(h):
    """GMU CS 2016-2021 /directory/adjunct-faculty/: a page of its own with a plain two-column table (name, 'Email' link; the link is never kept) under the
    page heading 'Adjunct Faculty'. Later captures of the page that use the /directory/ person cards are read by gmu_cs_directory."""
    if re.search(r'class="jobtitle"', h):
        return gmu_cs_directory(h)
    soup = BeautifulSoup(h, 'html.parser')
    head = soup.select_one('#breadcrumb-header h2.title')
    section = ' '.join(head.get_text(' ', strip=True).split()) if head else ''
    if not re.fullmatch(r'adjunct faculty', section, re.I):
        return []
    out = []
    for tr in soup.select('#page-article table tr'):
        td = tr.find('td')
        name = ' '.join(td.get_text(' ', strip=True).split()) if td else ''
        if name and name.lower() != 'email' and '@' not in name:
            out.append(dict(name_listed=name, titles=[section], homepage=None, division=section, profile=None))
    return out


FORMATS['gmu_cs_adjunct_table'] = (gmu_cs_adjunct_table, re.compile(r'<h2 class="title">\s*Adjunct Faculty\s*</h2>|class="jobtitle"'))


def ucsc_baskin_cards_truncated(h):
    """The engineering.ucsc.edu cards page read from a body the archive itself cut at 1 MiB (2023-03-25: no closing </html>, ends mid-alphabet at 47 of about 70 people).
    `ucsc_baskin_cards` rejects such a body; this reads the cards that are whole, drops a last card that the cut may have split, and is used only by a slot that covers a
    half-year with no complete capture. The people are a PARTIAL roster (flagged by the slot and the charter's listing_gaps), never a complete one."""
    if '</html>' in h.lower():
        return ucsc_baskin_cards(h)
    cut = h.rfind('<div class="section-item')
    if cut > 0:
        h = h[:cut]   # the last card may be split mid-field: drop it, keep every whole card before it
    return ucsc_baskin_cards(h + '</html>')


FORMATS['ucsc_baskin_cards_truncated'] = (ucsc_baskin_cards_truncated, re.compile(r'<h2[^>]*id="faculty"'))


# ---- Fudan CS (fudan) gap pass 2026-12-10: the Webplus teacher feed behind the JavaScript roster pages ----
def fudan_cs_wp3_teacherhome(h):
    """Fudan CS 在职教师 feed (cs.fudan.edu.cn/_wp3services/generalQuery?queryObj=teacherHome, the JSON the 2025 JavaScript roster pages load; one archived GET copy
    of 2025-08-31): `{"total":N,"data":[{"title": <name>, "exField6": <rank group>, "exField1": <job title>, ...}]}`. The name is `title`. Names only: the stored text view
    of the JSON drops repeated strings (every second `副教授`), so a rank cannot be quoted from it for every person; ranks are resolved at stage 2. Picture, visit-count and
    other fields are not read; the feed holds no contact field."""
    import json
    try:
        data = json.loads(h).get('data') or []
    except (ValueError, AttributeError):
        return []
    out, seen = [], set()
    for rec in data:
        name = re.sub(r'[\s\u3000]+', '', str(rec.get('title') or ''))
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(dict(name_listed=name, quote_name=name, titles=[], profile=rec.get('cnUrl') or None, homepage=None, division=None))
    return out


FORMATS['fudan_cs_wp3_teacherhome'] = (fudan_cs_wp3_teacherhome, re.compile(r'^\s*\{"total":\d+,"data":\['))


def tuwien_inf_professorinnen(h):
    """TU Wien Faculty of Informatics, old CMS 2016-2019H1 (www.informatik.tuwien.ac.at/fakultaet/professorinnen): `<td>Surname <span class="uikit-state-weak">Given</span></td>`,
    the title ('Ao.Univ.-Prof. Dr.', 'Priv.Doz. Dr.', ...) in the second cell's span. The name is returned as 'Surname, Given' (the page prints surname first). The `Kontakt`
    link to the address book is not kept. Letter headings (`B…`) are not groups; `Honorarprofessuren` and `PrivatdozentInnen` are kept as `division`, the rest is 'ProfessorInnen'."""
    soup = BeautifulSoup(h, 'html.parser')
    root = soup.select_one('article') or soup.body or soup
    out = []
    group = 'ProfessorInnen'
    for node in root.find_all(['h2', 'tr']):
        if node.name == 'h2':
            text = ' '.join(node.get_text().split())
            if not re.fullmatch(r'\S{1,2}\s*(?:…|\.{3})', text):
                group = text
            continue
        cells = node.find_all('td')
        if len(cells) < 2:
            continue
        sur_tag, given_tag = cells[0].select_one('span.nachname'), cells[0].select_one('span.vorname')
        if sur_tag and given_tag:   # address-book style cell (Truong Hong-Linh): both names sit in their own spans
            sur, given = ' '.join(sur_tag.get_text().split()), ' '.join(given_tag.get_text().split())
        else:
            given_tag = cells[0].find('span')
            given = ' '.join(given_tag.get_text().split()) if given_tag else ''
            if given_tag:
                given_tag.extract()
            sur = ' '.join(cells[0].get_text().split())
        if not sur:
            continue
        title = ' '.join(cells[1].get_text().split())
        out.append(dict(name_listed=f'{sur}, {given}' if given else sur, quote_name=f'{sur} {given}'.strip(), titles=[title] if title else [], homepage=None, division=group, profile=None))
    return out


FORMATS['tuwien_inf_professorinnen'] = (tuwien_inf_professorinnen, re.compile(r'<h1[^>]*>\s*ProfessorInnen\s*</h1>'))


def tuwien_inf_people_cards(h):
    """TU Wien Faculty of Informatics, new site 2019H2- (informatics.tuwien.ac.at/people/professors): one `div.w18-media-iconperson` per person, the name in `h5.card-title a`
    (its first span), the title as the first line of `p.card-subtitle` ('Full Professor') and the research unit in `span.text-muted` (kept as `division`); the profile
    path is `profile`. The page-wide letter sections (`<h1>B</h1>`) are not groups."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.w18-media-iconperson, div.w18-media-person'):
        link = card.select_one('.card-title a')
        span = link.find('span') if link else None
        name = ' '.join((span or link).get_text().split()) if link else ''
        if not name:
            continue
        sub = card.select_one('p.card-subtitle')
        unit = ''
        title = ''
        if sub:
            muted = sub.select_one('.text-muted')
            if muted:
                unit = ' '.join(muted.get_text().split())
                muted.extract()
            title = ' '.join(sub.get_text().split())
        out.append(dict(name_listed=name, titles=[title] if title else [], homepage=None, division=unit or None, profile=link.get('href')))
    return out


FORMATS['tuwien_inf_people_cards'] = (tuwien_inf_people_cards, re.compile(r'w18-media-(?:icon)?person'))


def tuwien_inf_any(h):
    """TU Wien Faculty of Informatics, all eras: the old ProfessorInnen table (2016-2019H1) or the w18 people cards (2019H2-)."""
    return tuwien_inf_people_cards(h) if re.search(r'w18-media-(?:icon)?person', h) else tuwien_inf_professorinnen(h)


FORMATS['tuwien_inf_any'] = (tuwien_inf_any, re.compile(r'w18-media-(?:icon)?person|<h1[^>]*>\s*ProfessorInnen\s*</h1>'))


_TUWIEN_RANK = re.compile(r'\bProf\b|Professor|Priv\.?\s*-?\s*Doz|Dozent', re.I)
_TUWIEN_GONE = re.compile(r'\bi\.\s?R\.|retired|emerit|pensioniert|\bem\.|\bformer\b|\bguest\b|gastprof|gast-prof', re.I)


def tuwien_wp_team(h):
    """TU Wien institute team pages on the TYPO3 'wp' template (www.tuwien.at/<fac>/<inst>/team, 2026). The layouts differ per institute but share a person
    header: an h2/h3 with class `wpTissPersonNameHeader` (title in `span.wpTitle` and name in `span.wpName` or `strong`, or both printed in the header text) or
    `wpContentElementTeaserHeader` (name only; the title is the next plain `p`). Only faculty ranks are kept (a title or role naming Prof., Professor,
    Privatdozent); assistants, senior scientists, staff and students are dropped, and so are retired (i.R., retired), former and guest professors (also by section heading). A person listed twice on one
    page (head and professor section) is kept once. Contact lines are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    root = soup.find('main') or soup
    out, seen, section = [], set(), ''
    for el in root.find_all(['h2', 'h3', 'h4']):
        cls = ' '.join(el.get('class') or [])
        is_person = 'wpTissPersonNameHeader' in cls or 'wpContentElementTeaserHeader' in cls or el.select_one('span.wpName')
        if not is_person:
            if el.name == 'h2':
                section = ' '.join(el.get_text().split())
            continue
        nm = el.select_one('span.wpName') or el.find('strong')
        ti = el.select_one('span.wpTitle')
        full = ' '.join(el.get_text().split())
        name = ' '.join(nm.get_text().split()) if nm else full
        title = ' '.join(ti.get_text().split()) if ti else ''
        if nm and not ti and full != name:
            title = full.replace(name, '').strip()
        retired = _TUWIEN_GONE.search(name)
        name = re.sub(r'^Prof\.?\s*(?:\([^)]*\)\s*)?', '', name).strip() or name
        if not title:
            p = el.find_next('p')
            while p is not None and ('wpCopyright' in (p.get('class') or []) or not p.get_text().strip()):
                p = p.find_next('p')
            t = ' '.join(p.get_text().split()) if p is not None else ''
            if t and not re.search(r'Publications|opens an external|Send email|Call ', t) and len(t) < 160:
                title = t
        probe = title if title else name
        if not _TUWIEN_RANK.search(probe) or _TUWIEN_GONE.search(probe + ' ' + section) or retired:
            continue
        if name in seen:
            continue
        seen.add(name)
        a = el.find('a')
        entry = dict(name_listed=name, titles=[title] if title else [], homepage=None, division=section or None,
                     profile=a.get('href') if a and a.get('href') and not a.get('href').startswith(('mailto:', 'tel:')) else None)
        # TISS headers can print the role before the name. These two explicit
        # spans bind it to this person without searching a neighbouring card.
        if ti is not None and nm is not None and name in full and title in full:
            entry['quote_parts'] = [name, title]
        out.append(entry)
    return out


FORMATS['tuwien_wp_team'] = (tuwien_wp_team, re.compile(r'wpTissPersonNameHeader|wpContentElementTeaserHeader'))


def tuwien_tiss_phonebook(h):
    """Read current faculty ranks from TU Wien's explicitly linked institute phonebook.

    Roles belong to the same person list item, never to the next member or a
    group heading. Keep printed name order and profile identity. TISS abbreviates
    Dozent as Doz.; assistants and scientists without faculty ranks stay outside
    the existing professor/Dozent scope. Student, general staff and retired
    entries are excluded. Repeated head/department entries share a profile.
    """
    soup = BeautifulSoup(h, 'html.parser')
    faculty = re.compile(r'Prof\b|Professor|(?:Privat|Priv|Univ)[.\s-]*Doz\b|Dozent', re.I)
    excluded = re.compile(r'Student|Non-scientific|Allgemeine.*Bedienstete|Sekretariat|Secretary', re.I)
    out, seen = [], set()
    for group in soup.select('li.funktion-ueberschrift'):
        label = group.find('label', recursive=False)
        section = ' '.join(label.get_text(' ', strip=True).split()) if label else ''
        if excluded.search(section) or _TUWIEN_GONE.search(section):
            continue
        members = group.find('ul', recursive=False)
        for member in members.find_all('li', recursive=False) if members else []:
            anchor = member.find('a', href=re.compile(r'^/adressbuch/adressbuch/person/\d+$'))
            if anchor is None:
                continue
            name = ' '.join(anchor.get_text(' ', strip=True).split())
            text = ' '.join(member.get_text(' ', strip=True).split())
            if not name or not text.startswith(name):
                continue
            title = text[len(name):].split('(', 1)[0].strip()
            if not faculty.search(title) or _TUWIEN_GONE.search(title):
                continue
            identity = (anchor['href'], title)
            if identity in seen:
                continue
            seen.add(identity)
            out.append(dict(name_listed=name, titles=[title], homepage=None,
                            profile=anchor['href'], division=section or None,
                            quote_parts=[name, title]))
    return out


FORMATS['tuwien_tiss_phonebook'] = (tuwien_tiss_phonebook, re.compile(r'funktion-ueberschrift'))


def tamu_catalog_faculty(h):
    """Texas A&M graduate catalog, Department of Computer Science and Engineering (catalog.tamu.edu/graduate/colleges-schools-interdisciplinary/engineering/computer-science/,
    one printed edition per academic year, the edition printed in the page title block as 'Texas A&M ... 2020-2021'). The Faculty tab (div#facultycontainer) holds one
    `<div class="keeptogether"><p>Last, First M, Rank<br>Department<br>Degree, University, Year</p></div>` per member. The printed rank and department line, read as one run of text, are the
    title ('Rank Department'); the degree line is not kept. No contact lines exist on the page."""
    soup = BeautifulSoup(h, 'html.parser')
    box = soup.find(id='facultycontainer')
    if box is None:
        return []
    out = []
    for p in box.find_all('p'):
        lines = [clean(x) for x in p.get_text('\n').split('\n')]
        lines = [x for x in lines if x]
        if len(lines) < 2 or ',' not in lines[0]:
            continue
        first, dept = lines[0], lines[1]
        name, _, rank = first.rpartition(', ')
        if not name or not rank or ',' not in name and len(name.split()) < 2:
            continue
        out.append(dict(name_listed=name, titles=[f'{rank} {dept}'], homepage=None, profile=None, division=None, quote_parts=[f'{first} {dept}']))
    return out


FORMATS['tamu_catalog_faculty'] = (tamu_catalog_faculty, re.compile(r'(?!)'))   # selected by the charter's format name: uci_catalogue_faculty owns the same id="facultycontainer" marker


def ucsb_coe_directory(h):
    """UCSB College of Engineering directory (engineering.ucsb.edu/people/directory, Drupal 7, one alphabetical table of faculty and staff, no pager): the Computer
    Science department's people are the rows whose title cell names 'Computer Science' (including joint 'Mechanical Engineering and Computer Science' titles and
    emeriti). Name = the td.views-field-title link (the /people/<name> profile), title = the printed title cell (rank, chair or vice-chair lines, then the department).
    The office and 'Phone and Email' cells are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('div.view-people-directory-page table tr'):
        name_cell = tr.select_one('td.views-field-title')
        title_cell = tr.select_one('td[class*="people-title-dept"]')
        if name_cell is None or title_cell is None:
            continue
        title = _ucsb_text(title_cell).replace('​', '')
        title = ' '.join(title.split())
        if not re.search(r'\bComputer Science\b', title):
            continue
        link = name_cell.find('a', href=True)
        name = _ucsb_text(name_cell)
        if not name:
            continue
        out.append(dict(name_listed=name, titles=[title], homepage=None, division=None, profile=link['href'] if link else None))
    return out


FORMATS['ucsb_coe_directory'] = (ucsb_coe_directory, re.compile(r'view-people-directory-page'))


def smu_rendered_page_proof(h):
    """Printed current page, page count and result count of SMU's faculty widget."""
    soup = BeautifulSoup(h, 'html.parser')
    pages = {tuple(map(int, m.groups())) for el in soup.select('.smu-faculty-page-info')
             if (m := re.fullmatch(r'Page (\d+) of (\d+)', clean(el.get_text(' ', strip=True))))}
    counts = {int(m.group(1)) for el in soup.select('.smu-faculty-results-count')
              if (m := re.fullmatch(r'(\d+) result\(s\)', clean(el.get_text(' ', strip=True))))}
    if len(pages) != 1 or len(counts) != 1:
        return None
    (page, total), = pages
    count, = counts
    return (page, total, count) if 1 <= page <= total <= 40 and count > 0 else None


def smu_roster_pages_complete(proofs, entries):
    """A complete widget needs all distinct pages and its printed total of entries."""
    if not proofs or any(p is None for p in proofs):
        return False
    sizes = {(p[1], p[2]) for p in proofs}
    if len(sizes) != 1:
        return False
    pages, total = sizes.pop()
    return sorted(p[0] for p in proofs) == list(range(1, pages + 1)) and entries == total


def smu_rendered_faculty(h):
    """Printed SMU faculty cards or instructor cards; exclude biographies and award lists."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('article.smu-faculty-card'):
        name = card.select_one('.smu-faculty-card-name-link[href]')
        designation = card.select_one('.smu-faculty-card-designation')
        category = card.select_one('.smu-faculty-badge-type')
        if name is None or designation is None or category is None:
            continue
        shown, title, role = [clean(x.get_text(' ', strip=True)) for x in (name, designation, category)]
        if shown and title and role:
            titles = list(dict.fromkeys([title, role]))
            out.append(dict(name_listed=shown, titles=titles, profile=name['href'],
                            quote_parts=[shown, *titles]))
    if out:
        return out
    for card in soup.select('.card-profile-horizontal'):
        body = card.select_one(':scope > .card-body > .row > .col-md-9')
        name = body.find('h4', recursive=False) if body else None
        role = name.find_next_sibling('p') if name else None
        if name is None or role is None:
            continue
        shown, title = [clean(x.get_text(' ', strip=True)) for x in (name, role)]
        if shown and title and re.search(r'\bInstructor\b', title):
            out.append(dict(name_listed=shown, titles=[title], profile=None, quote_parts=[shown, title]))
    return out


FORMATS['smu_rendered_faculty'] = (smu_rendered_faculty, re.compile(r'(?!)'))



def postech_ai_faculty(h):
    """The active faculty category and its actual list cards; omit the modal example."""
    soup = BeautifulSoup(h, 'html.parser')
    active = soup.select('.tabmenu li.active a')
    if len(active) != 1:
        return []
    role = clean(active[0].get_text(' ', strip=True))
    if role not in {'전임교수', '겸임교수', '참여교수', '산학협력·연구·겸직·방문·특임교수'}:
        return []
    rows = []
    for name in soup.select('.list-txt > strong.name'):
        shown = clean(name.get_text(' ', strip=True))
        home = name.select_one('img.homepage_class[href]')
        if shown:
            rows.append(dict(name_listed=shown, titles=[role], homepage=home.get('href') if home else None,
                             profile=None, quote_parts=[shown, role]))
    return rows


def postech_cse_directory_index(text, year):
    """Complete CSE entries of the printed faculty index, never research mentions.

    The 2023/24 editions have bilingual department blocks; the 2025 edition
    has one Korean alphabetic faculty index with an explicit unit on each line.
    English spellings and Korean-only names remain as printed, without merging.
    """
    if not re.search(rf'{year}\s+(?:POSTECH\s+)?FACULTY\s+DIRECTORY\s*AND\s+RESEARCH\s+PROFILES', text, re.I):
        raise ValueError('POSTECH directory does not print its reviewed edition year')
    out = []
    if year in (2023, 2024):
        role = re.search(r'CRITERIA\s+학과별 교수', text)
        if role is None:
            raise ValueError('POSTECH department faculty index heading is absent')
        section = re.search(r'컴퓨터공학과\nComputer Science & Engineering\n(.*?)화학공학과\nChemical Engineering', text[role.end():], re.S)
        if section is None:
            raise ValueError('POSTECH CSE index department boundaries are absent')
        for line in section.group(1).splitlines():
            if not line.strip():
                continue
            m = re.fullmatch(r'(\d+) ([가-힣 ]+) ([A-Za-z][A-Za-z ,.’\'-]+)', line.strip())
            if m is None:
                raise ValueError('Unreviewed line in the complete POSTECH CSE department index')
            page, korean, english = m.groups()
            out.append(dict(name_listed=english, korean_name=korean.replace(' ', ''), printed_page=int(page),
                            titles=['학과별 교수'], quote='학과별 교수 [...] 컴퓨터공학과 [...] ' + line.strip()))
    elif year == 2025:
        marker = 'CRITERIA 성(姓),성명 가나다 순'
        if marker not in text or 'Contact Points' not in text.partition(marker)[2]:
            raise ValueError('POSTECH Korean faculty index boundaries are absent')
        index = text.partition(marker)[2].split('Contact Points')[0]
        for m in re.finditer(r'^(\d+) ([가-힣 ]+) 컴퓨터공학과$', index, re.M):
            page, shown = m.groups()
            out.append(dict(name_listed=shown.replace(' ', ''), quote_name=shown, korean_name=shown.replace(' ', ''),
                            printed_page=int(page), titles=[], quote=m.group(0)))
    else:
        raise ValueError('Unreviewed POSTECH annual directory layout')
    if not out or len({r['korean_name'] for r in out}) != len(out):
        raise ValueError('POSTECH CSE faculty index is empty or repeats an identity')
    return out


FORMATS['postech_ai_faculty'] = (postech_ai_faculty, re.compile(r'(?!)'))


# --- UNC Chapel Hill: the Academic Catalog (catalog.unc.edu, CourseLeaf), D-owner 2026-12-10 ---------------------------------------------------------------------------
# Each department page keeps its faculty under `<div id="facultytextcontainer">`: one `<h2>` per rank as printed (Professors, Associate Professors, Teaching Assistant
# Professors, Professors Emeriti ...) followed by `<p>` blocks. Three body shapes: a comma-separated name list ending in a period (CS, SDS, the 2024 SILS undergraduate
# page); one `<strong>` name per `<br>` line, with a trailing distinction after the comma (SILS: `Gary Marchionini, Cary C. Boshamer Distinguished Professor`); and
# graduate STOR/CS lines `Name (section number), research areas`. Research areas, section numbers and affiliations are dropped; rank headings stay as printed.
_UNCCAT_HEAD = re.compile(r'professor|lecturer|instructor|emerit|librarian|scholar|fellow|practice|faculty', re.I)
_UNCCAT_DISTINCTION = re.compile(r'\b(?:distinguished\s+professor|term\s+professor|professor|dean|chair|director|head)\b', re.I)
_UNCCAT_NOTE = re.compile(r'\b(?:beginning|arriving|joining|starting|effective)\b', re.I)


def _unccat_split_commas(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        depth += (ch == '(') - (ch == ')')
        if ch == ',' and depth <= 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    return out + [cur]


def _unccat_person(piece):
    """(name, extra titles, appointment note) for one printed item, or None when it does not read as a person's name."""
    piece = ' '.join(piece.replace('\u200b', '').split()).strip(' ,;')
    if not piece:
        return None
    extras, note = [], None
    for par in re.findall(r'\(([^)]*)\)', piece):
        if re.fullmatch(r'\d+', par.strip()):
            continue
        if _UNCCAT_NOTE.search(par):
            note = par.strip()
        elif _UNCCAT_DISTINCTION.search(par):
            extras.append(par.strip())
    sec = re.search(r'\(\d+\)', piece)
    if sec:
        name, after = piece[:sec.start()], piece[sec.end():]
        first = after.split(',')[0].strip()
        if first and _UNCCAT_DISTINCTION.search(first) and len(first.split()) <= 8:
            extras.append(first)
    else:
        name = piece
        # cut at the first comma outside parentheses; what follows may be a printed distinction (Dean, a named chair)
        parts = _unccat_split_commas(name)
        name = parts[0]
        if len(parts) > 1:
            first = parts[1].strip(' .')
            if first and _UNCCAT_DISTINCTION.search(first) and len(first.split()) <= 8:
                extras.append(first)
    # a nickname in parentheses inside the name ('Christopher (Cal) Lee'; a trailing '(Biostatistics)' is not one) is part of the printed name; any other parenthesis is dropped
    name = re.sub(r'\(([^)]*)\)', lambda m: m.group(0) if name[m.end():].strip() and re.fullmatch(r"[A-Za-z.'\-]+", m.group(1).strip()) and not _UNCCAT_DISTINCTION.search(m.group(1)) and not _UNCCAT_NOTE.search(m.group(1)) else ' ', name)
    name = ' '.join(name.split()).strip(' ,;')
    if name.endswith('.') and not re.search(r'(?:\bJr|\bSr|\b[A-Z])\.$', name):
        name = name[:-1].strip()
    toks = name.split()
    if not (2 <= len(toks) <= 6) or re.search(r'\d', name) or not name[0].isupper() or _UNCCAT_DISTINCTION.fullmatch(name):
        return None
    return name, extras, note


def unc_catalog_faculty(h):
    """catalog.unc.edu department page (undergraduate `/undergraduate/departments/<slug>/`, `/undergraduate/schools-college/<slug>/`; graduate `/graduate/schools-departments/<slug>/`),
    2016-2026: the names under each rank heading of `#facultytextcontainer`; the title is the heading as printed (plus a printed distinction such as a named professorship)."""
    soup = BeautifulSoup(h, 'html.parser')
    box = soup.find(id='facultytextcontainer')
    if box is None:
        return []
    out, seen, head = [], set(), None
    for el in box.find_all(['h2', 'h3', 'p', 'ul'], recursive=True):
        if el.name in ('h2', 'h3'):
            t = ' '.join(el.get_text(' ', strip=True).split())
            head = t if _UNCCAT_HEAD.search(t) else None
            continue
        if head is None or (el.name == 'p' and el.find_parent('ul')):
            continue
        line_mode = bool(el.find(['br', 'strong'])) or el.name == 'ul'
        if el.name == 'ul':
            pieces = [li.get_text(' ', strip=True) for li in el.find_all('li')]
        elif line_mode:
            # a line's name is what the page prints bold when it prints any (graduate lines carry research areas after the name, sometimes outside the bold run)
            for br in el.find_all('br'):
                br.replace_with('\n')
            for st in el.find_all('strong'):
                st.insert_before('\x01')
                st.insert_after('\x02')
            pieces, inside = [], False
            for ln in el.get_text('', strip=False).split('\n'):
                bold, tail = '', ''
                for ch in ln:
                    if ch == '\x01':
                        inside = True
                    elif ch == '\x02':
                        inside = False
                    elif inside:
                        bold += ch
                    else:
                        tail += ch
                if bold.strip():
                    first = tail.split(',')[0].strip() if tail.strip(' ,') else ''
                    pieces.append(bold.strip(' ,') + (', ' + first if first and _UNCCAT_DISTINCTION.search(first) else ''))
                elif not el.find('strong'):
                    pieces.append(tail)   # (a block with bold names ignores unbolded wrapped research-area lines)
        else:
            pieces = _unccat_split_commas(el.get_text('', strip=False))
        for piece in pieces:
            r = _unccat_person(piece)
            if r is None or (r[0], head) in seen:
                continue
            seen.add((r[0], head))
            name, extras, note = r
            e = dict(name_listed=name, titles=[head] + extras, profile=None, homepage=None, division=None, quote_parts=[name, head] + extras)
            if note:
                e['appointment_note'] = note
            out.append(e)
    return out


FORMATS['unc_catalog_faculty'] = (unc_catalog_faculty, re.compile(r'id="facultytextcontainer"'))


def _renmin_clean(node):
    return ' '.join(node.get_text(' ', strip=True).split()) if node else ''


def _renmin_name_title(text):
    """'陈红（教授）' -> ('陈红', '教授'); a name without brackets keeps no title."""
    m = re.match(r'^(.*?)\s*[（(]([^（）()]+)[）)]\s*$', text)
    return (m.group(1).strip(), m.group(2).strip()) if m else (text.strip(), '')


def renmin_info_faculty(h):
    """Renmin University School of Information 师资队伍 (info.ruc.edu.cn). Three page generations share this format:
    - PHP site 2016-2018: `div.card` with `div.name a` = '陈红（教授）' (the rank in full-width brackets is the title);
    - PHP site 2019-2022-H1: `div.research` cards with `div.text1` = '柴云鹏（教授）';
    - Webplus-style CMS 2022-H2- (jsky/szdw/ajxjgcx/bx/<rank>/index*.htm): `div.research` cards whose `div.text1` is the bare name; the rank is the
      active tab of the 职称 filter (`check_box2`, a non-'不限' tab), so only rank-filtered pages carry a title.
    Contact lines are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    tab = ''
    box = soup.select_one('.check_box2')
    if box:
        for t in box.select('.active, .click'):
            word = _renmin_clean(t)
            if word and word != '不限' and re.search(r'教授|讲师|博士后|研究员|助教|工程师', word):   # the 按导师专业 pages name a specialty in this box: not a rank
                tab = word
    out = []
    for card in soup.select('div.card, div.research'):
        node = card.select_one('div.name') or card.select_one('div.text1')
        text = _renmin_clean(node)
        if not text:
            continue
        name, title = _renmin_name_title(text)
        title = title or tab
        link = card.select_one('a[href]')
        out.append(dict(name_listed=name, quote_parts=[text] if text != name or not title else [text, title], titles=[title] if title else [],
                        profile=link['href'].strip() if link else None, homepage=None, division=None))
    return out


FORMATS['renmin_info_faculty'] = (renmin_info_faculty, re.compile(r'<div class="card">\s*<div class="photo"|<div class\s*=\s*"research">'))


def renmin_ai_faculty(h):
    """Renmin University Gaoling School of Artificial Intelligence 师资队伍. Two page generations share this format:
    - ai.ruc.edu.cn 2019-2024 (academicfaculty/index.htm, student/tutorGroup/index.htm): `ul.teacher_list li`, name in `h5`, the title in the `h5 span`
      ('教授（拟聘长聘教授）、人才培养导师组组员'); the biography paragraph is dropped;
    - gsai.ruc.edu.cn 2021- (addons/teacher/index/{index,tutor,doctor}.html): `div.tutor.media`, name in `h2 a`, the title in `h2 small`.
    Contact lines are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul.teacher_list li'):
        h5 = li.select_one('h5')
        if not h5:
            continue
        span = h5.select_one('span')
        title = _renmin_clean(span)
        if span:
            span.extract()
        name = _renmin_clean(h5)
        link = li.select_one('a[href]')
        if name:
            out.append(dict(name_listed=name, quote_parts=[name, title] if title else [name], titles=[title] if title else [],
                            profile=link['href'].strip() if link else None, homepage=None, division=None))
    for box in soup.select('div.tutor'):
        h2 = box.select_one('h2')
        if not h2:
            continue
        small = h2.select_one('small')
        title = _renmin_clean(small)
        a = h2.select_one('a')
        name = _renmin_clean(a) if a else ''
        if name:
            out.append(dict(name_listed=name, quote_parts=[name, title] if title else [name], titles=[title] if title else [],
                            profile=a['href'].strip(), homepage=None, division=None))
    return out


FORMATS['renmin_ai_faculty'] = (renmin_ai_faculty, re.compile(r'class="teacher_list"|class="tutor media'))


_UCDAVIS_DEGREES = re.compile(r'^(?:(?:ph\.?\s?d|m\.?\s?s|m\.?\s?a|ed\.?\s?d|j\.?\s?d|b\.?\s?s|m\.?\s?eng|d\.?\s?sc|mba|m\.?\s?d)\.?\s*(?:,|$)\s*)+', re.I)


def ucdavis_cs_wp_lists(h):
    """UC Davis Computer Science, WordPress era (www.cs.ucdavis.edu/people/faculty/, 2016 to early 2020): `<h3>` section headings ('Department Faculty', 'Adjunct
    Faculty', 'Lecturers', 'Emeritus Faculty') each followed by a `<ul>` of `<li>Name, Ph.D., Title</li>`. Degrees are dropped; the title is the page's own words
    after them (it can be empty, a few lines name only the person); the section is kept as division and as the last title."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.find_all('h3'):
        section = ' '.join(head.get_text(' ', strip=True).split())
        ul = head.find_next_sibling()
        if not section or ul is None or ul.name != 'ul' or not re.search(r'faculty|lecturer|emerit', section, re.I):
            continue
        for li in ul.find_all('li', recursive=False):
            text = ' '.join(li.get_text(' ', strip=True).split())
            text = re.sub(r'\s+,', ',', text)
            name, _, rest = text.partition(',')
            name = name.strip()
            rest = _UCDAVIS_DEGREES.sub('', rest.strip()).strip(' ,')
            if not name or '@' in name:
                continue
            a = li.find('a', href=re.compile(r'^(?!mailto:|tel:)'))   # lecturers are linked to their mail address: never kept
            titles = ([rest] if rest else []) + [section]
            # the section heading precedes the list, so the quote binds the person's own line and the heading as separate verbatim excerpts
            out.append(dict(name_listed=name, titles=titles, homepage=a['href'] if a else None, division=section, profile=None, quote_parts=[text, section]))
    return out


FORMATS['ucdavis_cs_wp_lists'] = (ucdavis_cs_wp_lists, re.compile(r'<h3[^>]*>\s*Department Faculty\s*</h3>'))


def ucdavis_cs_sitefarm_cards(h):
    """UC Davis Computer Science, SiteFarm Drupal era (cs.ucdavis.edu/directory from 2020-03, one page of every group; cs.ucdavis.edu/people is the same view paged ten per page): `article.node--type-sf-person` teasers, with the title in
    `ul.vm-teaser__position` (first item the position, later items the units) and a person page under /directory/. A group heading ('Faculty', 'Adjunct Faculty', 'External Graduate Program Faculty', 'Researchers', 'Lecturers', 'Emeriti Faculty', 'Staff'; `<h2>` to 2025, `<h3>` in 2026) is kept as division and
    the Staff group is dropped. The directory pager is `?page=N` (the 2022 form also carries empty `first=&last=&title=&unit=` filters). Contact lines are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    group = None
    for el in soup.select('div.view-content > h2, div.view-content > h3, article.node--type-sf-person'):
        if el.name in ('h2', 'h3'):
            group = clean(str(el))
            continue
        if group and re.fullmatch(r'staff', group, re.I):
            continue   # the directory groups staff under their own heading: not faculty
        t = el.select_one('.vm-teaser__title')
        name = clean(str(t)) if t else ''
        if not name:
            continue
        lis = [clean(str(li)) for li in el.select('ul.vm-teaser__position > li')]
        lis = [x for x in lis if x and x != '…' and not re.match(r'last update', x, re.I)]
        quote_parts = None
        if group and group != 'Faculty' and group not in lis:
            quote_parts = [' '.join([name] + lis), group]   # the heading precedes the cards: two verbatim excerpts
            lis = lis + [group]   # the group heading is the page's own word for the role ('External Graduate Program Faculty', 'Emeriti Faculty', ...)
        a = t.find('a', href=True)
        out.append(dict(name_listed=name, titles=lis, homepage=None, division=group, profile=a['href'] if a else None, **({'quote_parts': quote_parts} if quote_parts else {})))
    return out


FORMATS['ucdavis_cs_sitefarm_cards'] = (ucdavis_cs_sitefarm_cards, re.compile(r'vm-teaser__position'))


def ucdavis_cs_any(h):
    """UC Davis CS: the WordPress list era or the SiteFarm cards era, whichever the page is."""
    return ucdavis_cs_wp_lists(h) or ucdavis_cs_sitefarm_cards(h)


FORMATS['ucdavis_cs_any'] = (ucdavis_cs_any, re.compile(r'<h3[^>]*>\s*Department Faculty\s*</h3>|vm-teaser__position'))


# Dutch academic titles printed before a name ('Prof.dr.ir. A.J. van der Veen', 'Prof. dr. F.A.Oliehoek', 'Dr. ir. Rafael Bidarra', 'dr.ir.'): they are
# not part of the name (NTU / ETH precedent). The quote keeps the printed form; the census then joins 'A. Hanjalic' to 'Alan Hanjalic' by its initials rule.
_TUDELFT_TITLES = re.compile(r'^(?:(?:[Pp]rof|[Dd]rs?|[Ii]r|[Mm]r|[Ii]ng|[Ee]m)(?:\.\s*|\s+))+(?=[A-Z])')


def _tudelft_bare_name(name):
    bare = _TUDELFT_TITLES.sub('', name).strip()
    bare = re.sub(r'(?<=\.)(?=[A-Z][a-z])', ' ', bare)   # 'F.A.Oliehoek' -> 'F.A. Oliehoek'
    return bare if len(bare.split()) >= 2 or '.' in bare else name


def _tudelft_entry(name, chair, heading, dept, link):
    """One TU Delft professor row. The rank word comes from the page's own heading ('Professors', 'Emeritus Professors', 'Hoogleraren'), the chair group
    and (2021-) the department heading are the page's own lines. Contact cells (phone, e-mail) are never read; the quote is the verbatim excerpts."""
    titles = [t for t in (heading, chair, dept) if t]
    return dict(name_listed=_tudelft_bare_name(name), titles=titles, homepage=None, profile=link, quote_parts=[p for p in (name, chair, dept, heading) if p], quote_name=name)


def tudelft_professors_table(h):
    """EEMCS professors page, TYPO3 6 era (2018-12 .. 2020; en `/en/eemcs/the-faculty/professors`, nl `/ewi/over-de-faculteit/hoogleraren`): one `table.contenttable`
    per heading (the page's h1, then `h2 Emeritus Professors`); a row is `td` linked name (staff page), `td` chair group (a link to the group's site), `td` phone."""
    soup = BeautifulSoup(h, 'html.parser')
    art = soup.find('article') or soup
    h1 = art.find('h1')
    top = clean(h1.get_text(' ')) if h1 else ''
    out = []
    for table in art.find_all('table', class_='contenttable'):
        prev = table.find_previous(['h1', 'h2'])
        heading = clean(prev.get_text(' ')) if prev is not None and prev.name == 'h2' else top
        for tr in table.find_all('tr'):
            tds = tr.find_all('td')
            if len(tds) < 2:
                continue
            name, chair = clean(tds[0].get_text(' ')), clean(tds[1].get_text(' '))
            if not re.match(r'Prof', name) or not chair:
                continue
            a = tds[0].find('a', href=True)
            out.append(_tudelft_entry(name, chair, heading, None, a['href'] if a else None))
    return out


def tudelft_professors_grid(h):
    """EEMCS professors page, TYPO3 9 era (2021-; en `/en/eemcs/the-faculty/professors`, nl `/ewi/over-de-faculteit/hoogleraren`): `h1.vakgebied` (field) and `h2.afdeling`
    (department) headings, then one `div.profile` card per professor: `h3` name, `p` chair group (the card's contact list is never read)."""
    soup = BeautifulSoup(h, 'html.parser')
    h1 = soup.find('h1')
    top = clean(h1.get_text(' ')) if h1 else ''
    out, dept = [], None
    for e in soup.find_all(['h1', 'h2', 'div']):
        if e.name == 'h1' and 'vakgebied' in (e.get('class') or []):
            dept = None
        elif e.name == 'h2' and 'afdeling' in (e.get('class') or []):
            dept = clean(e.get_text(' '))
        elif e.name == 'div' and 'profile' in (e.get('class') or []) and e.find('h3'):
            name = clean(e.find('h3').get_text(' '))
            box = e.find('div', class_='box')
            p = box.find('p') if box else None
            chair = clean(p.get_text(' ')) if p else ''
            a = e.find('a', href=True)
            if name and chair and dept:
                out.append(_tudelft_entry(name, chair, top, dept, a['href'] if a else None))
    return out


def tudelft_professors_afdeling_table(h):
    """EEMCS professors page, 2019H2-2022 template (TYPO3 8): one `table` per field with an `h2.afdeling` department row, then rows `td` linked name (Prof. ...),
    `td` chair group (a link, or plain text such as 'Programmes'), `td` phone (never read). The department heading is the page's own line."""
    soup = BeautifulSoup(h, 'html.parser')
    h1 = soup.find('h1')
    top = clean(h1.get_text(' ')) if h1 else ''
    out, dept = [], None
    for e in soup.find_all(['h2', 'tr']):
        if e.name == 'h2':
            dept = clean(e.get_text(' ')) if 'afdeling' in (e.get('class') or []) else dept
            continue
        tds = e.find_all('td', recursive=False)
        if len(tds) < 2 or not dept:
            continue
        name, chair = clean(tds[0].get_text(' ')), clean(tds[1].get_text(' '))
        if re.match(r'Prof', name) and chair:
            a = tds[0].find('a', href=True)
            out.append(_tudelft_entry(name, chair, top, dept, a['href'] if a else None))
    return out


def tudelft_professors_any(h):
    """Dispatch on the page's template: `div.profile` cards = the 2023- grid; `h2.afdeling` rows in tables = the 2019H2-2022 table with departments; otherwise the 2018-2019H1 table."""
    if re.search(r'<div[^>]*class="[^"]*\bprofile\b', h) and re.search(r'<h2[^>]*class="[^"]*\bafdeling\b', h):
        return tudelft_professors_grid(h)
    if re.search(r'<h2[^>]*class="[^"]*\bafdeling\b', h):
        return tudelft_professors_afdeling_table(h)
    return tudelft_professors_table(h)


FORMATS['tudelft_professors_table'] = (tudelft_professors_table, re.compile(r'(?!)'))
FORMATS['tudelft_professors_grid'] = (tudelft_professors_grid, re.compile(r'(?!)'))
FORMATS['tudelft_professors_afdeling_table'] = (tudelft_professors_afdeling_table, re.compile(r'(?!)'))
FORMATS['tudelft_professors_any'] = (tudelft_professors_any, re.compile(r'(?!)'))


_TUDELFT_RANK = re.compile(r'^(?:\((?:affiliated|adjunct|part-time)\)\s*)?(?:(?:full|associate|assistant|emeritus|visiting|adjunct|honorary|guest|part-time|extraordinary)\s+)*(?:professor|lecturer)\b'
                           r'|^(?:hoogleraar|universitair\s+(?:hoofd)?docent)\b', re.I)
# Page chrome and headings that can sit on the line before a heading-like 'Professor' ('Sluit zoek' = close search, 2023-2026 CGV page; 'Faculty staff').
_TUDELFT_CHROME = re.compile(r'^(?:close\s+search|sluit\s+(?:zoek|menu)|zoeken|search|menu|people|faculty(?:\s+staff)?|staff|english|nederlands|contact|home|professors?|hoogleraren)$', re.I)
_TUDELFT_NAME = re.compile(r"^(?:(?:Prof|Dr|Ir|Drs|Mr|Ing|MSc|PhD)\.?\s*)*[^\W\d_][^\d@:;|/]{1,58}$")


def tudelft_pl_faculty(h):
    """The2017-2018 PL directory prints three members in the Faculty ordered list, with inline parenthetical ranks.
    Read only that immediate list; visitors, postdocs and students belong to separate headings.
    """
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.select('h2,h3'):
        if head.get_text(' ', strip=True) != 'Faculty':
            continue
        members = head.find_next_sibling()
        if members is None or members.name not in ('ol', 'ul'):
            continue
        for li in members.find_all('li', recursive=False):
            link = li.find('a', href=True)
            if link is None:
                continue
            name = ' '.join(link.get_text(' ', strip=True).split())
            shown = ' '.join(li.get_text(' ', strip=True).split())
            if not name or not shown.startswith(name):
                continue
            rest = shown[len(name):].strip()
            title = rest[1:-1] if rest.startswith('(') and rest.endswith(')') else rest
            out.append(dict(name_listed=name, titles=[title] if title else [], homepage=link['href'], profile=None,
                            division=None, quote_parts=[shown]))
    return out


FORMATS['tudelft_pl_faculty'] = (tudelft_pl_faculty, re.compile(r'(?!)'))


def tudelft_people_lines(h):
    """TU Delft section 'People' pages (tudelft.nl/ewi/.../<section>/people, the groups' own wis/alg/ens/pl.ewi.tudelft.nl/people sites): every section site and era
    uses its own template, but all print one person as a name line followed at once by a title line ('Full Professor', 'assistant professor (tenure track)',
    'Professor', '(Affiliated) Full Professor @ CEL'). The format reads the page's text lines and keeps a name line whose next line is a professor or lecturer title.
    Postdocs, PhD candidates, guests and staff are not kept; office, e-mail and phone lines are never read."""
    def rows(drop):
        soup = BeautifulSoup(h, 'html.parser')
        for t in soup(drop):
            t.decompose()
        lines = [' '.join(x.split()) for x in soup.get_text('\n').split('\n')]
        lines = [x for x in lines if x]
        out = []
        for i in range(1, len(lines)):
            title = lines[i]
            if len(title) > 80 or not _TUDELFT_RANK.search(title):
                continue
            name = lines[i - 1]
            if not _TUDELFT_NAME.match(name) or _TUDELFT_RANK.search(name) or len(name.split()) > 6 or _TUDELFT_CHROME.match(name):
                continue
            out.append(dict(name_listed=_tudelft_bare_name(name), titles=[title], homepage=None, profile=None, quote_parts=[name, title], quote_name=name))
        return out
    # 2019-2023 TYPO3 section pages leave a <header> unclosed, so html.parser nests the whole people list in it and dropping header/nav/footer drops
    # every person (Algorithmics 2019-2023 parsed to 0 rows, found 2026-12-16). Read the page with only script/style removed when that finds more.
    strict = rows(['script', 'style', 'noscript', 'nav', 'header', 'footer'])
    loose = rows(['script', 'style', 'noscript'])
    return loose if len(loose) > len(strict) else strict


FORMATS['tudelft_people_lines'] = (tudelft_people_lines, re.compile(r'(?!)'))


def tudelft_alg_staff_list(h):
    """Algorithmics group site (www.alg.ewi.tudelft.nl/people/staff-members, TYPO3 4.5, 2016-2018): `h3` groups (Faculty, Postdocs, Guests, Support), each a `ul` of
    `li`: `<strong>` linked name, then ', full professor, chair' / ', associate professor' / ', guest lecturer (CWI)'. Only the li whose text after the name is a
    professor or lecturer title are kept (the title as printed); postdocs, guests without a title and support staff are not."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.find_all('li'):
        strong = li.find('strong')
        if strong is None:
            continue
        name = ' '.join(strong.get_text().split())
        rest = ' '.join(li.get_text().split())
        title = rest[len(name):].lstrip(' ,') if rest.startswith(name) else ''
        if not name or not re.search(r'\b(?:professor|lecturer)\b', title, re.I):
            continue
        a = strong.find_parent('a') or li.find('a', href=True)
        out.append(dict(name_listed=name, titles=[title], homepage=None, profile=a.get('href') if a else None, quote_parts=[rest]))
    return out


FORMATS['tudelft_alg_staff_list'] = (tudelft_alg_staff_list, re.compile(r'(?!)'))


def tudelft_names_only(h):
    """TU Delft section People pages that print names with no title (Cyber Security and Interactive Intelligence card grids 2019-2023, the Web Information Systems
    picture table 2016-2020): `a.card` links with an `h3` name, or a table cell `a[title]` around a portrait. Staff, PhD students and support all appear without rank,
    so every row has no title (rank 'other'): the page is roster evidence for who belonged to the section, not for the ladder. The page's own `h1`/first `h2` is the division."""
    soup = BeautifulSoup(h, 'html.parser')
    head = soup.find('h1') or soup.find('h2')
    division = clean(head.get_text(' ')) if head else None
    out, seen = [], set()
    for a in soup.find_all('a', href=True):
        name = None
        if 'card' in (a.get('class') or []) and a.find('h3'):
            name = clean(a.find('h3').get_text(' '))
        elif a.find('img') and a.get('title') and a.find_parent('td'):
            name = clean(a['title'])
        if name and len(name.split()) <= 6 and not re.search(r'\d|\b(?:Lab|Laboratory|Group|Institute|Team)\b', name) and (name, a['href']) not in seen:
            seen.add((name, a['href']))
            out.append(dict(name_listed=name, titles=[], homepage=None, profile=a['href'], division=division))
    return out


def tudelft_people_any(h):
    """Section People pages: rank text when the page prints it, otherwise the names-only form."""
    return tudelft_people_lines(h) or tudelft_names_only(h)


FORMATS['tudelft_names_only'] = (tudelft_names_only, re.compile(r'(?!)'))
FORMATS['tudelft_people_any'] = (tudelft_people_any, re.compile(r'(?!)'))


def tudelft_graphics_people(h):
    """Computer Graphics and Visualization group site (graphics.tudelft.nl/people, WordPress, 2016-2021): the page text after the 'People' menu entry is a run of
    headings ('Professor', 'Faculty', 'Post Docs', 'PhD Candidates', 'Support', 'MSc students') each followed by name lines. Only the 'Professor' and 'Faculty'
    blocks (the group's academic staff) are kept, names only (no title is printed per person), division = the block heading."""
    soup = BeautifulSoup(h, 'html.parser')
    for t in soup(['script', 'style', 'noscript', 'nav', 'header', 'footer']):
        t.decompose()
    lines = [' '.join(x.split()) for x in soup.get_text('\n').split('\n')]
    lines = [x for x in lines if x]
    stops = {'Post Docs', 'Postdocs', 'Post-docs', 'PhD Candidates', 'Support', 'System Support', 'Secretary', 'MSc students', 'Former staff and students'}
    if 'Professor' not in lines:
        return []
    out, block = [], None
    for ln in lines[lines.index('Professor'):]:
        if ln in ('Professor', 'Faculty'):
            block = ln
        elif ln in stops:
            if ln == 'Support' or block:
                block = None
            continue
        elif block and _TUDELFT_NAME.match(ln) and len(ln.split()) <= 6 and not ln.startswith('('):
            out.append(dict(name_listed=ln, titles=[], homepage=None, profile=None, division=block))
    return out


FORMATS['tudelft_graphics_people'] = (tudelft_graphics_people, re.compile(r'(?!)'))


_TUDELFT_FACULTY_HEAD = re.compile(r'^(?:(?:part[\s-]*time|affiliated|associate|assistant|full|senior|permanent|academic|scientific|tenured|tenure[\s-]*track)\s+)*(?:faculty|staff|professors?|hoogleraren|senior\s+research\s+staff|academic\s+staff|scientific\s+staff|(?:associate|assistant)\s+professors?|staff\s+members|members|group\s+members)$', re.I)
_TUDELFT_OTHER_HEAD = re.compile(r'^(?:post[\s-]*docs?|postdoc(?:toral)?(?:\s+(?:researchers?|fellows?))?|ph\.?d\.?(?:\s+(?:candidates?|students?|researchers?))?|ph\.?d|doctoral\s+(?:candidates?|students?)|support(?:\s+staff)?|system\s+support|secretar(?:y|ies|iat)|guests?|visitors?|visiting\s+(?:researchers?|scholars?)|msc\s+students?|bsc\s+students?|students?|alumni|former\s+(?:staff|members|staff\s+and\s+students)|technical\s+staff|management\s+support|researchers?|lecturers?|teaching\s+staff|emerit(?:us|i)(?:\s+professors?)?|honorary\s+(?:professors?|members)|affiliated\s+members|external\s+members|contact|publications|research|education)$', re.I)


_TUDELFT_NOT_A_NAME = re.compile(r'\b(?:department|group|university|universiteit|technology|laboratory|lab|institute|systems|engineering|computing|science|sciences|retired|follow\s+us|netherlands|faculty|centre|center|school|research|software|intelligence|security|vacancies)\b', re.I)


def tudelft_people_blocks(h):
    """TU Delft section People pages that group people under a heading ('Faculty', 'Part Time Faculty', 'Professors', 'Associate professors', ...) and print per person a
    name line plus ONE descriptor line (research keywords, a role such as 'Group leader', or a rank): the Software Engineering group site se.ewi.tudelft.nl/people
    (card deck, h3 headings: Faculty, Part Time Faculty, Postdocs, PhD Students, Support, Alumni) and sites built like it. The page is read as lines in document order; an
    h2-h4 heading starts a block, and only a faculty-type heading ('Faculty', 'Part Time Faculty', 'Professors', 'Associate professors', 'Staff') keeps its names, every other heading
    (Postdocs, PhD Students, Alumni, ...) ends the block. In a block a name line is taken, then the next line is its descriptor (kept as the title only when it prints a professor/lecturer
    rank, else the person has no title and the block heading is the division: membership evidence, rank 'other'). A heading that itself prints a rank ('Associate professors')
    is the title of every name under it. Descriptor lines that wrap ('Head of' / 'Department of Software Technology') are skipped by the name test. Contact lines are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    for t in soup(['script', 'style', 'noscript', 'nav', 'header', 'footer']):
        t.decompose()
    toks = []   # (is_heading, text)
    for el in soup.find_all(string=True):
        txt = ' '.join(str(el).split())
        if not txt or el.parent is None or isinstance(el, Comment):
            continue
        # a card's own h3 is the person's name ('<section class="card__content"><h3>Jan van Gemert</h3> Heads the Computer Vision Lab'), not a group heading
        is_head = any(p.name in ('h2', 'h3', 'h4') for p in el.parents) and not any(
            'card__content' in (p.get('class') or []) or 'card' in (p.get('class') or []) for p in el.parents if p.name in ('section', 'a', 'div'))
        if is_head and toks and toks[-1][0]:
            toks[-1] = (True, toks[-1][1] + ' ' + txt)
        else:
            toks.append((is_head, txt))
    out, block, rank_head, i = [], None, None, 0
    while i < len(toks):
        is_head, ln = toks[i]
        if is_head:
            if _TUDELFT_FACULTY_HEAD.match(ln) and len(ln) < 40:
                block = ln
                rank_head = ln if re.match(r'^(?:part[\s-]*time\s+|affiliated\s+)?(?:(?:associate|assistant|full)\s+)?professors?$', ln, re.I) else None
            else:
                block = None
            i += 1
            continue
        if block is None:
            i += 1
            continue
        if _TUDELFT_NAME.match(ln) and len(ln.split()) <= 6 and not _TUDELFT_CHROME.match(ln) and not _TUDELFT_RANK.search(ln) and not ln.startswith('(') \
                and not _TUDELFT_NOT_A_NAME.search(ln) and not _TUDELFT_OTHER_HEAD.match(ln):
            nxt = toks[i + 1] if i + 1 < len(toks) and not toks[i + 1][0] else None
            title = nxt[1] if nxt and _TUDELFT_RANK.search(nxt[1]) and len(nxt[1]) <= 80 else rank_head
            out.append(dict(name_listed=_tudelft_bare_name(ln), titles=[title] if title else [], homepage=None, profile=None, division=block,
                            quote_parts=[ln, title] if title and title != rank_head else [ln], quote_name=ln))
            i += 2 if nxt else 1   # name line + its descriptor line (a heading or the page end is not a descriptor)
            continue
        i += 1
    return out


FORMATS['tudelft_people_blocks'] = (tudelft_people_blocks, re.compile(r'(?!)'))


def tudelft_people_union(h):
    """Section People pages whose template mixes rank lines (name line + 'assistant professor') and headed blocks ('Associate Professors' + names): the entries of both readers,
    each person once (a ranked entry wins over the heading-only one), then the names-only form when neither finds anyone."""
    seen, out = {}, []
    for e in tudelft_people_lines(h) + tudelft_people_blocks(h):
        k = e['name_listed'].casefold()
        if k not in seen:
            seen[k] = len(out)
            out.append(e)
        elif not out[seen[k]]['titles'] and e['titles']:
            out[seen[k]] = e
    return out or tudelft_names_only(h)


FORMATS['tudelft_people_union'] = (tudelft_people_union, re.compile(r'(?!)'))


_TUDELFT_ROOM = re.compile(r'^(?:HB|EWI|B|S|LB|PB)?\s*\d{1,2}[.\s]\d{2,3}(?:\.\d+)?\b|^(?:HB|EWI|LB)\s*\d', re.I)


def tudelft_room_lines(h):
    """Embedded Software group site (es.ewi.tudelft.nl/people.html, 2016-2018): text headings 'Full professors', 'Assistant Professors', 'Postdocs', ... and per person a name line
    ('prof.dr. Koen Langendoen', 'dr. RangaRao Venkatesha Prasad (VP)', 'Marco Zuniga, PhD.') followed by the room line ('HB 09.310') and contact lines. Only names under a faculty
    heading whose next line is a room line are kept, the heading is the title as printed; the room line is read only to recognise the name line, never stored, and phone and
    e-mail lines are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    for t in soup(['script', 'style', 'noscript']):
        t.decompose()
    lines = [' '.join(x.split()) for x in soup.get_text('\n').split('\n')]
    lines = [x for x in lines if x]
    out, block = [], None
    for i, ln in enumerate(lines):
        if _TUDELFT_FACULTY_HEAD.match(ln) and len(ln) < 40:
            block = ln
        elif ln.lower() in ('home', 'people', 'research', 'teaching', 'publications', 'software', 'education', 'contact'):
            continue   # menu entries and each person's 'Publications' link are not group headings
        elif _TUDELFT_OTHER_HEAD.match(ln) and len(ln) < 60:
            block = None
        elif block and i + 1 < len(lines) and _TUDELFT_ROOM.match(lines[i + 1]) and _TUDELFT_NAME.match(ln) and len(ln.split()) <= 8:
            bare = re.sub(r'\s*\([^)]*\)', '', ln)
            bare = re.sub(r',?\s*(?:PhD|Ph\.D)\.?\s*$', '', bare)
            out.append(dict(name_listed=_tudelft_bare_name(bare.strip()), titles=[block] if re.search(r'professor', block, re.I) else [], homepage=None, profile=None,
                            division=block, quote_parts=[ln, block], quote_name=ln))
    return out


FORMATS['tudelft_room_lines'] = (tudelft_room_lines, re.compile(r'(?!)'))


_TUDELFT_DR_NAME = re.compile(r'^(?:(?:prof|dr|ir|drs|mr|ing)\.?\s*)+(?:ir\.\s*)?([^\W\d_][^\d@:;|/()]{3,50})$', re.I)


def tudelft_faculty_titled_lines(h):
    """SERG group site on TWiki (swerl.tudelft.nl/bin/view/Main/PeopleInvolved, 2015-2018): the text headings 'Faculty', 'Postdocs', 'PhD Students', 'Support', 'Former Group Members'
    and under 'Faculty' one line per person with the academic titles as printed ('prof. dr. Arie van Deursen', 'dr. ir. Felienne Hermans'); fte and affiliation fragments ('(0.2 fte)',
    '(also with', 'Infotron', ')') are separate lines and are skipped. Names are kept only inside the Faculty block (membership evidence; the printed rank word 'professor' is absent, so no title)."""
    soup = BeautifulSoup(h, 'html.parser')
    for t in soup(['script', 'style', 'noscript']):
        t.decompose()
    lines = [' '.join(x.split()) for x in soup.get_text('\n').split('\n')]
    lines = [x for x in lines if x]
    out, block = [], False
    for ln in lines:
        if ln.lower() == 'faculty':
            block = True
        elif block and (_TUDELFT_OTHER_HEAD.match(ln) or re.match(r'^former\s', ln, re.I)):
            block = False
        elif block:
            m = _TUDELFT_DR_NAME.match(ln)
            if m and len(ln.split()) <= 8:
                out.append(dict(name_listed=_tudelft_bare_name(ln), titles=[], homepage=None, profile=None, division='Faculty', quote_parts=[ln], quote_name=ln))
    return out


FORMATS['tudelft_faculty_titled_lines'] = (tudelft_faculty_titled_lines, re.compile(r'(?!)'))


def _ncsu_text(el):
    return ' '.join(el.get_text(' ', strip=True).split())

def _ncsu_person_name(printed):
    """The name as printed on an NC State listing, minus a leading 'Dr.' and a trailing ', Ph.D.' (the remainder stays a verbatim substring of the page text, so
    the row's quote still proves it). A 'Last, First' form ('Adams, Dr. Jacob'; 'Arellano, Consuelo') is kept as printed: reordering it would break the quote."""
    n = ' '.join(printed.split())
    n = re.sub(r',?\s*Ph\.?D\.?$', '', n)
    if ',' in n:
        return n
    return re.sub(r'^Dr\.?\s+', '', n).strip()



def ncsu_ece_people_cards(h):
    """NC State ECE people directory 2016-2018 (www.ece.ncsu.edu/people/, 'Primary Faculty'): div.peopleCard, name = div.peopleName link ('Adams, Dr. Jacob',
    the page's own words), title = span.peopleRank. E-mail, office and phone sit in div.peopleInfo and are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.peopleCard'):
        link = card.select_one('div.peopleName a[href]')
        rank = card.select_one('span.peopleRank')
        name = _ncsu_text(link) if link else ''
        title = _ncsu_text(rank) if rank else ''
        if not name or not title:
            continue
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=link['href'], division='Primary Faculty', quote_parts=[name, title]))
    return out


FORMATS['ncsu_ece_people_cards'] = (ncsu_ece_people_cards, re.compile(r'class="peopleCard"'))


def ncsu_ece_faculty_cards(h):
    """NC State ECE faculty list 2018-2026 (ece.ncsu.edu/faculty/, Divi/WP Views): div.staff-list with p.faculty-list-name (inside the profile link) and
    p.faculty-list-title. One unpaged page ('Primary Faculty'); the wpv_paged placeholder in its script is not a pager."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.staff-list'):
        name_el = card.select_one('p.faculty-list-name')
        title_el = card.select_one('p.faculty-list-title')
        name = _ncsu_text(name_el) if name_el else ''
        title = _ncsu_text(title_el) if title_el else ''
        if not name or not title:
            continue
        link = name_el.find_parent('a', href=True)
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=link['href'] if link else None, division='Primary Faculty', quote_parts=[name, title]))
    return out


FORMATS['ncsu_ece_faculty_cards'] = (ncsu_ece_faculty_cards, re.compile(r'class="faculty-list-name"'))


def ncsu_ece_any(h):
    """Dispatch for the ECE faculty slot: the 2016-2018 peopleCard directory or the 2018-2026 staff-list faculty page."""
    return ncsu_ece_people_cards(h) if 'class="peopleCard"' in h else ncsu_ece_faculty_cards(h)


FORMATS['ncsu_ece_any'] = (ncsu_ece_any, re.compile(r'class="peopleCard"|class="faculty-list-name"'))


_NCSU_STAFF_DIVISION = re.compile(r'^(?:staff|graduate (?:students?|teaching assistants?)|ph\.?d\.? students?|postdocs?|visitors?|administration)$', re.I)


def ncsu_wp_person_cards(h):
    """NC State WordPress 'ncstate-theme-v4' people lists (CS /group/faculty/, Statistics and Analytics /group/faculty/, ISE /faculty-and-staff/ and the
    /people/ archives): div.person-card, name = a.name, title = p.title (the card's own words, ellipsis kept). The nearest preceding group heading
    (h2.group-title, h3.group-heading, h2.wp-block-heading) is kept as `division`; cards under staff, student, postdoc, visitor or administration headings are
    dropped. Phone, e-mail (Cloudflare-obfuscated) and focus-area lines are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.person-card'):
        name_el = card.select_one('a.name')
        title_el = card.select_one('p.title')
        name = _ncsu_text(name_el) if name_el else ''
        title = _ncsu_text(title_el) if title_el else ''
        if not name or not title:
            continue
        head = card.find_previous(['h2', 'h3'], class_=re.compile(r'group-title|group-heading|wp-block-heading'))
        division = _ncsu_text(head) if head else None
        if division and _NCSU_STAFF_DIVISION.match(division):
            continue
        row = dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=name_el.get('href'), division=division, quote_parts=[name, title])
        same = [i for i, r in enumerate(out) if r['profile'] and r['profile'] == row['profile']]
        if same:   # CS /group/faculty/ lists everyone under 'Leadership', then again under each sub-group: keep one row, the sub-group's division
            out[same[0]] = row
        else:
            out.append(row)
    return out


FORMATS['ncsu_wp_person_cards'] = (ncsu_wp_person_cards, re.compile(r'class="person-card"'))


def ncsu_cs_speakerboxes(h):
    """NC State CS 'All Faculty' directory, PHP site 2016-2019 (csc.ncsu.edu/directories/faculty.php): div.speakerbox, name = h1.speaker link ('Dr. Stanley
    Ahalt'), title = the first h2 after it. A box whose first h2 is empty (administration entries) has no title and is dropped. The second h2 (office and phone)
    and the third (e-mail) are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('div.speakerbox'):
        link = box.select_one('.speaker a[href]')
        heads = box.find_all('h2')
        name = _ncsu_text(link) if link else ''
        title = _ncsu_text(heads[0]) if heads else ''
        if not name or not title or re.search(r'phone:|@', title):
            continue
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=link['href'], division='All Faculty', quote_parts=[name, title]))
    return out


FORMATS['ncsu_cs_speakerboxes'] = (ncsu_cs_speakerboxes, re.compile(r'class="speakerbox"'))


def ncsu_cs_people_container(h):
    """NC State CS 'All Faculty' directory, Bootstrap PHP site 2020-2025 (csc.ncsu.edu/directories/faculty.php): div.person inside div.people_container, name =
    h5.speaker link, title = the first h6 of the info list (long titles are cut with an ellipsis by the page; kept as printed). Office, phone and e-mail h6
    lines are never read; a person with no title h6 (the first line is an office or number) is dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for box in soup.select('div.person'):
        link = box.select_one('.speaker a[href]')
        heads = box.select('ul h6')
        name = _ncsu_text(link) if link else ''
        title = _ncsu_text(heads[0]) if heads else ''
        if not name or not title or re.search(r'@| AT ncsu|^\d[\d\s.-]*$|\b(?:EB|Venture|Hall|Engineering Building)\b.*\d|^\d{2,4}[A-Z]?\s', title):
            continue
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=link['href'], division='All Faculty', quote_parts=[name, title]))
    return out


FORMATS['ncsu_cs_people_container'] = (ncsu_cs_people_container, re.compile(r'class="people_container"|class="person col-'))


def ncsu_cs_any(h):
    """Dispatch for the NC State CS faculty slot: speakerbox directory (2016-2019), people_container directory (2020-2025), WordPress person cards (2025-2026)."""
    if 'class="person-card"' in h:
        return ncsu_wp_person_cards(h)
    if '<th>Position</th>' in h and 'table-striped' in h:
        return ncsu_cs_category_table(h)
    if 'class="people_container"' in h or 'class="person col-' in h:   # 2017-2018: div.row#profile > div.person.col-lg-5, e-mail written 'name AT ncsu.edu'
        return ncsu_cs_people_container(h)
    return ncsu_cs_speakerboxes(h)


FORMATS['ncsu_cs_any'] = (ncsu_cs_any, re.compile(r'class="person-card"|class="people_container"|class="person col-|class="speakerbox"|<table class="table table-striped">\s*<th>Name</th>\s*<th>Position</th>'))


def ncsu_stat_faculty_table(h):
    """NC State Statistics faculty directory 2016-2019 (www.stat.ncsu.edu/people/faculty.php, adjunct.php, emeritus.php): table rows, name = span.title in the first
    cell ('Arellano, Consuelo', the page's own words), title = the second cell (rank). The page shows one alphabetic group (A..F, G..H, I..N, O..S, T..Z; the
    pager is `faculty.php?page_group=N`, not recognised by is_paged), so each group is its own slot. E-mail, website, office and phone cells are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for tr in soup.select('table tr'):
        cells = tr.find_all('td', recursive=False)
        if len(cells) < 2:
            continue
        name_el = cells[0].select_one('span.title') or cells[0]
        name = _ncsu_text(name_el)
        title = _ncsu_text(cells[1])
        if not name or not title:
            continue
        site = cells[2].find('a', href=lambda x: x and x.startswith('http') and 'mailto' not in x) if len(cells) > 2 else None
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=site['href'] if site else None, profile=None, division=None, quote_parts=[name, title]))
    return out


FORMATS['ncsu_stat_faculty_table'] = (ncsu_stat_faculty_table, re.compile(r'class="controls"[^>]*>\s*<li><span class="title">Statistics (?:Faculty|Adjunct|Emeritus)'))


_NCSU_NONFACULTY_TITLE = re.compile(r'\bgraduate\b|\bstudents?\b|\bpost[- ]?doc|\badvisors?:|\bvisitor\b|\bundergraduate\b|\bambassador\b|\bintern\b|\bgrad\b', re.I)


def ncsu_wp_directory_entries(h):
    """NC State 'Hillsborough' WordPress directories: ISE /directory/ 2017-2026 (div.directory-entry, one page with research-area tabs that repeat people; a
    person is kept once) and Statistics /people/ 2019-2020 (div.directory_entry, everyone on one page), plus the ISE /people/ archive cards (div.person_card).
    name = p.name (or the card's strong link), title = p.title (the page's own words). Entries whose title names a student, graduate assistant, postdoc,
    visitor or advisor are dropped unless it also says professor or lecturer ('Graduate Professor') (the pages mix groups); e-mail and phone lines are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    seen = set()
    for entry in soup.select('div.directory-entry, div.directory_entry, div.person_card'):
        name_el = entry.select_one('p.name') or entry.select_one('a > p > strong')
        title_el = entry.select_one('p.title')
        name = _ncsu_text(name_el) if name_el else ''
        title = _ncsu_text(title_el) if title_el else ''
        if not name or not title or (_NCSU_NONFACULTY_TITLE.search(title) and not re.search(r'professor|lecturer', title, re.I)):
            continue
        link = entry.find('a', href=lambda x: x and '/people/' in x)
        profile = link['href'] if link else None
        key = profile or name
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=profile, division=None, quote_parts=[name, title]))
    return out


FORMATS['ncsu_wp_directory_entries'] = (ncsu_wp_directory_entries, re.compile(r'class="directory[-_]entry|class="person_card'))


def ncsu_iaa_staff_table(h):
    """NC State Institute for Advanced Analytics 'Faculty and Staff' page, hand-built table site (analytics.ncsu.edu/?page_id=3, 2016-): table rows with
    <dd><strong>Name, Ph.D.</strong><br/>Title</dd>. The name is kept as printed, the title is the text after the line break. The contact-information link and
    photo are never read; rows whose dd has no title line are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    cells = soup.select('table dl dd') or [td for td in soup.select('table td') if td.find('strong') is not None]   # 2025-: plain cell, no dl/dd
    for dd in cells:
        strong = dd.find('strong')
        if strong is None:
            continue
        name = _ncsu_text(strong)
        title = ' '.join(' '.join(t for t in dd.stripped_strings if t != strong.get_text(' ', strip=True) and t != 'Email').split())
        if not name or not title:
            continue
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=None, division=None, quote_parts=[name, title]))
    return out


FORMATS['ncsu_iaa_staff_table'] = (ncsu_iaa_staff_table, re.compile(r'<(?:dd|td[^>]*)>(?:<a [^>]*>)?<strong>[^<]+</strong>(?:</a>)?<br\s*/?>'))


def ncsu_stat_any(h):
    """Dispatch for the NC State Statistics faculty slot: the 2016-2019 faculty.php table, the 2019-2020 /people/ directory entries, the 2021-2026 group cards."""
    if 'class="person-card"' in h:
        return ncsu_wp_person_cards(h)
    if re.search(r'class="directory[-_]entry', h):
        return ncsu_wp_directory_entries(h)
    return ncsu_stat_faculty_table(h)


FORMATS['ncsu_stat_any'] = (ncsu_stat_any, re.compile(r'class="person-card"|class="directory[-_]entry|class="controls"[^>]*>\s*<li><span class="title">Statistics (?:Faculty|Adjunct|Emeritus)'))


def ncsu_ise_any(h):
    """Dispatch for the NC State ISE faculty slot: /directory/ directory entries (2017-2025) or, on the 2026 site, group cards (faculty-and-staff)."""
    if 'class="person-card"' in h:
        return ncsu_wp_person_cards(h)
    return ncsu_wp_directory_entries(h)


FORMATS['ncsu_ise_any'] = (ncsu_ise_any, re.compile(r'class="person-card"|class="directory[-_]entry|class="person_card'))


def ncsu_iaa_any(h):
    """Dispatch for the NC State Institute for Advanced Analytics faculty slot: the hand-built staff table (2016-2025) or the 2026 group cards."""
    if 'class="person-card"' in h:
        return ncsu_wp_person_cards(h)
    return ncsu_iaa_staff_table(h)


FORMATS['ncsu_iaa_any'] = (ncsu_iaa_any, re.compile(r'class="person-card"|<(?:dd|td[^>]*)>(?:<a [^>]*>)?<strong>[^<]+</strong>(?:</a>)?<br\s*/?>'))


def ncsu_cs_category_table(h):
    """NC State CS per-rank directory pages 2017-2018 (csc.ncsu.edu/directories/professors.php, associate.php, assistant.php, teaching.php, lecturer.php, adjunct.php,
    emeritus.php): table.table-striped with Name | Position | Office | Phone | Email; name = the first cell's link, title = the Position cell (the page's own words).
    The page's h2 ('Full Professors') is kept as `division`. These pages are the rank source for 2017-2018 because the 'All Faculty' page of those years prints
    no title. Office, phone and e-mail cells are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    head = soup.select_one('div.top h2')
    division = _ncsu_text(head) if head else None
    out = []
    for tr in soup.select('table.table-striped tr'):
        cells = tr.find_all('td', recursive=False)
        link = cells[0].find('a', href=True) if cells else None
        if link is None or len(cells) < 2:
            continue
        name, title = _ncsu_text(link), _ncsu_text(cells[1])
        if not name or not title:
            continue
        out.append(dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=link['href'], division=division, quote_parts=[name, title]))
    return out


FORMATS['ncsu_cs_category_table'] = (ncsu_cs_category_table, re.compile(r'<table class="table table-striped">\s*<th>Name</th>\s*<th>Position</th>'))


def ncsu_catalog_faculty(h):
    """NC State Graduate Catalog department page (catalog.ncsu.edu/graduate/<college>/<program>/, CourseLeaf, Faculty tab): div.sc_faculty with h3 rank groups
    (Department Head, Professors, ...) and li = span.facName plus an optional span.facTitle. Ladder step 3 (dated publication): the capture date is the edition date.
    title = the facTitle when printed, otherwise the group heading (the page's own words); the group heading is kept as `division`. A person listed under several
    groups is kept once, under the first group with a title of its own, else the first group."""
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], {}
    box = soup.select_one('div.sc_faculty')
    if box is None:
        return out
    for head in box.find_all('h3'):
        group = _ncsu_text(head)
        ul = head.find_next_sibling('ul')
        for li in ul.find_all('li', recursive=False) if ul else []:
            name_el = li.select_one('span.facName')
            if name_el is None:
                continue
            name = _ncsu_text(name_el)
            t = li.select_one('span.facTitle')
            title = _ncsu_text(t) if t else group
            row = dict(name_listed=_ncsu_person_name(name), titles=[title], homepage=None, profile=None, division=group, quote_parts=[name, title])
            if name in seen:
                if t and out[seen[name]]['titles'][0] == out[seen[name]]['division']:
                    out[seen[name]] = row
                continue
            seen[name] = len(out)
            out.append(row)
    return out


FORMATS['ncsu_catalog_faculty'] = (ncsu_catalog_faculty, re.compile(r'<div class="sc_faculty">'))

def cuboulder_cs_people_table(h):
    """CU Boulder CS, Drupal 7 'Web Express' site 2016-2020. Two page layouts, one format. (a) /cs/our-people (2016-2017): ONE views table of every group; the first and
    last name sit in field-first-name / field-last-name inside the profile link, the job title in field-job-title. (b) /cs/faculty (2017-2020): one table per group
    under h2.people-list-group-title (Faculty, Affiliated Faculty, Adjunct ..., Researcher), name in td.person-table-name strong a, titles in div.person-job-titles
    ('&bull;'-separated). The group heading is kept as `division`. Office, e-mail and phone cells are never returned."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for td in soup.select('td.person-table-name'):
        link = td.select_one('strong a[href]')
        name = clean(str(link)) if link else ''
        if not name:
            continue
        job = td.select_one('div.person-job-titles')
        titles = [t for t in (clean(x) for x in (re.split(r'\u2022|&bull;', job.decode_contents()) if job else [])) if t]
        section = ''
        table = td.find_parent('table')
        head = table.find_previous('h2', class_='people-list-group-title') if table else None
        if head:
            section = clean(str(head))
        out.append(dict(name_listed=name, titles=titles, profile=link['href'], homepage=None, division=section or None))
    if out:
        return out
    for td in soup.select('td.views-field-name'):
        first, last = td.select_one('.field-name-field-first-name .field-item'), td.select_one('.field-name-field-last-name .field-item')
        link = td.find('a', href=True)
        name = clean(f"{first.get_text(' ') if first else ''} {last.get_text(' ') if last else ''}")
        if not name:
            continue
        job = td.select_one('.field-name-field-job-title .field-item')
        title = clean(str(job)) if job else ''
        out.append(dict(name_listed=name, titles=[title] if title else [], profile=link['href'] if link else None, homepage=None, division=None))
    return out


FORMATS['cuboulder_cs_people_table'] = (cuboulder_cs_people_table, re.compile(r'(?!)'))


CUBOULDER_JOB_TYPES = {2: 'Faculty', 351: 'Staff', 335: 'Post-Baccalaureate Faculty & Staff', 230: 'Adjunct & Adjoint Faculty', 58: 'Affiliated Faculty',
                       493: 'Emeritus Faculty', 455: 'Graduate Student'}  # the site's own taxonomy_term/ucb_person_job_type names (the archived 20261007 term feed)


def cuboulder_cs_jsonapi(h):
    """CU Boulder CS, Drupal 10 site 2025-: the directory fills in the browser from /cs/jsonapi/node/ucb_person (50 per page, `links.next`). Archived pages of that
    feed are read directly: name from field_ucb_person_first_name + last_name, titles from field_ucb_person_title, the job-type group (Faculty, Staff, ...) as
    `division`, the path alias as `profile`. E-mail, phone, address and body fields are never returned."""
    try:
        data = json.loads(h)['data']
    except (ValueError, KeyError, TypeError):
        return []
    out = []
    for node in data:
        a = node.get('attributes', {})
        name = ' '.join(f"{a.get('field_ucb_person_first_name') or ''} {a.get('field_ucb_person_last_name') or ''}".split()) or ' '.join((a.get('title') or '').split())
        if not name:
            continue
        titles = [' '.join(t.split()) for t in (a.get('field_ucb_person_title') or []) if t and t.strip()]
        types = [CUBOULDER_JOB_TYPES.get((j.get('meta') or {}).get('drupal_internal__target_id')) for j in
                 ((node.get('relationships') or {}).get('field_ucb_person_job_type') or {}).get('data') or []]
        types = [t for t in types if t]
        alias = (a.get('path') or {}).get('alias')
        out.append(dict(name_listed=name, titles=titles, profile=alias, homepage=None, division=types[0] if types else None))
    return out


FORMATS['cuboulder_cs_jsonapi'] = (cuboulder_cs_jsonapi, re.compile(r'(?!)'))


def cuboulder_catalog_faculty(h):
    """CU Boulder catalog (catalog.colorado.edu, CourseLeaf) department page 2019-: the 'Faculty' tab, div.sc_faculty > p.keeptogether: 'Surname, Given' (a link to the
    campus experts page, or plain text), <br/>, then 'Title; degree, institution'. The name is turned given-first, the shown form kept as `quote_name`; the title is the text before
    the first ';' (degrees dropped); the experts link is the `profile`."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for p in soup.select('div.sc_faculty p.keeptogether'):
        br = p.find('br')
        shown = clean(''.join(str(x) for x in list(br.previous_siblings)[::-1])) if br else ''
        if not shown or ',' not in shown:
            continue
        rest = clean(''.join(str(x) for x in br.next_siblings))
        title = rest.split(';')[0].strip()
        last, given = [x.strip() for x in shown.split(',', 1)]
        link = p.find('a', href=True)
        out.append(dict(name_listed=f'{given} {last}'.strip(), quote_name=shown, titles=[title] if title else [], homepage=None, division=None,
                        **({'profile': link['href']} if link else {})))
    return out


FORMATS['cuboulder_catalog_faculty'] = (cuboulder_catalog_faculty, re.compile(r'(?!)'))


def brown_cs_profile_list(h):
    """Brown CS /people/faculty/ before the id-bearing cards (2016 to about 2022): one `ul.profile-list` per h2 section ('Regular Faculty', 'Adjunct
    Faculty', 'Post Docs', 'Visiting Faculty'; later 'Primary', 'Affiliated On Campus', 'Affiliated Off Campus', 'Post Doc'). The name is
    `li.profile-name` and the title `li.profile-title`, siblings in a nested list. Post docs, students and staff are dropped; a title without a
    professorial word is kept only inside a faculty section, with the section heading as a second title line. Research areas, offices and
    contact lines are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for name in soup.select('#content li.profile-name'):
        role = name.find_next_sibling('li', class_='profile-title')
        heading = name.find_previous('h2')
        division = clean(str(heading)) if heading else ''
        if role is None or re.search(r'post\s*-?\s*docs?|student|staff|information for', division, re.I):
            continue
        shown, title = clean(str(name)), clean(str(role))
        ranked = bool(re.search(r'professor|lecturer|^(?:emeritus\s+)?faculty$', title, re.I))
        if not ranked and not re.search(r'faculty', division, re.I):
            continue
        titles = [title] if ranked else [title, division]
        links = [a for a in name.find_next_siblings('li', class_='profile-link')[:1] for a in a.select('a[href]')]
        profile = next((a['href'] for a in links if clean(str(a)) == 'Profile'), None)
        home = next((a['href'] for a in links if clean(str(a)) == 'Home Page'), None)
        out.append(dict(name_listed=shown, titles=titles, homepage=home, profile=profile, division=division,
                        quote_parts=[shown, *titles]))
    return out


def brown_cs_faculty_any(h):
    """Brown CS faculty page, every era: the id-bearing role-heading cards (`brown_cs_faculty`) or the older nested profile list."""
    return brown_cs_faculty(h) if re.search(r'<li id="[^"]+"><img', h) else brown_cs_profile_list(h)


FORMATS['brown_cs_profile_list'] = (brown_cs_profile_list, re.compile(r'(?!)'))
FORMATS['brown_cs_faculty_any'] = (brown_cs_faculty_any, re.compile(r'(?!)'))


def brown_apma_old_table(h):
    """Brown Applied Mathematics on www.brown.edu/academics/applied-mathematics/people/faculty (2016 to 2021): a Drupal page with one table row per
    person, the second cell holding name, title, room, telephone and address on separate lines. Only the name and the title line are kept; the
    room, telephone and address lines are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    body = soup.select_one('#body-content') or soup
    out = []
    for tr in body.select('tr'):
        tds = tr.find_all('td')
        if len(tds) < 2:
            continue
        lines = [' '.join(t.split()) for t in tds[-1].get_text('|', strip=True).split('|') if t.strip()]
        if len(lines) < 2:
            continue
        link = next((a for a in tds[-1].find_all('a', href=True) if not re.match(r'(?i)mailto|/cdn-cgi', a['href'].strip())), None)
        out.append(dict(name_listed=lines[0], titles=[lines[1]], homepage=None, division=None, quote_parts=[lines[0], lines[1]],
                        **({'profile': link['href']} if link else {})))
    return out


def brown_apma_any(h):
    """Brown Applied Mathematics faculty page, every era: the old table (2016-2021) or the appliedmath.brown.edu people cards (2021-)."""
    return brown_people_faculty(h) if re.search(r'people_item', h) else brown_apma_old_table(h)


FORMATS['brown_apma_old_table'] = (brown_apma_old_table, re.compile(r'(?!)'))
FORMATS['brown_apma_any'] = (brown_apma_any, re.compile(r'(?!)'))


def brown_engn_old_table(h):
    """Brown School/Division of Engineering on www.brown.edu/academics/engineering/people/faculty (2016 to 2020): one table per rank heading ('Professors',
    'Professors (Research)', 'Professors of the Practice', 'Joint/Affiliated Faculty', 'Lecturers', 'Adjunct Faculty', 'Emeriti Faculty', 'Visiting Faculty'),
    a row per person with the name in the first cell and the title in the second. Office, telephone, lab, e-mail and assistant cells are never kept.
    A bare 'Professor' title is joined with the section heading so the rank stays the page's own words."""
    soup = BeautifulSoup(h, 'html.parser')
    body = soup.select_one('#body-content') or soup
    def cell_text(cell):
        # Inline markup can split a name or precede punctuation. Only an
        # explicit line break supplies a separator in the printed cell.
        for br in cell.find_all('br'):
            br.replace_with(' ')
        return ' '.join(cell.get_text('').split())

    out = []
    for tr in body.select('tr'):
        tds = tr.find_all('td')
        if len(tds) < 2:
            continue
        name = cell_text(tds[0])
        title = cell_text(tds[1])
        if not name or not title or '@' in name:
            continue
        heading = tr.find_previous('h2')
        division = ' '.join(heading.get_text(' ', strip=True).split()) if heading else None
        link = tds[0].find('a', href=True)
        titles = [title] if re.search(r'professor|lecturer', title, re.I) else [title, division] if division else [title]
        out.append(dict(name_listed=name, titles=titles, homepage=None, division=division, quote_parts=[name, *titles],
                        **({'profile': link['href']} if link else {})))
    return out


FORMATS['brown_engn_old_table'] = (brown_engn_old_table, re.compile(r'(?!)'))


def brown_dsi_old_list(h):
    """Brown Data Science Initiative on www.brown.edu/initiatives/data-science/people/affiliated-faculty (2019 to 2023): `ul.people-list`, one
    `li.person` per name (`h3.field-content`) and position (`p.person-position`). The e-mail paragraph is never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('ul.people-list li.person'):
        name, pos = li.select_one('h3'), li.select_one('.person-position')
        if not name or not pos:
            continue
        shown, title = clean(str(name)), clean(str(pos))
        link = name.find('a', href=True)
        out.append(dict(name_listed=shown, titles=[title], homepage=None, division='Affiliated Faculty', quote_parts=[shown, title],
                        **({'profile': link['href']} if link else {})))
    return out


def brown_dsi_any(h):
    """Brown DSI people page, every era: the 2019-2023 affiliated-faculty list or the dsi.brown.edu people cards."""
    return brown_people_faculty(h) if re.search(r'people_item', h) else brown_dsi_old_list(h)


def brown_engn_any(h):
    """Brown Engineering faculty page, every era: the 2016-2020 rank tables or the engineering.brown.edu people cards."""
    return brown_people_faculty(h) if re.search(r'people_item', h) else brown_engn_old_table(h)


FORMATS['brown_dsi_old_list'] = (brown_dsi_old_list, re.compile(r'(?!)'))
FORMATS['brown_dsi_any'] = (brown_dsi_any, re.compile(r'(?!)'))
FORMATS['brown_engn_any'] = (brown_engn_any, re.compile(r'(?!)'))


def beihang_faculty_embedded(h):
    """The complete client-side `ret` array of Beihang's 全体教师 pages.

    Keep each object's explicit rank, appointment qualifier and personal-site
    link. Article dates, biographies and contact fields establish no roster date.
    """
    import json
    if not re.search(r'id=["\']showdatainfo["\']', h):
        return []
    starts = list(re.finditer(r'\bvar\s+ret\s*=\s*(\[)', h))
    if len(starts) != 1:
        return []
    decoder = json.JSONDecoder()
    pos = starts[0].end(1)
    out = []
    while True:
        pos = re.match(r'\s*', h[pos:]).end() + pos
        if h[pos:pos + 1] == ']':
            return out
        item, end = decoder.raw_decode(h, pos)
        raw = h[pos:end]
        if not isinstance(item, dict) or item.get('treename') != '全体教师':
            raise ValueError('Beihang faculty array contains an unreviewed record type')
        name = item.get('showTitle')
        properties = item.get('fields') or {}
        title = properties.get('zc') or ''
        qualifier = item.get('showIntroTitle') or ''
        if not isinstance(name, str) or not name.strip() or not isinstance(title, str):
            raise ValueError('Beihang faculty array has no literal name or role field')
        if not isinstance(qualifier, str):
            raise ValueError('Beihang faculty array has an invalid appointment qualifier')
        name_field = re.search(r'"showTitle"\s*:\s*"(?:\\.|[^"\\])*"', raw)
        role_field = re.search(r'"zc"\s*:\s*"(?:\\.|[^"\\])*"', raw) if title else None
        fields = [name_field] + ([role_field] if title else [])
        if any(field is None for field in fields):
            raise ValueError('Beihang faculty fields cannot be quoted from their own record')
        quote = raw[min(field.start() for field in fields):max(field.end() for field in fields)]
        if '@' in quote or re.search(r'"(?:yx|bgdd|showAbstract)"\s*:', quote):
            raise ValueError('Beihang faculty quote would retain contact or biography fields')
        entry = dict(name_listed=name.strip(), titles=[title] if title else [], profile=item.get('url'),
                     homepage=properties.get('grzy') if isinstance(properties.get('grzy'), str) else None,
                     division=None, quote_raw=quote)
        if qualifier.strip():
            qualifier_field = re.search(r'"showIntroTitle"\s*:\s*"(?:\\.|[^"\\])*"', raw)
            if qualifier_field is None:
                raise ValueError('Beihang appointment qualifier cannot be quoted from its own record')
            entry['titles'].append(qualifier.strip())
            entry['quote_raw_parts'] = [quote, qualifier_field.group()]
        out.append(entry)
        pos = re.match(r'\s*', h[end:]).end() + end
        if h[pos:pos + 1] == ',':
            pos += 1
        elif h[pos:pos + 1] != ']':
            raise ValueError('Beihang faculty array is truncated')


def korea_professor_cards(h):
    """Retain the explicitly selected professor category, without inventing a subrank.

    A department heading alone supplies no role. The active Professor category
    distinguishes the ordinary roster from its separate Professor Emeriti page;
    security lists print their full-time, adjunct or visiting category directly.
    """
    soup = BeautifulSoup(h, 'html.parser')
    heading = soup.select_one('h3.content-h3-small')
    if heading is None:
        heading = next((x for x in soup.find_all('h3') if x.get_text(' ', strip=True) in
                        {'Full-time Professors', 'Adjunct Professors', 'Visiting Professors', 'Professor Emeriti'}), None)
    if heading is None:
        return []
    label = ' '.join(heading.get_text(' ', strip=True).split())
    category = label if label in {'Full-time Professors', 'Adjunct Professors', 'Visiting Professors', 'Professor Emeriti'} else None
    if label in {'Dept of Computer science and Engineering', 'Dept of Artificial Intelligence'}:
        active = [a for a in soup.select('a.active[href]') if a.get_text(' ', strip=True) == 'Professor'
                  and a.get('href') == '/en_info/about/fulltime_computer.do']
        if active:
            category = 'Professor'
    out = []
    for dt in soup.select('div.pro_list > div > a > dl > dt'):
        name = ' '.join(dt.get_text(' ', strip=True).split())
        link = dt.find_parent('a')
        href = link.get('href') if link else None
        if name:
            out.append(dict(name_listed=name, titles=[category] if category else [],
                            quote_parts=[name, label] + ([category] if category and category != label else []), division=label,
                            profile=href if href and not href.startswith('#') else None, homepage=None))
    return out


def korea_professor_page_proof(h):
    """The actual selected page and advertised last page of one category."""
    import urllib.parse
    soup = BeautifulSoup(h, 'html.parser')
    selected = soup.select('.paging a.selected')
    if len(selected) != 1 or not selected[0].get_text(strip=True).isdigit():
        raise ValueError('Korea faculty pager has no unique printed current page')
    current = int(selected[0].get_text(strip=True))
    numbers = {int(a.get_text(strip=True)) for a in soup.select('.paging a') if a.get_text(strip=True).isdigit()}
    for a in soup.select('.paging a[href]'):
        params = dict(urllib.parse.parse_qsl(a['href'].split('?', 1)[-1]))
        if 'article.offset' in params and 'articleLimit' in params:
            offset, limit = int(params['article.offset']), int(params['articleLimit'])
            if limit <= 0 or offset < 0 or offset % limit:
                raise ValueError('Korea faculty pager has an invalid offset')
            numbers.add(offset // limit + 1)
    entries = korea_professor_cards(h)
    labels = {e['division'] for e in entries}
    if len(labels) != 1 or current < 1:
        raise ValueError('Korea faculty page lacks one source-bound category')
    category = labels.pop()
    dept = {'Dept of Computer science and Engineering': 'CSE', 'Dept of Artificial Intelligence': 'AI',
            'Full-time Professors': 'SEC', 'Adjunct Professors': 'SEC', 'Visiting Professors': 'SEC'}.get(category)
    if dept is None:
        raise ValueError('Korea faculty category does not identify a reviewed department')
    return dict(page=current, total=max(numbers), category=category, entries=len(entries), dept=dept)


def korea_professor_pages_complete(proofs, categories, dept):
    """Every advertised page must occur exactly once within each category."""
    expected = set(categories or [])
    required = {'CSE': {'Dept of Computer science and Engineering'}, 'AI': {'Dept of Artificial Intelligence'},
                'SEC': {'Full-time Professors', 'Adjunct Professors', 'Visiting Professors'}}
    if expected != required.get(dept) or {p['category'] for p in proofs} != expected:
        return False
    for category in expected:
        pages = [p for p in proofs if p['category'] == category]
        totals = {p['total'] for p in pages}
        if len(totals) != 1:
            return False
        total = totals.pop()
        if len(pages) != total or {p['page'] for p in pages} != set(range(1, total + 1)):
            return False
    return True


def korea_data_science_head(h):
    """One explicit head statement; partial evidence, never a full DS roster."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for node in soup.select('.major-intro p.prof-tit'):
        text = ' '.join(node.get_text(' ', strip=True).split())
        match = re.fullmatch(r'Head of the Data Science Prof\. (.+)', text)
        if match:
            out.append(dict(name_listed=match[1], titles=['Prof.'], quote_parts=[text],
                            profile=None, homepage=None, division='Head of the Data Science'))
    return out


FORMATS.update({
    'beihang_faculty_embedded': (beihang_faculty_embedded, re.compile(r'(?!)')),
    'korea_professor_cards': (korea_professor_cards, re.compile(r'(?!)')),
    'korea_data_science_head': (korea_data_science_head, re.compile(r'(?!)')),
})


def umn_cs_d7_faculty(h):
    """UMN CS&E Faculty Directory on the legacy Drupal 7 host www.cs.umn.edu/people/faculty (2016-2020): a grid table per section
    ('Tenured and Tenure Track Faculty', 'Instructors', 'Emeritus Faculty', 'In Memoriam'), one cell per person with the name in
    `strong.field-content` (a link from 2019 on). The page prints no per-person rank, so the section heading is the title. Photo, email
    (script-written), phone and office lines are never kept. 'In Memoriam' lists deceased faculty, not an appointment: skipped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.select('h2.pane-title'):
        section = clean(str(head))
        if re.search(r'memoriam', section, re.I):
            continue
        pane = head.find_parent(class_=re.compile(r'\bpane\b')) or head.parent
        for cell in pane.select('td.noborder'):
            nm = cell.select_one('.views-field-title strong.field-content')
            if not nm:
                continue
            name = clean(str(nm))
            link = nm.find('a', href=True)
            home = cell.select_one('.views-field-field-quick-links-links a[href]')
            out.append(dict(name_listed=name, titles=[section], profile=link['href'] if link else None,
                            homepage=home['href'] if home else None, division=None, quote_parts=[name, section]))
    return out


FORMATS['umn_cs_d7_faculty'] = (umn_cs_d7_faculty, re.compile(r'view-id-instructors|views-field-field-umn-experts-url'))


def umn_cse_people_listing(h):
    """UMN CS&E faculty & instructor directory on the Drupal 10 college site cse.umn.edu/cs (2024-): `people-listing` blocks of `views-row`
    cards (name link in `.people-title`, printed rank in `.people-jobroles`). The first block has no heading; 'Retired Faculty' follows
    with cards that print no rank (the heading is the title) and 'In Memoriam' (skipped: deceased). Contact lines are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for block in soup.select('div.people-listing'):
        wrap = block.find_parent(class_='paragraph--type--content-listing-advanced-')
        head = wrap.select_one('h2.widget-title') if wrap else None
        section = clean(str(head)) if head else ''
        if re.search(r'memoriam', section, re.I):
            continue
        for row in block.select('div.views-row'):
            nm = row.select_one('.people-title')
            if not nm:
                continue
            name = clean(str(nm))
            role = row.select_one('.people-jobroles')
            title = clean(str(role)) if role else section
            if not name or not title:
                continue
            link = nm.find('a', href=True)
            out.append(dict(name_listed=name, titles=[title], profile=link['href'] if link else None, homepage=None, division=None,
                            quote_parts=[name, title]))
    return out


FORMATS['umn_cse_people_listing'] = (umn_cse_people_listing, re.compile(r'class="people-listing\b'))


def umn_scse_fac_staff(h):
    """UMN Duluth Swenson College site (scse.d.umn.edu, Drupal 10) department faculty list: `fac-staff__item` cards with the name in
    `h4.fac-staff-list__name` and the printed title in `.views-field-field-professional-title` (retired and emeritus titles are
    printed as such). Contact, office and photo lines are never kept. A card without a printed title is skipped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.fac-staff__item'):
        nm = card.select_one('.fac-staff-list__name')
        role = card.select_one('.views-field-field-professional-title')
        if not nm or not role:
            continue
        name, title = clean(str(nm)), clean(str(role))
        if not name or not title:
            continue
        link = nm.find('a', href=True)
        out.append(dict(name_listed=name, titles=[title], profile=link['href'] if link else None, homepage=None, division=None,
                        quote_parts=[name, title]))
    return out


FORMATS['umn_scse_fac_staff'] = (umn_scse_fac_staff, re.compile(r'fac-staff__item'))


def umn_duluth_cs_legacy(h):
    """UMN Duluth Computer Science faculty page on the legacy host www.d.umn.edu/cs (2016-2017H1, `faculty.html` and `faculty/index.html`):
    one `<h4>` per person in the form 'Dr. Name - Title' (honorifics Dr./Mr./Ms./Prof. are dropped from the name, the title is the page's
    own words after the dash). Biography, office, phone, email and homepage lines are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for h4 in soup.find_all('h4'):
        text = clean(str(h4))
        m = re.fullmatch(r'((?:Dr|Mr|Ms|Mrs|Prof)\.?\s+)?(.+?)\s+-\s+(.+)', text)
        if not m or not re.search(r'professor|instructor|lecturer|emerit|chair|dean|director', m.group(3), re.I):
            continue
        out.append(dict(name_listed=m.group(2), quote_name=text, titles=[m.group(3)], profile=None, homepage=None, division=None,
                        quote_parts=[text]))
    return out


FORMATS['umn_duluth_cs_legacy'] = (umn_duluth_cs_legacy, re.compile(r'<div class="facultyImage">'))


def umn_scse_fac_staff_d7(h):
    """UMN Duluth Swenson College site (scse.d.umn.edu, 2017H2-2021H1 Drupal 7 'Faculty & Staff Directory' of the Computer Science
    Department): `views-row` cards with the name in `h4.fac_staff_list__name` and the printed title in
    `.views-field-field-professional-title`. The name is printed with an honorific ('Dr.', none for some staff) and sometimes a degree
    ('Ph.D.', 'Ed.D'); both are dropped from name_listed and kept in quote_name. Office, email and phone lines are never kept.
    2017H2 prints two cards with no title: they are names-only entries (titles=[]), so that half-year is PARTIAL for ranks."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for nm in soup.select('h4.fac_staff_list__name'):
        card = nm.find_parent(class_='panel-panel-inner') or nm.parent
        role = card.select_one('.views-field-field-professional-title')
        shown = clean(str(nm))
        title = clean(str(role)) if role else ''
        if not shown:
            continue   # a card with a name but no printed title is kept as a names-only entry (titles=[]), never skipped
        name = re.sub(r'^(?:Dr|Mr|Ms|Mrs|Prof)\.?\s+', '', shown)
        name = re.sub(r'[,\s]+(?:Ph\.?\s?D\.?|Ed\.?\s?D\.?|M\.?\s?S\.?)\s*$', '', name).strip()
        link = nm.find('a', href=True)
        out.append(dict(name_listed=name, quote_name=shown, titles=[title] if title else [], profile=link['href'] if link else None,
                        homepage=None, division=None, quote_parts=[shown, title] if title else [shown]))
    return out


FORMATS['umn_scse_fac_staff_d7'] = (umn_scse_fac_staff_d7, re.compile(r'fac_staff_list__name'))


def umn_scse_any(h):
    """Duluth CS faculty list on scse.d.umn.edu in either template: Drupal 7 (2017H2-2021H1) or Drupal 10 (2021-)."""
    return umn_scse_fac_staff_d7(h) if 'fac_staff_list__name' in h else umn_scse_fac_staff(h)


FORMATS['umn_scse_any'] = (umn_scse_any, re.compile(r'fac_staff_list__name|fac-staff__item'))


def umn_cse_person_entries(h):
    """UMN CS&E faculty & instructor directory on cse.umn.edu/cs/faculty (2021H2-2023, Drupal 10 'person-entry-container' cards): sections
    ('Faculty', 'Instructors', 'Adjunct Professors', 'Retired Faculty', 'In Memoriam') are `h2.widget-title`; each card has the name link in
    `.person-name` and the printed title in `.field--name-field-person-job-title` (a card without one takes the section heading as its
    title). 'In Memoriam' is skipped (deceased). Email, phone and office fields are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.person-entry-container'):
        head = card.find_previous('h2', class_='widget-title')
        section = clean(str(head)) if head else ''
        if re.search(r'memoriam', section, re.I):
            continue
        nm = card.select_one('.person-name')
        if not nm:
            continue
        name = clean(str(nm))
        role = card.select_one('.field--name-field-person-job-title')
        title = clean(str(role)) if role else section
        if not name or not title:
            continue
        link = nm.find('a', href=True)
        out.append(dict(name_listed=name, titles=[title], profile=link['href'] if link else None, homepage=None, division=None,
                        quote_parts=[name, title]))
    return out


FORMATS['umn_cse_person_entries'] = (umn_cse_person_entries, re.compile(r'person-entry-container'))


def umn_cse_any(h):
    """CS&E faculty directory on cse.umn.edu in any of its templates: the 2020H2-2023 'person-entry-container' cards (faculty-directory, then
    faculty) or the 2024- `people-listing` cards (faculty-instructor-directory)."""
    return umn_cse_person_entries(h) if 'person-entry-container' in h else umn_cse_people_listing(h)


FORMATS['umn_cse_any'] = (umn_cse_any, re.compile(r'person-entry-container|class="people-listing\b'))


def ucl_cs_legacy_staff(h):
    """UCL Computer Science legacy site 2016-2025 (www.cs.ucl.ac.uk/people/): the 'Academic Staff' list after `<a name="academicstaff">` is a <ul> of
    <li><a href="<profile>"><strong>Name,</strong></a> Room ..., Phone ...</li> (TYPO3 tabs 2016-2019, a static page from 2020). Only that list is kept (the
    support, research and honorary lists are other anchors); the room and phone text is never read. title = the list's own heading 'Academic Staff'."""
    i = h.find('name="academicstaff"')
    if i < 0:
        return []
    j = h.find('</ul>', i)
    seg = h[i:j if j > 0 else len(h)]
    out, seen = [], set()
    for m in re.finditer(r'<li>\s*<a href="([^"]+)"[^>]*>\s*<strong>([^<]+)</strong>', seg):
        name = clean(m.group(2)).rstrip(',').strip()
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(dict(name_listed=name, titles=['Academic Staff'], homepage=None, profile=m.group(1), division='Academic Staff', quote_parts=[name, 'Academic Staff']))
    return out


FORMATS['ucl_cs_legacy_staff'] = (ucl_cs_legacy_staff, re.compile(r'name="academicstaff"'))


def ucl_cs_drupal_tables(h):
    """UCL Computer Science on the central Drupal site 2020-2025 (www.ucl.ac.uk/computer-science/people/computer-science-academic-staff): one <table> per initial
    letter, rows of Name | Role | Email cells. The name cell may link to the UCL IRIS/Profiles page (kept as `profile`) and carries an honorific that is dropped
    ('Professor Daniel Alexander', 'Dr Earl Barr', 'Prof ...'); title = the Role cell as printed; the Email cell is never read."""
    if not re.search(r'<th scope="col">Name</th>\s*<th scope="col">Role</th>', h):
        return []
    soup = BeautifulSoup(h, 'html.parser')
    out, seen = [], set()
    for tr in soup.find_all('tr'):
        tds = tr.find_all('td', recursive=False)
        if len(tds) < 2:
            continue
        name = clean(str(tds[0]))
        name = re.sub(r'^(?:Emeritus\s+)?(?:Professor|Prof\.?|Doctor|Dr\.?|Mr\.?|Mrs\.?|Ms\.?|Miss)\s+', '', name).strip()
        role = clean(str(tds[1]))
        if not name or name.lower() == 'name' or name in seen:
            continue
        seen.add(name)
        a = tds[0].find('a', href=True)
        out.append(dict(name_listed=name, titles=[role] if role else [], homepage=None, profile=a['href'] if a else None, division=None, quote_parts=[name, role]))
    return out


FORMATS['ucl_cs_drupal_tables'] = (ucl_cs_drupal_tables, re.compile(r'<th scope="col">Name</th>\s*<th scope="col">Role</th>'))


def ucl_cs_any(h):
    """UCL Computer Science dispatch: the legacy www.cs.ucl.ac.uk/people/ list (ucl_cs_legacy_staff) or the central-site Role tables (ucl_cs_drupal_tables)."""
    return ucl_cs_drupal_tables(h) if re.search(r'<th scope="col">Name</th>\s*<th scope="col">Role</th>', h) else ucl_cs_legacy_staff(h)


FORMATS['ucl_cs_any'] = (ucl_cs_any, re.compile(r'name="academicstaff"|<th scope="col">Name</th>\s*<th scope="col">Role</th>'))


def ucf_cs_old_cards(h):
    """UCF Department of Computer Science, www.cs.ucf.edu/people/index.php ('All Faculty', 2016 to 2019): one `div.faculty` card per person, the name
    in `span.facultynames` and the title in `span.nobold`. The card's e-mail and office lines are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for card in soup.select('div.faculty'):
        name = card.select_one('span.facultynames')
        title = card.select_one('span.nobold')
        if not name or not title:
            continue
        shown, job = clean(str(name)), clean(str(title))
        if shown and job:
            out.append(dict(name_listed=shown, titles=[job], homepage=None, division=None, quote_parts=[shown, job]))
    return out


FORMATS['ucf_cs_old_cards'] = (ucf_cs_old_cards, re.compile(r'(?!)'))


def ucf_cs_wp_people(h):
    """UCF Department of Computer Science, www.cs.ucf.edu/people/all-faculty/ and /people/faculty/ (WordPress UCF theme, 2019 to 2025):
    `li.ucf-post-list-item` with `strong.person-name` and `div.person-job-title`; the person page link is `a.person-link`."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('li.ucf-post-list-item'):
        name = li.select_one('.person-name')
        title = li.select_one('.person-job-title')
        if not name or not title:
            continue
        shown, job = clean(str(name)), clean(str(title))
        link = li.select_one('a.person-link')
        if shown and job:
            out.append(dict(name_listed=shown, titles=[job], homepage=None, division=None, quote_parts=[shown, job],
                            **({'profile': link['href']} if link and link.get('href') else {})))
    return out


FORMATS['ucf_cs_wp_people'] = (ucf_cs_wp_people, re.compile(r'(?!)'))


def ucf_cs_filter_gallery(h):
    """UCF Department of Computer Science, www.cs.ucf.edu/faculty-directory/ (Elementor filterable gallery, 2025 on): one
    `div.eael-filterable-gallery-item-wrap` per person, class `eael-cf-<group>` (faculty, affiliated, emeritus) for the section, the name in
    `h2.fg-item-title` and the title as the first line of `div.fg-item-content p`. The e-mail line is never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for item in soup.select('div.eael-filterable-gallery-item-wrap'):
        name = item.select_one('.fg-item-title')
        para = item.select_one('.fg-item-content p')
        if not name or not para:
            continue
        for a in para.find_all('a'):
            a.decompose()
        shown = clean(str(name))
        lines = [clean(x) for x in re.split(r'<br\s*/?>', para.decode_contents())]
        job = next((x for x in lines if x), '')
        group = next((c[len('eael-cf-'):].strip('-') for c in item.get('class', []) if c.startswith('eael-cf-')), None)
        link = item.select_one('.fg-item-title')
        link = link.find_parent('a') if link else None
        if shown and job:
            out.append(dict(name_listed=shown, titles=[job], homepage=None, division=group, quote_parts=[shown, job],
                            **({'profile': link['href']} if link and link.get('href') else {})))
    return out


FORMATS['ucf_cs_filter_gallery'] = (ucf_cs_filter_gallery, re.compile(r'(?!)'))


def ucf_cs_any(h):
    """UCF Department of Computer Science faculty page, every era: the 2016-2019 cards, the 2019-2025 WordPress list or the 2025 on gallery."""
    if 'eael-filterable-gallery-item-wrap' in h:
        return ucf_cs_filter_gallery(h)
    if 'ucf-post-list-item' in h:
        return ucf_cs_wp_people(h)
    return ucf_cs_old_cards(h)


FORMATS['ucf_cs_any'] = (ucf_cs_any, re.compile(r'(?!)'))


def cispa_faculty_wp2016(h):
    """CISPA WordPress site 2016 (cispa.saarland/about_cispa/faculty/): one block per person, the name as `strong.cispa` ('Backes, Michael'), the
    position in the `span` that follows ('Professor (UdS-CS), Fellow (MPI-SWS)'). Research areas, the personal-webpage link and portraits are never kept."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for strong in soup.select('strong.cispa'):
        name = clean(str(strong))
        span = strong.find_next_sibling('span')
        title = clean(str(span)) if span else ''
        if not name or not title:
            continue
        out.append(dict(name_listed=name, titles=[title], homepage=None, division='CISPA Faculty', quote_parts=[name, title]))
    return out


FORMATS['cispa_faculty_wp2016'] = (cispa_faculty_wp2016, re.compile(r'(?!)'))


def cispa_faculty_cards(h):
    """CISPA people page 2020-08 on (cispa.de/en/people, from 2025-07 cispa.de/en/about/people): `div.people-headline` sections ('Faculty', 'Postdoc',
    'Research Assistants', ...) each followed by `div.contact-card` cards; only the 'Faculty' section is kept. The card gives the name (`h3.contact-title`)
    and the profile link; it carries no title, so the title is the section heading, the page's own word. E-mail icons, research-area tags and images are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.select('div.people-headline'):
        title = clean(str(head.find('h3') or head))
        if title.lower() != 'faculty':
            continue
        for sib in head.find_next_siblings():
            if sib.name == 'div' and 'people-headline' in (sib.get('class') or []):
                break
            for card in sib.select('div.contact-card'):
                name_el = card.select_one('.contact-title')
                link = card.select_one('a.contact-contact[href]')
                name = clean(str(name_el)) if name_el else ''
                if not name:
                    continue
                out.append(dict(name_listed=name, titles=[title], homepage=None, division='Faculty', quote_parts=[name, title],
                                **({'profile': link['href']} if link else {})))
    return out


FORMATS['cispa_faculty_cards'] = (cispa_faculty_cards, re.compile(r'(?!)'))


def cispa_gallery_2019(h):
    """CISPA site 2019 to 2020-05 (cispa.saarland/people/gallery/): `h3` section headings ('Faculty', 'Research Group Leaders & Senior Researchers',
    'Postdoctoral Researchers', 'PhD Students & Scientific Staff', ...) each followed by portrait cards (`a` with an `h5` name split by <br>); the
    two leadership sections are kept, the title is the section heading (the cards carry none). The people database page of the same era lists everyone
    without a section, so it is not a roster. Images and mail icons are dropped."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for head in soup.find_all('h3'):
        title = clean(str(head))
        if title not in ('Faculty', 'Research Group Leaders & Senior Researchers'):
            continue
        for sib in head.find_next_siblings():
            if sib.name == 'h3':
                break
            for h5 in sib.select('h5'):
                name = clean(str(h5))
                if not name:
                    continue
                link = h5.find_parent('a', href=True)
                out.append(dict(name_listed=name, titles=[title], homepage=None, division=title, quote_parts=[name, title],
                                **({'profile': link['href']} if link else {})))
    return out


FORMATS['cispa_gallery_2019'] = (cispa_gallery_2019, re.compile(r'(?!)'))


def cispa_people_any(h):
    """CISPA people page, every era: the 2016 faculty blocks, the 2019-2020 gallery, or the 2020-08 on contact cards."""
    if 'class="cispa"' in h:
        return cispa_faculty_wp2016(h)
    if 'people-gallery' in h:
        return cispa_gallery_2019(h)
    return cispa_faculty_cards(h)


FORMATS['cispa_people_any'] = (cispa_people_any, re.compile(r'(?!)'))


_MONASH_PREFIX = re.compile(r'^((?:(?:Emeritus|Adjunct|Honorary|Visiting|Senior|Associate|Assoc|Assistant|Asst|Distinguished)\s+)*(?:Professor|Prof)|Dr|Mr|Mrs|Ms|Miss|Mx)\.?\s+(?=\S)', re.I)


def monash_find_researcher(h):
    """Monash Faculty of IT 'Find a researcher' (www.monash.edu/it/our-research/find-a-researcher 2016-2019, /it/research/find-a-researcher 2020-2023): result cards,
    h3.box-listing-element__heading > span = printed prefix + name ('Assoc Professor Rashina Hoda'), the 'View profile' link is the research-portal profile. The
    prefix is the title (the page's own words) and is cut from the name. A capture holds only the first 48 of the 'N researchers found' (the rest load by script), so
    is_paged flags it. Fields of research, images and every other line are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for hd in soup.select('h3.box-listing-element__heading'):
        printed = clean(str(hd))
        if not printed:
            continue
        m = _MONASH_PREFIX.match(printed)
        name = printed[m.end():].strip() if m else printed
        title = m.group(1) if m else None
        card = hd.find_parent('div', class_='result')
        a = card.find('a', href=re.compile(r'/persons/')) if card else None
        out.append(dict(name_listed=name, quote_name=printed, titles=[title] if title else [], profile=a['href'] if a else None, homepage=None, division=None))
    return out


FORMATS['monash_find_researcher'] = (monash_find_researcher, re.compile(r'<h3 class="box-listing-element__heading"><span>[^<]+</span></h3>'))


def monash_az_staff(h):
    """Monash Faculty of IT 'A-Z research staff' (www.monash.edu/it/our-research/A-Z-research-staff, 2017-2019): letter headings and <ul><li><a href='.../persons/slug'>Name</a> (2017) or table cells <td><a href='https://research.monash.edu/en/persons/slug'>Name</a> (2019);
    names only (no title), the research-portal profile as `profile`. The page lists about 100 of the faculty's researchers, not every staff member."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for a in soup.find_all('a', href=re.compile(r'/persons/')):
        if a.find_parent(['li', 'td']) is None:
            continue
        name = clean(str(a))
        if name:
            out.append(dict(name_listed=name, titles=[], profile=a['href'], homepage=None, division=None))
    return out


FORMATS['monash_az_staff'] = (monash_az_staff, re.compile(r'<h1>A-Z research staff</h1>'))


def monash_pure_persons(h):
    """Monash research portal (research.monash.edu/en/organisations/faculty-of-information-technology/persons/, Pure; 50 per page, '1 - 50 out of N', ?page=K for the
    rest): li (2021-) or div (2019) .grid-result-item, h3 (2019: h2).title link = name, ul.relations.organisations li = unit link plus span.minor.dimmed ' - Senior Lecturer' (the page's own title, one per
    unit line). All printed unit titles are kept; the first unit is `division`. E-mail items, photos and metrics are never read."""
    soup = BeautifulSoup(h, 'html.parser')
    out = []
    for li in soup.select('.grid-result-item'):
        a = li.select_one('h2.title a, h3.title a')
        if a is None:
            continue
        name = clean(str(a))
        titles, division = [], None
        for org in li.select('ul.relations.organisations li'):
            ol = org.find('a')
            if ol is not None and division is None:
                division = clean(str(ol))
            t = org.select_one('span.minor')
            t = re.sub(r'^[\s\-\u2013]+', '', clean(str(t))) if t else ''
            if t and t not in titles:
                titles.append(t)
        kind = li.select_one('p.type')
        if not titles and kind is not None:
            kind = re.sub(r'^Person:\s*', '', clean(str(kind)))   # 2019 pages print no unit title, only the person type ('Research')
            titles = [kind] if kind else []
        if name:
            out.append(dict(name_listed=name, titles=titles, profile=a.get('href'), homepage=None, division=division))
    return out


FORMATS['monash_pure_persons'] = (monash_pure_persons, re.compile(r'class="grid-result-item grid-result-item-\d+"'))


_monash_is_paged_base = is_paged


def is_paged(html):   # noqa: F811  Monash 'Find a researcher' loads its pages by script (div.pagination data-pagination ...start_rank=49), which the base test does not read
    if _monash_is_paged_base(html):
        return True
    if 'monash.edu' not in html:   # coordinator 12-11: the extra markers are Monash-only; other schools keep the base test unchanged
        return False
    return bool(re.search(r'class="pagination" data-pagination="[^"]*start_rank%3D\d+', html)) or bool(re.search(r'<nav class="pages" aria-label="Pagination">.*?\?page=\d+', html, re.S))


def uiuc_all_faculty_cards(h):
    """UIUC's static All Faculty directory, with only each card's printed role."""
    soup = BeautifulSoup(h, 'html.parser')
    legacy_cs = bool(soup.title and re.fullmatch(r'All Faculty\s*\|\s*Computer Science\s*\|\s*UIUC',
                                               ' '.join(soup.title.get_text(' ', strip=True).split()), re.I))
    out = []
    for section in soup.find_all('section'):
        heading = section.find('h2')
        if heading is None or not re.fullmatch(r'All\s+Faculty', heading.get_text(' ', strip=True), re.I):
            continue
        for card in section.select('.directory-list .item.person.cs'):
            if card.get('data-unit') != 'cs' and not (legacy_cs and card.get('data-unit') is None):
                continue
            name_node = card.select_one('.details .name')
            role_node = card.select_one('.details .title')
            if name_node is None:
                continue
            name = ' '.join(name_node.get_text(' ', strip=True).split())
            role = ' '.join(role_node.get_text(' ', strip=True).split()) if role_node else ''
            if not name:
                continue
            link = name_node.find('a', href=True)
            title, note = role, None
            start = re.search(r'\s*\(((?:starting|joining|arriving|beginning(?: on)?) [A-Za-z]+ (?:\d{1,2},? )?20\d{2})\)\s*$', role, re.I)
            if start:
                title, note = role[:start.start()].strip(), start.group(1)
            entry = dict(name_listed=name, titles=[title] if title else [],
                         profile=link['href'] if link else None, homepage=None, division=None,
                         quote_parts=[name] + ([role] if role else []))
            if note:
                entry['appointment_note'] = note
            out.append(entry)
    return out


FORMATS['uiuc_all_faculty_cards'] = (uiuc_all_faculty_cards, re.compile(r'class=["\'][^"\']*\bitem\b[^"\']*\bperson\b[^"\']*\bcs\b'))


def osu_stat_bux_people(h):
    """Read literal faculty sections and roles from OSU Statistics Bux cards."""
    soup = BeautifulSoup(h, 'html.parser')
    allowed = {'Chair, Faculty', 'Faculty', 'Emeriti (in residence)', 'Courtesy Faculty', 'Lecturers'}
    text = lambda tag: ' '.join(tag.get_text(' ', strip=True).split()) if tag else ''  # noqa: E731
    out = []
    for grid in soup.select('div.views-view-grid'):
        group = text(grid.find_previous_sibling('h2'))
        if group not in allowed:
            continue
        for card in grid.select('div.bux-person'):
            name = card.select_one('.bux-person__name a[href]')
            title = text(card.select_one('.bux-person__details'))
            shown = text(name)
            if not shown or not re.search(r'\b(?:professor|lecturer)\b', title, re.I):
                continue
            out.append(dict(name_listed=shown, titles=[title, group], homepage=None,
                            profile=name['href'], division=group, quote_parts=[shown, title, group]))
    return out


FORMATS['osu_stat_bux_people'] = (osu_stat_bux_people, re.compile(r'(?!)'))
