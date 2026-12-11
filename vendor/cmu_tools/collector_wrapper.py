# Vendored 2026-10-30 from /n/fs/resemble/maxent-grpo/.research-sweeps/claude-cmu-20261017/tools/collector_wrapper.py (sha256 73b55a6cf239c301ffe6467c42bc8d5c56b01a7de272b76d6c85b689b3793c92); see vendor/PROVENANCE.tsv and tools/vendor_sync.py.
"""The Princeton collector (homogenizing-science/scripts/collect_princeton_fulltext_expanded.py), unchanged on disk,
run for the CMU and EPFL catalogs with these additions:

- The repositories' signed-URL file stores are approved redirect targets: KiltHub / Figshare
  (ndownloader.figshare.com -> s3-eu-west-1.amazonaws.com/pstorage-cmu-348901238291901/...) and Infoscience
  (infoscience.epfl.ch/bitstreams/<uuid>/download -> cf002.cdn.4science.cloud/4s-assetstore-epfl-prod/...).
  Their robots.txt answers 403 because the stores refuse every request without a signed key, which the collector
  would read as "disallow all". The origin's robots.txt, checked on the first hop, governs (ndownloader.figshare.com
  has none; infoscience.epfl.ch allows /bitstreams). The stores get a rule set allowing only the repository's own
  storage path, and the collector's per-host pacing (3 s) still applies.
- The response size limit is 500 MiB instead of 100 MiB: 22 SCS dissertations exceed 100 MiB (the largest 473 MiB).
- Infoscience files come through its REST API, the machine interface robots.txt leaves open:
  /bitstreams/<uuid>/download (the web front end) is requested as /server/api/core/bitstreams/<uuid>/content, and
  web pages (/handle/, /record/, /items/, /entities/) are not fetched. The web front end answered with an empty
  HTTP 202 (its bot challenge) on and off on 2026-10-19 while the REST API served the earlier harvest for hours.
  infoscience.epfl.ch is asked at most once per 10 s, and an empty 202 pauses it for the rest of the pass (as the
  collector does for HTTP 429); nothing works around a challenge.
- bioRxiv and medRxiv are asked at most once per 15 s (2026-10-21): at the collector's 3 s bioRxiv answered HTTP 429 and
  was paused for every pass, leaving several hundred preprint candidates untried.
- web.archive.org is asked at most once per 6 s (2026-10-21: MIT's 566 Wayback copies at 3 s, beside the CDX lookups,
  got the host's connections refused by the Archive).
- A 403 from a signed file store is a per-file refusal (an embargoed or restricted KiltHub / Infoscience file): it does not
  count toward the three failures that pause a host for the pass (2026-10-21: four 403s paused the KiltHub store and 218
  Figshare files were skipped).
- Slow hosts never hold a pass: a host whose robots.txt crawl delay would make a worker wait more than MAX_WAIT
  (aaai.org asks for 43,200 s; on 2026-10-19 two AAAI papers kept a CMU pass open for over 12 hours) is asked at
  most once per crawl delay across passes (last request times in <out>/staged/slow-host-last.json); in between, its
  works fail at once as source_paused and the next pass's requeue asks again.
- Requeue at the start of each pass: attempts that failed only because a source was paused (source_paused), because
  Infoscience answered an empty 202, or because a redirect went to one of the stores above before they were
  approved, are removed for works still without a copy, so this pass asks again. Every removed row is kept in
  <out>/staged/requeued-attempts.jsonl.

Usage: the collector's own arguments (--out, --skip-candidate-import, --workers ...).
"""
import json, re, sqlite3, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / 'homogenizing_scripts'
sys.path.insert(0, str(SCRIPTS))
import collect_princeton_fulltext_expanded as c
from protego import Protego

# 2026-11-03: dspace.mit.edu (DSpace 7, the same host family as Infoscience) answers /server/api/core/bitstreams/<uuid>/content with a
# 302 to its signed file store cf003.cdn.4science.cloud/4s-assetstore-prod--mit--dspace/...; the 1,106 copies of 2026-10-21..23 came that
# way, but this wrapper approved only cf002 (EPFL) and every MIT bitstream failed at 'Redirect or URL outside the evidence-approved
# public hosts: cf003.cdn.4science.cloud'. The origin's robots.txt (dspace.mit.edu allows /server/api) still governs the first hop; the
# store gets the same path-limited rule set as the others, so no other tenant of the CDN is reachable.
DELIVERY = {'s3-eu-west-1.amazonaws.com': '/pstorage-cmu-348901238291901/',
            'cf002.cdn.4science.cloud': '/4s-assetstore-epfl-prod/',
            'cf003.cdn.4science.cloud': '/4s-assetstore-prod--mit--dspace/'}
