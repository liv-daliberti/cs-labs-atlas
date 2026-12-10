"""Owner decision D-0106 (2026-12-02): an opt-in relaxation of the robots check for ONE faculty/lab/profile page.

Switch: environment variable ATLAS_ROBOTS_D0106=1 (read at every call; OFF when unset, so every other tool, session and running
collector keeps the strict behaviour).

When ON, `decide(status, body, url)` allows the page unless a robots group that NAMES an AI crawler disallows its path:
  allowed  - a robots.txt that is unreadable, erroring, redirected, any status other than 200/404/410, an HTML page that is not a robots file,
             a generic '*' Disallow, a Disallow in a group naming our own project UA
  refused  - a group naming one of BINDING (Claude/Anthropic agents, this project's own UA tokens; D-0141 2026-12-10, before that also the
             other AI crawlers of OTHER_AI_AGENTS) with a Disallow that matches the path
Unchanged by D-0106 (and not decided here): Crawl-delay and per-host spacing (an AI-named group's Crawl-delay still binds), charter
`use = "none"` hosts, bot challenges and logins (a challenge recorded as `blocked` stays blocked), and the permission system.

`NOTE` is the robots decision note stored with the capture rows (table d0106_robots, `note` column) when a fetch was allowed only
because of this decision, i.e. the strict check would have refused it.
"""
import os
import re
import urllib.parse

ENV = 'ATLAS_ROBOTS_D0106'
NOTE = 'd0106'
# The project's own list (school_web.AI_AGENTS) plus the other AI crawlers D-0106 names. AI_AGENTS itself is left alone: changing it would change the OFF behaviour.
CLAUDE_AGENTS = ('ClaudeBot', 'anthropic-ai', 'Claude-Web', 'Claude-User', 'Claude-SearchBot')
OTHER_AI_AGENTS = ('GPTBot', 'ChatGPT-User', 'OAI-SearchBot', 'CCBot', 'Google-Extended', 'PerplexityBot', 'Perplexity-User', 'Applebot-Extended',
                   'Bytespider', 'cohere-ai', 'cohere-training-data-crawler', 'Meta-ExternalAgent', 'Meta-ExternalFetcher', 'FacebookBot',
                   'Amazonbot', 'Diffbot', 'ImagesiftBot', 'omgili', 'omgilibot', 'YouBot', 'AI2Bot', 'Ai2Bot-Dolma', 'Timpibot', 'Webzio-Extended',
                   'DuckAssistBot', 'MistralAI-User', 'PanguBot')
AI_NAMED = CLAUDE_AGENTS + OTHER_AI_AGENTS   # kept for reference: since D-0141 only the BINDING list below refuses
# D-0141 (owner 2026-12-10, chat: 'you can go thru AI crawlers as long as the name of our AI crawler isn't used'): a robots group refuses only
# when it names OUR crawler (Claude/Anthropic agents or this project's own User-Agent tokens). Groups naming only other AI crawlers (GPTBot,
# CCBot, Google-Extended, Bytespider, ...) no longer bind this project.
PROJECT_AGENTS = ('HomogenizingScienceResearch', 'faculty-listing-archival-research')
BINDING = CLAUDE_AGENTS + PROJECT_AGENTS
_AI_LOWER = frozenset(a.lower() for a in BINDING)
_LINE = re.compile(r'^\s*(?:user-agent|disallow|allow|sitemap|crawl-delay)\s*:', re.I | re.M)


def enabled():
    return os.environ.get(ENV, '').strip() == '1'


def _groups(body):
    """[(agent tokens lowercased, [(allow?, pattern)])] in file order; consecutive User-agent lines share one group."""
    groups, cur, in_agents = [], None, False
    for raw in (body or '').splitlines():
        line = raw.split('#', 1)[0].strip()
        if ':' not in line:
            continue
        k, v = (x.strip() for x in line.split(':', 1))
        k = k.lower()
        if k == 'user-agent':
            if not in_agents:
                cur = ([], []); groups.append(cur)
            cur[0].append(v.split('/')[0].strip().lower()); in_agents = True
        elif k in ('allow', 'disallow') and cur is not None:
            in_agents = False
            if v:
                cur[1].append((k == 'allow', v))
        else:
            in_agents = False
    return groups


def _match(pattern, path):
    rx = '^' + ''.join('.*' if ch == '*' else re.escape(ch) for ch in pattern.rstrip('$')) + ('$' if pattern.endswith('$') else '')
    return re.match(rx, path) is not None


def ai_named_disallows(body, url):
    """True when any group that names OUR crawler (BINDING, D-0141) disallows the URL's path (RFC 9309 longest match; Allow wins a tie)."""
    parts = urllib.parse.urlsplit(url if '//' in url else '//x' + url)
    path = (parts.path or '/') + ('?' + parts.query if parts.query else '')
    for agents, rules in _groups(body):
        if not any(a in _AI_LOWER for a in agents):
            continue
        best = None
        for allow, pat in rules:
            if _match(pat, path) and (best is None or len(pat) > len(best[1]) or (len(pat) == len(best[1]) and allow)):
                best = (allow, pat)
        if best is not None and not best[0]:
            return True
    return False


def readable(status, body):
    """True for a 200 body that holds robots lines (rules we can read); False for errors, redirects, empty and non-robots HTML."""
    if status != 200 or not body:
        return False
    return bool(_LINE.search(body.decode('utf-8', 'replace') if isinstance(body, bytes) else body))


def decide(status, body, url):
    """True = D-0106 allows the single-page fetch. Only meaningful when enabled(); the caller still applies every non-robots gate."""
    if not readable(status, body):
        return True   # unreadable, erroring, redirected, 404/410, empty, or HTML that is not a robots file: no AI-naming rule can be read
    return not ai_named_disallows(body.decode('utf-8', 'replace') if isinstance(body, bytes) else body, url)
