"""Stage-0 gate for a school's hosts (docs/SCHOOL-PROCESS.md): every host named in schools/<key>.toml [[hosts]] is
checked against its robots.txt (requests with a timeout, stored in captures/<key>.sqlite table robots) and, when the
charter says use = "live", probed once with its `probe` URL through school_web.live(), which records a bot challenge
and blocks the host. The verdict per host goes to hierarchy/<key>/hosts.json.

verdicts  robots     allowed | disallowed (our UA or '*') | disallowed-for-ai-agents (ClaudeBot / anthropic-ai /
                     Claude-Web named) | unreachable
          probe      ok | challenge | http <status> | skipped (use != live, or no probe URL) | disallowed
          consistent the charter's `use` agrees: use = live needs robots allowed and a probe that is not a challenge; a
                     host that disallows AI agents must be use = none; a host that challenged must be wayback-only or none
The gate passes when every host is consistent. Learned from Michigan (2026-10-29): robots.txt allowing a host proves
nothing about a Cloudflare challenge in front of it (cse/ece.engin.umich.edu), so the probe is part of the gate.

usage: school_hosts.py <key> [--refresh] [--host HOST ...]
"""
import argparse, json, sys, time, urllib.parse

import atlas_paths as P  # noqa: E402
import school_config as S  # noqa: E402
import school_web as W  # noqa: E402
import robots_d0106 as D0106  # noqa: E402  (owner decision D-0106, opt-in: ATLAS_ROBOTS_D0106=1)


# Hosts that are never contacted, not even for robots.txt, when the charter says use = none: DBLP (local dump only, never fetch dblp.org),
# ORCID and the Wayback Machine. Their verdict is recorded without a request.
NEVER_CONTACT = frozenset({'dblp.org', 'www.dblp.org', 'dblp.uni-trier.de', 'orcid.org', 'pub.orcid.org', 'web.archive.org', 'web-static.archive.org'})


def urls_on_host(cfg, host):
    """Listing URLs of the charter's departments and affiliated units that sit on `host` (a moved department site: UChicago friction 25)."""
    out = []
    for grp in (cfg.get('departments') or []) + (cfg.get('affiliated_units') or []):
        for u in [s.get('url') for s in grp.get('listings') or [] if isinstance(s, dict)] + [x for x in grp.get('listings') or [] if isinstance(x, str)]:
            if u and host in u and u not in out:
                out.append(u)
    return out


def selected_state(key, cfg, hosts):
    """A bounded refresh needs complete unchanged verdicts for every unselected charter host."""
    if hosts is None:
        return None, None
    if not isinstance(hosts, (list, tuple)) or not hosts or any(not isinstance(h, str) or not h for h in hosts):
        raise ValueError('Host subset needs nonempty exact host names')
    selected = set(hosts)
    if len(selected) != len(hosts):
        raise ValueError('Host subset contains duplicates')
    specs = {h['host']: h for h in cfg.get('hosts') or []}
    if selected - specs.keys():
        raise ValueError('Unknown charter host in subset: ' + ', '.join(sorted(selected - specs.keys())))
    path = P.data('hosts.json', key)
    if not path.is_file():
        raise ValueError('Host subset needs an existing complete hosts.json')
    previous = json.loads(path.read_text())
    if not isinstance(previous, dict) or previous.get('school') != key or not isinstance(previous.get('hosts'), list):
        raise ValueError('Host subset needs this school and an existing hosts list')
    rows = previous['hosts']
    if any(not isinstance(r, dict) or not isinstance(r.get('host'), str) for r in rows):
        raise ValueError('Invalid existing host rows')
    saved = {r['host']: r for r in rows}
    if len(saved) != len(rows):
        raise ValueError('Duplicate existing host rows')
    required = {'host', 'use', 'purpose', 'robots', 'robots_status', 'crawl_delay', 'probe',
                'probe_result', 'blocked', 'consistent', 'problems', 'checked_at'}
    for host in specs.keys() - selected:
        row = saved.get(host)
        if (row is None or not required.issubset(row) or not isinstance(row['consistent'], bool)
                or not isinstance(row['problems'], list) or not row['checked_at']):
            raise ValueError('Missing or incomplete unselected host row: ' + host)
        expected = dict(use=specs[host].get('use') or 'live', probe=specs[host].get('probe') or '',
                        purpose=specs[host].get('purpose'))
        if any(row[field] != value for field, value in expected.items()):
            raise ValueError('Unselected host configuration changed: ' + host)
        if row['consistent'] and row['problems']:
            raise ValueError('Contradictory unselected host verdict: ' + host)
    return selected, previous