# 2026-10-30: dspace.mit.edu (HTTP 429 at 3 s; Open Access Articles manuscripts of MIT's IEEE / ACM / Springer papers) at
# one request per 15 s, bioRxiv / medRxiv slowed from 15 s to 30 s (429 again at 15 s); a 429 still pauses the host for the
# pass and the pass-start requeue asks again next pass
MIN_DELAY = {'infoscience.epfl.ch': 10.0, 'www.biorxiv.org': 30.0, 'www.medrxiv.org': 30.0, 'web.archive.org': 6.0, 'dspace.mit.edu': 15.0,
             'arxiv.org': 15.0}  # 2026-11-06 (owner): arxiv.org robots.txt Crawl-delay 15, one clock for all clients (host_throttle.SHARED_INTERVAL); /pdf/<id> only
MAX_WAIT = 300.0
# 2026-11-02: hosts that answer every automated request with a refusal. They are not asked at all: the attempt is recorded at once,
# with a detail the pass-start requeue does not clear (it is not 'source_paused:'), and review_access reads it as a bot challenge
# (ledger reason open_copy_bot_challenge). Wiley: HTTP 403 on every request in the logs of all six stores, burning three attempts
# a pass before the host paused.
BLOCKED_HOSTS = {'onlinelibrary.wiley.com': 'answers HTTP 403 (a bot challenge) to every automated request; not asked (recorded 2026-11-02)'}
# ETH Research Collection, 2026-12-06: its page says access is 'temporarily restricted from your location / your provider' for automated traffic.
# Not asked by any route: not directly, not through its handles, not as a redirect target (__init__ puts these hosts in self.blocked).
RESTRICTED = 'restricts access from our network because of automated traffic; not asked (recorded 2026-12-06)'
BLOCKED_HOSTS.update({h: RESTRICTED for h in ('www.research-collection.ethz.ch', 'research-collection.ethz.ch')})
BLOCKED_HANDLES = re.compile(r'^https?://hdl\.handle\.net/20\.500\.11850/')
IS_BITSTREAM = re.compile(r'^https?://infoscience\.epfl\.ch/bitstreams/([0-9a-f-]{36})/download')
IS_PAGE = re.compile(r'^https?://infoscience\.epfl\.ch/(?:handle|record|items|entities)/')
CHALLENGE = 'HTTP 202 with an empty body (the site\'s bot challenge); retry in a later pass'
c.PUBLIC_REDIRECT_HOSTS |= set(DELIVERY)
_init, _get, _pause = c.PublicClient.__init__, c.PublicClient.get, c.PublicClient.pause


RATE_429 = 'HTTP 429; retry later per server guidance'


class _Blocked(dict):
    """The client's paused hosts. An HTTP 429 (the collector's own entry, RATE_429) is a timed cooldown shared by every loop
    (host_throttle.py), not a pause for the rest of the pass: a cooldown up to WAIT_MAX is waited out inside the host lock and the
    host is asked again; a longer one (repeated 429s) pauses it as before until it ends. Every other entry is permanent for the
    pass, as in the collector."""

    def __init__(self):
        super().__init__()
        self._cool = set()

    def __setitem__(self, key, value):
        if key == 'arxiv.org' and value == RATE_429:
            # owner rule 2026-11-06: arxiv.org stops on the first 429 (no timed retry); the cooldown is still recorded for the other loops
            try:
                HT.record_429(key)
            except OSError:
                pass
            value = 'HTTP 429 from arxiv.org: stopped for this pass (owner rule)'
        elif value == RATE_429:
            try:
                HT.record_429(key)
            except OSError:
                pass
            self._cool.add(key)
        super().__setitem__(key, value)

    def _drop(self, key):
        self._cool.discard(key)
        dict.pop(self, key, None)

    def __contains__(self, key):
        try:
            left = HT.cooldown_left(key)   # another process's 429 counts too
        except OSError:
            left = 0.0
        if left > 0 and not dict.__contains__(self, key):
            dict.__setitem__(self, key, RATE_429)
            self._cool.add(key)
        if key in self._cool:
            if left > HT.WAIT_MAX:
                return True
            if left > 0:
                time.sleep(left + 1)
            self._drop(key)
            return False
        return dict.__contains__(self, key)


def __init__(self, out, allowed):
    _init(self, out, allowed)
    self.blocked = _Blocked()
    for host, why in BLOCKED_HOSTS.items():
        if why == RESTRICTED:
            self.blocked[host] = why
    for host, prefix in DELIVERY.items():
        self.rules[host] = Protego.parse(f'User-agent: *\nAllow: {prefix}\nDisallow: /\n')


