"""Owner decisions 2026-12-06 ("Don't worry about the robots.txt, go for it anyways"; "Yes open the sites that name AI crawlers"):
an opt-in relaxation of robots.txt for paper downloads.

Switch: ATLAS_ROBOTS_PAPERS, read at every call. Owner 2026-12-08 ("yes relaxed robots.txt rule (and make it standard)", D-0130): ON unless
ATLAS_ROBOTS_PAPERS=0, for the campaign rounds and the school download loops (collector_quality.main) alike.
Before 2026-12-08 it was OFF when unset and only the campaign monitors set it.

When ON, a robots.txt Disallow (generic or in a group naming AI crawlers), or a robots.txt answering 401/403, no longer refuses a paper URL.
D-0106 for faculty/lab pages is separate and still refuses AI-named groups. Still refused here:
  - STRICT_HOSTS and subscription publishers: from the campus network they may serve licensed copies, and bulk requests risk the library's access
  - login and proxy hosts
Not decided here and unchanged: Crawl-delay and host pacing, 429 cooldowns, 401/403 answers, bot challenges, the approved-redirect rule
and the identity check on every file.
"""
import os
import re
from urllib.parse import urlsplit

ENV = 'ATLAS_ROBOTS_PAPERS'
REFUSED = 'robots.txt disallows'
STRICT_HOSTS = {'www.ncbi.nlm.nih.gov', 'ncbi.nlm.nih.gov', 'pmc.ncbi.nlm.nih.gov',  # PMC blocks networks that bulk-fetch pages; its open data set is used
                'dr.ntu.edu.sg',  # its firewall refuses us
                'arxiv.org', 'export.arxiv.org', 'web.archive.org'}  # own routes and clocks
MORE_PUBLISHERS = re.compile(r'(?:^|\.)(?:els-cdn\.com|redjournal\.org|iospress\.(?:com|nl)|silverchair\.com|springeropen\.com|computer\.org|scopus\.com|'
                             r'hindawi\.com|nejm\.org|mitpressjournals\.org|inderscienceonline\.com|aiaa\.org|asce\.org|doi\.org)$')


def enabled():
    return os.environ.get(ENV, '1').strip() != '0'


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
            self._rules = strict.parse(content)

        def can_fetch(self, url, user_agent):
            return self._rules.can_fetch(url, user_agent) or host_ok(url, wrapper)

        def __getattr__(self, name):
            return getattr(self._rules, name)

    class Relaxed:
        parse = staticmethod(Rules)

    wrapper.c.Protego = Relaxed


MARKER = 'ROBOTS-RELAXED.json'


def reopen(out, wrapper, now=None):
    """Once per school store (marker MARKER in it): a paper URL a strict run refused only for robots.txt is asked again under this rule.
    Deletes those attempts (logged to staged/requeued-attempts.jsonl first, as collector_wrapper.requeue does) for works without a copy,
    only on hosts this rule opens (host_ok). -> the number reopened, or None when the rule is off or the store was already reopened."""
    import json
    import sqlite3
    import time
    from datetime import datetime, timezone
    from pathlib import Path
    out = Path(out)
    if not enabled() or (out / MARKER).exists() or not (out / 'catalog.sqlite').exists():
        return None
    db = sqlite3.connect(str(out / 'catalog.sqlite'), timeout=300)
    try:
        cols = [d[0] for d in db.execute('SELECT * FROM attempts LIMIT 0').description]
        rows = [r for r in db.execute("""SELECT a.* FROM attempts a JOIN works w ON w.id=a.work_id
                                         WHERE w.status NOT IN ('downloaded','fulltext_xml') AND a.status='unavailable'
                                         AND coalesce(a.detail,'') LIKE ?""", (f'%{REFUSED}%',))
                if host_ok(dict(zip(cols, r)).get('url') or '', wrapper)]
        if rows:
            log = out / 'staged' / 'requeued-attempts.jsonl'
            log.parent.mkdir(exist_ok=True)
            stamp = (now or datetime.now(timezone.utc)).isoformat()
            with log.open('a') as f:
                for r in rows:
                    f.write(json.dumps(dict(zip(cols, r), requeued_at=stamp, requeued_for=ENV)) + '\n')
            from catalog_lock import catalog_lock
            for _ in range(20):
                try:
                    with catalog_lock(out):
                        db.executemany('DELETE FROM attempts WHERE id=?', [(r[0],) for r in rows])
                        db.commit()
                    break
                except sqlite3.OperationalError:
                    db.rollback()
                    time.sleep(30)
            else:
                return None
    finally:
        db.close()
    (out / MARKER).write_text(json.dumps(dict(rule=ENV, decision='owner 2026-12-08 D-0130', reopened=len(rows))) + '\n')
    return len(rows)
