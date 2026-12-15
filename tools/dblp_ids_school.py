"""DBLP person ids for a protocol school's census PIs, from DBLP's dump (never dblp.org): protocol stage 5.

candidates  every dump person record (<www key="homepages/...">) one of whose names has a PI's (given, family) pair
            (pi_hierarchy.Name forms: middle names and initials ignored, nicknames, compound family names), DBLP's
            homonym number set aside ('Lu Wang 0001')
decision    homepage_url        exactly one candidate whose <url>s include the homepage the PI's department listing links, or a page of the PI's reviewed website register
            school_affiliation  exactly one candidate whose affiliation note matches the charter's affiliation regex or
                                one of whose URLs is on a school web domain (a disambiguated record names the school)
            school_coauthors    (a second round) the one candidate with >= 5 2016-2026 records co-written with the school's
                                already-decided PIs, when no other candidate has any
            (a name-only decision, unique_name / unique_exact_name below, binds only with >= 3 window records co-written with the school's
            decided PIs; otherwise it is listed as held_name_only. 2026-11-19: the namesake audit)
            unique_name         the only candidate (no homonym record carries the name) and it is not a disambiguation
                                profile (the builder's R-PAP-05; a PI who moved away keeps the new institution in DBLP)
            unique_exact_name   exactly one candidate carries one of the PI's full names exactly, it has no DBLP homonym
                                number, and no other candidate has more 2016-2026 records (the others only share a
                                (given, family) form; a busier middle-initial record may be the PI)
            none                several candidates and none (or several) names the school, or the only candidate is a
                                disambiguation profile: identity then rests on OpenAlex ids, ORCID or advisees
evidence    url (https://dblp.org/pid/..., the person page the dump record is), the dump file, sha256 of the record's XML
            text as it stands in the dump, and the quote (the affiliation note that names the school, or the record's
            name line for unique_name)
counts      2016-2026 records of every candidate person (a second pass): n_window for the decided record, and
            candidates_max_window when none is decided (0 means no DBLP person of that name published in the window)
targets     the census PIs and additions, and the ladder faculty of affiliated departments (for the CS-related review)
-> hierarchy/<key>/dblp-ids.json {pi: {pid, basis, url, dump, sha256, quote, orcid, candidates, n_window}}; census_build.py folds
   pid and ORCID into the census (dblp, orcid)
usage: dblp_ids_school.py <key>        (one streamed pass over the dump, ~2 min; nice)
"""
import collections, hashlib, json, re, sys, time

import atlas_paths as P  # noqa: E402
import school_config as S  # noqa: E402
from pi_hierarchy import Name, toks  # noqa: E402
from dblp_dump_persons import records, text, AUTH, NOTE, URL, YEAR  # noqa: E402

NOTE_AFF = re.compile(r'<note[^>]*type="affiliation"[^>]*>(.*?)</note>', re.S)


def select_pis(people, cov):
    """The census PIs plus the ladder faculty of affiliated departments. A source without a `kind` (legacy released schools' hand-composed
    census) belongs to no department and never makes its person an affiliated-ladder target."""
    return [x for x in people if not x.get('source_record_only') and
            (x.get('is_pi') or any(cov.get((s_.get('kind') or '').split(':')[-1]) == 'affiliated' and s_.get('rank') == 'ladder'
                                  for s_ in x.get('sources') or []))]


def identity_binds(identity_cfg, name, aliases, basis):
    """May a DBLP candidate chosen by `basis` BIND to a PI? Charter `[identity]` (KAIST, D-0064): name_only = "propose" makes the name-only rules (unique_name,
    unique_exact_name) propose and never bind, and a PI whose family name is in common_surnames binds only on an identifier (homepage_url): school_affiliation
    and school_coauthors then propose too. Without the switch every stock rule binds (all other schools)."""
    if (identity_cfg or {}).get('name_only') != 'propose':
        return True
    if basis in ('unique_name', 'unique_exact_name'):
        return False
    if basis in ('school_affiliation', 'school_coauthors') and not any(
            len(re.findall(r'[A-Za-z]+', n)) >= 2 for n in [name] + list(aliases or [])):
        return False   # an opaque name is not evidence that its surname is rare
    common = {s.lower() for s in (identity_cfg or {}).get('common_surnames') or []}
    # a Korean name is printed family-first or family-last ('Kim Jaechul', 'KIM Joo-Young', 'Kim, Jaechul', 'Jaechul Kim'): its first OR last token may be the family name
    fam = set()
    for n in [name] + list(aliases or []):
        parts = [x.lower() for x in re.split(r'[\s,]+', n) if x]
        if parts:
            fam |= {parts[0], parts[-1]}
    if basis in ('school_affiliation', 'school_coauthors') and fam & common:
        return False
    return True