def pause(self, key, delay):
    delay = max(delay, MIN_DELAY.get(key, 0))
    if delay <= MAX_WAIT:
        if key in MIN_DELAY:   # the hosts that rate-limit us: one request clock for all loops, not one per process
            try:
                time.sleep(HT.reserve(key, delay))
                self.last[key] = time.monotonic()
                return
            except OSError:
                pass
        return _pause(self, key, delay)
    path = self.out / 'staged' / 'slow-host-last.json'
    with self.guard:
        last = json.loads(path.read_text()) if path.exists() else {}
        if time.time() - last.get(key, 0) < delay:
            self.blocked[key] = f'robots.txt asks for {delay:.0f} s between requests; asked again in a later pass'
            raise RuntimeError('source_paused: ' + self.blocked[key])
        last[key] = time.time()
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(last, indent=1)); tmp.replace(path)
    self.last[key] = time.monotonic()


def get(self, url, limit=500 * 1024 * 1024):
    blocked = BLOCKED_HOSTS.get((urlsplit(url).hostname or '').lower())
    if blocked:
        raise ValueError(f'host_blocked: {urlsplit(url).hostname} {blocked}')
    if BLOCKED_HANDLES.match(url):
        raise ValueError(f'host_blocked: www.research-collection.ethz.ch {RESTRICTED}')
    m = IS_BITSTREAM.match(url)
    if m:
        url = f'https://infoscience.epfl.ch/server/api/core/bitstreams/{m.group(1)}/content'
    if IS_PAGE.match(url):
        raise ValueError('Infoscience web page not fetched: its files come through the REST API (/server/api)')
    try:
        data, final, ctype = _get_following(self, url, limit)
    except c.requests.HTTPError as e:
        store = urlsplit(e.response.url).hostname if e.response is not None else ''
        if store in DELIVERY and e.response.status_code == 403:
            # The signed store refuses one restricted or embargoed file, not every request: this must not count toward
            # the three failures that pause the store for the rest of the pass (it served other files in the same pass).
            with self.guard:
                self.failures[store] = max(0, self.failures[store] - 1)
                if self.blocked.get(store) == 'Repeated access or network failures' and self.failures[store] < 3:
                    del self.blocked[store]
            raise ValueError('Signed file store refused this file (HTTP 403): restricted or embargoed') from None
        if store == HANDLE and e.response.status_code >= 500:
            # One handle whose own prefix service is down (hdl.handle.net/10371/...), not the resolver: it must not pause the links to every
            # other repository (2026-12-06: 403 of one round's links were never asked).
            with self.guard:
                self.failures[store] = max(0, self.failures[store] - 1)
                if self.blocked.get(store) == 'Repeated access or network failures' and self.failures[store] < 3:
                    del self.blocked[store]
        if urlsplit(url).hostname == 'arxiv.org' and e.response is not None and e.response.status_code == 403:
            self.blocked['arxiv.org'] = 'HTTP 403 from arxiv.org: stopped for this pass (owner rule)'
        raise
    host = urlsplit(final).hostname or ''
    if host in MIN_DELAY and not data:
        self.blocked[host] = CHALLENGE
        raise RuntimeError('source_paused: ' + CHALLENGE)
    if not data:
        # an empty 2xx answer is never a paper: figshare.com and arodes.hes-so.ch answer an empty HTTP 202 (a WAF bot
        # challenge, 2026-10-30). The host is paused for the pass and the attempt is recorded as a challenge, which the
        # pass-start requeue does not ask again (nothing works around a challenge).
        self.blocked[host] = CHALLENGE_FINAL
        raise ValueError(CHALLENGE_FINAL)
    if 'html' in (ctype or '').lower() and b'<' not in data[:512] and data.lstrip()[:1] == b'<':
        data = data.lstrip()  # www.osti.gov pages open with > 512 bytes of whitespace: the collector's HTML test reads the first 512
    _TIER.final = final  # the URL the file came from (the identity rule's arXiv check)
    return data, final, ctype


