"""Owner decision 2026-12-06 ("Don't worry about the robots.txt, go for it anyways"): an opt-in relaxation of robots.txt for paper downloads.

Switch: ATLAS_ROBOTS_PAPERS=1, read at every call. OFF when unset, so the school loops and every other tool stay strict.

When ON, a generic robots.txt Disallow (or a robots.txt answering 401/403) no longer refuses a paper URL. Still refused:
  - a path disallowed by a group naming an AI crawler (tools/robots_d0106.AI_NAMED)
  - STRICT_HOSTS and subscription publishers: from the campus network they may serve licensed copies, and bulk requests risk the library's access
  - login and proxy hosts
Not decided here and unchanged: Crawl-delay and host pacing, 429 cooldowns, 401/403 answers, bot challenges, the approved-redirect rule
and the identity check on every file.
"""
import os
import re
from urllib.parse import urlsplit

import robots_d0106 as D

ENV = 'ATLAS_ROBOTS_PAPERS'
REFUSED = 'robots.txt disallows'
STRICT_HOSTS = {'www.ncbi.nlm.nih.gov', 'ncbi.nlm.nih.gov', 'pmc.ncbi.nlm.nih.gov',  # PMC blocks networks that bulk-fetch pages; its open data set is used
                'dr.ntu.edu.sg',  # its firewall refuses us
                'arxiv.org', 'export.arxiv.org', 'web.archive.org'}  # own routes and clocks
MORE_PUBLISHERS = re.compile(r'(?:^|\.)(?:els-cdn\.com|redjournal\.org|iospress\.(?:com|nl)|silverchair\.com|springeropen\.com|computer\.org|scopus\.com|'
                             r'hindawi\.com|nejm\.org|mitpressjournals\.org|inderscienceonline\.com|aiaa\.org|asce\.org|doi\.org)$')


def enabled():
    return os.environ.get(ENV, '').strip() == '1'


def host_ok(url, wrapper):
    host = (urlsplit(url).hostname or '').lower()
    return bool(host) and host not in STRICT_HOSTS and not (
        wrapper.LOGIN_HOST.search(host) or wrapper.PUBLISHER.search(host) or MORE_PUBLISHERS.search(host))


def install(wrapper):
    """Relax the rule sets the loaded collector parses from now on (no effect unless enabled())."""
    if not enabled():
        return
    strict = wrapper.c.Protego

    class Rules:
        def __init__(self, content):
            self._content, self._rules = content, strict.parse(content)

        def can_fetch(self, url, user_agent):
            return self._rules.can_fetch(url, user_agent) or (host_ok(url, wrapper) and not D.ai_named_disallows(self._content, url))

        def __getattr__(self, name):
            return getattr(self._rules, name)

    class Relaxed:
        parse = staticmethod(Rules)

    wrapper.c.Protego = Relaxed
