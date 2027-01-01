"""Lab-page audit: for every PI lab of a school, is there a lab page, are all its students and alumni in the build, and
are all its listed papers among the lab's papers? Every gap gets a reason from a fixed vocabulary (docs/LAB-PAGES.md).

One config-driven tool for every school (SCHOOLS below). It reuses the lab-page pass's own fetch and parse code instead
of forking it: the fetcher and capture stores of hierarchy/labpage-tools-princeton-mit (lpcap, lpev), its member
extractor (autom.extract) and publication extractor (pubx.extract), the cross-school name matcher (names.match), and
tools/labpage_recover.py for resolving listed papers to works and judging them under the build's own rule.

steps (each school; `all` runs discover -> recover -> audit)
  discover  network, run on Slurm (hierarchy/labpage-audit.slurm). For every PI lab without a lab-page record (never
            searched), with none found, or whose page was never captured: the department listing -> the PI's school
            profile -> its website/lab links; the DBLP person's homepage URLs (local dump extract); the PI's ORCID
            researcher URLs (orcid.org: recorded as never_contact_host while R-HOST-01 lists it, never fetched); earlier homepage finds and the PI's own evidence URLs; then the candidate
            site, its people / alumni / publications links, and up to three Wayback id_ captures (2016-2026) of each
            people or alumni page. For labs already recorded: the ORCID check, and alumni / publications links on the
            stored lab and people pages that were never captured. Every place checked is recorded with its date and
            result -> hierarchy/<school>/labpage-audit-discovery.json; captures -> labpage-audit-captures.sqlite.
  recover   network (OpenAlex, arXiv page 1). Every listed in-window paper that is not a lab paper goes through
            tools/labpage_recover.run in a private shadow tree (hierarchy/<school>/labpage-audit-recover/), so nothing
            the build reads changes: its parse (junk: talks, patents, theses, headings), resolution (sweep, PI works,
            arXiv, OpenAlex) and the build's rule (PI on the byline, appointment, school authorship or page 1) give each
            paper its reason. The accepted ones become proposed additions.
  audit     offline -> hierarchy/<school>/labpage-audit.jsonl.gz (one record per PI lab), labpage-additions.json
            (proposed students and papers, each with evidence and the admitting rule), and the school's summary row.
  summary   hierarchy/labpage-audit-summary.json and hierarchy/LABPAGE-AUDIT.md over the schools audited so far.

Fetching: robots.txt honoured, including groups naming ClaudeBot, anthropic-ai, Claude-Web (AI_AGENTS); at least 3 s
between requests to a host (Wayback 6 s); a bot challenge is stored and never retried, and that host is then read only
from existing Wayback id_ captures; dblp.org, Scholar and eScholarship are never fetched (lpcap.BLOCKED_RX); the
owner's e-mail is never sent. Schools whose charter marks hosts as never-used (Michigan: Deep Blue, news.umich.edu,
record.umich.edu) are read-only here (`read_only`): the audit reads that school's own lab-page outputs.

usage: labpage_audit.py discover|recover|audit|all <school> [--pi NAME ...]
       labpage_audit.py summary
"""
import argparse
import collections
import copy
import datetime
import fcntl
import gzip
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
import zlib
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_paths as P  # noqa: E402
import census_overrides as CO  # noqa: E402
from labpage_meta import clean_title_byline  # noqa: E402
import robots_d0106 as ROBOTS_D0106  # noqa: E402  (owner decision D-0106, opt-in: ATLAS_ROBOTS_D0106=1)
import student_decisions as SD  # noqa: E402
from pihier.common import AFF  # noqa: E402
import visiting as VIS  # noqa: E402

H = P.HIERARCHY
HT = Path(__file__).resolve().parents[1] / 'hierarchy'   # the tracked lab-page toolkits (hierarchy/labpage-tools-*) of THIS checkout or snapshot, not the main checkout's: a toolkit fix on a branch must be the code that runs (Georgia Tech friction 29)
WINDOW = (2016, 2026)
AI_AGENTS = ('ClaudeBot', 'anthropic-ai', 'Claude-Web', 'Claude-User', 'Claude-SearchBot')
HOST_GAP = 3.0
OPENALEX_FLOOR = 6000  # the shared key allows 10,000 credits a day (X-RateLimit-Limit): stop resolving below 6,000 left, ~4k a day at most
WAYBACK_GAP = 6.0
TODAY = datetime.date.today().isoformat()

# ---------------------------------------------------------------- reason vocabularies (docs/LAB-PAGES.md)
LAB_STATUS = ('found', 'none_found', 'not_applicable')
LAB_REASONS = {
    'lab_site': 'a lab or group site (its own site or page, naming a lab/group) exists and was audited',
    'pi_homepage_only_no_lab_site': "no lab site; the PI's own homepage is the lab page and was audited for students and papers",
    'no_web_presence_found': 'no homepage or lab site at the school profile, department listing, DBLP, ORCID, earlier finds or Wayback',
    'profile_only_no_homepage': 'only the department profile page exists (no homepage or lab site linked anywhere)',
    'site_dead_no_wayback': 'the known site no longer answers and Wayback holds no capture',
    'host_blocked_by_robots': "robots.txt disallows the site for our agent or for AI agents by name, and Wayback holds no capture",
    'host_challenge_no_wayback': 'the host serves a bot challenge and Wayback holds no capture',
    'host_access_blocked': "a candidate site's host could not be read (robots.txt unknown, no connection) and Wayback holds no capture; an access outcome, not proof that no site exists",
    'pi_left_school_site_moved': "the PI left the school; the live site is at the new institution and the school-era site is gone",
    'emeritus_or_admin_no_lab': 'emeritus or administrative appointment with no lab site',
    'new_arrival_no_site_yet': 'joined the school recently; no school lab site yet',
    'site_at_other_institution': "the only site found is at another institution (a joint or previous appointment), not this school's lab page",
}
STUDENT_PAGE_STATUS = ('audited', 'no_people_section', 'no_lab_page', 'page_not_captured')
STUDENT_REASONS = {
    'in_build': 'the listed person is a student record of this lab in the build',
    'not_a_student': 'listed under faculty / collaborators / staff, or a PI of the school, or reviewer-excluded as not a member',
    'outside_2016_2026': 'stated years end before 2016',
    'at_previous_school': "stated years end before the PI's appointment at this school (the PI's previous institution)",
    'undated_alumni_cannot_place': 'an undated alumni entry on a page of a lab older than the window: cannot be placed in 2016-2026 at this school',
    'not_in_people_section': 'a name on an archived capture outside any people heading (captures are not reviewed one by one)',
    'name_unresolved': 'a fragment, first name only, or not a person name',
    'merged_under_variant': 'in the build under another spelling of the same name (within this lab)',
    'dropped_by_review': 'in the reviewed corrections (hierarchy/student-corrections.json) as not this lab',
    'site_at_other_institution': "a people page of a lab at another institution (its host, or a header naming another school and never this one)",
    'shared_page_no_adviser': 'a people page several PIs share (a centre or group listing); the entry does not name this PI as adviser',
    'after_pi_left': "the PI left the school; the entry is undated or dated after the move (another institution's member)",
    'reviewer_excluded': 'the 2026-10-22 lab-page reviewer excluded the name or its section (non-person, collaborator, other lab)',
    'undated_cannot_place': 'the page lists members of every era without dates and the reviewer required dates',
    'evidence_not_in_build': 'in labpage-evidence.json but in no student record of the lab (a build-side loss to check)',
    'genuinely_missing': 'a listed member placeable in 2016-2026 at this school who is not in the build: a gap, proposed as an addition',
}
PAPER_PAGE_STATUS = ('audited', 'no_pubs_page', 'external_index_only', 'no_lab_page', 'page_not_captured', 'page_unparseable')
PAPER_REASONS = {
    'outside_window': 'listed year outside 2016-2026 (or the resolved work is)',
    'undated_entry': 'the entry shows no year and matches no lab paper',
    'not_a_paper': 'a talk, patent, thesis, award, service or news line, or a non-paper record',
    'parse_artifact': 'a heading, venue-only, author-only line or fragment cut out of the page, not an entry',
    'pi_not_author': "the resolved work's byline does not carry the PI (a student-only paper; R-PAP preamble (b))",
    'from_previous_school': "the work dates from before the PI's appointment at this school (R-PAP-01)",
    'outside_appointment': "the work falls outside the PI's reviewed periods and listed years at this school (R-PAP-01)",
    'other_institution_affiliation': "the PI's authorship lists only other institutions (R-PAP preamble (a))",
    'no_school_affiliation_evidence': "the PI's authorship lists no institution and page 1 does not tie the school to the PI",
    'unresolved_metadata': 'no OpenAlex, arXiv or proceedings record matches the listed title',
    'not_yet_resolved': 'the resolution step has not judged this entry yet',
    'genuinely_missing': 'resolves to a work that passes the build rule but is not a lab paper: proposed as an addition',
}

# ---------------------------------------------------------------- schools
PM = 'labpage-tools-princeton-mit'
class SchoolTable(dict):
    """The legacy schools' hand tables; any other charter school gets an entry from its charter (protocol schools since Michigan: pages in the
    school_web container, family 'michigan'), so a new school needs no edit here (UChicago PROTOCOL-FRICTION 26)."""
    def __missing__(self, key):
        import school_config
        try:
            cfg = school_config.get(key)
        except KeyError:
            raise KeyError(key) from None
        doms = (cfg.get('web') or {}).get('domains') or []
        return dict(family='michigan', domain='|'.join(re.escape(d) for d in doms) or '^$')


def own_names(school, table):
    """Own-institution spellings of a school: the hand table's, else the key, the name's initials and its long words (charter name)."""
    if school in table:
        return table[school]
    import school_config
    name = school_config.get(school).get('name') or school
    words = [w for w in re.findall(r"[A-Za-z]+", name) if w.lower() not in ('of', 'the', 'at', 'and')]
    return {school.upper(), ''.join(w[0] for w in words).upper()} | {w.upper() for w in words if len(w) >= 5 and w.lower() != 'university'}


def school_names_rx(school):
    if school in SCHOOL_NAMES:
        return SCHOOL_NAMES[school]
    import school_config
    sc = school_config.get(school)
    base = re.escape(sc.get('name') or school) + '|(?i:\\b' + re.escape(school) + r'\b(?![\s,-]*(?:\(\s*)?(?:guang\s*zhou|gz)\b))'   # the school key, case-insensitive: a page that says 'Oxford' names the school the charter calls 'oxford' (a Guangzhou campus stays out)
    aff = (sc.get('affiliation') or {}).get('regex')
    # the charter's own affiliation regex (case-insensitive: 'HKUST', 'Hong Kong University of Science and Technology' without 'The', the host forms), so a page that names the school
    # is never read as another institution's ('Kong University' in 'Hong Kong University of Science and Technology', HKUST re-audit 2026-11-12: 362 names dropped)
    return ('(?i:' + aff + ')|' + base) if aff else base


LEGACY_SCHOOLS = {'princeton', 'mit', 'cmu', 'epfl', 'berkeley', 'stanford', 'michigan'}   # the hand-table schools: their lab pages legitimately omit the PI's name
SCHOOLS = SchoolTable({
    'princeton': dict(family='pm', tools=PM, plan='plan_princeton', dossier='dossier_princeton.json', domain=r'princeton\.edu',
                      extra_stores=['gap-captures.sqlite', 'few-students-captures.sqlite', 'thesis-captures.sqlite',
                                    'cs-related-captures.sqlite']),
    'mit': dict(family='pm', tools=PM, plan='plan_mit', dossier='dossier_mit.json', domain=r'mit\.edu',
                extra_stores=['gap-captures.sqlite', 'few-students-captures.sqlite', 'thesis-captures.sqlite']),
    'cmu': dict(family='cmu', tools='labpage-tools-cmu', domain=r'cmu\.edu'),
    'epfl': dict(family='eb', tools='labpage-tools-epfl-berkeley', domain=r'epfl\.ch'),
    'berkeley': dict(family='eb', tools='labpage-tools-epfl-berkeley', domain=r'berkeley\.edu'),
    'stanford': dict(family='st', tools='labpage-tools-stanford', domain=r'stanford\.edu'),
    'michigan': dict(family='michigan', domain=r'umich\.edu'),
})
SCHOOL_NAMES = dict(princeton=r'Princeton', mit=r'MIT|Massachusetts Institute', cmu=r'CMU|Carnegie Mellon', epfl=r'EPFL|[EÉ]cole Polytechnique',
                    berkeley=r'Berkeley|UCB', stanford=r'Stanford', michigan=r'Michigan|UMich|U-M\b')
DEGREE_AT_RX = re.compile(r"\b(?i:ph\.?\s?d|m\.?s|b\.?s|m\.?eng|msc|bsc)\.?,?\s*(?:19|20)\d\d\s*\(([A-Z][\w&.' -]{1,40})\)")  # 'PhD 2016 (DTU)'
ELSEWHERE_RX = re.compile(r"\b(?i:ph\.?\s?d\.?|graduate|doctoral|master'?s|undergraduate) (?i:student|candidate)"
                          r"(?: in [\w &,-]{2,60}?)? at (?:the )?([A-Z][\w.&'-]*(?: (?:of )?[A-Z][\w.&'-]*){0,5})")


# ---------------------------------------------------------------- pure helpers (tests/test_labpage_audit.py)
def fold(s):
    s = unicodedata.normalize('NFKD', str(s or ''))
    s = s.replace('ł', 'l').replace('Ł', 'L').replace('ø', 'o').replace('Ø', 'O').replace('ß', 'ss').replace('đ', 'd')
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def word_in(word, text):
    """The (folded) family name as a whole word of the (folded) page text, never a substring of another word (UW 2026-11-22: 'shi' is in
    'washington', so the University of Washington home page 'named' C. J. Richard Shi and became his website)."""
    return bool(word) and re.search(r'(?<![a-z0-9])' + re.escape(word) + r'(?![a-z0-9])', text or '') is not None


def norm_title(s):
    """pi_hierarchy.norm_title: ASCII-folded, lowercase, letters and digits only."""
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', s)


def ndoi(s):
    return re.sub(r'^https?://(?:dx\.)?doi\.org/', '', str(s or '').strip(), flags=re.I).lower().rstrip('.)];,')


DOI_RX = re.compile(r'(?:doi\.org/|doi:\s*|/doi/(?:abs/|full/|pdf/)?)(10\.\d{4,9}/[^\s"<>?#]+)', re.I)
ARXIV_RX = re.compile(r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})|arxiv[:\s]+(\d{4}\.\d{4,5})|10\.48550/arxiv\.(\d{4}\.\d{4,5})', re.I)


def entry_ids(entry):
    """(DOIs, arXiv ids) an entry links or states."""
    blob = ' '.join([*(entry.get('links') or []), entry.get('quote') or '', entry.get('text') or ''])
    dois = {ndoi(m.group(1)) for m in DOI_RX.finditer(blob)}
    axs = {next(g for g in m.groups() if g) for m in ARXIV_RX.finditer(blob)}
    dois = {d for d in dois if not d.startswith('10.48550/arxiv')}
    return dois, axs


class PaperIndex:
    """A lab's papers (lab_papers.jsonl.gz rows with their editions) by DOI, arXiv id and normalized title.
    match(entry) -> (how, row) | (None, None). Order: DOI, arXiv id, exact title, then the lab-page recovery's held test
    (a held title of 30+ characters inside the citation, or a 30+ character prefix either way)."""

    def __init__(self, rows):
        self.doi, self.ax, self.title = {}, {}, {}
        for r in rows:
            for e in [r] + list(r.get('editions') or []):
                d = ndoi(e.get('doi'))
                if d:
                    m = re.match(r'10\.48550/arxiv\.(\d{4}\.\d{4,5})', d)
                    if m:
                        self.ax.setdefault(m.group(1), r)
                    else:
                        self.doi.setdefault(d, r)
                if e.get('arxiv'):
                    self.ax.setdefault(e['arxiv'], r)
                t = norm_title(e.get('title'))
                if t:
                    self.title.setdefault(t, r)
        self.long = [t for t in self.title if len(t) >= 30]

    def match(self, entry):
        dois, axs = entry_ids(entry)
        for d in dois:
            if d in self.doi:
                return 'doi', self.doi[d]
        for a in axs:
            if a in self.ax:
                return 'arxiv', self.ax[a]
        t = norm_title(entry.get('title'))
        if t and t in self.title:
            return 'title', self.title[t]
        cite = [s for s in (t, norm_title(entry.get('quote'))) if s]
        for h in self.long:
            if any(h in s for s in cite):
                return 'title_in_citation', self.title[h]
            if len(t) >= 30 and (h.startswith(t) or t.startswith(h)):
                return 'title_prefix', self.title[h]
        return None, None


RECOVER_STATUS = {  # tools/labpage_recover.py row status -> paper reason
    'accepted': 'genuinely_missing', 'pi_not_on_byline': 'pi_not_author', 'outside_2016_2026': 'outside_window',
    'other_institution': 'other_institution_affiliation', 'no_school_evidence': 'no_school_affiliation_evidence',
    'unresolved': 'unresolved_metadata', 'candidate': 'not_yet_resolved', 'held': 'matched', 'held_by_resolved_id': 'matched',
}
RECOVER_JUNK = {'thesis': 'not_a_paper', 'talk': 'not_a_paper', 'patent': 'not_a_paper', 'service_award_news': 'not_a_paper',
                'filter_or_heading': 'parse_artifact', 'venue_only': 'parse_artifact', 'author_line': 'parse_artifact',
                'fragment': 'parse_artifact', 'pi_not_in_hierarchy': 'parse_artifact', 'duplicate_listing': 'parse_artifact'}


def paper_reason(status, junk_reason, year, pi_start):
    """Reason for a listed in-window paper that is not a lab paper, from the recovery's verdict."""
    if status == 'junk':
        return RECOVER_JUNK.get((junk_reason or '').split(':')[0], 'not_a_paper')
    if status == 'outside_appointment':
        return 'from_previous_school' if (pi_start and year and int(year) < pi_start) else 'outside_appointment'
    return RECOVER_STATUS.get(status, 'not_yet_resolved')


ALUMNI_RX = re.compile(r'\b(alumni|alumnae|alumnus|alumna|former|past|previous|alums?|graduates|graduated|completed|emeriti|moved on)\b', re.I)


NEWS_LINE = re.compile(r'\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+20[12]\d\s*[:\-–]', re.I)


OTHER_INST = re.compile(r'(?:@|\bat\s+|,\s*|\(\s*)(?:the\s+)?(?:University of [A-Z][\w-]+|(?:[A-Z][\w-]+ ){1,3}(?:University|Institute of Technology|College)|Universit[ée] [A-Z][\w-]+(?: [A-Z][\w-]+)?|MIT|UCSB|UCLA|UCSD|Caltech|CMU|'
                        r'Dartmouth|Virginia Tech|Purdue|Rice|Brown|Cornell|Yale|Harvard|Columbia|Duke|Emory|Vanderbilt|Northwestern|NYU|UIUC|Berkeley|Stanford|Penn State|Texas A&M|Ohio State|Wisconsin)\b')


def advised_by_other(desc, quote, pi):
    """R-LAB-03 (Georgia Tech round 2): 'Shriya Karam (MIT ORC PhD, advised by Alexandre Jacquillat)' under 'Other students': the entry names its own adviser and the PI is not one of them."""
    m = re.search(r'(?<!co-)(?<!co )(?<!jointly )(?<!joint )advised by\s+([^;)\]]{3,80})', f'{desc or ""} {quote or ""}', re.I)   # 'co-advised by Prof. X' on this PI's page is a co-supervision tie: a member (HKUST re-audit ruling)
    return bool(m) and fold(family(pi)) not in fold(m.group(1))


PROGRAM_TAIL_RX = re.compile(r"(?<=\w)\s+(?:Societal Computing|Human[- ]Computer Interaction|Software Engineering|Machine Learning|Computer Science|Language Technologies|Computational Biology|Privacy Engineering|Electrical (?:and|&) Computer Engineering|Robotics)$")


LEADING_COADVISED_RX = re.compile(r"^\W{0,3}\(\s*co-?(?:advised|supervised)\b[^()]{0,80}\)\s*", re.I)
HELD_PHD_RX = re.compile(r"^\W{0,3},?\s*\(?\s*(?:Ph\.?\s?D\.?|Doctorate)\s+(?:(?:[A-Z][\w&.-]*\s+){0,3}(?:19|20)\d\d\b|(?:from|at)\s)")


def held_degree_under_postdoc_heading(desc, head):
    """', PhD UIUC 2019 (now Assistant Professor, MIT)' under a 'Postdocs:' heading: the PhD is the degree the postdoc held when arriving; its year is not a stay here."""
    return bool(HELD_PHD_RX.match(desc or '') and head and re.search(r'post-?\s?doc|visiting', head.split(' > ')[0], re.I))


DEGREE_ABBR_RX = re.compile(r"^\W{0,3}\(?\s*(?:(S\.?\s?M\.?|M\.?\s?Eng\.?|Sc\.?\s?D\.?|S\.?\s?B\.?|M\.?\s?S\.?|MSc|MBAn|MBA|MFin|MSBA)(?:\s*/\s*(Ph\.?\s?D\.?))?)(?=[\s,;)./'\u2018\u2019]|$)", re.I)


def DEGREE_ABBR_ROLE(m):
    """The role of an MIT-style degree abbreviation opening an entry: S.M. and M.Eng. are master's degrees ('S.M./Ph.D.' is the doctoral programme, role phd), Sc.D. is a doctorate, S.B. a bachelor's."""
    d = re.sub(r'[.\s]', '', m.group(1)).lower()
    if m.group(2) or d == 'scd':
        return 'phd'
    return 'undergraduate' if d == 'sb' else 'masters'


PHD_POSTDOC_RX = re.compile(r"\(\s*Ph\.?\s?D\.?\s*,?\s*((?:19|20)\d\d)\s*[,;]\s*Post-?\s?Doc(?:toral)?\.?\s*,?\s*((?:19|20)\d\d)\s*[-\u2013\u2014]\s*((?:19|20)\d\d)\s*\)", re.I)


def phd_postdoc_split(desc):
    """'(Ph.D. 2022, Post-Doc 2022-2023)': two stays, a PhD ending 2022 and a postdoc 2022-2023 -> ([None, 2022], [2022, 2023]); None for any other entry (MIT Sanchez: one merged PhD span was wrong)."""
    m = PHD_POSTDOC_RX.match((desc or '').strip())
    return ([None, int(m.group(1))], [int(m.group(2)), int(m.group(3))]) if m else None


ENTRY_HEAD_SEG_RX = re.compile(r"^[A-Z][\w'.\u2019-]+(?:\s+[A-Z][\w'.\u2019-]+){1,3}\s*\((?:Ph\.?\s?D|S\.?\s?M|M\.?\s?Eng|S\.?\s?B|Sc\.?\s?D|Post-?\s?Doc|M\.?\s?S|B\.?\s?S)\b[^)]*\)\s*$")


def clean_entry_head(head):
    """A heading chain whose last segment is the PREVIOUS alumnus entry ('Alumni > Yee Ling Gan (M.Eng. 2018)': the extractor read an entry as a heading) without that segment, so the note
    and the section never name an unrelated person (MIT Sanchez: the note sat on 5 rows)."""
    if not head:
        return head
    allsegs = head.split(' > ')
    segs = [g for g in allsegs if not ENTRY_HEAD_SEG_RX.match(g)] or allsegs   # (a previous alumnus entry read as a heading, also mid-chain: 'Han Su (PhD, 2012 - 2015, ...) > Master By Research:')
    while len(segs) > 1 and (ENTRY_HEAD_SEG_RX.match(segs[-1]) or (PERSON_HEAD_RX.fullmatch(segs[-1].strip()) and not ALUMNI_RX.search(segs[-1]))):
        segs.pop()   # (a bare person name after a role heading: the previous card's name, 'Postdocs: > Guanghan Meng')
    return ' > '.join(segs)


NICK_PREFIX_RX = re.compile(r"^\W{0,3},\s*[A-Z][\w'\u2019-]+(?: [A-Z][\w'\u2019-]+)?\s+(?=\()")
TITLE_RX = re.compile(r'^(?:Dr|Mr|Ms|Mrs|Miss|Prof)\.?\s+(?=\S)', re.I)
NICK_SURNAME_RX = re.compile(r"^\(([^()]{2,25})\)\s+([A-Z][A-Z'\u2019-]{1,20})(?=\s*(?:\(|$|[,;]))")


def clean_roster_name(name, desc):
    """(name, desc) of a numbered roster entry 'Dr. Siqi (Portia) BAO (Computer Science and Engineering, Summer 2017; ...)': the title goes, and a one-token given name whose descriptor opens
    with '(Nickname) SURNAME' takes the surname ('Siqi BAO'), the descriptor then opens on the department bracket (HKUST Chung's alumni; 'Given (Nick) SURNAME' is a roster form)."""
    n = TITLE_RX.sub('', name or '').strip()
    d = desc or ''
    if len(n.split()) == 1 and d:
        m = NICK_SURNAME_RX.match(d.strip())
        if m:
            n, d = f'{n} {m.group(2)}', d.strip()[m.end():].strip()
    return n, d


def strip_program_label(name):
    """'Seungjoo Lee Societal Computing' (a card's program line glued to the name): the name without its program label, when at least two name tokens remain."""
    m = PROGRAM_TAIL_RX.search(name or '')
    return name[:m.start()].strip() if m and len((name[:m.start()]).split()) >= 2 else name


YEAR_ONLY_ENTRY_RX = re.compile(r'^\W{0,3}\(?\s*(?:19|20)\d\d\s*\)?\W{0,3}$')
AFFIL_TAIL_RX = re.compile(r'\.\s+((?:[A-Z][A-Za-z&-]{1,10})(?:,\s*[A-Z][A-Za-z&-]{1,10}){1,3})\.?\s*\)?\s*$')


def leading_other_institution(desc, school):
    """An entry whose FIRST clause places the person at another school ('(PhD Student at Yale, with Z. Shao); following position: ...', '(Purdue) Summer 2021',
    '(2021-2022. Former master's student. CVD, MBZUAI.)') is not a member of this school's lab unless the entry also ties them to it (CMU round 9)."""
    d = (desc or '')[:200]
    if re.search(school_names_rx(school), d) or re.search(r'\bCMU\b|Carnegie', d):
        return None
    m = ELSEWHERE_RX.search(d[:90]) or DEGREE_AT_RX.search(d[:90])
    if m and m.start() < 40:
        return m.group(1)
    m = OTHER_INST.search(d[:40])
    if m and m.start() <= 3 and m.group(0).lstrip().startswith('('):
        return m.group(0).strip(' (')
    m = AFFIL_TAIL_RX.search(d)
    if m and re.match(r'^\W{0,3}\((?:19|20)\d\d', d):
        return m.group(1)
    return None


BRACKET_ROLE_RX = re.compile(r"^\W{0,3}\(\s*(master(?:'?s)?|m\.?s\.?c?|ph\.?\s?d\.?|post-?doc(?:toral)?s?|post-?doctors?|undergrad(?:uate)?)\s*\)", re.I)
PUB_ITEM_HEAD_RX = re.compile(r"\b(?:books?|book chapters?|patents?|publications?|selected papers|papers|journal articles?|conference papers?|proceedings|talks?)\b", re.I)


def role_if_none(desc, head):
    """A role the entry or its heading states in words the role reader misses: '(Master)' / '(PhD)' right after the name (Tsinghua 王会's lists), a 'Postdoctor' / 'Postdoctors' label or heading."""
    m = BRACKET_ROLE_RX.match(desc or '')
    w = (m.group(1) if m else '').lower()
    if not w:
        pm = re.match(r'^\W{0,3}(post-?doctors?)\b', desc or '', re.I)
        w = pm.group(1).lower() if pm else ''
    if not w and re.search(r'(?:^|>\s*)post-?doctors?\b', head or '', re.I):
        w = 'postdoc'
    if not w:
        return None
    return 'masters' if w.startswith(('master', 'm.s', 'ms')) else 'phd' if w.startswith('ph') else 'postdoc' if w.startswith('post') else 'undergraduate'


def pub_item_head(head):
    """A candidate under a Book / Patent / Publications heading is a byline name, not a member (Tsinghua 任炬: 'Book/Book Chapter Yaoxue Zhang')."""
    last = (head or '').split(' > ')[-1]
    return bool(PUB_ITEM_HEAD_RX.search(last) and not re.search(r'student|member|people|advis|alumni|postdoc|group|team', last, re.I))


def primary_adviser_other(desc, quote, pi):
    """'(PhD, started in 2025, primary advisor Prof. Guoming Tang )' on another professor's page: the entry names a different primary advisor / supervisor (no co- / joint wording), so the student is that
    professor's, not this PI's (HKUST Qiong Luo's DSA-program list)."""
    t = f'{desc or ""} {quote or ""}'
    m = re.search(r'(?<!co-)(?<!co )(?<!joint )(?<!second )\b(?:primary\s+|main\s+|principal\s+)?(?:advisor|adviser|supervisor)\b\s*(?:is|:)?\s*((?:Prof\.?|Professor|Dr\.?)?\s*[A-Z][^;)\]]{2,60})', t)
    if m:
        return fold(family(pi)) not in fold(m.group(1)) and not re.search(r'\bco-?(?:advis|supervis)|\bjoint', t, re.I)
    so = STUDENT_OF_RX.search(t)   # '(graduated in 2020, PhD Student of Prof. Jilong Wang)' under 'I also worked closely with the following students': the student of another professor (Tsinghua 王会)
    return bool(so) and fold(family(pi)) not in fold(so.group(1)) and not re.search(r'\bco-?(?:advis|supervis)|\bjoint', t, re.I)


STUDENT_OF_RX = re.compile(r'\b(?:ph\.?\s?d\.?|master\'?s?|m\.?s\.?|undergraduate|graduate)?\s*students?\s+of\s+((?:Prof\.?|Professor|Dr\.?)\s*[A-Z][^;)\]]{2,60})', re.I)


def author_list_item(quote, ptxt):
    """A run of comma-separated personal names ('Wei Fu, Jiaxuan Gao, Xujie Shen, ...', 'Simon C. H. Yu, Wilbur C. K. Wong, and') that is followed on the page by a quoted paper title or a venue is the byline of
    a reference, not a roster (HKUST Chung, Yuan). Needs the page text to see what follows the run."""
    q = (quote or '').strip()
    pieces = [x.strip(' *') for x in re.split(r',|\band\b', q) if x.strip(' *')]
    namey = [x for x in pieces if re.fullmatch(r"[A-Z][\w.'\u2019-]*(?:\s+[A-Z][\w.'\u2019-]*){0,3}", x)]
    if (len(pieces) < 3 and not re.search(r'(?:,|\band)\s*$', q)) or len(pieces) < 2 or len(namey) < len(pieces) - 1 or ',' not in q or '(' in q:
        return False
    j = (ptxt or '').find(q)
    after = (ptxt or '')[j + len(q): j + len(q) + 700] if j >= 0 else ''
    return bool(re.search(r'[\u201c"][^\u201d"]{12,}[\u201d"]|\barXiv\b|\bProceedings\b|\bConference\b|\bJournal\b|\bet al\b|\(\s*(?:19|20)\d\d\s*\)', after[:600] + ' ' + q))


def other_institution_entry(desc, quote, school):
    """A roster entry whose descriptor says the person is at ANOTHER institution ('M.S. student, ECE@Rice University, Sept. 2017 - Sept. 2019'): the PI's lab at the previous institution
    (Georgia Tech round 4: Celine Lin's Rice-era students). Georgia Tech itself, and the 'Next Move' destination after it, do not count: only text before 'Next Move' / an arrow is read."""
    t = re.split(r'next move|→|->|\bnow\b', f'{desc or ""} {quote or ""}', flags=re.I)[0]
    own = {'michigan': 'michigan', 'gatech': 'georgia', 'uchicago': 'chicago'}.get(school, school.lower())
    return any(own not in m.group(0).lower() and not re.search(school_names_rx(school), m.group(0)) and not degree_origin(t, m.start())
               for m in OTHER_INST.finditer(t))


FOREIGN_DEGREE_RX = re.compile(r'\bSc\.?\s?[MB]\b\.?|\bSc[MB]\b')   # Brown's master's / bachelor's labels (Harvard's Sc.B.): no other school of the study confers them
FOREIGN_DEGREE_OWNERS = {'brown', 'harvard'}


def foreign_degree_entry(desc, school):
    """An alumni entry whose OWN degree label is one only another institution confers ('Sc.M. Computational Biology 2018 -> Ph.D. student, Brown University' on Ben Raphael's Princeton page,
    Princeton acceptance round 4): the PI's lab at the previous institution. Only the text before an arrow / 'now' / 'next move' is read, so a destination never decides it."""
    if school in FOREIGN_DEGREE_OWNERS:
        return False
    return bool(FOREIGN_DEGREE_RX.search(re.split(r'next move|→|->|\bnow\b', desc or '', flags=re.I)[0]))


OTHER_INST_HEAD_RX = re.compile(
    r"^(?:(?:former|previous|past|earlier|prior)\s+)?(?:(?:members?|students?|alumni|group|lab|team|people)\s+)?(?:at|from|@|in)?\s*(?:the\s+)?"
    r"(?P<inst>University of [A-Z][\w-]+(?: [A-Z][\w-]+)?|(?:[A-Z][\w-]+ ){1,3}(?:University|Institute of Technology|College)|Brown|Harvard|Yale|Cornell|Columbia|Caltech|Rice|Purdue|Duke|Dartmouth|NYU|UCLA|UCSD|UCSB|UIUC)"
    r"(?:\s*\([^)]*\))?(?:\s*[:,-]?\s*(?:former|previous|past)?\s*(?:members?|students?|alumni|group|lab|team|people))?\s*:?$", re.I)


def other_institution_heading(head, school):
    """True when the section heading chain places the list at ANOTHER institution ('Brown University alumni', 'At Brown: former students', 'Students at Rice University'): a PI who moved in the window
    keeps the previous institution's students on the same page, and everything under such a heading is theirs (Princeton, PIs who moved in the window). A heading that names this school never counts."""
    for seg in reversed([g.strip() for g in (head or '').split(' > ')]):   # the deepest heading that names an institution decides ('Brown > Princeton alumni' is Princeton's)
        if re.search(school_names_rx(school), seg):
            return False
        m = OTHER_INST_HEAD_RX.match(seg)
        if m:
            return m.group('inst')
    return False


DEGREE_LINE_RX = re.compile(r"(?:\b(?:ph\.?\s?d|b\.?s|m\.?s|b\.?a|a\.?b|m\.?a|b\.?e|b\.?eng|m\.?eng|b\.?tech|m\.?tech|msc|bsc|bachelor|master|doctorate)\b\.?)[^,;()]{0,45}$", re.I)
ROLE_WORD_RX = re.compile(r'\b(?:student|candidate|intern|visiting|visitor|post-?doc|postdoctoral|researcher|assistant|fellow|scholar)\b', re.I)


def degree_origin(text, pos):
    """The institution at `pos` sits on a bare degree line ('Ph.D Physics, University of Colorado Boulder (2024) B.S.'): where the degree came from, not where the person is. A role word
    before it ('M.S. student, ECE@Rice') keeps it a location (Georgia Tech round 4); Houck's Princeton roster read every B.S. line as a previous school."""
    before = text[max(0, pos - 60):pos]
    return bool(DEGREE_LINE_RX.search(before)) and not ROLE_WORD_RX.search(before)   # the school's own full name never counts (CMU: 'Carnegie Mellon University')


def stale_list(x, page_alumni):
    """R-LAB-02: an undated current entry on a page whose newest dated alumnus left at least 8 years before the page's capture year (Georgia Tech round 2: Ahamad's 2024 capture
    lists 2000s students as 'Current Graduate Students' above 'Former Ph.D. Students (2001)')."""
    last = page_alumni.get(x.get('capture_url'))
    m = re.search(r'/web/(\d{4})', x.get('capture_url') or '')
    return bool(last and m and int(m.group(1)) - last >= 8)


STAFF_RX = re.compile(r'\b(?:administrative|admin)\s+(?:associate|assistant|coordinator|manager)|\bexecutive assistant\b|\boffice manager\b|\b(?:program|student services|department) (?:coordinator|administrator|manager)\b', re.I)
# Stanford round 7 (2026-11-11): the Contact block of a Stanford Profile lists the PI's administrators ('Contact Administrator Renee Quiroz',
# 'Contact Admin. Support Melissa Cromosini', 'Alternate Contact Isabelle London'); the block's heading chain ends in 'Contact', and the
# profile's degree line above it ('Ph.D., MIT, ... (2010)') had read it as a PhD-students section.
CONTACT_HEAD_RX = re.compile(r'^\W*(?:alternate\s+|primary\s+)?contacts?\b', re.I)
CONTACT_STAFF_RX = re.compile(r'\b(?:administrator|admin\.?\s+support|administrative(?:\s+support)?|alternate contact|assistant to)\s*$', re.I)
FOOTER_YEAR_RX = re.compile(r'(?:©|\bcopyright\b|\blast (?:updated|modified)(?:\b|(?=\d)))\D{0,30}(?:\d{1,2}[/.-]\d{1,2}[/.-])?((?:19|20)\d\d)', re.I)


PROSE_COLLAB_RX = re.compile(r'\b(?:worked|work|collaborated|collaborates?|collaborating|co-?authored)\s+(?:closely\s+)?with\s*$', re.I)
CHAIR_AFTER_RX = re.compile(r'^\W{0,3}(?:co-?chairs?|chairs?|co-?advisors?|advisors?|committee|readers?)\b', re.I)


# 2026-11-12 (HKUST Ying-Ju Chen; CMU Kilinc-Karzan): a lead sentence that ends in a colon and says the PI served on committees or collaborated with students ('Students for
# whom I serve as the co-chair/ dissertation committee/ foreign advisor/ letter writer and others:', 'I have had wonderful opportunities to collaborate with the PhD students
# (some current and some former):') makes the names after it a collaborator or committee list, until a lead that says the PI advises ends it.
COLLABORATOR_LEAD_RX = re.compile(
    r'[^.:]{0,200}?(?:\bserv(?:e|ed|es|ing)\s+as\s+(?:the\s+)?(?:co-?chair|committee|external|foreign|referee|letter)|'
    r'\b(?:collaborat\w+|work(?:ed|s)?|co-?author\w*)\s+with\s+(?:the\s+|these\s+|many\s+)?(?:following\s+)?(?:\w+\s+){0,3}students?\b)[^:]{0,160}:')
ADVISES_LEAD_RX = re.compile(r'(?i)\b(?:advis\w+|supervis\w+|my (?:current )?(?:phd )?students|mentor\w*)\b[^.]{0,80}:|\bpostdoctoral researchers\b')


def collaborator_list_before(ptxt, name):
    """True when `name`, as it stands in the page text, follows (within 2500 characters) a collaborator / committee lead sentence with no advising lead between them."""
    t = re.sub(r'\s+', ' ', ptxt or '')
    if not name or not t:
        return False
    for m in re.finditer(re.escape(name), t):
        lead = None
        for lm in COLLABORATOR_LEAD_RX.finditer(t[max(0, m.start() - 2500):m.start()]):
            lead = lm
        if lead and not ADVISES_LEAD_RX.search(t[max(0, m.start() - 2500) + lead.end():m.start()]):
            return True
        return False
    return False


INDUSTRY_VISITOR_RX = re.compile(r'(?i)\b(?:corporation|corp\.?|inc\.?|ltd\.?|gmbh|company|co\.,)\W+(?:[^,;]{0,30}[,;]\s*)?visiting\s+(?:scholar|researcher|scientist|engineer)\b')


def prose_nonmember(name, desc, quote):
    """Stanford round 7: a name that is a faculty collaborator or committee chair, not a member. 'I also worked with Vahideh Manshadi' (Ashlagi) is
    prose about a collaborator; 'Will Monroe (2018 ...; Lyn Frazier co-chair)' in a PI's dissertation list names the student's other chair."""
    q = (quote or '').rstrip()
    before = q[:-len(name)] if name and q.endswith(name) else ''
    if INDUSTRY_VISITOR_RX.search(f'{desc or ""} {q}'[:200]):
        return 'an industry visiting scholar (a company is named with the visiting role), akin to the excluded visiting scientist, not a student member'   # Stanford Wetzstein, Sambongi (Olympus)
    if PROSE_COLLAB_RX.search(before):
        return 'a collaborator named in a sentence ("worked with ..."), not a member'
    if CHAIR_AFTER_RX.search(desc or ''):
        return 'named as a co-chair or adviser of a listed student, not a member'
    return None


INCOMING_RX = re.compile(r"\bincoming\b|\badmitted\s+(?:for|to|in)\b|\bwill\s+(?:join|start|begin)\b[^.]{0,40}\b(?:fall\s+|spring\s+)?20(?:2[7-9]|3\d)\b|\b(?:fall|spring|autumn)\s+20(?:2[7-9]|3\d)\b|[(\uff08]\s*20(?:2[7-9]|3\d)\s*[)\uff09]|\b(?:to\s+)?(?:start|commence|begin|join)\w*\b[^.;)]{0,50}\b20(?:2[7-9]|3\d)\b", re.I)
JOINT_OTHER_RX = re.compile(r"(?:co-?supervised\s+by|jointly?\s+(?:supervised|trained|training|program|with)|joint\s+(?:PhD|training|student))[^.;]{0,90}?\b(?:Laboratory|Institute|Academy)\b|\b(?:Shanghai\s+AI\s+Laborator\w*|Shanghai\s+Innovation\s+Institute|Shanghai\s+Artificial\s+Intelligence\s+Laborator\w*)\b", re.I)


def incoming_entry(desc, quote):
    """'incoming Ph.D. (Fall 2027)', 'admitted for 2027', 'will join in fall 2027': a future student is not a member yet (SJTU round 6: 3 wrong rows)."""
    return bool(INCOMING_RX.search(f'{desc or ""}'[:140]) or INCOMING_RX.search((quote or '')[:140]))


PLACEMENT_BEFORE_RX = re.compile(r'(?:currently|now|joined|working|works|moved|went|is|was)\s+(?:full-time\s+)?(?:as\s+[^.;()]{0,50}\s+)?(?:at|with|in|to)?\s*(?:the\s+)?$', re.I)


def joint_other_institute_entry(desc, quote, school):
    """A joint or co-supervised entry with another institute ('Co-supervised by Prof. X (Shanghai AI Laboratory)'): not a member of this school's lab unless the page ties it to the PI's lab here (SJTU round 6: Zihan Guo)."""
    d = f'{desc or ""}'[:160]
    m = JOINT_OTHER_RX.search(d)
    if m and PLACEMENT_BEFORE_RX.search(d[:m.start()]) and not re.search(r'co-?supervised|jointly?\b', m.group(0), re.I):
        return False   # '(Computer Science and Engineering, Spring 2022; He is currently with Shanghai AI Laboratory)': a destination after the degree, not a joint entry (HKUST Chung)
    return bool(m) and not re.search(school_names_rx(school), m.group(0))


def admin_staff_entry(head, desc, quote):
    """Stanford rounds 6 and 7: an 'Administrative Associate' (Jenny Lam), or any name in the Contact block of a Stanford Profile (Pavone,
    Demszky, Hinds, Wong: administrators and alternate contacts), is staff, not a student of the lab. The staff title in the entry decides, and
    a student / PhD word in the entry itself keeps the name; a name under a heading that ends in 'Contact' is never read as an advisee."""
    t = f'{desc or ""} {quote or ""}'[:160]
    if re.search(r'\b(?:ph\.?d|student|postdoc|candidate|advisee)\b', t, re.I):
        return False
    last_head = (head or '').split(' > ')[-1] if ' > ' in (head or '') else (head or '')
    if CONTACT_HEAD_RX.search(last_head):
        return True
    before = (quote or '').rsplit(' ', 2)[0] if quote else ''
    return bool(STAFF_RX.search(t) or CONTACT_STAFF_RX.search(before))


def stale_footer_year(text, capture_year=None):
    """Stanford round 6 (open repair 2 of docs/LAB-PAGES.md) and round 7: the newest year of a copyright / last-updated footer when it is before 2016,
    else None. A page that says 'Copyright 2012' is an old page even when captured in 2024; its 'current' students are pre-window. Round 7: a page
    that also names any year from 2016 on is maintained (Kozyrakis's students page: footer 2008, entries to 2018), so the footer alone never decides."""
    ys = [int(m.group(1)) for m in FOOTER_YEAR_RX.finditer(text or '')]
    last = max(ys) if ys else None
    if not ys:   # no footer: the newest year the page mentions anywhere (2026-11-12, CMU round 10: Brookes's students page, newest item 2008)
        every = [int(y) for y in re.findall(r'(?<![\d.])((?:19|20)\d\d)(?![\d])', text or '')]
        last = max(every) if len(every) >= 3 and max(every) < 2016 else None
    if not last or last >= 2016 or (capture_year is not None and capture_year < last + 2):
        return None
    if any(int(y) >= 2016 for y in re.findall(r'(?<!\d)(20[12]\d)(?!\d)', text or '')):
        return None
    return last


TALK_HEAD = re.compile(r'\b(?:invited talks?|keynotes?|talks?|awards?|honors?|service|news|outreach|organizer|new position)\b', re.I)


def talk_item(head, quote):
    """A line under a CV / news heading ('Invited Talk NeurIPS-ViGIL', 'Outreach', 'New Position') is not a roster entry (Georgia Tech round 4: Jesse Thomason)."""
    return bool(TALK_HEAD.search(head or '') and not re.search(r'student|member|people|advis', head or '', re.I))


def byline_item(quote):
    """A candidate whose whole quote is 'Name,' is one name of a publication byline ('Zhongjie Shi, Wenjing Liao  Generalization ...'), not a roster entry (Georgia Tech round 3)."""
    q = (quote or '').strip()
    return bool(q) and q.endswith(',') and (len(q.split()) <= 4 or q.count(',') >= 3)   # 'A, B , C, D,': a comma-separated author list (HKUST hand check 2026-11-10)


MPHIL_RX = re.compile(r'\bm\.?\s?phil\b|\bmaster\s+by\s+research\b|\bMbR\b', re.I)


def label_role(desc, head):
    """The role an entry's own first label states ('(MPhil student, ...)', '(RA, 2025-2026)', '(Exchange student, undergrad)', '(Research intern, graduate student from X)',
    '(UGVIS, 2024)'), which the roster's section heading must not outvote, else a nameless-role row under an 'M.Phil. Students' heading. None when the entry states no such label.
    The first comma-separated label decides; a later 'graduate student' / 'undergraduate' qualifies an internship, it is not the role (HKUST re-audit 2026-11-12)."""
    d = (desc or '').strip()
    m = re.match(r'^\W{0,3}\(?\s*([^,()]{1,60})(?:,([^()]{0,70}))?', d)
    if m:
        first, rest = re.sub(r'\s*(?:19|20)\d\d\b.*$', '', m.group(1).strip()), (m.group(2) or '')   # '(RA 2026, PhD@...)': a year after the label is not part of it
        if re.search(r'\bvisiting\b', first, re.I):
            return None   # R-STU-17 reads these
        if MPHIL_RX.search(first):
            return 'masters'
        if re.search(r'\bexchange\b', first, re.I):
            return 'visiting'
        if re.fullmatch(r'(?:UG|PG)VIS', first):
            return 'visiting'   # HKUST 'UGVIS' / 'PGVIS': an undergraduate / postgraduate visiting student
        if re.search(r'\bintern(?:ship)?\b', first, re.I):
            return 'undergraduate' if re.search(r'undergrad|\bUG\b', first + ' ' + rest, re.I) else 'other'
        if re.fullmatch(r'(?:RA|research assistant|research associate|part-time research assistant)', first, re.I):
            return 'other'
    if re.match(r'^\W{0,3}Current position:', d):   # an alumni card 'Name Current position: X <dates> University Postdoctoral fellow in ...': the stay's own role follows the dates (HKUST uav Xin Zhou)
        d2 = re.sub(r'^\W{0,3}Current position:.*?(?=(?:[A-Z][a-z]+\s+)?(?:19|20)\d\d\s*[-\u2013])', '', d, count=1, flags=re.S)
        if d2 != d and re.search(r'^.{0,140}?\bpost-?doc(?:toral)?\b\s+(?:fellow|researcher|associate|scholar)', d2[:200], re.I | re.S):
            return 'postdoc'
    if re.search(r'(?:^|>\s*)under\s+graduate\b', head or '', re.I):
        return 'undergraduate'   # 'Under Graduate Students' (two words)
    last = (head or '').split(' > ')
    if any(re.search(r'\bm\.?\s?phil\b[^>]*\bstudents?\b|\bmaster\s+by\s+research\b', h, re.I) for h in last) and not re.search(r'\b(?:ph\.?\s?d|doctoral|postdoc)', ' '.join(last[-1:]), re.I):
        return 'masters'
    return None


def numbered_entry_quote(name, ptxt):
    """The whole numbered roster cell of `name` ('11. Dr. Yongxiang (Jason) HUANG (Computer Science and Engineering, Winter 2021; He is currently ...)') in the page text, else None:
    the given names, optional middle names ('Ronald Wai King SO') and '(Nickname)', the family name, then the department/term bracket through its closing parenthesis. The quote must be the entry that evidences the
    membership, never a paper-author or award line that happens to hold the name."""
    toks_ = [t for t in re.split(r'\s+', (name or '').strip()) if t]
    if len(toks_) < 2:
        return None
    given, fam = r'\s+'.join(re.escape(t) for t in toks_[:-1]), re.escape(toks_[-1])
    rx = re.compile(r'(?<![\w.])(?:\d{1,3}\s*\.\s*)?(?:Dr|Mr|Ms|Mrs|Miss)\s*\.\s*' + given + r'(?:\s*\([^()]{2,25}\))?(?:\s+[A-Z][a-z\'\u2019-]+){0,3}(?:\s*\([^()]{2,25}\))?\s+' + fam + r'\s*(\((?:[^()]|\([^()]*\))*\))', re.I)
    t = re.sub(r'\s+', ' ', ptxt)
    for m in rx.finditer(t):
        if DEPT_DATE_ENTRY_RX.match(m.group(1)) and len(m.group(0)) <= 320:
            return m.group(0).strip()
    return None


def localize_quote(x, ptxt):
    """A candidate whose quote runs from a section heading or the previous entries ('Ivan (Yin Fung) Lok (UROP, 2025) Li Zhang ... Chaobo Jia') gets the entry's own text
    'Name (descriptor)' when the page text holds it verbatim, so the quote names this person and no neighbour (HKUST re-audit: Chaobo Jia, Zeyu Xiong, Yichuan Li)."""
    q = x.get('quote') or ''
    name, desc = x.get('name') or '', re.sub(r'\s+', ' ', x.get('desc') or '').strip()
    if name and ptxt and not (q.startswith(name) and len(q) > 60 and q.rstrip().endswith((')', '.', ';'))):
        cell = numbered_entry_quote(name, ptxt)   # 2026-11-12: a numbered 'Dr. Given (Nick) FAMILY (Dept, Term YYYY; ...)' entry is its own quote (HKUST Chung)
        if cell:
            x['quote'], x['qkind'] = cell, 'name+role'
            return
    if not name or not desc or q.startswith(name) or not ptxt:
        return
    pt = re.sub(r'\s+', ' ', ptxt)
    for n in (100, 70, 45, 28):
        cut = desc[:n].rstrip()
        if n < len(desc) and ' ' in cut:
            cut = cut.rsplit(' ', 1)[0]
        for cand in (name + ' ' + cut, name + cut):
            if cand in pt and len(cand) > len(name) + 4:
                x['quote'], x['qkind'] = cand, 'name+role'
                return


def citation_fragment_item(quote, desc=None):
    """A candidate whose quote opens on a closing bracket ('), San Francisco', ') . DOI website . · Pei Wang') is the tail of a reference line (a conference place, a paper's author), not a roster entry."""
    if re.match(r'^\s*[)\]]', quote or ''):
        return True
    return bool(re.search(r'[\u201c"][^\u201d"]{15,}[\u201d"]', (quote or '') + ' ' + (desc or '')))   # a quoted paper title in the entry: a bibliography line, not a roster entry


PUBLICATION_HEAD = re.compile(r'\b(?:selected\s+)?(?:publications?|papers|preprints?|journal articles?|conference papers?|refereed)\b', re.I)
CITATION_TAIL = re.compile(r'[\u201c"][^\u201d"]{12,}[\u201d"]\s*[.,]?\s*(?:in\b|to appear|proceedings|arxiv|ieee|acm|usenix|\w+ \d{4}|\()', re.I)


def publication_item(head, desc, quote):
    """A name inside a publication list ('Xiaozhe Yao, Youhe Jiang, ... \u201cLLMFabric: ...\u201d In 20th USENIX ...', HKUST hand check 2026-11-10: 5 of 13 sampled
    students were coauthors) is a paper coauthor, not a roster entry: the section is a publications heading, or the entry carries a quoted title followed by a venue."""
    if head and PUBLICATION_HEAD.search(head.split(' > ')[-1]) and not re.search(r'\b(?:students?|alumni|members?|team|people)\b', head, re.I):
        return True
    q = quote or ''
    if re.match(r"^(?:[A-Z][\w.'\u2019-]+(?:\s+[A-Z][\w.'\u2019-]+){0,3}\s*,\s*){3,}[A-Z]", q.strip()) and not re.search(r'\b(?:students?|alumni|members?|team|people|group)\b', (head or '') + ' ' + q[:30], re.I):
        return True   # 'Weiyu Xie , Mingxing Zhang , Xia Liao , ... Yongwei Wu The 29th ACM ...': an author list of a paper, not a roster (Tsinghua round 1, \u7ae0\u660e\u661f's page)
    if len(q) > 120 and len(re.findall(r'\b[A-Z]{3,}[A-Za-z]*\s+(?:19|20)\d\d\b', q)) >= 2:
        return True   # several 'CRYPTO 2024' venue-year strings in one quote: a publication list read as a roster (CMU round 6, Jain: Ying Feng)
    return bool(CITATION_TAIL.search((desc or '')[:400]) or CITATION_TAIL.search((quote or '')[:400]))


def current_position_list(head):
    """A section called 'Current Position' is the alumni's job column ('Ebrahim Shaji  Current Position'): its names are alumni, undated."""
    return bool(head and re.match(r'\s*current position\b', head, re.I))


MONTH_RX = r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?'
DEGREE_BLOCK_RX = re.compile(r'(?P<m1>' + MONTH_RX + r')\s+(?P<y1>(?:19|20)\d\d)\s*[-\u2013\u2014]\s*(?:(?P<m2>' + MONTH_RX + r')\s+(?P<y2>(?:19|20)\d\d)|(?P<now>present|now))\s+(?P<inst>[^\n]{3,90}?)\s+'
                             r'(?P<deg>Ph\.?\s?D\.?|M\.?\s?Phil\.?|MPhil|M\.?\s?Sc\.?|M\.?\s?Eng\.?|Master\b[^.]{0,30}|Doctor of Philosophy|B\.?\s?Eng\.?|B\.?\s?Sc\.?)\b', re.I)


def own_school_degree_entry(text, name, school_rx, max_span=700):
    """A roster entry that lists its stays as 'September 2021 - August 2026 <institution> <degree>' lines after the name (HKUST Shen's alumni: 'Current position' and 'Thesis title'
    come first): the first such line at THIS school gives the degree (role) and the stay (years). -> (role, years, quote) or None. The quote is the page text from the name to the end of
    that degree phrase (verbatim)."""
    i = (text or '').find(name)
    if i < 0:
        return None
    block = text[i:i + max_span]
    nxt = re.search(r'\b(?:Research focus|Personal website)\b', block)
    for m in DEGREE_BLOCK_RX.finditer(block):
        if not re.search(school_rx, m.group('inst'), re.I):
            continue
        deg = m.group('deg').lower().replace('.', '').replace(' ', '')
        role = 'phd' if deg.startswith(('phd', 'doctor')) else 'masters' if deg.startswith(('mphil', 'msc', 'meng', 'master')) else None
        if not role:
            return None
        y1 = int(m.group('y1'))
        y2 = None if m.group('now') else int(m.group('y2'))
        return role, [y1, y2], block[:m.end()] if not nxt or nxt.start() > m.end() else block[:m.end()]
    return None


def news_item(text):
    """A dated news sentence ('August 2025: Patrick Kastner and I just received a seed grant') names a collaborator, not a roster entry (Georgia Tech round 2)."""
    if re.search(r'\(\s*(?:TLE\s+)?(?:M\.?\s?Phil|Ph\.?\s?D|Master|Undergrad\w*|Postdoc\w*|RA|intern|visiting)\b', (text or '')[:160], re.I):
        return False   # 'Name (MPhil, from X, Sept 2023 - December 2025)': a roster entry with a dated stay, not a news line (HKUST Zhou's MPhil rows)
    m = NEWS_LINE.search(text or '')
    if not m:
        return False
    if (text or '')[m.end() - 1] != ':' and re.match(r'\s*(?:present\b|now\b|current\b|ongoing\b|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(?:19|20)\d\d(?!\s*:)|(?:19|20)\d\d\b(?!\s*:))', (text or '')[m.end():], re.I):
        return False   # 'Zhe Tong September 2026 - Present B.Eng. ...' / 'Sept 2023 - Dec 2025': a stay range after the name, the member's own dates (HKUST Shen's current-members page)
    before = (text or '')[:m.start()]
    return before.count('(') <= before.count(')')   # a 'Oct 2016 - May 2020' inside an open bracket dates a roster entry's stay ('Amir Shaikhha (Departmental lecturer, Jan 2019 - April 2021)'), it is not a news line (Oxford regression)


def moved_in_alumnus(start, ys, alumni, destination):
    """A PI who arrived at the school inside the window (first period / listing year 2016+) lists alumni of their previous institution on the same page: an UNDATED entry that is an
    alumnus or names a later position ('(Current: Faculty at ...)', '-> Google') cannot be placed at this school (Georgia Tech round 1: Prakash's Virginia Tech PhDs)."""
    return bool(start and start >= WINDOW[0] and not ys and (alumni or destination))


def student_reason(cand, pi_start, alumni_ok):
    """Reason a listed name is not admitted by the lab-page rules (None: admissible). cand: flags, years, alumni (bool),
    is_cap (from an archived capture), under_people_heading, single_token, reviewer_drop, seen_current_2016 (the same
    person listed as current on a 2016+ capture)."""
    flags = set(cand.get('flags') or ())
    if cand.get('reviewer_drop') or flags & {'excluded-heading', 'faculty-desc', 'is-a-PI'}:
        return 'not_a_student'
    if cand.get('single_token') or 'not-a-name' in flags:
        return 'name_unresolved'
    ys = cand.get('years') or None
    last = (ys[1] if ys[1] is not None else ys[0]) if ys else None
    if last is not None and last < WINDOW[0]:
        return 'outside_2016_2026'
    if last is not None and pi_start and last < pi_start:
        return 'at_previous_school'
    if cand.get('is_cap') and not cand.get('under_people_heading'):
        return 'not_in_people_section'
    if cand.get('alumni') and not ys and not alumni_ok and not cand.get('seen_current_2016'):
        return 'undated_alumni_cannot_place'
    return None


def is_lab_site(title, url, people_url=None):
    """A lab or group site (vs. the PI's personal homepage): the page title names a lab/group, or the site is its own
    host named as a lab, or its people page is a separate members page."""
    t = fold(title)
    if re.search(r'\b(lab|labs|laboratory|group|research group|team|center|centre)\b', t):
        return True
    host = urlsplit(url or '').hostname or ''
    if re.search(r'lab|group', host.split('.')[0]):
        return True
    if people_url and people_url.rstrip('/') != (url or '').rstrip('/') and \
            re.search(r'/(people|members|team|group|lab-members|our-team)\b', urlsplit(people_url).path, re.I):
        return True
    return False


def pi_quote(text, names):
    """A verbatim stretch of the page text naming the PI (family name), at most 160 characters."""
    for n in names:
        toks_ = [t for t in re.split(r'\s+', str(n).strip()) if t]
        if not toks_:
            continue
        fam = toks_[-1]
        i = fold(text).find(fold(fam))
        if i >= 0:
            a = max(0, i - 60)
            return text[a:i + len(fam) + 60].strip()
    return None


def spread(stamps, k=3):
    """Up to k timestamps spread over the list (first, middle, last)."""
    stamps = sorted(set(stamps))
    if len(stamps) <= k:
        return stamps
    idx = sorted({0, len(stamps) // 2, len(stamps) - 1} if k == 3 else {round(i * (len(stamps) - 1) / (k - 1)) for i in range(k)})
    return [stamps[i] for i in idx]


def read(p):
    p = Path(p)
    if p.suffix == '.gz':
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            if p.name.endswith('.jsonl.gz'):
                return [json.loads(line) for line in f if line.strip()]
            return json.load(f)
    return json.load(open(p, encoding='utf-8'))


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')


LISTING_COVERED = {}   # {department: {years whose listing was read}} of the school being audited (set_listing_coverage)


def set_listing_coverage(school):
    """Years each department's listing was captured and read (listings/<school>/coverage.json, per-department format; emeritus slots never count)."""
    LISTING_COVERED.clear()
    try:
        cov = json.loads(Path(P.data('coverage.json', school)).read_text())
    except (OSError, ValueError, KeyError, TypeError):
        return LISTING_COVERED
    for dept, years in (cov or {}).items():
        if isinstance(years, dict) and all(isinstance(v, dict) for v in years.values()):
            LISTING_COVERED[dept] = {int(y) for y, slots in years.items()
                                     if any(str(v).startswith('ok') for k, v in slots.items() if 'emeritus' not in k.lower() and 'adjunct' not in k.lower())}
    return LISTING_COVERED


def pi_start_year(p):
    ys = []
    for q in p.get('periods') or []:
        m = re.match(r'(\d{4})', str(q.get('start') or ''))
        if m:
            if int(m.group(1)) <= WINDOW[0] and re.search(r'LOWER BOUND', q.get('note') or ''):
                continue   # a lower bound at the window's floor is the first dated listing, not an arrival (CMU round 6: Grossmann, 2016-06-03, was read as a new lab)
            ys.append(int(m.group(1)))
    if ys:
        return min(ys)
    ls = [l['year'] for l in p.get('listings') or [] if l.get('year')]
    if not ls or min(ls) <= WINDOW[0]:
        return None  # a first listing in 2016 is the window's floor, not an arrival (Leonard, Jha: decades at the school)
    y0 = min(ls)
    if LISTING_COVERED:
        # a first listing is an arrival only when the department's listing of the year before was read and is a home (not adjunct /
        # affiliate / courtesy) listing: UW ECE has no listing before 2026 and the Allen adjunct page none before 2025, so Fazel and
        # Hauck (decades at UW) were 'new arrivals' (independent websites audit 2026-11-22)
        first = [l for l in p.get('listings') or [] if l.get('year') == y0]
        if not any((l.get('kind') or '').startswith('dept_listing:') and (y0 - 1) in LISTING_COVERED.get(l['kind'].split(':', 1)[1], set())
                   and not re.search(r'adjunct|affiliate|courtesy|emerit', l.get('quote') or '', re.I) for l in first):
            return None
    return y0


def pi_left_year(p):
    """The year the PI left: a reviewed period's end, else (no periods) the last listing year when it is before 2025."""
    e = pi_end_year(p)
    if e or p.get('periods'):
        return e
    ls = [l['year'] for l in p.get('listings') or [] if l.get('year')]
    return max(ls) if ls and max(ls) < 2025 else None


def pi_end_year(p):
    ends = []
    for q in p.get('periods') or []:
        if q.get('end') in (None, ''):
            return None
        m = re.match(r'(\d{4})', str(q['end']))
        if m:
            ends.append(int(m.group(1)))
    return max(ends) if ends else None


# ---------------------------------------------------------------- the lab-page toolkit (fetch + parse), patched


# Owner ruling 2026-11-12: a robots.txt that answers HTTP 200 with an HTML page holding no robots lines (an SPA catch-all) is 'no rules';
# a service-error / challenge / login page (cloudflare, captcha, anubis, 'Request Error', 'Access Denied', ...) is still not permission.
ROBOTS_LINE_RX = re.compile(r'^\s*(?:user-agent|disallow|allow|sitemap|crawl-delay)\s*:', re.I | re.M)
ROBOTS_HTML_REFUSE_RX = re.compile(r'cf[-_]chl|cf-browser-verification|just a moment|attention required|checking your browser|verify you are (?:a )?human|making sure you.re not a bot|'
                                   r'techaro|anubis[-_.]|g-recaptcha|h-captcha|data-sitekey|bot[- ]?(?:detection|check|protection)|traffic check|type=["\']?password|'
                                   r'<title>[^<]{0,80}(?:log\s?in|sign\s?in|forbidden|unauthori[sz]ed|blocked|error|denied|captcha|challenge|cloudflare|anubis)', re.I)
ROBOTS_HTML_SHORT_RX = re.compile(r'cloudflare|captcha|anubis|request\s+error|access\s+denied|challenge', re.I)   # a short page (a service error / bot-check stub) saying so; a long SPA shell may mention a CDN or a research challenge


def html_robots_is_no_rules(body):
    """True for a 200 robots.txt body that is an HTML page without any robots line and without challenge/error/login markers."""
    b = body or ''
    if '<html' not in b[:2000].lower() and '<!doctype html' not in b[:500].lower():
        return False
    return not ROBOTS_LINE_RX.search(b) and not ROBOTS_HTML_REFUSE_RX.search(b[:60000]) and not (len(b) < 12000 and ROBOTS_HTML_SHORT_RX.search(b))



def names_project_agents(robots_body):
    names = '|'.join(re.escape(agent) for agent in AI_AGENTS)
    return bool(re.search(r'^\s*user-agent\s*:\s*(?:' + names + r')\s*(?:#.*)?$', robots_body, re.I | re.M))

def _host_throttle():
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'fulltext-push'))
    try:
        import host_throttle as HT
        return HT
    except ImportError:
        return None
    finally:
        _sys.path.pop(0)


def archive_original_url(url):
    """Original host policy also applies to CDX lookups and playback URLs."""
    if (urlsplit(url).hostname or '') not in ('web.archive.org', 'archive.org'):
        return None
    if '/cdx/' in urlsplit(url).path:
        return (parse_qs(urlsplit(url).query).get('url') or [''])[0].rstrip('*')
    return unwayback(url)



def transport_policy_denied(host_use, host):
    return host_use(host) in ('none', 'wayback-only')


def live_only_send(send, deferred, request, denied=None, record_denial=None, record_redirect=None, **kwargs):
    """Also stop archive redirects at the transport boundary, before any socket call."""
    if (urlsplit(request.url).hostname or '') in ('web.archive.org', 'archive.org'):
        deferred.add(request.url)
        raise RuntimeError('archive network disabled by live-first mode')
    host = urlsplit(request.url).hostname or ''
    if denied and denied(host):
        raise RuntimeError(f'live host previously refused access: {host}')
    # A redirect destination has not passed its own robots/source checks.
    # Return the 3xx response for recorded follow-up; never automatically visit it.
    kwargs['allow_redirects'] = False
    response = send(request, **kwargs)
    if record_redirect and getattr(response, 'status_code', None) in (301, 302, 303, 307, 308):
        record_redirect(request.url, response.status_code, response.headers.get('Location'))
    if record_denial and live_host_refusal(getattr(response, 'status_code', None), getattr(response, 'content', b'')):
        record_denial(host, response.status_code)
    return response


def live_host_refusal(status, body):
    """A themed per-path access denial does not close the rest of a host."""
    import school_web as SW
    return status in (403, 429) and not SW.path_denial(status, body or b'')


def remember_live_redirect(school, url, status, location):
    """Keep held destinations reviewable without treating them as fetched pages."""
    path = P.RATE_STAMPS / 'labpage-held-redirects.jsonl'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as out:
        fcntl.flock(out, fcntl.LOCK_EX)
        out.write(json.dumps(dict(school=school, url=url, status=status, location=location,
                                  checked_at=now(), result='redirect_held_unchecked_destination')) + '\n')


def live_denials(path=None):
    path = Path(path or P.RATE_STAMPS / 'labpage-live-denials.json')
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def remember_live_denial(host, status, path=None):
    path = Path(path or P.RATE_STAMPS / 'labpage-live-denials.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        states = live_denials(path)
        states.setdefault(host, {'status': status, 'at': now()})
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(states))
        temp.replace(path)


def cached_archive_only(lpcap, school, url, deferred):
    hit = lpcap.cached(school, url)
    if hit:
        return hit
    deferred.add(url)
    return {'url': url, 'capture_url': None, 'status': None, 'error': 'archive-deferred-live-first', 'content': b''}

def configure_labpage_challenges(lpcap):
    """Align new and retained challenge judgments without editing saved outcomes.

    A fresh toolkit process can re-read a full HTTP-200 page that was previously
    mislabeled solely for its embedded Incapsula resource. Genuine host stops,
    existing in-memory stops, response bytes and capture rows remain untouched.
    """
    import school_web as SW
    if not hasattr(lpcap, '_atlas_legacy_challenges'):
        lpcap._atlas_legacy_challenges = (lpcap.CHALLENGE_RX, lpcap.challenge_host)
        lpcap._atlas_legacy_challenge_insert = lpcap._insert
    legacy, original_host = lpcap._atlas_legacy_challenges
    original_insert = lpcap._atlas_legacy_challenge_insert
    contextual = SW.labpage_challenge_pattern(legacy)
    lpcap.CHALLENGE_RX = contextual

    def challenge_host(host, final_url, status, body):
        if SW.labpage_resource_false_positive(legacy, contextual, status, body):
            return None
        return original_host(host, final_url, status, body)

    lpcap.challenge_host = challenge_host

    def insert(con, url, final_url, capture_url, status, body, content_type, error, *args, **kwargs):
        # Only HTTP 200 is eligible for the resource-script correction. Preserve
        # the legacy non-200 stop even though the contextual regex no longer
        # matches that resource. The toolkit handles 429 before its challenge
        # branch; keep that response and its existing cooldown unchanged.
        view = (body or b'')[:200000]
        if status not in (200, 429) and legacy.search(view) and not contextual.search(view):
            error = error or 'bot-challenge'
            lpcap._challenged.add(original_host(lpcap.host_of(url), capture_url or final_url or url, status, body))
        return original_insert(con, url, final_url, capture_url, status, body, content_type, error, *args, **kwargs)

    lpcap._insert = insert


class Kit:
    """hierarchy/labpage-tools-princeton-mit loaded for one school: lpcap (fetch + store), lpev (capture lookup and quote
    checks), autom (member extraction), pubx (publication extraction), names (matching). New captures go to
    hierarchy/<school>/labpage-audit-captures.sqlite (LPCAP_LOCAL); reads also cover the school's earlier stores.
    Patched here, not in the toolkit: >= 3 s per host (Wayback 6 s), and robots.txt groups naming AI agents honoured."""

    def __init__(self, school):
        cfg = SCHOOLS[school]
        self.school = school
        self.deferred_archive_urls = set()
        self.store = P.data('labpage-audit-captures.sqlite', school)
        os.environ['LPCAP_LOCAL'] = str(self.store)
        extra = [str(P.data(f, school)) for f in cfg.get('extra_stores', [])]
        if (P.data('labpage-captures.sqlite', school)).exists():
            extra.append(str(P.data('labpage-captures.sqlite', school)))
        os.environ['LPCAP_EXTRA'] = ':'.join(extra)
        sys.path.insert(0, str(HT / PM))
        import lpcap, lpev, autom, pubx, names  # noqa: E401
        self.lpcap, self.lpev, self.autom, self.pubx, self.names = lpcap, lpev, autom, pubx, names
        # Keep captured transport bytes intact; decode HTTP gzip only for views.
        if not hasattr(lpcap, '_atlas_original_texts'):
            from lab_websites import capture_body_view
            lpcap._atlas_original_texts = lpcap.texts
            lpcap.texts = lambda content, ctype=None: lpcap._atlas_original_texts(capture_body_view(content), ctype)
        self.path_denials = {}
        if os.environ.get('CS_ATLAS_LABPAGE_LIVE_ONLY') == '1':
            send = lpcap._sess.send
            lpcap._sess.send = lambda request, **kw: live_only_send(
                send, self.deferred_archive_urls, request,
                denied=lambda host: live_denials().get(host) or (hasattr(self, 'host_use') and transport_policy_denied(self.host_use, host)),
                record_denial=remember_live_denial,
                record_redirect=lambda url, status, location: remember_live_redirect(school, url, status, location), **kw)
        lpcap.ROOT = pubx.ROOT = str(H)  # the toolkit's own constant predates tools/atlas_paths.py; its file paths now go through atlas_paths.data
        for k_ in list(lpcap.DBS) + [school]:
            lpcap.DBS[k_] = str(P.data('labpage-captures.sqlite', k_))
            lpcap.SISTER[k_] = [p_.replace(str(Path(p_).parents[1]), str(H)) for p_ in lpcap.SISTER.get(k_, [])]
        lpcap.DEFAULT_GAP = max(lpcap.DEFAULT_GAP, HOST_GAP)
        lpcap.LOCKDIR = str(P.RATE_STAMPS / 'hosts')  # shared per-host stamps (atlas_paths RATE_STAMPS), one pace for every job and node
        owait = lpcap._wait
        def _guarded_wait(host):
            owait(host or '_no-host_')  # a link with no host must not name the lock directory itself
            if (host or '').endswith('archive.org'):
                # shared Wayback clock and 429 cooldown (fulltext-push/host_throttle.py, 2026-11-10): wait the cooldown out, low priority
                HT = _host_throttle()
                if HT is not None:
                    HT.wait_slot('web.archive.org', WAYBACK_GAP, low=True)
        lpcap._wait = _guarded_wait
        oinsert = lpcap._insert

        def _insert_noting_429(con, orig, final, cap, status, body, ctype, err, *a, **k):
            if status == 429 and 'archive.org' in str(orig) + str(final):
                HT = _host_throttle()
                if HT is not None:
                    HT.record_429('web.archive.org')   # every client now waits the shared cooldown
            return oinsert(con, orig, final, cap, status, body, ctype, err, *a, **k)
        lpcap._insert = _insert_noting_429
        lpcap.GAPS['web.archive.org'] = WAYBACK_GAP
        lpcap.GAPS['archive.org'] = WAYBACK_GAP
        lpcap.GAPS['api.openalex.org'] = max(lpcap.GAPS.get('api.openalex.org', 0), 1.05)
        import school_web as SW
        configure_labpage_challenges(lpcap)
        lpcap.NO_RULES_BY_RULING = set(SW.robots_ruled_hosts())
        orig = lpcap.robots_allowed
        self.robots_log = {}

        def robots_allowed(url, school_):
            return self._robots_gate(orig, url, school_)
        lpcap.robots_allowed = robots_allowed
        con = lpcap.connect(school)  # create the store
        con.close()
        if os.environ.get('CS_ATLAS_LABPAGE_LIVE_ONLY') == '1':
            # Seed the shared stop list from recorded refusals, so a fresh batch
            # does not ask a denied host again merely because its process is new.
            for source in dict.fromkeys([str(self.store), lpcap.DBS[school]]):
                if not os.path.exists(source):
                    continue
                with sqlite3.connect(f'file:{source}?mode=ro', uri=True) as db:
                    denied_rows = db.execute(f'SELECT {lpcap.COLS} FROM captures WHERE capture_url IS NULL AND status IN (403,429)').fetchall()
                for saved in map(lpcap._row, denied_rows):
                    url, final, status = saved['url'], saved.get('final_url'), saved['status']
                    if not live_host_refusal(status, saved.get('content')):
                        self.path_denials[url] = saved
                        continue
                    host = urlsplit(final or url).hostname or ''
                    if host and not host.endswith('archive.org'):
                        remember_live_denial(host, status)
        try:  # the school charter's host policy (schools/<key>.toml): 'none' is never fetched, live or Wayback; 'wayback-only'
            import school_config as SC  # hosts are read only from Wayback id_ captures (Michigan: Deep Blue, news, record; umich.edu)
            SC.get(school)
            self.host_use = lambda h: SC.host_use(school, h)
            set_profile_pages(school)
            set_listing_coverage(school)
        except Exception:  # noqa: BLE001 (a school without a charter: every host live, robots and challenges still checked)
            self.host_use = lambda h: 'live'
        ofetch = lpcap.fetch
        from shared_capture_cache import CaptureCache, fetch_capture
        shared_captures = CaptureCache(P.CACHE / 'shared-public-captures')
        self._ofetch = ofetch   # the unwrapped fetcher: the archived-robots lookup must not re-enter the robots check (D-0041)

        def fetch(school_, url, **kw):
            original = archive_original_url(url)
            use = self.host_use(urlsplit(original).hostname or '') if original else self.host_use(lpcap.host_of(url) or '')
            if original and (use == 'none' or not self._archive_original_allowed(original)):
                return {'url': url, 'capture_url': None, 'status': None, 'error': 'off-limits-host', 'content': b''}
            if original and os.environ.get('CS_ATLAS_LABPAGE_LIVE_ONLY') == '1':
                return cached_archive_only(lpcap, school_, url, self.deferred_archive_urls)
            if use == 'none':
                return {'url': url, 'capture_url': None, 'status': None, 'error': 'off-limits-host', 'content': b''}
            if not original and os.environ.get('CS_ATLAS_LABPAGE_LIVE_ONLY') == '1':
                if url in self.path_denials:
                    return self.path_denials[url]  # retain the refused path, never retry it
                refusal = live_denials().get(urlsplit(url).hostname or '')
                if refusal and not lpcap.cached(school_, url):
                    return {'url': url, 'capture_url': None, 'status': None, 'http_status': refusal['status'],
                            'error': 'previous-host-refusal-no-retry', 'content': b''}

            if use == 'wayback-only' and not lpcap.WAYBACK_RX.match(url) and 'web.archive.org/cdx/' not in url:
                return {'url': url, 'capture_url': None, 'status': None, 'error': 'wayback-only-host', 'content': b''}
            result = fetch_capture(shared_captures, lpcap, school_, url,
                                   lambda: ofetch(school_, url, **kw), kw)
            if not original and result.get('status') == 403 and not live_host_refusal(403, result.get('content')):
                self.path_denials[url] = result
            return result
        lpcap.fetch = fetch
        pis = read(P.data('pis.json', school))  # autom's is-a-PI flag: every PI of the school, not only the 2026-10-22 input
        autom._all_pis[school] = list(dict.fromkeys(n for p_ in pis for n in [p_['pi']] + list(p_.get('names') or [])))

    def refresh_robots(self, host, scheme='https'):
        """Fetch /robots.txt of ONE named host with the toolkit's own robots code (paced, session, timeouts) and store it as a new, newer robots row of this
        school's capture store; `_ai_allowed` and the toolkit's robots_allowed read the newest row as usual. For a host whose stored row is stale (a 503 or
        an error recorded days ago keeps refusing it: HKUST jiashuo3.github.io, 2026-11-25). No bulk mode, no age rule: the caller names the host."""
        if not host or any(c in host for c in '/*?# ') or host.count('.') < 1:
            raise ValueError(f'refresh_robots needs one explicit host name, not {host!r}')
        lp = self.lpcap
        base = f'{scheme}://{host}'
        con = lp.connect(self.school)
        lp._wait(host)
        try:
            r = lp._sess.get(base + '/robots.txt', timeout=lp.TIMEOUT, allow_redirects=True)
            st, body, final = r.status_code, r.content, r.url
            lp._insert(con, base + '/robots.txt', final, None, st, body, r.headers.get('content-type'), None)
        except Exception as e:  # noqa: BLE001
            st, body, final = None, b'', None
            lp._insert(con, base + '/robots.txt', None, None, None, None, None, repr(e)[:300])
        con.close()
        lp._robots.pop(base, None)
        lp._robots_unknown.discard(base)
        return dict(host=host, robots_url=base + '/robots.txt', status=st, final_url=final, bytes=len(body or b''), refreshed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))

    def _robots_gate(self, orig, url, school_):
        """The toolkit's robots check plus the AI-agent check; under D-0106 (ATLAS_ROBOTS_D0106=1) a refusal that is not an AI-named Disallow is lifted for this
        one page and noted in table d0106_robots of the write store. Everything else (spacing, charter use, challenges) is outside this gate."""
        ok = orig(url, school_)
        if ok:
            ok = self._ai_allowed(url)
        if ROBOTS_D0106.enabled():
            if ok:
                _, st, body = self._stored_robots(url)
                ok = ROBOTS_D0106.decide(st, body, url)   # refuses only on a group naming our crawler (robots_d0106.BINDING, D-0141)
            else:
                ok = self._d0106_allowed(url)
        self.robots_log[urlsplit(url).netloc] = ok
        return ok

    def _archive_original_allowed(self, original):
        """The robots gate for a Wayback capture of `original`: the strict AI-agent check, and under D-0106 (ATLAS_ROBOTS_D0106=1) the same decision as a
        live single page (_robots_gate): an unreadable/erroring robots.txt or a generic Disallow no longer refuses, an AI-named Disallow (wider D-0106 list)
        still does. Found by UESTC 2026-12-03: ivipc.uestc.edu.cn robots.txt answers 403, so its Wayback copies were refused although D-0106 allows them."""
        ok = self._ai_allowed(original)
        if ROBOTS_D0106.enabled():
            if ok:
                _, st, body = self._stored_robots(original)
                ok = ROBOTS_D0106.decide(st, body, original)
            else:
                ok = self._d0106_allowed(original)
        return ok

    def _stored_robots(self, url):
        """(recorded, status, body) of the newest stored robots.txt row for the URL's host (own scheme first), as _ai_allowed reads it."""
        sp = urlsplit(url)
        other = 'https' if sp.scheme == 'http' else 'http'
        own, oth = f'{sp.scheme}://{sp.netloc}/robots.txt', f'{other}://{sp.netloc}/robots.txt'
        sel = 'SELECT status, content FROM captures WHERE url=? AND capture_url IS NULL '
        clean = 'AND error IS NULL AND status NOT IN (301,302,303,307,308) '
        for path in [str(self.store), self.lpcap.DBS[self.school]]:
            if not os.path.exists(path):
                continue
            c = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=60)
            row = c.execute(sel + clean + 'ORDER BY id DESC LIMIT 1', (own,)).fetchone()
            if not row:
                own_any = c.execute(sel + 'ORDER BY id DESC LIMIT 1', (own,)).fetchone()
                row = (c.execute(sel + clean + 'ORDER BY id DESC LIMIT 1', (oth,)).fetchone() if own_any else None) or own_any \
                    or c.execute(sel + 'ORDER BY id DESC LIMIT 1', (oth,)).fetchone()
            c.close()
            if row:
                return True, row[0], (zlib.decompress(row[1]).decode('utf-8', 'replace') if row[1] else '')
        return False, None, ''

    def _d0106_allowed(self, url):
        """D-0106: only a robots group that names an AI crawler and disallows the path refuses. A host the owner ruled to read its ARCHIVED robots.txt
        (D-0041) still has that archived file checked for AI-named groups. Records the decision when the strict check would have refused."""
        recorded, st, body = self._stored_robots(url)
        if not ROBOTS_D0106.decide(st, body, url):
            return False
        sp = urlsplit(url)
        if os.environ.get('CS_ATLAS_LABPAGE_LIVE_ONLY') == '1' and st == 200 and names_project_agents(body or ''):
            return False  # the top-25/source policy excludes hosts naming these agents entirely; D-0106 does not lift it
        import school_web as SW
        if (st != 200 or '<html' in (body or '')[:500].lower()) and st not in (404, 410) and (sp.hostname or '').lower() in SW.archived_robots_rulings():
            self._archived_robots_allow(url)   # fills self.archived_robots[host]
            d = self.archived_robots.get((sp.hostname or '').lower()) or {}
            if d.get('state') == 'archived' and not ROBOTS_D0106.decide(200, d.get('body'), url):
                return False
        con = self.lpcap.connect(self.school)
        con.execute('CREATE TABLE IF NOT EXISTS d0106_robots (url TEXT, fetched_at TEXT, robots_status INT, note TEXT)')
        con.execute('INSERT INTO d0106_robots VALUES (?,?,?,?)', (url, datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), st, ROBOTS_D0106.NOTE))
        con.commit()
        con.close()
        return True

    def d0106_note(self, url):
        """'d0106' when this URL was allowed under D-0106 in the write store, else None."""
        con = self.lpcap.connect(self.school)
        try:
            r = con.execute('SELECT note FROM d0106_robots WHERE url=? ORDER BY rowid DESC LIMIT 1', (url,)).fetchone()
        except sqlite3.OperationalError:
            r = None
        con.close()
        return r[0] if r else None

    def _ai_allowed(self, url):
        import urllib.robotparser
        sp = urlsplit(url)
        # the URL's own scheme first. A usable own-scheme row decides. An own-scheme redirect or error row defers to a usable row of the other scheme
        # when there is one (NTU: http://www robots 301 shadowed the https 200); alone it stays 'not permission'. No own-scheme row: the other scheme's newest row.
        other = 'https' if sp.scheme == 'http' else 'http'
        own, oth = f'{sp.scheme}://{sp.netloc}/robots.txt', f'{other}://{sp.netloc}/robots.txt'
        sel = 'SELECT status, content FROM captures WHERE url=? AND capture_url IS NULL '
        clean = 'AND error IS NULL AND status NOT IN (301,302,303,307,308) '
        body, st, recorded = '', None, False
        for path in [str(self.store), self.lpcap.DBS[self.school]]:
            if not os.path.exists(path):
                continue
            c = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=60)
            row = c.execute(sel + clean + 'ORDER BY id DESC LIMIT 1', (own,)).fetchone()
            if not row:
                own_any = c.execute(sel + 'ORDER BY id DESC LIMIT 1', (own,)).fetchone()
                row = (c.execute(sel + clean + 'ORDER BY id DESC LIMIT 1', (oth,)).fetchone() if own_any else None) or own_any \
                    or c.execute(sel + 'ORDER BY id DESC LIMIT 1', (oth,)).fetchone()
            c.close()
            if row:
                recorded = True
                st, body = row[0], (zlib.decompress(row[1]).decode('utf-8', 'replace') if row[1] else '')
                break
        if not recorded:
            return True  # caller's robots fetch has not occurred yet
        import school_web as SW
        if SW.robots_ruled_no_rules(sp.hostname, st, body):
            return True  # owner ruling 2026-11-14 (docs/host-rulings.json robots.override): this host's 405 / HTML error stub is 'no rules'
        if st == 200 and '<html' in body[:500].lower() and html_robots_is_no_rules(body):
            return True  # an SPA catch-all page served at /robots.txt: no rules (owner 2026-11-12)
        if (st != 200 or '<html' in body[:500].lower()) and st not in (404, 410) and (sp.hostname or '').lower() in SW.archived_robots_rulings():
            return self._archived_robots_allow(url)   # D-0041: the live robots.txt is unreadable (TLS), the archived one decides
        if st != 200 or '<html' in body[:500].lower():
            return st in (404, 410)  # redirects/errors/challenge HTML are not usable permission
        if os.environ.get('CS_ATLAS_LABPAGE_LIVE_ONLY') == '1' and names_project_agents(body):
            return False  # the top-25/source policy excludes hosts naming these agents entirely
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(body.splitlines())
        return all(rp.can_fetch(a, url) for a in AI_AGENTS)

    def _archived_robots_allow(self, url):
        """D-0041 (owner 2026-11-22): the newest Wayback capture of a ruled host's own robots.txt decides, per URL. A Disallow for our agent
        or any group naming an AI agent refuses; no archived robots.txt = no rules; a failed lookup refuses (fail closed). The archived file
        (timestamp, sha256) is kept per host in self.archived_robots for the record."""
        import urllib.parse
        import urllib.robotparser
        host = (urlsplit(url).hostname or '').lower()
        cache = self.__dict__.setdefault('archived_robots', {})
        if host not in cache:
            dec = dict(host=host, timestamp=None, sha256=None, state='lookup_failed', body=None)
            rows, answered = [], False
            for scheme in ('https', 'http'):
                cdx = 'https://web.archive.org/cdx/search/cdx?' + urllib.parse.urlencode(
                    dict(url=f'{scheme}://{host}/robots.txt', output='json', filter='statuscode:200', fl='timestamp,original,digest'))
                r = self._ofetch(self.school, cdx, check_robots=False)
                try:
                    got = json.loads(r.get('content') or b'')
                except ValueError:
                    continue
                answered = True
                rows += got[1:] if got else []
            if answered and not rows:
                dec['state'] = 'no_archived_robots'
            elif rows:
                ts, orig = sorted(rows)[-1][0], sorted(rows)[-1][1]
                r = self._ofetch(self.school, f'https://web.archive.org/web/{ts}id_/{orig}', check_robots=False)
                if r.get('status') == 200:
                    dec.update(timestamp=ts, sha256=r.get('sha256'), state='archived', body=(r.get('content') or b'').decode('utf-8', 'replace'))
            cache[host] = dec
            print(json.dumps(dict(archived_robots={k: v for k, v in dec.items() if k != 'body'})), file=sys.stderr)
        d = cache[host]
        if d['state'] == 'no_archived_robots':
            return True
        if d['state'] != 'archived':
            return False
        if names_project_agents(d['body']):
            return False
        rp = urllib.robotparser.RobotFileParser(); rp.parse(d['body'].splitlines())
        return rp.can_fetch(self.lpcap.UA, url) and all(rp.can_fetch(a, url) for a in AI_AGENTS)

    # fetching
    def get(self, url, wb=True):
        """Live page (robots, pacing, challenge detection), else the newest Wayback id_ capture. -> lpcap result dict."""
        return self.lpcap.get(self.school, url, wb=wb)

    def fetch(self, url, **kw):
        return self.lpcap.fetch(self.school, url, **kw)

    def cdx(self, url, frm=2016, to=2026):
        return self.lpcap.wayback_cdx(self.school, url, frm=frm, to=to)

    def src_of(self, url):
        """The stored copy to read for a URL: the live capture when there is one, else the newest Wayback id_ capture."""
        if not url or self.stored(url)[0]:
            return url
        for path in [str(self.store), self.lpcap.DBS[self.school]] + os.environ.get('LPCAP_EXTRA', '').split(':'):
            if not path or not os.path.exists(path):
                continue
            c = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=60)
            try:
                b = re.sub(r'^https?://', '', url).rstrip('/')
                vs = [f'{sch}://{b}{sl}' for sch in ('http', 'https') for sl in ('', '/')]
                row = c.execute('SELECT capture_url FROM captures WHERE url IN (?,?,?,?) AND capture_url IS NOT NULL AND status=200 '
                                'AND error IS NULL ORDER BY capture_url DESC LIMIT 1', vs).fetchone()
            except sqlite3.OperationalError:
                row = None
            c.close()
            if row:
                return row[0]
        return url

    def import_school_web(self, path, urls):
        """Copy a protocol school's stored pages (tools/school_web.py container: tables live and captures) for these page URLs
        into the audit store, unchanged (their own fetched_at and sha256; copied_from names the container), so the
        extractors read them without fetching again. Original transport bytes and their SHA stay paired; gzip is decoded only in reading views."""
        if not os.path.exists(path):
            return 0
        src = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=60)
        tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'live', 'captures'} <= tables:
            # Older schools use an unrelated pages/linkcheck database at this
            # logical path. Their normal lpcap caches remain the source of bytes.
            src.close()
            return 0
        dst = self.lpcap.connect(self.school)
        n = 0
        for u in urls:
            if not u:
                continue
            rows = [(u, None, f, st, sha, ct, raw) for f, st, sha, ct, raw in src.execute(
                'select fetched_at, status, sha256, content_type, raw_zlib from live where url=? and status=200', (u,))]
            rows += [(pu, cap, f, st, sha, ct, raw) for pu, cap, f, st, sha, ct, raw in src.execute(
                'select page_url, capture_url, fetched_at, http_status, sha256, content_type, raw_zlib from captures '
                'where (page_url=? or capture_url=?) and http_status=200', (u, u))]
            for url, cap, f, st, sha, ct, raw in rows:
                if not raw:
                    continue
                body = zlib.decompress(raw)
                if hashlib.sha256(body).hexdigest() != sha:
                    continue  # inconsistent originals cannot supply verified bytes
                existing = dst.execute('select content from captures where url=? and capture_url is ? and sha256=?', (url, cap, sha))
                if any(saved and zlib.decompress(saved) == body for (saved,) in existing):
                    continue
                # Append a faithful copy; retain any older inconsistent copy for review.
                dst.execute('insert into captures(url,final_url,capture_url,fetched_at,status,sha256,content_type,content,error,copied_from) '
                            'values (?,?,?,?,?,?,?,?,?,?)', (url, cap or url, cap, f, st, sha, ct, zlib.compress(body, 9), None,
                                                             os.path.basename(path)))
                n += 1
        dst.commit()
        dst.close()
        src.close()
        self.lpev._cache.clear()
        return n

    def stored(self, src):
        try:
            return self.lpev.cap(self.school, src)
        except (KeyError, ValueError):
            return None, None


def result_of(r):
    """A fetch result as a check result word."""
    if r.get('error') == 'robots-disallowed':
        return 'robots_disallowed'
    if r.get('error') == 'robots-unknown':
        return 'robots_unknown'
    if r.get('error') in ('bot-challenge', 'host-challenged-skip'):
        return 'bot_challenge'
    if r.get('error') == 'off-limits-host':
        return 'off_limits'
    if r.get('error') == 'archive-deferred-live-first':
        return 'wayback_deferred'
    if r.get('error') == 'wayback-only-host':
        return 'wayback_only_host'
    if r.get('status') == 200 and r.get('content'):
        return 'ok_wayback' if r.get('capture_url') else 'ok'
    if r.get('status'):
        return f"http_{r['status']}"
    if r.get('http_status'):
        return f"http_{r['http_status']}"
    return 'unreachable' if r.get('error') else 'no_capture'


# ---------------------------------------------------------------- discovery
SOCIAL = ('linkedin.com', 'twitter.com', 'x.com', 'facebook.com', 'instagram.com', 'youtube.com', 'scholar.google', 'orcid.org',
          'researchgate.net', 'dblp.org', 'dblp.uni-trier.de', 'github.com', 'wikipedia.org', 'bsky.app', 'mastodon', 'academia.edu',
          'semanticscholar.org', 'scopus.com', 'webofscience.com', 'doi.org', 'google.com', 'zoom.us', 'calendly.com', 'wikidata.org',
          'mathgenealogy.org', 'genealogy.math.ndsu', 'zbmath.org', 'ams.org/mathscinet', 'twitter', 'threads.net', 'publons.com',
          'ieeexplore', 'acm.org', 'pubmed', 'ncbi.nlm.nih.gov', 'arxiv.org', 'openreview.net', 'loop.frontiersin', 'mailto:',
          'isni.org', 'viaf.org', 'id.loc.gov', 'd-nb.info', 'catalogue.bnf.fr', 'idref.fr', 'isni.oclc', 'kb.nl', 'nla.gov.au',
          'nii.ac.jp', 'id.ndl.go.jp', 'lccn.loc.gov', 'babelnet', 'ror.org', 'crossref.org', 'mathscinet', 'genealogy.ams.org',
          'phonebook.sydney.edu.au')   # 2026-12-20: the staff phone book's name search, taken as 122 people's homepage
WEBWORD = re.compile(r'\b(web\s*sites?|websites?|home\s*pages?|homepages?|web\s*pages?|webpages?|personal pages?|personal sites?|lab|laboratory|'   # plural: Oxford CS 'Personal web pages with links'
                     r'group|research group|research site|visit)\b', re.I)
PEOPLE_LINK = re.compile(r'^\W*((our|the|lab|group|current)\s+)?(people|members?|team|group members?|lab members?|students?|'
                         r'personnel|researchers|group|lab|research group|who we are|advisees|phd students|\u5728\u8bfb\u7814\u7a76\u751f|\u5728\u8bfb\u5b66\u751f|\u56e2\u961f\u6210\u5458|\u8bfe\u9898\u7ec4\u6210\u5458|\u5b9e\u9a8c\u5ba4\u6210\u5458|\u6210\u5458|\u5b66\u751f|\u7814\u7a76\u751f|\u4eba\u5458|\u56e2\u961f)\W*$', re.I)
ALUMNI_LINK = re.compile(r'\b(alumni|alumnae|alums|former (members|students|group members|lab members)|past (members|students)|'
                         r'graduated students|previous (members|students|researchers|students/researchers))\b', re.I)
PUBS_LINK = re.compile(r'^\W*((selected|recent|all|full|research|our|lab|group)\s+)?(publications?|papers|bibliography|pubs|'
                       r'publication list|list of publications)\W*$', re.I)
STUDENT_HEAD = re.compile(r'\b(students?|advisees?|ph\.?\s?ds?|postdocs?|group members|lab members|current members|alumni|'
                          r'graduated|mentees|research group|post-?docs?|post-?doctoral|graduates?|undergrad\w*|members|team|people|'
                          r'researchers|visitors|former|current|doctoral|masters?|interns?|staff)\b', re.I)
GENERIC_PAGE_RX = re.compile(r'/(undergraduate|graduate|admissions?|visit|apply|news|events?|students|academics|programs?|'
                             r'giving|calendar|directory|about-us|contact)\b', re.I)
PLACEHOLDER_RX = re.compile(r'under construction|coming soon|best viewed with|frames-compatible browser|site is being (?:rebuilt|redesigned)|default web site page|it works!', re.I)
PROFILE_RX = re.compile(r'/(people|peoples|faculty|directory|profiles?|persons?|staff|academic-staff|our-people|bios?)/(profile/|faculty/|professors/)?[^/?#]+'
                        r'(/(overview|bio|about|profile|research|publications))?/?$', re.I)
NOT_HOME = re.compile(r'/news/|/events?/|/article|wikipedia|/\d{4}/\d{2}/|people-list|/people/?$|/faculty/?$|/directory|'
                      r'/oai/|dataspace|/courses?/|\.pdf$|cv\.html?$|/cv/?$|resume', re.I)


def family(name):
    t = [x for x in re.split(r'[\s,]+', re.sub(r'\([^)]*\)', ' ', str(name))) if x and not re.fullmatch(r'(jr|sr|ii|iii|iv)\.?', x, re.I)]
    return t[-1] if t else ''


def unwrap(u):
    """A mail-security redirect (Outlook safelinks, urldefense) -> the URL it wraps."""
    from urllib.parse import parse_qs, unquote
    sp = urlsplit(u or '')
    if (sp.hostname or '').endswith('safelinks.protection.outlook.com'):
        v = parse_qs(sp.query).get('url')
        return v[0] if v else u
    m = re.match(r'^https?://urldefense(?:\.proofpoint)?\.com/v3/__(.+?)__', u or '')
    return unquote(m.group(1)) if m else u


def unwayback(u):
    m = re.match(r'^https?://web\.archive\.org/web/\d+(?:id_|if_)?/(.+)$', u or '')
    if not m:
        return u
    v = m.group(1)
    if not re.match(r'^https?://', v):
        v = 'http://' + v.lstrip('/')
    v = re.sub(r':80(?=/)', '', v)
    return v


def social(u):
    """A social, index, authority or publisher URL (never a lab site). Host entries match the host or its subdomains
    ('google.com' is Google itself, not sites.google.com); entries with a path or scheme match as substrings."""
    lu = (u or '').lower()
    h = urlsplit(lu).hostname or ''
    for e in SOCIAL:
        if '/' in e or ':' in e:
            if e in lu:
                return True
        elif e == 'google.com':
            if h in ('google.com', 'www.google.com'):
                return True
        elif re.search(r'\.(com|org|net|app|edu|gov|fr|nl|au|jp|io|de|info|social)$', e):
            if h == e or h.endswith('.' + e):
                return True
        elif e in h:
            return True
    return False


def link_base(row, url):
    """Links in a Wayback id_ capture are relative to the original page, not to web.archive.org."""
    return row.get('url') if row.get('capture_url') else (row.get('final_url') or url)


PROFILE_PAGES = []   # the school charter's [web].profile_pages: host+path regexes of its institutional profile directories (set_profile_pages)


def set_profile_pages(school):
    """Load the charter's [web].profile_pages (UW 2026-11-22: people.ece.uw.edu/<name>/, www.hcde.washington.edu/<name>, uwmedicine.org/bios/
    are profile cards that the path rule misses; a blanket 'people.' host rule would wrongly take MIT's people.csail personal sites)."""
    try:
        import school_config as SC
        rx = SC.field(SC.get(school), 'web.profile_pages') or []
    except Exception:  # noqa: BLE001 (a fixture or a school without a charter)
        rx = []
    PROFILE_PAGES[:] = [re.compile(x, re.I) for x in rx]
    return PROFILE_PAGES


def charter_profile_page(url):
    sp = urlsplit(url or '')
    hp = (sp.hostname or '') + (sp.path or '/')
    return any(rx.search(hp) for rx in PROFILE_PAGES)


def is_profile(url, dom):
    h = urlsplit(url or '').hostname or ''
    if charter_profile_page(url):
        return True
    if not re.search(dom, h):
        return False
    if re.match(r'^profiles?\.', h):
        return '~' not in (url or '')
    m = re.search(dom, h)
    before = [l for l in h[:m.start()].strip('.').split('.') if l]
    if before and re.search(r'(?:^|-)lab(?:-|$)', before[0], re.I):
        return False   # an explicitly named lab's adviser page is not a department-directory card
    if len(before) >= 2 and before[0] not in ('www', 'people', 'faculty', 'ihome', 'ee', 'cs') and not re.fullmatch(r'www\d+', before[0]):   # a lab on a school sub-domain (nics.ee, hcsi.cs, fi.ee ...): its /people/<name>/ pages are the lab's, not a directory profile (Tsinghua site-finder, \u674e\u5b66\u6e05)
        return False
    return bool(PROFILE_RX.search(urlsplit(url).path or '') and '~' not in (url or ''))


def excluded_campus_only(school, txt):
    """True when a page names only the charter's EXCLUDED institution form (CUHK-Shenzhen: `[affiliation].excluded_regex`) and no affiliation the
    charter admits (`[affiliation].regex`) in the text given (callers pass the page header, where the byline sits): a website of that page's owner is an other-institution site, never this school's (CUHK 2026-11-25,
    Minghua Chen: 'The Chinese University of Hong Kong (Shenzhen) (on leave), City University of Hong Kong'; owner decision D-0014)."""
    import school_config
    aff = school_config.get(school).get('affiliation') or {}
    if not aff.get('excluded_regex') or not aff.get('regex'):
        return False
    return bool(re.search(aff['excluded_regex'], txt or '', re.I) and not re.search(aff['regex'], txt or '', re.I))


def retained_listing_source(school, listing):
    """Read the exact census source bytes before requesting a newer page.

    A later refusal does not erase an already captured historical source. URL,
    successful capture status and the reviewed original SHA must all match;
    extracted text and unverified cache metadata never stand in for the body.
    """
    url, sha = listing.get('url'), listing.get('sha256')
    if not url or not re.fullmatch(r'[a-f0-9]{64}', sha or ''):
        return None
    for name in ('school-captures.sqlite', 'listings-captures.sqlite'):
        path = P.data(name, school)
        if not path.exists():
            continue
        with sqlite3.connect(f'file:{path}?mode=ro', uri=True) as con:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table, digest, raw in (('live', 'sha256', 'raw_zlib'),
                                       ('captures', 'sha256', 'raw_zlib'),
                                       ('js_render', 'dom_sha256', 'dom_zlib')):
                if table not in tables:
                    continue
                cols = {r[1] for r in con.execute(f'PRAGMA table_info("{table}")')}
                status = 'http_status' if 'http_status' in cols else 'status'
                urls = [c for c in ('url', 'page_url', 'capture_url') if c in cols]
                if not {digest, raw, status} <= cols or not urls:
                    continue
                query = (f'SELECT * FROM "{table}" WHERE "{digest}"=? AND "{status}"=200 AND ('
                         + ' OR '.join(f'"{c}"=?' for c in urls) + ')')
                cur = con.execute(query, (sha, *([url] * len(urls))))
                for record in cur:
                    row = dict(zip((c[0] for c in cur.description), record))
                    try:
                        body = zlib.decompress(row[raw])
                    except (zlib.error, TypeError):
                        continue
                    if hashlib.sha256(body).hexdigest() != sha:
                        continue
                    return dict(url=unwayback(url), final_url=row.get('final_url') or url,
                                capture_url=row.get('capture_url'), fetched_at=row.get('fetched_at'),
                                status=200, sha256=sha, content=body,
                                content_type=row.get('content_type') or 'text/html',
                                retained_source=f'{name}:{table}')
    return None


def named_card_profile_links(kit, row, base, names):
    """The enclosing link of one exactly named faculty-card heading.

    A directory can put the person's name and a long appointment title inside
    the same anchor. Match its explicit name element, never the title or a
    neighbouring card. Distinct links for the same printed name stay pending.
    """
    from bs4 import BeautifulSoup
    from lab_websites import capture_body_view

    soup = BeautifulSoup(capture_body_view(row.get('content') or b''), 'html.parser')
    found = {}
    for node in soup.select('.profile-name'):
        name = node.get_text(' ', strip=True)
        if not name or not any(kit.names.match_one(name, n) for n in names):
            continue
        anchor = node.find_parent('a', href=True)
        if anchor is None:
            continue
        url = urljoin(base, anchor['href'])
        if urlsplit(url).scheme in ('http', 'https') and not social(url):
            found.setdefault(url, name)
    return list(found.items()) if len(found) == 1 else []


def card_website_links(kit, row, base, names):
    """Links labelled 'Personal Website' / 'Homepage' ... inside the directory card of this PI. A card (CUHK ERG: div.people-wrap) carries the name as a
    plain element and the link text names no one, so the name-anchor scan of the listing misses it (CUHK 2026-11-25: 13 of 50 sampled websites
    were missed). Card-scoped only: an ancestor of at most 1200 characters whose short elements carry this PI's name; a page-wide link never counts.
    Name forms: the matcher's, or the same name tokens in any order with initials and hyphens ignored ('SO Man Cho Anthony' = 'Anthony Man-Cho So',
    'NAIR Chandra M.' = 'Chandra Nair'); a card with ONE extra token ('YUAN Wu Scott' for 'Wu Yuan') counts only when it is the page's only such card."""
    from bs4 import BeautifulSoup

    def tokens(text):
        text = ''.join(c for c in unicodedata.normalize('NFKD', re.sub(r',\s*JP$', '', text)) if not unicodedata.combining(c))
        return frozenset(t for t in re.findall(r'[a-z]+', text.casefold()) if len(t) > 1)

    want = [tokens(n) for n in names if len(tokens(n)) >= 2]
    try:
        from lab_websites import capture_body_view
        soup = BeautifulSoup(capture_body_view(row['content']), 'html.parser')
    except Exception:  # noqa: BLE001 (malformed bytes: no links)
        return []
    found = []   # (rank, card element id, href, text): rank 0 = exact name form, 1 = one extra token
    for a in soup.find_all('a', href=True):
        txt = a.get_text(' ', strip=True)
        if not txt or not WEBWORD.search(txt) or not a['href'].startswith(('http', '/', '..')):
            continue
        for card in list(a.parents)[:5]:
            if card.name in ('body', 'html', '[document]') or len(card.get_text(' ', strip=True)) > 1200:
                break
            if sum(1 for x in card.find_all('a', href=True) if WEBWORD.search(x.get_text(' ', strip=True))) > 1:
                break   # the ancestor spans two cards: a neighbour's name must never claim this link
            rank = None
            for t in (e.get_text(' ', strip=True) for e in card.find_all(True)):
                if len(t) >= 80:
                    continue
                tk = tokens(t)
                if any(kit.names.match_one(re.sub(r',\s*JP$', '', t), n) for n in names) or tk in want:
                    rank = 0
                    break
                if rank is None and any(w < tk and len(tk - w) == 1 for w in want):
                    rank = 1
            if rank is not None:
                found.append((rank, id(card), urljoin(base, a['href']), txt))
                break
    exact = [f for f in found if f[0] == 0]
    if exact:
        return [(h, t) for _, _, h, t in exact]
    extra = {f[1] for f in found}
    return [(h, t) for _, _, h, t in found] if len(extra) == 1 else []


def embedded_roster_homepages(content, names):
    """Read a literal native homepage field from one exactly named JSON card.

    A duplicate printed name stays unresolved. Never execute the source script
    or borrow the neighbouring person's homepage or top-level javascript URL.
    """
    from lab_websites import capture_body_view
    body = capture_body_view(content)
    text = body.decode('utf-8', 'replace') if isinstance(body, bytes) else str(body or '')
    marker = re.search(r'\bvar\s+ret\s*=\s*(\[)', text)
    if not marker:
        return []
    try:
        records, _ = json.JSONDecoder().raw_decode(text, marker.start(1))
    except ValueError:
        return []
    norm = lambda value: ' '.join(unicodedata.normalize('NFKC', str(value or '')).split())
    wanted = {norm(name) for name in names}
    matches = [r for r in records if isinstance(r, dict) and norm(r.get('showTitle')) in wanted]
    if len(matches) != 1:
        return []
    fields = matches[0].get('fields') or {}
    url = fields.get('grzy') if isinstance(fields, dict) else None
    if not isinstance(url, str):
        return []
    url = url.strip()
    parts = urlsplit(url)
    return [(url, 'Homepage (native fields.grzy)')] if parts.scheme in ('http', 'https') and parts.hostname and not re.search(r'\s', url) else []


def site_links(kit, row, base):
    try:
        from lab_websites import capture_body_view
        return kit.lpcap.links(capture_body_view(row['content']), base)
    except Exception:  # noqa: BLE001 (malformed bytes: no links)
        return []


def printed_profile_homepages(content):
    """Literal labelled homepage URLs in an individual profile, without an anchor."""
    from bs4 import BeautifulSoup
    from lab_websites import capture_body_view
    soup = BeautifulSoup(capture_body_view(content), 'html.parser')
    label = re.compile(r'^(?:个人主页|个人网站|主页地址|(?:personal\s+|faculty\s+)?(?:home\s*page|web\s*site))\s*[:：]?\s*(https?://[^\s<>，。；、]+)', re.I)
    out = []
    for block in soup.find_all(['p', 'li', 'td']):
        match = label.match(' '.join(block.get_text(' ', strip=True).split()))
        if match:
            url = match.group(1).rstrip('.,;')
            if urlsplit(url).hostname:
                pair = (url, 'Homepage (printed URL)')
                if pair not in out:
                    out.append(pair)
    return out


def faculty_basis_cms_profile(p, domain):
    """An exact native faculty-basis source is a profile lead, never a website verdict."""
    source = p.get('piBasis') or {}
    url = source.get('url') or ''
    parts = urlsplit(url)
    if (parts.scheme in ('http', 'https') and not parts.query and not parts.fragment
            and re.search(r'(?:^|\.)(?:' + domain + r')$', parts.hostname or '')
            and re.fullmatch(r'/info/\d+/\d+\.html?', parts.path)
            and source.get('kind') == 'ladder_faculty' and source.get('quote')
            and re.fullmatch(r'[0-9a-f]{64}', source.get('sha256') or '')):
        return url
    return None


def modal_website_links(kit, row, base, names):
    """Follow only the uniquely named directory trigger's own modal."""
    from bs4 import BeautifulSoup
    from lab_websites import capture_body_view
    soup = BeautifulSoup(capture_body_view(row.get('content') or b''), 'html.parser')
    triggers = soup.select('[data-reveal-id]')
    if not triggers:
        return None
    ids = {a.get('data-reveal-id') for a in triggers
           if any(kit.names.match_one(a.get_text(' ', strip=True), n) for n in names)
           or any(kit.names.match_one(im.get('alt') or '', n) for im in a.find_all('img') for n in names)}
    if len(ids) != 1:
        return []
    targets = soup.find_all(id=next(iter(ids)))
    if len(targets) != 1:
        return []
    return [(urljoin(base, a['href']), a.get_text(' ', strip=True))
            for a in targets[0].find_all('a', href=True)
            if WEBWORD.search(a.get_text(' ', strip=True))]


def profile_outgoing_links(kit, row, base, names):
    """Keep directory links inside the native person’s own card or modal."""
    modal = modal_website_links(kit, row, base, names)
    if modal is not None:
        return modal
    if re.search(r'/(?:people|members)/(?:alumni|former)(?:[-/]|$)', urlsplit(base).path, re.I):
        return card_website_links(kit, row, base, names)
    return list(dict.fromkeys(site_links(kit, row, base) + printed_profile_homepages(row.get('content') or b'')))


def classify_links(lks, site_url, domain_rx):
    """people / alumni / pubs links on a site page: same host, or the site's own path, or a sibling on the school domain."""
    out = collections.defaultdict(list)
    sh = urlsplit(site_url).hostname or ''
    sp = urlsplit(site_url).path or '/'
    seg = sp.strip('/').split('/')[0] if sp.strip('/') else ''
    for href, txt in lks:
        h = urlsplit(href).hostname or ''
        if not href.startswith('http') or social(href) or href.rstrip('/') == site_url.rstrip('/'):
            continue
        same = h == sh or (h.endswith('.' + sh.split('.', 1)[-1]) and re.search(domain_rx, h) and re.search(domain_rx, sh))
        if not same:
            continue
        if h == sh and seg and seg.lower() not in ('group', 'groups', 'people', 'team', 'lab', 'home', 'members', 'research') and (urlsplit(href).path.strip('/').split('/') or [''])[0] != seg:
            continue  # a personal page on a department host (/~user/...): only links under the same first path segment
        segs = [x for x in sp.split('/') if x]
        if segs and re.search(r'\.html?$', segs[-1], re.I):
            segs = segs[:-1] + ['']   # a site given as a page of its own directory (/~user/en.html): its siblings (/~user/student-en.html) are the site's own pages
        if h == sh and len(segs) >= 2 and segs[1] and not (urlsplit(href).path or '/').startswith('/' + '/'.join(segs[:2])):
            continue  # a page two levels deep (/people/pattie/...): never the institution's own /people/ listing
        t = (txt or '').strip()
        path = urlsplit(href).path.lower()
        if ALUMNI_LINK.search(t) or re.search(r'/(alumni|former|past-members|alums)\b', path):
            out['alumni'].append(href)
        elif PUBS_LINK.match(t) or re.search(r'/(publications?|papers|pubs|bibliography)(\.html?|/)?$', path):
            out['pubs'].append(href)
        elif PEOPLE_LINK.match(t) or re.search(r'/(people|members|team|group|students?|lab-members|our-team|personnel)(\.html?|/)?$', path):
            out['people'].append(href)
    return {k: list(dict.fromkeys(v)) for k, v in out.items()}


def has_student_section(kit, row):
    try:
        t = kit.lpcap.page_text(row['content'], row.get('content_type'))
    except Exception:  # noqa: BLE001
        return False
    return bool(re.search(r'(current|graduate|ph\.?\s?d\.?|doctoral|former|past)\s+(students|advisees|members)|\bstudents\s*:|'
                          r'\badvisees\b|\bmy (students|group)\b|\bgroup members\b|\bpostdocs?\b', t, re.I))


def apply_registered_people_page(kit, ctx, pi, site_url, chosen, pages, add):
    """The lab-websites register's reviewed people_page for this PI, when it sits on the chosen site's host, is the people page whatever the site's own links say
    (AISL sjtuaiseclab.github.io/student/ was never linked as 'people'); it must still fetch (robots, pacing) as a 200 page."""
    reg = (ctx.get('registered') or {}).get(pi) or {}
    pp = reg.get('people_page')
    if not pp or chosen.get('people_page') == pp:
        return False
    if urlsplit(pp).hostname != urlsplit(site_url).hostname and not (chosen.get('people_page') and reg.get('url') and urlsplit(reg['url']).hostname == urlsplit(pp).hostname):
        return False   # another host's page replaces a people page the chosen site already linked, and only when the register's own reviewed site sits on that host (纪幸辰: faculty platform registered, a lab site linked from the profile ranked first)
    rr = kit.get(pp)
    add('registered_people_page', pp, result_of(rr), on=site_url, capture_url=rr.get('capture_url'), sha256=rr.get('sha256'))
    if rr.get('status') == 200 and rr.get('content'):
        chosen['people_page'] = pp
        pages.append(('people', pp))
        return True
    return False


def registered_site(url, reg_url):
    """True when `url` is the website the lab-websites register recorded for the PI."""
    return bool(reg_url and url.rstrip('/') == reg_url.rstrip('/'))


def history_captures(kit, p, pages, add):
    """Wayback history of people and alumni pages: one CDX lookup per page and up to three spread captures (first, middle, last of 2016+ or the PI's first year).
    -> {page url: [capture urls]}; every request goes through the shared start-to-start Wayback slot (Kit)."""
    wb = {}
    first = max(WINDOW[0], pi_start_year(p) or WINDOW[0])
    for k, u in pages:
        if k not in ('people', 'alumni'):
            continue
        rows = kit.cdx(u, frm=first, to=WINDOW[1])
        add('wayback_cdx', u, f'{len(rows)} captures', frm=first)
        caps = []
        for ts in spread([r_[0] for r_ in rows], 3):
            orig = next(r_[1] for r_ in rows if r_[0] == ts)
            cu = kit.lpcap.wayback_id(ts, orig)
            r = kit.fetch(cu, check_robots=False)
            add('wayback_capture', cu, result_of(r), sha256=r.get('sha256'))
            if r.get('status') == 200:
                caps.append(cu)
        wb[u] = caps
    return wb


# V4a (2026-11-17): the order in which a PI's candidate sites are evaluated, and the sources whose proof ends the search (docs/LAB-PAGES.md, 'Local sources first').
# reviewed rows (the register, the earlier pass, its seeds) -> stored evidence and earlier finds -> DBLP dump homepage fields -> ORCID researcher URLs -> the school profile link;
# the live ORCID record and the other candidates are asked only while no earlier source has proved a website.
SOURCE_ORDER = ('prior_labpage_pass', 'earlier_homepage_find', 'pi_evidence_url', 'dblp_person_url', 'orcid_researcher_url', 'school_profile_link')


def website_candidate(url, domain):
    """Use the register's same eligibility rule before requesting a candidate."""
    if urlsplit(url or '').scheme not in ('http', 'https') or social(url) or is_profile(url, domain):
        return False
    import lab_websites as W
    return not W.selection_gaps(url)


def discover_lab(kit, school, p, ctx, full=True, history=False, first_stop=True):
    """Every place checked for one PI lab, the chosen pages and their captures (see the module docstring).
    history: the Wayback history of the people and alumni pages (CDX lookup + 3 spread captures per page) is requested here only when True (the pre-V4a behaviour);
    by default it is the students track's own step (`cmd_history`). first_stop: stop at the first source that proves the PI's website (SOURCE_ORDER)."""
    cfg = SCHOOLS[school]
    dom = cfg['domain']
    checks, cands = [], collections.OrderedDict()
    field_urls = set()   # the department profile's own labelled Website field: the department's statement of the PI's website
    names_ = list(dict.fromkeys([p['pi']] + list(p.get('names') or [])))
    fam = fold(family(p['pi']))
    fam_toks = [fold(t) for t in re.split(r'[\s-]+', family(p['pi'])) if len(t) > 2]

    def add(source, url, res, **kw):
        checks.append(dict(source=source, url=url, at=now(), result=res, **{k: v for k, v in kw.items() if v}))

    def cand(url, source):
        url = unwayback(unwrap(url))
        if url and website_candidate(url, dom) and not re.search(r'\.(jpg|png)$', url, re.I):
            cands.setdefault(url, source)

    orcid_mark, orcid_deferred = 0, False

    def orcid_step():
        # the live ORCID record's researcher URLs (a cached fetch when the record was read before). orcid.org is a never-contact host
        # (R-HOST-01, school_hosts.NEVER_CONTACT): while it is, the step records the check and fetches nothing (2026-11-29)
        if not orcid_fetch_allowed():
            for o in (p.get('orcid') or [])[:2]:
                add('orcid_researcher_urls', f'https://orcid.org/{o}/person.json', 'never_contact_host')
            if not p.get('orcid'):
                add('orcid_researcher_urls', None, 'no_orcid')
            return
        for o in (p.get('orcid') or [])[:2]:
            u = f'https://orcid.org/{o}/person.json'
            r = kit.fetch(u, headers={'Accept': 'application/json'})
            urls = []
            if r.get('status') == 200 and r.get('content'):
                try:
                    urls = sorted(set(re.findall(r'"(https?://[^"\s]+)"', json.dumps(json.loads(r['content']).get('publicGroupedResearcherUrls') or {}))))
                except ValueError:
                    pass
            add('orcid_researcher_urls', u, (result_of(r) if r.get('status') != 200 else ('listed' if urls else 'no_urls')),
                sha256=r.get('sha256'), urls=urls or None)
            for x in urls:
                cand(x, 'orcid_researcher_url')
        if not p.get('orcid'):
            add('orcid_researcher_urls', None, 'no_orcid')

    prior = ctx['prior'].get(p['pi'])
    profiles = []
    if prior:
        for k in ('lab_site', 'people_page'):
            if prior.get(k):
                add('prior_labpage_pass_2026-10-22', prior[k], 'recorded_' + k + ('_is_a_profile' if is_profile(prior[k], dom) else ''))
                if is_profile(prior[k], dom):
                    profiles.append(prior[k])
                cand(prior[k], 'prior_labpage_pass')
        for pg in (ctx['dossier'].get(p['pi']) or {}).get('pages', []):
            add('prior_labpage_pass_2026-10-22', pg.get('capture_url') or pg['url'],
                'ok' if pg.get('status') == 200 else (pg.get('error') or f"http_{pg.get('status')}"), kind=pg.get('kind'),
                sha256=pg.get('sha256'))
    reg0_ = (ctx.get('registered') or {}).get(p['pi'])
    if reg0_ and full:
        add('lab_websites_register', reg0_['url'], 'registered')
        cand(reg0_['url'], 'earlier_homepage_find')
    for u in ctx.get('seeds', {}).get(p['pi'], []):
        add('prior_labpage_pass', u, 'recorded_page')
        cand(u, 'earlier_homepage_find')
    if full:
        # 1. department listing -> school profile
        lst = sorted(p.get('listings') or [], key=lambda l: -(l.get('year') or 0))
        seen_l = set()

        def handle_cards(lu, r, base):
            for href, txt in (named_card_profile_links(kit, r, base, names_)
                              + card_website_links(kit, r, base, names_)
                              + embedded_roster_homepages(r.get('content') or b'', names_)):
                href = unwayback(href)
                if social(href):
                    continue
                add('department_listing_link', href, 'listed', anchor=txt[:80], on=lu)   # an official link: the directory card names the PI and links this page
                if is_profile(href, dom):
                    profiles.append(href)   # read as the school profile: its own personal-page link is followed below
                else:
                    cand(href, 'department_listing_link')
        for l in lst:
            lu = unwayback(l['url']).replace('http://', 'https://')
            key_ = (urlsplit(lu).hostname, urlsplit(lu).path.rstrip('/'))
            if key_ in seen_l or len(seen_l) >= 2:
                continue
            seen_l.add(key_)
            r = retained_listing_source(school, l) or kit.get(lu)
            add('department_listing', lu, result_of(r), capture_url=r.get('capture_url'), sha256=r.get('sha256'),
                retained_source=r.get('retained_source'), source_url=l.get('url'))
            if unit_profile_path(lu, names_):
                profiles.append(lu)   # the census listing page IS the unit's own profile of the PI ('/eezhiyao'): its links are read as a school profile
            if r.get('status') == 200 and r.get('content'):
                base = link_base(r, lu)
                for href, txt in site_links(kit, r, base):
                    if txt and len(txt) < 60 and any(kit.names.match_one(txt, n) for n in names_) and not social(href):
                        target = unwayback(href)
                        if website_candidate(target, dom):
                            add('department_listing_link', target, 'listed', anchor=txt[:80], on=lu,
                                sha256=r.get('sha256'), capture_url=r.get('capture_url'))
                            cand(target, 'department_listing_link')
                        else:
                            profiles.append(target)
                    elif profile_slug_hit(href, names_) and not social(href):
                        # R-LAB-01 (2026-11-05): a directory card whose link text is 'Learn more about <name>' (ECE) matches no name, but its path ends in the PI's name slug
                        profiles.append(unwayback(href))
                handle_cards(lu, r, base)
        for lu in ctx.get('directory_urls') or []:   # the school's other directory pages (CUHK ERG lists IE/EE/SEEM/MAE people the PI's own census listings never name)
            key_ = (urlsplit(lu).hostname, urlsplit(lu).path.rstrip('/'))
            if key_ in seen_l:
                continue
            seen_l.add(key_)
            r = kit.get(lu)
            if r.get('status') == 200 and r.get('content'):
                handle_cards(lu, r, link_base(r, lu))
        prof_ = lab_profile_url(p) or faculty_basis_cms_profile(p, dom)   # reuse an exact native faculty-basis CMS source even without a lab URL
        if prof_:
            profiles.append(prof_)
        for e in [e for q in p.get('periods') or [] for e in q.get('evidence') or []] + [p.get('piBasis') or {}]:
            u = unwayback(e.get('url') or '')
            if re.search(dom, urlsplit(u).hostname or '') and re.search(r'/(people|faculty|profiles?|directory)/', u) and \
                    fam and fam.replace(' ', '-') in fold(u):
                profiles.append(u)
            elif re.search(dom, urlsplit(u).hostname or '') and str(e.get('kind') or '').startswith('unit_listing') and unit_profile_path(u, names_):
                profiles.append(u)   # a unit's own short profile address ('/eezhiyao', '/zilim': the unit handle carries a name token of the PI) that the census recorded as the PI's listing page
        for prof in list(dict.fromkeys(profiles))[:3]:
            r = next((saved for l in lst + [p.get('piBasis') or {}] if unwayback(l.get('url') or '').replace('http://', 'https://') == prof.replace('http://', 'https://')
                      if (saved := retained_listing_source(school, l))), None) or kit.get(prof)
            add('school_profile', prof, result_of(r), capture_url=r.get('capture_url'), sha256=r.get('sha256'),
                retained_source=r.get('retained_source'))
            if r.get('status') == 200 and r.get('content'):
                ph = urlsplit(prof).hostname
                roster = bool(re.search(r'/(?:people|members)/(?:alumni|former)(?:[-/]|$)', urlsplit(prof).path, re.I))
                for href, txt in profile_outgoing_links(kit, r, link_base(r, prof), names_):
                    hh = urlsplit(href).hostname or ''
                    if social(href) or not href.startswith('http'):
                        continue
                    pth = [x for x in urlsplit(href).path.split('/') if x]
                    named = any(t in fold(href) for t in fam_toks) and len(pth) <= 1  # a site named for the PI, not a deep page
                    # a personal-page link on the profile's own host ('Personal web pages with links' -> /people/samson.abramsky/home.html, Oxford CS) when its path carries the PI's name
                    own_host_personal = own_host_personal_link(href, txt, ph, fam_toks) or same_account_personal_link(href, txt, prof)
                    own_host_group = hh == ph and WEBWORD.search(txt or '') and bool(re.fullmatch(r'/(?:[a-z]{2}/)?research/groups/[^/]+/?', urlsplit(href).path))
                    if (WEBWORD.search(txt or '') and hh != ph) or (named and hh != ph) or own_host_personal or own_host_group or \
                            (re.match(r'^\s*https?://', txt or '') and hh != ph):
                        add('school_profile_link', href, 'listed', anchor=(txt or '')[:80], on=prof)
                        cand(href, 'school_profile_link')
                for href, txt in ([] if roster else profile_website_links(r['content'], link_base(r, prof))):   # the profile's own 'Website:' field (cs.umd.edu), also on the profile's host
                    if social(href) or href.rstrip('/') == prof.rstrip('/'):
                        continue
                    if any(c.get('source') == 'school_profile_link' and c.get('url') == href for c in checks):
                        field_urls.add(unwayback(unwrap(href)))   # the generic anchor rule already listed it, but the profile's Website field names it too
                        for c in checks:
                            if c.get('source') == 'school_profile_link' and c.get('url') == href:
                                c['field'] = True
                        continue
                    add('school_profile_link', href, 'listed', anchor=(txt or 'Website')[:80], on=prof, field=True)
                    cand(href, 'school_profile_link')
                    field_urls.add(unwayback(unwrap(href)))
        # 2. DBLP person homepage URLs (the local dump extract; dblp.org itself is never fetched)
        persons = ctx['dblp_persons']
        for pid in p.get('dblp') or []:
            rec = persons.get(pid)
            if rec is None:
                add('dblp_person_url', pid, 'person_not_in_dump_extract')
                continue
            urls = [u for u in rec.get('urls') or [] if not social(u)]
            add('dblp_person_url', pid, 'listed' if urls else 'no_homepage_url', urls=urls or None)
            for u in urls:
                cand(u, 'dblp_person_url')
        if not p.get('dblp'):
            add('dblp_person_url', None, 'no_dblp_person')
        # 3. ORCID researcher URLs: the public record's person.json on orcid.org (pub.orcid.org's robots.txt disallows all)
        orcid_mark = len(cands)
        orcid_deferred = bool(first_stop and (p.get('orcid') or []))
        if not orcid_deferred:
            orcid_step()
        add('openalex_author', (p.get('reviewedOpenAlex') or [None])[0], 'no_homepage_field_in_schema')
        # 4. earlier homepage finds and the PI's own evidence URLs that are homepages
        for u in ctx['homepage_finds'].get(p['pi'], []):
            add('earlier_homepage_find', u, 'listed')
            cand(u, 'earlier_homepage_find')
        prof_ = lab_profile_url(p)   # the census profile of a PI the current listing no longer shows (a departed PI's '/people/First.Last')
        if prof_:
            profiles.append(prof_)
        for e in [e for q in p.get('periods') or [] for e in q.get('evidence') or []] + [p.get('piBasis') or {}]:
            u = unwayback(e.get('url') or '')
            if u and not NOT_HOME.search(u) and not social(u) and (any(t in fold(u) for t in fam_toks) or re.search(r'lab\.', u)):
                add('pi_evidence_url', u, 'listed')
                cand(u, 'pi_evidence_url')
    # 5. evaluate the candidates (a lab the 2026-10-22 pass recorded keeps its reviewed pages: only other candidates are
    #    evaluated, to catch a missed lab site; its links and Wayback history are scanned by scan_prior)
    recorded = bool(prior and prior.get('lab_site') and not is_profile(prior['lab_site'], dom))
    sites = []
    reg_url = ((ctx.get('registered') or {}).get(p['pi']) or {}).get('url')   # the reviewed register's own website outranks every other candidate (Berkeley Mehr: iconlab.negarmehr.com/people/ over the bare negarmehr.com homepage)
    if reg_url:   # a registered blog/news section is not the site: the profile-linked root of the same host replaces it (UMD Patro: combine-lab.github.io/blog -> combine-lab.github.io)
        rp = urlsplit(reg_url)
        if (rp.path.strip('/').split('/') or [''])[0].lower() in ('blog', 'news', 'posts', 'post', 'articles'):
            for cu, csrc in cands.items():
                cp = urlsplit(cu)
                if csrc == 'school_profile_link' and cp.hostname == rp.hostname and not cp.path.strip('/') and not social(cu):
                    reg_url = cu
                    break

    def eval_one(u, src):
        """Evaluate one candidate site; True when it was kept AND proves the PI's website beyond what any later source could change."""
        if recorded and src == 'prior_labpage_pass' and kit.stored(u)[0]:
            return False  # a prior URL without captured bytes still needs checking
        n0 = len(sites)
        orig_u = u   # a meta-refresh homepage is replaced by its target below; the profile's Website field names the original address
        r = kit.get(u)
        rt_ = meta_refresh_target(r, u, dom)
        if rt_ and rt_.rstrip('/') != u.rstrip('/'):   # a one-line redirect homepage (CMU Hoe: www.ece.cmu.edu/~jhoe/ -> users.ece.cmu.edu/~jhoe/doku/doku.php): the target is the site
            r2_ = kit.get(rt_)
            add('meta_refresh_target', rt_, result_of(r2_), on=u, sha256=r2_.get('sha256'))
            if r2_.get('status') == 200 and r2_.get('content'):
                if any(x_['url'] == rt_ for x_ in sites):
                    return False
                u, r = rt_, r2_
        res = result_of(r)
        fin_ = unwayback(r.get('final_url') or u)
        if fin_.rstrip('/') != u.rstrip('/') and is_profile(fin_, dom) and r.get('status') == 200:
            # the address redirects to the department's generic faculty profile (CUHK ie.cuhk.edu.hk/soung -> /faculty/LIEW-Soung-Chang/): a profile, not the PI's site
            add('candidate_site', u, 'redirects_to_school_profile', via=src, final_url=fin_, sha256=r.get('sha256'))
            return False
        txt = ''
        if r.get('status') == 200 and r.get('content'):
            try:
                txt = kit.lpcap.page_text(r['content'], r.get('content_type'))
            except Exception:  # noqa: BLE001
                txt = ''
        names_pi = word_in(fam, fold(txt))
        if txt and not names_pi:   # a Han-keyed PI's Latin-only page: the shared name signal (registry Latin names + pinyin family AND given), never identity (owner: pypinyin allowed as a signal)
            try:
                import pi_name_signal as N_
                names_pi = bool(N_.page_names_pi(txt, p['pi'], p.get('names')))
            except Exception:  # noqa: BLE001
                pass
        if txt and PLACEHOLDER_RX.search(txt) and len(txt) < 400:
            # an 'under construction' / frames-browser / Netscape stub is not a website (CUHK Wah benjaminwah.github.io, Wang mewangcl.github.io)
            add('candidate_site', u, 'placeholder_page', via=src, capture_url=r.get('capture_url'), sha256=r.get('sha256'))
            return False
        host = urlsplit(unwayback(r.get('final_url') or u)).hostname or ''
        strong = src in ('school_profile_link', 'department_listing_link', 'dblp_person_url', 'orcid_researcher_url', 'earlier_homepage_find')
        add('candidate_site', u, res if (not txt or names_pi) else ('does_not_name_pi' + ('_kept_strong_source' if strong else '')),
            via=src, capture_url=r.get('capture_url'), sha256=r.get('sha256'),
            final_url=r.get('final_url') if r.get('final_url') and r.get('final_url') != u else None)
        # a frameset or script-built homepage: kept when the school's own profile links it, or DBLP / ORCID name it on the school's domain
        generic = bool(GENERIC_PAGE_RX.search(urlsplit(u).path or '')) or (host.split('.')[0] in ('www', 'grad', 'admissions', 'apply') and not re.match(r'^/~[^/]+', urlsplit(u).path or ''))   # a '/~account' page on www.* is personal (CUHK ~leojia)
        from_field = bool({unwayback(unwrap(u)), unwayback(unwrap(orig_u))} & field_urls) and r.get('status') == 200   # a frameset or script-built page has no text: the profile's Website field still keeps it
        if (txt or from_field) and (names_pi or from_field or (not generic and (src in ('school_profile_link', 'department_listing_link') or (strong and re.search(dom, host))))):
            title = ''
            m = re.search(rb'<title[^>]*>(.*?)</title>', r['content'][:20000], re.I | re.S)
            if m:
                title = kit.lpcap.collapse(kit.lpcap.decode(m.group(1)))
            other_edu = bool(re.search(r'\.edu$|\.ac\.[a-z]{2}$|university|\.edu\.[a-z]{2}$', host)) and not re.search(dom, host)
            if not re.search(dom, host) and excluded_campus_only(school, txt[:600]):   # the page header carries the byline; later news items may mention the school
                other_edu = True
            sites.append(dict(url=u, row=r, title=title, school_host=bool(re.search(dom, host)), other_school=other_edu, via=src,
                              text=txt, names_pi=names_pi, from_field=from_field))
        return len(sites) > n0 and proves(sites[-1])

    def proves(sd):
        """A site that no later candidate can outrank: the register's own website, or (no register entry) a lab site on the school's host that names the PI.
        A publications page is never final (its host's root may outrank it), and a lab the earlier pass recorded keeps evaluating (other_candidates)."""
        if recorded:
            return False
        if sd.get('from_field'):
            return True   # the profile's own Website field outranks the register's earlier find and every later source
        if reg_url:
            return registered_site(sd['url'], reg_url)
        return bool(sd['school_host'] and not sd['other_school'] and sd['names_pi'] and is_lab_site(sd['title'], sd['url'])
                    and not re.search(r'/(publications?|papers|pubs)(\.html?|/)?$', urlsplit(sd['url']).path, re.I))

    items = sorted(cands.items(), key=lambda kv: unwayback(unwrap(kv[0])) not in field_urls)[:8]   # the profile's Website field is evaluated first (stable otherwise)
    done_urls, stopped = set(), None
    for u, src in (sorted(items, key=lambda x: (unwayback(unwrap(x[0])) not in field_urls, SOURCE_ORDER.index(x[1]) if x[1] in SOURCE_ORDER else len(SOURCE_ORDER))) if first_stop else items):
        done_urls.add(u)
        if eval_one(u, src) and first_stop:
            stopped = sites[-1]
            break
    if first_stop and not stopped and orcid_deferred:   # no earlier source proved a website: now the live ORCID record
        before = set(cands)
        orcid_step()
        new_ = [(u, c) for u, c in cands.items() if u not in before]
        order = [(u, c) for u, c in cands.items() if u in before]
        order = order[:orcid_mark] + new_ + order[orcid_mark:]   # ORCID URLs keep their pre-V4a position, so the first 8 are the same candidates
        for u, src in sorted(order[:8], key=lambda x: SOURCE_ORDER.index(x[1]) if x[1] in SOURCE_ORDER else len(SOURCE_ORDER)):
            if u in done_urls:
                continue
            done_urls.add(u)
            if eval_one(u, src):
                stopped = sites[-1]
                break
    if stopped:
        skipped = [c for u, c in list(cands.items())[:8] if u not in done_urls] + (['orcid_researcher_url'] if orcid_deferred else [])
        add('later_sources_skipped', stopped['url'], 'site_proven_by_' + stopped['via'], skipped=sorted(set(skipped)) or None)
    fam_t = fold(family(p['pi']))
    named = any(fam_t and fam_t in fold(x['title']) for x in sites)

    def other_group(x):  # 'Coley Research Group' on Ashia Wilson's profile: another PI's group, when a candidate names her
        m = re.search(r"\b([A-Z][\w'’-]+)(?:'s)? (?:research group|lab|laboratory|group)\b", x['title'] or '', re.I)
        return bool(named and m and fam_t not in fold(x['title']) and fold(m.group(1)) not in ('the', 'research', 'our', 'mit', 'ai', 'ml'))
    sites = [x for x in sites if not other_group(x)] or sites
    rank = lambda s: (not s.get('from_field'), not registered_site(s['url'], reg_url), not s['school_host'], s['other_school'], not is_lab_site(s['title'], s['url']), not s['names_pi'],
                      len([x for x in urlsplit(s['url']).path.split('/') if x]), s['via'] != 'prior_labpage_pass')
    sites.sort(key=rank)
    chosen = dict(lab_site=None, people_page=None, alumni_page=None, pubs_page=None, kind=None, title=None)
    pages = []
    if recorded:
        chosen['other_candidates'] = [dict(url=s_['url'], via=s_['via'], title=s_['title']) for s_ in sites] or None
        sites = []
    pubs_site = None
    if sites and re.search(r'/(publications?|papers|pubs)(\.html?|/)?$', urlsplit(sites[0]['url']).path, re.I):
        root = [x for x in sites[1:] if urlsplit(x['url']).hostname == urlsplit(sites[0]['url']).hostname]
        if not root and not recorded:   # no root candidate (Stanford Arbabian: only arbabianlab.stanford.edu/publications was linked): the host's own root page, when it names the PI, is the site
            u0_ = urlsplit(sites[0]['url'])
            ru_ = f'{u0_.scheme}://{u0_.hostname}/'
            rr_ = kit.get(ru_)
            rtxt_ = ''
            if rr_.get('status') == 200 and rr_.get('content'):
                try:
                    rtxt_ = kit.lpcap.page_text(rr_['content'], rr_.get('content_type'))
                except Exception:  # noqa: BLE001
                    rtxt_ = ''
            rnames_ = word_in(fam, fold(rtxt_))
            add('site_root_of_pubs_page', ru_, result_of(rr_) if rnames_ else 'does_not_name_pi', on=sites[0]['url'], sha256=rr_.get('sha256'))
            if rnames_:
                rm_ = re.search(rb'<title[^>]*>(.*?)</title>', rr_['content'][:20000], re.I | re.S)
                root = [dict(url=ru_, row=rr_, title=(kit.lpcap.collapse(kit.lpcap.decode(rm_.group(1))) if rm_ else ''), school_host=sites[0]['school_host'],
                             other_school=sites[0]['other_school'], via='site_root_of_pubs_page', text=rtxt_, names_pi=True)]
        if root:  # the publications page was found first: the site is its host's homepage
            pubs_site = sites[0]['url']
            sites = root + [x for x in sites if x not in root]
    if sites:
        s = sites[0]
        chosen.update(lab_site=s['url'], title=s['title'], kind=('lab_site' if is_lab_site(s['title'], s['url']) else 'pi_homepage'),
                      other_school=s['other_school'] or None, capture_url=s['row'].get('capture_url'), sha256=s['row'].get('sha256'),
                      quote=pi_quote(s['text'], names_))
        b_ = link_base(s['row'], s['url'])
        lk = classify_links(site_links(kit, s['row'], b_), b_, dom)
        for k in ('people', 'alumni', 'pubs'):
            # a '#content' skip-link variant is no page of its own, and a members / people / students path outranks a bare '/group/' (HKUST Shen: /current-members/ is the roster)
            for u in sorted(dict.fromkeys(x_.split('#')[0] if x_.endswith('#content') else x_ for x_ in lk.get(k, [])),
                            key=lambda x: (x.lower().endswith('.pdf'), k == 'people' and not re.search(r'/(?:current-)?(?:members?|people|students?|team)(?:[/.]|$)', urlsplit(x).path, re.I)))[:2]:
                r = kit.get(u)
                add(f'{k}_link', u, result_of(r), on=s['url'], capture_url=r.get('capture_url'), sha256=r.get('sha256'))
                if r.get('status') == 200 and r.get('content') and not chosen[f'{k}_page' if k != 'people' else 'people_page']:
                    chosen['people_page' if k == 'people' else f'{k}_page'] = u
                    pages.append((k, u))
        if pubs_site and not chosen['pubs_page']:
            chosen['pubs_page'] = pubs_site
            pages.append(('pubs', pubs_site))
        apply_registered_people_page(kit, ctx, p['pi'], s['url'], chosen, pages, add)
        if not chosen['people_page'] and has_student_section(kit, s['row']):
            chosen['people_page'] = s['url']
            pages.append(('people', s['url']))
        if chosen['people_page'] and kind_lab(chosen, kit):
            chosen['kind'] = 'lab_site'
        if chosen['people_page'] and PLATFORM_LIST_RX.search(chosen['people_page']):
            chosen['people_details'] = fetch_platform_details(kit, chosen['people_page'], add)
        if chosen.get('alumni_page') and chosen.get('people_page') and chosen['alumni_page'].split('#')[0].rstrip('/') == chosen['people_page'].split('#')[0].rstrip('/'):
            # a table-of-contents anchor ('#graduated_students') on the people page itself is no alumni page, and marking the whole page alumni made its current students alumni (CMU Hoe)
            pages = [x_ for x_ in pages if not (x_[0] == 'alumni' and x_[1] == chosen['alumni_page'])]
            chosen['alumni_page'] = None
        if not chosen.get('alumni_page') and chosen.get('people_page'):
            # The alumni list may be linked from the PEOPLE page even when that page is also the selected site URL
            # (Stanford Arbabian: /people -> /previous-students-researchers).
            pr_ = kit.get(chosen['people_page'])
            if pr_.get('status') == 200 and pr_.get('content'):
                pb_ = link_base(pr_, chosen['people_page'])
                for u in [x_ for x_ in classify_links(site_links(kit, pr_, pb_), pb_, dom).get('alumni', []) if x_.split('#')[0].rstrip('/') != chosen['people_page'].split('#')[0].rstrip('/')][:2]:
                    r = kit.get(u)
                    add('alumni_link', u, result_of(r), on=chosen['people_page'], capture_url=r.get('capture_url'), sha256=r.get('sha256'))
                    if r.get('status') == 200 and r.get('content'):
                        chosen['alumni_page'] = u
                        pages.append(('alumni', u))
                        break
        if chosen.get('alumni_page'):
            chosen['alumni_details'] = fetch_alumni_subpages(kit, chosen['alumni_page'], add)
    # 6. Wayback history of the people and alumni pages (2016-2026, from the PI's first year at the school). Since V4a (owner 2026-11-17) the students track asks for it
    #    (`labpage_audit.py history`), lazily and only for a PI with a people page; discovery keeps the page list so that step needs no second discovery.
    hist_pages = [(k, u) for k, u in pages if k in ('people', 'alumni')]
    wb = history_captures(kit, p, hist_pages, add) if history else {}
    return dict(pi=p['pi'], checked_at=now(), checks=checks, chosen=chosen, sites=[dict(url=s['url'], via=s['via'], title=s['title'],
                school_host=s['school_host'], other_school=s['other_school']) for s in sites], wayback=wb, history_pages=hist_pages,
                robots={h: ok for h, ok in kit.robots_log.items() if not ok})


def meta_refresh_target(r, base, domain_rx):
    """The absolute URL a page's <meta http-equiv=refresh content="0; URL=..."> sends to, when the page is only that redirect (under 600 bytes of text) and the
    target host is on the school's domain; else None."""
    if r.get('status') != 200 or not r.get('content') or len(r['content']) > 4000:
        return None
    raw = r['content'].decode('utf-8', 'ignore') if isinstance(r['content'], bytes) else str(r['content'])
    m = re.search(r'<meta[^>]+http-equiv=["\']?refresh["\']?[^>]+content=["\']?\s*\d+\s*;\s*url=\s*([^"\'>\s]+)', raw, re.I)
    js = False
    if not m and len(raw) < 1500:   # a stub that only runs `document.location = '...'` (CUHK www.cse.cuhk.edu.hk/~leojia -> jiaya.me)
        m = re.search(r'<script[^>]*>\s*(?:document|window)\.location(?:\.href)?\s*=\s*[\'"]([^\'"]+)[\'"]\s*;?\s*</script>', raw, re.I)
        js = bool(m)
    if not m:
        return None
    from urllib.parse import urljoin
    t = urljoin(base, m.group(1).strip())
    h = urlsplit(t).hostname or ''
    if js and t.startswith('http') and re.search(domain_rx, urlsplit(base).hostname or ''):
        return t   # the school's own stub forwards to the PI's current site, wherever it is
    return t if t.startswith('http') and re.search(domain_rx, h) else None


def kind_lab(chosen, kit):
    return bool(chosen.get('people_page') and chosen['people_page'].rstrip('/') != (chosen.get('lab_site') or '').rstrip('/')
                and re.search(r'/(people|members|team|group|lab-members|our-team)\b', urlsplit(chosen['people_page']).path, re.I))


def scan_prior(kit, school, p, ctx, history=False):
    """Labs the 2026-10-22 pass recorded: alumni and publications links on the stored lab and people pages that the pass
    never captured; capture them (and up to three Wayback captures of each alumni page)."""
    ev = ctx['prior'].get(p['pi']) or {}
    plan = ctx['plan'].get(p['pi']) or {}
    used = set()
    for k in ('people', 'wb', 'auto', 'alumni_pages', 'other_pages'):
        for u in plan.get(k) or []:
            used.add(unwayback(u).rstrip('/'))
    for x in plan.get('pubs') or []:
        if isinstance(x, dict) and x.get('pubs_page'):
            used.add(x['pubs_page'].rstrip('/'))
    for x in ev.get('pubs_pages') or []:
        used.add(x['url'].rstrip('/'))
    checks, found = [], collections.defaultdict(list)
    for src in [ev.get('lab_site'), ev.get('people_page')]:
        if not src:
            continue
        row, _ = kit.stored(src)
        if not row:
            continue
        b_ = link_base(row, src)
        lk = classify_links(site_links(kit, row, b_), b_, SCHOOLS[school]['domain'])
        for k in ('alumni', 'pubs', 'people'):
            for u in lk.get(k, [])[:3]:
                if u.rstrip('/') in used or u in found[k]:
                    continue
                found[k].append(u)
    wb, hist_pages = {}, []
    for k, us in found.items():
        for u in us:
            r = kit.get(u)
            checks.append(dict(source=f'{k}_link_not_used_by_prior_pass', url=u, at=now(), result=result_of(r),
                               sha256=r.get('sha256'), capture_url=r.get('capture_url')))
            if k == 'alumni' and r.get('status') == 200:
                hist_pages.append(('alumni', u))
                if history:   # pre-V4a behaviour; otherwise the students track's `history` step asks for these
                    wb.update(history_captures(kit, p, [('alumni', u)], lambda source, url, res, **kw: checks.append(dict(source=source, url=url, at=now(), result=res, **kw))))
    return dict(checks=checks, new_pages={k: v for k, v in found.items()}, wayback=wb, history_pages=hist_pages)


# ---------------------------------------------------------------- context
def wired_paper_row(r):
    """A lab-paper row the build took from the accepted lab-page additions (source 'labpage_addition:<rule>:<basis>')."""
    return str(r.get('source') or '').startswith('labpage_addition:')


def without_wired_additions(students, school, wired=None):
    """R13 (Georgia Tech friction 36): the build already holds the accepted additions, so an audit run against it saw every wired student as 'in the build' and regenerated the
    additions without them, which un-wired them at the next build. A student record whose relations ALL come from rows of the currently accepted additions (same PI, same page
    sha256) is dropped from the build the audit compares against; a record with another source (a roster, an adviser list) stays."""
    if wired is None:
        from pihier.common import accepted_additions
        wired = accepted_additions(school, 'students')
    shas = collections.defaultdict(set)
    manual = set()
    for r in wired:
        shas[r['pi']].add(r.get('sha256'))
        if r.get('auto') is False:
            manual.add((r['pi'], r.get('name')))
    out = {}
    for pi, recs in students.items():
        keep = []
        for r in recs:
            src = {x.get('sha256') for rel in r.get('relations') or [] for x in rel.get('sources') or []}
            if any((pi, n) in manual for n in [r.get('name')] + list(r.get('aliases') or [])):
                # JHU 2026-11-25: a reviewed manual row (auto=false) is re-emitted by preserve_manual_members from the
                # accepted file on every regeneration, so hiding it does not protect it; it only let the automatic
                # re-reading of the same person resurface and collide with the reviewed reading (20 JHU conflicts at
                # the first post-acceptance audit). It stays visible, exactly as before acceptance.
                keep.append(r)
                continue
            if src and src <= shas.get(pi, set()):
                continue
            keep.append(r)
        out[pi] = keep
    return out


def orcid_fetch_allowed():
    """False while orcid.org is on the R-HOST-01 never-contact list (school_hosts.NEVER_CONTACT): discover then records the ORCID step as
    'never_contact_host' instead of requesting https://orcid.org/<id>/person.json."""
    from school_hosts import NEVER_CONTACT   # imported here: school_hosts pulls in the network helpers
    return not ({'orcid.org', 'pub.orcid.org'} & set(NEVER_CONTACT))


def load_ctx(school, kit=None, plan=True):
    cfg = SCHOOLS[school]
    ctx = dict(school=school, cfg=cfg)
    ctx['pis'] = read(P.data('pis.json', school))
    # reviewed departures not yet in a rebuilt pis.json (R-PAP-03): the audit reads census-overrides.json's faculty_end_moved
    # periods directly, so after_pi_left applies before the coordinator's rebuild lands
    ovs = CO.section(school)
    for p_ in ctx['pis']:
        o_ = ovs.get(p_['pi']) or {}
        pers = [q for q in o_.get('periods') or [] if q.get('end') and any(e.get('kind') == 'faculty_end_moved' for e in q.get('evidence') or [])]
        if pers and not any(q.get('end') for q in p_.get('periods') or []):
            p_['periods'] = [dict(q, asof=q.get('asof') or TODAY) for q in pers]
            p_['periods_from_overrides'] = True
    ctx['students'] = without_wired_additions(read(P.data('students.json', school)), school)
    lp = collections.defaultdict(list)
    for r in read(P.data('lab_papers.jsonl.gz', school)):
        if wired_paper_row(r):
            continue   # R13 for papers: a paper the build holds only through the accepted additions is not 'already a lab paper' for the audit that regenerates them
        lp[r['pi']].append(r)
    ctx['lab_papers'] = lp
    ev = P.data('labpage-evidence.json', school)
    ctx['prior'] = {r['pi']: r for r in read(ev)} if ev.exists() else {}
    for r_ in ctx['prior'].values():   # a relative link ('/people/marina-meila', UW census profile hrefs before 2026-11-23) is no recorded site
        for k_ in ('lab_site', 'people_page', 'alumni_page', 'pubs_page'):
            if r_.get(k_) and urlsplit(r_[k_]).scheme not in ('http', 'https'):
                r_[k_] = None
    inp = P.data('labpage-input.json', school)
    ctx['input'] = {r['pi']: r for r in read(inp)} if inp.exists() else {}
    ctx['dossier'] = {}
    ctx['plan'] = {}
    if cfg['family'] == 'pm':
        d = H / cfg['tools'] / cfg['dossier']  # route-ok: tracked code that stays in hierarchy/
        ctx['dossier'] = read(d) if d.exists() else {}
        if plan and kit is not None:
            import importlib
            ctx['plan'] = importlib.import_module(cfg['plan']).P
    ctx['pubs_rows'], ctx['pubs_rows_pages'] = collections.defaultdict(list), collections.defaultdict(list)
    pr = P.data('labpage-pubs.jsonl.gz', school)
    if pr.exists() and cfg['family'] != 'pm':
        for r in read(pr):
            ctx['pubs_rows'][r['pi']].append(r)
            u = r.get('page_url') or r.get('url')
            if u and u not in ctx['pubs_rows_pages'][r['pi']]:
                ctx['pubs_rows_pages'][r['pi']].append(u)
    ctx['manual'] = {}
    mp = HT / 'labpage-tools-epfl-berkeley' / 'manual_pages.json'
    if cfg['family'] == 'eb' and mp.exists():
        ctx['manual'] = read(mp).get(school) or {}
    ctx['seeds'] = {}
    if cfg['family'] == 'st':  # Stanford's pass kept its pages in decisions.json and wrote no evidence file
        dp = H / cfg['tools'] / 'decisions.json'  # route-ok: tracked code that stays in hierarchy/
        for pi_, d_ in (read(dp) if dp.exists() else {}).items():
            ctx['seeds'][pi_] = [x['url'] for x in d_.get('pages') or [] if x.get('url')]
    hf = P.FT_RAW / f'pi-homepages-{school}.json'
    ctx['homepage_finds'] = read(hf) if hf.exists() else {}
    ctx['registered'] = {}   # the lab-websites register's own reviewed lab site / people page per PI (a registered people_page is honoured by discovery)
    rp_ = P.data('lab-websites.json', school)
    if rp_.exists():
        try:
            for e_ in (read(rp_).get('labs') or []):
                if e_.get('pi') and e_.get('url') and e_.get('coverage') == 'website' and e_.get('official_link_status') == 'recorded':   # an unproven earlier pick never outranks a fresh search (CUHK dahualin.site was NXDOMAIN)
                    ctx['registered'][e_['pi']] = dict(url=e_['url'], people_page=e_.get('people_page'))
        except (ValueError, AttributeError, OSError):
            ctx['registered'] = {}
    ctx['dblp_persons'] = {}
    cnt = collections.Counter()
    for p_ in ctx['pis']:
        for l_ in p_.get('listings') or []:
            u_ = re.sub(r'^http://', 'https://', unwayback(l_.get('url') or ''))
            if u_.startswith('http'):
                cnt[u_] += 1
    ctx['directory_urls'] = [u_ for u_, _ in cnt.most_common(4)]   # the most used listing pages of the whole school: every PI's card is looked for there too
    return ctx


def load_dblp(ctx):
    if not ctx['dblp_persons']:
        want = {pid for p in ctx['pis'] for pid in p.get('dblp') or []}
        d = read(P.data('dblp-dump-persons.json.gz'))['persons']
        own = P.data('dblp-dump-persons-school.json.gz', ctx['school'])   # an onboarding school's own persons (UChicago friction 43/44)
        if own.exists():
            d = {**d, **read(own)['persons']}
        ctx['dblp_persons'] = {k: v for k, v in d.items() if k in want}
    return ctx['dblp_persons']


def discovery_path(school):
    return P.data('labpage-audit-discovery.jsonl', school)


def history_path(school):
    return P.data('labpage-audit-history.jsonl', school)


def read_jsonl_records(files):
    """{pi: record}, the latest line per PI over the files in order; an unparsable line (a record cut off by a kill) is skipped."""
    out = {}
    for f in files:
        with open(f, encoding='utf-8') as fh:
            for line in fh:
                if line.strip():
                    try:
                        r = json.loads(line)
                        out[r['pi']] = r
                    except (ValueError, KeyError, TypeError):
                        continue
    return out


def read_history(school):
    import discovery_marker
    return read_jsonl_records(discovery_marker.record_files(school, 'labpage-audit-history.jsonl'))


def read_discovery(school, history=True):
    """The discovery record per PI (merged file and shard files; the latest record per PI wins). The Wayback history the students track requested
    (`history`, labpage-audit-history.jsonl) is laid over each record's `wayback` map, so the audit finds the captures wherever they were requested."""
    import discovery_marker
    out = read_jsonl_records(discovery_marker.record_files(school))
    if history:
        for pi, h in read_history(school).items():
            r = out.get(pi)
            if r is None:
                continue
            r['wayback'] = dict(r.get('wayback') or {}, **(h.get('wayback') or {}))
            if r.get('prior_scan') is not None:
                r['prior_scan']['wayback'] = dict(r['prior_scan'].get('wayback') or {}, **(h.get('prior_wayback') or {}))
    return out


PROFILE_WEBSITE_CLASS = re.compile(r'field-(?:profile-)?(?:website|homepage|web-?page)\b|profile-website|faculty-website', re.I)
PROFILE_WEBSITE_LABEL = re.compile(r'^\W*(?:personal\s+|faculty\s+|lab\s+)?(?:web\s*sites?|home\s*pages?)\W*$', re.I)
CLASS_PAGE_ANCHOR = re.compile(r'\b(?:class(?:es)?|course(?:s|work)?|teaching|syllabus|syllabi)\b', re.I)   # 'Class Web Pages' is a link to the department's class list, never a PI's homepage


def profile_website_links(content, base):
    """The links a department profile labels as the person's own website: a field element whose class names the profile website (Drupal
    `views-field-field-profile-website`, cs.umd.edu) or a 'Website:' / 'Homepage:' label followed by its link in the same parent. [(absolute href, anchor)],
    document order. Unlike the generic anchor-word rule this accepts a page on the profile's OWN host (cs.umd.edu/~amol/), because the profile itself says so.
    Course/class anchors ('Class Web Pages') are skipped."""
    from bs4 import BeautifulSoup
    from lab_websites import capture_body_view
    content = capture_body_view(content)
    html = content.decode('utf-8', 'replace') if isinstance(content, (bytes, bytearray)) else (content or '')
    soup = BeautifulSoup(html, 'html.parser')
    out, seen = [], set()

    def take(a):
        href = (a.get('href') or '').strip()
        txt = ' '.join(a.get_text(' ', strip=True).split())
        if not href or href.startswith(('#', 'mailto:', 'javascript:')) or CLASS_PAGE_ANCHOR.search(txt) or CLASS_PAGE_ANCHOR.search(href):
            return
        href = urljoin(base, href)
        if href.startswith('http') and href not in seen:
            seen.add(href); out.append((href, txt))
    for el in soup.find_all(class_=PROFILE_WEBSITE_CLASS):
        for a in el.find_all('a', href=True):
            take(a)
    for lab in soup.find_all(['strong', 'b', 'dt', 'label', 'span', 'th']):
        if PROFILE_WEBSITE_LABEL.match(lab.get_text(' ', strip=True) or '') and not lab.find('a'):
            parent = lab.parent
            if parent and parent.name == 'p' and not parent.find('a') and parent.parent.name == 'div':
                field = parent.parent
                # A single field's direct sibling anchors; never a neighbouring field/card.
                if all(c is parent or c.name in ('a', 'br') for c in field.find_all(recursive=False)):
                    parent = field
            for a in (parent.find_all('a', href=True) if parent else []):
                take(a)
    return out


def same_account_personal_link(href, txt, prof):
    """HKUST CSE style (2026-11-10): the profile /admin/people/faculty/profile/<id> links the personal page /~<id>/ or /faculty/<id>/ of the SAME account id on the same
    host, with the anchor 'Personal Webpage'. The account id need not contain the family name (wilfred, gchan, cktang)."""
    slug = [x for x in urlsplit(prof).path.split('/') if x][-1:] or ['']
    pth = urlsplit(href)
    return (pth.hostname or '') == (urlsplit(prof).hostname or '') and bool(WEBWORD.search(txt or '')) and bool(slug[0]) and \
        bool(re.match(r'^/(?:~' + re.escape(slug[0]) + r'|faculty/' + re.escape(slug[0]) + r')(?:/|$)', pth.path))


def own_host_personal_link(href, txt, ph, fam_toks):
    """A profile link on the profile's own host that is the PI's personal page: its anchor says homepage/web pages and its path carries the PI's family name, and it is not a
    publication list ('Personal web pages with links' -> /people/samson.abramsky/home.html on Oxford CS)."""
    if (urlsplit(href).hostname or '') != ph or not any(t in fold(href) for t in fam_toks) or re.search(r'/publications?/', href):
        return False
    # the anchor text is the address itself and the path is a '~account' page that carries the family name (CUHK Math profile: 'https://www.math.cuhk.edu.hk/~btjin/')
    return bool(WEBWORD.search(txt or '')) or bool(re.match(r'^\s*https?://\S+\s*$', txt or '') and re.search(r'/~[^/]+', urlsplit(href).path))


def lab_profile_url(p):
    """The school profile URL the census recorded for a PI (pis.json lab.url, often a root-relative '/people/Samson.Abramsky'), made absolute against the
    host of the PI's newest department listing. None when the PI has no such URL or no listing to take the host from. Live department listings no longer
    show a PI who left, so discovery found no school profile for 34 Oxford PIs (2026-11-10)."""
    u = ((p.get('lab') or {}).get('url') or '').strip()
    if not u or re.match(r'^https?://web\.archive\.org', u):
        return None
    if u.startswith('/'):
        ls = sorted(p.get('listings') or [], key=lambda l: -(l.get('year') or 0))
        if not ls:
            return None
        base = urlsplit(unwayback(ls[0]['url']))
        u = f'{base.scheme}://{base.netloc}{u}'
    if re.search(r'/(people|faculty|profiles?|directory)/', u):
        return u
    # Some source-reviewed faculty directories link numeric CMS profile pages
    # (Beihang: /info/1131/3256.htm). The census already recorded this exact
    # person URL in lab.url. Read it as a profile only on the same official host
    # as one of that PI's listings; this does not declare it a lab website.
    target = urlsplit(u)
    if (target.scheme in ('http', 'https') and not target.query and not target.fragment
            and re.fullmatch(r'/info/\d+/\d+\.html?', target.path)):
        for listing in p.get('listings') or []:
            origin = urlsplit(unwayback(listing.get('url') or ''))
            if origin.scheme in ('http', 'https') and origin.netloc == target.netloc:
                return u
    return None


def profile_slug_hit(href, names):
    """The last path segment of a directory card's link is the PI's name slug ('/directory/arijit-raychowdhury', '/people/gregory-abowd-0'), a numeric suffix allowed.
    A slug needs at least a given and a family token, so a bare surname never matches."""
    seg = [x for x in urlsplit(href).path.split('/') if x][-1:]
    if not seg:
        return False
    s = seg[0].lower()
    for n in names:
        tk = [x for x in re.sub(r'[^a-z ]', ' ', fold(n)).split() if x]
        # '-' (gatech, Georgia Tech 'gregory-abowd-0') or '.' (Oxford CS '/people/Samson.Abramsky': discovery found no profile for 34 Oxford PIs, 2026-11-10) between the name tokens
        if len(tk) >= 2 and re.fullmatch(re.escape('-'.join(tk)) + r'(-\d+)?', s) or len(tk) >= 2 and re.fullmatch(re.escape('.'.join(tk)) + r'(\.\d+)?', s):
            return True
    return False


def unit_profile_path(url, names):
    """True when `url` is a short path (one or two segments) on the unit's host whose last segment carries a given-name or family-name token of the PI
    ('/eezhiyao' for Zhiyao Xie, '/zilim' for Zili Meng, '/eekhaled'); a listing index ('/people_list', '/people') never qualifies."""
    segs = [x for x in urlsplit(url).path.split('/') if x]
    if not segs or len(segs) > 2 or segs[-1].lower() in ('people', 'people_list', 'faculty', 'directory'):
        return False
    last = fold(segs[-1])
    toks = {t for n in names for t in re.findall(r'[a-z]{3,}', fold(n))}
    return any(t in last for t in toks)


def cmd_discover(school, only=None, redo=False, redo_unrecorded=False, shard=None, of=None, history=False, first_stop=True):
    """Stage 3 lab-page discovery, one record per PI. Per PI and resumable: a PI with a record (merged file or any shard file) is skipped unless --redo, so a
    rerun, a restarted shard and a time-limited job pick up only the open PIs; one PI's exception is recorded as that PI's record and the run goes on.
    shard i of n (V4a): the PIs whose name hashes to i, written to labpage-audit-discovery.shard-<i>of<n>.jsonl (one writer per file; `discover-merge` folds them
    in); the shared cluster-wide Wayback slot (fulltext-push/host_throttle.py) and the per-host stamps (atlas_paths RATE_STAMPS) pace every shard together.
    history=True restores the pre-V4a Wayback history requests inside discovery; first_stop=False the pre-V4a evaluation of every candidate."""
    if SCHOOLS[school].get('read_only'):
        sys.exit(f'{school} is read-only here: audit it from its own lab-page outputs')
    import discovery_marker
    kit = Kit(school)
    ctx = load_ctx(school, kit)
    load_dblp(ctx)
    done = discovery_marker.recorded(school)
    sharded = shard is not None
    target = Path(str(discovery_path(school))[:-len('.jsonl')] + f'.shard-{shard}of{of}.jsonl') if sharded else discovery_path(school)
    out = open(target, 'a', encoding='utf-8')
    t_start, n_done = time.time(), 0
    for p in ctx['pis']:
        if only and p['pi'] not in only:
            continue
        if sharded and discovery_marker.shard_of(p['pi'], of) != shard:
            continue
        rec_ = ctx['prior'].get(p['pi']) or {}
        unrec = not (rec_.get('lab_site') and not is_profile(rec_['lab_site'], SCHOOLS[school]['domain']))
        if p['pi'] in done and not redo and not (redo_unrecorded and unrec):
            continue
        kit.robots_log.clear()
        kit.deferred_archive_urls.clear()
        prior = ctx['prior'].get(p['pi'])
        t0 = time.time()
        try:
            rec = discover_lab(kit, school, p, ctx, full=True, history=history, first_stop=first_stop)
            if prior:
                rec['prior_scan'] = scan_prior(kit, school, p, ctx, history=history)
        except Exception as e:  # noqa: BLE001 (one lab's failure is recorded and the run goes on; --redo retries it)
            rec = dict(pi=p['pi'], checked_at=now(), checks=[dict(source='discovery_error', url=None, at=now(), result=repr(e)[:300])],
                       chosen=dict(lab_site=None), sites=[], wayback={}, error=repr(e)[:300])
        rec['checks'].extend(dict(source='wayback_pending', url=u, at=now(), result='wayback_deferred')
                             for u in sorted(kit.deferred_archive_urls))
        rec['had_prior_record'] = bool(prior)
        rec['seconds'] = round(time.time() - t0, 1)
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        out.flush()
        n_done += 1
        print(json.dumps(dict(pi=p['pi'], chosen=rec['chosen'].get('lab_site'), kind=rec['chosen'].get('kind'),
                              people=rec['chosen'].get('people_page'), pubs=rec['chosen'].get('pubs_page'),
                              checks=len(rec['checks']), seconds=rec['seconds']), ensure_ascii=False), flush=True)
    out.close()
    print(json.dumps(dict(school=school, shard=shard, of=of, pis_done=n_done, seconds=round(time.time() - t_start))), flush=True)
    if not only and not sharded:   # R3d: an explicit completion record; a run cut short (time limit, kill) leaves none and stage_gate keeps the step open
        discovery_marker.write_marker(school, now())


def merge_shards(school, stem='labpage-audit-discovery.jsonl'):
    """Fold the shard files of a sharded run into the merged file (records not yet in it, or newer than its record of that PI), atomically, then drop the folded
    shard files. Idempotent; the completion marker is written when every PI has a record. -> number of records added."""
    import discovery_marker
    files = discovery_marker.record_files(school, stem)
    main = Path(P.data(stem, school))
    shards = [f for f in files if f != main]
    if not shards:
        return 0
    have = read_jsonl_records([main] if main.exists() else [])
    merged = read_jsonl_records(files)
    added = [pi for pi in merged if pi not in have or merged[pi] != have[pi]]
    tmp = main.with_name(main.name + '.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        for pi in list(dict.fromkeys(list(have) + list(merged))):
            f.write(json.dumps(merged.get(pi) or have[pi], ensure_ascii=False) + '\n')
    os.replace(tmp, main)
    for f in shards:
        f.unlink()
    if stem == 'labpage-audit-discovery.jsonl':
        discovery_marker.write_marker(school, now())
    return len(added)


def cmd_history(school, only=None, shard=None, of=None, redo=False):
    """The students track's Wayback history (V4a, owner 2026-11-17): for each PI whose discovery found a real people page (or an alumni page the earlier pass never
    read), one CDX lookup per people/alumni page and up to three spread captures. Written per PI to labpage-audit-history.jsonl (shards like `discover`); the audit
    reads it through read_discovery. A PI with a record is skipped, so a rerun asks only for the open ones; a PI without a people page never costs a request."""
    import discovery_marker
    kit = Kit(school)
    ctx = load_ctx(school, kit)
    disc = read_discovery(school, history=False)
    done = set(read_history(school)) if not redo else set()
    sharded = shard is not None
    target = Path(str(history_path(school))[:-len('.jsonl')] + f'.shard-{shard}of{of}.jsonl') if sharded else history_path(school)
    out = open(target, 'a', encoding='utf-8')
    n = 0
    for p in ctx['pis']:
        d = disc.get(p['pi'])
        if not d or (only and p['pi'] not in only) or p['pi'] in done:
            continue
        if sharded and discovery_marker.shard_of(p['pi'], of) != shard:
            continue
        ps = d.get('prior_scan') or {}
        pages = [tuple(x) for x in d.get('history_pages') or []]
        if not pages and (d.get('chosen') or {}).get('lab_site') and not d.get('history_pages'):
            ch = d['chosen']   # a record written before `history_pages` existed: its chosen people/alumni pages
            pages = [(k, ch[f'{k}_page']) for k in ('people', 'alumni') if ch.get(f'{k}_page')]
        pprior = [tuple(x) for x in ps.get('history_pages') or []]
        if not pages and not pprior:
            continue
        checks = []
        add = lambda source, url, res, **kw: checks.append(dict(source=source, url=url, at=now(), result=res, **{k: v for k, v in kw.items() if v}))   # noqa: E731
        t0 = time.time()
        try:
            rec = dict(pi=p['pi'], at=now(), wayback=history_captures(kit, p, pages, add), prior_wayback=history_captures(kit, p, pprior, add), checks=checks)
        except Exception as e:  # noqa: BLE001 (one PI's failure is that PI's record; the others go on, --redo retries it)
            rec = dict(pi=p['pi'], at=now(), wayback={}, prior_wayback={}, checks=checks, error=repr(e)[:300])
        rec['seconds'] = round(time.time() - t0, 1)
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        out.flush()
        n += 1
        print(json.dumps(dict(pi=p['pi'], pages=len(pages) + len(pprior), seconds=rec['seconds'], error=rec.get('error'))), flush=True)
    out.close()
    print(json.dumps(dict(school=school, shard=shard, of=of, history_records=n)), flush=True)


# ---------------------------------------------------------------- students
ROLE_OK = {'phd', 'postdoc', 'masters', 'undergraduate', 'visiting', 'student', 'member', 'other'}   # `visiting`: R-STU-17, tools/visiting.py


def build_students(ctx, pi):
    """[(display name, [name + aliases], record)] of the lab's students in the build."""
    out = []
    for r in ctx['students'].get(pi) or []:
        out.append((r['name'], [r['name']] + list(r.get('aliases') or []), r))
    return out


def corrections(school):
    p = P.data('student-corrections.json')
    return [x for x in (read(p) if p.exists() else []) if x.get('school') == school]


CREDIT_RX = re.compile(r'©|\bcopyright\b|template design|designed by|design by|powered by|all rights reserved|photo(graph)? (by|credit)', re.I)
COADV_RX = re.compile(r'(?:joint(?:ly)?|co-?advised|co-?supervised|co-?mentored|co-?advisor|together)\s+(?:with|by)\s+(?:(?:Prof\.?|Professor|Dr\.?)\s+)?'
                      r'([A-Z][\w.\'’-]+(?:\s+[A-Z][\w.\'’-]+){1,3})')


_plaus = {}


_ENGLISH = {}


def plausible_under_student_heading(name):
    """2026-11-12 (Stanford Pohl: 'Favour Nerrise'): two or more capitalised tokens whose family name is no English word read as a person under a student heading even when the given name is
    not in the lexicon."""
    if re.fullmatch(r"[\u4e00-\u9fff]{2,4}", name or ''):  # a lone Han personal name (SJTU faculty-platform lists): a common surname first
        return not any(w in name for w in ('研究', '学生', '毕业', '在校', '信息', '成员', '首页', '教授', '导师'))
    if not re.fullmatch(r"[A-Z][a-z]+(?:[- ][A-Z][a-z]+)+", name or ''):
        return False
    if 'w' not in _ENGLISH:
        try:
            _ENGLISH['w'] = {w.strip() for w in open('/usr/share/dict/words', encoding='utf-8', errors='ignore') if w.strip().islower()}
        except OSError:
            _ENGLISH['w'] = None
    return _ENGLISH['w'] is not None and re.split(r'[- ]', name)[-1].lower() not in _ENGLISH['w']


def plausible(kit, name):
    """lpdom.plausible_person (hierarchy/labpage-tools-epfl-berkeley): the given name occurs in bylines or rosters."""
    if 'f' not in _plaus:
        sys.path.append(str(HT / 'labpage-tools-epfl-berkeley'))
        import lpdom
        _plaus['f'] = lpdom.plausible_person
    try:
        return _plaus['f'](name)
    except Exception:  # noqa: BLE001
        return True


INST_RX = re.compile(r"\b(?:University of [A-Z][\w-]+(?: [A-Z][\w-]+)?|[A-Z][\w-]+ University|UC [A-Z][a-z]+(?: [A-Z][a-z]+)?|"
                     r"ETH Z[uü]rich|ETH|EPFL|MIT|Stanford|Berkeley|Carnegie Mellon|CMU|Princeton|UCSD|UCLA|Harvard|Yale|Cornell|"
                     r"Columbia|Caltech|Georgia Tech|Max Planck|INRIA|Oxford|Cambridge|Toronto|TU [A-Z][a-z]+)\b")
_HOST_INST = re.compile(r'(ethz\.ch|\.ac\.[a-z]{2}$|\.edu$|\.edu\.[a-z]{2}$|mpg\.de|inria\.fr|uni-[a-z]+\.de|tum\.de)')


def school_abbreviation_at_marker(school, text):
    """True when the text writes the school's charter abbreviation after an '@' ('Ph.D. Students @NTU&CUHK', 'Postdoc @ZJU') and never the
    charter's excluded name (National Taiwan University for NTU). The charter's affiliation regex leaves the bare abbreviation out because it is
    ambiguous elsewhere; after '@' in a members heading it is the lab's own affiliation marker."""
    import school_config
    aff = school_config.get(school).get('affiliation') or {}
    loose, excl = aff.get('loose'), aff.get('excluded_regex')
    if not loose or (excl and re.search(excl, text, re.I)):
        return False
    return bool(re.search(r'@\s*(?:' + loose + ')', text, re.I))


def page_institution(kit, school, src):
    """Another institution, when a people page belongs to a lab elsewhere: its host is another university's, or the page
    never names this school while its title or first 400 characters name another institution (Onur Mutlu's SAFARI pages
    at ETH, a lab that moved with its PI). Alumni placements and bios name other schools on every lab page, so a page that
    names this school anywhere is never another institution's. None otherwise."""
    try:
        row, views = kit.lpev.cap(school, src)
    except (KeyError, ValueError):
        return None
    host = urlsplit(unwayback(row.get('url') or '')).hostname or ''
    dom = SCHOOLS[school]['domain']
    if _HOST_INST.search(host) and not re.search(dom, host):
        return host
    if re.search(dom, host) and not re.match(r'^(?:www\.)?web\.archive\.org$', host):
        return None   # a page on the school's own domain is the school's page, whatever institutions its student notes name (Yuan Yang's student-en.html lists 'afterwards: Shanghai University of Finance')
    text = views.get('html') or views.get('raw') or ''
    ft = re.search(r'(?:©|&copy;|\bcopyright\b)[^<>\n]{0,40}?\b((?:University of [A-Z][\w-]+(?: [A-Z][\w-]+)?)|(?:[A-Z][\w-]+ University))\b', text[-600:], re.I)
    if ft and not re.search(school_names_rx(school), ft.group(1)) and not re.search(school_names_rx(school), text[-600:]):
        return ft.group(1)   # a page whose own copyright footer names another university is that university's page (CMU round 7: Salakhutdinov's Toronto-era page)
    if re.search(school_names_rx(school), text):
        return None  # the school appears somewhere on the page: alumni placements and bios name other schools too
    if school_abbreviation_at_marker(school, text):
        return None  # a heading 'Ph.D. Students @NTU&CUHK' names the school by its abbreviation (Cheng Yu's NTU page; the charter's full-name regex bars the bare abbreviation)
    m_ = re.search(r'<title[^>]*>(.*?)</title>', kit.lpcap.decode(row['content'][:30000]), re.I | re.S)
    head = ((m_.group(1) if m_ else '') + ' ' + text[:400])
    others = [m.group(0) for m in INST_RX.finditer(head)]
    return others[0] if others else None


def coadvisers(kit, school, src):
    """Names written after 'joint with' / 'co-advised with' on a page: co-advisers, not members."""
    try:
        t = kit.lpev.text(school, src)
    except (KeyError, ValueError):
        return []
    return list(dict.fromkeys(m.group(1) for m in COADV_RX.finditer(t)))


YEAR_ = r'(?:19[89]\d|20[0-2]\d)'


def entry_years_end_the_stay(years, basis, this_year=2026):
    """True when the years an entry states close the stay: a degree or end year with no start ([None, y], y <= this year), or a closed
    range that ended before this year. An open range ([a, None]) and a range ending this year stay current."""
    if basis != 'stated_in_entry' or not years or years[1] is None:
        return False
    return years[0] is None and years[1] <= this_year or years[0] is not None and years[1] < this_year


NON_US_CLASS_SCHOOLS = {'ntu', 'sjtu', 'tsinghua', 'zju', 'nus'}   # 'Class of 2024' cohort lines on these schools' lab pages belong to US-college affiliates (NTU round 4: Will Cong's lab)
ALUMNI_TABLE_ROW = re.compile(r'^\W{0,3}(?:NTU|[A-Z]{2,6})\s+(?:PhD|Ph\.D\.|Postdoc|RAP?)\s+(?:19|20)\d\d\b')   # 'NTU PhD 2026 Senior Researcher @ Apple': an alumni-table row
PLACEMENT_RX = re.compile(r'@|\bnow\b|\bWhere\s+now\b|(?:Ph\.?\s?D\.?|M\.?S\.?)\W{0,3}(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep)[a-z]*\.?\s+2026|\b(?:Senior|Research|Postdoc\w*|Assistant|Associate)\s+(?:Scientist|Researcher|Professor|Engineer|Fellow)\b|\bCo-?Founder\b|\bLecturer\b', re.I)   # 'NTU PhD 2026 Senior Researcher @ Apple': a placement after the year is an alumnus
AWARD_AFTER_YEAR = re.compile(r'(?:19|20)\d\d\s+(?:[\w&.-]+\s+){0,3}(?:scholarship|fellowship|award|prize|medal|honou?r|grant)', re.I)
AWARD_WORDS = re.compile(r'scholarship|fellowship|award|prize|medal|honou?r|grant|\\u5956\\u5b66\\u91d1|\\u5956', re.I)


CURRENT_LIST_HEAD = re.compile(r'\b(?:current|present|active)\b|\u73b0\u5728|\u5728\u8bfb|\u5728\u6821', re.I)
def m_has_range(d):
    return bool(re.search(r'(?:19|20)\d\d\s*(?:-|\u2013|\u2014|to|\u219d)\s*(?:19|20|\d\d)', d[:60]))


OPEN_MONTH_RX = re.compile(r'(?<![\d./])((?:19|20)\d\d)\s*[./]\s*(?:0?[1-9]|1[0-2])(?:\s*[./]\s*(?:0?[1-9]|[12]\d|3[01]))?\s*(?:[-\u2013\u2014~\uff5e]\s*(?:\u81f3\u4eca|present|now|current)?|\u81f3\u4eca|to\s+(?:present|now))(?![\d./])', re.I)


_ENTRY_CTX = {'bare_year_entry': False}   # set per school by pm_candidates: a bare 'Ph.D. 2023' under a people heading is an entry year only at the Chinese-region schools whose current lists are written that way (SJTU/Tsinghua/ZJU/HKUST/NTU); elsewhere it is a degree (end) year
CJK_REGION_SCHOOLS = {'sjtu', 'tsinghua', 'zju', 'hkust', 'ntu', 'cuhk', 'pku', 'fudan', 'ustc', 'nus', 'hit', 'seu', 'uestc'}


def past_range_head(head):
    """A heading with a CLOSED year range that ended before this year ('Undergraduate. 2023-2024 FYP advisee'): its entries are a finished cohort, so a bare 'BS 2024' there is a graduation year (ZJU Kai Bu's alumni sub-lists)."""
    m = re.search(r'((?:19|20)\d\d)\s*[-\u2013\u2014]\s*((?:19|20)\d\d)', head or '')
    return bool(m) and int(m.group(2)) < 2026


DEPT_DATE_ENTRY_RX = re.compile(r'^\W{0,3}\(\s*(?=[A-Za-z ,&-]*\b(?:Science|Sciences|Engineering|Mathematics|Physics|Chemistry|Biology|Statistics|Economics|Management|Technology|Informatics|Systems|Studies|Department)\b)[A-Z][A-Za-z &-]{6,70},\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?|Spring|Summer|Fall|Autumn|Winter)\s+((?:19|20)\s?\d\d)\b')   # '(Computer Science and Engineering, Summer 2017; He is currently ...)': a department and the graduation term of an alumnus entry (HKUST Chung)
SEMESTER_START_RX = re.compile(r'\b(?:fall|spring|autumn|winter)\b', re.I)
ALUMNI_HEAD_RX = re.compile(r'\b(?:former|past|previous|alumni|alumnae|alumnus|graduated|graduates|class of|emeriti)\b', re.I)


MERGED_SINCE_RX = re.compile(r'^(\W{0,3}since\s+(?:0?[1-9]|1[0-2])\s*/\s*(?:19|20)\d\d)\s+[A-Z][\w\'-]*\s+[A-Z][\w\'-]*\s+since\s+\d', re.U)


def trim_merged_since_entry(desc):
    """'since 08/2022 Xi YUAN since 08/2022': the next member's unlinked entry was read into this one's text; the entry keeps only its own 'since MM/YYYY'."""
    m = MERGED_SINCE_RX.match(desc or '')
    return m.group(1) if m else desc


def entry_years(desc, head):
    """(years, basis) stated by the entry itself; never a neighbour's dates or a bio's degree dates.
      '(Postdoc, 2010-2014)' -> [2010, 2014]; '(PhD student, MIT ORC, 2022 -)' -> [2022, None] (an open range is a start);
      '(Ph.D. in applied math 2014)' or 'PhD 2021' -> [None, 2014] (a degree year ends the stay); 'MIT Undergraduate Student, 2020'
      -> [2020, 2020]; a section heading that is only a year ('2019') -> that year, basis section_year_heading; else
      (None, 'none'): the build keeps undated students."""
    desc = re.sub(r'\b((?:19|20)\d) (\d)\b', r'\1\2', desc or '')   # 'Sept 202 3 - Dece m ber 2025': a year and a month name split by the page's markup (HKUST Zhou's Yue Liu)
    desc = re.sub(r'\b([A-Z][a-z]{2,5}) ([a-z]) ([a-z]{2,4})\b', r'\1\2\3', desc)
    if held_degree_under_postdoc_heading(desc, head):
        return None, 'none'
    if re.search(r'\bmentoring\b', desc, re.I) and re.search(r'\bPh\.?\s?D\.?\s+(?:19|20)\d\d\b', desc, re.I) \
            and not re.search(r'\b(?:joined|since|started)\b|(?:19|20)\d\d\s*[-–—]\s*(?:19|20)\d\d', desc, re.I):
        return None, 'none'   # A mentee degree date does not date the mentoring relationship.
    em = re.match(r'^\W{0,3}\(\s*[-\u2013\u2014]\s*((?:19|20)\d\d)\b', desc or '')
    if em:
        return [None, int(em.group(1))], 'stated_in_entry'   # '(- 2024; Former Postdoc at Caltech)': an end-only range (Berkeley Song Mei's Leo Zhou)
    fm_ = re.match(r"^\W{0,3}\(\s*[^()]{0,40}?,\s*(?:from|starting(?:\s+in)?|beginning(?:\s+in)?)\s+(?:(?:fall|spring|summer|winter|autumn)\s+)?((?:19|20)\d\d)\b(?!\s*(?:[-\u2013\u2014~]|to\b|until\b))", desc or '', re.I)
    if fm_:
        return [int(fm_.group(1)), None], 'stated_in_entry'   # '(PhD, from 2022)': a stated start, still here, never an end year (CUHK Xunying Liu's students, round 3)
    ds_ = re.match(r"^\W{0,3}(?:ph\.?\s?d\.?|master\S*|m\.?\s?s\.?)\s*[-\u2013\u2014]\s*((?:19|20)\d\d)\s+(?:fall|spring|summer|winter|autumn)\b", desc or '', re.I)
    if ds_ and not (head and (ALUMNI_HEAD_RX.search(head) or past_range_head(head))):
        return [int(ds_.group(1)), None], 'stated_in_entry'   # 'Ph.D. - 2021 fall' in a current list: the semester the stay began (CUHK Qiang Xu's CURE Lab)
    sm = re.match(r"^\W{0,3}\(\s*started\s+(?:(?:fall|spring|summer|winter|autumn)\s+|[FSW]\s*['\u2018\u2019]?\s*)?((?:19|20)\d\d|['\u2018\u2019]\d\d)\s*\)", desc or '', re.I)
    if sm:   # "(started F'2022)" / "(started Fall 2022)": an open start, the student is current (CMU Hoe's Current Students)
        y_ = sm.group(1).lstrip("'\u2018\u2019")
        return [int(y_) if len(y_) == 4 else 2000 + int(y_), None], 'stated_in_entry'
    desc = re.sub(r'((?:spring|summer|fall|autumn|winter|jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]*\.?\s+)(19|20) (\d\d)\b', r'\1\2\3', desc or '', flags=re.I)   # 'Summer 20 14' (a year split by the page's markup): HKUST Chung
    desc = re.split(r'[;,]?\s*following position\b', desc or '', maxsplit=1)[0]   # 'following position: since 2019 Researcher at Facebook' is where the person went, not when they were here (CMU round 9, Carbonneaux)
    tm = re.match(r'^\s{0,3}\|?\s*[^|]{1,100}\|\s*((?:19|20)\d\d)\b', desc or '')
    if tm:  # '| Stanford Univ. Medical Center | 2004' (a 'Past Doctoral Students' table): the year ends the stay (Stanford round 3)
        return [None, int(tm.group(1))], 'stated_in_entry'
    cy = re.match(r'^\W{0,3}((?:19|20)\d\d)\s+(?:direct-entry\s+|regular\s+)?(?:ph\.?\s?d\.?|master(?:\u2019|\')?s?)\b[^.]{0,30}', desc or '', re.I)
    if cy:   # '2024 Direct-entry PhD Student' / '2021 Master's graduate' (name-first card pages): a cohort year is the start of a current student, the end of a graduate (ZJU 李环)
        return ([None, int(cy.group(1))] if re.search(r'\bgraduates?\b', cy.group(0), re.I) else [int(cy.group(1)), None]), 'stated_in_entry'
    mb = re.match(r"^\W{0,3}\(\s*(?:MBAn|MBA|MFin|MSBA|S\.?\s?M\.?|M\.?\s?Eng\.?)\s*['\u2018\u2019](\d\d)\b", desc or '', re.I)
    if mb:   # "(MBAn '22, then PhD student at MIT ORC)": a master's class year is the graduation (end) year (MIT Freund)
        return [None, 2000 + int(mb.group(1))], 'stated_in_entry'
    dd = DEPT_DATE_ENTRY_RX.match(desc or '')
    if dd:
        return [None, int(dd.group(1))], 'stated_in_entry'
    sy_ = re.match(r'(?i)^\W{0,3}\(\s*[^(),]{2,40},\s*(?:post-?doc\w*|ph\.?\s?d\.?|master\S*)(?:(?!started|since|from|joined|begin|enter)[^()]){0,30}?\b((?:19|20)\d\d)\s*\)', desc or '')
    if sy_:   # '(BMI, Postdoctoral Scholar 2021)' in a lab-alumni list: the one year is the departure, not a start-end range (Stanford Shah)
        return [None, int(sy_.group(1))], 'stated_in_entry'
    wy = re.match(r'^\W{0,3}\(\s*((?:19|20)\d\d)\s*,\s*(?:w/\s|with\s|(?:co-?advised|co-?supervised|jointly)\s+with\s)', desc or '', re.I)   # '(2020, with Philip Levis)', '(2023, co-advised with Jose Blanchet)' (Stanford Winstein, Lexing Ying)
    if wy:   # '(2022, w/ Ke Xu)': the year and the co-adviser note; the year is the graduation (end) year of a past-students list, never a start-end range (Tsinghua 李琦)
        return [None, int(wy.group(1))], 'stated_in_entry'
    dy = dissertation_entry_year(desc)
    if dy:
        return [None, dy], 'stated_in_entry'
    dm = re.search(r'\b[Dd]efended\b[^.\[]{0,50}?\b((?:19|20)\d\d)\b', (desc or '')[:220])
    if dm:  # 'Defended on the 6th of January, 2012.' ends the stay (Michigan round 1: Bayraktar's alumni list)
        return [None, int(dm.group(1))], 'stated_in_entry'
    d, nested_ = (desc or '')[:90], False
    if re.match(r'^\W{0,3}\([^()]{0,80}\([^()]{0,20}\)', d) and not re.search(r'\b(?:19|20)\d\d\b', re.match(r'^\W{0,3}\([^()]{0,80}\([^()]{0,20}\)', d).group(0)):
        d, nested_ = (desc or '')[:200], True   # '(MPhil student, HKUST (GZ) RBM, co-supervised with Prof. X, Fall 2022 - Summer 2024)': a nested bracket must not cut the dates off (HKUST Ma)
    mo = re.search(r'\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+((?:19|20)\d\d)\s*[~\uff5e\u2013\u2014-]\s*(?:present|now|current)?(?![\d\w])(?!\s*(?:\d|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec))', d, re.I)
    if mo:   # 'Master Student, September 2022~': a stated open start (Tsinghua round 6, bcspl Members)
        return [int(mo.group(1)), None], 'stated_in_entry'
    dw_ = d[:150] if nested_ else d[:80]
    ss = re.search(r'\b(?:spring|summer|fall|autumn|winter)\s+((?:19|20)\d\d)\b(?!\s*[-\u2013\u2014~])', dw_, re.I)
    if ss and not re.search(r'\bsince\b', dw_, re.I) and len(re.findall(r'(?<!\d)(?:19|20)\d\d(?!\d)', dw_)) == 1:
        if SEMESTER_START_RX.search(dw_) and not re.search(r'\b(?:intern|visit\w*|exchange|summer)\b', dw_, re.I) and not (head and (ALUMNI_HEAD_RX.search(head) or past_range_head(head))):
            return [int(ss.group(1)), None], 'stated_in_entry'   # '(Postdoc, Fall 2022)' under a current list: a semester start, still here (HKUST Jinbin Hu)
        return [int(ss.group(1)), int(ss.group(1))], 'stated_in_entry'   # 'summer 2018' / 'Summer 2018 intern': a stay in that season
    sm_ = re.match(r'^\W{0,3}since\s+(?:0?[1-9]|1[0-2])\s*/\s*((?:19|20)\d\d)\b', desc or '', re.I)
    if sm_:   # 'since 08/2024' (NTU Long Cheng's team page): an open start; a merged entry ('since 08/2022 Xi YUAN since 08/2022') reads only its own first date
        return [int(sm_.group(1)), None], 'stated_in_entry'
    sn = re.search(r'\bsince\s+(?:(?:spring|summer|fall|autumn|winter)\s+)?((?:19|20)\d\d)(?:\s+(?:spring|summer|fall|autumn|winter))?\b', d, re.I)
    if sn:   # 'Since 2022 Fall' / 'Since Fall 2022': an open start (SJTU dmcv roster)
        return [int(sn.group(1)), None], 'stated_in_entry'
    stm = re.search(r'\bstarted\s+(?:in\s+)?((?:19|20)\d\d)\b', (desc or '')[:130], re.I)
    if stm and not re.search(r'\b(?:graduated|defended|finished)\b', d[:90], re.I):
        return [int(stm.group(1)), None], 'stated_in_entry'   # '(PhD, started in 2025)': a stated start, still current (HKUST Qiong Luo's DSA students were read as ended in 2025)
    om = OPEN_MONTH_RX.search(d)
    if om:   # 'PhD, 2024.9-' / '2024.9至今': an open-ended start with a month is a start year, still current (SJTU round, 马超's list)
        return [int(om.group(1)), None], 'stated_in_entry'
    m = re.match(r'^\W{0,3}\(([^()]{0,80})\)', d)
    if m and re.search(r'co-?advis|supervised', m.group(1), re.I):   # '(Co-Advised with Prof. X) (2020-, B.S. CS@ Y)': the dates sit in the next bracket (SJTU round 6)
        m2 = re.match(r'^\W{0,3}\([^()]{0,80}\)\s*\(([^()]{0,80})\)', d)
        m = m2 or m
    cl = re.match(r'^\s*(?:,\s*[A-Z][\w.\'\u2019 -]+){2,}\s*\(((?:19|20)\d\d)\)', (desc or '')[:260])
    if cl and not re.search(r'\b(?:alumni|former|graduated)\b', head or '', re.I):
        return [int(cl.group(1)), None], 'stated_in_entry'   # 'Jiafeng Xu, Peiyu Chen, ... Yunkai Zheng (2020)': a cohort list, its one year is the entry year of each (SJTU round 6)
    ab = re.match(r'^\W{0,3}(?:\([^()]{0,100}\)\s*)+((?:19|20)\d\d)(?![\d./-])', d)
    if ab and not m_has_range(d) and not re.search(r'\b(?:alumni|former|graduated)\b', head or '', re.I):
        return [int(ab.group(1)), None], 'stated_in_entry'   # '(2024 Zhongyuan Scholarship) 2022': the bare year after award brackets is the cohort / entry year (SJTU round 6)
    seg = m.group(1) if m else d[:150] if nested_ else re.split(r'(?<=[a-z0-9)])\.\s|\s(?:received|graduated from|is|was|joined|works?)\s', d, maxsplit=1)[0][:70]
    r = re.search(r'(%s)(?:\s*(?:spring|summer|fall|autumn|winter))?\s*(?:-+(?!>)|–|—|to|until|\u219d|\u21dd)\s*(?:(?:spring|summer|fall|autumn|winter|[A-Z][a-z]{2,8}\.?)\s+)?(%s|\d\d(?!\d)|present|now|current|today)?'
                  % (YEAR_, YEAR_), seg, re.I)
    if r:
        a, b = int(r.group(1)), r.group(2)
        if b and re.fullmatch(r'\d\d', b):  # '(2017-18)', '(2020-22)'
            e_ = a // 100 * 100 + int(b)
            if e_ < a or e_ > a + 12 or int(b) in range(1, 13) and re.match(r'\s*[-\u2013]\s*\d\d[-\u2013:\s]\d', seg[seg.find(str(a)) + 4:] or ''):
                return None, 'none'  # '2020-05-24' is a date, not a stay
            return [a, e_], 'stated_in_entry'
        return [a, int(b) if b and b[:2] in ('19', '20') else None], 'stated_in_entry'
    ys = [int(y) for y in re.findall(r'(?<!\d)(%s)(?!\d)' % YEAR_, seg)]
    if len(ys) == 1 and head and re.search(r'\b(?:alumni|alumnae|alumnus|former|past|graduated|graduates)\b', head, re.I) and re.match(r'^\W{0,3}\(\s*(?:19|20)\d\d\s*\)', d):
        return [None, ys[0]], 'stated_in_entry'   # an alumni entry '(2020)' with no label: the one year is the graduation year, not a start (Tsinghua round 5: 徐明伟's Zhen Tang)
    if len(ys) == 1:
        if AWARD_AFTER_YEAR.search(seg) and not re.search(r"\bph\.?\s?d|\bdegree|\bgraduated|\bm\.?s\.?\b|\bb\.?s\.?\b|\bm\.?eng|\bthesis", seg, re.I):
            return None, 'none'   # '(2025 OPPO Scholarship)' dates an award, not the stay (SJTU round 1); a range above is unaffected
        if re.search(r'(?i)\bjoined\s+(?:in\s+)?(?:%s)\b' % YEAR_, seg) and not re.search(r'\b(?:intern|visit\w*|exchange|summer)\b', seg, re.I):
            return [ys[0], None], 'stated_in_entry'   # 'Joined 2025' (a start cue, whatever the heading: under 'Alumni' the page gives no end year): Tsinghua 刘卓涛's students page
        if head and not re.search(r'\b(?:former|past|previous|alumni|alumnae|alumnus|graduated|graduates|class of|emeriti)\b', head, re.I) and not past_range_head(head) and _ENTRY_CTX['bare_year_entry'] \
                and re.fullmatch(r"\W*(?:ph\.?\s?d\.?|m\.?s\.?|b\.?s\.?)(?:\s*[/&,]\s*(?:ph\.?\s?d\.?|m\.?s\.?|b\.?s\.?))*\W*(?:19|20)\d\d\W*", seg, re.I):
            return ([ys[0], ys[0]] if re.search(r'\bFYP\b|final[- ]year', f'{head} {desc}', re.I) else [ys[0], None]), 'stated_in_entry'   # (an FYP advisee of that year is [Y, Y]) '(Ph.D./M.S. 2023)' in a CURRENT list is the entry year, not an end year (SJTU round 5, 赵杰茹's page); real alumni there use YYYY-YYYY ranges
        if re.search(r"\bph\.?\s?d|\bdegree|\bgraduated|\bclass of|\bm\.?s\.?\b|\bs\.m\.|\bs\.?b\.|\bsc\.?d\b|\bmba\b|\bmph\b|\bmpp\b|\bmpa\b|\bdoctor of philosophy|\bmaster of|\bbachelor of|\bb\.?s\.?\b|\bm\.?eng|\bthesis|\balum|\buntil|\bleft|'\d\d", seg, re.I):
            return [None, ys[0]], 'stated_in_entry'
        if re.match(r'^\W{0,3}(?:[a-z]\W{1,3})?(?:master|bachelor|m\.?phil)s?\s+(?:19|20)\d\d\b', seg, re.I) and not (head and CURRENT_LIST_HEAD.search(head)):
            return [None, ys[0]], 'stated_in_entry'   # 'Xuanyuan Lu o, Master 2022, Research interests: ...' on an alumni list ('Ms 2022' reads [None, 2022]): the degree year ends the stay (Tsinghua Li Jian)
        if SEMESTER_START_RX.search(seg) and not re.search(r'\b(?:intern|visit\w*|exchange|summer)\b', seg, re.I) and not (head and (ALUMNI_HEAD_RX.search(head) or past_range_head(head))):
            return [ys[0], None], 'stated_in_entry'   # '(2025 Fall)' under a current list is the semester the stay began (HKUST Wai Kin Wong)
        if head and not (ALUMNI_HEAD_RX.search(head) or past_range_head(head) or re.search(r'\b(?:former|past|previous|alumni|alumnae|alumnus|graduated|graduates|emeriti)\b', head, re.I)) \
                and re.match(r'^\W{0,3}\(\s*(?:with\s+[^(),]{2,40}\s*,\s*)?(?:%s)\s*\)' % YEAR_, d, re.I) and not re.search(r'\b(?:intern|visit\w*|exchange|summer)\b', seg, re.I):
            return [ys[0], None], 'stated_in_entry'   # 'Jinyao Zhang (2025)' / 'Minghao Tang (with Hewu Li , 2023)' under a current list: the one year is the entry year, not a one-year stay (Tsinghua 李元杰's students list)
        return [ys[0], ys[0]], 'stated_in_entry'
    fy = re.search(r'\b(?:FYP|final[- ]year\s+projects?)\b\D{0,8}((?:19|20)\d\d)', head or '', re.I)
    if fy:
        return [int(fy.group(1)), int(fy.group(1))], 'section_year_heading'   # 'FYP 2019' heading: a final-year-project advisee of that year
    if head and re.fullmatch(r'\W*(%s)\W*' % YEAR_, head.split(' > ')[-1].strip()):
        y = int(re.search(YEAR_, head.split(' > ')[-1]).group(0))
        if CURRENT_LIST_HEAD.search(' > '.join(head.split(' > ')[:-1])) and (y > 2026 or re.search(r'\bexpected\b', desc or '', re.I)):
            return None, 'none'   # 'Current Students > 2027' with 'Expected completion' under each name: the year is the expected COMPLETION of a current student, not a start (MIT Bertsimas)
        return [y, y], 'section_year_heading'
    return None, 'none'


ROLE_NEAR = re.compile(r"^\W{0,3}[(,:–—-]?\s*(?:[\u4e00-\u9fff]+\s*)?(?:[A-Z][\w.&'-]*\s){0,2}?(?:visiting\s|joint\s|former\s|current\s|\d(?:st|nd|rd|th)[- ]year\s)?"
                       r"(ph\.?\s?d|post-?doc|postdoctoral|master|m\.?s\.?\b|m\.?eng|meng|undergrad|b\.?s\.?e?\b|ug\b|urop|superurop|"
                       r"graduate|grad\b|doctoral|student|candidate|research|visiting|lab manager|engineer|scientist|staff|intern)", re.I)


PRIOR_DEGREE_ANY = re.compile(r"(?:\b(?:accelerated\s+\d\+\d\s+)?(?:bachelor|master|undergraduate)['\u2019]?s?(?:\s+and\s+(?:bachelor|master)['\u2019]?s?)?\s+(?:from|at)\b)", re.I)
PRIOR_DEGREE = re.compile(r"^\W{0,3}\(?\s*(?:bachelor|master|undergraduate|b\.?\s?s\.?c?|m\.?\s?s\.?c?|mphil|b\.?eng|m\.?eng)['\u2019]?s?\s*(?:degree\s+)?(?:from|at)\b", re.I)


DISS_ENTRY_RX = re.compile(r'^\W{0,3}\(\s*((?:19[89]|20[0-2])\d)\s*,\s*(?![^)]*(?:post-?doc|visit|ph\.?\s?d))[^)]*(?:University|Univ\.|Stanford|UMass|Linguistics|Computer Science|Philosophy|Psychology|Department|Dept)[^)]*\)', re.I)


def dissertation_entry_year(desc):
    """Stanford round 7: '(2018, Stanford Linguistics; Cleo Condoravdi co-chair)' in a PI's list of advised dissertations is the student's degree
    year and department: a PhD whose stay ended that year, not a postdoc (Potts's list sat under a 'Postdocs' heading). None for any other entry."""
    m = DISS_ENTRY_RX.match(desc or '')
    return int(m.group(1)) if m else None


PRIOR_AT_RX = re.compile(r"\b(?:b\.?\s?s\.?c?|m\.?\s?s\.?c?|b\.?a\.?)\b[^.;()]{0,20}@[^.;()]{0,40}", re.I)   # '(2020-, B.S. CS@ Jilin University)': the degree held on arrival
PRIOR_FROM_RX = re.compile(r"\b(?:b\.?\s?s\.?c?|m\.?\s?s\.?c?|b\.?a\.?|b\.?eng|m\.?eng|m\.?phil|bachelor|master|undergraduate)['\u2019]?s?\s+(?:degree\s+)?from\b[^.;]{0,60}", re.I)


BIO_START_RX = re.compile(r'^\W{0,3}(?:received|obtained|earned|holds?|graduated|completed|got|has|had|is|was|will|joined|came|did|worked)\b', re.I)
NONPHD_HEAD_RX = re.compile(r'\b(?:research\s+associates?|research\s+assistants?|visiting\s+(?:students?|scholars?|researchers?)|interns?|research\s+staff|research\s+fellows?)\b', re.I)


def nearer_nonphd_heading(text, name, head):
    """True when a non-PhD heading ('Research Associates/ Research Assistants / Visiting Students') stands between the PhD heading the extractor assigned and the name on the page text: the
    extractor did not register it as a heading, so the names inherited the preceding PhD list (NTU round 6, Luu Anh Tuan's page; names may be written family-name first)."""
    if not (text and name and head):
        return False
    h = head.split(' > ')[-1]
    hp = text.find(h) if h else -1
    if hp < 0:
        return False
    toks_ = name.split()
    forms = [name, ' '.join(reversed(toks_))] if len(toks_) > 1 else [name]
    pos = [k for k in (text.find(f, hp + len(h)) for f in forms) if k >= 0]
    if not pos:
        return False
    if NONPHD_HEAD_RX.search(text[hp + len(h):min(pos)]):
        return True
    for m in NONPHD_HEAD_RX.finditer(text, hp + len(h)):   # also listed again right after a later non-PhD heading (the list is mixed: no role)
        for f in forms:
            k2 = text.find(f, m.end(), m.end() + 700)
            # an alumni entry that says 'Now: PhD student in our group' is the same person's earlier stage (master's 2023-24, then the current PhD): the PhD heading gives the role
            if k2 >= 0 and not re.match(r'\W{0,3}Now:\s*(?:a\s+)?(?:Ph\.?\s?D\.?|doctoral)\s+(?:student|candidate)', text[k2 + len(f):k2 + len(f) + 40], re.I):
                return True
    return False


ROLE_WORDS_FALLBACK = re.compile(r"\b(master|m\.?\s?s\.?|m\.?eng|mphil)['\u2019]?s?\b(?:\s+students?|\s*[\u00b7\u2022|,:-]\s*(?:y\d|year)|\s+candidates?)|\b(ph\.?\s?d\.?|doctoral)(?:\s+students?|\s+candidates?|\s*[\u00b7\u2022|,:-]\s*(?:y\d|year))|\bundergraduate\s+(?:students?|interns?|researchers?|assistants?)\b|\bmaster\s*[\u00b7\u2022]|\bph\.?\s?d\.?\s*[\u00b7\u2022]", re.I)


HAN_CARD_RX = re.compile(r"([\u4e00-\u9fff][\u4e00-\u9fff\u00b7]{1,3})\s*(\d{2})\u7ea7\s*(\u535a\u58eb\u7814\u7a76\u751f|\u7855\u58eb\u7814\u7a76\u751f|\u672c\u79d1\u751f|\u535a\u58eb\u540e|\u535a\u58eb\u751f|\u7855\u58eb\u751f|\u7814\u7a76\u751f)")
HAN_HEAD_RX = re.compile(r"(?<![\u4e00-\u9fff\u7ea7])(\u535a\u58eb\u540e|\u535a\u58eb\u751f|\u7855\u58eb\u751f|\u672c\u79d1\u751f|\u7814\u7a76\u52a9\u7406|\u6bd5\u4e1a\u751f|\u5df2\u6bd5\u4e1a|\u6821\u53cb|\u5f80\u5c4a)(?![\u4e00-\u9fff])")
HAN_ROLE = {'\u535a\u58eb\u7814\u7a76\u751f': 'phd', '\u535a\u58eb\u751f': 'phd', '\u7855\u58eb\u7814\u7a76\u751f': 'masters', '\u7855\u58eb\u751f': 'masters', '\u672c\u79d1\u751f': 'undergraduate', '\u535a\u58eb\u540e': 'postdoc', '\u7814\u7a76\u751f': None}


HAN_ITEM_KEYS = ('name', 'role', 'years', 'head', 'desc', 'quote', 'qkind', 'flags', 'alumni', 'held', 'held_kind', 'url', 'capture_url', 'sha256')   # the keys the toolkit's extract() rows carry


def han_item_dummy():
    return None


def han_card_item(c_, row_, names, held):
    """A Han member card in the shape of an extract() row (every reader of the candidates, audit_students included, needs url, sha256, qkind, held ...)."""
    h_, hk_ = names.match(c_['name'], list(held))
    return dict(name=c_['name'], head=c_['head'], desc=c_['desc'], quote=c_['quote'], qkind='name+role', flags=[], role=c_['role'], years=None,
                alumni=c_['alumni'], held=h_, held_kind=hk_, url=row_['url'], capture_url=row_.get('capture_url'), sha256=row_['sha256'], han_card=c_)


def apply_member_card(x, c, role_of):
    """Set a candidate from its own member-item card: role from the card's tag (else its category), years from its period, desc / head from
    the card, and a quote that is the card's own verbatim text (name, tag, adviser, period) when the page text holds it."""
    tag_desc = ' '.join(t for t in (c['tag'], c['advisor'], c['period']) if t)
    x['desc'], x['head'], x['template'] = tag_desc, c['head'], 'member-item'
    role, basis = entry_role(c['tag'], c['head'], role_of)
    if role:
        x['role'], x['role_basis'] = role, basis
    if c['years']:
        x['years'], x['years_basis'] = c['years'], 'stated_in_entry'
    if 'alumni' in c:
        x['alumni'] = c['alumni']
    for q in ((c['quote'],) if c.get('quote') else ()) + (' '.join((c['name'], tag_desc)), ' '.join((c['name'], c['tag'], c['period'])), ' '.join((c['name'], c['tag']))):
        q = re.sub(r'\s+', ' ', q).strip()
        if q in c['ptxt']:
            x['quote'], x['qkind'] = q, 'name+role'
            break


NAME_FIRST_RX = re.compile(r"([A-Z][a-z'\u2019-]+(?: [A-Z][a-z'\u2019-]+){1,3}) ((?:19|20)\d\d) ((?:(?:Direct-entry|Regular) )?(?:PhD|Master\u2019s|Master's|Master)(?: Student| graduate)?)( Co-supervised)?(?=\s|$)")


CARD_HEAD_PREFIX_RX = re.compile(r'^(?:(?:Master|Masters|Phd|PhD|Doctoral|Undergraduate|Graduate|Alumni|Current|Former|Past|Students?|Members?|Team|Postdocs?|Principal|Investigators?)\s+)+')


def name_first_cards(text):
    """A roster written 'Name YYYY Label [Co-supervised]' (SJTU-style name-first lists, ZJU 李环's sudis-zju.github.io/en/people/): the year and label AFTER a name belong to that name; the same
    string read as a heading would give the previous label to the next name. At least five cells before it counts as a roster. -> [dict(name, tag, advisor, period, years, head, quote, alumni)]."""
    t = re.sub(r'\s+', ' ', text or '')
    ms = list(NAME_FIRST_RX.finditer(t))
    if len(ms) < 5:
        return []
    out = []
    for m in ms:
        grad = bool(re.search(r'graduate$', m.group(3)))
        y = int(m.group(2))
        pre = CARD_HEAD_PREFIX_RX.match(m.group(1))   # 'Master Students Yuxuan Yang 2024 ...': the section header just before the FIRST card of a section is not part of its name (ZJU 李环: that card lost its year)
        nm_, quote_ = m.group(1), m.group(0).strip()
        if pre and len(nm_[pre.end():].split()) >= 2:
            nm_, quote_ = nm_[pre.end():], quote_[pre.end():]
        out.append(dict(name=nm_, tag=m.group(3), advisor=(m.group(4) or '').strip(), period=m.group(2), years=([None, y] if grad else [y, None]), head=('Alumni' if grad else 'Students'),
                        quote=quote_, alumni=grad))
    return out


MEMBER_ITEM_RX = re.compile(r'<li\b[^>]*class="[^"]*\bmember-item\b[^"]*"[^>]*>(.*?)</li>', re.S | re.I)
MEMBER_PERIOD_RX = re.compile(r'^((?:19|20)\d\d)\s*[-\u2013\u2014]\s*(now|present|current|(?:19|20)\d\d)?$', re.I)


def member_item_cards(h):
    """Cards of a page whose roster is <li class="member-item"> blocks (name span, role tag, '(w/ Prof. X)' adviser line, period span) under
    <div class="member-category"> headings (Tsinghua 刘保君's members.html). Read from the DOM so that one card's role / adviser / period text is never
    taken for the next name's heading or quote. -> [dict(name, tag, advisor, period, years, head)] ; years from 'YYYY - now' / 'YYYY - YYYY'."""
    import html as _html

    def clean(x):
        return re.sub(r'\s+', ' ', _html.unescape(re.sub(r'<[^>]+>', ' ', x or ''))).strip()

    def part(body, c):
        m = re.search(r'class="[^"]*\b%s\b[^"]*"[^>]*>(.*?)</(?:span|div)>' % c, body, re.S | re.I)
        return clean(m.group(1)) if m else ''
    cards = []
    cats = [(m.start(), clean(m.group(1))) for m in re.finditer(r'<div\b[^>]*class="[^"]*\bmember-category\b[^"]*"[^>]*>(.*?)</div>', h or '', re.S | re.I)]
    for m in MEMBER_ITEM_RX.finditer(h or ''):
        body = m.group(1)
        name, tag, adv, per = part(body, 'member-name'), part(body, 'member-role-tag'), part(body, 'member-advisor'), part(body, 'member-period')
        if not name:
            continue
        head = next((c for pos, c in reversed(cats) if pos < m.start()), None)
        pm = MEMBER_PERIOD_RX.match(per or '')
        years = None
        if pm:
            end = pm.group(2)
            years = [int(pm.group(1)), None if not end or end.lower() in ('now', 'present', 'current') else int(end)]
        cards.append(dict(name=name, tag=tag, advisor=adv, period=per, years=years, head=head))
    return cards


ROLE_TEXT_HEAD_RX = re.compile(
    r"(?<![\w'])(ph\.?\s?d\.?|doctoral|master(?:'s)?|m\.?s\.?|undergraduate|bachelor)\s+students?\b"
    r"|(\u535a\u58eb\u751f|\u7855\u58eb\u751f|\u672c\u79d1\u751f)"
    r"|(?<![\w'.-])(?P<bare>(?-i:Masters?|M\.S\.|MS|Ph\.?D|Undergraduates?))(?=(?-i:\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2}(?:\s|$)))(?!\s+(?:Thesis|Degree|Program|Student|Students|Research|Project|Candidate))",
    re.I)
ROLE_TEXT_STOP_RX = re.compile(r"\b(?:alumni|alumnae|former|past|graduated|faculty|professors?|staff|postdocs?|post-?doctoral|researchers?|visitors?)\b|\u5df2\u6bd5\u4e1a|\u6bd5\u4e1a\u751f|\u6821\u53cb|\u6559\u5e08|\u6559\u6388", re.I)


def role_from_preceding_heading(pre):
    """The role of the nearest role heading ('Ph.D Student', 'Master Student', \u535a\u58eb\u751f, \u7855\u58eb\u751f) in the page text before a roster name, unless an alumni / faculty / staff heading comes after it (SJTU dmcv roster)."""
    ms = list(ROLE_TEXT_HEAD_RX.finditer(pre or ''))
    if not ms:
        return None
    m = ms[-1]
    if ROLE_TEXT_STOP_RX.search(pre[m.end():]):
        return None
    k = (m.group(1) or m.group(2) or m.group('bare') or '').lower()
    return 'phd' if k.startswith(('ph', 'doctor', '\u535a')) else 'masters' if k.startswith(('master', 'm', '\u7855')) else 'undergraduate'


def han_member_cards(text, school_rx=r'\u4e0a\u6d77\u4ea4\u901a\u5927\u5b66|\u4ea4\u5927|\u6e05\u534e|\u6d59\u6c5f\u5927\u5b66|\u6d59\u5927'):
    """Member cards of a Chinese lab page: 'NAME NN\u7ea7\u535a\u58eb\u7814\u7a76\u751f (\u4e0e\u67d0\u6559\u6388\u8054\u5408\u57f9\u517b) bio ...' under \u535a\u58eb\u751f / \u7855\u58eb\u751f / \u7814\u7a76\u52a9\u7406 / \u5df2\u6bd5\u4e1a headings (SJTU ScaleLab people.html; the same form on Tsinghua / ZJU /
    SJTU pages). -> [dict(name, role, start year 20NN, alumni, head, quote, desc, member)]: the role is the label's (\u535a\u58eb->phd, \u7855\u58eb->masters, \u672c\u79d1->undergraduate, \u535a\u58eb\u540e->postdoc), the year is NN\u7ea7 (20NN), a \u6bd5\u4e1a / \u5df2\u6bd5\u4e1a / \u6821\u53cb heading marks alumni. A card
    that never names the school in its own text (research assistants of other universities, \u8054\u5408\u57f9\u517b with another institute) is member=False: the page must tie it to the school."""
    heads = [(m.start(), m.group(1)) for m in HAN_HEAD_RX.finditer(text or '')]
    cards = list(HAN_CARD_RX.finditer(text or ''))
    out = []
    for k, m in enumerate(cards):
        end = cards[k + 1].start() if k + 1 < len(cards) else m.end() + 240
        body = text[m.end():min(end, m.end() + 240)]
        hs = [h for pos, h in heads if pos < m.start()]
        head = hs[-1] if hs else ''
        alumni = head in ('\u6bd5\u4e1a\u751f', '\u5df2\u6bd5\u4e1a', '\u6821\u53cb', '\u5f80\u5c4a') or '\u5df2\u6bd5\u4e1a' in body[:12]
        ra = head == '\u7814\u7a76\u52a9\u7406'
        role = HAN_ROLE[m.group(3)] or None
        ties = bool(re.search(school_rx, m.group(0) + body))
        joint = '\u8054\u5408\u57f9\u517b' in (m.group(0) + body[:40])
        other_inst = bool(re.search(r'(?:\u9999\u6e2f|\u5317\u4eac|\u590d\u65e6|\u6d59\u6c5f|\u5357\u4eac|\u4e2d\u79d1\u9662|\u5c0f\u9e4f|\u6df1\u5733|\u4e0a\u6d77\u4eba\u5de5\u667a\u80fd\u5b9e\u9a8c\u5ba4)[^\uff0c\u3002]{0,8}(?:\u5927\u5b66|\u5b9e\u9a8c\u5ba4|\u7814\u7a76\u9662)', body[:80]))
        member = ties and not (ra and other_inst) and not (joint and other_inst)
        out.append(dict(name=m.group(1), role=role, year=2000 + int(m.group(2)), alumni=alumni, head=head, member=member,
                        quote=(head + ' ' + m.group(0)).strip(), desc=body[:100].strip(), ra=ra))
    return out


HAN_ROLE_NAME_RX = re.compile(r'(\u535a\u58eb\u7814\u7a76\u751f|\u7855\u58eb\u7814\u7a76\u751f|\u535a\u58eb\u751f|\u7855\u58eb\u751f|\u672c\u79d1\u751f|\u6bd5\u4e1a\u751f)\s+([\u4e00-\u9fff\u00b7]{2,4})(?=\s|$)')
HAN_ROLE_WORDS = {'\u535a\u58eb\u7814\u7a76\u751f', '\u7855\u58eb\u7814\u7a76\u751f', '\u535a\u58eb\u751f', '\u7855\u58eb\u751f', '\u672c\u79d1\u751f', '\u6bd5\u4e1a\u751f', '\u5728\u8bfb\u7814\u7a76\u751f', '\u8fd1\u671f\u4e8b\u4ef6', '\u79d1\u7814\u6210\u679c', '\u8054\u7cfb\u6211\u4eec'}


def han_role_name_cells(text):
    """A team page whose cells read 'ROLE NAME' (role word first, AISL's sjtuaiseclab.github.io/student/): at least eight cells make a roster; the role word is the cell's role,
    the graduate word marks an alumnus (no role). Names that are themselves role / section words are not names."""
    cells = [m for m in HAN_ROLE_NAME_RX.finditer(text or '') if m.group(2) not in HAN_ROLE_WORDS]
    if len(cells) < 8:
        return []
    out = []
    for m in cells:
        grad = m.group(1) == '\u6bd5\u4e1a\u751f'
        out.append(dict(name=m.group(2), role=None if grad else HAN_GLUED_ROLE[m.group(1)], year=None, alumni=grad, head='\u6bd5\u4e1a\u751f' if grad else '\u5728\u8bfb\u7814\u7a76\u751f', member=True, quote=m.group(0), desc='', ra=False))
    return out


SURNAME_GIVEN_RX = re.compile(r"(?<![\w'])([A-Z][\w'\u2019-]+), ([A-Z][\w.'\u2019-]+(?: \([A-Za-z ]{2,20}\))?) ((?:[A-Z][A-Za-z-]+ ?){1,4}?) Email \| Homepage")


def surname_given_cells(text):
    """A student list whose cells read 'Surname, Given <research area> Email | Homepage' (Tomizuka's msc.berkeley.edu/people/students.html): the name is 'Given Surname' and the cell is its own
    quote. At least five cells make a roster (the extractor read only 'Qian,' as the name)."""
    cells = list(SURNAME_GIVEN_RX.finditer(text or ''))
    if len(cells) < 5:
        return []
    out = []
    for m in cells:
        given = re.sub(r'\s*\([^)]*\)', '', m.group(2)).strip()
        out.append(dict(name=f'{given} {m.group(1)}', role=None, year=None, alumni=False, head='Current Students', member=True, quote=m.group(0), desc=m.group(3), ra=False))
    return out


HAN_GLUED_RX = re.compile(r'(?<![\u4e00-\u9fff\u00b7])([\u4e00-\u9fff]{2,4})(\u535a\u58eb\u7814\u7a76\u751f|\u7855\u58eb\u7814\u7a76\u751f|\u535a\u58eb\u540e|\u535a\u58eb\u751f|\u7855\u58eb\u751f|\u672c\u79d1\u751f)(?=\s|$)')
HAN_GLUED_ROLE = {'\u535a\u58eb\u7814\u7a76\u751f': 'phd', '\u535a\u58eb\u751f': 'phd', '\u7855\u58eb\u7814\u7a76\u751f': 'masters', '\u7855\u58eb\u751f': 'masters', '\u672c\u79d1\u751f': 'undergraduate', '\u535a\u58eb\u540e': 'postdoc'}


DEGREE_BRACKET_ENTRY_RX = re.compile(r"^\W{0,3}(?:,\s*[A-Z][\w'\u2019-]+(?: [A-Z][\w'\u2019-]+)?\s*)?\(\(?\s*(?:Ph\.?\s?D|M\.?\s?Phil|M\.?\s?Sc|M\.?\s?S|MEng|M\.?\s?Eng|Master|Doctor)\b", re.I)   # 'Ren Dongni Tony (PhD Computer Science and Engineering), "Thesis title," August 2014 (email)': the degree bracket right after the name makes the quoted title a thesis, not a byline (HKUST Chan)
CARD_NAME_TITLE_RX = re.compile(r"^(?:Prof\.?|Professor|Dr\.?)\s+|,\s*(?:Ph\.?D\.?|M\.?D\.?)\s*$", re.I)
CARD_ROLE_RULES = (('postdoc', r"^post-?\s?doc"), ('phd', r"^ph\.?\s?d\.?\s+(?:candidate|student)|^doctoral"), ('masters', r"^masters?\s+student|^m\.?\s?eng\.?\s+student|^s\.?m\.?\s+student"),
                   ('undergraduate', r"^urop|^undergraduate"), ('other', r"^research (?:affiliate|scientist|associate|assistant)|^visiting"))
CARD_SKIP_RX = re.compile(r"^(?:collaborator|laboratory director|director|administrat|technical associate|emerita|sr\.?\s+research scientist)", re.I)


def _yr(tok):
    t = tok.strip("' ")
    if len(t) == 2:
        return 2000 + int(t) if int(t) < 50 else 1900 + int(t)
    return int(t)


def card_role_years(lines, alumni):
    """(role, years) of an h3-card whose <p> lines read 'Postdoc 2025 / PhD 2025 / SM 2021' (current) or 'PhD 2022' / "Postdoc '12-'13" (alumni): the stay is the line naming the lab role; a bare degree
    year on an alumni card is the end year, a 'SM 2021' line of a current PhD is an earlier degree (no years), an 'NN-NN' range is the stay. role None when no line names one."""
    role, years = None, None
    for ln in lines:
        ln = ln.strip()
        if not ln or CARD_SKIP_RX.match(ln):
            if ln and CARD_SKIP_RX.match(ln):
                return None, None
            continue
        for r_, rx in CARD_ROLE_RULES:
            if re.match(rx, ln, re.I):
                role = role or r_
                m = re.search(r"((?:19|20)\d\d|'\d\d)\s*[-\u2013]\s*((?:19|20)\d\d|'\d\d)", ln)
                if m and years is None:
                    years = [_yr(m.group(1)), _yr(m.group(2))]
                elif years is None:
                    m = re.search(r"((?:19|20)\d\d|'\d\d)\b", ln)
                    if m:
                        years = [None, _yr(m.group(1))] if alumni else [_yr(m.group(1)), None]
                break
        else:
            m = re.match(r"^(?:ph\.?\s?d\.?|doctorate)\s+((?:19|20)\d\d)\b", ln, re.I)
            if m and role is None and alumni:
                role, years = 'phd', [None, int(m.group(1))]
    return role, years


def section_card_cells(html):
    """MIT Hunter's bioinstrumentation.mit.edu/people.html: <section><header><h3>Name</h3><p>role<br>degree year<br>placement</p></header></section> cards under <h2>/<h3> section headings with a
    trailing period ('Alumni', 'Former Members.'). At least eight cards make a roster. -> [dict(name, lines, alumni, role, years, quote)]; cards naming a collaborator, director or staff role are left out."""
    if not html or 'sectionDouble' not in html and '<h3' not in html:
        return []
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    out, alumni = [], False
    for el in soup.find_all(['h1', 'h2', 'section']):
        if el.name in ('h1', 'h2'):
            t = re.sub(r'\s+', ' ', el.get_text(' ')).strip(' .')
            if ALUMNI_RX.search(t) and len(t) < 40:
                alumni = True
            continue
        h3, pp = el.find('h3'), el.find('p')
        if not h3 or not pp or el.find('section'):
            continue
        name = CARD_NAME_TITLE_RX.sub('', re.sub(r'\s+', ' ', h3.get_text(' ')).strip())
        name = CARD_NAME_TITLE_RX.sub('', name)
        if not re.fullmatch(r"[A-Z][\w'.\u2019-]+(?: [A-Z][\w'.\u2019-]+){1,3}", name):
            continue
        lines = [re.sub(r'\s+', ' ', x).strip() for x in pp.get_text('\n').split('\n')]
        lines = [x for x in lines if x]
        role, years = card_role_years(lines, alumni)
        if role is None:
            continue
        out.append(dict(name=name, lines=lines, alumni=alumni, role=role, years=years, quote=' '.join([re.sub(r'\s+', ' ', h3.get_text(' ')).strip()] + lines)))
    return out if len(out) >= 8 else []


NAME_ROLE_CELL_RX = re.compile(r"([A-Z][a-z'\u2019-]+(?: [A-Z][a-z'\u2019-]+){1,2})( \([^)]{2,30}\))? (PhD Students?|Ph\.?D\.? Students?|Master(?:'s)? Students?|MPhil Students?|Postdocs?|Postdoctoral (?:Researcher|Fellow)s?|Research Assistants?|Undergraduate Students?)(?=\s|$)")
CURRENT_CELLS_HEAD_RX = re.compile(r"\b(Current (?:Group )?Members|Current Students|Members)\b")
CELLS_END_RX = re.compile(r"\b(?:Former|Past|Previous|Alumni|Graduated)\b")


def name_then_role_cells(text):
    """A roster of cards 'Name PhD Student' (the role label AFTER the name; HKUST Hai Zhang's research-group.html: 'Ruilin Zhang PhD Student Jiantong Hou (co-supervisor) PhD Student ...') between a
    'Current Members' heading and the next 'Former / Alumni' marker. At least three cells make a roster; a cell whose bracket says co-supervisor is left out. -> [dict(name, role_label, quote)]"""
    t = re.sub(r'\s+', ' ', text or '')
    h = CURRENT_CELLS_HEAD_RX.search(t)
    if not h:
        return []
    end = CELLS_END_RX.search(t, h.end())
    seg = t[h.end():end.start() if end else len(t)]
    cells = [m for m in NAME_ROLE_CELL_RX.finditer(seg)]
    if len(cells) < 3:
        return []
    return [dict(name=m.group(1), role_label=m.group(3), quote=m.group(0).strip()) for m in cells if not re.search(r'co-?supervis|co-?advis', m.group(2) or '', re.I)]


HAN_TABLE_HEAD_RX = re.compile(r'\u5e74\u7ea7\s*\u59d3\s*\u540d\s*(?:\u7c7b\u522b|\u7c7b\u578b|\u57f9\u517b\u7c7b\u522b|\u5b66\u4f4d\u7c7b\u522b)\s*(?:\u5bfc\u5e08|\u6307\u5bfc\u6559\u5e08)')   # 年级 姓名 类别 导师
HAN_TABLE_TYPE_RX = re.compile(r'^(?:\u76f4|\u666e|\u5de5|\u5728\u804c|\u7855\u535a\u8fde\u8bfb)?(\u535a|\u7855)\u58eb?(?:\u8fde\u8bfb)?(?:[-\uff0d\u2014][\u4e00-\u9fff]{0,6})?$')   # 直博 / 工博- / 普硕- 强军: degree (博 phd, 硕 masters) with an optional programme suffix
HAN_TABLE_YEAR_RX = re.compile(r'^(?:19[89]\d|20[0-2]\d)$')


PLATFORM_LIST_RX = re.compile(r'^https?://(?:faculty\.sjtu\.edu\.cn|web\.ee\.tsinghua\.edu\.cn)/[^/]+/(?:zh_CN|en)/xsxx/\d+/list/index\.htm$')
PLATFORM_DETAIL_RX = re.compile(r'/xsxx/\d+/content/\d+\.htm$')
HAN_DEGREE_ROLE = (('博士后', 'postdoc'), ('博士', 'phd'), ('硕士', 'masters'), ('本科', 'undergraduate'))


def faculty_platform_detail_cell(text):
    """One student's own page on the SJTU faculty-homepage platform (faculty.sjtu.edu.cn/<pi>/zh_CN/xsxx/<id>/content/<n>.htm): '学生信息 [>> Name] Name [发布时间/点击次数]
    所学专业 ... 学历： 硕士研究生 ... 状态： 在校|毕业 入学日期： 2021-09-10 毕业日期： 2025-03-31'. Role from the 学历 field, status from 状态, years [registration year, graduation year]
    (a current student: [registration year, capture year]; the planned graduation date of a current student is not a membership year). -> dict(name, role, years, alumni, quote, head, desc) or None."""
    t = re.sub(r'\s+', ' ', text or '')
    m = re.search(r'(?:学生信息|>>)\s+(?:>>\s+)?([\u4e00-\u9fff\u00b7]{2,5})(?:\s+\1)?\s+(?:发布时间[：:]\s*\S+\s+)?(?:点击次数[：:]\s*)?(?:所学专业[：:]|学历[：:]|学位[：:])', t)
    if not m:
        return None
    body = t[m.start(1):]
    deg = re.search(r'学历[：:]\s*(\S+)', body) or re.search(r'学位[：:]\s*(\S+)', body)   # Tsinghua EE cards carry only 学位 (工学博士学位)
    st = re.search(r'状态[：:]\s*(\S+)', body)
    reg = re.search(r'入学日期[：:]\s*((?:19|20)\d\d)-\d\d-\d\d', body)
    grad = re.search(r'毕业日期[：:]\s*((?:19|20)\d\d)-\d\d-\d\d', body)
    if not deg or not st:
        return None
    alumni = st.group(1).startswith('毕业')
    if not alumni and not re.match(r'在校|在读', st.group(1)):
        return None
    if not (reg or grad) and alumni:
        return None   # a graduate with no date cannot be placed in the window
    role = next((r_ for k_, r_ in HAN_DEGREE_ROLE if k_ in deg.group(1)), None)
    xw = re.search(r'学位[：:]\s*(\S+)', body)
    if role is None and xw:   # 学历： 研究生在读 names no degree: the 学位 value does (博士学位 -> phd)
        role = next((r_ for k_, r_ in HAN_DEGREE_ROLE if k_ in xw.group(1)), None)
    head_label = deg.group(1) if re.search(r'学历[：:]', body) and role and any(k_ in deg.group(1) for k_, _r in HAN_DEGREE_ROLE) else {'phd': '博士研究生', 'masters': '硕士研究生', 'postdoc': '博士后', 'undergraduate': '本科生'}.get(role, deg.group(1))   # a 学位-only card ('工学博士学位'): the degree names the student level
    y0 = int(reg.group(1)) if reg else None
    end = re.search(r'(毕业日期[：:]\s*(?:19|20)\d\d-\d\d-\d\d)', body) if alumni else re.search(r'(入学日期[：:]\s*(?:19|20)\d\d-\d\d-\d\d)', body)
    if not end and not alumni:
        end = re.search(r'状态[：:]\s*\S+', body)   # an undated current card (no 入学日期): the quote ends at its explicit 在校 marker, years stay null
    quote = body[:end.end()] if end else None
    if alumni:
        years = [y0, int(grad.group(1)) if grad else None]
    else:
        years = [y0, datetime.date.today().year] if y0 else None
    return dict(name=m.group(1), role=role, years=years, alumni=alumni, quote=quote, head=f'{head_label} {st.group(1)}', desc=body[len(m.group(1)):][:160].strip())   # the 学历 / 状态 values are the entry's own section label


SEMESTER_HEAD_RX = re.compile(r'^(?:Spring|Summer|Fall|Winter|Autumn)\s+((?:19|20)\d\d)$')
SURNAME_GIVEN_LINE_RX = re.compile(r"^([A-Z][\w'’.\-]+(?: [A-Z][\w'’.\-]+)*), ([A-Z][\w'’.\-]+(?: [\w'’.\-()]+)*)$")
NOT_A_PERSON_LINE_RX = re.compile(r'Professor|Postdoc|University|Student|Researcher|Institute|\bUC\b|UCSF|Assistant|College')


def semester_alumni_rows(html_bytes, role, url, sha, pi, window=WINDOW):
    """An alumni list in blocks 'Fall 2018' (semester heading = the year the person left) / 'Last, First' / employer / 'Email | Homepage' (Berkeley Tomizuka's MSC lab:
    phd_alumni.html, masters_alumni.html). One row per 'Last, First' line under a semester heading whose year is in the window: role from the page (`role`), years
    [None, year], alumni, the quote is the verbatim run of page text from the name line to the next 'Email | Homepage'. Lines that name an institution or a job are not names.
    -> [row] in the labpage-additions student shape (the caller records them as proposed, unreviewed)."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_bytes, 'lxml')
    for x in soup(['script', 'style', 'noscript']):
        x.decompose()
    lines = [' '.join(x.split()) for x in soup.get_text('\n').split('\n')]
    lines = [x for x in lines if x]
    flat = ' '.join(lines)
    out, year = [], None
    for l in lines:
        m = SEMESTER_HEAD_RX.match(l)
        if m:
            year = int(m.group(1))
            continue
        m = SURNAME_GIVEN_LINE_RX.match(l)
        if not (m and year and window[0] <= year <= window[1]) or NOT_A_PERSON_LINE_RX.search(l):
            continue
        q = re.search(re.escape(l) + r'[^|]{0,80}?Email \| Homepage', flat)
        if not q:
            continue
        given = re.sub(r'\s*\(.*?\)', '', m.group(2)).strip()
        out.append(dict(name=f'{given} {m.group(1)}', role=role, years=[None, year], url=url, sha256=sha, quote=q.group(0), pi=pi, alumni=True, rule='LP-STU-01', auto=True,
                        note=f'semester-dated alumni list (heading year {year}); lab-page audit semester-alumni reader', role_basis='section_heading', years_basis='section_year_heading'))
    return out


def cmd_semester_alumni(school, pi, pages, out):
    """semester-alumni <school> --pi NAME --out FILE --pages URL:ROLE ...: fetch each page through the kit (robots, pacing, stored capture) and write the rows."""
    kit = Kit(school)
    rows = []
    for spec in pages:
        url, role = spec.rsplit(':', 1)
        r = kit.get(url)
        if r.get('status') != 200 or not r.get('content'):
            print(f'{url}: not readable ({result_of(r)})')
            continue
        got = semester_alumni_rows(r['content'], role, url, r.get('sha256'), pi)
        print(f'{url}: {len(got)} rows')
        rows += got
    Path(out).write_text(json.dumps(rows, indent=1, ensure_ascii=False))


ALUMNI_SUBPAGE_PATH = re.compile(r'(?<![a-z])(?:alumni|alums|former|past|prev|previous)[^/]*?(?:\.html?|\.php|/)?$', re.I)


def fetch_alumni_subpages(kit, alumni_url, add, cap=6):
    """An alumni INDEX page lists nothing itself and links the real lists, one per role (Berkeley Tomizuka: alumni.html -> phd_alumni.html, masters_alumni.html,
    prev_postdocs.html, prev_visitors.html, ..., each dated by semester). The same-host links whose text or file name says alumni / former / past / previous are fetched
    through the kit (robots, >= 3 s per host) and read like the alumni page. -> the urls fetched with status 200 (at most `cap`)."""
    r = kit.get(alumni_url)
    if r.get('status') != 200 or not r.get('content'):
        return []
    host = urlsplit(alumni_url).hostname
    links = []
    for href, txt in site_links(kit, r, link_base(r, alumni_url)):
        href = href.split('#')[0]
        if not href.startswith('http') or social(href) or urlsplit(href).hostname != host or href.rstrip('/') == alumni_url.rstrip('/') or href in links:
            continue
        if ALUMNI_LINK.search(txt or '') or ALUMNI_SUBPAGE_PATH.search(urlsplit(href).path.lower().rsplit('/', 1)[-1]):
            links.append(href)
    ok = []
    for u in links[:cap]:
        rr = kit.get(u)
        if rr.get('status') == 200 and rr.get('content'):
            ok.append(u)
    add('alumni_subpages', alumni_url, f'{len(ok)} of {len(links)} alumni sub-pages fetched')
    return ok


def fetch_platform_details(kit, list_url, add, cap=600):
    """The detail pages (registration and graduation dates) linked from a faculty-platform Student Information list page: each is one student's own page on the PI's
    homepage. Fetched through the kit (robots, >= 3 s per host). -> the urls fetched with status 200."""
    r = kit.get(list_url)
    links = []
    for href, _txt in site_links(kit, r, link_base(r, list_url)):
        href = href.split('#')[0]
        if PLATFORM_DETAIL_RX.search(href) and href.startswith('http') and href not in links and urlsplit(href).hostname == urlsplit(list_url).hostname:
            links.append(href)
    ok = []
    for u in links[:cap]:
        rr = kit.get(u)
        if rr.get('status') == 200 and rr.get('content'):
            ok.append(u)
    add('platform_details', list_url, f'{len(ok)} of {len(links)} detail pages fetched')
    return ok


def han_adviser_table_cells(text, pi_name):
    """A Han roster TABLE with the header '年级 姓名 类别 导师' (entry year | name | degree type | adviser [| tutor | topic]; Tsinghua 杨家海's nmgroup xsgl page): one row per student, the cohort year is
    the entry year (-> [year, None], still enrolled), the type cell gives the degree (博 phd, 硕 masters) and the ADVISER cell must name the PI (the co-supervision rule: a row naming
    only another adviser is not this lab's; 辅导老师 / topic cells after the adviser are not advisers). No site name appears here: the header shape is the whole contract.
    -> [dict(name, role, years, desc, quote, head)]; a row with a missing year, name or type, or whose adviser does not name the PI, is skipped."""
    t = re.sub(r'\s+', ' ', text or '')
    h = HAN_TABLE_HEAD_RX.search(t)
    pi_han = re.sub(r'[\uff08(].*?[\uff09)]', '', pi_name or '').strip()
    if not h or not re.fullmatch(r'[\u4e00-\u9fff\u00b7]{2,4}', pi_han):
        return []
    toks = t[h.end():].split(' ')
    cut = next((i for i, w in enumerate(toks) if re.match(r'(?i)^(?:copyright|\u00a9|\u7248\u6743)', w)), len(toks))
    toks = toks[:cut]
    starts = [i for i, w in enumerate(toks) if HAN_TABLE_YEAR_RX.match(w) and i + 1 < len(toks) and re.match(r'^[\u4e00-\u9fff]', toks[i + 1])]
    head_ = '\u5728\u8bfb' in t[max(0, h.start() - 80):h.start()]
    out = []
    for k, i in enumerate(starts):
        row = toks[i:(starts[k + 1] - (1 if k + 1 < len(starts) and i + 1 < starts[k + 1] and re.fullmatch(r'\d{1,3}', toks[starts[k + 1] - 1]) else 0)) if k + 1 < len(starts) else len(toks)]
        year, rest = int(row[0]), row[1:]
        name_t = []
        while rest and not HAN_TABLE_TYPE_RX.match(rest[0]) and len(name_t) < 4:
            name_t.append(rest.pop(0))
        if not rest or not name_t or not all(re.fullmatch(r'[\u4e00-\u9fff\u00b7]{1,4}', w) for w in name_t):
            continue
        name = ''.join(name_t)
        if not re.fullmatch(r'[\u4e00-\u9fff\u00b7]{2,4}', name):
            continue
        typ = rest.pop(0)
        if typ[-1] in '-\uff0d\u2014' and rest and re.fullmatch(r'[\u4e00-\u9fff]{1,6}', rest[0]):
            typ += ' ' + rest.pop(0)
        if not rest:
            continue
        advisers = [a for a in re.split(r'[\u3001\uff0c,/]', rest[0]) if a]
        if pi_han not in advisers:
            continue
        m_ = HAN_TABLE_TYPE_RX.match(typ.split(' ')[0])
        out.append(dict(name=name, role={'\u535a': 'phd', '\u7855': 'masters'}[m_.group(1)], years=[year, None], head='Current Students' if head_ else 'Students',
                        desc=' '.join(row[:len(row) - len(rest) + 1]), quote=' '.join(row[:len(row) - len(rest) + 1])))
    return out



NICK_STUDENT_RX = re.compile(r"((?:[A-Z][a-z'\u2019-]+ ){1,3}[A-Z][a-z'\u2019-]+), ([A-Z][a-z'\u2019-]+(?: [A-Z][a-z'\u2019-]+)?) (\((?:PhD|Ph\.D\.|MPhil|M\.Phil\.|MSc|Master|Postdoc|Undergraduate)\b[^()]{0,120}\))")


def nick_student_cells(text):
    """'Xiaohan Zhong, Elaine (MPhil student working on ...)' / 'Hau Ching Lo, Yoanna (MPhil student ...)': a roster whose entries read 'Given Family, Nickname (degree student ...)' (HKUST Cheung's
    pg.html). At least two cells make a roster. -> [dict(name, desc, quote)]; desc keeps the ', Nickname (...)' form the DOM reader gives."""
    t = re.sub(r'\s+', ' ', text or '')
    ms = list(NICK_STUDENT_RX.finditer(t))
    if len(ms) < 2:
        return []
    return [dict(name=m.group(1), desc=f', {m.group(2)} {m.group(3)}', quote=m.group(0)) for m in ms]


THESIS_YEAR_RX = re.compile(r'["\u201d]\s*,?\s*(?:\([^()]{0,100}\)\s*,?\s*)?(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+)?((?:19|20)\d\d)\b')


def thesis_entry_year(ptxt, name, desc):
    """'Ren Dongni Tony (PhD Computer Science and Engineering), "Next-Generation Video Streaming Networks," August 2014 (tonyren@cse.ust.hk)': the month and year after the quoted thesis title is the
    degree year. The extractor's descriptor is cut at 120 characters, so the page text after the name is read (up to the entry's closing e-mail bracket). None when the text does not show it."""
    if not (ptxt and name and DEGREE_BRACKET_ENTRY_RX.match(desc or '')):
        return None
    t = re.sub(r'\s+', ' ', ptxt)
    i = t.find(name + ' ' + re.sub(r'\s+', ' ', desc).strip()[:30])   # the occurrence whose own bracket is this degree (the same name may head a postdoc line earlier)
    if i < 0:
        return None
    seg = t[i:i + 600]
    e = re.search(r'\(\S+@\S+\)', seg)
    seg = seg[:e.end()] if e else seg[:300]
    m = THESIS_YEAR_RX.search(seg)
    return int(m.group(1)) if m else None


def thesis_dated_entry(x):
    """A degree-bracket thesis entry whose degree year was read ('Name (MPhil CSE), "Title," August 2015'): its quote is a roster line, never a reference's byline or tail."""
    return bool(DEGREE_BRACKET_ENTRY_RX.match(x.get('desc') or '') and x.get('years') and x.get('years_basis') == 'stated_in_entry')


NUMBERED_DEPT_ENTRY_RX = re.compile(
    r"(?<![\w])(?:\d{1,3}\s*\.\s*)?(?:Dr|Mr|Ms|Mrs|Miss)\s*\.\s*((?:[A-Z][a-z'\u2019-]+|[A-Z]\.)(?: (?:[A-Z][a-z'\u2019-]+|[A-Z]\.))*)(?: \(([A-Za-z -]{2,25})\))? ((?:[A-Z][a-z'\u2019-]+ )*[A-Z][A-Z'\u2019-]{1,20}) "
    r"(\((?=[A-Za-z ,&.-]*\b(?:Science|Sciences|Engineering|Mathematics|Physics|Statistics|Technology|Informatics|Systems|Department)\b)[A-Z][A-Za-z &.-]{6,70},\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Spring|Summer|Fall|Autumn|Winter)[a-z]*\.?\s*(?:\d\s?){4}\b[^)]{0,160}\))")


def numbered_dept_entry_cells(text):
    """Numbered alumni entries 'Dr. Yongxiang (Jason) HUANG (Computer Science and Engineering, Winter 2021; He is currently ...)' (HKUST Chung's 'Graduated Students and Alumni'): name = the
    given names then the capitalised family name with the nickname dropped; the cell is its own quote. At least four cells make a roster. -> [dict(name, desc, quote, pos)]"""
    t = re.sub(r'\s+', ' ', text or '')
    ms = list(NUMBERED_DEPT_ENTRY_RX.finditer(t))
    if len(ms) < 4:
        return []
    out = []
    for m in ms:
        fam = m.group(3)
        fam = ' '.join(w if not w.isupper() else w for w in fam.split())
        out.append(dict(name=f'{m.group(1)} {fam}'.strip(), desc=m.group(4), quote=m.group(0).strip(), pos=m.start()))
    return out


DEPT_ROSTER_HEAD_RX = re.compile(r"((?:Ph\.?\s?D|M\.?\s?Phil|M\.?\s?Sc|M\.?\s?S|Master|Postdoctoral|Undergraduate)[A-Za-z .,()'-]{0,60}?(?:Students?|Researchers?|Fellows?|Alumni)\s*:)")


def dept_roster_head(text, pos):
    """The role heading ('PhD (Doctor of Philosophy, or D.Phil. in the UK) Students:') nearest before position pos of the whitespace-collapsed page text."""
    last = None
    for m in DEPT_ROSTER_HEAD_RX.finditer(text[:pos]):
        last = m.group(1)
    return last


def han_glued_cells(text):
    """A team page whose roster cells are a Han name glued to its role word ('\u987e\u626c\u535a\u58eb\u751f \u534e\u52e4\u535a\u58eb\u751f ... \u9ad8\u5251\u5947\u535a\u58eb\u540e', SJTU cit.sjtu.edu.cn/team): at least three cells before an alumni heading
    ('\u5168\u90e8\u6bd5\u4e1a\u751f' / '\u6bd5\u4e1a\u751f' / '\u5f80\u5c4a' / '\u6821\u53cb'), each a current member with the cell's role and no year. Cells after an alumni heading are the school-less 'name role destination' form and are not read here."""
    t = text or ''
    cut = re.search(r'\u5168\u90e8\u6bd5\u4e1a\u751f|\u5f80\u5c4a|\u6821\u53cb|(?<![\u4e00-\u9fff])\u6bd5\u4e1a\u751f', t)
    cells = [m for m in HAN_GLUED_RX.finditer(t[:cut.start()] if cut else t)]
    if len(cells) < 3:
        return []
    return [dict(name=m.group(1), role=HAN_GLUED_ROLE[m.group(2)], year=None, alumni=False, head='', member=True, quote=m.group(0), desc='', ra=False) for m in cells]


_ROLE_WORDS_IN_HEAD = re.compile(r"\b(?:students?|postdocs?|post-?doc\w*|researchers?|alumni|alumnae|members?|interns?|fellows?|staff|faculty|ph\.?\s?d|master\w*|undergrad\w*|visit\w*|assistants?|associates?|current|former|past|graduate|group|lab|team|people|engineers?|scientists?|advisees?|mentees?)\b", re.I)


class _PersonHead:
    @staticmethod
    def fullmatch(h):
        return bool(re.fullmatch(r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2}", h or '')) and not _ROLE_WORDS_IN_HEAD.search(h or '')


PERSON_HEAD_RX = _PersonHead()


def role_fallback(text):
    """'Master Students', 'Ph.D Students', 'Master \u00b7 Y2', 'PhD \u00b7 Y3' state the role though the toolkit's reader does not know them (Tsinghua round 1: the page states it, the tool left None)."""
    m = ROLE_WORDS_FALLBACK.search((text or '')[:60])
    if not m:
        return None
    return 'masters' if m.group(1) or re.search(r'^\W*master', m.group(0), re.I) else 'phd' if m.group(2) or re.search(r'ph\.?\s?d', m.group(0), re.I) else 'undergraduate'


ENTRY_AS_HEAD_RX = re.compile(r"^[A-Z][\w'.-]+(?:\s+[A-Z][\w'.-]+){1,2}\s+(?:Ph\.?\s?D\.?|M\.?\s?S\.?|B\.?\s?S\.?|M\.?Eng)\b")   # 'Weiya Xu Ph.D., NUS' as a heading: the previous alumnus entry the extractor turned into one (ZJU \u7eaa\u5b88\u9886's NESA page)


def entry_role(desc, head, role_of):
    """(role, basis): the role the entry states right after the name ('(PhD student, ...)', ', Postdoc', 'MIT Undergraduate
    Student'), else the role its section heading names ('PhD Students', 'Post-doctoral Scholars'), else (None, 'none').
    A role word further into a bio ('received his B.S. ...', 'Ph.D. in Electrical Engineering from ...') never counts."""
    if head:   # a prior-degree line that became a heading ('Bachelor and Master in SusTech', 'Master in UBC') is the previous entry's bio, not a role heading (HKUST Zhiyao Xie's students page)
        head = ' > '.join(c for c in head.split(' > ') if not re.match(r"^\W{0,3}(?:bachelor|master|undergraduate|b\.?\s?s\.?c?|m\.?\s?s\.?c?)['\u2019]?s?(?:\s+and\s+(?:bachelor|master)['\u2019]?s?)?\s+(?:in|from|at)\b", c, re.I)) or None
    vis = VIS.visiting_role(desc, head, role_of)
    if vis:
        return vis   # R-STU-17: 'visiting student from CUHK', '(visiting, CUHK)', a 'Visiting Students' heading: a member of this lab, role `visiting`
    if re.search(r'^\W{0,3}(?:visiting\s+intern|visiting\s+student\s+intern|visitors?(?!\s+(?:professor|scientist|faculty|researcher))\b)', (desc or '')[:60], re.I):
        return 'visiting', 'entry'   # R-STU-17: a visiting intern / visitor / visiting student is a lab member with role visiting (HKUST re-audit)
    if dissertation_entry_year(desc):
        return 'phd', 'entry'
    if re.match(r'^\W{0,3}\(?\s*post-?graduate\b', desc or '', re.I):
        return 'other', 'entry'   # 'Tiancheng Zhao (postgraduate student, 2023-2024)' is not a PhD student (HKUST Shen)
    desc = LEADING_COADVISED_RX.sub('', desc or '', count=1)   # '(co-advised with Ras Bodik) (PhD 2021, Microsoft Research)': the co-adviser bracket is not the role bracket (Berkeley Cheung's Chenglong Wang)
    if held_degree_under_postdoc_heading(desc, head):
        r_ = (head or '').split(' > ')[0]
        return ('postdoc' if re.search(r'post-?\s?doc', r_, re.I) else 'visiting'), 'section_heading'   # 'Sixian You, PhD UIUC 2019 (now Assistant Professor, MIT)' under 'Postdocs:' : a degree the postdoc holds, not the role here (Berkeley Waller)
    dp = re.match(r'^\W{0,3}(Doctor of Philosophy|Master of (?:Science|Engineering)|Master of Business)\b', desc, re.I)
    if dp:
        return ('phd' if dp.group(1).lower().startswith('doctor') else 'masters'), 'entry'   # 'Doctor of Philosophy, Operations Research Center, MIT, 2020' (Berkeley Chodrow): the degree the alumni entry names
    desc = NICK_PREFIX_RX.sub(' ', desc, count=1)   # 'Xiaohan Zhong, Elaine (MPhil student ...)': the nickname after the comma is not the entry's descriptor (HKUST Cheung)
    d = (desc or '')[:60]
    # CMU round 10 (2026-11-12): a degree held is not the role. 'PhD Pre-Candidate  BS Civil Engineering: UMass' is a PhD student (the BS is his prior
    # degree); 'is an IMB student pursuing M.S. in ...' is a master's student; an intern's own degree elsewhere ('PhD. in Educational Technology
    # Student, University of Hong Kong' under 'Former Summer Interns > 2019') leaves the role to the heading.
    if re.match(r'^\W{0,3}ph\.?\s?d\.?\s+(?:pre-?)?(?:candidate|student)\b', d, re.I):
        return 'phd', 'entry'
    # Stanford recall (2026-11-12): '(BMI, Postdoctoral Scholar 2021)' is a postdoc; 'Statistics (PhD 2019)' is a PhD; 'MS student -> postgrad researcher in CS' is now a researcher
    bm = re.match(r'^\W{0,3}\(\s*[^(),]{2,40},\s*([^()]{3,60})\)', d)
    if bm and re.match(r'(?i)(?:post-?doc\w*|ph\.?\s?d\.?\s+(?:student|candidate)|master\S*\s+student)', bm.group(1)):
        rb = role_of(bm.group(1))[0]
        if rb and rb not in ('member', 'other'):
            return rb, 'entry'
    if re.match(r'(?i)^\W{0,3}[A-Z][A-Za-z &]{2,40}\(\s*ph\.?\s?d\.?\s+(?:19|20)\d\d\s*\)', d):
        return 'phd', 'entry'
    dm = re.match(r'^\W{0,3}(?:Ph\.?\s?D\.?|M\.?S\.?|B\.?S\.?)\s*[,(]?\s*(?:19|20)\d\d\b', d)
    if dm and re.search(r'ph\.?\s?d', dm.group(0), re.I):
        return 'phd', 'entry'   # 'Ph.D. 2025, Post Doc @ Univ. of Illinois': the degree is the role, the post after it is the placement (UChicago round 2)
    am_ = re.search(r'(?:->|\u2192)\s*([^()]{3,40})', d)
    if am_ and re.search(r'(?i)\b(?:researcher|engineer|staff|scientist|programmer|analyst)\b', am_.group(1)) and not re.search(r'(?i)\b(?:student|candidate)\b', am_.group(1)):
        return 'other', 'entry'   # the arrow names the present post: a postgraduate researcher is staff, not the master's student before it
    pm_ = re.match(r'^\W{0,3}(?:is|was)\s+an?\s+(?:[\w-]+\s+){0,2}?(?:student|candidate)\s+pursuing\s+(?:an?\s+|the\s+)?(ph\.?\s?d|m\.?\s?s\.?c?|master|m\.?eng)\b', d, re.I)
    if pm_:
        return ('phd' if pm_.group(1).lower().startswith('ph') else 'masters'), 'entry'
    if head and re.search(r'\binterns?\b', head, re.I) and re.match(r'^\W{0,3}(?:ph\.?\s?d|m\.?\s?s|b\.?\s?s)\.?\s+in\b', d, re.I):
        for part in reversed(head.split(' > ')):
            hr = role_of(part)[0]
            if hr and hr != 'member':
                return hr, 'section_heading'
        return None, 'none'
    am = re.match(r'^\W{0,3}[A-Z][A-Za-z]{1,10}\s+(Ph\.?\s?D\.?|Postdoc)\s+(?:19|20)\d\d\b', d)
    if am:
        return ('phd' if am.group(1).lower().startswith('ph') else 'postdoc'), 'entry'   # 'NTU PhD 2025 Postdoc @ Oxford': the stated degree is the role here, the post after it a placement (NTU round 1)
    da = DEGREE_ABBR_RX.match(d)
    if da:
        return DEGREE_ABBR_ROLE(da), 'entry'   # '(S.M. 2016)', '(S.M./Ph.D.)', '(M.Eng. 2020)', '(Sc.D. 2019)': the degree the entry states is the programme (MIT Sanchez)
    if re.match(r'^\W{0,3}(?:(?:MPCS|MCAM|MSCAPP|MSc?|M\.S\.)\b|[^,]{1,25},\s*(?:MS|M\.S\.|MSc)\b)', d):
        return 'masters', 'entry'   # 'Noame Qin — MCAM, MS 2022' under an 'undergraduate & master's' heading: the entry's own degree is the role
    if re.search(r'\bFYP\s+advisee\b|\bSRTP\s+advisee\b|final[- ]year\s+project', d[:90], re.I) and not re.match(r'^\W{0,3}(?:ph\.?\s?d|master|m\.?s\b)', d, re.I):
        return 'undergraduate', 'entry'   # 'BS 2024. FYP advisee': a final-year-project advisee is an undergraduate (ZJU Kai Bu)
    if BIO_START_RX.match(d):
        pass   # 'received her B.S. in ...': a bio sentence never sets the role (the case-insensitive ROLE_NEAR read 'received her' as two capitalised words) (NTU round 6, Rui Jiao)
    elif PRIOR_DEGREE.match(d):
        pass   # 'Bachelor's from X, Hong Kong PhD Fellowship': the degree the person holds on arrival, not their role here (HKUST hand check 2026-11-10: 4 of 11 roles wrong); the section heading decides
    elif ROLE_NEAR.match(d):
        r = role_of(PRIOR_AT_RX.sub(' ', PRIOR_FROM_RX.sub(' ', PRIOR_DEGREE_ANY.sub(' ', d)))[:45])[0]   # 'Ph.D student, 2022/9/1 to present; B.S. from X': the degree after 'from' is prior education, never the role (HKUST Ling Shi roster)
        if not r or (r == 'other' and re.match(r"^\W{0,3}\(?\s*(?:m\.?\s?phil|master|ph\.?\s?d)\b", d, re.I)):   # ('(MPhil student working on software engineering ...)' read 'engineer' as other) the reader's vocabulary lacks 'Master Student' / 'PhD Student' after a Chinese given name (SJTU round 6, Jia Xiang)
            fm = re.search(r"\b(master|m\.?s\.?|m\.?eng|m\.?\s?phil)['\u2019]?s?\s+students?\b|\b(ph\.?\s?d\.?|doctoral)\s+(?:student|candidate)\b|\bundergraduate\s+students?\b", PRIOR_AT_RX.sub(' ', PRIOR_FROM_RX.sub(' ', d))[:60], re.I)
            if fm:
                r = 'masters' if fm.group(1) else 'phd' if fm.group(2) else 'undergraduate'
        if r and r != 'member':
            return r, 'entry'
    fr = role_fallback(d) if re.match(r'^\W{0,3}(?:master|ph\.?\s?d)\b', d, re.I) else None
    if fr:
        return fr, 'entry'   # 'Master \u00b7 Y2', 'Ph.D. \u00b7 Y5 w/ Prof. X' right after the name
    h = (head or '').split(' > ')[-1]
    if ENTRY_AS_HEAD_RX.match(h):
        return None, 'none'
    if re.search(r'\b(?:M\.?S\.?|master(?:s|\u2019s)?)\s*(?:/|and|&)\s*(?:Ph\.?D\.?|doctoral)\b', h, re.I):
        return None, 'mixed_degree_section_heading'  # the roster does not identify each student's degree
    r = role_of(h)[0] if h and not PERSON_HEAD_RX.fullmatch(h.strip()) else None   # a heading that is a person's name ('Zili Meng') is not a role ('Meng' read as M.Eng) (Tsinghua round 1: Zhen Tang)
    if not r and h and ' > ' in (head or '') and not PERSON_HEAD_RX.fullmatch(h.strip()):
        r = role_fallback(h) or ('masters' if re.fullmatch(r"\W*(?:master|masters|master['\u2019]s|m\.?\s?sc?\.?)\W*", h, re.I) else None)   # the innermost heading wins: 'Phd > Master' is a master's list (SJTU 刘方鑫: the bare 'Master' is not in the toolkit's vocabulary, the chain's first heading 'Phd' was read)
    if not r and head and ' > ' in head:
        r = role_of(head.split(' > ')[0])[0] if not PERSON_HEAD_RX.fullmatch(head.split(' > ')[0].strip()) else None
    if not r:
        r = role_fallback(h) or (role_fallback(head.split(' > ')[0]) if head and ' > ' in head else None)
    if r and r != 'member' and h and re.search(r'post-?doc\w*', h, re.I) and re.search(r'ph\.?\s?d|doctoral\s+student|graduate\s+student', h, re.I):
        return None, 'none'   # a heading that mixes postdocs and PhD students states no role for its rows (NTU round 6: 'Current Post-doctorates and PhD students')
    if r == 'phd' and GENERIC_GRADUATE_HEAD.match(h):
        return None, 'none'   # a bare 'Graduate Students' heading states no degree (Stanford Cioffi: master's and PhD students alike): role unknown, never inferred as phd
    if r and r != 'member':
        return r, 'section_heading'
    return None, 'none'


GENERIC_GRADUATE_HEAD = re.compile(r'^\W*(?:current\s+|our\s+)?grad(?:uate)?\s+students?\W*$', re.I)


def paren_years(desc):
    """Years in the parenthetical right after a name: '(Ph.D. in applied math 2014)', '(Postdoc, 2010-2014)'."""
    m = re.match(r'^\W{0,3}\(([^()]{0,60})\)', desc or '')
    if not m:
        return None
    ys = [int(y) for y in re.findall(r'(?<!\d)((?:19[89]|20[0-2])\d)(?!\d)', m.group(1))]
    if not ys:   # a degree with an apostrophe year ("MBAn '22", "S.M. \u201921": MIT-style class years); only after a degree abbreviation, never a bare number
        ys = [2000 + int(y) for y in re.findall(r"(?:ph\.?\s?d|s\.?m|m\.?\s?s|m\.?\s?eng|mban|mba|mfin|msba|s\.?b|b\.?\s?s)\.?\s*['\u2018\u2019](\d\d)(?!\d)", m.group(1), re.I)]
    if not ys:
        return None
    if len(ys) >= 2:
        return [min(ys), max(ys)]
    return [None, ys[0]] if re.search(r'ph\.?\s?d|degree|graduat|class|m\.?s\.?|mba|mfin|b\.?s|postdoc|alum|until|left', m.group(1), re.I) else [ys[0], ys[0]]


CURRENT_HEAD = re.compile(r'\b(current|present)\b|\u5728\u8bfb|\u73b0\u6709\u6210\u5458|\u73b0\u5f79|\u5728\u7ad9|\u5728\u6821', re.I)
CURRENT_ENTRY = re.compile(r'\b(current(ly)?\s+(a\s+)?(ph\.?\s?d|student|postdoc|member|graduate)|\d(st|nd|rd|th)[- ]year|candidate|'
                           r'is a (ph\.?\s?d|graduate|doctoral|master|post-?doc)|expected\s+(?:graduation\s+)?(?:19|20)\d\d|'
                           r'class of 20(?:2[6-9]|3\d))', re.I)


LINK_SEGMENT_RX = re.compile(r'\s*(?:https?://\S*|www\.\S*|(?:website|homepage|google scholar|personal (?:web)?site|email|cv|linkedin|github|twitter|\s)+)\s*$', re.I)
OWN_STUDENT_ROLE_RX = re.compile(r'\b(?:ph\.?\s?d\.?|m\.?\s?eng\.?|m\.?s\.?|master\'?s?|bachelor\'?s?|undergraduate|graduate|doctoral)\s+(?:student|candidate)\b', re.I)

# A bare '<department> PhD' label as the whole degree cell ('Eli Brock EECS PhD', 'Hyunin Lee ME PhD': Berkeley Sojoudi's Group page lists students under a heading that names the PI,
# 'Group Professor Somayeh Sojoudi, UC Berkeley'): at most two department tokens, never a title word, then the degree.
BARE_DEGREE_LABEL_RX = re.compile(r'^\W{0,3}(?!(?:Professor|Prof|Faculty|Dean|Emeritus|Associate|Assistant|Adjunct|Visiting|Research|Senior)\b)(?:[A-Z][A-Za-z&/-]{1,12}\s+){0,2}(?:Ph\.?\s?D|M\.?\s?S|M\.?\s?Eng)\.?(?![A-Za-z])')


def current_marker(x):
    """An explicit current marker in the entry's own text or its own section heading (not a parent heading)."""
    segs = [g for g in (x.get('head') or '').split(' > ') if not LINK_SEGMENT_RX.match(g)]   # a member's own link ('https://scholar...', 'Website Google Scholar') is no section heading
    own_head = segs[-1] if segs else (x.get('head') or '').split(' > ')[-1]
    mixed = re.search(r'\b(former|past|previous|alumni|alumnae|graduated)\b', own_head, re.I)  # 'Current and Former Students'
    label = re.match(r'\s*(?:current|present)\s*:\s*(?!\W*(?:\w+\s+){0,2}(?:students?|members?|phd|ph\.d|postdocs?|people|team|group|researchers?|fellows?|undergrad\w*|interns?)\b)\S', own_head, re.I)   # 'Current: J.D. Harvard Law School' is an alumnus's job, not a current-members heading (CMU round 6, Tai-Sing Lee)
    return bool((CURRENT_HEAD.search(own_head) and not mixed and not label) or CURRENT_ENTRY.search((x.get('desc') or '')[:160]) or current_page_url(x))


CURRENT_URL = re.compile(r'/(?:current[-_](?:students?|members?|team|people|group)|(?:students?|members?|people)/current)(?:/|\.html?)?$', re.I)


def current_page_url(x):
    """R-LAB-04 (Georgia Tech round 2, ICSRL): a page whose own address says current students ('.../current-students/') marks its undated entries as current at the capture: the
    page lists bios under one heading, so no entry or heading carries the word."""
    u = re.sub(r'^https?://web\.archive\.org/web/\d+(?:id_)?/', '', x.get('capture_url') or x.get('url') or x.get('src') or '')
    return bool(CURRENT_URL.search(u.split('?')[0].split('#')[0]))



NONPERSON_NAME = re.compile(r'^[A-Z]{2,8} [A-Za-z -]+ (?:Initiative|Program|Department|Laboratory|Lab|Group|Centre|Center)$|'
                            r'\b(?:distinguished|invited|keynote)\s+(?:talk|lecture)\b|'
                            r'^[A-Z0-9-]{2,}\s+(?:[Aa]rchitecture|[Rr]untime|[Pp]latform|[Ss]ystem)$|'
                            r"^[A-Za-z]+['\u2019]s\s+[A-Z]")   # a possessive title fragment ("Clifford's Geometric Algebra", Stanford round 7)
NONMEMBER_SECTION = re.compile(r'\bstudent\s+(?:reports?|projects?)\b|\bprospective\b|\bjoin\s+(?:the|our)\s+team\b|'
                              r'\b(?:postdoc|postdoctoral|phd|student)\s+positions?\b|scholar profile|citation data|'
                              r'\b(?:dissertation|thesis|phd|doctoral)\s+committees?\b|\b(?:foreign|external|overseas)\s+(?:advis[eo]rs?|examiners?|referees?)\b|'
                              r'\b(?:letter|reference|recommendation)\s+(?:writers?|letters?)\b|\breferees?\b', re.I)   # 2026-11-12 (HKUST Ying-Ju Chen): committee / referee / letter-writer lists are not member lists


# 2026-11-12 (Georgia Tech Ziani): a fellowship / award sentence naming the PI and his students is no byline
AWARD_SENTENCE_RX = re.compile(r'\b(?:fellowships?|fellows?|awarded|received|won|recipients?|winners?)\b', re.I)
COLLABORATED_STUDENTS = re.compile(r'\bcollaborat\w*\s+with\s+(?:the\s+|these\s+|following\s+|my\s+)*(?:\w+\s+){0,3}students?\b', re.I)
VISITORS_AT = re.compile(r'\bvisitors?\s*(?:@|at)\s+(.{2,60})$', re.I)


def nonmember_candidate(name, heading, school=None):
    """Reject obvious non-person titles and recruiting/report sections before admission. `school` (2026-11-12) lets a 'My Visitors @ TUM'
    heading, which names another institution and not the school, read as a visitor list of that institution."""
    if NONPERSON_NAME.search(name or ''):
        return 'name_unresolved', 'a talk or technical noun phrase, not a full person name'
    if NONMEMBER_SECTION.search(heading or ''):
        return 'not_in_people_section', 'a report, recruiting or citation section, not a member roster'
    h_ = (heading or '').split(' > ')[-1]
    if COLLABORATED_STUDENTS.search(h_):
        return 'not_in_people_section', "a list of students the PI collaborated with ('I collaborate with the PhD students'), not advisees"
    vm = VISITORS_AT.search(h_)
    if vm and not (school and school in AFF and re.search(AFF[school], vm.group(1), re.I)):
        return 'not_in_people_section', f"a visitors list at another institution ('{h_}'), not this school's lab members"
    if re.match(r'^\s*(?:Ph\.?\s?D|M\.?\s?S|B\.?\s?S|B\.?\s?E|Bachelor|Master)\b[^|]{0,80},\s*(?:19|20)\d\d\s*$', h_, re.I) and not re.search(r'\b(?:students?|alumni|members?|team|people|group)\b', h_, re.I):
        return 'not_in_people_section', 'an education line of a CV (a degree, field and year), not a member roster: the names under it are publication authors'   # Tsinghua round 2, madsys \u7ae0\u660e\u661f's page
    h_ = (heading or '').split(' > ')[-1]
    if re.search(r'\b(?:award|medal|prize|honou?rs?|recipient|scholarship|fellowship|thesis award)\b', h_, re.I) and not re.search(r'\b(?:students?|members?|people|team|alumni|(?:under)?graduates?)\b', h_, re.I):   # 2026-11-12 (Georgia Tech Bo Zhu): '2021 Neukom Graduate Research Prize Winner' names a student level: its names are the lab's students
        return 'not_in_people_section', 'an award / honour heading (a sentence about a recipient), not a member roster'   # NTU round 6: Zhaoxi Chen under 'NTU PhD Medal of Honour'
    return None

def pm_candidates(kit, school, pi, plan, held):
    _ENTRY_CTX['bare_year_entry'] = school in CJK_REGION_SCHOOLS
    """Every name autom.extract proposes from a lab plan's pages (lpauto.rows_for's sources), with the disposition
    rows_for gives it (None: kept as an evidence row). plan keys: see lpauto.py."""
    import lpauto
    names = kit.names
    drop = [names.fold(x) for x in plan.get('drop', [])]
    keep = [names.fold(x) for x in plan.get('keep', [])]
    yrs = {names.fold(k): v for k, v in plan.get('years', {}).items()}
    roles_ = {names.fold(k): v for k, v in plan.get('roles', {}).items()}
    drop_heads = re.compile(plan['drop_heads'], re.I) if plan.get('drop_heads') else None
    only_heads = re.compile(plan['only_heads'], re.I) if plan.get('only_heads') else None
    srcs = [(s, False) for s in plan.get('auto', plan.get('people', []) if 'rows' not in plan else [])]
    for u in plan.get('wb', []):
        caps = (plan.get('wb_caps') or {}).get(u) or lpauto.wb_captures(school, u)
        for c in caps or []:
            y = int(re.search(r'/web/(\d{4})', c).group(1))
            if lpauto.wb_from(school, pi, plan) <= y <= plan.get('wb_to', 2026):
                srcs.append((c, True))
    cands, unreadable = [], []
    text_cache, html_cache = {}, {}
    auto_plan = bool(plan.get('strict')) or plan.get('notes', '').startswith('lab-page audit discovery')
    homepage_people = bool(plan.get('homepage_people'))
    coadv, inst_ = {}, {}
    platform_detail_names = set()
    for src_, _c in srcs:
        if PLATFORM_DETAIL_RX.search(src_):
            try:
                c_ = faculty_platform_detail_cell(kit.lpev.text(school, src_))
            except (KeyError, ValueError):
                c_ = None
            if c_ and c_['quote'] and c_['role']:
                platform_detail_names.add(names.fold(c_['name']))
    for src, is_cap in srcs:
        spans = plan.get('span', {})
        orig = None
        if is_cap:
            m_ = kit.lpcap.WAYBACK_RX.match(src)
            orig = m_.group(2) if m_ else None
        sp = spans.get(src) or (spans.get(orig) or spans.get(orig.replace('http://', 'https://')) or spans.get('*')
                                if is_cap and orig else None)
        if re.search(r'\.pdf(?:$|[?#])', re.sub(r'^https?://web\.archive\.org/web/\d+(?:id_)?/', '', src), re.I):
            continue   # a PDF (a thesis linked from an alumni page) is not a people page; parsed as HTML a 13 MB one held the CMU audit for over an hour (Bigham)
        try:
            ext = kit.autom.extract(school, src, pi, held, span=sp)
        except (ValueError, KeyError) as e:
            if not is_cap:
                unreadable.append((src, str(e)[:200]))
            continue
        fp_cell = faculty_platform_detail_cell(kit.lpev.text(school, src)) if PLATFORM_DETAIL_RX.search(src) else None
        if PLATFORM_DETAIL_RX.search(src):   # one student's own page: only its dated card counts, never the page's menu and neighbour links
            ext = []
            if fp_cell and fp_cell['quote'] and fp_cell['role'] and not any(names.match_one(fp_cell['name'], pn_) for pn_ in [pi]):
                row_fp, _vfp = kit.lpev.cap(school, src)
                ext = [dict(han_card_item(dict(name=fp_cell['name'], head=fp_cell['head'], desc=fp_cell['desc'], quote=fp_cell['quote'], role=None, alumni=fp_cell['alumni']), row_fp, names, held),
                            han_card=None, flags=[], role='member', card_override=dict(role=fp_cell['role'], years=fp_cell['years'], alumni=fp_cell['alumni']))]
        elif platform_detail_names:
            ext = [e_ for e_ in ext if names.fold(e_['name']) not in platform_detail_names]   # the dated detail card replaces the undated list entry
        try:
            row_, _v = kit.lpev.cap(school, src)
            ptxt_ = kit.lpev.text(school, src)
            hc_ = han_member_cards(ptxt_, school_names_rx(school) + r'|\u4ea4\u5927') if re.search(r'\d{2}\u7ea7', ptxt_ or '') else []
            if not hc_:
                hc_ = han_glued_cells(ptxt_)
            if not hc_:
                hc_ = han_role_name_cells(ptxt_)
            if not hc_:
                hc_ = surname_given_cells(ptxt_)
        except (KeyError, ValueError):
            hc_, row_ = [], None
        mcards_ = {}
        try:   # a roster of <li class="member-item"> cards: each card's own tag / adviser / period (DOM), never the neighbour's
            row_h, _v2 = kit.lpev.cap(school, src)
            ch_ = row_h['content']
            try:
                ch_ = zlib.decompress(ch_)
            except Exception:  # noqa: BLE001 - stored uncompressed
                pass
            h_ = ch_.decode('utf-8', 'ignore') if 'member-item' in ch_[:2000000].decode('utf-8', 'ignore') else ''
            if h_:
                ptxt_m = re.sub(r'\s+', ' ', kit.lpev.text(school, src) or '')
                for c_ in member_item_cards(h_):
                    mcards_[names.fold(c_['name'])] = dict(c_, ptxt=ptxt_m)
            if not mcards_:
                ptxt_n = re.sub(r'\s+', ' ', kit.lpev.text(school, src) or '')
                for c_ in name_first_cards(ptxt_n):
                    mcards_[names.fold(c_['name'])] = dict(c_, ptxt=ptxt_n)
        except (KeyError, ValueError, TypeError):
            mcards_ = {}
        have_ = {names.fold(e['name']) for e in ext}
        ext = list(ext)
        try:   # numbered 'Dr. Given (Nick) FAMILY (Dept, Term YYYY; ...)' entries the DOM reader missed (a name element that is the whole entry): HKUST Chung
            ptxt_d = re.sub(r'\s+', ' ', kit.lpev.text(school, src) or '')
            row_d, _vd = kit.lpev.cap(school, src)
            for c_ in (numbered_dept_entry_cells(ptxt_d) if row_d else []):
                if any(DEPT_DATE_ENTRY_RX.match(e.get('desc') or '') and names.match_one(e['name'], c_['name']) for e in ext):
                    continue
                ext.append(dict(han_card_item(dict(name=c_['name'], head=dept_roster_head(ptxt_d, c_['pos']) or '', desc=c_['desc'], quote=c_['quote'], role=None, alumni=False), row_d, names, held),
                                han_card=None, flags=[], role='member'))
        except (KeyError, ValueError, TypeError):
            pass
        try:   # <section><h3>Name</h3><p>role<br>year</p></section> cards (MIT Hunter's people.html)
            h_card = row_d.get('content') if row_d else None
            try:
                h_card = zlib.decompress(h_card)
            except Exception:  # noqa: BLE001 - stored uncompressed
                pass
            for c_ in (section_card_cells(h_card.decode('utf-8', 'ignore')) if h_card else []):
                if any(names.fold(e['name']) == names.fold(c_['name']) for e in ext):
                    continue
                ext.append(dict(han_card_item(dict(name=c_['name'], head='Alumni' if c_['alumni'] else 'Current Members', desc=' '.join(c_['lines']), quote=c_['quote'], role=None, alumni=c_['alumni']), row_d, names, held),
                                han_card=None, flags=[], role='member', card_override=dict(role=c_['role'], years=c_['years'], alumni=c_['alumni'])))
        except (KeyError, ValueError, TypeError):
            pass
        try:   # 'Given Family, Nick (MPhil student ...)' entries the DOM reader dropped: HKUST Cheung
            for c_ in (nick_student_cells(ptxt_d) if row_d else []):
                if any(set(names.fold(e['name']).split()) <= set(names.fold(c_['name']).split()) and len(e['name'].split()) >= 2 for e in ext):   # the DOM reader has the person (a regex name may carry the previous entry's tail: 'Prof Shuai Wang Xiaohan Zhong')
                    continue
                ext.append(dict(han_card_item(dict(name=c_['name'], head='Current Students', desc=c_['desc'], quote=c_['quote'], role=None, alumni=False), row_d, names, held),
                                han_card=None, flags=[], role='member'))
        except (KeyError, ValueError, TypeError):
            pass
        try:   # a Han roster table '年级 姓名 类别 导师' whose adviser cell names this PI (Tsinghua 杨家海's nmgroup xsgl page)
            for c_ in (han_adviser_table_cells(ptxt_d, pi) if row_d else []):
                if any(names.fold(e['name']) == names.fold(c_['name']) for e in ext):
                    continue
                ext.append(dict(han_card_item(dict(name=c_['name'], head=c_['head'], desc=c_['desc'], quote=c_['quote'], role=None, alumni=False), row_d, names, held),
                                han_card=None, flags=[], role='member', card_override=dict(role=c_['role'], years=c_['years'], alumni=False)))
        except (KeyError, ValueError, TypeError):
            pass
        try:   # 'Name PhD Student' cards (role after the name) the DOM reader dropped: HKUST Hai Zhang
            for c_ in (name_then_role_cells(ptxt_d) if row_d else []):
                if any(names.fold(e['name']) == names.fold(c_['name']) for e in ext):
                    continue
                ext.append(dict(han_card_item(dict(name=c_['name'], head='Current Members', desc=c_['role_label'], quote=c_['quote'], role=None, alumni=False), row_d, names, held),
                                han_card=None, flags=[], role='member'))
        except (KeyError, ValueError, TypeError):
            pass
        for c_ in hc_:
            if names.fold(c_['name']) in have_:
                continue
            if not row_:
                continue
            ext.append(han_card_item(c_, row_, names, held))
        for x in ext:
            x['name'] = strip_program_label(x['name'])
            x['name'], x['desc'] = clean_roster_name(x['name'], x.get('desc'))
            x['desc'] = trim_merged_since_entry(x['desc'])
            x['head'] = clean_entry_head(x.get('head'))
            fn = names.fold(x['name'])
            x['is_cap'] = is_cap
            x['src'] = src
            apply_template_reader(kit, school, src, x, html_cache)
            x['alumni'] = bool(x.get('alumni') or (x['head'] and kit.autom.ALUMNI_RX.search(x['head']))
                               or src in plan.get('alumni_pages', ()) or (orig is not None and any(
                                   orig.replace('http://', 'https://').rstrip('/') == unwayback(a).replace('http://', 'https://').rstrip('/')
                                   for a in plan.get('alumni_pages', ()))))
            if not x['alumni'] and ENTRY_AS_HEAD_RX.match((x.get('head') or '').split(' > ')[-1]):
                try:
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    has_alum_ = bool(re.search(r'\b(?:alumni|alumnae|graduated|former)\b', text_cache[src] or '', re.I))
                except (KeyError, ValueError):
                    has_alum_ = False
            else:
                has_alum_ = False
            if has_alum_:
                x['alumni'] = True   # a list whose entries read 'Name Ph.D., University' on a page with an Alumni section: the entries are alumni, their degree is the destination
            if not x['alumni'] and caps_heading_is_past(kit, school, src, x['name'], text_cache):
                x['alumni'] = True  # an all-caps 'PAST ...' / 'FORMER ...' heading the extractor's section did not follow
            x['under_people_heading'] = bool(x['head'] and kit.autom.HEADWORD.search(x['head']))
            if x.get('han_card'):
                x['under_people_heading'] = True   # \u535a\u58eb\u751f / \u7855\u58eb\u751f / \u672c\u79d1\u751f headings are people headings the Latin HEADWORD does not know
            x['single_token'] = len(names.parse(x['name'])['tokens']) < 2
            if x['single_token'] and x.get('under_people_heading') and x.get('role') in ('phd', 'masters', 'postdoc', 'undergraduate', 'visiting') and plausible_under_student_heading(x['name']) \
                    and re.fullmatch(r'[\u4e00-\u9fff]{2,4}', x['name'] or ''):
                x['single_token'] = False   # a lone Han name listed under a student heading (SJTU faculty-platform lists) is a full name: Han names are one token to the Latin parser
            if fn in yrs:
                x['years'], x['years_basis'] = yrs[fn], 'reviewer'
            else:
                x['years'], x['years_basis'] = entry_years(x.get('desc'), x.get('head'))
                if ALUMNI_TABLE_ROW.match(x.get('desc') or ''):
                    x['alumni'] = True
                if not x['years'] and DEGREE_BRACKET_ENTRY_RX.match(x.get('desc') or ''):
                    try:
                        if src not in text_cache:
                            text_cache[src] = kit.lpev.text(school, src)
                        ty_ = thesis_entry_year(text_cache[src], x['name'], x.get('desc'))
                    except (KeyError, ValueError):
                        ty_ = None
                    if ty_:
                        x['years'], x['years_basis'] = [None, ty_], 'stated_in_entry'
                if entry_years_end_the_stay(x['years'], x['years_basis']) and not (x['years'] == [None, 2026] and not PLACEMENT_RX.search((x.get('desc') or '')[:260])):
                    # a degree year equal to this year in a current-student list is an expected graduation, not an end (SJTU rounds 2-3); a placement after it ('NTU PhD 2026 Senior Researcher @ Apple') is an alumnus
                    x['alumni'] = True  # '(PhD 2024, co-advised with ...)' on a current page: the entry itself says the stay ended (UChicago stage 6, round 1)
            x['role'], x['role_basis'] = entry_role(x.get('desc'), x.get('head'), kit.autom._role)
            if x['role'] is None and not x['years'] and re.match(r'^\W{0,3}Current position\b', x.get('desc') or ''):   # HKUST Shen's alumni: the degree and dates sit on lines after 'Current position' / 'Thesis title'
                try:
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    de_ = own_school_degree_entry(text_cache[src], x['name'], school_names_rx(school))
                except (KeyError, ValueError):
                    de_ = None
                if de_:
                    x['role'], x['role_basis'] = de_[0], 'entry'
                    x['years'], x['years_basis'] = de_[1], 'stated_in_entry'
                    x['quote'] = de_[2]
            ps_ = phd_postdoc_split(x.get('desc'))
            if ps_:   # '(Ph.D. 2022, Post-Doc 2022-2023)': the PhD stay ends 2022; the postdoc stay is a second row of the same person
                x['years'], x['years_basis'] = ps_[0], 'stated_in_entry'
                x['role'], x['role_basis'] = 'phd', 'entry'
                x['also'] = dict(role='postdoc', years=ps_[1])
            lr_ = label_role(x.get('desc'), x.get('head'))
            if x['role'] in (None, 'member') and not lr_ and not x.get('han_card'):
                lr_ = role_if_none(x.get('desc'), x.get('head'))
            if not lr_ and re.match(r'^\W{0,3}Current position:', x.get('desc') or '') and x.get('name'):
                try:   # the extractor cut the card's descriptor before the stay's own role line: read the page text after the name
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    qk_ = text_cache[src].find(x['name'])
                    lr_ = label_role(text_cache[src][qk_ + len(x['name']):qk_ + len(x['name']) + 400].strip(), x.get('head')) if qk_ >= 0 else None
                except (KeyError, ValueError):
                    pass
            if lr_ and not x.get('han_card'):
                x['role'], x['role_basis'] = lr_, 'entry'
            if x.get('name') and not (x.get('quote') or '').startswith(x['name']):
                try:
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    localize_quote(x, text_cache[src])
                except (KeyError, ValueError):
                    pass
            if x.get('han_card'):   # a Han member card states role (label), entry year (NN\u7ea7) and alumni (heading) itself
                hc = x['han_card']
                x['role'], x['role_basis'] = (hc['role'], 'entry') if hc['role'] else (None, 'none')
                x['years'], x['years_basis'] = (None, 'none') if hc['year'] is None else ([hc['year'], None], 'stated_in_entry')
                x['alumni'] = hc['alumni']
                x['single_token'] = False
            co_ = x.get('card_override')
            if co_:   # a section card states role, stay and alumni itself
                x['role'], x['role_basis'] = co_['role'], 'entry'
                x['years'], x['years_basis'] = (co_['years'], 'stated_in_entry') if co_['years'] else (None, 'none')
                x['alumni'] = co_['alumni']
                if re.fullmatch(r'[\u4e00-\u9fff\u00b7]{2,4}', x['name'] or ''):
                    x['single_token'] = False   # a Han full name read from a structured cell (a table row, a card) is one token to the Latin parser, not a first name only
            mc_ = mcards_.get(fn)
            if mc_:
                apply_member_card(x, mc_, kit.autom._role)
            if (x['role'] in (None, 'member') or (x.get('role_basis') == 'section_heading' and re.search(r'[\u00b7\u2022]\s*Y\d+\s*$', x.get('head') or ''))) and x.get('name') and not x['alumni']:   # (a chip-order card: the previous card's 'Ph.D. \u00b7 Y2' became the heading, the name's own label follows it) the label may follow the name on the page while the card's desc is empty ('ZL Zhuo Li Master \u00b7 Y3 ...'): Tsinghua round 1
                try:
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    pt_ = text_cache[src]
                    qj = pt_.find(x['name'])
                    tail_ = pt_[qj + len(x['name']):qj + len(x['name']) + 40].strip() if qj >= 0 else ''
                    fr_ = role_fallback(tail_) if re.match(r'^\W{0,3}(?:master|ph\.?\s?d)\b', tail_, re.I) else None
                    if fr_:
                        x['role'], x['role_basis'] = fr_, 'entry'
                except (KeyError, ValueError):
                    pass
            if not x['years'] and x.get('name') and not x['alumni']:   # 'Ke Fan \u6a0a\u73c2 Since 2022 Fall': the entry's own 'Since YYYY' follows the name on the page while the card's desc is empty (SJTU dmcv roster)
                try:
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    pt2_ = text_cache[src]
                    qj2 = pt2_.find(x['name'])
                    tl2 = pt2_[qj2 + len(x['name']):qj2 + len(x['name']) + 50] if qj2 >= 0 else ''
                    sn2 = re.match(r'^\s*(?:[\u4e00-\u9fff\u00b7]{2,4}\s*)?since\s+(?:(?:spring|summer|fall|autumn|winter)\s+)?((?:19|20)\d\d)\b', tl2, re.I)
                    if sn2:
                        x['years'], x['years_basis'] = [int(sn2.group(1)), None], 'stated_in_entry'
                except (KeyError, ValueError):
                    pass
            if x.get('role_basis') == 'section_heading' and x.get('name') and not x['alumni'] and x['role'] in ('phd', 'masters', 'undergraduate'):
                try:   # a bare role heading right before the first name of its list ('Master Haoran Wang 王浩然 Since 2024 Fall') outranks the chain's earlier heading (SJTU dmcv)
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    pt4_ = text_cache[src]
                    qj4 = pt4_.find(x['name'])
                    rh4_ = role_from_preceding_heading(pt4_[max(0, qj4 - 14):qj4 + len(x['name'])]) if qj4 > 0 else None
                    if rh4_ and rh4_ != x['role']:
                        x['role'] = rh4_
                except (KeyError, ValueError):
                    pass
            if x['role'] in (None, 'member') and x.get('name') and not x['alumni']:   # the role heading sits in the page text before the roster while the extractor's heading chain lost it ('Ph.D Student roster updated: ... Ke Fan'): SJTU dmcv
                try:
                    if src not in text_cache:
                        text_cache[src] = kit.lpev.text(school, src)
                    pt3_ = text_cache[src]
                    qj3 = pt3_.find(x['name'])
                    if qj3 > 0:
                        rh_ = role_from_preceding_heading(pt3_[max(0, qj3 - 2500):qj3 + len(x['name'])])   # the name itself closes the window: a bare 'Master' heading directly before the first name of its list reads (SJTU dmcv Haoran Wang)
                        if rh_:
                            x['role'], x['role_basis'] = rh_, 'section_heading'
                except (KeyError, ValueError):
                    pass
            if fn in roles_:
                x['role'], x['role_basis'] = roles_[fn], 'reviewer'
            if SD.visiting(ctx_decisions(school), pi, x['name']):
                x['role'], x['role_basis'] = 'visiting', 'reviewer'   # decided `visiting` for this lab (student-decisions.json, R-STU-17)
            if src not in coadv:
                coadv[src] = coadvisers(kit, school, src)
                inst_[src] = page_institution(kit, school, src)
            flagged = [f for f in x['flags'] if f != 'weak-quote']
            why = None
            if inst_.get(src):
                why, x['detail'] = 'site_at_other_institution', f"the page's header names {inst_[src]}, not this school"
            elif CREDIT_RX.search(x.get('quote') or '') or CREDIT_RX.search((x.get('desc') or '')[:60]):
                why, x['detail'] = 'name_unresolved', 'site credit or footer'
            elif fn not in keep and any(names.match_one(x['name'], pn_) for pn_ in plan.get('pi_names') or ()):
                why, x['detail'] = 'not_a_student', 'the PI himself or herself is never a row of the lab'
            elif x.get('han_card') and not x['han_card']['member']:
                why, x['detail'] = 'not_a_student', 'a card that never names this school (a research assistant of another university, or a joint entry with another institute): the page must tie it to the school'
            elif fn not in keep and incoming_entry(x.get('desc'), x.get('quote')):
                why, x['detail'] = 'not_a_student', 'an incoming / admitted-for-a-future-year entry is not a member yet'
            elif fn not in keep and joint_other_institute_entry(x.get('desc'), x.get('quote'), school):
                why, x['detail'] = 'not_a_student', 'a joint / co-supervised entry with another institute: not placed in this lab unless the page ties it to the PI'
            elif fn not in keep and admin_staff_entry(x.get('head'), x.get('desc'), x.get('quote')):
                why, x['detail'] = 'not_a_student', 'administrative staff (a contact-block or staff entry), not a lab member'
            elif fn not in keep and (pn := prose_nonmember(x['name'], x.get('desc'), x.get('quote'))):
                why, x['detail'] = 'not_a_student', pn
            elif fn not in keep and auto_plan and collaborator_list_before(text_cache.get(src) if src in text_cache else _page_text(kit, school, src, text_cache), x['name']):
                why, x['detail'] = 'not_in_people_section', 'a list of students the PI collaborated with or sat on committees for (a colon-ended lead sentence), not advisees'
            elif fn not in keep and (sy := page_stale_footer(kit, school, src, text_cache)):
                why, x['detail'] = 'undated_cannot_place', f"the page's footer is dated {sy} (before 2016): an old page, its current list is pre-window"
            elif auto_plan and fn not in keep and (nonmember := nonmember_candidate(x.get('name'), x.get('head'), school)):
                why, x['detail'] = nonmember
            elif any(names.match_one(x['name'], c) for c in coadv[src]):
                why, x['detail'] = 'not_a_student', 'named as a co-adviser (joint with / co-advised with)'
            elif auto_plan and not x['alumni'] and x['role'] != 'visiting' and (m_el := (ELSEWHERE_RX.search((x.get('desc') or '')[:220]) or DEGREE_AT_RX.search((x.get('desc') or '')[:120]))) and \
                    not re.search(school_names_rx(school), m_el.group(1)):
                why, x['detail'] = 'at_previous_school', f"the entry places the person at {m_el.group(1)}"
            elif re.search(r'\brotation', (x.get('head') or '') + ' ' + (x.get('desc') or '')[:60], re.I):
                why, x['detail'] = 'not_a_student', 'rotation student'
            elif re.search(r'\bfaculty\b|vice[- ]chancellor|\bdean\b|professors?\b', x.get('head') or '', re.I) and \
                    not ALUMNI_RX.search(x.get('head') or '') and \
                    not re.match(r'^\W{0,3}(?:ph\.?\s?d|m\.?\s?sc?\b|master|bachelor|undergrad|visitor|intern|postdoc|research\s+(?:assistant|associate|engineer))', x.get('desc') or '', re.I) and \
                    not OWN_STUDENT_ROLE_RX.search((x.get('desc') or '')[:60]) and \
                    not BARE_DEGREE_LABEL_RX.match((x.get('desc') or '').strip()):   # a member whose own entry states a student role under the PI's title heading ('ZJU100 Young Professor') is a member (ZJU \u9648\u660e\u5e05)
                why, x['detail'] = 'not_a_student', 'listed under a faculty heading'
            elif re.search(r'high[- ]school', (x.get('head') or '') + ' ' + (x.get('desc') or '')[:60], re.I):
                why, x['detail'] = 'not_a_student', 'high-school outreach student'
            elif auto_plan and not DEPT_DATE_ENTRY_RX.match(x.get('desc') or '') and not (STUDENT_HEAD.search(x.get('head') or '') or
                                    (not homepage_people and (x['under_people_heading'] or x.get('qkind') == 'name+role')) or
                                    (BARE_DEGREE_LABEL_RX.match((x.get('desc') or '').strip()) and not NOT_MEMBER_HEAD.search(x.get('head') or ''))):   # 'Eli Brock EECS PhD' under a bare 'Group' heading (Sojoudi): the entry's own degree label is the member cue
                why = 'not_in_people_section'  # on a homepage, names in the bio prose are collaborators and mentors
            elif auto_plan and plan.get('shared_page') and not re.search(r'\b' + re.escape(fold(family(pi))) + r'\b', fold((x.get('desc') or '')[:200])):
                why, x['detail'] = 'shared_page_no_adviser', f"a people page shared by {plan['shared_page']} labs; the entry does not name this PI"
            elif auto_plan and not plan.get('shared_page') and not DEGREE_BRACKET_ENTRY_RX.match(x.get('desc') or '') and not (AWARD_SENTENCE_RX.search((x.get('desc') or '')[:160]) or AWARD_SENTENCE_RX.search(x.get('head') or '')) and (re.search(r'\b' + re.escape(fold(family(pi))) + r'\b', fold((x.get('desc') or '')[:160])) or
                                re.search(r'[“"]|\b(proceedings|conference|journal|workshop|arxiv|ICASSP|Interspeech|ACL|EMNLP|NeurIPS|'
                                          r'ICML|CVPR|pp\.)\b', (x.get('desc') or '')[:160])):
                why, x['detail'] = 'not_in_people_section', 'a byline or citation, not a member entry'
            elif auto_plan and not x.get('han_card') and not DEPT_DATE_ENTRY_RX.match(x.get('desc') or '') and not (homepage_people and (re.match(r'^\W{0,3}(?:ph\.?\s?d|m\.?\s?sc?\b|master|bachelor|undergrad|visitor|intern|postdoc|research\s+(?:assistant|associate|engineer))', x.get('desc') or '', re.I) or OWN_STUDENT_ROLE_RX.search((x.get('desc') or '')[:60]) or BARE_DEGREE_LABEL_RX.match((x.get('desc') or '').strip())) and not NOT_MEMBER_HEAD.search(x.get('head') or '')) and ((not (HOMEPAGE_HEAD if homepage_people else STRICT_HEAD).search(x.get('head') or '') and not BARE_DEGREE_LABEL_RX.match((x.get('desc') or '').strip())) or
                                NOT_MEMBER_HEAD.search(x.get('head') or '') and not (x.get('role') in ('masters', 'phd', 'undergraduate') and re.search(r'(?i)\b(?:under)?graduate\b', x.get('head') or ''))):   # a student-level prize chain ('2021 Neukom Undergraduate Research Prize Winner > Thesis: ...') lists the lab's students (Georgia Tech Bo Zhu)
                why, x['detail'] = 'not_in_people_section', f"section '{(x.get('head') or '')[:60]}' is not a member list"
            elif auto_plan and not x.get('han_card') and not x.get('card_override') and ((not plausible(kit, x['name']) and not (x.get('under_people_heading') and x.get('role') in ('phd', 'masters', 'postdoc', 'undergraduate', 'visiting') and not plan.get('shared_page') and plausible_under_student_heading(x['name'])) and not ((DEPT_DATE_ENTRY_RX.match(x.get('desc') or '') or DEGREE_BRACKET_ENTRY_RX.match(x.get('desc') or '')) and len(x['name'].split()) >= 2)) or re.match(r'^[A-Z]\.\s', x['name']) or
                                all(t.isupper() and len(t) <= 4 for t in x['name'].split())):
                why, x['detail'] = 'name_unresolved', 'not a plausible full person name (automatic plan)'
            elif fn in drop or any(names.match_one(x['name'], d) for d in plan.get('drop', [])):
                why = 'reviewer_excluded'
            elif flagged and fn not in keep:
                why = 'outside_2016_2026' if flagged == ['pre-2016'] else 'not_a_student'
            elif (drop_heads and x['head'] and drop_heads.search(x['head'])) or \
                    (plan.get('drop_desc') and re.search(plan['drop_desc'], x['desc'][:80])) or \
                    (only_heads and not (x['head'] and only_heads.search(x['head']))):
                why = 'reviewer_excluded'
            elif is_cap and not x['under_people_heading']:
                why = 'not_in_people_section'
            x['why'] = why
            cands.append(x)
    # the same person listed twice on a page (SJTU round 6/7): an incoming entry anywhere makes every entry of that person not a member yet; a person who is a current
    # graduate student in one list is not also an alumnus-undergraduate of the same page (Haolan Zhang under 'Undergraduate Students')
    for x in cands:
        if x['role'] == 'phd' and x.get('role_basis') == 'section_heading' and not x['why']:
            try:
                if x['src'] not in text_cache:
                    text_cache[x['src']] = kit.lpev.text(school, x['src'])
                if nearer_nonphd_heading(text_cache[x['src']], x['name'], x.get('head')) and not DEPT_DATE_ENTRY_RX.match(x.get('desc') or ''):
                    x['role'], x['role_basis'] = None, 'withheld_heading_conflict'
            except (KeyError, ValueError):
                pass
    inc_names = [x['name'] for x in cands if incoming_entry(x.get('desc'), x.get('quote'))]
    cur_grad = [x for x in cands if x['role'] in ('phd', 'masters') and not x['alumni'] and not x['why']]
    for x in cands:
        if x['why'] or x['role'] == 'visiting':
            continue
        if inc_names and any(names.match_one(x['name'], n) for n in inc_names):
            x['why'], x['detail'] = 'not_a_student', 'the same person is listed as an incoming student (a future year): not a member yet'
        elif x['alumni'] and x['role'] == 'undergraduate' and any(c is not x and names.match_one(x['name'], c['name']) for c in cur_grad):
            x['why'], x['detail'] = 'not_a_student', 'the same person is listed as a current graduate student on this page'
    start = plan.get('pi_start')
    page_alumni = {}
    for x in cands:
        if x['alumni'] and x['years'] and x['years'][1]:
            page_alumni[x.get('capture_url')] = max(page_alumni.get(x.get('capture_url'), 0), int(x['years'][1]))
    for x in cands:
        if x['why']:
            continue
        fn = names.fold(x['name'])
        ys = x['years']
        if start and start >= 2010 and x['role'] == 'phd' and ys and ys[1] and ys[1] <= start + 4 and not (ys[0] and ys[0] >= start) and fn not in keep:   # a STATED start in or after the arrival year is a member (Zhou's 2021-2025 PhDs), only a bare finish year is 'begun before'
            x['why'], x['detail'] = 'at_previous_school', f"PhD finished {ys[1]}, within 4 years of the PI's arrival ({start}): begun before it"
            continue
        last = (ys[1] if ys[1] is not None else ys[0]) if ys else None
        end_ = plan.get('pi_end')
        if end_ and fn not in keep and (not ys or (ys[0] or last or 0) > end_):
            x['why'], x['detail'] = 'after_pi_left', (f"the PI left the school in {end_}; " +
                                                      ('undated: cannot place before the move' if not ys else f'dated from {ys[0] or last}'))
            continue
        if auto_plan and start and start >= 2010 and ys and ys[0] and ys[0] < start and fn not in keep:
            x['why'], x['detail'] = 'at_previous_school', f"began {ys[0]}, before the PI's arrival ({start})"
            continue
        if plan.get('prior_reviewed') and not ys and not current_marker(x) and fn not in keep:
            x['why'], x['detail'] = 'undated_cannot_place', 'undated, not marked current, and not kept by the school\'s own reviewed pass'
            continue
        destination = re.match(r'^\W{0,3}[-–—]\s*\S', x.get('desc') or '') or \
            re.search(r'\b(now|currently) (at|a|an|with)\b|→|->|\bposition:|\bcurrent(ly)?:|\bnext:', (x.get('desc') or '')[:100], re.I)
        # labs older than the window (coordinator, 2026-10-31): an undated name is an addition only with an explicit current
        # marker in its own entry or its own section heading - 'current', 'Nth-year', 'candidate', an expected graduation year
        # (a stated year makes the entry dated). The old path for names on a 2025-26 page without a later job is gone: it
        # caused membership errors at Berkeley, CMU and Princeton. strict_removed marks the names that path used to admit.
        if auto_plan and (start is None or start < 2014) and not ys and fn not in keep and not current_marker(x):
            cap_y = int(re.search(r'/web/(\d{4})', x.get('capture_url') or '/web/2026').group(1))
            x['why'], x['detail'] = 'undated_cannot_place', (f"an undated entry of a lab older than the window (PI from {start or 'before 2016'}) "
                                                             "without a current marker in its entry or section heading"
                                                             + ('; it names a later position' if destination else ''))
            x['strict_removed'] = bool(cap_y >= 2025 and not destination and not x['alumni'])
            continue
        if fn not in keep and not ys and current_position_list(x.get('head')):
            x['why'], x['detail'] = 'undated_alumni_cannot_place', "a name in the alumni job column ('Current Position'), undated"
            continue
        if fn not in keep and not ys and not x['alumni'] and stale_list(x, page_alumni):
            x['why'], x['detail'] = 'undated_cannot_place', ('R-LAB-02: the page lists dated alumni only up to ' + str(page_alumni.get(x.get('capture_url')))
                                                             + ', long before its capture: its undated current list is an old list')
            continue
        if fn not in keep and x.get('years') and x['years'][0] and x['years'][0] > 2026:
            x['why'], x['detail'] = 'not_a_student', f"the entry's start ({x['years'][0]}) is after the capture year: an incoming student, not a member yet"
            continue
        if fn not in keep and not thesis_dated_entry(x) and pub_item_head(x.get('head')):
            x['why'], x['detail'] = 'not_a_student', 'listed under a book / patent / publications heading: a byline name, not a member'
            continue
        if fn not in keep and x.get('role') != 'visiting' and (lo_ := leading_other_institution(x.get('desc'), school)):
            x['why'], x['detail'] = 'site_at_other_institution', f"the entry's first clause places the person at {lo_}, and nothing ties them to this school"
            continue
        if fn not in keep and YEAR_ONLY_ENTRY_RX.match(x.get('desc') or '') and x.get('src'):
            try:
                if x['src'] not in text_cache:
                    text_cache[x['src']] = kit.lpev.text(school, x['src'])
                if other_pis_on_page(school, pi, text_cache[x['src']]) >= 2 and ALUMNI_HEAD_RX.search(x.get('head') or ''):
                    x['why'], x['detail'] = 'shared_page_no_adviser', 'a year-only entry on a page that names several PIs of the school: no per-row adviser, so not this PI\'s member (CMU round 9: dig.cmu.edu/team)'
                    continue
            except (KeyError, ValueError):
                pass
        if fn not in keep and primary_adviser_other(x.get('desc'), x.get('quote'), pi):
            x['why'], x['detail'] = 'not_a_student', 'the entry names another professor as its primary advisor / supervisor (no co- / joint wording): that professor\'s student'
            continue
        if x.get('src') not in text_cache and ',' in (x.get('quote') or ''):
            try:
                text_cache[x['src']] = kit.lpev.text(school, x['src'])
            except (KeyError, ValueError):
                pass
        if fn not in keep and not thesis_dated_entry(x) and author_list_item(x.get('quote'), text_cache.get(x.get('src')) or ''):
            x['why'], x['detail'] = 'not_a_student', 'a run of personal names followed by a paper title or venue: a reference byline, not a roster'
            continue
        if fn not in keep and advised_by_other(x.get('desc'), x.get('quote'), pi):
            x['why'], x['detail'] = 'at_previous_school', 'R-LAB-03: the entry names its own adviser, and the PI is not one of them'
            continue
        if fn not in keep and not x['alumni'] and other_institution_entry(x.get('desc'), x.get('quote'), school):   # on an alumni list a trailing 'Master Student, HKUST' is the DESTINATION after the lab, not where the person was (ZJU Kai Bu's list)
            x['why'], x['detail'] = 'at_previous_school', 'the entry places the person at another institution (\'@<University>\' or \'at <University>\' in the descriptor)'
            continue
        if fn not in keep and x['alumni'] and foreign_degree_entry(x.get('desc'), school):
            x['why'], x['detail'] = 'at_previous_school', "the entry's own degree label (Sc.M. / Sc.B.) is one this school does not confer: the PI's lab at a previous institution"
            continue
        if fn not in keep and (oh_ := other_institution_heading(x.get('head'), school)):
            x['why'], x['detail'] = 'at_previous_school', f'the entry sits under a heading that places the list at {oh_}, not at this school (a PI who moved in the window keeps the previous institution\'s students on the page)'
            continue
        if fn not in keep and talk_item(x.get('head'), x.get('quote')):
            x['why'], x['detail'] = 'not_a_student', 'the entry is a CV line (a talk, keynote or award), not a roster entry'
            continue
        if fn not in keep and not thesis_dated_entry(x) and publication_item(x.get('head'), x.get('desc'), x.get('quote')):
            x['why'], x['detail'] = 'not_a_student', 'the entry is inside a publication list (a paper coauthor), not a roster entry'
            continue
        if fn not in keep and not thesis_dated_entry(x) and citation_fragment_item(x.get('quote'), x.get('desc')):
            x['why'], x['detail'] = 'not_a_student', 'the quote opens on a closing bracket: the tail of a reference line (a venue place, a paper author), not a roster entry'
            continue
        if fn not in keep and not thesis_dated_entry(x) and byline_item(x.get('quote')):
            x['why'], x['detail'] = 'not_a_student', 'the entry is an author byline (a name and a comma), not a roster entry'
            continue
        if fn not in keep and news_item(x.get('quote') or x.get('desc') or ''):
            x['why'], x['detail'] = 'not_a_student', 'the entry is a dated news sentence, not a roster entry'
            continue
        if fn not in keep and moved_in_alumnus(start, ys, x['alumni'], destination):
            x['why'], x['detail'] = 'at_previous_school', (f"undated alumnus / entry naming a later position on the page of a PI who arrived in {start}: it may be an advisee of the previous institution, "
                                                           "so it cannot be placed at this school")
            continue
        if start and start >= WINDOW[0] and last == start and fn not in keep and not (ys and ys[0] == start and ys[1] is None and not x['alumni']):  # R-PAP-13's transition year, for people (an OPEN range from the arrival year, '(PhD student, since 2026)' under 'Current:', is a current member of this lab, not a dated stay: HKUST Zhou)
            x['why'], x['detail'] = 'at_previous_school', f"dated only to the PI's arrival year ({start}): cannot place at this school"
            continue
        if plan.get('min_last_year') and ys and ys[1] is not None and ys[1] < plan['min_last_year']:
            x['why'] = 'at_previous_school'
        elif plan.get('require_years') and not ys and fn not in keep:
            x['why'] = 'undated_cannot_place'
        elif fn not in keep:
            seen = any(c['is_cap'] and not c['alumni'] and not c['why'] and names.match_one(c['name'], x['name']) for c in cands)
            x['why'] = student_reason(dict(x, seen_current_2016=seen), start, plan.get('alumni_ok'))
    return cands, unreadable


def typo_pair(names, a, b):
    """One lab, same first name, family names of 4+ letters one transposition or letter apart ('Mikio Aio' / 'Mikio Aoi')."""
    import difflib
    pa, pb = names.parse(a)['tokens'], names.parse(b)['tokens']
    if len(pa) < 2 or len(pb) < 2 or names.compact(pa[0]) != names.compact(pb[0]):
        return False
    fa, fb = names.compact(pa[-1]), names.compact(pb[-1])
    return min(len(fa), len(fb)) >= 3 and fa != fb and sorted(fa) == sorted(fb) or \
        (min(len(fa), len(fb)) >= 5 and difflib.SequenceMatcher(None, fa, fb).ratio() >= 0.8)


def src_recency(r):
    """Sort key: a live page first, then Wayback captures by timestamp."""
    m = re.search(r'/web/(\d{8,14})', r.get('capture_url') or '')
    return '99999999' if not r.get('is_cap') and not m else (m.group(1) if m else '0')


def page_key(r):
    """The page a candidate row came from, without the Wayback prefix, scheme, www and :80."""
    u = unwayback(r.get('capture_url') or r.get('url') or '')
    return re.sub(r'^https?://(?:www\.)?', '', u).rstrip('/').lower()


def newest_capture_per_page(rows):
    """{page_key: newest src_recency} over the fresh (not prior-evidence) rows: the live capture, else the latest Wayback capture, of each page."""
    out = {}
    for r in rows:
        if not r['kept']:
            k = page_key(r)
            out[k] = max(out.get(k, ''), src_recency(r))
    return out


def deciding_rows(g, newest):
    """(rows, older_only) of one person's group. The rows read off the NEWEST capture of their page decide current vs alumni, role and years (an older capture, or a prior-evidence row whose capture
    is older, never outranks a newer one: MIT Zhao's stale 2022 capture vs the 2026 one). When the person is on no newest capture, the group's own rows stand and older_only is True."""
    fresh = [r for r in g if not r['kept'] and src_recency(r) == newest.get(page_key(r))]
    if fresh:
        return fresh, False
    return g, any(not r['kept'] and src_recency(r) != newest.get(page_key(r)) for r in g)


def group_people(names, rows):
    """Rows of one lab grouped by person (names.match_one within the lab; R-HIER-03: never across labs)."""
    groups = []
    for r in rows:
        g = next((g for g in groups if any(names.match_one(r['name'], o['name']) or typo_pair(names, r['name'], o['name']) for o in g)), None)
        if g is None:
            groups.append([r])
        else:
            g.append(r)
    return groups


STUDENT_REASON_ORDER = ('genuinely_missing', 'evidence_not_in_build', 'dropped_by_review', 'site_at_other_institution', 'shared_page_no_adviser', 'after_pi_left', 'at_previous_school', 'outside_2016_2026',
                        'undated_alumni_cannot_place', 'undated_cannot_place', 'not_in_people_section', 'reviewer_excluded',
                        'not_a_student', 'name_unresolved')


def current_capture_point(row, capture):
    """An explicit current section dates membership only to its exact original capture."""
    if row.get('alumni') or row.get('years') or ALUMNI_HEAD_RX.search(row.get('head') or '') or not current_marker(row):
        return None
    if not row.get('sha256') or capture.get('sha256') != row['sha256'] or capture.get('status') != 200:
        return None
    archive_url = capture.get('capture_url') or ''
    archived = re.match(r'https?://web\.archive\.org/web/(\d{4})\d{0,10}(?:[a-z]{2}_)?/https?://', archive_url)
    if archive_url and not archived:
        return None   # Archive capture dates never fall back to the later retrieval year.
    observed = archived.group(1) if archived else str(capture.get('fetched_at') or '')[:4]
    if not re.fullmatch(r'20\d\d', observed):
        return None
    year = int(observed)
    return [year, year] if WINDOW[0] <= year <= WINDOW[1] else None


def audit_students(kit, ctx, p, lab, plan, auto_plan=False):
    """The students section of one lab's audit record, and proposed student additions."""
    school, pi = ctx['school'], p['pi']
    names = kit.names
    bs = build_students(ctx, pi)
    held = [n for _, ns, _ in bs for n in ns]
    sec = dict(page_status=None, pages=[], listed_current=[], listed_alumni=[], matched_in_build=0, missing_from_build=[],
               extra_in_build_not_on_page=0, reason_code=None, reason=None)
    adds = []
    if lab['status'] == 'none_found' and lab['reason_code'] != 'pi_homepage_only_no_lab_site':
        sec.update(page_status='no_lab_page', reason_code='no_lab_page', reason='no lab page or homepage: nothing to audit')
        return sec, adds
    cands, unreadable = pm_candidates(kit, school, pi, dict(plan, pi_start=pi_start_year(p), pi_end=pi_left_year(p), pi_names=[n for n in (p.get('names') or []) if len(n.split()) >= 2 or re.search(r'[\u4e00-\u9fff]{2,}', n)] + [pi]), held) if plan else ([], [])
    prior = ctx['prior'].get(pi) or {}
    ev_rows = list(prior.get('students') or [])
    sec['pages'] = sorted({c['src'] for c in cands} | {r.get('capture_url') or r['url'] for r in ev_rows})
    if not cands and not ev_rows:
        why = 'no_people_section'
        if unreadable:
            why = 'page_not_captured'
        sec.update(page_status=why, reason_code=why,
                   reason=('the lab page lists no students or members' if why == 'no_people_section' else
                           'the people page has no stored capture: ' + '; '.join(u for u, _ in unreadable)[:300]))
        return sec, adds
    sec['page_status'] = 'audited'
    rows = []
    for r in ev_rows:
        rows.append(dict(name=r['name'], role=r.get('role'), years=r.get('years'), quote=r.get('quote'), url=r['url'],
                         capture_url=r.get('capture_url'), sha256=r['sha256'], kept=True,
                         alumni=bool(ALUMNI_RX.search(r.get('note') or '')), why=None, aliases=r.get('aliases') or []))
    for c in cands:
        rows.append(dict(name=c['name'], also=c.get('also'), role=c['role'], years=c['years'], quote=c['quote'], url=c['url'], capture_url=c.get('capture_url'),
                         sha256=c['sha256'], kept=False, alumni=c['alumni'], why=c['why'], head=c.get('head'), desc=c.get('desc'),
                         is_cap=c['is_cap'], detail=c.get('detail'), role_basis=c.get('role_basis'), years_basis=c.get('years_basis'),
                         strict_removed=c.get('strict_removed')))
    drops = {(x.get('pi'), x.get('student')) for x in corrections(school) if x.get('action') == 'drop'}
    matched_build = set()
    newest = newest_capture_per_page(rows)
    for g_all in group_people(names, rows):
        g, older_only = deciding_rows(g_all, newest)   # the NEWEST capture of a page decides current / alumni / role / years; an older capture only adds a name the newest lacks, as a former member
        nm = g[0]['name']
        alln = [r['name'] for r in g] + [a for r in g for a in r.get('aliases') or []]
        hit = None
        for n in alln:
            h, kind = names.match(n, held)
            if h and kind != 'first-name-only':
                hit = (h, kind)
                break
        alumni = all(r['alumni'] for r in g)
        ys = [y for r in g for y in (r.get('years') or []) if y]
        item = dict(name=nm, role=next((r['role'] for r in g if r.get('role')), None), years=[min(ys), max(ys)] if ys else None)
        (sec['listed_alumni'] if alumni else sec['listed_current']).append(item)
        if hit:
            sec['matched_in_build'] += 1
            matched_build.add(next(i for i, (_, ns, _) in enumerate(bs) if hit[0] in ns))
            continue
        kept = [r for r in g_all if r['kept']]
        ok_ = sorted((r for r in g if not r['why']), key=src_recency, reverse=True)  # the live page, else the newest capture
        best = (ok_[0] if ok_ else g[0]) if not older_only else (next((r for r in g if r['kept']), None) or (ok_[0] if ok_ else g[0]))
        if older_only and not best['kept'] and not best['why']:
            # listed only on an OLDER capture of a page whose newest capture lacks the person: a former member, never current; without a stated end year there is no dated range to add
            best = dict(best, alumni=True)
            ye_ = best.get('years') or [None, None]
            if not ye_[1] or (ye_[1] and not best.get('years_basis') == 'stated_in_entry'):
                best = dict(best, why='undated_cannot_place', detail='listed as a member only on an older capture of the page; the newest capture does not list the person, and the entry states no end year to date the stay')
        if kept:
            slug = re.sub('[^a-z0-9]+', '-', fold(nm)).strip('-')
            rc = 'dropped_by_review' if any(x[0] == pi and str(x[1] or '').endswith(':' + slug) for x in drops) else 'evidence_not_in_build'
        elif not any(r['why'] for r in g) or any(not r['why'] for r in g):
            rc = 'genuinely_missing'
        else:
            rc = min((r['why'] for r in g), key=lambda w: STUDENT_REASON_ORDER.index(w) if w in STUDENT_REASON_ORDER else 99)
        if older_only and rc == 'genuinely_missing' and best.get('why'):
            rc = best['why']
        if rc == 'genuinely_missing' and best.get('role') == 'postdoc':
            rc = 'not_a_student'
        miss = dict(name=nm, role=best.get('role'), years=item['years'], quote=best.get('quote'), url=best.get('capture_url') or best['url'],
                    sha256=best['sha256'], reason_code=rc)
        if best.get('head'):
            miss['section'] = best['head']
        det = (best.get('detail') if older_only and best.get('why') else None) or next((r.get('detail') for r in g if r.get('detail')), None)
        if det:
            miss['detail'] = det
        if rc == 'undated_cannot_place' and any(r.get('strict_removed') for r in g):
            miss['strict_current_rule'] = True  # admitted before the 2026-10-31 stricter rule
        sec['missing_from_build'].append(miss)
        if rc == 'genuinely_missing':
            years, ybasis = best.get('years'), best.get('years_basis') or 'none'
            if not years:  # a date another capture of the same person states
                dated = [r for r in ok_ if r.get('years')]
                if dated:
                    years, ybasis = dated[0]['years'], dated[0].get('years_basis') or 'stated_in_entry'
            nm_c, role_c = clean_parenthetical_name(nm)
            if nm_c != nm:
                nm = nm_c
                if role_c and (best.get('role') in (None, 'member', 'other', 'postdoc', 'phd') or (role_c == 'visiting' and best.get('role') != 'postdoc')):
                    best = dict(best, role=role_c, role_basis='entry_parenthetical')
            if role_c in ('phd', 'masters') and best.get('role') == 'undergraduate' and best.get('alumni'):
                # 'Haolan Zhang\uff08Ph.D, SJTU) 2023' under an 'Undergraduate Students' alumni heading: the bracket says he is now a graduate student here; the heading
                # describes where he came from (SJTU round 6, \u9a6c\u53f6\u6db5's page)
                best = dict(best, role=role_c, role_basis='entry_parenthetical', alumni=False)
                if years:
                    years = [years[1] or years[0], None]
            if best.get('role') in (None, 'member'):
                q_ = best.get('quote') or ''
                j_ = q_.find(nm.split()[0]) if nm else -1
                rm_ = re.search(r'\b(undergraduate|master|ph\.?\s?d|graduate)s?\s+students?\s+who\b[^.]{0,80}$', q_[:j_] if j_ > 0 else '', re.I)
                if rm_:   # 'Undergraduate Students who have worked with me for more than 1 year Qian Cao Zhuoyan Chen': a lead-in sentence that names the role (SJTU round 6)
                    k_ = rm_.group(1).lower()
                    best = dict(best, role='undergraduate' if k_.startswith('under') else 'masters' if k_.startswith('master') else 'phd' if k_.startswith('ph') else 'phd', role_basis='entry')
            if SD.excluded(ctx_decisions(school), pi, nm):
                miss['reason_code'], miss['detail'] = 'reviewer_excluded', 'decided not / unclear for this lab (student-decisions.json)'
                continue
            if SD.visiting(ctx_decisions(school), pi, nm):
                best = dict(best, role='visiting', role_basis='reviewer')
            dr_ = degree_role(nm, best)
            if dr_:
                best = dict(best, role=dr_, role_basis='entry')
            best, years, ybasis = round3_role_years(nm, best, years, ybasis, page_text_of(kit, school, best))
            why_ = (not_a_member_context(kit, school, nm, best) or page_lacks_pi(kit, school, p, best, (lab.get('urls') or {}).get('lab_site')) or page_pi_elsewhere(kit, school, p, best) or names_another_adviser(p, best) or round2_member_guard(school, p, nm, best, page_text=lambda b=best: page_text_of(kit, school, b))
                    or repair_reason(kit, school, nm, dict(best, years=years), pi_start_year(p), p.get('pi')))
            if why_:  # a Stanford Profiles reader / program listing, or a name in a citation (Stanford round 1, 2026-11-01)
                miss['reason_code'], miss['detail'] = why_
                continue
            if not years:
                try:
                    captured, _ = kit.lpev.cap(school, best.get('capture_url') or best['sha256'])
                    point = current_capture_point(best, captured)
                except (KeyError, ValueError):
                    point = None
                lu_ = page_last_updated_year(page_text_of(kit, school, best))
                if point and lu_ and point[0] - lu_ > 2:
                    point = None   # 'This site was last updated 07/10/17': a stale page does not date a current stay to its capture year
                if point and appointed_in(p, point[0]):
                    years, ybasis = point, 'capture_year_current'
            try:  # the evidence check the build's lab-page rows pass: the quote is verbatim on the stored capture and names the person
                row = kit.lpev.M(school, nm, 'member', years,
                                 best.get('capture_url') or best['sha256'], quote=best['quote'],
                                 note=f"lab-page audit {TODAY}; section: {best.get('head')}")
            except (ValueError, KeyError) as e:
                miss['reason_code'] = 'name_unresolved'
                miss['note'] = f'quote check failed: {str(e)[:120]}'
                continue
            # alumni: the best (newest) capture's reading; an older capture that listed the person as current must not keep a graduate 'current'
            row.update(pi=pi, alumni=bool(best.get('alumni', alumni)), rule='LP-STU-01', auto=True, pi_first_year=pi_start_year(p),
                       role=best.get('role') if best.get('role') in ROLE_OK else None, role_basis=best.get('role_basis') or 'none',
                       years=years, years_basis=ybasis if years else 'none')
            adds.append(row)
    sec['extra_in_build_not_on_page'] = len(bs) - len(matched_build)
    by = collections.Counter(m['reason_code'] for m in sec['missing_from_build'])
    if by.get('genuinely_missing'):
        sec.update(reason_code='gaps_proposed', reason=f"{by['genuinely_missing']} listed members missing from the build, proposed as additions")
    elif sec['missing_from_build']:
        sec.update(reason_code='all_missing_explained', reason='; '.join(f'{k}: {v}' for k, v in by.most_common()))
    else:
        sec.update(reason_code='complete', reason='every listed member is in the build')
    return sec, adds


# ---------------------------------------------------------------- papers
EXTERNAL_INDEX = re.compile(r'dblp|google scholar|scholar\.google|semantic scholar|orcid|links? (?:to )?(?:his|her|their)? ?(?:dblp|scholar)', re.I)
REVIEWED_NONPAPER_KINDS = {'thesis', 'invited_talk', 'administrative_report', 'edited_volume',
                         'software', 'meeting_abstract', 'workshop_proposal', 'reference_entry'}


def paper_sources(ctx, p, lab, plan):
    """Pubs pages ({pubs_page, spec, years}) and manual entries (lpev.P dicts) of a lab plan."""
    pages, manual = [], []
    for x in plan.get('pubs') or []:
        if isinstance(x, dict) and x.get('pubs_page'):
            pages.append(x)
        elif isinstance(x, dict) and x.get('title'):
            manual.append(x)
    return pages, manual


def reviewed_external_index(kit, prior, pages):
    """Exclude one whole document reviewed as no list or external indexes."""
    review = (prior or {}).get('publication_section_review') or {}
    if review.get('disposition') not in ('external_index_only', 'no_publications_list'):
        return pages, False
    if (review.get('whole_source_read') is not True
            or not all(isinstance(review.get(k), str) and review[k].strip()
                       for k in ('url', 'reviewed_by', 'reviewed_on'))
            or not re.fullmatch(r'[0-9a-f]{64}', str(review.get('sha256') or ''))):
        raise ValueError('External-index review requires the complete original source binding')
    datetime.date.fromisoformat(review['reviewed_on'])
    original, _ = kit.stored(review['url'])
    if not original or original.get('sha256') != review['sha256']:
        raise ValueError('External-index source changed; review must be reopened')
    kept = []
    for page in pages:
        src = page['pubs_page']
        if unwayback(src).split('#', 1)[0] == unwayback(review['url']).split('#', 1)[0]:
            captured, _ = kit.stored(src)
            if not captured or captured.get('sha256') != review['sha256']:
                raise ValueError('External-index source changed; review must be reopened')
        else:
            kept.append(page)
    return kept, review['disposition'] == 'external_index_only'


def reviewed_publication_references(kit, prior, pages, index):
    """Keep untitled paper links as references, with exact-source dispositions.

    A link label such as 'Paper' is not a scholarly title. Whole-page reviews
    bind every such anchor in order, and retain unresolved references without
    manufacturing titles or adding them to the scientific paper proposals.
    """
    from bs4 import BeautifulSoup
    from urllib.parse import unquote, urljoin

    def identifiers(uri):
        uri = unquote(uri or '')
        host = (urlsplit(uri).hostname or '').lower()
        keys = set()
        if host.endswith('ieee.org'):
            match = re.search(r'(?:/document/|[?&]arnumber=)(\d+)', uri)
            if match:
                keys.add(('ieee', match[1].lstrip('0')))
        if host.endswith(('sciencedirect.com', 'elsevier.com')):
            match = re.search(r'/(?:pii|PII)/([^/?#]+)', uri)
            if match:
                keys.add(('pii', match[1].upper()))
        match = re.search(r'10\.\d{4,9}/[^\s?#]+', uri)
        if match:
            keys.add(('doi', ndoi(re.sub(r'/(?:abstract|full|pdf)/?$', '', match[0], flags=re.I))))
        match = ARXIV_RX.search(uri)
        if match:
            keys.add(('doi', '10.48550/arxiv.' + next(g for g in match.groups() if g)))
        if host.endswith(('ncbi.nlm.nih.gov', 'ebi.ac.uk')):
            match = re.search(r'(?:/pubmed/|pubmed\.ncbi\.nlm\.nih\.gov/)(\d+)', uri)
            if match:
                keys.add(('pubmed', match[1]))
            match = re.search(r'\bPMC\d+\b', uri)
            if match:
                keys.add(('pmcid', match[0]))
        return keys
    review = (prior or {}).get('publication_reference_review')
    if not review:
        return pages, []
    if (review.get('whole_source_read') is not True
            or not all(isinstance(review.get(k), str) and review[k].strip()
                       for k in ('url', 'reviewed_by', 'reviewed_on'))
            or not re.fullmatch(r'[0-9a-f]{64}', str(review.get('sha256') or ''))
            or not isinstance(review.get('entries'), list) or not review['entries']):
        raise ValueError('Reference review requires the complete original source binding')
    datetime.date.fromisoformat(review['reviewed_on'])
    original, _ = kit.stored(review['url'])
    if not original or original.get('sha256') != review['sha256']:
        raise ValueError('Reference source changed; review must be reopened')
    soup = BeautifulSoup(kit.lpcap.decode(original['content']), 'html.parser')
    anchors = [(a.get('href'), kit.lpcap.collapse(a.get_text(' ', strip=True)))
               for a in soup.find_all('a', href=True)
               if kit.lpcap.collapse(a.get_text(' ', strip=True)) in ('Paper', 'Invited Paper')]
    entries = copy.deepcopy(review['entries'])
    if ([(r.get('literal_href'), r.get('link_label')) for r in entries] != anchors
            or [r.get('source_index') for r in entries] != list(range(len(anchors)))):
        raise ValueError('Reference review must bind every source anchor in order')
    kept, found = [], False
    for page in pages:
        if unwayback(page['pubs_page']).split('#', 1)[0] == unwayback(review['url']).split('#', 1)[0]:
            captured, _ = kit.stored(page['pubs_page'])
            if not captured or captured.get('sha256') != review['sha256']:
                raise ValueError('Reference source changed; review must be reopened')
            found = True
        else:
            kept.append(page)
    if not found:
        raise ValueError('Reference review does not bind a configured publication page')
    for row in entries:
        if row.get('url') != urljoin(original['url'], row['literal_href']) or not row.get('reason'):
            raise ValueError('Reference URL or disposition reason is missing')
        proofs = row.get('metadata_proofs') or []
        facts, conversions = [], []
        def fact(title, doi, years, keys=()):
            title = BeautifulSoup(title or '', 'html.parser').get_text(' ', strip=True)
            facts.append(dict(title=norm_title(title), doi=ndoi(doi),
                              identifiers=set(keys) | ({('doi', ndoi(doi))} if doi else set()),
                              years={int(y) for y in years if type(y) is int or (isinstance(y, str) and y.isdigit())}))
        for proof in proofs:
            if proof.get('kind') == 'owned_dblp_dump_record':
                if proof.get('artifact_slot') != 'dblp-dump-persons-school.json.gz':
                    raise ValueError('Unknown owned DBLP proof artifact')
                artifact = P.data(proof['artifact_slot'], kit.school)
                if hashlib.sha256(artifact.read_bytes()).hexdigest() != proof.get('artifact_sha256'):
                    raise ValueError('Owned DBLP artifact changed')
                records = read(artifact).get('persons', {}).get(proof.get('person_id'), {}).get('pubs') or []
                matches = [r for r in records if r.get('key') == proof.get('record_key')]
                if (len(matches) != 1 or proof.get('url') != 'https://dblp.org/rec/' + str(proof.get('record_key'))
                        or hashlib.sha256(json.dumps(matches[0], sort_keys=True, separators=(',', ':'),
                                                     ensure_ascii=False).encode()).hexdigest() != proof.get('sha256')):
                    raise ValueError('Owned DBLP record proof changed')
                record = matches[0]
                slug = re.search(r'/paper/\d+-(.+)\.pdf$', row['url'])
                if not slug or norm_title(slug[1].replace('-', ' ')) != norm_title(record.get('title')):
                    raise ValueError('Owned DBLP title does not bind the original reference slug')
                fact(record.get('title'), next(iter(record.get('dois') or []), None), [record.get('year')])
            elif proof.get('kind') not in (None, 'retained_metadata_response'):
                raise ValueError('Unknown reference metadata proof kind')
            else:
                retained, _ = kit.stored(proof.get('url'))
                if (not retained or retained.get('status') != 200
                        or retained.get('sha256') != proof.get('sha256')):
                    raise ValueError('Reference metadata proof is missing or changed')
                try:
                    data = json.loads(kit.lpcap.decode(retained['content']))
                except (ValueError, TypeError):
                    raise ValueError('Reference metadata must retain its structured original') from None
                # Only publication fields on one actual record count. Search
                # echoes, cited references and indexing dates are not evidence.
                message = data.get('message') or {}
                if isinstance(message, dict) and message.get('title'):
                    years = [parts[0] for key in ('published', 'published-print', 'published-online', 'issued')
                             for parts in (message.get(key) or {}).get('date-parts') or [] if parts]
                    keys = set()
                    for uri in ([(message.get('resource') or {}).get('primary', {}).get('URL')]
                                + [link.get('URL') for link in message.get('link') or []]):
                        keys |= identifiers(uri)
                    for alternate in message.get('alternative-id') or []:
                        if isinstance(alternate, str) and re.fullmatch(r'S?\d{14,20}', alternate, re.I):
                            keys.add(('pii', alternate.upper()))
                    for title in message['title']:
                        fact(title, message.get('DOI'), years, keys)
                attributes = (data.get('data') or {}).get('attributes') or {}
                for title in attributes.get('titles') or []:
                    fact(title.get('title'), attributes.get('doi'), [attributes.get('publicationYear')])
                for record in (data.get('resultList') or {}).get('result') or []:
                    if record.get('source') == 'MED' and record.get('id'):
                        fact(record.get('title'), record.get('doi'), [record.get('pubYear')], {('pubmed', record['id'])})
                for record in data.get('records') or []:
                    if record.get('pmcid') and record.get('doi'):
                        conversions.append((record['pmcid'], ndoi(record['doi'])))
        required_ids = identifiers(row['url'])
        for f in facts:
            f['identifiers'].update(('pmcid', pmcid) for pmcid, doi in conversions if f['doi'] == doi)
        if proofs and not any(f['title'] and f['title'] == norm_title(row.get('title'))
                              and (not row.get('doi') or f['doi'] == ndoi(row['doi']))
                              and (not required_ids or bool(required_ids & f['identifiers']))
                              and f['years'] and set(row.get('years') or []) == f['years'] for f in facts):
            raise ValueError('Reference facts do not match the retained metadata')
        disposition = row.get('disposition')
        if disposition == 'matched_existing_native_paper':
            matches = row.get('native_matches') or []
            if not proofs or not any((ndoi(m.get('doi')) == ndoi(row.get('doi'))
                                      and ndoi(m.get('doi')) in index.doi if m.get('doi') else False)
                                     or (bool(norm_title(m.get('title')))
                                         and norm_title(m['title']) == norm_title(row.get('title'))
                                         and norm_title(m['title']) in index.title) for m in matches):
                raise ValueError('Reviewed reference no longer matches an exact native paper')
        elif disposition == 'outside_publication_window':
            years = row.get('years')
            if (not proofs or not isinstance(years, list) or not years
                    or any(type(y) is not int or not 1000 <= y <= 2999 or WINDOW[0] <= y <= WINDOW[1] for y in years)):
                raise ValueError('Outside-window reference requires retained dated metadata')
        elif disposition == 'unresolved_metadata':
            if not isinstance(row.get('attempts'), list) or not row['attempts']:
                raise ValueError('Unresolved reference requires actual access outcomes')
            for attempt in row['attempts']:
                if (not isinstance(attempt, dict) or not isinstance(attempt.get('url'), str)
                        or urlsplit(attempt['url']).scheme not in ('http', 'https')
                        or not ((type(attempt.get('status')) is int and 100 <= attempt['status'] <= 599)
                                or (isinstance(attempt.get('error'), str) and attempt['error'].strip()))):
                    raise ValueError('Reference attempt requires an actual URL and access outcome')
                if attempt.get('status') == 200:
                    retained, _ = kit.stored(attempt['url'])
                    if (not retained or not re.fullmatch(r'[0-9a-f]{64}', str(attempt.get('sha256') or ''))
                            or retained.get('sha256') != attempt['sha256']):
                        raise ValueError('Successful reference lookup must retain the actual response')
        else:
            raise ValueError('Unknown reviewed reference disposition')
    return kept, entries


def audit_key(pi, e):
    return hashlib.sha1(f"{pi}|{norm_title(e.get('title'))}|{e.get('year')}".encode()).hexdigest()[:16]


def collect_papers(kit, ctx, p, lab, plan):
    """(papers section without reasons for unresolved entries, entries) of one lab. Every entry: title, year, venue, links,
    url, capture_url, sha256, quote, in_window, match (how), audit_key."""
    pi = p['pi']
    sec = dict(pubs_page_status=None, pages=[], listed=0, in_window_2016_2026=0, matched_in_lab_papers=0, missing=[],
               reason_code=None, reason=None)
    if lab['status'] == 'none_found' and lab['reason_code'] != 'pi_homepage_only_no_lab_site':
        sec.update(pubs_page_status='no_lab_page', reason_code='no_lab_page', reason='no lab page or homepage')
        return sec, []
    pages, manual = paper_sources(ctx, p, lab, plan)
    pages, external_review = reviewed_external_index(kit, ctx['prior'].get(pi), pages)
    idx = PaperIndex(ctx['lab_papers'].get(pi) or [])
    pages, references = reviewed_publication_references(kit, ctx['prior'].get(pi), pages, idx)
    if references:
        sec['references'] = references
        sec['pages'].append(dict(url=ctx['prior'][pi]['publication_reference_review']['url'],
                                 sha256=ctx['prior'][pi]['publication_reference_review']['sha256'],
                                 entries=len(references), entry_kind='reviewed_untitled_references'))
        for row in references:
            if row['disposition'] != 'matched_existing_native_paper':
                sec['missing'].append(dict(reference_url=row['url'], source_index=row['source_index'],
                                           reason_code=('outside_window' if row['disposition'] == 'outside_publication_window'
                                                        else 'unresolved_metadata'), detail=row['reason']))
    if not pages and not manual and not references:
        notes = (ctx['prior'].get(pi) or {}).get('notes') or plan.get('notes') or ''
        if ((ctx['prior'].get(pi) or {}).get('publication_section_review') or {}).get('disposition') == 'no_publications_list':
            notes = ''  # The exact-document review supersedes an older free-text classification.
        st = 'external_index_only' if external_review or re.search(r'no (separate )?publications? (page|list)[^.]*(dblp|scholar)|links? (to )?(dblp|google scholar)|'
                                                 r'(dblp|scholar)[^.]*instead', notes, re.I) else 'no_pubs_page'
        sec.update(pubs_page_status=st, reason_code=st,
                   reason=('the site points to DBLP / Google Scholar instead of listing papers' if st == 'external_index_only'
                           else 'the lab page has no publications list'))
        return sec, []
    ents, seen, bad = [], set(), []
    for pg in pages:
        try:
            r, es = kit.pubx.extract(ctx['school'], pg['pubs_page'], pg.get('spec') or {})
        except KeyError as e:
            bad.append(('page_not_captured', pg['pubs_page'], str(e)[:160]))
            continue
        except Exception as e:  # noqa: BLE001 (a page the extractor cannot read)
            bad.append(('page_unparseable', pg['pubs_page'], repr(e)[:160]))
            continue
        if not es and pg.get('prior_url'):
            es = [dict(title=x.get('title'), year=x.get('year'), venue=x.get('venue'), links=x.get('links') or [],
                       quote=x.get('quote'), from_prior_parse=True) for x in prior_rows_for(ctx, pi, pg['prior_url'])]
        if not es:
            bad.append(('page_unparseable', pg['pubs_page'], 'no entries extracted'))
            continue
        sec['pages'].append(dict(url=r['url'], capture_url=r.get('capture_url'), sha256=r['sha256'], entries=len(es), spec=pg.get('spec') or {}))
        for e in es:
            e.update(url=r['url'], capture_url=r.get('capture_url'), sha256=r['sha256'])
            ents.append(e)
    source_nonpapers = []
    for m in manual:
        entry = dict(title=m['title'], year=m.get('year'), venue=m.get('venue'), links=m.get('links') or [], quote=m.get('quote'),
                     url=m.get('url'), capture_url=m.get('capture_url'), sha256=m.get('sha256'))
        if m.get('excluded_kind'):
            # Only the trusted, original-bound manual plan carries these
            # decisions. Extracted remote data cannot suppress a paper.
            source_nonpapers.append(dict(entry, excluded_kind=m['excluded_kind'],
                                         exclusion_reason=m['exclusion_reason'], exclusion_quote=m['exclusion_quote']))
            sec['missing'].append(dict(entry, reason_code='not_a_paper', listing_kind=m['excluded_kind'],
                                       detail=m['exclusion_reason'], exclusion_quote=m['exclusion_quote']))
        else:
            ents.append(entry)
    if source_nonpapers:
        sec['reviewed_nonpaper_observations'] = source_nonpapers
    out = []
    for e in ents:
        k = norm_title(e['title'])
        if not k:
            continue
        if k in seen:
            sec.setdefault('duplicate_listing_observations', []).append(dict(e, disposition='duplicate_normalized_title'))
            continue
        seen.add(k)
        y = e.get('year')
        e['in_window'] = bool(y and WINDOW[0] <= int(y) <= WINDOW[1])
        how, row = idx.match(e)
        e['match'] = how
        e['matched_work'] = (row or {}).get('atlasWorkId') or (row or {}).get('work')
        e['audit_key'] = audit_key(pi, e)
        out.append(e)
    sec['listed'] = len(out) + len(references) + len(source_nonpapers)
    sec['in_window_2016_2026'] = sum(e['in_window'] for e in out) + sum(
        bool(e.get('year') and WINDOW[0] <= e['year'] <= WINDOW[1]) for e in source_nonpapers)
    reference_matches = sum(r['disposition'] == 'matched_existing_native_paper' for r in references)
    sec['in_window_2016_2026'] += reference_matches
    sec['matched_in_lab_papers'] = sum(1 for e in out if e['in_window'] and e['match']) + reference_matches
    sec['matched_outside_window'] = sum(1 for e in out if not e['in_window'] and e['match'])
    if bad:
        sec['page_problems'] = [dict(status=a, url=b, detail=c) for a, b, c in bad]
    sec['pubs_page_status'] = 'audited' if sec['pages'] or manual else (bad[0][0] if bad else 'no_pubs_page')
    return sec, out


AUTHOR_TAIL = re.compile(r"[\s.,;:]+(?:[A-Z][\w'’.-]*\s){1,3}[A-Z][\w'’-]*(?:\s*\*)?(?:\s*,\s*(?:and\s+)?(?:[A-Z][\w'’.-]*\s){1,3}[A-Z][\w'’-]*\*?)+.*$")
AUTHOR_ONLY = re.compile(r"^[A-Z][\w'’-]+, [A-Z][\w.]*(?: [A-Z]\.?)?$")


def clean_listed_title(title, p):
    """(title, how): a listed title with the byline run into it ('Reasoning about physical interactions with object-centric
    models Michael Janner, Sergey Levine, William T Free...') loses the byline when the cut-off part names the PI or holds
    three or more names; a title that is only an author ('Freeman, Joshua T') is marked for the arXiv title (how
    'author_only'); else (title, None)."""
    t = title or ''
    if AUTHOR_ONLY.match(t.strip()):
        return t, 'author_only'
    m = AUTHOR_TAIL.search(t)
    if m and m.start() >= 20:
        tail = fold(m.group(0))
        if any(fold(family(n)) in tail for n in [p['pi']] + list(p.get('names') or [])) or tail.count(',') >= 2:
            return t[:m.start()].rstrip(' .,;:'), 'author_tail_cut'
    return t, None


def arxiv_titles(ids):
    """{arXiv id: title} from the local arXiv OAI-PMH index labpage_recover reads (one pass; only when needed)."""
    import labpage_recover as LR
    want, out = set(ids), {}
    if not want:
        return out
    for f in sorted(LR.ARXIV_OAI.glob('*.jsonl.gz')):
        for line in gzip.decompress(f.read_bytes()).decode().splitlines():
            if line and any(i in line[:40] for i in want):
                a = json.loads(line)
                if a['id'] in want:
                    out[a['id']] = re.sub(r'\s+', ' ', a['title']).strip()
        if len(out) == len(want):
            break
    return out


def cached_title_pages(adds, school):
    """Read original, hash-bound first pages only; metadata verification never fetches.

    A private overlay may reuse its main checkout's retained recovery evidence.
    The PDF SHA, rather than its URL or latest metadata, selects the page.
    """
    wanted = {(a.get('evidence') or {}).get('pdf_sha256') for a in adds} - {None}
    if not wanted:
        return {}
    roots = [P.CODE]
    if P.overlay_main() is not None:
        roots.append(P.overlay_main())
    pages = {}
    for root in roots:
        paths = [P.data('labpage-recover.sqlite', school, root=root),
                 P.data('labpage-audit-recover', school, root=root) / 'hierarchy' / school / 'labpage-recover.sqlite']  # route-ok: private flat recovery root
        for path in paths:
            if not path.is_file():
                continue
            con = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
            try:
                if not con.execute("select 1 from sqlite_master where type='table' and name='pdfs'").fetchone():
                    continue
                for sha, body in con.execute("select pdf_sha256, page1 from pdfs where status='ok'"):
                    if sha in wanted and sha not in pages and body:
                        pages[sha] = zlib.decompress(body).decode()
            finally:
                con.close()
    return pages


def fix_titles_from_arxiv(adds, school=None, pages=None):
    """Prefer a title literally verified on the admitted original PDF to index metadata.

    arXiv's OAI title can describe another version (UW NormAd / LONGQAEVAL).
    A substantive owned citation must not be overwritten merely for lacking an
    OpenAlex ID. Author-only/BibTeX fragments can still use the index fallback.
    """
    pages = cached_title_pages(adds, school) if pages is None and school else (pages or {})
    need = [a for a in adds if a.get('arxiv') and (a.get('title_basis') == 'author_only' or not (a.get('evidence') or {}).get('oa'))]
    got = arxiv_titles({a['arxiv'] for a in need})
    for a in need:
        evidence = a.get('evidence') or {}
        text = pages.get(evidence.get('pdf_sha256'), '')
        head = re.split(r'\babstract\b', text[:5000], maxsplit=1, flags=re.I)[0]
        listing = evidence.get('labpage') or {}
        candidates = [clean_title_byline(t, a.get('byline') or (), listing.get('quote'))  # a glued byline also 'verifies' on page 1
                      for t in (a.get('title'), a.get('listed_title'), listing.get('listed_title'))]
        verified = max((t for t in candidates if t and len(norm_title(t)) >= 20 and norm_title(t) in norm_title(head)),
                       key=lambda t: len(norm_title(t)), default=None)
        indexed = got.get(a['arxiv'])
        if verified and indexed and norm_title(indexed).startswith(norm_title(verified)) and norm_title(indexed) in norm_title(head):
            verified = indexed   # Preserve a substantive subtitle verified on the same original PDF, beyond a truncated citation.
        if verified:
            if verified != a.get('title'):
                a['previous_metadata_title'] = a.get('title')
            a['title'], a['title_basis'] = verified, 'page1_verified_title'
            continue
        t = got.get(a['arxiv'])
        indexed_on_page = t and text and norm_title(t) in norm_title(head)
        fallback = a.get('title_basis') == 'author_only' or re.match(r'^\s*@(?:inproceedings|article|book)\s*\{', a.get('title') or '', re.I)
        if t and (indexed_on_page or fallback):
            a.setdefault('listed_title', a.get('title'))
            a['title'], a['title_basis'] = t, 'arxiv_oai'
        elif a.get('title_basis') == 'author_only':
            a['flags'] = list(a.get('flags') or []) + ['title_is_an_author_name']
    return adds


def apply_paper_metadata_reviews(rows, reviews, pages):
    """Replay independently read version titles against the same retained PDF.

    Exact PI/key, PDF URL/hash, literal title quote and reviewer are required.
    These corrections change metadata, never authorship or appointment admission.
    """
    by_key = {}
    for review in reviews:
        key = (review.get('pi'), review.get('key'))
        if key in by_key:
            raise ValueError('Duplicate paper metadata review: ' + str(key))
        by_key[key] = review
    for row in rows:
        review = by_key.get((row.get('pi'), row.get('key')))
        if not review:
            continue
        source, original = review.get('evidence') or {}, row.get('evidence') or {}
        title, quote, sha = review.get('primary_title'), source.get('quote'), source.get('pdf_sha256')
        text = pages.get(sha, '')
        if (review.get('decision') != 'correct_to_exact_represented_source_title'
                or not review.get('reviewed_by') or not review.get('reviewed_on')
                or not title or not quote or not re.fullmatch(r'[0-9a-f]{64}', sha or '')
                or sha != original.get('pdf_sha256') or source.get('url') != original.get('url')
                or ' '.join(quote.split()) not in ' '.join(text.split())
                or norm_title(title) not in norm_title(quote)):
            raise ValueError('Unverifiable paper metadata review: ' + str((row.get('pi'), row.get('key'))))
        row['title'], row['title_basis'] = title, 'reviewed_primary_version'
        row.setdefault('evidence', {})['title_metadata_review'] = copy.deepcopy(review)
    return rows


REPOSITORY_DOI = re.compile(r'^10\.5281/zenodo\.|^10\.6084/m9\.figshare|^10\.17605/osf\.io|^10\.5061/dryad')
ABSTRACT_CODE_TITLE = re.compile(r'^(?:[A-Z]{1,2}\d{1,3}(?:\.\d+)*\.|(?!(?:19|20)\d\d\s)\d{3,4})\s+\S')  # '0689 Automated ...', 'S72. FUNCTIONAL ...': a meeting abstract's number
TALK_TITLE = re.compile(r'\((?:keynote|invited talk|invited|tutorial|panel|talk|abstract|poster|extended abstract)\)\s*$|^keynote\s*:', re.I)
AOM_ABSTRACT_DOI = re.compile(r'^10\.5465/ambpp\.|^10\.5194/egusphere-egu|^10\.1093/schbul/sb[a-z]+\d+\.\d+|^10\.1093/sleep/zs[a-z]+\d+\.\d+|^10\.1093/ofid/of[a-z]{2}\d+\.\d+')  # meeting abstracts (R-PAP-19): Academy of Management Proceedings, EGU General Assembly (egusphere-egu), Schizophrenia Bulletin supplements (EPFL round 1), Open Forum Infectious Diseases IDWeek supplements (Rice round 1; articles are ofad123, abstracts ofad500.1787)


def addition_not_a_paper(row):
    """Why a recovered row is not a paper: tools/pihier/papers.not_a_paper (R-PAP-17/18/19/22) on its title, venue and DOI,
    and what that rule reads from the OpenAlex type, which a recovered row does not carry: a repository record (Zenodo,
    figshare, OSF, Dryad DOI), a title marked as a keynote, talk, poster or abstract, an Academy of Management meeting
    abstract. None for a paper."""
    from pihier.papers import not_a_paper
    t, d = str(row.get('title') or ''), ndoi(row.get('doi'))
    why = not_a_paper(dict(title=t, venue=row.get('venue'), doi=d, byline=row.get('byline') or [], type=row.get('type')))
    if why:
        return why
    if REPOSITORY_DOI.search(d):
        return 'repository_record'
    if TALK_TITLE.search(t) or ABSTRACT_CODE_TITLE.search(t):
        return 'talk_or_abstract_title'
    if AOM_ABSTRACT_DOI.search(d):
        return 'meeting_abstract:doi'
    return None


def recover_dir(school):
    return P.data('labpage-audit-recover', school)


def recover_verdicts(school):
    """{audit_key: (status, junk reason, accepted row or None)} from the shadow recovery store."""
    db = recover_dir(school) / 'hierarchy' / school / 'labpage-recover.sqlite'  # route-ok: the recovery's private root is flat
    if not db.exists():
        return {}
    c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    acc = {(pi, k): json.loads(r) for pi, k, r in c.execute('select pi, key, row from accepted')}
    out = {}
    for pi, key, status, reason, row in c.execute('select pi, key, status, reason, row from rows'):
        try:
            r = json.loads(row)
        except (TypeError, ValueError):
            continue
        ak = r.get('audit_key')
        if ak:
            out[ak] = (status, reason, acc.get((pi, key.split(':', 2)[0] + ':' + key.split(':', 2)[1]) if key.count(':') >= 2 else (pi, key)))
    c.close()
    return out



def _page_text(kit, school, src, cache):
    try:
        if src not in cache:
            cache[src] = kit.lpev.text(school, src)
        return cache[src]
    except (KeyError, ValueError):
        return ''


def page_stale_footer(kit, school, src, cache):
    """The pre-2016 footer year of a people page (stale_footer_year), read from the stored page text; None when unreadable or current."""
    try:
        if src not in cache:
            cache[src] = kit.lpev.text(school, src)
    except (KeyError, ValueError):
        return None
    m = re.search(r'/web/(\d{4})', src or '')
    return stale_footer_year(cache[src], int(m.group(1)) if m else None)


def caps_heading_is_past(kit, school, src, name, cache):
    """True when the closest ALL-CAPS heading before the name on the page text says PAST / FORMER / ALUMNI (Berkeley round 2,
    2026-10-31: Sastry's 'PAST POST-DOCTORAL RESEARCHERS' names were read under the 'CURRENT POST-DOCTORAL RESEARCHERS'
    section). Only a heading in capitals counts, so a name in prose is never moved."""
    try:
        if src not in cache:
            cache[src] = kit.lpev.text(school, src)
        t = cache[src]
    except (KeyError, ValueError):
        return False
    j = t.find(name)
    if j < 0:
        return False
    last = None
    for m in re.finditer(r'\b(?:CURRENT|PRESENT|PAST|FORMER|PREVIOUS|ALUMNI|ALUMNAE)\b(?: [A-Z][A-Z\-/&,]*){1,6}', t[:j]):
        last = m
    return bool(last and last.group(0).split()[0] in ('PAST', 'FORMER', 'PREVIOUS', 'ALUMNI', 'ALUMNAE'))


WEAK_PROFILE_LABEL = re.compile(r"Doctoral Dissertation Reader|Reader \(AC\)|\(Program\)|Program Advisor|Major Advisor|Orals Evaluator")
CITATION_CONTEXT = re.compile(r"\bpp\.\s*\d|\bPDF\s*\||\bView details for\b|\bProceedings of\b|\bTrans\. on\b|(?i:\bbibtex\b)|\bSupplemental\b|\bproject page\b|\[Link\]|\b(?:Journal|Transactions|Review|Letters|Conference) (?:on|of|in)\b[^.]{0,80}\((?:19|20)\d\d\)")


ADMIN_DESC = re.compile(r"\b(?:Secretary|Administrative\s+(?:Assistant|Specialist|Associate|Staff)|Group\s+Administrator|Office\s+Manager|Executive\s+Assistant)\b", re.I)
AFFILIATE_DESC = re.compile(r"^\W{0,3}(?:Research\s+|Senior\s+)?(?:Affiliate|Partner|Collaborator|Consulting\s+Professor|Adjunct)\b", re.I)
PROF_TITLE_DESC = re.compile(r"^\W{0,3}(?:\(\s*)?(?:consulting|courtesy|adjunct|emeritus|clinical)\s+(?:associate\s+|assistant\s+|full\s+)?(?:professor|faculty|lecturer)\b|^\W{0,3}(?:Professor|Associate Professor|Assistant Professor)\b|^\W{0,3}Visiting\s+(?:Scientist|Researcher|Faculty|Professor)\b", re.I)
BIO_TRIGGER = re.compile(r"(?:(?:kindly\s+)?hosted\s+by|worked\s+(?:closely\s+)?with|advised\s+by|advis[eo]rs?\s+(?:was|were|is|are)|mentored\s+by|supervised\s+by|collaborat\w+\s+with|together\s+with|studied\s+under|under\s+the\s+(?:guidance|supervision)\s+of)\s+", re.I)
BIO_TAIL = re.compile(r"^(?:(?:Prof\.?|Professor|Dr\.?)\s+)?(?:[A-Z]\.|[A-Z][\w'À-ſ-]+)(?:\s+(?:[A-Z]\.|[A-Z][\w'À-ſ-]+)){0,3}(?:\s*(?:,|and|&)\s+(?:(?:Prof\.?|Professor|Dr\.?)\s+)?(?:[A-Z]\.|[A-Z][\w'À-ſ-]+)(?:\s+(?:[A-Z]\.|[A-Z][\w'À-ſ-]+)){0,3})*\s*,?\s*(?:and\s+)?$")
OTHER_INST_ROLE = re.compile(r"\b(?:MS|M\.S\.|MSc|PhD|Ph\.D\.|BS|B\.S\.|Undergrad(?:uate)?|Master'?s?)\s+(?:Student|Candidate|Researcher)?\s*,?\s*(MIT|Harvard|Caltech|Cornell|Yale|Princeton|Columbia|Oxford|Cambridge|ETH|EPFL|NUS|Tsinghua|Stanford|Berkeley|CMU|UCLA|UCSD|Toronto|Waterloo|Michigan)\b")
OWN_INST_NAMES = {'michigan': {'MICHIGAN'}, 'stanford': {'STANFORD'}, 'mit': {'MIT'}, 'cmu': {'CMU'}, 'berkeley': {'BERKELEY'}, 'epfl': {'EPFL'}, 'princeton': {'PRINCETON'}}
FACULTY_HEAD = re.compile(r"\bVisiting\s+(?:Scientists?|Professors?|Faculty|Researchers?\s+at)\b|\bFaculty\b(?!.*student)|\bCollaborators?\b|\bLab\s+Affiliates?\b", re.I)
NAME_NOISE = re.compile(r"\b(?:AWS|Firecracker|Maria\s+Curie|Marie\s+Curie|Sk[lł]odowska|Fulbright|Humboldt|Erasmus|Docker|Linux|GitHub|Kubernetes|PyTorch|TensorFlow|Citadel|Fellowship|Scholarship|Award|Prize|Grant|Foundation|Oral'?s?|Orals?\s+Chair|Chair|Reader|Committee|Evaluator|Examiner|Moderator|Panelist|Complaint|Policy|Privacy|Accessibility|Transfer|Network|Learning)\b", re.I)
PAREN_TAIL = re.compile(r'\s*[(\uff08]([^()\uff08\uff09]{1,40})[)\uff09]\s*$')   # fullwidth brackets too (SJTU 2026-11-11: 'Qi Fan\uff08Master)')
COADVISER_BEFORE = re.compile(r"(?:co-?advis(?:ed|ors?|ing|e)|co-?taught|taught|co-?supervis\w*|jointly\s+\w+|joint(?:ly)?)\s*(?:with|w/|by|:)\s*$|\(\s*with\s+$|\bw/\s*$|\bwith\s+Prof\.?\s+$|co-?advis[eo]rs?\s*:?\s*$", re.I)
COLLAB_PROSE = re.compile(r"collaborat\w*\s+with\s+(?:the\s+|some\s+)?(?:\w+\s+){0,3}(?:students|researchers|postdocs)", re.I)
CITE_INITIALS = re.compile(r"[A-Z][\w'\u00C0-\u017F-]+(?:\s[A-Z][\w'\u00C0-\u017F-]+)*,\s(?:[A-Z]\.\s?){1,3}(?:,|\.|\s)")
OTHER_INST_LABEL = re.compile(r"^\s{1,3}((?:UC\s+[A-Z][a-z]+|UCL|UIUC|UCLA|UCSD|MIT|CMU|ETH(?:\s+Zurich)?|EPFL|NUS|NTU|HKUST|CUHK|KAIST|Caltech|Tsinghua|Peking|PKU|Stanford|Harvard|Oxford|Cambridge|Imperial|(?:The\s+)?University\s+of\s+[A-Z][A-Za-z]+(?:\s+[A-Z][a-z]+)?|[A-Z][a-z]+\s+University))(?=[\s,;)]|$)")
COLLAB_LIST_HEAD = re.compile(r"(?:Students|Collaborators?|People)\s+I\s+(?:Currently\s+)?(?:Work(?:ed)?|Collaborate)\s+with", re.I)
OTHER_INST_ANY = re.compile(OTHER_INST_LABEL.pattern.replace(r'^\s{1,3}(', r'\s(', 1))
FUTURE_START = re.compile(r"\b(?:incoming|will\s+join)\b|\b(?:Fall|Spring|Autumn)\s+202[7-9]\b|\b202[7-9]\s*(?:Fall|Spring|Autumn)\b", re.I)
OTHER_INST_AT = re.compile(r"@\s*([A-Z][A-Za-z]{1,8})\b")
OWN_INST = {'michigan': {'UM', 'UMICH', 'MICHIGAN', 'UMICHIGAN'}, 'stanford': {'STANFORD', 'SU'}, 'mit': {'MIT'},
            'cmu': {'CMU'}, 'berkeley': {'UCB', 'BERKELEY', 'UCBERKELEY'}, 'epfl': {'EPFL'}, 'princeton': {'PRINCETON'}}
ROLE_PAREN = (('postdoc', 'postdoc'), ('post-doc', 'postdoc'), ('phd', 'phd'), ('ph.d', 'phd'), ('master', 'masters'),
              ('ms student', 'masters'), ('undergrad', 'undergraduate'))


def clean_parenthetical_name(name):
    """('Linfeng Li (postdoc) (co-advisor)') -> ('Linfeng Li', 'postdoc'): trailing parentheticals are annotations, not the
    name; a role word in them is the entry's stated role (Michigan round 2)."""
    role, nm = None, name or ''
    nm = re.sub(r'^\s*[(\uff08]\s*co-?(?:supervis\w*|advis\w*)\s*[)\uff09]\s*', '', nm, flags=re.I)   # '(Co-supervision) Jiawen Zhang' (HKUST)
    tl = re.search(r'\s+(post-?doctorate|post-?doc|postdoctoral(?:\s+fellow)?|research\s+(?:associate|assistant|fellow))\s*$', nm, re.I)
    if tl and len(nm[:tl.start()].split()) >= 2:   # 'Zhai Chao Post-doctorate': the label glued to the name is the stated role, never a heading's phd (NTU round 6)
        role = 'postdoc' if tl.group(1).lower().startswith('post') else 'other'
        nm = nm[:tl.start()].strip()
    um = re.search(r'\s*[\uff08(]\s*(ph\.?\s?d|m\.?s\.?|b\.?s\.?|postdoc|master|undergrad\w*)\.?\s*$', nm, re.I)   # 'Haolan Zhang\uff08Ph.D': an unclosed bracket fragment (SJTU round 6, \u9a6c\u53f6\u6db5's page)
    if um and len(nm[:um.start()].split()) >= 2:
        for k, v in ROLE_PAREN:
            if k in um.group(1).lower() and role is None:
                role = v
        nm = nm[:um.start()].strip()
    while True:
        m = PAREN_TAIL.search(nm)
        if not m or len(nm[:m.start()].split()) < 2:
            break
        if role is None and VIS.says_visiting('(' + m.group(1) + ')'):
            role = 'visiting'   # 'Ann Lee (visiting, CUHK)', 'Bo Xu (visiting PhD, ETH)' (R-STU-17)
        for k, v in ROLE_PAREN:
            if k in m.group(1).lower() and role is None:
                role = v
        nm = nm[:m.start()].strip()
    return nm, role


_PI_NAMES = {}


def pi_alias_map(school):
    if school not in _PI_NAMES:
        _PI_NAMES[school] = {r['pi']: [r['pi']] + [n for n in (r.get('names') or []) if n != r['pi']] for r in read(P.data('pis.json', school))}
    return _PI_NAMES[school]


def other_pis_on_page(school, pi, text, k=None):
    """How many OTHER PIs of the school are named in full on the page: a page that lists several faculty and then all of their
    students (graphics.stanford.edu/people.html) is a shared page, not this PI's lab page (Stanford round 4). A Han-keyed PI is also counted by its Latin
    names (pis.json `names`) because the page is often written in English (Tsinghua round 2: 冯建华's dbgroup page lists seven professors in Latin)."""
    amap = pi_alias_map(school)
    t = fold(text if k is None else text[max(0, k - 900): k + 900]).lower()
    han = text if k is None else text[max(0, k - 900): k + 900]
    return sum(1 for n, al in amap.items() if n != pi and any(((len(a.split()) >= 2 and fold(a).lower() in t) or (re.search(r'[\u4e00-\u9fff]{2,}', a) and a in han)) for a in al))


def repair_reason(kit, school, name, best, start, pi=None):
    """(reason code, detail) for the 2026-11-01 repairs (owner exception, Stanford/CMU rounds 4-5; Michigan round 3), applied
    to every school: honorific / committee words in a name, a name inside a reference block (PubMed 'Surname, A. B.,' lists),
    a co-adviser named in a 'co-advised with X' phrase, a student of another institution ('@NUS'), and an undated entry of a
    lab older than the window without a current marker whatever the plan (the earlier rule ran for audit-discovered labs only).
    None for a member."""
    cm = re.search(r'/web/(\d{4})', best.get('capture_url') or '')
    if cm and int(cm.group(1)) < WINDOW[0] and not best.get('years'):
        return 'outside_2016_2026', f'listed on a {cm.group(1)} capture, before the window, and undated'
    ds = (best.get('desc') or '')[:90]
    if FACULTY_HEAD.search((best.get('head') or '').split(' > ')[-1]):
        return 'not_a_student', 'under a visiting-scientist, faculty or collaborator heading'
    if ADMIN_DESC.search(ds):
        return 'not_a_student', 'administrative staff (secretary, administrative assistant): not a lab member in the study'
    if PROF_TITLE_DESC.search(ds) and not re.search(r'student|candidate|postdoc', ds, re.I):
        return 'not_a_student', 'a consulting, courtesy, adjunct or professor title: faculty, not a student'
    if AFFILIATE_DESC.search(ds):
        return 'not_a_student', 'an affiliate, partner or collaborator of the group, not a member'
    if NAME_NOISE.search(name or ''):
        return 'name_unresolved', 'the name carries a committee or honorific word (Oral\'s Chair, Reader, Committee)'
    q = best.get('quote') or ''
    try:
        t = kit.lpev.text(school, best.get('capture_url') or best['sha256'])
    except (KeyError, ValueError):
        t = ''
    j = t.find(q) if q else -1
    if j >= 0:
        k = t.find(name.split()[0], j) if name else j
        k = j if k < 0 else k
        pic = re.sub(r'\s+', '', pi or '')
        if pic and re.match(r'\s*[(\uff08]\s*' + re.escape(pic) + r'\s*[)\uff09]', t[k + len(name or ''): k + len(name or '') + 30]):
            return 'not_a_student', "the PI's own name (the page title gives the PI's name with the Chinese form)"
        tg = re.search(r'\bLab\s+(Affiliates?|Members?)\b', t[k + len(name or ''): k + len(name or '') + 220])
        if tg and tg.group(1).lower().startswith('affiliate'):
            return 'not_a_student', 'tagged Lab Affiliate (an outside affiliate of the group), not a lab member'
        if re.search(r'Class\s+of\s+\d{4}[^.]{0,90}\b(?:Cornell|Johnson\s+Graduate|Chicago\s+Booth)|\b(?:Master|Doctoral)\s+(?:Student|Candidate)\b[^.]{0,80}\b(?:Cornell|Johnson\s+Graduate)', t[k + len(name or ''): k + len(name or '') + 200]) and 'CORNELL' not in own_names(school, OWN_INST):
            return 'site_at_other_institution', 'the entry places the person in a degree programme at another institution (Cornell Johnson), an outside student of a joint lab'
        if school in NON_US_CLASS_SCHOOLS and re.search(r'\bClass\s+of\s+(?:19|20)\d\d\b', t[k + len(name or ''): k + len(name or '') + 160]):
            return 'site_at_other_institution', "a 'Class of YYYY' entry is a US-college cohort line (an outside affiliate of the joint lab), not a lab member of this school"
        lm = OTHER_INST_LABEL.match(t[k + len(name or ''): k + len(name or '') + 40])
        if lm and best.get('role') != 'visiting' and not re.match(r'\s*[(\[]?(?:19|20)\d\d', t[k + len(name or '') + lm.end(): k + len(name or '') + lm.end() + 8]) and not (set(re.findall(r'[A-Za-z]{2,}', lm.group(1).upper())) & (own_names(school, OWN_INST) | own_names(school, OWN_INST_NAMES) | {'SJTU', 'JIAO', 'TONG'})):
            return 'site_at_other_institution', f'the entry labels the person with {lm.group(1)} (a card list of the PI\'s collaborators and students elsewhere)'
        wide = t[max(0, k - 1500): k + 600]
        if COLLAB_LIST_HEAD.search(t[max(0, k - 1500): k]) and len({m.group(1) for m in OTHER_INST_ANY.finditer(wide)}) >= 2:
            return 'not_a_student', "a mixed-institution list of people the PI 'works with' (students labelled with other universities): collaborators, not members"
        fs_seg = t[k + len(name or ''): k + len(name or '') + 45]
        fs_m = FUTURE_START.search(fs_seg)
        if fs_m and not re.search(r'[A-Z][a-z]+\s+[A-Z][a-z]+', fs_seg[:fs_m.start()]):   # the phrase belongs to this entry only when no other name sits between
            return 'not_a_student', 'an incoming student whose start is after the capture (admitted, Fall 2027): not yet a member'
        pre_bio = t[max(0, k - 140): k]
        tm = list(BIO_TRIGGER.finditer(pre_bio))
        if tm and (not pre_bio[tm[-1].end():].strip() or re.fullmatch(r'(?:Prof\.?|Professor|Dr\.?)\s*', pre_bio[tm[-1].end():].strip() + ' ') or BIO_TAIL.match(pre_bio[tm[-1].end():])) and len(re.findall(r'\b[a-z]{3,}\b', pre_bio[:tm[-1].start()])) >= 3:
            return 'not_a_student', 'named in a bio sentence (worked with / advised by ...), not listed as a member'
        om = None if best.get('role') == 'visiting' else OTHER_INST_ROLE.search(t[k + len(name): k + len(name) + 40])   # a visiting student is a student elsewhere by definition (R-STU-17)
        if om and om.group(1).upper() not in own_names(school, OWN_INST_NAMES) and not re.search(r'(?:now|next|currently|then|→|->|\bat)\W{0,3}(?:a\s+|an\s+)?$', t[k + len(name): k + len(name) + om.start()][-40:], re.I):
            return 'site_at_other_institution', f'the entry places the person at {om.group(1)}'
        if COADVISER_BEFORE.search(t[max(0, k - 40): k]):
            return 'not_a_student', 'named as the co-adviser of another member (co-advised with / jointly supervised with)'
        own_hdr = any(len(a_.split()) >= 2 and fold(a_).lower() in fold(t[:700]).lower() for a_ in pi_alias_map(school).get(pi, []))   # the page's own header names the PI (a 'Director Prof. X' line): his group's page, not a department page (Tsinghua round 4: routing.netlab)
        if pi and (other_pis_on_page(school, pi, t, k) >= 6 or (not own_hdr and re.search(r'[\u4e00-\u9fff]', pi) and ((other_pis_on_page(school, pi, t, k) >= 3 and len(re.findall(r'\bProfessor\b', t)) >= 5) or (other_pis_on_page(school, pi, t) >= 5 and len(re.findall(r'\bProfessor\b', t)) >= 5)))) and len(re.findall(r'co-?advis|jointly|\bw/|\(with ', t[max(0, k - 900): k + 900], re.I)) < 2 and not any(fold(al.split()[-1]).lower() in fold(t[k: k + 120]).lower() for al in pi_alias_map(school).get(pi, [pi])):
            return 'shared_page_no_adviser', 'a page that names several faculty and their students; the entry does not name this PI as adviser'
        if COLLAB_PROSE.search(t[max(0, k - 300): k]):
            return 'not_a_student', 'listed among collaborators ("collaborate with the PhD students ...")'
        win = t[max(0, k - 250): k + 250]
        if len(CITE_INITIALS.findall(win)) >= 3 or re.search(r'\bPubMed(?:ID)?\b', win):
            return 'name_unresolved', 'the name sits inside a reference block (author list of citations)'
        tail = t[k: k + 90]
        m = OTHER_INST_AT.search(tail)
        if m and best.get('role') != 'visiting' and m.group(1).upper() not in own_names(school, OWN_INST) | {'HOME'} and m.group(1).isupper():
            return 'site_at_other_institution', f'the entry places the person at another institution (@{m.group(1)})'
    if (start is None or start < 2014) and not best.get('years') and not current_marker(best) and not best.get('alumni_marked_dated'):
        return 'undated_cannot_place', 'an undated entry of a lab older than the window without a current marker in its entry or section heading'
    return None


def not_a_member_context(kit, school, name, best):
    """(reason code, detail) when the evidence for a student is not a membership statement: a Stanford Profiles reader / program /
    major-advisor heading (the profile lists the person as read-by or in-program, not as an advisee; pihier.students.WEAK_LABEL),
    or a name inside a publication citation (page text near the quote carries page ranges, PDF links or a venue). None otherwise."""
    q = best.get('quote') or ''
    try:
        t = kit.lpev.text(school, best.get('capture_url') or best['sha256'])
    except (KeyError, ValueError):
        t = ''
    j = t.find(q) if q else -1
    heads_rx = re.compile(r"Doctoral Dissertation Advisor|Doctoral Dissertation Co-Advisor|Doctoral Dissertation Reader|Postdoctoral Faculty Sponsor|"
                          r"Postdoctoral Research Mentor|Doctoral \(Program\)|Master's Program Advisor|Undergraduate Major Advisor|Orals Evaluator|Reader \(AC\)")
    if j >= 0 and (q or t):
        win = t[max(0, j - 500): j + max(q.find(name.split()[0]) if name else 0, 0) + 1]
        hs = list(heads_rx.finditer(win))
        if hs and WEAK_PROFILE_LABEL.search(hs[-1].group(0)):
            return 'not_a_student', 'profile reader / program / major-advisor listing, not an advisee'
    if j >= 0:  # a 'Rotating PhD Students' list: rotation students are not lab members (docs/LAB-PAGES.md, not_a_student)
        qn = q.find(name.split()[0]) if name else -1
        pre = t[max(0, j - 200): j + max(qn, 0)]
        rm = list(re.finditer(r'\b(?:Rotating|Rotation)\s+(?:Ph\.?D\.?\s+)?Students\b', pre))
        if rm and not re.search(r'Undergraduate|Alumni|Postdoc|Master|Visitors|Staff|Graduate Students', pre[rm[-1].end():]):
            return 'not_a_student', 'a rotation student'
    if j >= 0:
        k = t.find(name.split()[-1], j) if name else j
        k = j if k < 0 else k
        if CITATION_CONTEXT.search(t[max(0, k - 160): k + 160]):
            return 'name_unresolved', 'the name sits inside a publication citation'
    return None


# ---------------------------------------------------------------- round-2 guards (2026-11-29 hand rounds: CUHK, UCSD, Cornell, ETH)
NONSTUDENT_HEAD = re.compile(r"\b(?:staff|administration|administrative|admin|research\s+(?:scientists?|engineers?|assistan(?:ts?|ce))|project\s+(?:and\s+research\s+)?assistan(?:ts?|ce)|"
                             r"assistan(?:ts?|ce)|RAs?|post-?\s?d\s?oc(?:s|toral)?|visitors?|visiting\s+(?:scholars?|researchers?|scientists?)|collaborators?|"
                             r"interns?|volunteers?|researchers?\s+alumni|researchers)\b", re.I)   # round 3 (2026-11-29): interns, volunteers, 'Researcher Alumni' / 'Researchers'
# a heading that names visitors or interns is a non-student list even when it also says 'Students' ('Visiting Guests, Students and Interns'); only the explicit role=visiting path (R-STU-17) keeps them
LEVEL_WORD_HEAD = re.compile(r"ph\.?\s?d|doctoral|master|undergrad|bachelor|graduate|\bM\.?\s?S\.?c?\b", re.I)   # a study level the heading names
VISITOR_INTERN_HEAD = re.compile(r"\bvisit(?:ors?|ing)\b|\binterns?\b|\bguests?\b", re.I)   # 'Postd octoral' (a split word, ETH 2026-11-29)
# a publication citation read as a member ('Henrik Iskov (2024). Autonomous Exploration ... ISRR-2024. PDF', UCSD 2026-11-29)
PUBLICATION_LINE_RX = re.compile(r"\((?:19|20)\d\d\)\.?\s+\S+(?:\s+\S+){3,}.*(?:\bPDF\b|\b(?:IEEE|ACM|ISRR|ICRA|IROS|CVPR|NeurIPS|ICML|arXiv)\b|[A-Z]{3,}-?(?:19|20)\d\d)")
LOOKBACK_LIST_RX = re.compile(r"thesis\s+committees?|committee\s+member(?:ships?)?|serv(?:e|ing)\s+on\s+(?:the\s+)?committees?|(?:students?|people)\s+I(?:'|\u2019)?(?:ve| have)?\s+(?:been\s+)?(?:recently\s+)?work(?:ed|ing)\s+with", re.I)
LOOKBACK_STUDENT_HEAD = re.compile(r"\b(?:my\s+|current\s+|graduate\s+|ph\.?\s?d\.?\s+)?(?:students|advisees|group\s+members|lab\s+members)\s*:?\s*$|\b(?:advisees|my\s+students|current\s+students|ph\.?\s?d\.?\s+students)\b", re.I)


def page_text_of(kit, school, best):
    """The stored page text of an entry (its capture or sha256), or '' when it is not stored."""
    try:
        return kit.lpev.text(school, best.get('capture_url') or best['sha256']) or ''
    except (KeyError, ValueError, TypeError):
        return ''


LOOKBACK_STUDENT_AFTER = re.compile(r"\b(?:advisees|my\s+(?:ph\.?\s?d\.?\s+)?students|current\s+(?:ph\.?\s?d\.?\s+)?students|ph\.?\s?d\.?\s+students|"
                                    r"(?:graduate|masters?|undergraduate|postdoctoral)\s+students|group\s+members|lab\s+members|alumni)\b", re.I)


def lookback_nonmember_list(text, quote, window=6000):
    """True when, at EVERY occurrence of the entry on the page, the last committee / 'students I've been working with' list heading before it (within `window`
    characters; round 3 widened the 600 of round 2 for the 1,500-character Cornell committee list) is not followed by a student / advisee heading before
    the entry (the row's own `head` keeps only the leaf, e.g. 'Current', Cornell 2026-11-29). An occurrence outside any such list keeps the row."""
    if not quote or not text:
        return False
    key = quote[:60]
    starts = [m.start() for m in re.finditer(re.escape(key), text)]
    if not starts:
        return False
    for j in starts:
        before = text[max(0, j - window):j]
        hits = list(LOOKBACK_LIST_RX.finditer(before))
        if not hits or LOOKBACK_STUDENT_AFTER.search(before[hits[-1].end():]):
            return False
    return True


WORKING_WITH_HEAD = re.compile(r"working\s+with\b|\b(?:thesis\s+)?committees?\b", re.I)
STUDENT_WORD_HEAD = re.compile(r"student|ph\.?\s?d|doctoral\s+(?!researchers?)|graduate|advisees|master|undergrad|candidate|\bM\.?\s?S\.?c?\b|m\.?\s?phil|bachelor", re.I)
OTHER_INST_HEAD = re.compile(r"@\s*([A-Za-z][^,;()]{1,60})|\bat\s+((?:the\s+)?(?:[A-Z][\w&'-]*\s+){0,4}(?:Institute|University|Academy|College|Laborator(?:y|ies))\b[^,;()]{0,30})")
PAST_HEAD = re.compile(r"alumni|former|past|graduated|placement|previous", re.I)
NAME_PARTICLES = {'van', 'von', 'de', 'del', 'della', 'der', 'den', 'di', 'da', 'dos', 'du', 'la', 'le', 'bin', 'bint', 'ibn', 'al', 'el', 'ten', 'ter', 'y', 'e', 'st'}
MASTERS_DEGREE_RX = re.compile(r"^[^()\[\]]{0,30}?[(\[,]\s*(?:M\.?\s?Phil|MPhil|M\.?\s?Sc|MSc|M\.?\s?S\b|M\.?\s?Eng|MEng)\b", re.I)


def own_heading_segment(best):
    """The entry's own (nearest) heading segment: the last non-link segment of its `head`."""
    segs = [g for g in (best.get('head') or '').split(' > ') if g.strip() and not LINK_SEGMENT_RX.match(g)]
    return segs[-1].strip() if segs else ''


def pi_name_tokens(p):
    """Folded name tokens of every spelling of the PI (initials kept as one letter)."""
    out = []
    for n in [p.get('pi')] + list(p.get('names') or []):
        if n:
            out.append([t for t in re.split(r"[\s.,]+", fold(n).lower()) if t])
    return out


def is_pis_own_name(p, name, quote=None):
    """True when the name is the PI's own name read as a student (a byline 'Henrik Iskov Christensen' split as 'Henrik Iskov'): at least two tokens,
    each equal to a PI token, or a PI initial standing for the token when the quote spells the name followed by the PI's family name."""
    nt = [t for t in re.split(r"[\s.,]+", fold(name or '').lower()) if t]
    if len(nt) < 2:
        return False
    for pt in pi_name_tokens(p):
        if len(pt) < 2:
            continue
        if all(t in pt for t in nt):
            return True
        fam = pt[-1]
        if all(t in pt or any(len(x) == 1 and x == t[0] for x in pt) for t in nt) and any(t in pt for t in nt):
            if re.search(re.escape(' '.join(nt)) + r'\s+' + re.escape(fam), fold(quote or '').lower()):
                return True
    return False


def is_merged_name(name):
    """A run of several people's names glued into one ('Yulun Yao Suraaj Kanniwadi Hanxi'): more than four tokens once particles are set aside;
    hyphenated parts count as one token."""
    if re.search(r'[\u4e00-\u9fff]', name or ''):
        return False
    toks = [t for t in (name or '').split() if t.lower().strip('.') not in NAME_PARTICLES and not re.fullmatch(r'[A-Z]\.?', t)]
    return len(toks) > 4


def cohort_institution_heading(school, head, role=None):
    """The other institution a cohort heading names ('Ph.D. Students @Shanghai Innovation Institute'), when it is not the school; else None."""
    if role == 'visiting' or not head or PAST_HEAD.search(head):
        return None
    m = OTHER_INST_HEAD.search(head)
    if not m:
        return None
    phrase = (m.group(1) or m.group(2)).strip()
    if re.match(r'(?:lab|group|home|work|the\s+lab)\b', phrase, re.I):
        return None
    own = own_names(school, OWN_INST) | own_names(school, OWN_INST_NAMES)
    if {w.upper() for w in re.findall(r'[A-Za-z]{2,}', phrase)} & own or school_abbreviation_at_marker(school, head):
        return None
    try:
        import school_config as SC
        if SC.aff_rx(school).search(phrase):
            return None
    except Exception:  # noqa: BLE001
        pass
    return phrase


def round2_member_guard(school, p, name, best, page_text=None):
    """(reason code, detail) when an entry fails one of the 2026-11-29 hand-round membership checks; None for a member."""
    role = best.get('role')
    if is_pis_own_name(p, name, best.get('quote')):
        return 'not_a_student', "the PI's own name (a byline or title read as a student)"
    if is_merged_name(name):
        return 'name_unresolved', 'a run of several names glued into one (more than four name tokens)'
    quote = best.get('quote') or ''
    if PUBLICATION_LINE_RX.search(quote) or paper_entry_coauthor(quote, name, page_text() if page_text else ''):
        return 'not_a_student', 'a publication citation (year, title and venue) or a coauthor on a paper list, not a member entry'
    er = entry_nonstudent_role(name, quote, page_text() if page_text else '', role, school)
    if er:
        return 'not_a_student', f"the entry's own text names a non-student role ({er})"
    pre = quote[:quote.find(name)] if name and quote.find(name) > 0 else ''
    if pre and NONSTUDENT_HEAD.search(pre) and not STUDENT_WORD_HEAD.search(pre):
        return 'not_a_student', f"the quote's own heading is not a student section: {pre.strip()[:60]}"
    if page_text is not None and lookback_nonmember_list(page_text() or '', quote):
        return 'not_a_student', 'the nearest list heading before the entry is a committee or working-with list, not the PI\'s students'
    own = own_heading_segment(best)
    if own and (WORKING_WITH_HEAD.search(own) or (NONSTUDENT_HEAD.search(own) and not STUDENT_WORD_HEAD.search(own))
                or (VISITOR_INTERN_HEAD.search(own) and role != 'visiting' and not (re.search(r'\bintern', own, re.I) and not re.search(r'visit|guest', own, re.I) and LEVEL_WORD_HEAD.search(own)))):
        if not (role == 'visiting' and not WORKING_WITH_HEAD.search(own) and re.search(r'visit', own, re.I)):
            return 'not_a_student', f"the entry's own section is not a student section: {own[:60]}"
    oi = cohort_institution_heading(school, own, role)
    if oi:
        return 'site_at_other_institution', f"the entry's section names another institution ({oi[:50]}): a cohort of that institution"
    return None


def degree_role(name, best):
    """'masters' when the entry states an M.Phil. / MSc / MS degree right after the name ('Lok-Tsun Sinn, Jimmy (M.Phil., 2016)') and the role is a doctoral or unstated one."""
    if best.get('role') not in (None, 'member', 'phd', 'student', 'other'):
        return None
    q = best.get('quote') or ''
    toks = [t for t in (name or '').split() if t]
    if not toks:
        return None
    j = q.find(toks[-1])
    if j < 0:
        return None
    return 'masters' if MASTERS_DEGREE_RX.match(q[j + len(toks[-1]):j + len(toks[-1]) + 60]) else None


# ---------------------------------------------------------------- round-3 guards (2026-11-29 hand rounds 1-2 failures)
PUB_VENUE_YEAR_RX = re.compile(r"\b(?:CVPR|ICCV|ECCV|NeurIPS|NIPS|ICLR|ICML|SIGGRAPH(?:\s+Asia)?|TOG|AAAI|IJCAI|ACL|EMNLP|NAACL|KDD|SIGIR|SOSP|OSDI|NSDI|SIGCOMM|ISCA|MICRO|HPCA|ASPLOS|"
                               r"FOCS|STOC|SODA|UIST|ICRA|IROS|RSS|CoRL|ISRR|arXiv|TPAMI|JMLR)\W{0,3}(?:19|20)\d\d\b")
PUB_LINKS_RX = re.compile(r"\[\s*(?:www|pdf|code|arxiv|bib|slides|video|project)\b", re.I)
ET_AL_RX = re.compile(r"\bet\s+al\b\.?", re.I)


def paper_entry_coauthor(quote, name, text=''):
    """True when the entry is a coauthor on a paper list: the quote, or the 45 characters after the name on the page, holds a venue and year ('ICLR 2025'),
    a paper-link bracket ('[ www , pdf , code ]') or 'et al.' (Cornell Snavely's paper list read Zexiang Xu as an alumnus)."""
    seg = quote or ''
    if text and quote:
        j = text.find(quote[:60])
        if j >= 0:
            k = text.find(name, j) if name else -1
            k = j if k < 0 else k
            seg = (quote or '') + ' ' + text[k + len(name or ''): k + len(name or '') + 45]
    return bool(PUB_VENUE_YEAR_RX.search(seg) or PUB_LINKS_RX.search(seg) or ET_AL_RX.search(seg))


# a per-entry non-student role inside a student list: 'Sheng-Yen CHOU (Research Assistant 2024)', 'Jinxiu Liu (2025 - 2026): research intern B.S. student',
# 'PhD @Southeast Univ -> postdoc @CUHK', 'Former Postdoc Matthias Poloczek, Uber'
ENTRY_NONSTUDENT_RX = re.compile(r"\b(?:research\s+assistant|RA|research\s+intern|intern|(?:former\s+|visiting\s+)?post-?\s?doc(?:toral)?)\b", re.I)   # singular: a plural is a heading ('Postdocs')
ENTRY_NONSTUDENT_BEFORE_RX = re.compile(r"\b(?:former|visiting)\s+(?:post-?\s?doc(?:toral)?|research\s+assistant|intern)\s*[:,-]?\s*$", re.I)
ENTRY_ARROW_POST_RX = re.compile(r"(?:->|\u2192)\s*(?:post-?\s?doc\w*|research\s+assistants?|RA)\b[^,;]{0,12}", re.I)


def entry_nonstudent_role(name, quote, text='', role=None, school=None):
    """The non-student role word an entry names for itself, else None. Looks at the span right after the name (up to the first closing bracket, 'Now' or 60
    characters, whichever is first) and at the words right before it. A later placement ('PhD 2020, now postdoc at MIT') is not read, and the explicit
    role=visiting path (R-STU-17) is left alone."""
    if role == 'visiting' or not name:
        return None
    ctx_after, ctx_before = quote or '', ''
    if text and quote:
        j = text.find(quote[:60])
        if j >= 0:
            k = text.find(name, j)
            k = j if k < 0 else k
            ctx_after, ctx_before = text[k + len(name):k + len(name) + 160], text[max(0, k - 30):k]
    else:
        k = ctx_after.find(name)
        ctx_before, ctx_after = ctx_after[:k] if k > 0 else '', ctx_after[k + len(name):] if k >= 0 else ctx_after
    ctx_after = re.sub(r"^\s*\([\d\s\-\u2013\u2014./,]*\)\s*:?", ' :', ctx_after)   # a bare date bracket '(2025 - 2026):' is skipped
    seg = re.split(r"\)|\bnow\b|\bthen\b|;", ctx_after, maxsplit=1, flags=re.I)[0][:60]
    m = ENTRY_NONSTUDENT_RX.search(seg) if re.match(r"^\s*[(\[:,\-\u2013\u2014]", seg) else None   # the role word must follow the name in its own bracket or after a separator
    if m and not re.search(r"\b(?:ph\.?\s?d\.?|m\.?\s?s\.?c?\.?|m\.?\s?phil|master\S*|undergraduate|student)\b", seg[:m.start()], re.I):
        return m.group(0)
    am = ENTRY_ARROW_POST_RX.match(ctx_after[ctx_after.find('->') if '->' in ctx_after[:70] else ctx_after.find('\u2192') if '\u2192' in ctx_after[:70] else 0:][:30]) if re.search(r'->|\u2192', ctx_after[:70]) else None   # the entry's FIRST arrow only: a later one belongs to the next entry
    if am and school:
        try:
            import school_config as SC
            if SC.aff_rx(school).search(am.group(0)) or school_abbreviation_at_marker(school, am.group(0)):
                return am.group(0).strip()
        except Exception:  # noqa: BLE001
            pass
    bm = ENTRY_NONSTUDENT_BEFORE_RX.search(ctx_before)
    return bm.group(0).strip() if bm else None


MASTERS_HEAD_RX = re.compile(r"\b(?:master['’]?s?|m\.?\s?s\.?|m\.?\s?sc\.?|m\.?\s?phil\.?|mphil)\b", re.I)
MASTERS_HEAD_RX_STUDENTS = re.compile(MASTERS_HEAD_RX.pattern + r"(?:\s+[\w-]+){0,2}\s+(?:students?|candidates?|advisees|researchers?)\b", re.I)   # not a prior-degree line ('Master University of Southampton')
HEAD_OTHER_DEGREE_RX = re.compile(r"ph\.?\s?d|doctoral|undergrad|bachelor|post-?\s?doc|\band\b|&|/|\bor\b|,", re.I)


def heading_masters_role(best):
    """'masters' when the entry's own heading names a master's programme only ('Master Project Students', 'MS students'), for a row whose role would otherwise be
    phd; mixed headings ('M.S. and Undergraduate Students', 'MS / PhD') state no single degree and give None."""
    own = own_heading_segment(best)
    if own and best.get('role') == 'phd' and best.get('role_basis') in (None, 'none', 'section_heading') \
            and MASTERS_HEAD_RX_STUDENTS.search(own) and not HEAD_OTHER_DEGREE_RX.search(own):
        return 'masters'
    return None


ALUMNI_LABEL_RX = re.compile(r"\balumni\s*:|\b(?:former|past|previous)\s+(?:ph\.?\s?d\.?\s+)?(?:students|members|group\s+members|advisees)\b|\b(?:ph\.?\s?d\.?\s+)?students\s+graduated\b|"
                             r"\bgraduated\s+(?:ph\.?\s?d\.?\s+)?students\b|\bgraduates\s*:", re.I)
CURRENT_LABEL_RX = re.compile(r"\b(?:current|present)\s+(?:ph\.?\s?d\.?\s+)?(?:students|members|advisees)\b|\bmy\s+(?:current\s+)?(?:ph\.?\s?d\.?\s+)?students\b|\bph\.?\s?d\.?\s+students\b(?!\s+graduated)", re.I)
LATER_STATUS_RX = re.compile(r"^[\s,(]*(?:(?:ph\.?\s?d\.?|m\.?\s?s\.?c?\.?|m\.?\s?phil|master\S*|undergraduate|postdoc\w*)\s*(?:student|candidate|researcher|fellow)?\s*(?:@|at\b|in\b|,\s*[A-Z])|now\b|currently\b|\(?[A-Z][\w&.\- ]{1,30}\)\s*,?\s*$|\(?[A-Z][\w&.\- ]{1,30}\)\s*,)", re.I)
DEGREE_HEAD_RX = re.compile(r"ph\.?\s?d|doctoral|master|\bm\.?\s?s\b|m\.?\s?phil|undergrad|bachelor|post-?\s?doc|candidate", re.I)


def inline_alumni(text, quote):
    """True when, on the stored page, the last alumni label before the entry ('Alumni:', 'phd students graduated') comes after the last current-list label; None without a
    page. A flattened page loses the heading structure, so this is read from the text (UCSD Li 'Current students: ... Alumni: ...', Voelker 'phd students graduated')."""
    if not text or not quote:
        return None
    j = text.find(quote[:60])
    if j < 0:
        return None
    before = text[max(0, j - 3000):j]
    a = list(ALUMNI_LABEL_RX.finditer(before))
    if not a:
        return False
    c = [m for m in CURRENT_LABEL_RX.finditer(before) if m.end() <= a[-1].start() or m.start() > a[-1].end()]
    return not c or a[-1].start() >= c[-1].start()


def later_status_role(name, best, alumni, text=''):
    """True when an alumni entry's role comes from text after the name that gives the person's LATER status ('(PhD student @ Waterloo)', '(Adobe)', 'now at X'), not a
    degree stated for this lab: the role is then withheld unless the section heading itself names a degree (UCSD Li's alumni Liang, Zhang)."""
    if not alumni or best.get('role_basis') not in ('entry', 'section_heading'):
        return False
    own = own_heading_segment(best)
    if best.get('role_basis') == 'section_heading':
        return not DEGREE_HEAD_RX.search(own or '')
    q = best.get('quote') or ''
    k = q.find(name) if name else -1
    after = q[k + len(name):] if k >= 0 else ''
    j = text.find(q[:60]) if text and q else -1
    if j >= 0:   # the stored quote stops at a bracket ('Yiwei Zhang (PhD'): read the entry's own text on the page
        k2 = text.find(name, j)
        after = text[k2 + len(name):k2 + len(name) + 80] if k2 >= 0 else after
    return bool(LATER_STATUS_RX.match(after)) and not re.search(r"\b(?:19|20)\d\d\b", after[:40]) and not DEGREE_HEAD_RX.search(own or '')


STALE_UPDATED_RX = re.compile(r"\b(?:last\s+(?:updated|modified|update)|updated\s+on|page\s+updated)\b\W{0,12}([^\n]{0,30})", re.I)


def page_last_updated_year(text):
    """The year a page says it was last updated ('This site was last updated 07/10/17', 'Last updated: Oct 2017'), the latest stated; None when it says none."""
    ys = []
    for m in STALE_UPDATED_RX.finditer(text or ''):
        seg = m.group(1)
        d = re.search(r"\b\d{1,2}[/.-]\d{1,2}[/.-](\d{4}|\d{2})\b", seg)
        if d:
            y = int(d.group(1))
            ys.append(y if y > 99 else 2000 + y)
            continue
        y4 = re.search(r"\b(19|20)\d\d\b", seg)
        if y4:
            ys.append(int(y4.group(0)))
    return max(ys) if ys else None


def round3_role_years(name, best, years, ybasis, text=''):
    """The round-3 role and year corrections of a proposed student row: (best, years, ybasis).
    - masters from a masters-only heading; - alumni role from a LATER status is withheld; - a lone start-year of an alumni-labelled entry is the graduation year."""
    m = heading_masters_role(best)
    if m and best.get('role') != 'masters':
        best = dict(best, role='masters', role_basis='section_heading')
    ia = inline_alumni(text, best.get('quote') or '')
    alumni = bool(best.get('alumni')) or bool(ia)
    if ia and not best.get('alumni'):
        best = dict(best, alumni=True)
        if years and years[0] and not years[1] and ybasis == 'stated_in_entry':
            years = [None, years[0]]   # 'Louis DeKoven (Spring 2019)' under 'phd students graduated': a graduation year ends the stay
    if later_status_role(name, best, alumni, text) and best.get('role') in ('phd', 'masters', 'undergraduate'):
        best = dict(best, role=None, role_basis='none')
    return best, years, ybasis


ADVISER_LINE_RX = re.compile(r'\bAdvisors?\s*[-:\u2013]\s*(.*?)(?=Research Interests|Employment|Thesis|After graduating|$)', re.S)


def names_another_adviser(p, best):
    """An entry of a student list that gives each student's adviser ('Gene Li PhD - 2025 Advisor - Nati Srebro') names the adviser itself: a row under
    another PI of the same page is not this lab's student (UChicago stage 6: TTIC's alumni list under Shakhnarovich). Returns a reason pair or None."""
    m = ADVISER_LINE_RX.search(' '.join(str(x or '') for x in (best.get('desc'), best.get('quote'))))
    fam = str(p.get('pi') or '').split()[-1:] or ['']
    if m and fam[0] and fold(fam[0]).lower() not in fold(m.group(1)).lower():
        return ('shared_page_no_adviser', 'the entry names another adviser: ' + m.group(1).strip()[:80])
    return None


def page_pi_elsewhere(kit, school, p, best):
    """Toronto lab-page round 1 (2026-11-10): a project-team page that describes the PI herself as a researcher at ANOTHER institution
    ('Anwar Hithnawi is a research scientist at the NetSys Lab at UC Berkeley') is not this school's lab roster; its members are collaborators.
    The 150 characters after the PI's full name must name no school affiliation (the charter regex) and name another institution."""
    try:
        t = kit.lpev.text(school, best.get('capture_url') or best['sha256'])
    except (KeyError, ValueError):
        return None
    return pi_elsewhere_reason(t, str(p.get('pi') or ''), school)


OTHER_INST_RX = re.compile(r"\b(?:ETH|EPFL|MIT|Stanford|Berkeley|UC\s+[A-Z][a-z]+|Cambridge|Oxford|Carnegie Mellon|CMU|Cornell|Princeton|Harvard|Yale|Columbia|"
                           r"University of [A-Z][a-z]+(?:\s+[A-Z][a-z]+)?|[A-Z][a-z]+ University|Institute of Technology|RISE|Google|Microsoft|Meta|IBM)\b", re.I)


def pi_elsewhere_reason(text, pi, school):
    if not text or not pi:
        return None
    fl = fold(text)
    i = fl.lower().find(fold(pi).lower())
    while i >= 0:
        seg = fl[i + len(pi): i + len(pi) + 150]
        if re.match(r"\s+(?:is|was)\s+(?:a|an|the)\b", seg):
            try:
                import school_config as SC
                aff = SC.aff_rx(school)
            except Exception:  # noqa: BLE001
                aff = re.compile(r'toronto|vector institute', re.I)
            if not aff.search(seg) and OTHER_INST_RX.search(seg):
                return ('site_at_other_institution', 'the page describes the PI as a researcher at another institution: a project or collaborator page, not this school\'s lab roster')
        i = fl.lower().find(fold(pi).lower(), i + 1)
    return None


def url_key(u):
    """A page address without scheme, 'www.' and a default port: 'https://med.stanford.edu:443/gevaertlab/people.html' and the same without ':443' are one page (Stanford Gevaert)."""
    k = re.sub(r'^https?://(www\.)?', '', u or '')
    return re.sub(r'^([^/]+?):(?:443|80)(?=/|$)', r'\1', k).rstrip('/')


def pi_family_tokens(pi):
    """Tokens that identify a PI's family name on a page. 'Raymond Chi-Wing WONG 黃智榮': the last token is the CJK name, which an English page never
    holds (HKUST 2026-11-11: 64 rows of 11 PIs were rejected as 'the page never names the PI'), so the last Latin token counts too. A pure-CJK name keeps its last token."""
    toks = re.sub(r'\s*[\uff08(\[][^\uff09)\]]*[\uff09)\]]\s*$', '', str(pi or '')).split()   # a trailing roster qualifier ('杨家海（校内兼职）', '杨帆 [EE]') is not part of the name a page holds
    latin = [t for t in toks if re.fullmatch(r"[A-Za-z][A-Za-z'.\-]+", t)]
    out = toks[-1:] + latin[-1:]
    return list(dict.fromkeys(out)) or ['']


def pi_latin_given_family(p):
    import pi_name_signal as N
    return N.readings(p.get('pi'), p.get('names'))


def pi_full_name_on_page(text, p):
    """A SIGNAL that a page is about the PI, never identity binding (tools/pi_name_signal.py; shared with lab_websites/person_fetch)."""
    import pi_name_signal as N
    return N.page_names_pi(text, p.get('pi'), p.get('names'))


def page_under_own_site(url, site, school):
    """True when url lies under the PI's own site: the same host, and a site path that is not the root of a host of this school's domain
    (a department server's '/' is every colleague's page; a personal github.io root or a /home/<pi>/ directory is one person's)."""
    if not url or not site:
        return False
    a, b = urlsplit(unwayback(url)), urlsplit(unwayback(site))
    if not a.hostname or a.hostname.lower().removeprefix('www.') != (b.hostname or '').lower().removeprefix('www.'):
        return False
    base = b.path.rsplit('/', 1)[0] + '/' if not b.path.endswith('/') else b.path
    if base == '/' and re.search(SCHOOLS[school]['domain'], b.hostname or ''):
        return False
    return a.path.startswith(base)


def page_lacks_pi(kit, school, p, best, site=None):
    """Stanford: a page that never names the PI is a department or program page (Journalism's students list under Hancock),
    not the lab's page. Other schools' lab pages legitimately omit the PI's name, so this applies to Stanford only."""
    if school in LEGACY_SCHOOLS and school not in ('stanford', 'berkeley'):
        return None   # a charter school (UChicago stage 6, 2026-11-03: the Statistics PhD alumni page had become 'the lab page' of three PIs) gets the rule too
    try:
        t = kit.lpev.text(school, best.get('capture_url') or best['sha256'])
    except (KeyError, ValueError):
        return None
    if page_under_own_site(best.get('url') or best.get('capture_url') or '', site, school):
        return None   # a page under the PI's own homepage or lab site (rainoftime.github.io/html/students.html) is the PI's page whether or not it spells the name
    fam = pi_family_tokens(p.get('pi'))
    if any(len(f) >= 3 and fold(f).lower() in fold(re.sub(r'^https?://', '', (best.get('url') or best.get('capture_url') or ''))).lower() for f in fam):
        return None   # the page's own address names the PI (noh-lab.stanford.edu, med.stanford.edu/gevaertlab): his lab's page, never a department page
    return None if (not t or any(fold(f).lower() in fold(t).lower() for f in fam) or pi_full_name_on_page(t, p)) else ('shared_page_no_adviser', 'the page never names the PI: a department or program page')


def apply_template_reader(kit, school, src, x, cache):
    """ROADMAP P2 #27: on a page built from a known template (Google Sites, WordPress, al-folio/Jekyll) take the candidate's section
    heading and entry text from the DOM (tools/lp_templates.py), not from the flattened text that runs adjacent one-line sections
    together. Sets x['head'], x['desc'] and x['template']; leaves the candidate alone when the template is unknown or the name
    is not found in an entry. LP_TEMPLATE_READERS=0 turns it off."""
    if os.environ.get('LP_TEMPLATE_READERS', '1') == '0':
        return
    import lp_templates
    if src not in cache:
        try:
            row, _ = kit.lpev.cap(school, src)
            c = row['content']
            try:
                import zlib
                c = zlib.decompress(c)
            except Exception:  # noqa: BLE001 - stored uncompressed
                pass
            h = c.decode('utf-8', 'ignore') if 'html' in (row.get('content_type') or '').lower() else ''
        except (KeyError, ValueError):
            h = ''
        cache[src] = (h, lp_templates.detect(h, src) if h else None, {})
    h, tmpl, memo = cache[src]
    if not tmpl:
        return
    if 'sections' not in memo:
        memo['sections'] = lp_templates.sections(h)
    head, entry = lp_templates.locate_in(memo['sections'], x['name'])
    if head and entry.lower().startswith(x['name'].lower()[:max(4, len(x['name']) - 6)]):  # one person per element: a run-on paragraph keeps the flattened reading
        low = entry.lower()
        j = low.find(x['name'].lower())
        new_desc = entry[j + len(x['name']):].strip() if j >= 0 else x.get('desc')
        role_of = kit.autom._role
        old_r, old_b = entry_role(x.get('desc'), x.get('head'), role_of)
        new_r = entry_role(new_desc, head, role_of)[0]
        if old_b == 'entry' or (new_r is None and old_r is not None):
            return  # the entry itself states the role (MS Student UM EECS), or the DOM states none: keep the flattened reading
        x['template'] = tmpl
        x['head'] = head
        x['desc'] = new_desc


def appointed_in(p, year):
    """The build's appointment test for a proposed paper (R-PAP-01, R-PAP-03) on the PI as the audit reads them, overrides
    included: a period that contains the year ('supported'), else a listing of that year that is not a stale page after an
    evidenced departure (listings_after_move). The recovery step judged against the pis.json it was shadowed on; this
    re-applies the rule to the current periods (2026-10-31: Haeupler 2023 after his 2022 end, Yao 2025 after her 2023-12 end)."""
    if not year:
        return True
    from pihier.periods import contains, listings_after_move
    pers = p.get('periods') or []
    if any(contains(q.get('start'), q.get('end'), str(year), q.get('asof') or TODAY) == 'supported' for q in pers):
        return True
    ls = {l['year']: l for l in p.get('listings') or [] if l.get('year')}
    stale = listings_after_move(ls, [], pers)
    return int(year) in ls and int(year) not in stale


def finish_papers(sec, ents, p, verdicts):
    """Reasons for every listed entry that is not a lab paper; accepted recoveries become proposed additions."""
    start = pi_start_year(p)
    adds = []
    for e in ents:
        if e['match']:
            continue
        base = dict(title=e['title'], year=e.get('year'), venue=e.get('venue'), url=e.get('capture_url') or e.get('url'),
                    sha256=e.get('sha256'))
        if not e.get('year'):
            sec['missing'].append(dict(base, reason_code='undated_entry'))
            continue
        if not e['in_window']:
            sec['missing'].append(dict(base, reason_code='outside_window'))
            continue
        st, why, acc = verdicts.get(e['audit_key'], ('candidate', None, None))
        rc = paper_reason(st, why, e.get('year'), start)
        if rc == 'genuinely_missing' and acc and not appointed_in(p, acc.get('year') or e.get('year')):
            rc = paper_reason('outside_appointment', None, acc.get('year') or e.get('year'), start)
            st, why = 'outside_appointment', None
        if rc == 'matched':
            sec['matched_in_lab_papers'] += 1
            continue
        item = dict(base, reason_code=rc, quote=e.get('quote'))
        if st == 'junk' and why:
            item['detail'] = why
        sec['missing'].append(item)
        if rc == 'genuinely_missing' and acc:
            np_ = addition_not_a_paper(acc)
            if np_:  # the build's own not-paper rules (R-PAP-18/19) and the record kinds they do not see without a type
                item['reason_code'], item['detail'] = 'not_a_paper', np_
                continue
            a_ = dict(acc, pi=p['pi'], rule='LP-PAP-01', audit_key=e['audit_key'])
            t_, how_ = clean_listed_title(a_.get('title'), p)
            if how_:
                a_['listed_title'], a_['title'], a_['title_basis'] = a_.get('title'), t_, how_
            adds.append(a_)
    by = collections.Counter(m['reason_code'] for m in sec['missing'] if m['reason_code'] != 'outside_window')
    if sec['pubs_page_status'] != 'audited':
        return adds
    if by.get('genuinely_missing'):
        sec.update(reason_code='gaps_proposed', reason=f"{by['genuinely_missing']} listed papers pass the build rule but are not lab papers: proposed")
    elif by.get('not_yet_resolved'):
        sec.update(reason_code='not_yet_resolved', reason=f"{by['not_yet_resolved']} listed papers await the recovery step")
    elif by:
        sec.update(reason_code='all_missing_explained', reason='; '.join(f'{k}: {v}' for k, v in by.most_common()))
    else:
        sec.update(reason_code='complete', reason='every listed in-window paper is a lab paper')
    return adds


# ---------------------------------------------------------------- the lab record
def page_evidence(kit, url, names_):
    url = url.strip() if url else url
    if url and getattr(kit, 'host_use', lambda host: 'live')(urlsplit(unwayback(url)).hostname or '') == 'none':
        return None, ''
    row, views = kit.stored(url) if url else (None, None)
    if not row and url:
        source = kit.src_of(url)  # cached archive lookup only; never fetch here
        if source != url:
            row, views = kit.stored(source)
    if not row:
        return None, ''
    txt = views.get('html') or views.get('pdf') or views.get('raw') or ''
    m = re.search(r'<title[^>]*>(.*?)</title>', kit.lpcap.decode(row['content'][:30000]), re.I | re.S)
    title = kit.lpcap.collapse(re.sub(r'<[^>]+>', ' ', m.group(1))) if m else ''
    ev = dict(url=row['url'], sha256=row['sha256'], quote=pi_quote(txt, names_))
    if row.get('capture_url'):
        ev['capture_url'] = row['capture_url']
    return ev, title


def none_reason(p, d, checks):
    """The reason no lab page was found (LAB_REASONS), from the checks."""
    title = fold(' '.join(str(x) for x in [p.get('title'), p.get('rank')] if x))
    start, end = pi_start_year(p), pi_end_year(p)
    if d and any(s.get('other_school') for s in d.get('sites') or []) and end:
        return 'pi_left_school_site_moved', "the PI's live site is at another institution; the school-era site is gone"
    if 'emerit' in title:
        return 'emeritus_or_admin_no_lab', 'emeritus appointment, no lab site'
    if start and start >= 2025:
        return 'new_arrival_no_site_yet', f'joined in {start}; no school lab site yet'
    cand = [c for c in checks if c['source'] == 'candidate_site']
    if cand and all(c['result'] == 'robots_disallowed' for c in cand):
        return 'host_blocked_by_robots', 'robots.txt disallows the only candidate site; no Wayback capture'
    if cand and all(c['result'] == 'bot_challenge' for c in cand):
        return 'host_challenge_no_wayback', 'the only candidate site serves a bot challenge; no Wayback capture'
    if cand and all(re.match(r'http_(4|5)|unreachable|no_capture', c['result']) for c in cand):
        return 'site_dead_no_wayback', 'the known site no longer answers and Wayback holds no capture'
    if cand and any(c['result'] == 'robots_unknown' for c in cand) and not any(c['result'].startswith('ok') for c in cand):
        return 'host_access_blocked', "a candidate site's host could not be read (robots.txt unknown, no connection); an access outcome, not proof that no site exists"
    if any(c['source'] == 'school_profile' and c['result'].startswith('ok') for c in checks):
        return 'profile_only_no_homepage', 'only the department profile exists; it links no homepage or lab site'
    return 'no_web_presence_found', 'no homepage or lab site at any source checked'


# ---------------------------------------------------------------- per-toolkit adapters
INSTITUTION_LISTING = re.compile(r'^/(people|directory|alumni|students|our-people)(/(alumni|students|phd(-students)?|graduates?|faculty|staff|'
                                 r'postdocs?|all))?/?$', re.I)  # a department's own list (hcii.cmu.edu/people/alumni), not a lab's
PEOPLE_PATH = re.compile(r'people|member|team|student|alumni|group|personnel|advisee|former|lab', re.I)
PUBS_PATH = re.compile(r'publication|papers|pubs|bibliograph|/cv|vita|talks|thesis|teaching|course', re.I)
STRICT_HEAD = re.compile(r'\b(students?|ph\.?\s?ds?|post-?docs?|post-?doctoral|alumni|alumnae|graduated|graduates|advisees?|members?|team|'
                         r'people|researchers|visitors|undergrad\w*|masters?|interns?|doctoral|staff|former|current)\b|\u5728\u8bfb|\u7814\u7a76\u751f|\u535a\u58eb\u751f|\u7855\u58eb\u751f|\u672c\u79d1\u751f|\u5df2\u6bd5\u4e1a|\u6bd5\u4e1a\u751f|\u6821\u53cb|\u73b0\u6709\u6210\u5458|\u73b0\u5f79|\u5728\u7ad9|\u6210\u5458|\u7814\u7a76\u52a9\u7406', re.I)
HOMEPAGE_HEAD = re.compile(r'\b(students?|ph\.?\s?ds?|post-?docs?|post-?doctoral|advisees?|alumni|graduated|mentees|group members|'
                           r'lab members|research group|my group|doctoral|master\'?s|undergraduates?)\b', re.I)  # a homepage used as the people page: only these sections
NOT_MEMBER_HEAD = re.compile(r'committee|publication|papers|thesis|theses|talks?|course|collaborat|co-?authors?|press|news|award|'
                             r'service|editor|reviewer|program|\b[st]?pc\b|best[\w\s-]{0,24}paper', re.I)
# Tsinghua 2026-11-11 (zhang han 14 rows, huang minlie 1): 'TPC member > <paper title>' matched STRICT_HEAD through 'member' and 'NLPCC 2020 (Best Student
# Paper)' through 'student'; a technical-programme-committee list, a (S)PC heading or a best-paper heading is never a member list.


def adapter_plan(kit, ctx, p, prior):
    """A plan (lpauto keys) for a lab the school's own lab-page pass recorded, read from that pass's outputs:
      cmu       labpage-evidence.json: lab_site, people_page, people_pages (live URLs and Wayback id_ captures),
                pubs_pages [{url, mode, entries, ...}] (hierarchy/labpage-tools-cmu)
      eb        labpage-evidence.json: lab_site, people_page; publications pages = the urls of the PI's rows in
                labpage-pubs.jsonl.gz; reviewer overrides in labpage-tools-epfl-berkeley/manual_pages.json (people: [] =
                the discovered page was rejected; drop: names)
      michigan  labpage-evidence.json (tools/labpage_students_school.py): lab_site, people_page
    The re-parse runs autom.extract over these pages under the strict rules (strict: True); the pass's own rows stay the
    kept evidence rows."""
    pi = p['pi']
    start = pi_start_year(p) or WINDOW[0]
    pages = [prior.get('people_page')] + list(prior.get('people_pages') or [])
    if ctx['cfg']['family'] == 'michigan':  # the Michigan pass's pages live in its school_web container
        pages += sorted({r.get('capture_url') for r in prior.get('students') or [] if r.get('capture_url')})
        kit.import_school_web(str(P.data('school-captures.sqlite', ctx['school'])), [prior.get('people_page'), prior.get('lab_site')] + pages)
    man = (ctx.get('manual') or {}).get(pi) or {}
    if 'people' in man:
        pages = list(man['people'])
    live, caps = [], collections.defaultdict(list)
    for u in pages:
        if not u or (u != prior.get('people_page') and not PEOPLE_PATH.search(urlsplit(unwayback(u)).path or '')) or \
                PUBS_PATH.search(urlsplit(unwayback(u)).path or '') or \
                (INSTITUTION_LISTING.search(urlsplit(unwayback(u)).path or '') and
                 urlsplit(unwayback(u)).hostname != urlsplit(prior.get('lab_site') or '').hostname) or \
                is_profile(unwayback(u), ctx['cfg'].get('domain', r'^$')):
            continue  # the pass also cited publication lists and homepages for single rows; only people pages are re-parsed
        if re.match(r'^https?://web\.archive\.org/web/', u):
            caps[unwayback(u)].append(u)
        elif u not in live:
            live.append(u)
    pubs = [x['url'] for x in prior.get('pubs_pages') or [] if isinstance(x, dict) and x.get('url')]
    pubs += [u for u in ctx.get('pubs_rows_pages', {}).get(pi, []) if u not in pubs]
    if man.get('no_pubs'):
        pubs = []
    page_specs = {}
    for metadata in prior.get('pubs_pages') or []:
        if not isinstance(metadata, dict) or not metadata.get('url'):
            continue
        previous = page_specs.get(metadata['url'])
        if previous is not None and any(page.get('spec') or 'reviewed_entries' in page for page in (previous, metadata)):
            raise ValueError(f'{pi}: duplicate explicitly reviewed publication source: {metadata["url"]}')
        page_specs[metadata['url']] = metadata
    publication_pages = []
    for index, u in enumerate(pubs):
        if index >= 4 and u not in page_specs:
            continue  # retain the legacy bound for inferred pages, read every explicitly reviewed page
        src = kit.src_of(u)
        metadata = page_specs.get(u) or {}
        spec = metadata.get('spec', {})
        manual_entries = metadata.get('reviewed_entries')
        if spec or manual_entries is not None:
            expected = metadata.get('sha256')
            if not isinstance(spec, dict) or not re.fullmatch(r'[0-9a-f]{64}', str(expected or '')):
                raise ValueError(f'{pi}: publication selectors require their original source hash: {u}')
            captured, _ = kit.stored(src)
            if not captured or captured.get('sha256') != expected:
                raise ValueError(f'{pi}: publication selectors do not match the retained original: {u}')
        if manual_entries is not None:
            if (spec or not isinstance(manual_entries, list) or not manual_entries
                    or metadata.get('whole_source_read') is not True
                    or not all(isinstance(metadata.get(key), str) and metadata[key].strip()
                               for key in ('reviewed_by', 'reviewed_on'))):
                raise ValueError(f'{pi}: explicit publication entries require a whole-source review: {u}')
            datetime.date.fromisoformat(metadata['reviewed_on'])
            for entry in manual_entries:
                if (not isinstance(entry, dict) or entry.get('pi', pi) != pi
                        or entry.get('sha256') != expected
                        or not all(isinstance(entry.get(key), str) and entry[key].strip() for key in ('title', 'quote', 'url'))
                        or (entry.get('year') is not None and type(entry['year']) is not int)):
                    raise ValueError(f'{pi}: malformed source-bound publication entry: {u}')
                checked = kit.lpev.P(ctx['school'], entry['title'], entry.get('year'), expected,
                                     venue=entry.get('venue'), links=entry.get('links'), quote=entry['quote'])
                if any(checked.get(key) != entry.get(key) for key in ('url', 'capture_url', 'sha256')):
                    raise ValueError(f'{pi}: explicit publication quote resolved to a different retained source: {u}')
                exclusion_fields = ('excluded_kind', 'exclusion_reason', 'exclusion_quote')
                if any(key in entry for key in exclusion_fields):
                    if (entry.get('excluded_kind') not in REVIEWED_NONPAPER_KINDS
                            or not all(isinstance(entry.get(key), str) and entry[key].strip() for key in exclusion_fields)):
                        raise ValueError(f'{pi}: incomplete reviewed publication-kind decision: {u}')
                    proof = kit.lpev.P(ctx['school'], entry['title'], entry.get('year'), expected,
                                       quote=entry['exclusion_quote'])
                    if any(proof.get(key) != entry.get(key) for key in ('url', 'capture_url', 'sha256')):
                        raise ValueError(f'{pi}: publication-kind proof resolved to a different source: {u}')
                    checked.update({key: entry[key] for key in exclusion_fields})
                publication_pages.append(checked)
            continue
        publication_pages.append(dict(pubs_page=src, spec=copy.deepcopy(spec) if spec else {},
                                      years=list(WINDOW), prior_url=u))
    plan = dict(people=[kit.src_of(u) for u in live], wb=list(caps), wb_caps=dict(caps),
                alumni_pages=[u for u in live if re.search(r'alumni|former|past', u, re.I)],
                drop=list(man.get('drop') or []), wb_from=max(WINDOW[0], start), min_last_year=max(WINDOW[0], start),
                pubs=publication_pages,
                strict=True, prior_reviewed=True,
                homepage_people=bool(prior.get('people_page') and prior.get('lab_site') and
                                     prior['people_page'].rstrip('/') == prior['lab_site'].rstrip('/')), notes=f"lab-page audit adapter ({ctx['cfg']['family']}): {str(prior.get('notes') or '')[:300]}")
    return plan


def prior_rows_for(ctx, pi, url):
    """The school's earlier parse of one publications page (labpage-pubs.jsonl.gz rows: the entries it could not match),
    used when pubx finds no entries on the page."""
    return [r for r in ctx.get('pubs_rows', {}).get(pi, []) if url in (r.get('url'), r.get('page_url'), r.get('capture_url'))]


def lab_record(kit, ctx, p, disc):
    """The lab_page section and the plan the students and papers audits read."""
    school, pi = ctx['school'], p['pi']
    dom = SCHOOLS[school]['domain']
    names_ = list(dict.fromkeys([pi] + list(p.get('names') or [])))
    prior = ctx['prior'].get(pi)
    d = disc.get(pi)
    checks = list((d or {}).get('checks') or [])
    if not d and prior:  # the 2026-10-22 pass's own dossier is the record of what it checked
        for pg in (ctx['dossier'].get(pi) or {}).get('pages', []):
            checks.append(dict(source='prior_labpage_pass_2026-10-22', url=pg.get('capture_url') or pg['url'], at='2026-10-22',
                               result='ok' if pg.get('status') == 200 else (pg.get('error') or f"http_{pg.get('status')}"),
                               kind=pg.get('kind')))
    for c in ((d or {}).get('prior_scan') or {}).get('checks') or []:
        checks.append(c)
    lab = dict(status=None, urls=dict(lab_site=None, people_page=None, alumni_page=None, pubs_page=None), evidence=None,
               reason_code=None, reason=None, checks=checks, discovery_run=bool(d), prior_record=bool(prior))
    plan = dict(ctx['plan'].get(pi) or {})
    if prior and ctx['cfg']['family'] != 'pm':
        plan = adapter_plan(kit, ctx, p, prior)
    site = people = alumni = pubs = None
    if prior and prior.get('lab_site') and not is_profile(prior['lab_site'], dom):
        site, people = prior['lab_site'], prior.get('people_page')
        alumni = next(iter(plan.get('alumni_pages') or []), None)
        pubs = next((x['url'] for x in prior.get('pubs_pages') or []), None) or \
            next((x['pubs_page'] for x in plan.get('pubs') or [] if isinstance(x, dict) and x.get('pubs_page')), None)
        sc = (d or {}).get('prior_scan') or {}
        new_al = [u for u in (sc.get('new_pages') or {}).get('alumni', []) if kit.stored(u)[0]]
        if new_al:  # alumni pages the 2026-10-22 pass never read
            alumni = alumni or new_al[0]
            plan['people'] = list(plan.get('people') or []) + new_al
            plan['alumni_pages'] = list(plan.get('alumni_pages') or []) + new_al
            plan['wb'] = list(plan.get('wb') or []) + new_al
            plan['wb_caps'] = dict(plan.get('wb_caps') or {}, **{u: sc.get('wayback', {}).get(u, []) for u in new_al})
        lab_host_ = (urlsplit(unwayback(prior.get('lab_site') or '')).hostname or '').lower().removeprefix('www.')
        new_pp = [u for u in (sc.get('new_pages') or {}).get('people', [])
                  if '#' not in u and kit.stored(u)[0] and (urlsplit(u).hostname or '').lower().removeprefix('www.') == lab_host_
                  and u.rstrip('/') not in {unwayback(x).rstrip('/') for x in plan.get('people') or []}]
        if new_pp:  # a people link of the recorded lab's own site the 2026-10-22 pass never read (HKUST Shen: the pass read /group/, the roster is /current-members/)
            plan['people'] = list(plan.get('people') or []) + new_pp[:2]
        new_pubs = [u for u in (sc.get('new_pages') or {}).get('pubs', []) if kit.stored(u)[0]]
        if new_pubs and not any(isinstance(x, dict) and x.get('pubs_page') for x in plan.get('pubs') or []) and \
                not any(isinstance(x, dict) and x.get('title') for x in plan.get('pubs') or []):
            pubs = new_pubs[0]
            plan['pubs'] = [dict(pubs_page=new_pubs[0], spec={}, years=list(WINDOW), note='lab-page audit: publications link the 2026-10-22 pass did not use')]
        lab['source'] = ctx['cfg'].get('prior_label', 'prior_labpage_pass_2026-10-22')
    elif d and d['chosen'].get('lab_site'):
        ch = d['chosen']
        site, people, alumni, pubs = ch['lab_site'], ch.get('people_page'), ch.get('alumni_page'), ch.get('pubs_page')
        start = pi_start_year(p) or WINDOW[0]
        subs = [kit.src_of(u) for u in ch.get('alumni_details') or []]
        srcs = [kit.src_of(u) for u in (people, alumni) if u] + [kit.src_of(u) for u in ch.get('people_details') or []] + subs
        plan = dict(people=srcs, wb=[u for u in (people, alumni) if u], wb_caps=d.get('wayback') or {},
                    alumni_pages=([alumni, kit.src_of(alumni)] if alumni else []) + subs,
                    homepage_people=bool(people and people.rstrip('/') == site.rstrip('/')),
                    wb_from=max(WINDOW[0], start), min_last_year=max(WINDOW[0], start),
                    pubs=[dict(pubs_page=kit.src_of(pubs), spec={}, years=list(WINDOW))] if pubs else [],
                    notes='lab-page audit discovery (automatic plan)')
        if ch.get('other_school'):
            lab['moved_site'] = site
        lab['source'] = 'labpage_audit_discovery'
    if site:
        ev, title = page_evidence(kit, site, names_)
        lab['evidence'] = ev
        lab['title'] = title
        lab['urls'].update(lab_site=site, people_page=people, alumni_page=alumni, pubs_page=pubs)
        if lab.get('moved_site') and pi_end_year(p):
            lab.update(status='none_found', reason_code='pi_left_school_site_moved',
                       reason="the PI left the school; the only site found is at the new institution, not this school's lab page")
        elif lab.get('moved_site'):
            st_ = pi_start_year(p)
            rc = 'new_arrival_no_site_yet' if st_ and st_ >= 2025 else 'site_at_other_institution'
            lab.update(status='none_found', reason_code=rc,
                       reason=(f"joined in {st_}; the only site found is at the previous institution (its students are not this school's)"
                               if rc == 'new_arrival_no_site_yet' else
                               "the only site found is at another institution (joint or previous appointment): not this school's lab page"))
        elif is_lab_site(title, site, people):
            lab.update(status='found', reason_code='lab_site', reason=LAB_REASONS['lab_site'])
        else:
            lab.update(status='none_found', reason_code='pi_homepage_only_no_lab_site', reason=LAB_REASONS['pi_homepage_only_no_lab_site'])
    else:
        rc, why = none_reason(p, d, checks)
        if prior and prior.get('notes'):
            why += f" (2026-10-22 pass: {prior['notes'][:240]})"
        lab.update(status='none_found', reason_code=rc, reason=why)
        if prior and prior.get('lab_site') and is_profile(prior['lab_site'], dom):
            lab['urls']['profile'] = prior['lab_site']
    return lab, plan


def shared_people_pages(ctx, disc):
    """People pages the discovery chose for 2+ labs of the school (BLISS's students.html for Anantharam and Courtade)."""
    c = collections.Counter()
    for d in disc.values():
        u = (d.get('chosen') or {}).get('people_page')
        if u:
            c[url_key(u)] += 1
    return {k: n for k, n in c.items() if n >= 2}


def assemble(kit, ctx, disc, verdicts=None, keep=None, only=None):
    """only: a list of PIs to audit (a chunk, `audit-chunk`); the shared-page map is always computed over every PI."""
    recs, stu_adds, pap_adds, rec_rows = [], [], [], []
    shared = shared_people_pages(ctx, disc)
    for p in (ctx['pis'] if only is None else only):
        lab, plan = lab_record(kit, ctx, p, disc)
        pp_ = url_key(lab['urls'].get('people_page') or '')
        if pp_ in shared and plan.get('notes', '').startswith('lab-page audit discovery'):
            plan = dict(plan, shared_page=shared[pp_])
            lab['shared_people_page'] = shared[pp_]
        if lab.get('moved_site'):
            plan = dict(plan, people=[], wb=[], pubs=[])
        st, sa = audit_students(kit, ctx, p, lab, plan)
        ps, ents = collect_papers(kit, ctx, p, lab, plan)
        for e in ents:
            if e['in_window'] and not e['match']:
                rec_rows.append(dict(pi=p['pi'], title=e['title'], year=e['year'], venue=e.get('venue'), links=e.get('links') or [],
                                     url=e.get('url'), capture_url=e.get('capture_url'), sha256=e.get('sha256'), quote=e.get('quote'),
                                     audit_key=e['audit_key']))
        if keep is not None:
            keep[p['pi']] = (p, copy.deepcopy(ps), ents)
        pa = finish_papers(ps, ents, p, verdicts or {})
        recs.append(dict(school=ctx['school'], pi=p['pi'], labId=p.get('labId'), departments=p.get('departments'),
                         audited_at=now(), lab_page=lab, students=st, papers=ps))
        stu_adds += sa
        pap_adds += pa
    return recs, stu_adds, pap_adds, rec_rows


# ---------------------------------------------------------------- recover (labpage_recover in a shadow tree)
def patch_mpcap(mpcap):
    """>= 3 s per host, and robots.txt groups naming AI agents honoured, for labpage_recover's PDF fetches."""
    import urllib.robotparser
    mpcap.DEFAULT_GAP = max(mpcap.DEFAULT_GAP, HOST_GAP)
    orig = mpcap.robots_allowed

    def robots_allowed(url):
        if not orig(url):
            return False
        sp = urlsplit(url)
        con = mpcap.connect()
        row = con.execute('SELECT status, content FROM captures WHERE url=? AND error IS NULL ORDER BY id DESC LIMIT 1',
                          (f'{sp.scheme}://{sp.netloc}/robots.txt',)).fetchone()
        con.close()
        if not row or row[0] != 200 or not row[1]:
            return True
        body = zlib.decompress(row[1]).decode('utf-8', 'replace')
        if '<html' in body[:500].lower():
            return html_robots_is_no_rules(body)
        if os.environ.get('CS_ATLAS_LABPAGE_LIVE_ONLY') == '1' and names_project_agents(body):
            return False  # the top-25/source policy excludes hosts naming these agents entirely
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(body.splitlines())
        return all(rp.can_fetch(a, url) for a in AI_AGENTS)
    mpcap.robots_allowed = robots_allowed


class DeadlineRequests:
    """requests with an overall deadline per download (requests' read timeout is per chunk, so a server that trickles
    bytes can hold a worker forever) and a size cap; otherwise the requests module."""
    def __init__(self, deadline=150, cap=60 * 2 ** 20):
        import requests
        self._r, self.deadline, self.cap = requests, deadline, cap
        self.RequestException = requests.RequestException
        self.exceptions = requests.exceptions

    def get(self, url, **kw):
        import time as _t
        kw['stream'] = True
        r = self._r.get(url, **kw)
        t0, buf = _t.time(), bytearray()
        try:
            for chunk in r.iter_content(65536):
                buf += chunk
                if _t.time() - t0 > self.deadline or len(buf) > self.cap:
                    r.close()
                    raise self._r.exceptions.ReadTimeout(f'deadline or size cap reached for {url[:120]}')
        finally:
            r.close()
        r._content = bytes(buf)
        return r


def relink(target, link):
    """link -> target, replacing a link that points elsewhere (a stale path from before the 2026-10-30 project move)."""
    if not Path(target).exists():
        return
    if link.is_symlink() and os.readlink(link) != str(target):
        link.unlink()
    if not link.is_symlink():
        os.symlink(target, link)


def cmd_recover(school, title_credits=600):
    kit = Kit(school)
    ctx = load_ctx(school, kit)
    disc = read_discovery(school)
    _, _, _, rows = assemble(kit, ctx, disc)
    return run_recovery(school, rows, title_credits)


def run_recovery(school, rows, title_credits=600):
    root = recover_dir(school)
    sh = root / 'hierarchy' / school  # route-ok: the recovery's private root is laid out flat
    sh.mkdir(parents=True, exist_ok=True)
    for f in ('pis.json', 'lab_papers.jsonl.gz', 'openalex-sweep.sqlite', 'pi-works.sqlite'):
        relink(P.data(f, school), sh / f)
    relink(P.data('cs-venues.json'), root / 'hierarchy' / 'cs-venues.json')  # route-ok: private flat root
    db = sh / 'labpage-recover.sqlite'
    if not db.exists() and (P.data('labpage-recover.sqlite', school)).exists():  # reuse the earlier run's arXiv index and OpenAlex cache
        src = sqlite3.connect(f"file:{P.data('labpage-recover.sqlite', school)}?mode=ro", uri=True)
        dst = sqlite3.connect(db)
        src.backup(dst)
        dst.execute('delete from rows')
        dst.execute('delete from accepted')
        dst.execute('delete from tries')
        dst.commit()
        dst.close()
        src.close()
    with gzip.open(sh / 'labpage-pubs.jsonl.gz', 'wt', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(json.dumps(dict(school=school, recover_rows=len(rows))), flush=True)
    import labpage_recover as LR
    LR.HERE = root
    LR.requests = DeadlineRequests()  # 2026-10-31: Princeton and MIT hung for hours on one trickling PDF download
    patch_mpcap(LR.mpcap)
    LR.mpcap.LOCKDIR = str(P.RATE_STAMPS / 'hosts')  # shared per-host stamps (atlas_paths RATE_STAMPS)
    if not os.environ.get('OPENALEX_API_KEY'):
        print('warning: OPENALEX_API_KEY not set: no OpenAlex DOI or title resolution', flush=True)
    return LR.run(school, workers=4, title_credits=title_credits, floor=OPENALEX_FLOOR)


# ---------------------------------------------------------------- audit and summary
def school_summary(recs, stu_adds, pap_adds):
    labs = collections.Counter(r['lab_page']['status'] for r in recs)
    by_reason = collections.Counter(r['lab_page']['reason_code'] for r in recs)
    s_page = collections.Counter(r['students']['page_status'] for r in recs)
    s_miss = collections.Counter(m['reason_code'] for r in recs for m in r['students']['missing_from_build'])
    p_page = collections.Counter(r['papers']['pubs_page_status'] for r in recs)
    p_miss = collections.Counter(m['reason_code'] for r in recs for m in r['papers']['missing'])
    return dict(
        labs=len(recs), lab_page=dict(labs), lab_page_by_reason=dict(by_reason),
        discovery_run=sum(r['lab_page']['discovery_run'] for r in recs),
        students=dict(page_status=dict(s_page),
                      listed=sum(len(r['students']['listed_current']) + len(r['students']['listed_alumni']) for r in recs),
                      listed_current=sum(len(r['students']['listed_current']) for r in recs),
                      listed_alumni=sum(len(r['students']['listed_alumni']) for r in recs),
                      matched_in_build=sum(r['students']['matched_in_build'] for r in recs),
                      missing_by_reason=dict(s_miss), genuinely_missing=s_miss.get('genuinely_missing', 0),
                      removed_by_strict_current_rule=sum(1 for r in recs for m in r['students']['missing_from_build'] if m.get('strict_current_rule')),
                      proposed_additions=len(stu_adds),
                      extra_in_build_not_on_page=sum(r['students']['extra_in_build_not_on_page'] for r in recs
                                                     if r['students']['page_status'] == 'audited')),
        papers=dict(page_status=dict(p_page), listed=sum(r['papers']['listed'] for r in recs),
                    in_window=sum(r['papers']['in_window_2016_2026'] for r in recs),
                    matched_in_lab_papers=sum(r['papers']['matched_in_lab_papers'] for r in recs),
                    missing_by_reason=dict(p_miss), genuinely_missing=p_miss.get('genuinely_missing', 0),
                    proposed_additions=len(pap_adds)),
    )


_DEC = {}


def ctx_decisions(school):
    if school not in _DEC:
        _DEC[school] = SD.load(school)
    return _DEC[school]


def onboarding(school):
    import school_config
    try:
        return school_config.get(school).get('status') == 'onboarding'
    except KeyError:
        return False


def cmd_audit_chunk(school, i, n, out, only_pi=None):
    """Chunk i of n of the offline audit (the full run exceeds a 59 min Slurm job, CMU 2026-11-11): every n-th PI from i, -> <out>/chunk-<i>of<n>.json.
    Resumable: an existing chunk file is kept. `audit-merge` assembles the chunks and writes the outputs exactly as `audit` does."""
    f = Path(out) / (f'chunk-pi-{re.sub(r"[^a-z0-9]+", "-", only_pi[0].lower())}.json' if only_pi else f'chunk-{i}of{n}.json')
    if f.exists():
        return print('kept', f)
    kit = Kit(school)
    ctx = load_ctx(school, kit)
    import signal
    import time
    disc, verdicts = read_discovery(school), recover_verdicts(school)
    limit = int(os.environ.get('LABPAGE_PI_TIMEOUT', '0'))   # seconds per PI (0: none); a PI that exceeds it is listed in the chunk's `timeouts`, never silently dropped

    def _alarm(*_):
        raise TimeoutError('per-PI limit')
    recs, stu_adds, pap_adds, timeouts = [], [], [], []
    for p in ([q for q in ctx['pis'] if q['pi'] in only_pi] if only_pi else ctx['pis'][i::n]):
        t0 = time.time()
        if limit:
            signal.signal(signal.SIGALRM, _alarm); signal.alarm(limit)
        try:
            r, s_, p_, _ = assemble(kit, ctx, disc, verdicts, only=[p])
            recs += r; stu_adds += s_; pap_adds += p_
        except TimeoutError:
            timeouts.append(p['pi'])
        finally:
            signal.alarm(0)
        print(f"{p['pi']}: {time.time() - t0:.0f}s", flush=True)
    Path(out).mkdir(parents=True, exist_ok=True)
    f.with_suffix('.tmp').write_text(json.dumps([recs, stu_adds, pap_adds, timeouts], ensure_ascii=False))
    os.replace(f.with_suffix('.tmp'), f)


def cmd_audit_merge(school, n, out):
    kit = Kit(school)
    ctx = load_ctx(school, kit)
    order = {p['pi']: k for k, p in enumerate(ctx['pis'])}
    recs, stu_adds, pap_adds, late = [], [], [], []
    for i in range(n):
        r, s_, p_, *t_ = json.loads((Path(out) / f'chunk-{i}of{n}.json').read_text())   # chunks written before the per-PI limit have no timeouts list
        t_ = t_[0] if t_ else []
        recs += r; stu_adds += s_; pap_adds += p_; late += t_
    recs.sort(key=lambda r: order[r['pi']])
    for f_ in sorted(Path(out).glob('chunk-pi-*.json')):   # single-PI re-runs of timed-out PIs
        r, s_, p_, *_t = json.loads(f_.read_text())
        recs += r; stu_adds += s_; pap_adds += p_; late = [x for x in late if x not in {q['pi'] for q in r}]
    assert not late, f'PIs that exceeded the per-PI limit (re-run them): {late}'
    assert len(recs) == len(order), (len(recs), len(order))
    write_audit(school, recs, stu_adds, pap_adds)


def cmd_audit(school):
    if SCHOOLS[school].get('read_only'):
        sys.exit(f'{school}: read-only audit from its own outputs is not implemented yet')
    kit = Kit(school)
    ctx = load_ctx(school, kit)
    disc = read_discovery(school)
    verdicts = recover_verdicts(school)
    # per PI (V4a, owner 2026-11-17): the audit judges each PI that has its discovery record (or an earlier pass's record) while other PIs are still open; a PI
    # without one has no audit record, so the website gate names it open instead of the whole school waiting; one PI's failure is recorded, never fatal to the others
    todo = [p for p in ctx['pis'] if p['pi'] in disc or ctx['prior'].get(p['pi'])]
    if len(todo) < len(ctx['pis']):
        print(f'audit: {len(todo)} of {len(ctx["pis"])} PIs have discovery records; the others stay open', flush=True)
    recs, stu_adds, pap_adds, errors = [], [], [], {}
    for p in todo:
        try:
            r_, s_, p_, _ = assemble(kit, ctx, disc, verdicts, only=[p])
        except Exception as e:  # noqa: BLE001
            errors[p['pi']] = repr(e)[:300]
            print(f"audit error for {p['pi']}: {errors[p['pi']]}", flush=True)
            continue
        recs += r_; stu_adds += s_; pap_adds += p_
    write_audit(school, recs, stu_adds, pap_adds)
    ep = Path(P.data('labpage-audit-errors.json', school))
    if errors:
        ep.write_text(json.dumps(dict(at=now(), errors=errors), indent=1) + '\n', encoding='utf-8')
    elif ep.exists():
        ep.unlink()
    if errors:
        print(f'audit: {len(errors)} PI(s) failed and stay open: {sorted(errors)[:5]}', flush=True)


DEGREE_SENTENCE = re.compile(r'\b(?:received|obtained|earned|holds|graduated with)\b[^.]{0,50}\b(?:B\.?\s?S\.?|M\.?\s?S\.?|Ph\.?\s?D\.?|Bachelor|Master|degree)', re.I)


HEADING_ROLE_RX = re.compile(r"\b(Ph\.?\s?D\.?\s+Students?|Graduate\s+Students?|Doctoral\s+Students?|Research\s+Associates|Research\s+Assistants|Visiting\s+Students?|Post-?docs?|Postdoctoral\s+\w+|Master\w*\s+Students?|Undergraduates?|Alumni|Research\s+Fellows|Interns?)\b", re.I)


def withhold_heading_conflict(kit, school, r):
    """A role read from a PhD section heading while the nearest role heading before the name is another one (a 'Research Associates / Visiting
    Students' sub-heading inside the member list, NTU round 3): the role is withheld (a lab member of undetermined role)."""
    if r.get('role') != 'phd' or r.get('role_basis') != 'section_heading':
        return r
    try:
        t = kit.lpev.text(school, r.get('capture_url') or r['sha256'])
    except (KeyError, ValueError):
        return r
    j = t.find(r.get('quote') or '')
    k = t.find((r.get('name') or ' ').split()[0], j) if j >= 0 else -1
    if k < 0:
        return r
    m = list(HEADING_ROLE_RX.finditer(t[max(0, k - 1200): k]))
    if m and re.match(r'(?:research\s+(?:associates|assistants|fellows)|visiting\s+students?|interns?)\b', m[-1].group(1), re.I):
        return dict(r, role=None, role_basis='withheld_heading_conflict')
    return r


def withhold_bio_degree_role(r):
    """R-LAB-05 (Georgia Tech round 2): (a) in a page of member bios ('X received the B.S. ...') the role was read from the first degree sentence (a PhD student read as an
    undergraduate, a postdoc as a PhD): withheld (a lab member) unless the entry's own text says student, candidate or joined; (b) a degree suffix glued to the name by a
    table cell ('Danielle Generous MS', 'Rahul Tauro-Padival BS') is cut from the name; (c) a role whose quote does not hold the person's family name was read from a
    neighbour's cell: withheld."""
    q = r.get('quote') or ''
    nm = re.sub(r'\s+(?:MS|BS|MSc|BSc|M\.S\.|B\.S\.|PhD|Ph\.D\.)$', '', r.get('name') or '').strip()
    if nm != r.get('name'):
        r = dict(r, name=nm)
    fam = fold(nm.split()[-1]) if nm else ''
    prior_degree = DEGREE_SENTENCE.search(q) and not re.search(r'student|candidate|joined|postdoc', q, re.I)
    if r.get('role') and (prior_degree or (fam and fam not in fold(q))):
        r = dict(r, role=None, role_basis='withheld_bio_degree_sentence')
    if prior_degree and r.get('years') and r.get('years_basis') == 'stated_in_entry':
        r = dict(r, years=None, years_basis='withheld_bio_degree_sentence')
    return r


def refinish(recs, keep, verdicts):
    """The papers sections and paper additions again under new recovery verdicts, from the sections kept before
    finish_papers ran (the students sections and lab pages do not depend on the recovery)."""
    adds = []
    for r in recs:
        p, ps0, ents = keep[r['pi']]
        ps = copy.deepcopy(ps0)
        adds += finish_papers(ps, ents, p, verdicts)
        r['papers'] = ps
    return adds


def cmd_recover_audit(school, title_credits=600):
    """recover, then audit, in one process: the labs are assembled once (CMU's assembly takes over an hour)."""
    kit = Kit(school)
    ctx = load_ctx(school, kit)
    disc = read_discovery(school)
    keep = {}
    recs, stu_adds, _, rows = assemble(kit, ctx, disc, recover_verdicts(school), keep=keep)
    run_recovery(school, rows, title_credits)
    pap_adds = refinish(recs, keep, recover_verdicts(school))
    write_audit(school, recs, stu_adds, pap_adds)


def recorded_hand_review(existing):
    """Persist reviewed student names or paper titles across regeneration.

    Rejections and holds prevent re-proposal; role and relationship decisions
    preserve the reviewed limit on what a source proves.
    """
    out = {}
    for k, rows in (existing or {}).items():
        if k.startswith('hand_review') and isinstance(rows, list):
            for r in rows:
                if isinstance(r, dict) and r.get('pi') and (r.get('name') or r.get('title')) and r.get('decision') in ('rejected', 'held', 'role_withheld', 'membership_only', 'alumni_membership_only'):
                    out[(r['pi'], r.get('name') or r['title'])] = r['decision']
    return out


def apply_hand_review(rows, decisions):
    kept = []
    for r in rows:
        d = decisions.get((r.get('pi'), r.get('name') or r.get('title')))
        if d in ('rejected', 'held'):
            continue
        if d == 'role_withheld' and r.get('role'):
            r = dict(r, role=None, role_basis='withheld_hand_check_20261110')
        if d == 'membership_only':
            r = dict(r, relationship='membership')
        if d == 'alumni_membership_only':
            r = dict(r, relationship='membership', alumni=True, section='alumni')
        kept.append(r)
    return kept


def checked_source_member(row, school, kit):
    """Validate a proposed member against the schema and the exact retained body."""
    import schema_check
    schema = read(P.TOOLS.parent / 'schemas' / 'labpage-additions.schema.json')
    errors = schema_check.validate(row, {'$defs': schema['$defs'], '$ref': '#/$defs/student'})
    if errors:
        raise ValueError(f'Corrected member violates the additions schema: {errors}')
    checked = kit.lpev.M(school, row['name'], 'member', None, row['sha256'], quote=row['quote'])
    if checked.get('sha256') != row.get('sha256'):
        raise ValueError('Corrected quote resolved to a different retained source')
    if any(checked.get(k) != row.get(k) for k in ('url', 'capture_url')):
        # Identical bytes can belong to distinct dated captures. Preserve that
        # date context only when the requested original itself has this hash.
        stored = getattr(kit, 'stored', None)
        context, _ = stored(row.get('capture_url') or row['url']) if callable(stored) else (None, None)
        if not context or any(context.get(k) != row.get(k) for k in ('sha256', 'url', 'capture_url')):
            raise ValueError('Corrected quote resolved to a different retained source')
    return dict(row, quote=checked['quote'])


def source_member_binding(row):
    """The full extraction is binding; the audit run's date is incidental."""
    result = dict(row)
    if 'note' in result:
        result['note'] = re.sub(r'^lab-page audit [0-9]{4}-[0-9]{2}-[0-9]{2};\s*', '', result['note'])
    return result


def preserve_manual_members(rows, existing, school, kit):
    """Keep explicit manual source proposals without merging distinct episodes.

    They remain proposals. Conflicting automatic readings reopen the case;
    an arbitrary review marker never authorizes replacing a different reading.
    """
    legacy = recorded_hand_review(existing)
    out, manuals = list(rows), []
    source_fields = ('pi', 'url', 'capture_url', 'sha256')
    changes = {'name', 'role', 'years', 'quote', 'relationship', 'alumni', 'section',
               'role_basis', 'years_basis', 'observed', 'degree', 'role_label'}
    metadata = {'auto', 'source_correction_original', 'source_correction_review',
                'reviewed_by', 'reviewed_on', 'source_review_receipt'}
    def claim(row):
        return source_member_binding({key: value for key, value in row.items() if key not in metadata})

    def disjoint(a, b):
        ay, by = a.get('years'), b.get('years')
        return (isinstance(ay, list) and ay and all(type(y) is int for y in ay)
                and isinstance(by, list) and by and all(type(y) is int for y in by)
                and (max(ay) < min(by) or max(by) < min(ay)))

    for manual in (existing or {}).get('students') or []:
        if manual.get('auto') is not False:
            continue
        original = manual.get('source_correction_original')
        if original is not None and (not isinstance(original, dict)
                                    or any(original.get(k) != manual.get(k) for k in source_fields)):
            raise ValueError('Manual member cannot reassign its original PI or source')
        if original is not None:
            if (any(manual.get(key) != value for key, value in original.items() if key not in changes | metadata)
                    or set(manual) - set(original) - changes - metadata):
                raise ValueError('Manual correction changes an immutable extraction field')
        old_name = (original or manual)['name']
        old_decision = legacy.get((manual['pi'], old_name))
        if old_decision in ('rejected', 'held') or legacy.get((manual['pi'], manual['name'])) in ('rejected', 'held'):
            if original:
                out = [candidate for candidate in out
                       if source_member_binding(candidate) != source_member_binding(original)
                       and claim(candidate) != claim(manual)]
            continue
        row = checked_source_member(manual, school, kit)
        carried = {(row['pi'], row['name']): old_decision} if old_decision else {}
        limited = apply_hand_review(apply_hand_review([row], carried), legacy)
        if not limited:
            continue
        row, = limited
        expected = apply_source_corrections([original], existing, school, kit) if original else []
        kept = []
        for candidate in out:
            same_source = all(candidate.get(k) == row.get(k) for k in source_fields)
            if not same_source or candidate.get('name') not in (old_name, row['name']):
                kept.append(candidate)
                continue
            exact_original = original and source_member_binding(candidate) == source_member_binding(original)
            reviewed_result = any(source_member_binding(candidate) == source_member_binding(e) for e in expected)
            if exact_original or reviewed_result or claim(candidate) == claim(row):
                continue
            if disjoint(candidate, row):
                kept.append(candidate)
                continue
            raise ValueError('Manual member conflicts with a changed automatic extraction')
        duplicate = False
        for prior in manuals:
            prior_original = prior.get('source_correction_original')
            if (original and prior_original and source_member_binding(original) == source_member_binding(prior_original)
                    and claim(prior) != claim(row)):
                raise ValueError('Conflicting manual member corrections share one original')
            same_source = all(prior.get(k) == row.get(k) for k in source_fields)
            if same_source and prior['name'] == row['name']:
                if claim(prior) == claim(row):
                    duplicate = True
                elif not disjoint(prior, row):
                    raise ValueError('Conflicting manual member episodes')
        out = kept
        if not duplicate:
            manuals.append(row)
    return out + manuals


def apply_source_corrections(rows, existing, school, kit):
    """Retain exact-source corrections without overriding earlier review limits.

    A standard dated hand_review list may contain source_corrected decisions.
    Only the audit-run date in a row's note is incidental to its binding; all
    source and extraction fields must otherwise match the reviewed original.
    """
    fields = {'name', 'role', 'years', 'quote', 'relationship', 'alumni', 'section',
              'role_basis', 'years_basis', 'observed', 'degree', 'role_label'}
    corrections = []
    for key, decisions in (existing or {}).items():
        if not re.fullmatch(r'hand_review(?:_[0-9]{8}[a-z]?)?', key):
            continue
        if not isinstance(decisions, list):
            raise ValueError('Hand-review decisions must be a list')
        for spec in decisions:
            if not isinstance(spec, dict):
                raise ValueError('Malformed hand-review decision')
            if spec.get('decision') == 'source_corrected':
                corrections.append(spec)
    for spec in corrections:
        original, changes = spec.get('original'), spec.get('changes')
        if (not isinstance(original, dict) or not isinstance(changes, dict) or not changes
                or set(changes) - fields or not all(isinstance(spec.get(k), str) and spec[k].strip()
                                                  for k in ('reviewer', 'date', 'reason'))
                or not all(original.get(k) for k in ('pi', 'name', 'url', 'quote'))
                or spec.get('pi') != original.get('pi') or spec.get('name') != original.get('name')
                or not re.fullmatch(r'[0-9a-f]{64}', str(original.get('sha256') or ''))):
            raise ValueError('Malformed source-bound member correction')
        datetime.date.fromisoformat(spec['date'])

    legacy = recorded_hand_review(existing)
    out = []
    for original_row in rows:
        old_decision = legacy.get((original_row.get('pi'), original_row.get('name')))
        if old_decision in ('rejected', 'held'):
            continue
        matches = [spec for spec in corrections if source_member_binding(original_row) == source_member_binding(spec['original'])]
        if len(matches) > 1:
            raise ValueError('Conflicting source-bound member corrections')
        row = original_row
        if matches:
            spec = matches[0]
            row = dict(row, **spec['changes'])
            row = checked_source_member(row, school, kit)
            row['source_correction_review'] = {k: spec[k] for k in ('reviewer', 'date', 'reason')}
        # An old-name role/membership restriction follows a corrected name.
        carried = {(row.get('pi'), row.get('name')): old_decision} if old_decision else {}
        out.extend(apply_hand_review(apply_hand_review([row], carried), legacy))
    return out


REFRESH_STUDENTS = False   # --refresh-students: a deliberate stage 6 rerun regenerates the students section even after acceptance


def students_closed(school):
    """'lp' | 'native' | None: stage 6 has accepted this school's students, by a lab-page students acceptance or by the native
    membership ledger's judged, accepted draw (tools/native_student_acceptance.py). Once closed, a later audit (stage 7 papers
    work) must not rewrite the students section: new students would reopen stage 6 (owner 2026-12-24)."""
    ap = P.data('labpage-acceptance.json', school)
    acc = read(ap) if ap.exists() else {}
    if ((acc or {}).get('students') or {}).get('accepted'):
        return 'lp'
    import native_student_acceptance as N
    if N.ledger_path(school).exists():
        try:
            _, reviewed, _ = N.latest_judged(N.load(school))
        except (OSError, ValueError, KeyError, TypeError):
            return None
        if reviewed.get('accepted'):
            return 'native'
    return None


def hold_student_proposals(school, rows, closed):
    """Write the students a post-acceptance audit found beside the additions, for the next stage 6 round; nothing reads them."""
    doc = dict(school=school, generated_at=now(), tool='tools/labpage_audit.py',
               held_because=f'stage 6 students accepted ({closed}); the audit kept the accepted students section unchanged. '
                            'Run `labpage_audit.py audit <school> --refresh-students` in a stage 6 round to propose these.',
               students=rows)
    json.dump(doc, open(P.data_w('labpage-student-proposals-held.json', school), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


PREPRINT_DOI = ('10.48550/', '10.1101/', '10.2139/ssrn', '10.21203/rs.', '10.20944/preprints')
PREPRINT_VENUE = re.compile(r'arxiv|medrxiv|biorxiv|ssrn|research square|preprints\.org', re.I)
# A listing that itself presents the work as unpublished: review/submission wording, or a preprint server as the venue.
# Bracketed link labels ('[ Preprint ]', '[arXiv]', '[ PDF ]') are not the venue and are removed first.
LISTED_UNPUBLISHED = re.compile(r'\b(?:in review|under review|under submission|in submission|submitted|manuscript|working paper|arxiv|preprint|corr|medrxiv|biorxiv|ssrn)\b', re.I)


def date_by_listed_venue(adds, today=None):
    """R-PAP-26 for lab-page additions (2026-12-31): a preprint row (a preprint-server DOI, or a preprint server as the venue)
    whose PI's own publications page lists it at a venue in another year within two years is dated by that listed venue
    year, as R-PAP-26 dates a deposit by the PI's DBLP venue record. The page is the PI's own record of the venue version;
    the build then checks the appointment and the window at that year (recovered_dates: date = year). Not when the listing
    itself presents the work as unpublished (in review, submitted, a preprint server as venue), when the listing's own text
    does not carry the year ('2024' or "NeurIPS'24"; a section heading is not the venue), when the listed year is after the
    current year (forthcoming), or when a reviewed Crossref publication date is recorded. Cornell and Utah
    papers rounds (2026-12-31): CVPR 2024 listed, arXiv 2023 row; RLC 2024 listed, arXiv 2023 row; JAMA Netw Open 2026
    listed, medRxiv 2025 row. The preprint year stays in `dated_by`."""
    this_year = int((today or datetime.date.today().isoformat())[:4])
    n = 0
    for a in adds:
        ev = a.get('evidence') or {}
        lp = ev.get('labpage') or {}
        if ev.get('publication_date_source') or a.get('dated_by'):
            continue
        doi = str(a.get('doi') or '').lower()
        if not (doi.startswith(PREPRINT_DOI) or PREPRINT_VENUE.search(str(a.get('venue') or ''))):
            continue
        try:
            y, ly = int(a.get('year')), int(lp.get('listed_year'))
        except (TypeError, ValueError):
            continue
        if ly == y or abs(ly - y) > 2 or ly > this_year:
            continue
        quote = re.sub(r'\[[^\]]{0,40}\]', ' ', str(lp.get('quote') or ''))
        for t in (lp.get('listed_title'), a.get('title')):
            if t:
                quote = quote.replace(str(t), ' ')
        if not quote.strip() or LISTED_UNPUBLISHED.search(quote):
            continue
        if not re.search(rf"(?<!\d){ly}(?!\d)|['\u2019]{ly % 100:02d}(?!\d)", quote):
            continue   # the year must be the listing's own ('2024', "NeurIPS'24"), not a section heading the extractor carried
        if re.search(rf"(?<!\d){y}(?!\d)|['\u2019]{y % 100:02d}(?!\d)", quote):
            continue   # the listing also carries the row's own year ("DCC '23, March 2023" with a cited 2022 work): no single venue year
        a['dated_by'] = dict(rule='R-PAP-26', source='labpage_listing', preprint_year=y, venue_year=ly,
                             url=lp.get('url'), sha256=lp.get('sha256'))
        a['year'] = ly
        n += 1
    return n


def write_audit(school, recs, stu_adds, pap_adds):
    prev_f = P.data('labpage-additions.json', school)
    prev_raw = prev_f.read_bytes() if prev_f.exists() else None
    prev = json.loads(prev_raw.decode('utf-8')) if prev_raw is not None else {}
    closed = None if REFRESH_STUDENTS else students_closed(school)
    pages = cached_title_pages(pap_adds, school)
    fix_titles_from_arxiv(pap_adds, school=school, pages=pages)
    apply_paper_metadata_reviews(pap_adds, prev.get('hand_review_paper_metadata') or [], pages)
    date_by_listed_venue(pap_adds)   # R-PAP-26: a preprint row the PI's page lists at a venue is dated by that venue year
    out = P.data('labpage-audit.jsonl.gz', school)
    with gzip.open(str(out) + '.tmp', 'wt', encoding='utf-8') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(str(out) + '.tmp', out)
    kit_w = Kit(school)
    summ = school_summary(recs, stu_adds, pap_adds)
    decided = recorded_hand_review(prev)
    proposed = [withhold_bio_degree_role(withhold_heading_conflict(kit_w, school, r))
                for r in withheld_if_membership_only(school, stu_adds)]
    proposed = apply_source_corrections(proposed, prev, school, kit_w)
    proposed = preserve_manual_members(proposed, prev, school, kit_w)
    adds = dict(school=school, generated_at=now(), tool='tools/labpage_audit.py', standard='docs/LAB-PAGES.md',
                status='proposed, unreviewed: not read by tools/pi_hierarchy.py until wired (docs/LAB-PAGES.md, integration)',
                rules={'LP-STU-01': RULE_TEXT['LP-STU-01'], 'LP-PAP-01': RULE_TEXT['LP-PAP-01']},
                students=apply_hand_review(proposed, decided), papers=apply_hand_review(pap_adds, decided))
    for k, v in (prev or {}).items():   # recorded hand reviews survive a regeneration
        if k.startswith('hand_review'):
            adds[k] = v
    if closed:
        # stage 7 does not reopen stage 6: the accepted students section is kept byte-for-byte; new finds wait in a side file
        hold_student_proposals(school, adds['students'], closed)
        adds['students'] = list((prev or {}).get('students') or [])
    json.dump(adds, open(P.data_w('labpage-additions.json', school), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    if closed == 'lp' and prev_raw is not None:
        ap_ = P.data('labpage-acceptance.json', school)
        if read(ap_).get('additions_sha256') == hashlib.sha256(prev_raw).hexdigest():
            # the accepted students are unchanged, so they stay wired; a papers kind with new rows loses acceptance (its own stage 7 round)
            print(json.dumps(dict(restamp=restamp(school, root=Path(P.data_w('labpage-acceptance.json', school)).parent, old=prev)), ensure_ascii=False), flush=True)
        else:
            print(f'{school}: labpage-acceptance.json does not name the previous additions file; not restamped (students may be unwired until restamped)', flush=True)
    if onboarding(school):
        # an onboarding school's summary stays in its own file: hierarchy/labpage-audit-summary.json and LABPAGE-AUDIT.md are TRACKED shared build
        # files that only the release rebuild writes (a stage-3 job rewrote them and blocked the release freeze: UChicago PROTOCOL-FRICTION 30)
        json.dump(dict(summ, audited_at=now()), open(P.data_w('labpage-audit-summary-school.json', school), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    else:
        sp = P.data('labpage-audit-summary.json')
        allsum = read(sp) if sp.exists() else {}
        allsum[school] = dict(summ, audited_at=now())
        json.dump(allsum, open(sp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        write_md(allsum)
    print(json.dumps({school: summ}, indent=1, ensure_ascii=False))


RULE_TEXT = {
    'LP-STU-01': ("A person listed on the PI's own lab page (people, members, alumni section; live page or a Wayback id_ capture), "
                  "under a people heading, not the PI, not in a faculty/collaborator/staff section, not another PI of the school, whose "
                  "stated years do not end before 2016 or before the PI's appointment at the school, and who is dated or listed as "
                  "current on a 2016+ capture (undated alumni only when the lab has only ever been at this school) is a lab member: "
                  "the same admission the 2026-10-22 lab-page rows had (labpage-evidence.json, R-STU-01 'researched advisees'), with "
                  "url, sha256 and a verbatim quote naming the person."),
    'LP-PAP-01': ("A paper listed on the PI's own lab publications page whose resolved work carries the PI on the byline, falls in "
                  "the PI's appointment (R-PAP-01) and whose PI authorship lists the school (or page 1 ties the school to the PI) is a "
                  "lab paper with identity 'labpage_listing' (R-PAP-04: the lab's own publications page), exactly the rows "
                  "tools/labpage_recover.py accepts into labpage-recovered.jsonl.gz."),
}


def write_md(allsum):
    order = [s for s in SCHOOLS if s in allsum]
    L = ['# Lab-page audit', '', f'Generated {now()} by `tools/labpage_audit.py`; method and reason codes in `docs/LAB-PAGES.md`.', '',
         '## Lab pages', '', '| school | labs | found | none found | none found by reason |', '|---|---:|---:|---:|---|']
    for s in order:
        x = allsum[s]
        rs = ', '.join(f'{k} {v}' for k, v in sorted(x['lab_page_by_reason'].items(), key=lambda kv: -kv[1]) if k != 'lab_site')
        L.append(f"| {s} | {x['labs']} | {x['lab_page'].get('found', 0)} | {x['lab_page'].get('none_found', 0)} | {rs} |")
    L += ['', '## Students listed on lab pages', '',
          '`removed by strict rule`: proposals the 2026-10-31 rule (undated names in older labs need an explicit current marker) removed.', '',
          '| school | listed | current | alumni | in build | missing (reason: n) | genuinely missing | proposed | removed by strict rule |',
          '|---|---:|---:|---:|---:|---|---:|---:|---:|']
    for s in order:
        x = allsum[s]['students']
        rs = ', '.join(f'{k} {v}' for k, v in sorted(x['missing_by_reason'].items(), key=lambda kv: -kv[1]) if k != 'genuinely_missing')
        L.append(f"| {s} | {x['listed']} | {x['listed_current']} | {x['listed_alumni']} | {x['matched_in_build']} | {rs} | "
                 f"{x['genuinely_missing']} | {x['proposed_additions']} | {x.get('removed_by_strict_current_rule', '-')} |")
    L += ['', '## Papers listed on lab pages', '', '| school | listed | 2016-2026 | lab papers | missing (reason: n) | genuinely missing | proposed |',
          '|---|---:|---:|---:|---|---:|---:|']
    for s in order:
        x = allsum[s]['papers']
        rs = ', '.join(f'{k} {v}' for k, v in sorted(x['missing_by_reason'].items(), key=lambda kv: -kv[1]) if k != 'genuinely_missing')
        L.append(f"| {s} | {x['listed']} | {x['in_window']} | {x['matched_in_lab_papers']} | {rs} | {x['genuinely_missing']} | {x['proposed_additions']} |")
    L += ['', '## Hand-check rounds (acceptance bar: docs/LAB-PAGES.md)', '',
          '| school | round | date | students | membership errors (doubtful = 0.5) | role/year errors | papers | paper errors | result | what changed |',
          '|---|---:|---|---:|---:|---:|---:|---:|---|---|']
    for s_ in order:
        hp = P.data('labpage-handcheck.json', s_)
        if not hp.exists():
            continue
        for k in read(hp).get('rounds') or []:
            st, pa = k.get('students') or {}, k.get('papers') or {}
            L.append(f"| {s_} | {k.get('round')} | {k.get('date')} | {st.get('sampled', '')} | {k.get('membership_score')} | "
                     f"{k.get('role_year_errors')} | {pa.get('sampled', '-')} | {'-' if k.get('paper_score') is None else k['paper_score']} | "
                     f"{k.get('result')} | {str(k.get('label') or '')[:70]} |")
    ext = []
    for s_ in order:
        ap_ = P.data('labpage-acceptance.json', s_)
        if ap_.exists() and read(ap_).get('round_limit_extended_by_owner'):
            ext.append(s_)
    if ext:
        L += ['', f"Round-limit exception (owner, 2026-11-01): {', '.join(ext)} students get rounds 4 and 5 with repairs in place "
                  "(`round_limit_extended_by_owner: 5` in the acceptance file); after round 5 the work stops. Princeton is not included."]
    open(P.data_w('LABPAGE-AUDIT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def cmd_summary():
    sp = P.data('labpage-audit-summary.json')
    write_md(read(sp) if sp.exists() else {})


def cmd_sample(school, kind, n, seed):
    """A random sample of proposed additions with the page text around each quote (students) or the identity, school and
    appointment evidence (papers), for a hand-check round (docs/LAB-PAGES.md, acceptance bar). The seed makes it
    reproducible; every round uses a new seed."""
    import random
    rows = read(P.data('labpage-additions.json', school))[kind]
    random.seed(seed)
    sample = random.sample(rows, min(n, len(rows)))
    kit = Kit(school) if kind == 'students' else None
    for i, r in enumerate(sample, 1):
        if kind == 'students':
            src = r.get('capture_url') or r['sha256']
            try:
                t = kit.lpev.text(school, src)
            except (KeyError, ValueError):
                t = ''
            j = t.find(r['quote'])
            e_ = j + len(r['quote'])   # the name ends the quote: centre the window there (Stanford round 7: a long quote pushed the name out of the 650 printed characters)
            ctx = t[max(0, e_ - 450): e_ + 200] if j >= 0 else '(quote not found)'
            print(f"[{i}] {r['pi']} | {r['name']} | role={r.get('role')} ({r.get('role_basis')}) years={r.get('years')} "
                  f"({r.get('years_basis')}) alumni={r.get('alumni')} pi_from={r.get('pi_first_year')} | {src[:110]}")
            print('     CTX:', ctx.replace('\n', ' ')[:650])
        else:
            ev = r.get('evidence') or {}
            print(f"[{i}] {r['pi']} | {str(r.get('title'))[:110]} ({r.get('title_basis') or 'listed'}) | {r.get('year')} | doi={r.get('doi')}")
            print('     basis:', ev.get('basis'), ev.get('step'), '| via:', str(ev.get('school_via') or ev.get('quotes') or '')[:170],
                  '| app:', ev.get('appointment'))
            lp = ev.get('labpage') or {}
            print('     listed:', str(lp.get('listed_title'))[:110], lp.get('listed_year'), lp.get('url'))

# ---------------------------------------------------------------- membership-only students (2026-11-01, coordinator)
def withhold_roles(rows, years=False):
    """Students wired membership-only: a final round passed on membership but failed on role/year (docs/LAB-PAGES.md). The role
    (and, when the year check failed too, the years) are withheld: null, with a `role_basis` / `years_basis` saying why."""
    out = []
    for r in rows:
        r = dict(r)
        r['role'], r['role_basis'] = None, 'withheld_role_round_failed'
        if years:
            r['years'], r['years_basis'] = None, 'withheld_role_round_failed'
        out.append(r)
    return out


def withheld_if_membership_only(school, rows):
    ap = P.data('labpage-acceptance.json', school)
    if not ap.exists():
        return rows
    k = (json.loads(ap.read_text(encoding='utf-8')).get('students') or {})
    if k.get('accepted') and k.get('scope') == 'membership_only':
        return withhold_roles(rows, years=bool(k.get('years_withheld')))
    return rows


def membership_only(school, decision, root=None):
    """Wire a school's students membership-only: withhold roles in the additions file, record the scope in the acceptance, and
    stamp the new sha256. `decision` carries round, seed, sampled and the error breakdown."""
    d = Path(root) if root else P.SchoolDir(school)
    ap, add = d / 'labpage-acceptance.json', d / 'labpage-additions.json'
    acc = json.loads(ap.read_text(encoding='utf-8'))
    adds = json.loads(add.read_text(encoding='utf-8'))
    adds['students'] = withhold_roles(adds['students'], years=bool(decision.get('years_withheld')))
    raw = (json.dumps(adds, indent=1, ensure_ascii=False)).encode('utf-8')
    add.write_bytes(raw)
    acc['students'] = dict(accepted=True, scope='membership_only', counts=dict(proposed=len(adds['students'])), **decision)
    acc.update(additions_sha256=hashlib.sha256(raw).hexdigest(), additions_generated_at=adds.get('generated_at'))
    ap.write_text(json.dumps(acc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return acc['students']


# ---------------------------------------------------------------- restamp (2026-10-31, coordinator)
def additions_keys(rows, kind):
    """{stable key: the fields that matter} of one kind of additions: students (pi, name) -> role, years; papers (pi, work
    key) -> title, year, doi."""
    out = {}
    for r in rows:
        if kind == 'students':
            out[(r['pi'], names_fold(r['name']))] = (r.get('role'), json.dumps(r.get('years')))
        else:
            out[(r['pi'], r.get('key') or r.get('doi') or norm_title_key(r.get('title')))] = (r.get('title'), r.get('year'), r.get('doi'))
    return out


def names_fold(n):
    import unicodedata
    return re.sub(r'\s+', ' ', ''.join(c for c in unicodedata.normalize('NFKD', str(n)) if not unicodedata.combining(c))).strip().lower()


def norm_title_key(t):
    return re.sub(r'[^a-z0-9]+', ' ', str(t or '').lower()).strip()


def compare_additions(old, new, kind):
    """(removed, added, changed) between the accepted additions and the regenerated ones, by stable key."""
    a, b = additions_keys(old.get(kind) or [], kind), additions_keys(new.get(kind) or [], kind)
    removed = sorted(k for k in a if k not in b)
    added = sorted(k for k in b if k not in a)
    changed = sorted(k for k in a if k in b and a[k] != b[k])
    return removed, added, changed


def find_accepted_file(add_path, sha, repo=None):
    """The additions file with this sha256: the working copy, else the newest git revision of it that hashes to it."""
    import subprocess
    add_path = Path(add_path)
    if hashlib.sha256(add_path.read_bytes()).hexdigest() == sha:
        return json.loads(add_path.read_text(encoding='utf-8'))
    repo = Path(repo or P.CODE)
    rel = str(add_path.resolve().relative_to(repo.resolve()))
    revs = subprocess.run(['git', '-C', str(repo), 'log', '--format=%H', '--', rel], capture_output=True, text=True).stdout.split()
    for h_ in revs:
        blob = subprocess.run(['git', '-C', str(repo), 'show', f'{h_}:{rel}'], capture_output=True).stdout
        if blob and hashlib.sha256(blob).hexdigest() == sha:
            return json.loads(blob.decode('utf-8'))
    return None


def restamp(school, root=None, repo=None, old=None, apply=True):
    """After the additions were regenerated, keep an acceptance valid only when it still describes the file: for every accepted
    kind compare the accepted set with the new one by stable key. A subset with the same fields (rows removed by existing
    rules) is re-stamped with the new sha256 and `restamped_from`; a kind with an added or changed row loses `accepted` (it
    needs a fresh hand-check round). Returns the report."""
    d = Path(root) if root else P.SchoolDir(school)
    ap, add = d / 'labpage-acceptance.json', d / 'labpage-additions.json'
    if not ap.exists():
        return dict(school=school, status='no_acceptance')
    acc = json.loads(ap.read_text(encoding='utf-8'))
    raw = add.read_bytes()
    new_sha = hashlib.sha256(raw).hexdigest()
    if new_sha == acc.get('additions_sha256'):
        return dict(school=school, status='current')
    new = json.loads(raw.decode('utf-8'))
    prev = old if old is not None else find_accepted_file(add, acc.get('additions_sha256'), repo)
    if prev is None:
        return dict(school=school, status='accepted_file_not_found', old_sha=acc.get('additions_sha256'))
    rep = dict(school=school, status='restamped', kinds={})
    for kind in ('students', 'papers'):
        k = acc.get(kind) or {}
        if not k.get('accepted'):
            continue
        rem, addd, chg = compare_additions(prev, new, kind)
        info = dict(removed=len(rem), added=len(addd), changed=len(chg), proposed=len(new.get(kind) or []))
        if addd or chg:
            info['result'] = 'needs_new_round'
            k.update(accepted=False, reason=f"rows added ({len(addd)}) or changed ({len(chg)}) since round {k.get('round')}: "
                     f"a fresh hand-check round is needed", restamped_from=dict(sha256=acc.get('additions_sha256'), added=len(addd), changed=len(chg)))
        else:
            info['result'] = 'subset'
            k['restamped_from'] = dict(sha256=acc.get('additions_sha256'), generated_at=acc.get('additions_generated_at'),
                                       removed=len(rem), reason='rows removed by existing rules on regeneration '
                                       '(appointment periods R-PAP-01/03, strict current rule); no row added or changed')
            k['counts'] = dict(k.get('counts') or {}, proposed=len(new.get(kind) or []))
        acc[kind] = k
        rep['kinds'][kind] = info
    acc.update(additions_sha256=new_sha, additions_generated_at=new.get('generated_at'))
    if apply:
        ap.write_text(json.dumps(acc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return rep


def record_round(spec):
    """Record one hand-check round (docs/LAB-PAGES.md, acceptance bar) in the school's labpage-handcheck.json, and, when the spec
    carries `acceptance` ({kind: decision}), in labpage-acceptance.json stamped with the current additions file's sha256.
    spec: school, round, label, result, membership_score, paper_score, students / papers (sampled, seed, errors, items...)."""
    if spec.get('kind') == 'native_membership':
        import native_student_acceptance as N
        return N.record(spec)
    if ((spec.get('acceptance') or {}).get('students') or {}).get('kind') == 'native_membership':
        raise ValueError('Native membership needs the explicit native recorder and its certified population, not an LP label')
    school = spec['school']
    if spec.get('students') is not None:
        import native_student_acceptance as N
        if N.ledger_path(school).exists():
            N.total_history(school, pending_lp=spec['round'])
    hp, ap, add = P.data_w('labpage-handcheck.json', school), P.data_w('labpage-acceptance.json', school), P.data('labpage-additions.json', school)
    d = json.loads(hp.read_text(encoding='utf-8')) if hp.exists() else {'school': school, 'bar': 'docs/LAB-PAGES.md, acceptance bar (2026-10-31)', 'rounds': []}
    raw = add.read_bytes()
    a = json.loads(raw.decode('utf-8'))
    st, pa = spec.get('students'), spec.get('papers')
    rnd = {'round': spec['round'], 'date': spec.get('date') or TODAY, 'label': spec['label'], 'additions_generated_at': a['generated_at'],
           'students': st and {k: v for k, v in st.items() if k != 'items'}, 'papers': pa and {k: v for k, v in pa.items() if k != 'items'},
           'items': {**(st or {}).get('items', {}), **{('papers_' + k if k != 'papers' else 'papers'): v for k, v in (pa or {}).get('items', {}).items()}},
           'membership_score': spec.get('membership_score'), 'role_year_errors': (st or {}).get('role_or_year_errors'),
           'paper_score': spec.get('paper_score'), 'result': spec['result']}
    if spec.get('note'):
        rnd['note'] = spec['note']
    d['rounds'] = [r for r in d['rounds'] if r['round'] != spec['round']] + [rnd]
    hp.write_text(json.dumps(d, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    if spec.get('acceptance'):
        acc = json.loads(ap.read_text(encoding='utf-8')) if ap.exists() else {}
        acc.update({'school': school, 'decided_at': spec.get('date') or TODAY, 'bar': 'docs/LAB-PAGES.md, acceptance bar',
                    'additions_file': str(Path(os.path.realpath(add)).relative_to(os.path.realpath(P.CODE))),   # school layout: reviewed/ is a link into <CODE>/hierarchy 'additions_generated_at': a['generated_at'],
                    'additions_sha256': hashlib.sha256(raw).hexdigest()})
        acc.update(spec['acceptance'])
        ap.write_text(json.dumps(acc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return rnd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['refresh-robots', 'discover', 'discover-merge', 'history', 'history-merge', 'recover', 'audit', 'audit-chunk', 'audit-merge', 'recover-audit', 'all', 'summary', 'sample', 'restamp', 'record', 'semester-alumni'])
    ap.add_argument('--kind', choices=['students', 'papers'], default='students')
    ap.add_argument('--n', type=int, default=20)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('school', nargs='?')
    ap.add_argument('--pi', nargs='*')
    ap.add_argument('--host', default=None, help='refresh-robots: the ONE host whose stored robots.txt row is refreshed (required, no bulk mode)')
    ap.add_argument('--chunk', type=int, default=0)
    ap.add_argument('--of', type=int, default=1)
    ap.add_argument('--out', default=None)
    ap.add_argument('--pages', nargs='*', default=[], help='semester-alumni: URL:ROLE pairs')
    ap.add_argument('--redo', action='store_true')
    ap.add_argument('--shard', type=int, default=None, help='discover/history: shard i of --of n (PIs whose name hashes to i; shard file, merged by discover-merge)')
    ap.add_argument('--history-in-discover', action='store_true', help='discover: also request the Wayback history (the pre-V4a behaviour)')
    ap.add_argument('--no-first-stop', action='store_true', help='discover: evaluate every candidate site (the pre-V4a behaviour)')
    ap.add_argument('--live-first', action='store_true', help='Live discovery with cached-only Wayback; uncached archive requests remain pending')
    ap.add_argument('--redo-unrecorded', action='store_true', help='discover again every lab the 2026-10-22 pass did not record')
    ap.add_argument('--title-credits', type=int, default=600)
    ap.add_argument('--refresh-students', action='store_true', help='audit: regenerate the students section even after stage 6 accepted the students (a deliberate stage 6 rerun)')
    a = ap.parse_args()
    global REFRESH_STUDENTS
    REFRESH_STUDENTS = a.refresh_students
    if a.live_first:
        os.environ['CS_ATLAS_LABPAGE_LIVE_ONLY'] = '1'
    if a.cmd in ('recover', 'recover-audit', 'all'):  # where a stalled run waits (2026-10-31: Princeton and MIT stalled twice)
        import faulthandler
        faulthandler.dump_traceback_later(900, repeat=True)
    if a.cmd == 'refresh-robots':
        if not a.school or not a.host:
            ap.error('refresh-robots needs a school and one explicit --host (no bulk mode)')
        rec = Kit(a.school).refresh_robots(a.host)
        print(json.dumps(rec))   # logged by the caller's job output and its atlas note
        return 0
    if a.cmd in ('discover', 'all'):
        cmd_discover(a.school, a.pi, a.redo, a.redo_unrecorded, shard=a.shard, of=a.of if a.shard is not None else None,
                     history=a.history_in_discover, first_stop=not a.no_first_stop)
    if a.cmd == 'discover-merge':
        print(json.dumps(dict(school=a.school, records_added=merge_shards(a.school), open=len(__import__('discovery_marker').open_pis(a.school)))))
    if a.cmd == 'history-merge':
        print(json.dumps(dict(school=a.school, records_added=merge_shards(a.school, 'labpage-audit-history.jsonl'))))
    if a.cmd == 'history':
        cmd_history(a.school, a.pi, a.shard, a.of if a.shard is not None else None, a.redo)
    if a.cmd == 'recover':
        cmd_recover(a.school, a.title_credits)
    if a.cmd in ('recover-audit', 'all'):
        cmd_recover_audit(a.school, a.title_credits)
    if a.cmd == 'audit':
        cmd_audit(a.school)
    if a.cmd == 'audit-chunk':
        cmd_audit_chunk(a.school, a.chunk, a.of, a.out, a.pi)
    if a.cmd == 'audit-merge':
        cmd_audit_merge(a.school, a.of, a.out)
    if a.cmd == 'semester-alumni':
        cmd_semester_alumni(a.school, a.pi[0], a.pages, a.out)
    if a.cmd == 'sample':
        cmd_sample(a.school, a.kind, a.n, a.seed)
    if a.cmd == 'summary':
        cmd_summary()
    if a.cmd == 'record':
        print(record_round(json.load(open(a.school)))['result'])  # school = the spec file path
    if a.cmd == 'restamp':
        for s_ in ([a.school] if a.school else list(SCHOOLS)):
            print(json.dumps(restamp(s_), ensure_ascii=False))


if __name__ == '__main__':
    main()