# Redirects (2026-10-30): the collector follows a redirect only to a host some candidate of the catalog already names.
# 680 lab papers stopped at 'Redirect or URL outside the evidence-approved public hosts'. Approved now, per redirect:
#   - the same site: the target's registrable domain equals the requested URL's (www.psyarxiv.com <- psyarxiv.com,
#     ijcai.org <- www.ijcai.org, publications.ri.cmu.edu <- www.ri.cmu.edu, backoffice.biblio.ugent.be <- biblio.ugent.be)
#   - the Handle System (hdl.handle.net) and the DOI resolver (doi.org) resolving to the record's registered home, when
#     that home is not a publisher host (review_access.PUBLISHERS) and not a login / identity provider (LOGIN_HOST)
#   - documented moves of one site: biorobotics.ri.cmu.edu -> biorobotics.org (the CMU Biorobotics Lab's site),
#     lirias.kuleuven.be -> kuleuven.limo.libis.be (KU Leuven's Lirias records served by its library system LIBIS)
# robots.txt (with the AI-crawler groups above), the per-host pacing and the title check apply on the new host as on any.
OUTSIDE = 'Redirect or URL outside the evidence-approved public hosts: '
MOVES = {'biorobotics.ri.cmu.edu': {'biorobotics.org', 'www.biorobotics.org'}, 'lirias.kuleuven.be': {'kuleuven.limo.libis.be'}}
RESOLVERS = {'hdl.handle.net', 'doi.org', 'dx.doi.org'}
LOGIN_HOST = re.compile(r'(?:^|[.-])(?:idp|login|auth|sso|shibboleth|wayf|openathens|signin|accounts|myaccount|cas|ezproxy|secure)(?:[.-]|$)')
PUBLISHER = re.compile(r'(?:^|\.)(?:acm\.org|ieee\.org|sciencedirect\.com|elsevier\.com|springer\.com|nature\.com|wiley\.com|tandfonline\.com|'
                       r'sagepub\.com|ssrn\.com|cambridge\.org|oup\.com|jstor\.org|science\.org|cell\.com|annualreviews\.org|informs\.org|aps\.org|'
                       r'iop\.org|siam\.org|pnas\.org|degruyter\.com|emerald\.com|worldscientific\.com|direct\.mit\.edu|ams\.org|asme\.org|'
                       r'ascelibrary\.org|aip\.org|acs\.org|rsc\.org|karger\.com|lww\.com|jamanetwork\.com|bmj\.com|thelancet\.com|optica\.org|'
                       r'osapublishing\.org|spiedigitallibrary\.org|researchgate\.net|semanticscholar\.org|scitation\.org|igi-global\.com|'
                       r'inderscience\.com|liebertpub\.com|royalsocietypublishing\.org|mdpi\.com|frontiersin\.org|amazonaws\.com|primo\.exlibrisgroup\.com)$')
CC2 = {'ac', 'co', 'edu', 'gov', 'org', 'com', 'net', 'or', 'ne', 'go'}
# Owner 2026-12-10 ("turn on 1 and 2"): (1) MDPI's open-access PDFs, which www.mdpi.com serves from its file host mdpi-res.com (493 papers
# refused); (2) open repositories that redirect to their own file store or to the repository a resolver names (about 500 papers). Pairs of
# (origin, target) patterns, both full-host regexes. Logins and publishers stay closed (checked before these); robots.txt, pacing and the
# title check apply on the target as on any host.
APPROVED_MOVES = [(re.compile(o), re.compile(t)) for o, t in [
    (r'(?:www\.)?mdpi\.com|doi\.org|dx\.doi\.org', r'mdpi-res\.com'),                               # (1) MDPI file host
    (r'sonar\.ch', r'(?:www\.|doc\.)?rero\.ch|sussex\.figshare\.com'),                             # SONAR (Swiss repositories) -> RERO DOC
    (r'resolver\.sub\.uni-goettingen\.de', r'publications\.goettingen-research-online\.de'),        # Goettingen resolver -> its repository
    (r'urn\.kb\.se', r'[a-z]+\.diva-portal\.org'),                                                 # Swedish URN resolver -> DiVA repositories
    (r'(?:www\.)?(?:psyarxiv|edarxiv)\.(?:com|org)', r'osf\.io|(?:www\.)?psyarxiv\.(?:com|org)'),     # OSF preprint servers
    (r'sro\.sussex\.ac\.uk', r'sussex\.figshare\.com'),                                             # Sussex repository -> its figshare
    (r'(?:www\.)?osti\.gov', r'publications\.anl\.gov|lss\.fnal\.gov'),                              # OSTI -> national laboratory repositories
    (r'(?:[a-z0-9-]+\.)?repo\.nii\.ac\.jp|hdl\.handle\.net',
     r'[a-z0-9]+\.compat\.objectstorage\.ap-tokyo-1\.oraclecloud\.com'),                           # JAIRO Cloud repositories -> their file store
    (r'(?:authors\.library|resolver)\.caltech\.edu', r's3\.us-west-2\.amazonaws\.com'),             # CaltechAUTHORS -> its file store
    (r'ntrs\.nasa\.gov|hdl\.handle\.net', r'sti-public\.s3\.us-gov-west-1\.amazonaws\.com'),        # NASA NTRS -> its file store
    (r'ndownloader\.figshare\.com', r's3-[a-z0-9-]+\.amazonaws\.com'),                              # figshare downloads -> figshare's store
]]


