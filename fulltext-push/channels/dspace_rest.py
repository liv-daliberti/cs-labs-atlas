"""Channel dspace_rest (2026-12-09): repository landing pages that are a JavaScript DSpace 7+ app. The collector ends at 'Response
has no unambiguous primary PDF link' because the page carries no file link; the files are in the documented public REST API
(`/server/api`). 4,301 uncopied-work attempts on hdl.handle.net handles ended that way (2026-12-09 measurement over the 61 stores),
plus repository `/handle/<h>` pages (ZORA 843, UNIST 168, ...).
What it does, per paper, only for handles the paper's OWN known URLs name (no search, no title/DOI lookup):
  1. a `hdl.handle.net/<h>` URL is resolved with the handle system's JSON API (`https://hdl.handle.net/api/handles/<h>`, one request,
     cached; the repository is not touched) to the repository host; a `https://<host>/handle/<h>` URL names its host directly;
  2. the host is probed once: robots.txt (this client AND the ClaudeBot / anthropic-ai / Claude-* groups must allow `/server/api/`),
     then `GET /server/api` must answer JSON with `dspaceVersion` >= 7. Anything else (DSpace 5/6 XMLUI/JSPUI, IRIS/CINECA, Pure,
     EPrints, 404/5xx) is skipped for the whole run: nothing more is asked of that host;
  3. `GET /server/api/pid/find?id=hdl:<h>` (documented persistent-identifier lookup, follows its redirect to the item) ->
     `GET <item>/bundles?embed=bitstreams` -> the ORIGINAL bundle's PDF bitstreams -> candidate
     `.../server/api/core/bitstreams/<uuid>/content` (the form the infoscience REST pass wrote, so known URLs dedup).
At most one candidate per paper (the largest PDF of the ORIGINAL bundle; a licence/cover/supplement-named file is ignored). The collector's page-1
identity rule decides at download time. Embargo/restriction is NOT pre-checked: the standard DSpace robots.txt (ZORA, probed) disallows
`/server/api/authz/authorizations/search/*`, so the anonymous canDownload feature is never asked; an embargoed file fails at the collector's
download (401/403, recorded, not worked around).
A host that answers 401/403/429, an empty 202, a bot-challenge page, or 503 twice is marked stopped: nothing more is asked of it and its
papers get 'error' (never worked around). >= 3 s between requests to any one host (hdl.handle.net's own robots.txt says Crawl-delay 1).
Never asked, by hard rule (checked on every URL, also when a handle redirects there): ETH Research Collection (research-collection.ethz.ch,
handle prefix 20.500.11850, doi 10.3929/ethz: it blocked us), Michigan Deep Blue (deepblue.lib.umich.edu, prefix 2027.42: it disallows AI
agents by name), MIT DSpace@MIT (prefix 1721.1, channel `dspace`) and EPFL Infoscience (prefix 20.500.14299, channel `infoscience`).

Verdicts (probes and a 100-work dry run, 2026-12-09, this client's user agent, robots.txt read incl. the ClaudeBot / anthropic-ai
groups; the channel re-probes every host at run time and skips what is not DSpace 7+):
  covered (DSpace 7+, /server/api allowed): www.zora.uzh.ch (DSpace 8.0; 21 of 25 sampled works found), scholarspace.manoa.hawaii.edu (9.4),
    helda.helsinki.fi (9.2), ri.conicet.gov.ar (10.1), polen.itu.edu.tr (9.4), openresearch-repository.anu.edu.au (7.6), dl.eusset.eu,
    nur.nu.edu.kz, ktisis.cut.ac.cy, www.alexandria.unisg.ch, digital.library.adelaide.edu.au (intermittent 502)
  skipped, robots.txt disallows /server/api for `*`: research-repository.griffith.edu.au, qspace.qu.edu.qa, calhoun.nps.edu,
    minerva-access.unimelb.edu.au, tkuir.lib.tku.edu.tw; rua.ua.es has a ClaudeBot group (blocked by name)
  skipped, not DSpace 7 (no /server/api JSON): every IRIS/CINECA host (unibocconi, polimi, uniroma1, unipi, unibo, polito, unitn, ...),
    scholarworks.unist.ac.kr, tore.tuhh.de, lirias.kuleuven.be, ir.psych.ac.cn, repository.ubn.ru.nl, commons.swinburne.edu.au,
    repositum.tuwien.at (503), ira.lib.polyu.edu.hk (404), nva.sikt.no
  stopped at run time (403/429/challenge): research-information.bris.ac.uk, research-portal.st-andrews.ac.uk, boris-portal.unibe.ch
  unreachable: repository.kaust.edu.sa, scholar.dgist.ac.kr (connection errors)
  Not covered by design: KAIST (10203, handle API 500), prefixes whose handle API fails.
Relation to hdl_requeue.py (2026-11-17): that tool requeues attempts that failed on the REDIRECT/robots rules so the collector retries them;
it never reads a repository's REST API. This channel targets the later failure (page reached, JavaScript app, no PDF link).
"""
import re
from urllib.parse import quote, urlsplit

