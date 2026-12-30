"""Metadata cleaning for lab-page publication entries: a byline glued onto a title, personal names read as a venue.

Pure functions; they never decide whether a paper is accepted. Used by hierarchy/labpage-tools-princeton-mit/pubx.py
(entry splitter), tools/labpage_recover.py (accepted rows) and tools/labpage_audit.py (title verification)."""
import json
import re
from functools import lru_cache

import atlas_paths as P

# untracked, so a worktree reads the main checkout's copy; not under labpage_recover.HERE, which a recovery run repoints
LEXICON = P.WORK / 'hierarchy' / 'labpage-tools-epfl-berkeley' / 'name_lexicon.json'  # route-ok: the lab-page name lexicon beside its tools
NOT_GIVEN = {'the', 'on', 'of', 'and', 'in', 'for', 'with', 'to', 'a', 'an', 'data', 'deep', 'learning', 'from', 'by', 'at', 'via', 'we',
             'is', 'are', 'new', 'art', 'can', 'may', 'see', 'self', 'large', 'fast', 'safe', 'all', 'one', 'two', 'open', 'human',
             'game', 'light'}
VENUE_WORD = re.compile(r'\b(?:proceedings|proc|conference|journal|transactions|workshop|symposium|letters|review|arxiv|preprint|'
                        r'magazine|advances|annual|international|icml|neurips|nips|iclr|cvpr|iccv|eccv|acl|emnlp|naacl|sigmod|vldb|'
                        r'osdi|sosp|nsdi|sigcomm|usenix|ccs|stoc|focs|soda|chi|uist|isca|asplos|pldi|popl|icse|fse|kdd|aaai|ijcai|'
                        r'icra|iros|rss|corl|siggraph|jmlr|tpami|ieee|acm|nature|science)\b', re.I)
INITIAL = re.compile(r"[A-Z]\.?(?:-[A-Z]\.?)?")
CAP_WORD = re.compile(r"[^\W\d_a-z](?:[^\W\d_]|['’.-])*")
DANGLING = {'a', 'an', 'the', 'of', 'for', 'in', 'on', 'and', 'or', 'with', 'to', 'from', 'by', 'at', 'via', 'as', 'is', '&'}
SEP = re.compile(r'(?:[\s,;&*†‡+.]|\band\b)*')


@lru_cache(maxsize=1)
def _given():
    lx = json.loads(LEXICON.read_text()) if LEXICON.exists() else {'given': {}}
    return frozenset(k for k, v in lx['given'].items() if (v or 0) >= 5) - NOT_GIVEN


def _is_given(w):
    return w.split('-')[0].lower().strip('.') in _given()


def _person(words):
    """2-4 capitalised words that start with a known given name or an initial and hold no venue word."""
    if not 2 <= len(words) <= 4 or VENUE_WORD.search(' '.join(words)):
        return False
    return all(CAP_WORD.fullmatch(w) for w in words) and bool(INITIAL.fullmatch(words[0]) or _is_given(words[0]))


def _name_patterns(names):
    """Regex bodies of the full names (two words or more) of the PI and the byline, longest first."""
    out = set()
    for n in names:
        w = [x for x in re.split(r'[\s.]+', (n or '').replace('*', ' ')) if x]
        if len(w) >= 2 and ',' not in (n or ''):
            out.add(r'[\s.]*'.join(re.escape(x) for x in w))
    return sorted(out, key=len, reverse=True)


# how a venue that runs on from the last author's name begins ('Conference' alone does not: 'Design Automation Conference')
VENUE_OPENER = re.compile(r'(?:(?i:the)\s+(?=\d|(?i:web conference)))?(?:(?:19|20)\d\d\s+|\d+(?:st|nd|rd|th)\s+)?'
                          r'(?:(?i:ieee|acm|usenix|siam|international|annual|proceedings|advances|neural information|pacific|european|'
                          r'web conference|(?:conference|journal|transactions|symposium|workshop) (?:on|of))\b|[A-Z]{3,}\b|'
                          r'(?<=\d[a-z][a-z] )[A-Z])')


def _after_last_author(rest):
    """The venue in what is left of a byline: 'Jundong Li IEEE Transactions ...' has one more author to lose. None when
    none can be told apart from a name."""
    while True:
        m = re.match(r'([^,;()\d]{2,40})[,;]\s*(?:and\s+)?', rest)
        words = m.group(1).split() if m else []
        if not (2 <= len(words) <= 4 and all(CAP_WORD.fullmatch(w) for w in words) and not VENUE_WORD.search(m.group(1))):
            break
        rest = rest[m.end():]
    if VENUE_OPENER.match(rest):
        return rest
    words = rest.split(' ')
    for k in (2, 3, 4):
        name, tail = words[:k], ' '.join(words[k:])
        if len(name) == k and all(CAP_WORD.fullmatch(w) for w in name) and not VENUE_WORD.search(' '.join(name)) and VENUE_OPENER.match(tail):
            return tail
    first = rest.split()[0] if rest else ''
    if first and not (_is_given(first) or INITIAL.fullmatch(first)) and VENUE_WORD.search(rest.split(',')[0]):
        return rest
    return None


# link labels a publication list prints after the venue ('... CoNEXT, 2026 Annotated slides Slides (PowerPoint)')
LINK_LABELS = re.compile(r'(?:\s+(?:annotated slides|slides(?: \((?:powerpoint|pdf)\))?|pdf|code|video|poster|bibtex|project page|github)(?!\w)\.?)+\s*$',
                         re.I)