def site(h):
    p = (h or '').lower().split('.')
    return '.'.join(p[-3:]) if len(p) >= 3 and len(p[-1]) == 2 and p[-2] in CC2 else '.'.join(p[-2:])


def redirect_ok(origin, target):
    if not target or LOGIN_HOST.search(target) or re.search(r'login|signin|auth', target):
        return False
    if target in MOVES.get(origin, ()):
        return True
    if any(o.fullmatch(origin or '') and t.fullmatch(target) for o, t in APPROVED_MOVES):
        return True
    if site(origin) == site(target) and not PUBLISHER.search(target):
        return True
    return origin in RESOLVERS and not PUBLISHER.search(target)


HANDLE = 'hdl.handle.net'


def seed_handle_robots(self, host):
    """The repository host a Handle resolved to (owner 2026-11-17: follow hdl.handle.net only to the resolved repository host, and only where that
    host's robots.txt allows the target): its robots.txt is read once, with redirects NOT followed. 200 -> its rules; 404 or any other 4xx that is not
    401/403/429 (an error page such as dr.ntu.edu.sg's HTTP 405) -> no rules, as the owner ruled for NTU on 2026-11-14. A robots redirect, 401/403 (the
    collector reads it as disallow-all), 429, 5xx or a network error is left to the collector's own robots code (paused host, retry later); a 429 keeps
    its shared cooldown and nothing here works around it. The ClaudeBot / anthropic-ai groups apply through c.Protego (AI_AGENTS below)."""
    if host in self.rules:
        return
    lock, key = self.get_lock(host)
    with lock:
        if host in self.rules or key in self.blocked:
            return
        self.pause(key, 3.0)
        try:
            r = self.session().get('https://' + host + '/robots.txt', timeout=(10, 25), allow_redirects=False)
        except c.requests.RequestException:
            return
        if r.status_code == 200:
            text = r.text
        elif 400 <= r.status_code < 500 and r.status_code not in (401, 403, 429):
            text = ''
        else:
            return
        (self.out / 'sources').mkdir(parents=True, exist_ok=True)
        (self.out / 'sources' / (host + '-robots.txt')).write_text(text)
        self.rules[host] = c.Protego.parse(text)


CHALLENGE_FINAL = 'HTTP 202 with an empty body (the site\'s bot challenge); the host is not asked again'


def _get_following(self, url, limit):
    origin = urlsplit(url).hostname or ''
    for _ in range(4):
        try:
            return _get(self, url, limit)
        except ValueError as e:
            m = str(e)
            target = m[len(OUTSIDE):].strip() if m.startswith(OUTSIDE) else None
            if not target or target in self.allowed or not redirect_ok(origin, target):
                raise
            with self.guard:
                self.allowed.add(target)
            if origin == HANDLE:
                seed_handle_robots(self, target)
    return _get(self, url, limit)


c.PublicClient.__init__, c.PublicClient.get, c.PublicClient.pause = __init__, get, pause

# robots.txt groups naming Anthropic's crawlers bind this client too (2026-10-30, owner: never bypass a robots.txt rule,
# including rules naming ClaudeBot or anthropic-ai; hal.science, for one, disallows / for them while allowing '*'). Every
# rule set the collector parses answers can_fetch only when the client's own user agent AND each of these may fetch the URL;
# a refusal is the collector's usual 'robots.txt disallows URL' (access review: robots_disallow).
AI_AGENTS = ('ClaudeBot', 'anthropic-ai', 'Claude-Web', 'Claude-User', 'Claude-SearchBot')


class _AIRules:
    def __init__(self, rules):
        self._rules = rules

    def can_fetch(self, url, user_agent):
        return self._rules.can_fetch(url, user_agent) and all(self._rules.can_fetch(url, a) for a in AI_AGENTS)

    def __getattr__(self, name):
        return getattr(self._rules, name)


class _ProtegoAI:
    @staticmethod
    def parse(content):
        return _AIRules(Protego.parse(content))


c.Protego = _ProtegoAI