NAME = 'dspace_rest'
AI_AGENTS = ('ClaudeBot', 'anthropic-ai', 'Claude-Web', 'Claude-User', 'Claude-SearchBot')
NEVER_HOST = re.compile(r'(?:^|\.)(research-collection\.ethz\.ch|deepblue\.lib\.umich\.edu|dspace\.mit\.edu|infoscience\.epfl\.ch)$', re.I)
NEVER_PREFIX = ('20.500.11850', '2027.42', '1721.1', '20.500.14299')
HDL = re.compile(r'^https?://(?:hdl|dx)\.handle\.net/(?:handle/)?(\d+(?:\.\d+)*/[^\s?#;]+)', re.I)
REPO = re.compile(r'^https?://([^/\s]+)/(?:xmlui/|dspace/|jspui/)?handle/(\d+(?:\.\d+)*/[^\s?#;]+)', re.I)
BAD_NAME = re.compile(r'licen[cs]e|cover|supplement|appendix|slides?|poster|readme|\.pdf\.txt$', re.I)
DELAY = 3.0
MAX_CONN_ERRORS = 3  # connection errors (timeouts, resets) on one host before it is stopped for the school


def refs(known):
    """[(host or None, handle)] named by the paper's known URLs; handles of never-asked repositories dropped."""
    out = []
    for u in sorted(known):
        m = HDL.match(u)
        host, h = (None, m.group(1)) if m else ((lambda r: (r.group(1).lower(), r.group(2)))(REPO.match(u)) if REPO.match(u) else (None, None))
        if h is None or h.startswith(tuple(p + '/' for p in NEVER_PREFIX)) or (host and NEVER_HOST.search(host)):
            continue
        if (host, h) not in out:
            out.append((host, h))
    return out


def APPLIES(school, paper):
    return bool(refs(paper.known)) and not any('/server/api/core/bitstreams/' in u for u in paper.known)


def is_dspace7(root):
    """root = JSON of GET /server/api."""
    v = str((root or {}).get('dspaceVersion') or '')
    m = re.search(r'(\d+)(?:\.\d+)*', v)
    return bool(m) and int(m.group(1)) >= 7


def pick_pdf(bundles):
    """bundles = JSON of <item>/bundles?embed=bitstreams -> (uuid, name, size) of the largest PDF in the ORIGINAL bundle, or None."""
    best = None
    for b in ((bundles or {}).get('_embedded') or {}).get('bundles') or []:
        if b.get('name') != 'ORIGINAL':
            continue
        for f in (((b.get('_embedded') or {}).get('bitstreams') or {}).get('_embedded') or {}).get('bitstreams') or []:
            name = f.get('name') or ''
            if not name.lower().endswith('.pdf') or BAD_NAME.search(name) or not f.get('uuid'):
                continue
            cand = (int(f.get('sizeBytes') or 0), f['uuid'], name)
            if best is None or cand > best:
                best = cand
    return (best[1], best[2], best[0]) if best else None


class Stop(Exception):
    pass


