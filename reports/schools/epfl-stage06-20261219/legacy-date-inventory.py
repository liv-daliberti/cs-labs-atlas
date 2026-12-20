"""Offline inventory of inherited dates and exact owned EPFL doctoral-list facts.

This proposes no store changes and never changes a native package or audit verdict.
"""
import gzip
import hashlib
import json
import re
import sqlite3
import unicodedata
import zlib
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import atlas_paths as P

BASE = P.SCRATCH / 'epfl-stage06-20261219'
LEGACY = {'academic_adviser', 'source_advising_context', 'thesis_adviser'}


def norm(name):
    return sorted(re.findall(r'[a-z0-9]+', ''.join(c for c in unicodedata.normalize('NFKD', name.lower())
                                                 if not unicodedata.combining(c))))


def profile_key(url):
    wrapped = re.search(r'/web/\d{4,14}(?:id_)?/(https?://people\.epfl\.ch/.*)', url)
    if wrapped:
        url = wrapped.group(1)
    u = urlsplit(url)
    if u.hostname == 'people.epfl.ch':
        return u.path.rstrip('/').lower()


def decode(blob, digest):
    if not blob:
        return
    candidates = [bytes(blob)]
    for method in (zlib.decompress, gzip.decompress):
        for raw in list(candidates):
            try:
                candidates.append(method(raw))
            except (zlib.error, OSError, EOFError):
                pass
    return next((raw for raw in candidates if hashlib.sha256(raw).hexdigest() == digest), None)


def saved_profiles():
    found = {}; seen = set()
    for name in ('relation-captures.sqlite', 'labpage-captures.sqlite', 'labpage-audit-captures.sqlite',
                 'school-captures.sqlite', 'student-recall-captures.sqlite'):
        path = P.data(name, 'epfl')
        if not path.exists():
            continue
        con = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        for table in ('live', 'captures'):
            if table not in tables:
                continue
            cols = {r[1] for r in con.execute('pragma table_info(' + table + ')')}
            url_col = 'url' if 'url' in cols else 'page_url'
            status_col = next((x for x in ('status', 'http_status') if x in cols), None)
            if 'sha256' not in cols or not status_col:
                continue
            for row in con.execute('select * from ' + table + ' where ' + status_col + '=200 and ' + url_col + " like '%people.epfl.ch/%'"):
                r = dict(row); url = r[url_col]; key = profile_key(url); sha = r['sha256']
                carrier = r.get('capture_url') or url
                stamp = r.get('fetched_at') or r.get('observed') or ''
                observation_key = (url, sha, carrier, stamp)
                if not key or not sha or observation_key in seen:
                    continue
                raw = decode(r.get('raw_zlib') or r.get('content'), sha)
                if raw is None:
                    continue
                seen.add(observation_key)
                dom = BeautifulSoup(raw, 'html.parser')
                headings = [h.get_text(' ', strip=True) for h in dom.find_all('h1')]
                facts = []
                for h in dom.find_all(['h2', 'h3', 'h4']):
                    title = h.get_text(' ', strip=True)
                    past = bool(re.fullmatch(r'Past EPFL PhD Students(?: \(?as co[ -]?director\)?)?', title, re.I)
                                or (re.search(r'thèses EPFL', title, re.I) and re.search(r'dirig', title, re.I)))
                    current = bool(re.fullmatch(r'(?:Current )?PhD Students(?: \(?as co[ -]?director\)?)?|Doctorant[·.e]*s? actuel[·.le]*s?', title, re.I))
                    if not (past or current):
                        continue
                    sibling = h.find_next_sibling()
                    while sibling is not None and sibling.name not in {'h2', 'h3', 'h4'}:
                        for anchor in ([sibling] if sibling.name == 'a' else sibling.find_all('a')):
                            literal = anchor.get_text(' ', strip=True)
                            match = re.fullmatch(r'(.+?)\s*\((19\d\d|20\d\d)\)', literal)
                            if past and match:
                                facts.append(dict(name=match[1].strip(), years=[int(match[2])], role='phd_alumnus',
                                                  quote=literal, host_quote=title, anchor_href=anchor.get('href')))
                            elif past and literal:
                                facts.append(dict(name=literal, years=[], role='phd_alumnus', quote=literal,
                                                  host_quote=title, anchor_href=anchor.get('href'), unresolved_date=True))
                            elif current and literal and (profile_key(anchor.get('href') or '') or re.fullmatch(r'/[a-zA-Z0-9_.-]+', anchor.get('href') or '')):
                                facts.append(dict(name=literal, role='phd', quote=literal, host_quote=title,
                                                  anchor_href=anchor.get('href')))
                        sibling = sibling.find_next_sibling()
                archive = re.search(r'/web/((\d{4})\d{4,10})', carrier + ' ' + url)
                year = int(archive.group(2)) if archive else int(str(stamp)[:4]) if str(stamp)[:4].isdigit() else None
                digits = archive.group(1).ljust(14, '0') if archive else re.sub(r'\D', '', str(stamp))[:14]
                for fact in facts:
                    if 'years' not in fact:
                        fact['years'] = [year] if year else []
                found.setdefault(key, []).append(dict(url=url, capture_url=carrier, sha256=sha,
                    fetched_at=stamp, capture_year=year, capture_sort=digits, owner_headings=headings, doctoral_headings=[h.get_text(" ",strip=True) for h in dom.find_all(["h2","h3","h4"]) if re.search(r"phd|doctorant|thèses",h.get_text(" ",strip=True),re.I)], facts=facts,
                    original_store=str(path.resolve()), original_table=table))
        con.close()
    return found