# Landing pages (2026-10-30): the collector follows a landing page's one PDF link. Its parser took the citation_pdf_url
# meta tag, else DSpace '/bitstream/' links; 2,994 lab papers ended at 'no unambiguous primary PDF link'. Sampled pages
# (fulltext-push/review-20261029, 2026-10-30): most are repository records without a file (PubMed, eprints, Pure, CDS,
# Zenodo datasets) and stay so, but author and lab pages (vhil.stanford.edu 'View PDF', web.stanford.edu/~user/...html)
# and IRIS / DSpace-CRIS repositories (/retrieve/<uuid>/<file>.pdf) carry exactly one PDF the old parser skipped. Tiers:
#   citations  citation_pdf_url, bepress_citation_pdf_url, eprints.document_url (a .pdf) meta tags
#   pdfs       DSpace '/bitstream/' PDF links; else <link type="application/pdf">; else every <a> whose path ends in .pdf
#              (or is a /retrieve/ or /bitstreams/ file) and is not a supplement, slides or poster
# The collector still requires exactly one distinct link, and the title check on the downloaded file applies.
NOT_ARTICLE = re.compile(r'supp|slide|poster|present|handout|appendi|errat|abstract[-_.]|cover|flyer|cv[-_.]|resume|syllabus|\.ppt|privacy|'
                         r'datenschutz|protection|licen[cs]e|terms|conditions|policy|sponsor|brochure|cfp|call[-_]?for|program(?:me)?[-_.]|'
                         r'schedule|agenda|form[-_.]|guidelines|template|manual|newsletter|annual[-_]?report', re.I)
# A PDF reached through the new tiers (a <link type=application/pdf>, or the page's one PDF anchor) counts only when the
# collector's identity check finds the catalog title (or DOI) in it: on 2026-10-30, 21 of 27 such files whose title
# was not found were repository privacy statements, licence pages, a conference sponsorship flyer or another paper.
_TIER = __import__('threading').local()


class Links(c.base.HTMLParser):
    def __init__(self):
        super().__init__(); self.citations = []; self._bit = []; self._link = []; self._any = []
        _TIER.loose = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        name = (a.get('name') or '').lower()
        if tag == 'meta' and a.get('content') and (name in ('citation_pdf_url', 'bepress_citation_pdf_url') or
                                                   (name == 'eprints.document_url' and a['content'].lower().split('?')[0].endswith('.pdf'))):
            self.citations.append(a['content'])
        href = (a.get('href') or '').strip()
        if tag == 'link' and href and (a.get('type') or '').lower() == 'application/pdf':
            self._link.append(href)
        if tag == 'a' and href and not href.lower().startswith(('mailto:', 'javascript:', '#')):
            path = urlsplit(href).path.lower()
            if '.pdf' in href.lower() and '/bitstream/' in href:
                self._bit.append(href)
            elif (path.endswith('.pdf') or re.search(r'/retrieve/[0-9a-f-]{20,}/[^/]+\.pdf$|/bitstreams/[0-9a-f-]{36}/download$', path)) \
                    and not NOT_ARTICLE.search(path.rsplit('/', 1)[-1]):
                self._any.append(href)

    @property
    def pdfs(self):
        out = self._bit or self._link or self._any
        _TIER.loose = bool(out) and not self.citations and not self._bit
        return out


_check_identity, _process_work = c.base.check_identity, c.process_work


# Download-time identity rule (local edit 2026-10-31, owner): a file whose catalog title the collector's own check did
# not find (identity 'provider_link_only_review_pending') goes through the automatic rule of
# fulltext-push/identity_rule.py, the module identity_review.py uses for the copies already in the catalogs:
#   pass       counted, with the rule's identity tag (auto_title_author_page1 / auto_arxiv_id_doi_mapping)
#   fail       never counted: the attempt fails as 'identity unconfirmed: <reason>' (access review: identity_mismatch),
#              the work stays queued for its other candidates, and the file leaves objects/ for
#              quarantine/identity-rejected/ (manifest.jsonl; the newest REJECT_KEEP files are kept, older ones pruned;
#              a file another downloaded work also uses stays where it is)
#   undecided  (no text layer, or neither a first author nor a DOI known) keeps the pending state, as before
# A PDF reached through the new landing-page tiers is never kept without evidence (undecided is rejected there too).
CODE_ROOT = Path(__file__).resolve().parents[2]
if str(CODE_ROOT / 'fulltext-push') not in sys.path:
    sys.path.append(str(CODE_ROOT / 'fulltext-push'))
if str(CODE_ROOT / 'tools') not in sys.path:
    sys.path.append(str(CODE_ROOT / 'tools'))
import host_throttle as HT  # noqa: E402  (pacing and 429 cooldowns shared by the loops)
import atlas_paths as P  # noqa: E402  (the data slots: FT_RAW is the main checkout's raw/ whatever checkout or snapshot this runs from)
import identity_rule as IR  # noqa: E402
import publisher_licence as PL  # noqa: E402  (a publisher is asked only for a copy with a recorded licence)
REJECT_KEEP = 500
_REJECT_LOCK = __import__('threading').Lock()