class Host:
    """Per-host state: robots verdict, DSpace-7 verdict, stop flag, pacing."""

    def __init__(self, name, ctx):
        self.name, self.ctx, self.state, self.last, self.errors = name, ctx, None, 0.0, 0

    def get(self, url, **kw):
        import time
        import requests
        time.sleep(max(0, DELAY - (time.monotonic() - self.last)))
        try:
            r = self.ctx.session().get(url, timeout=(15, 45), **kw)
        except requests.RequestException as e:
            # 2026-12-10: a dropped connection used to escape discover() and fail the whole school (ETH's 35-minute pass was lost);
            # now it is this paper's error (retried on a later pass), and the third one stops the host for the rest of the school
            self.errors += 1
            if self.errors >= MAX_CONN_ERRORS:
                self.state = 'stopped'
            raise Stop(f'connection error {type(e).__name__}') from None
        finally:
            self.last = time.monotonic()
        if NEVER_HOST.search(urlsplit(r.url).hostname or ''):
            raise Stop('redirected to a never-asked repository')
        low = (r.text[:2000].lower() if 'html' in r.headers.get('content-type', '') else '')
        if r.status_code in (401, 403, 429) or (r.status_code == 202 and not r.content) or any(
                k in low for k in ('just a moment', 'cf-challenge', 'captcha', 'attention required', 'anubis')):
            self.state = 'stopped'
            raise Stop(f'HTTP {r.status_code}' + (' bot challenge' if r.status_code in (200, 202) else ''))
        return r

    def probe(self):
        """-> state: 'ok' | 'not7' | 'robots' | 'stopped'."""
        if self.state:
            return self.state
        from protego import Protego
        try:
            r = self.get(f'https://{self.name}/robots.txt')
            txt = r.text if r.status_code == 200 else ''
            if r.status_code not in (200, 404):
                self.state = 'not7'
                return self.state
            rules = Protego.parse(txt)
            ua = self.ctx.session().headers.get('User-Agent', '*')
            if not all(rules.can_fetch(f'https://{self.name}/server/api/{t}', a) for t in ('pid/find', 'core/items/x/bundles')
                       for a in (ua,) + AI_AGENTS):
                self.state = 'robots'
                return self.state
            r = self.get(f'https://{self.name}/server/api', headers={'Accept': 'application/json'})
            ok = r.status_code == 200 and 'json' in r.headers.get('content-type', '') and is_dspace7(r.json())
            self.state = 'ok' if ok else 'not7'
        except Stop:
            self.state = 'stopped'
        except Exception:
            self.state = 'not7'
        return self.state

    def js(self, url, **kw):
        r = self.get(url, headers={'Accept': 'application/json'}, **kw)
        if r.status_code in (503,):
            r = self.get(url, headers={'Accept': 'application/json'}, **kw)
            if r.status_code == 503:
                self.state = 'stopped'
                raise Stop('HTTP 503 twice')
        return r.json() if r.status_code == 200 and 'json' in r.headers.get('content-type', '') else None

    def find_item(self, handle):
        r = self.get(f'https://{self.name}/server/api/pid/find?id={quote("hdl:" + handle, safe=":/")}', headers={'Accept': 'application/json'})
        if r.status_code != 200 or 'json' not in r.headers.get('content-type', ''):
            return None
        j = r.json()
        return j if j.get('type') == 'item' and j.get('uuid') else None


def resolve_handle(ctx, state, handle):
    """Repository host of a handle through the handle system's JSON API (cached in state['hdl'])."""
    import time
    if handle in state['hdl']:
        return state['hdl'][handle]
    time.sleep(max(0, DELAY - (time.monotonic() - state['hdl_last'])))
    host = None
    try:
        r = ctx.session().get(f'https://hdl.handle.net/api/handles/{quote(handle, safe="/")}', timeout=(15, 30))
        if r.status_code == 200:
            for v in r.json().get('values') or []:
                if v.get('type') == 'URL':
                    host = (urlsplit(v['data']['value']).hostname or '').lower() or None
                    break
    except Exception:
        host = None
    state['hdl_last'] = time.monotonic()
    state['hdl'][handle] = host
    return host


def discover(school, papers, ctx):
    state = dict(hdl={}, hdl_last=0.0, hosts={})
    for p in papers:
        urls, notes = [], []
        for host, h in refs(p.known):
            host = host or resolve_handle(ctx, state, h)
            if not host or NEVER_HOST.search(host):
                notes.append(f'{h}: unresolved or never-asked host')
                continue
            H = state['hosts'].setdefault(host, Host(host, ctx))
            was = H.state
            st = H.probe()
            if was is None:
                ctx.n[f'dspace_rest_hosts_{st}'] += 1
            if st != 'ok':
                notes.append(f'{host}: {st}')
                continue
            try:
                item = H.find_item(h)
                if not item:
                    notes.append(f'{host}/{h}: no item')
                    continue
                pdf = pick_pdf(H.js(f'https://{host}/server/api/core/items/{item["uuid"]}/bundles?embed=bitstreams'))
                ctx.n['dspace_rest_items'] += 1
                if not pdf:
                    notes.append(f'{host}/{h}: no PDF in ORIGINAL')
                    continue
                urls.append(dict(work_id=p.work_id, url=f'https://{host}/server/api/core/bitstreams/{pdf[0]}/content',
                                 landing_url=f'https://{host}/handle/{h}', version=None, source='dspace_rest',
                                 detail=f'DSpace REST ORIGINAL {pdf[1]} ({pdf[2]} bytes)'))
                ctx.n['dspace_rest_open_files'] += 1
                break
            except Stop as e:
                notes.append(f'{host}: stopped ({e})')
        stopped = any('stopped' in n for n in notes)
        yield ctx.result(p, 'found' if urls else ('error' if stopped else 'none'), urls,
                         query='DSpace REST ' + ','.join(h for _, h in refs(p.known))[:200], detail='; '.join(notes)[:400] or None)