def main():
    pis = json.loads(P.data('pis.json', 'epfl').read_text())
    native = json.loads(P.data('students.json', 'epfl').read_text())
    collection = json.loads(gzip.decompress(P.data('collection.json.gz', 'epfl').read_bytes()))
    people = {p['id']: p for p in collection['people']}
    preimages = json.loads((BASE / 'all-member-preimages.json').read_text())
    pre = {(r['pi'], r['student']): r for r in preimages['members']}
    profiles = saved_profiles()
    rows = []; pi_sources = []; all_owned_facts = []
    for pi in pis:
        name = pi['pi']; owns = set()
        lab_key = profile_key(pi.get('lab', {}).get('url') or '')
        if lab_key:
            owns.add(lab_key)
        for pid in pi['personIds']:
            key = profile_key(people.get(pid, {}).get('profileUrl') or '')
            if key:
                owns.add(key)
        versions = [v for key in owns for v in profiles.get(key, [])]
        own_norms = [norm(n) for n in pi['names']]
        for key, choices in profiles.items():
            if key in owns:
                continue
            for v in choices:
                if any(norm(title) in own_norms for title in v['owner_headings']):
                    versions.append(v)
        versions.sort(key=lambda v: (v['capture_sort'], v['sha256']), reverse=True)
        latest = versions[0] if versions else None
        # A dated completed degree remains a historical fact in an older source.
        # Retain undated alumni as unresolved facts, never as capture-year members.
        facts = []; fact_keys = set()
        for version in versions:
            for fact in version['facts']:
                if fact['role'] == 'phd' and version is not latest:
                    continue
                key = (tuple(norm(fact['name'])), fact['role'], tuple(fact['years']))
                if key in fact_keys:
                    continue
                fact_keys.add(key)
                facts.append(dict(fact, source={k:v for k,v in version.items() if k != 'facts'}))
        pi_sources.append(dict(pi=name, profile_keys=sorted(owns), latest=latest, versions=len(versions)))
        all_owned_facts.extend(dict(pi=name, **fact) for fact in facts)
        for member in native.get(name, []):
            legacy = [r for r in member['relations'] if r['type'] in LEGACY]
            if not legacy:
                continue
            aliases = [member['name']] + list(member.get('aliases') or [])
            matches = [f for f in facts if any(norm(f['name']) == norm(a) for a in aliases)]
            row = dict(pi=name, student=member['person'], name=member['name'], native_roles=member.get('roles'),
                       legacy_relations=legacy, independently_sourced_relations=[r for r in member['relations'] if r['type'] not in LEGACY],
                       owned_profile=latest, matched_facts=matches, preimage=pre.get((name, member['person'])))
            rows.append(row)
    counts = dict(legacy_members=len(rows), academic_adviser_2026=sum(any(r['type']=='academic_adviser' and 2026 in r.get('years',[]) for r in x['legacy_relations']) for x in rows),
                  owned_dated_alumni_matches=sum(any(f['role']=='phd_alumnus' and f['years'] for f in x['matched_facts']) for x in rows),
                  owned_current_phd_matches=sum(any(f['role']=='phd' for f in x['matched_facts']) for x in rows),
                  no_matched_fact=sum(not x['matched_facts'] for x in rows), unresolved_date_only=sum(bool(x['matched_facts']) and not any(f['years'] for f in x['matched_facts']) for x in rows), owned_profile_facts=len(all_owned_facts))
    out = BASE / 'legacy-date-class-inventory.json'
    out.write_text(json.dumps(dict(school='epfl',read_only=True,counts=counts,rows=rows,pi_sources=pi_sources,all_owned_facts=all_owned_facts),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),**counts)))


if __name__ == '__main__':
    main()