def _s2_cache():
    try:
        import s2_key_lookup as s2k
        return s2k.CACHE
    except Exception:
        return None


def _reject(row, path, ev, why):
    import os
    store = Path(path).parents[1]
    rel = str(Path(path).relative_to(store))
    qdir = store / 'quarantine' / 'identity-rejected'
    with _REJECT_LOCK:
        shared = False
        try:
            db = sqlite3.connect(f'file:{store / "catalog.sqlite"}?mode=ro', uri=True, timeout=60)
            shared = bool(db.execute("SELECT 1 FROM works WHERE file_path=? AND status IN ('downloaded','fulltext_xml') AND id<>? LIMIT 1",
                                     (rel, row['id'])).fetchone())
            db.close()
        except sqlite3.Error:
            shared = True  # unsure: leave the file where it is
        moved = None
        if not shared and Path(path).exists():
            moved = str(Path('quarantine') / 'identity-rejected' / Path(path).name)
            qdir.mkdir(parents=True, exist_ok=True)
            os.rename(path, store / moved)
        qdir.mkdir(parents=True, exist_ok=True)
        with open(qdir / 'manifest.jsonl', 'a') as m:
            m.write(json.dumps(dict(at=datetime.now(timezone.utc).isoformat(), work_id=row['id'], title=row.get('title'), doi=row.get('doi'),
                                    object=rel, kept_as=moved, shared_file=shared, why=why, evidence=ev,
                                    final_url=getattr(_TIER, 'final', None))) + '\n')
        files = sorted((f for f in qdir.iterdir() if f.suffix == '.pdf'), key=lambda f: f.stat().st_mtime)
        for f in files[:max(0, len(files) - REJECT_KEEP)]:
            f.unlink()  # a rejected file is not a paper; the manifest keeps its record


# Renamed preprints (owner 2026-12-11, "Renamed-preprint rule: accept a preprint as the paper when the title changed but the
# identity is otherwise proven"): the base check refuses an arXiv copy whose embedded first-page title differs from the
# catalog title (a preprint retitled at publication). Such a copy is kept only when the arXiv id is the paper's own: the id
# in the URL it was downloaded from, the arXiv stamp on page 1 and the id the work's own DOI maps to (Semantic Scholar /
# OpenAlex, or an arXiv DOI itself) are one id, and the first author is on page 1 (identity_rule.judge 'pass_arxiv').
# Anything less keeps the refusal. IACR and other hosts are not covered (no page-1 id stamp to bind).
RETITLED = 'Embedded first-page article title differs from catalog title'
RETITLED_TAG = 'auto_arxiv_id_doi_mapping_retitled'
_ARXIV_URL = re.compile(r'(?:^https?://(?:www\.|export\.)?arxiv\.org/(?:pdf|abs)/|^https://storage\.googleapis\.com/arxiv-dataset/arxiv/arxiv/pdf/\d{4}/)'
                        r'(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?$', re.I)


def _retitled_preprint(row, path):
    """RETITLED_TAG when the renamed-preprint rule proves the copy, else None."""
    m = _ARXIV_URL.search(getattr(_TIER, 'final', None) or '')
    if not m:
        return None
    doi = str(row.get('doi') or '')
    mapped = doi.lower().split('arxiv.', 1)[1] if doi.lower().startswith('10.48550/arxiv.') else IR.mapped_arxiv(doi, _s2_cache(), P.FT_RAW / 'ledger_openalex.jsonl')
    mapped = re.sub(r'v\d+$', '', mapped) if mapped else None
    if mapped != m.group(1):
        return None
    store = Path(path).parents[1]
    first, auth = IR.first_author(CODE_ROOT, store.name, row['id'], row.get('title'), doi, catalog=store / 'catalog.sqlite')
    if not first or not auth:
        return None
    verdict, ev = IR.judge(IR.page_text(path, 1, 1), row.get('title'), first, doi, getattr(_TIER, 'final', None), mapped,
                           p12=IR.page_text(path, 1, 2), author_authoritative=auth)
    return RETITLED_TAG if verdict == 'pass_arxiv' and ev.get('arxiv_stamp') == m.group(1) else None