def main(key):
    cfg = S.get(key); aff = S.aff_rx(key)
    idc = cfg.get('identity') or {}
    doms = [d.lower() for d in (cfg.get('web') or {}).get('domains') or []]
    xh = [d.lower() for d in (cfg.get('web') or {}).get('excluded_hosts') or []]
    census = json.loads((P.data('census-faculty.json', key)).read_text())['faculty']
    adds = json.loads((P.data('census-additions.json', key)).read_text()) if (P.data('census-additions.json', key)).exists() else []
    cov = {d['code']: d.get('coverage') for d in S.listing_units(cfg)}
    # the PIs, plus the ladder faculty of affiliated departments (their CS-related review needs their DBLP output)
    pis = select_pis(census + adds, cov)
    def nurl(u):
        return re.sub(r'^https?://(?:www\.|web\.)?', '', (u or '').lower()).rstrip('/')
    homes = collections.defaultdict(set)  # the homepage each PI's department listing links (tools/listing_rows.py)
    for r in json.loads((P.data('rows.json', key)).read_text()) if (P.data('rows.json', key)).exists() else []:
        if r.get('homepage') and '/people' not in r['homepage']:
            homes[r['name']].add(nurl(r['homepage']))
    ef = P.data('extra-lab-pages.json', key)   # reviewed own-website links (tools/profile_websites_school.py: the website field of the PI's own profile card)
    for nm_, es_ in (json.loads(ef.read_text()) if ef.exists() else {}).items():
        for e_ in es_:
            u_ = e_['url'] if isinstance(e_, dict) else e_
            if u_ and '/people' not in u_:
                homes[nm_].add(nurl(u_))
    import homepage_links_school as HL   # the PI's own pages of the reviewed website register count like the listing's homepage (2026-11-25)
    for pi, urls in HL.register_urls(key).items():
        homes[pi].update(nurl(u) for u in urls)
    by_fam = collections.defaultdict(list)
    for x in pis:
        N = Name([x['name']] + list(x.get('aliases') or []))
        for f, l in N.forms:
            by_fam[l].append((x['name'], N))
    cands = collections.defaultdict(list)
    t0 = time.time()
    for typ, k, body in records():
        if typ != 'www' or not k.startswith('homepages/'):
            continue
        ns = [text(a) for _, a in AUTH.findall(body)]
        hit = set()
        for n in ns:
            b = re.sub(r'\s+\d{4}$', '', n); t = toks(b)
            if len(t) < 2:
                continue
            for fam in {t[-1], t[0]}:
                for pi, N in by_fam.get(fam, ()):
                    if N.match(b):
                        hit.add(pi)
        if not hit:
            continue
        affs = [text(v) for v in NOTE_AFF.findall(body)]
        urls = [text(u) for u in URL.findall(body)]
        hosts = [re.sub(r'^https?://', '', u).split('/')[0].split(':')[0].lower() for u in urls]
        school_note = next((a for a in affs if aff.search(a)), None)
        school_url = next((u for u, h in zip(urls, hosts) if any(h == d or h.endswith('.' + d) for d in doms) and not any(h == x or h.endswith('.' + x) for x in xh)), None)
        rec = dict(pid='https://dblp.org/pid/' + k.split('/', 1)[1], names=ns, affiliations=affs, school_note=school_note, school_url=school_url, urls=urls,
                   orcid=sorted({m.group(1) for u in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})', u)] if m}),
                   disambiguation=any(t_ == 'disambiguation' for t_, _ in NOTE.findall(body)),
                   sha256=hashlib.sha256(body.encode()).hexdigest())
        for pi in hit:
            cands[pi].append(rec)
    # pass 2: 2016-2026 record counts of every candidate person (the CS-related review's computing evidence)
    lo, hi = cfg.get('window') or [2016, 2026]
    owner = collections.defaultdict(set)
    for cs in cands.values():
        for c in cs:
            for nm in c['names']:
                owner[nm].add(c['pid'])
    cnt = collections.Counter()
    recauth = collections.defaultdict(list)  # candidate pid -> author-name lists of its 2016-2026 records (the name-only signal test)
    coauth = collections.defaultdict(collections.Counter)  # candidate pid -> co-author name string -> 2016-2026 records
    for typ, k, body in records():
        if typ in ('www', 'data'):
            continue
        names_ = [text(a) for _, a in AUTH.findall(body)]
        hit = {u for a in names_ for u in owner.get(a, ())}
        if not hit:
            continue
        y = YEAR.search(body)
        if y and lo <= int(y.group(1)) <= hi:
            for u in hit:
                cnt[u] += 1
                recauth[u].append(names_)
                for a in names_:
                    coauth[u][a] += 1
    for cs in cands.values():
        for c in cs:
            c['n_window'] = cnt[c['pid']]
    out, n = {}, collections.Counter()
    name_only = {}  # PI -> the one name-only candidate: bound only with a school signal (>= 3 window records with the school's decided PIs)
    for x in pis:
        cs = cands.get(x['name'], [])
        sch = [c for c in cs if (c['school_note'] or c['school_url']) and not c['disambiguation']]
        hp = {h for nm in [x['name']] + list(x.get('aliases') or []) for h in homes.get(nm, ())}
        byhome = [c for c in cs if hp & {nurl(u) for u in c['urls']} and not c['disambiguation']]
        d = None
        if len(byhome) == 1:  # the DBLP record links the homepage the department listing links (learned 2026-10-29)
            c = byhome[0]; u = next(u for u in c['urls'] if nurl(u) in hp)
            d = dict(c, basis='homepage_url', quote=f'<url>{u}</url>')
        elif len(sch) == 1 and not identity_binds(idc, x['name'], x.get('aliases'), 'school_affiliation'):
            name_only[x['name']] = dict(sch[0], basis='school_affiliation', quote=sch[0]['school_note'] or f"<url>{sch[0]['school_url']}</url>")   # a proposal only (common surname)
        elif len(sch) == 1:
            c = sch[0]; d = dict(c, basis='school_affiliation', quote=c['school_note'] or f"<url>{c['school_url']}</url>")
        elif len(cs) == 1 and not cs[0]['disambiguation']:  # R-PAP-05: the one record that carries the name (a PI who moved
            name_only[x['name']] = dict(cs[0], basis='unique_name', quote=cs[0]['names'][0])  # away has another institution in the notes)
        else:
            full = {' '.join(toks(nm)) for nm in [x['name']] + list(x.get('aliases') or []) if len(toks(nm)) >= 2}
            ex = [c for c in cs if not c['disambiguation'] and full & {' '.join(toks(re.sub(r'\s+\d{4}$', '', nm))) for nm in c['names']}]
            if len(ex) == 1 and not any(re.search(r'\s\d{4}$', nm) for nm in ex[0]['names']) \
                    and ex[0]['n_window'] >= max(c['n_window'] for c in cs):  # never over a busier record ('Vijay G. Subramanian')
                name_only[x['name']] = dict(ex[0], basis='unique_exact_name', quote=ex[0]['names'][0])
        if d:
            out[x['name']] = dict(pid=d['pid'], basis=d['basis'], url=d['pid'], dump=P.DBLP_DUMP_FILE, sha256=d['sha256'], quote=d['quote'],
                                  orcid=d['orcid'], names=d['names'], candidates=len(cs), n_window=d['n_window'])
        else:
            out[x['name']] = dict(pid=None, basis='none', candidates=len(cs), why='no candidate' if not cs else
                                  (f'{len(sch)} candidates name the school' if sch else f'{len(cs)} candidates, none names the school'),
                                  candidate_pids=[c['pid'] for c in cs][:8], candidates_max_window=max([c['n_window'] for c in cs] or [0]))
        n[out[x['name']]['basis']] += 1
    # co-authorship round (learned 2026-10-29): among several namesake records, the one that shares 2016-2026 records
    # with the school's already-decided PIs (their DBLP name strings) at least 5 times, while no other candidate does
    # at all, is the PI's ('Wei Hu' at Michigan co-writes with Michigan colleagues; the other 'Wei Hu' records do not)
    colleague = {nm for v in out.values() if v.get('pid') for nm in v.get('names') or []}
    for x in pis:
        v = out[x['name']]
        if v.get('pid'):
            continue
        cs = cands.get(x['name'], [])
        own = set(v.get('names') or [])
        score = {c['pid']: sum(n_ for a, n_ in coauth[c['pid']].items() if a in colleague and a not in c['names']) for c in cs}
        best = [c for c in cs if score[c['pid']] >= 5 and not c['disambiguation']]
        if len(best) == 1 and all(score[c['pid']] == 0 for c in cs if c is not best[0]) and not identity_binds(idc, x['name'], x.get('aliases'), 'school_coauthors'):
            v.update(held_name_only=best[0]['pid'], rule='school_coauthors', why=f"proposal only (D-0064): {best[0]['pid']} shares {score[best[0]['pid']]} window records with the school's decided PIs, no identifier")
            n['held_name_only'] += 1
        elif len(best) == 1 and all(score[c['pid']] == 0 for c in cs if c is not best[0]):
            c = best[0]
            mates = [a for a, n_ in coauth[c['pid']].most_common() if a in colleague and a not in c['names']][:5]
            out[x['name']] = dict(pid=c['pid'], basis='school_coauthors', url=c['pid'], dump=P.DBLP_DUMP_FILE, sha256=c['sha256'],
                                  quote=c['names'][0], coauthors=mates, coauthored_records=score[c['pid']], orcid=c['orcid'], names=c['names'],
                                  candidates=len(cs), n_window=c['n_window'])
            n['none'] -= 1; n['school_coauthors'] += 1
    # name-only round (2026-11-19, namesake audit): the one candidate that merely carries the name binds only when it shows the school, which
    # means >= 3 2016-2026 records co-written with the school's decided PIs (a record naming the school was decided above). Otherwise it is
    # held, listed as held_name_only: MIT's 'Rajeev Ram' 212/0844 (one 2016 paper, no affiliation) is not the MIT professor.
    colleague = {nm for v in out.values() if v.get('pid') for nm in v.get('names') or []}
    for x in pis:
        v, c = out[x['name']], name_only.get(x['name'])
        if v.get('pid') or not c:
            continue
        k = sum(any(a in colleague and a not in c['names'] for a in names_) for names_ in recauth[c['pid']])
        if k >= 3 and identity_binds(idc, x['name'], x.get('aliases'), c['basis']):
            out[x['name']] = dict(pid=c['pid'], basis=c['basis'], url=c['pid'], dump=P.DBLP_DUMP_FILE, sha256=c['sha256'], quote=c['quote'],
                                  signal=f'{k} 2016-2026 records co-written with the school\'s decided PIs', orcid=c['orcid'], names=c['names'],
                                  candidates=len(cands.get(x['name'], [])), n_window=c['n_window'])
            n['none'] -= 1; n[c['basis']] += 1
        else:
            v.update(held_name_only=c['pid'], rule=c['basis'], why=f"name only: {c['pid']} carries the name but no school affiliation or homepage and {k} records with the school's decided PIs")
            n['held_name_only'] += 1
    P.data_w('dblp-ids.json', key).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(dict(pis=len(pis), secs=round(time.time() - t0), **n)))


if __name__ == '__main__':
    main(sys.argv[1])