MAX_VENUE = 300  # the longest real venue strings ('Proceedings of the ... International Conference on ...') stay well under
TEX_QUOTES = re.compile(r"^\s*(?:``|'')\s*|\s*(?:''|``)\s*$")
REPOSITORY = re.compile(r'(?i)\brepository\b|\bdspace\b|\beprints?\b|\binstitutional\b|\bscholarship@')


def _strip_link_labels(v):
    if not v:
        return v
    out = LINK_LABELS.sub('', v).rstrip(' ,;')
    return out if out else v


def is_repository_venue(v):
    """An index 'venue' that is only the repository holding a copy (an institutional repository), not where it appeared."""
    return bool(v and REPOSITORY.search(v))


def clean_venue(venue, names=()):
    """The venue without personal names: None when it is only the PI's / byline names or a run of personal names; the
    real venue when one follows a leading byline; else unchanged."""
    if not venue:
        return venue
    if len(venue) > MAX_VENUE:  # a paragraph (the entry's abstract) read as the venue
        return None
    v = re.sub(r'\s+', ' ', venue).strip()
    pats = _name_patterns(names)
    pos, hits = SEP.match(v).end(), 0
    while pats:
        for p in pats:
            m = re.compile(p + r'(?![\w-])', re.I).match(v, pos)
            if m:
                pos, hits = SEP.match(v, m.end()).end(), hits + 1
                break
        else:
            # an author not on the list, between commas, ahead of one who is
            m = re.compile(r'([^,;()\d]{2,40})[,;]').match(v, pos)
            words = m.group(1).split() if m else []
            if m and 1 <= len(words) <= 4 and all(CAP_WORD.fullmatch(w) for w in words) and not VENUE_WORD.search(m.group(1)) \
                    and any(re.search(p, v[m.end():], re.I) for p in pats):
                pos = SEP.match(v, m.end()).end()
                continue
            break
    if hits:
        return _strip_link_labels(_after_last_author(v[pos:].strip()))
    # the last author's family name left over in front of the venue: 'A. Gupta Workshop on ...' split after 'A.'
    fams = {w[-1].lower() for w in (re.split(r'[\s.]+', (n or '').split(',')[0].strip()) for n in names) if w and len(w[-1]) > 1}
    first, _, rest = v.partition(' ')
    if first.lower().strip(',') in fams and rest and VENUE_OPENER.match(rest):
        return _strip_link_labels(rest)
    segs = [s.split() for s in re.split(r'\s*[,;&]\s*|\s+and\s+', v.strip(' .*†')) if s.strip()]
    if len(segs) >= 2 and all(_person(s) for s in segs):
        return None
    if len(segs) == 1 and len(segs[0]) == 3 and _person(segs[0]) and _is_given(segs[0][0]) and re.fullmatch(r'[A-Z]\.', segs[0][1]):
        return None  # 'Ali R. Butt'
    return _strip_link_labels(venue)


def _whole(head):
    """A title that can stand after a cut."""
    w = head.split()
    return len(w) >= 4 and not head.endswith(':') and w[-1].lower() not in DANGLING


def _split_at_initial(title, quote):
    """The title ends inside a name: it stops at an initial that the entry follows with '. Surname' and more byline."""
    if not re.search(r'\s[A-Z]$', title):
        return None
    q = re.sub(r'\s+', ' ', quote or '')
    if not re.search(re.escape(title) + r"\.\s+[^\W\d_a-z][\w'’-]+\s*(?:[,;*†]|and\b|$)", q):
        return None
    head, *others = [s.strip() for s in title.split(',')]
    if not all(_person(s.rstrip('*†').split()) for s in others):
        return None
    words = head.split()
    tails = [words[-k:] for k in (3, 2) if len(words) > k and _person([w.rstrip('*†') for w in words[-k:]])]
    tail = next((t for t in tails if _is_given(t[0])), None)
    if tail is None:
        return None
    cut = ' '.join(words[:-len(tail)]).rstrip(' .;:-–')
    return cut if _whole(cut) else None


def clean_title_byline(title, names=(), quote=None):
    """The title without a byline glued to its end; unchanged unless the entry shows the split inside an author's
    initial, or two or more of the PI's / byline names end it."""
    if not title:
        return title
    title = TEX_QUOTES.sub('', title).strip() or title  # ``Title'' from a BibTeX-rendered list
    cut = _split_at_initial(title.rstrip(' .'), quote)
    if cut:
        return cut
    t = title.rstrip(' .')
    m = re.search(r'\s+by\s+[A-Z]$', t)  # 'Title by X' cut inside 'Title by X. Jin, Y. Park, ...'
    if m and quote and re.search(re.escape(t) + r"\.\s+[^\W\d_a-z][\w'’-]+\s*[,;]", re.sub(r'\s+', ' ', quote)) and _whole(t[:m.start()]):
        return t[:m.start()]
    pats, head, hits = _name_patterns(names), title.rstrip(' .,;*†'), 0
    while pats:
        for p in pats:
            m = re.search(r'(?<![\w-])' + p + r'$', head, re.I)
            if m:
                head, hits = re.sub(r'(?:[\s,;&*†‡+]|\band\b)+$', '', head[:m.start()]), hits + 1
                break
        else:
            break
    return head if hits >= 2 and _whole(head) else title