def check_identity(row, path):
    loose, _TIER.loose = getattr(_TIER, 'loose', False), False
    try:
        identity = _check_identity(row, path)
    except ValueError as e:
        if str(e) == RETITLED and (tag := _retitled_preprint(row, path)):
            return tag
        raise
    if identity != IR.PENDING:
        return identity
    store = Path(path).parents[1]
    first, auth = IR.first_author(CODE_ROOT, store.name, row['id'], row.get('title'), row.get('doi'), catalog=store / 'catalog.sqlite')
    mapped = IR.mapped_arxiv(row.get('doi'), _s2_cache(), P.FT_RAW / 'ledger_openalex.jsonl')
    verdict, ev = IR.judge(IR.page_text(path, 1, 1), row.get('title'), first, row.get('doi'), getattr(_TIER, 'final', None), mapped,
                           p12=IR.page_text(path, 1, 2), author_authoritative=auth)
    if verdict in IR.TAGS:
        return IR.TAGS[verdict]
    if verdict == 'fail' or loose:
        why = ('landing-page PDF link; ' if loose else '') + (IR.reason(ev) if verdict == 'fail' else ev.get('why', 'undecided'))
        _reject(row, path, ev, why)
        raise ValueError('identity unconfirmed: ' + why)
    return identity


def _locations(locations):
    """The work's candidates, remembering the one being tried: get_lock below needs its licence at every hop."""
    try:
        for loc in locations:
            _TIER.loc = loc
            yield loc
    finally:
        _TIER.loc = None


def process_work(work, client, out):
    _TIER.loose = False
    _TIER.final = None
    return _process_work(dict(work, locations=_locations(work['locations'])), client, out)


# Publisher copies need a licence (local edit 2026-12-07, owner, D-0118; fulltext-push/publisher_licence.py). The collector takes the host's lock
# before it reads robots.txt or asks for anything, for the candidate's own URL, every redirect and a landing page's PDF link, so a refusal here
# stops a doi.org link that ends at a publisher too. The attempt is recorded as 'publisher_no_licence: <host> ...' and is not requeued.
_get_lock = c.PublicClient.get_lock


def get_lock(self, host):
    loc = getattr(_TIER, 'loc', None)
    if loc is not None and PL.unlicensed(host, loc['license']):
        raise ValueError(f'{PL.REFUSED}{host} is asked only for a copy with a recorded licence')
    return _get_lock(self, host)


c.PublicClient.get_lock = get_lock


c.base.Links = Links
c.base.check_identity, c.process_work = check_identity, process_work

# One writer per catalog (ROADMAP item 11, local edit 2026-10-31; fulltext-push/catalog_lock.py): every result the
# collector saves, and the start-of-pass reclassification, hold the store's catalog write lock for their transaction, as
# the channels, imports and recovery tools do.
from catalog_lock import catalog_lock_for  # noqa: E402
_save_result, _reclassify = c.save_result, c.reclassify_nonarticles


def save_result(db, r):
    with catalog_lock_for(db):
        return _save_result(db, r)


def reclassify_nonarticles(db, out):
    with catalog_lock_for(db):
        return _reclassify(db, out)


c.save_result, c.reclassify_nonarticles = save_result, reclassify_nonarticles


def requeue(out):
    db = sqlite3.connect(str(out / 'catalog.sqlite'), timeout=300)
    rows = db.execute("""SELECT a.* FROM attempts a JOIN works w ON w.id=a.work_id
                         WHERE w.status NOT IN ('downloaded','fulltext_xml') AND a.status='unavailable' AND (
                           a.detail LIKE 'source_paused:%'
                           OR a.detail LIKE '429 Client Error: Too Many Requests for url: %/robots.txt'
                           OR (a.url LIKE '%infoscience.epfl.ch%' AND a.detail='Response is neither a PDF nor an HTML landing page')
                           OR a.detail IN ('Redirect or URL outside the evidence-approved public hosts: cf002.cdn.4science.cloud',
                                           'Redirect or URL outside the evidence-approved public hosts: cf003.cdn.4science.cloud',
                                           'Redirect or URL outside the evidence-approved public hosts: s3-eu-west-1.amazonaws.com'))""").fetchall()
    if not rows:
        return
    cols = [d[0] for d in db.execute('SELECT * FROM attempts LIMIT 0').description]
    log = out / 'staged' / 'requeued-attempts.jsonl'
    log.parent.mkdir(exist_ok=True)
    with log.open('a') as f:
        for r in rows:
            f.write(json.dumps(dict(zip(cols, r), requeued_at=datetime.now(timezone.utc).isoformat())) + '\n')
    from catalog_lock import catalog_lock
    for attempt in range(20):
        try:
            with catalog_lock(out):
                db.executemany('DELETE FROM attempts WHERE id=?', [(r[0],) for r in rows]); db.commit()
            break
        except sqlite3.OperationalError:
            db.rollback(); time.sleep(30)
    print(json.dumps(dict(requeued_attempts=len(rows))), flush=True)


if __name__ == '__main__':
    out = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else None
    if out:
        import store_layout  # create sources/, staged/, ... or refuse to start (local edit 2026-10-31)
        store_layout.ensure(out)
        requeue(out)
    c.main()