def main(key, refresh=False, hosts=None):
    cfg = S.get(key)
    selected, previous = selected_state(key, cfg, hosts)
    c = W.con(key); out = []
    for h in cfg.get('hosts') or []:
        if selected is not None and h['host'] not in selected:
            continue
        host, use, probe = h['host'], h.get('use') or 'live', h.get('probe') or ''
        http_origin = h.get('http_origin') is True
        if http_origin:
            parts = urllib.parse.urlsplit(probe)
            if parts.scheme != 'http' or parts.netloc != host or not h.get('min_delay'):
                raise ValueError(f'{host}: http_origin requires an exact HTTP probe and min_delay')
        if use == 'none' and host in NEVER_CONTACT:
            out.append(dict(host=host, use=use, purpose=h.get('purpose'), robots='not_fetched', robots_status=None, crawl_delay=None, probe=probe,
                            probe_result='skipped', blocked=None, consistent=True, problems=[],
                            note='use = none and a never-contact host (local dump only): no request, not even robots.txt',
                            checked_at=time.strftime('%Y-%m-%dT%H:%M:%S')))
            print(json.dumps(out[-1], ensure_ascii=False), flush=True)
            continue
        st, body = (W.robots_row(c, host, refresh=refresh, scheme='http', min_delay=float(h['min_delay'])) if http_origin
                    else W.robots_row(c, host, refresh=refresh))
        ours, ai, delay = W.robots_decision(st, body, probe or f'https://{host}/')
        robots = 'unreachable' if (st == -1 or st >= 500) else ('allowed' if ours and ai else ('disallowed-for-ai-agents' if ours else 'disallowed'))
        d0106 = False
        if D0106.enabled() and robots in ('unreachable', 'disallowed') and D0106.decide(st, body, probe or f'https://{host}/'):
            # D-0106 (owner 2026-12-02, opt-in): an unreachable/erroring robots.txt or a generic disallow no longer blocks single-page
            # fetches; a robots group naming an AI crawler still does (decide() refuses those, so they keep their strict verdict)
            robots, d0106 = 'allowed', True
        elif D0106.enabled() and robots == 'allowed' and not D0106.decide(st, body, probe or f'https://{host}/'):
            robots = 'disallowed-for-ai-agents'   # D-0106: a group naming our crawler (robots_d0106.BINDING since D-0141) disallows
        pr = 'skipped'
        blocked = c.execute('select why from blocked where host=?', (host,)).fetchone()
        if blocked and host in W._blocked:   # a stored block that school_web.con() re-judged as a per-path Apache denial is no block (cs.toronto.edu, 2026-11-10)
            pr = 'challenge'
        elif use == 'live' and probe and robots == 'allowed':   # also reached for a stored per-path-403 row
            res = (W.live(c, probe, refresh=refresh, same_origin=True, min_delay=float(h['min_delay']))
                   if http_origin else W.live(c, probe, refresh=refresh))
            pr = 'disallowed' if res is None else ('challenge' if res[0] == 999 else ('ok' if res[0] == 200 else f'http {res[0]}'))
            if res is not None and res[0] == 310:  # an off-host redirect (a moved department site): say where, the charter then names the new host
                pr = 'http 310 ' + W.live_html(c, probe).replace('redirected off host to ', '->').strip()
                mine = urls_on_host(cfg, host)
                if mine:
                    pr += f'; the charter has {len(mine)} listing URL(s) on {host} to move or add on the new host: ' + ', '.join(mine[:4])
        elif probe and robots != 'allowed':
            pr = 'disallowed'
        problems = []
        if use == 'live' and not probe:
            problems.append('use = live but no probe URL')
        if use == 'live' and pr == 'disallowed' and robots == 'allowed':
            problems.append('live probe was not fetched')
        if use == 'live' and robots != 'allowed':
            problems.append(f'use = live but robots {robots}')
        if use == 'live' and pr == 'challenge':
            problems.append('use = live but the probe was a challenge')
        if robots == 'disallowed-for-ai-agents' and use != 'none':
            problems.append('robots disallows AI agents by name: use must be none')
        if pr == 'challenge' and use not in ('wayback-only', 'none'):
            problems.append('challenged: use must be wayback-only or none')
        if use == 'live' and pr.startswith('http') and pr not in ('http 200',):
            problems.append(f'probe returned {pr}')
        out.append(dict(host=host, use=use, purpose=h.get('purpose'), robots=robots, robots_status=st, crawl_delay=delay, probe=probe, probe_result=pr,
                        blocked=blocked[0] if blocked else None, consistent=not problems, problems=problems,
                        **({'robots_note': D0106.NOTE} if d0106 else {}),
                        checked_at=time.strftime('%Y-%m-%dT%H:%M:%S')))
        print(json.dumps(out[-1], ensure_ascii=False), flush=True)
    if previous is None:
        result = dict(school=key, hosts=out)
    else:
        updated = {row['host']: row for row in out}
        result = dict(previous)
        out = [updated.pop(row['host'], row) for row in previous['hosts']]
        out.extend(updated.values())
        result['hosts'] = out
    result['gate'] = all(x['consistent'] for x in out)
    P.data_w('hosts.json', key).write_text(json.dumps(result, indent=1, ensure_ascii=False))
    bad = [x for x in out if not x['consistent']]
    print(f'{key}: {len(out)} hosts, {len(bad)} inconsistent' + (': ' + '; '.join(f"{x['host']}: {', '.join(x['problems'])}" for x in bad) if bad else ''))
    return not bad


def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('key')
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--host', dest='hosts', action='append', help='Refresh only this exact charter host; repeat for a bounded subset')
    args = parser.parse_args(argv)
    return 0 if main(args.key, refresh=args.refresh, hosts=args.hosts) else 1


if __name__ == '__main__':
    sys.exit(cli())
