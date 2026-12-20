"""Recover explicit institutional doctoral-thesis author/director/year events.

Only bibliographic fields are inspected. Issue years never become capture years,
degree-conferral dates or programme intervals. This produces facts, not decisions.
"""
import collections
import gzip
import hashlib
import json
import re
import unicodedata
from types import SimpleNamespace
from urllib.parse import parse_qs,urlsplit

from bs4 import BeautifulSoup
import atlas_paths as P
from pihier.names import Name,toks
from pihier.students import adviser_named

BASE=P.SCRATCH/'epfl-stage06-20261219'


def title_key(value):
    return ' '.join(re.findall('[a-z0-9]+',''.join(c for c in unicodedata.normalize('NFKD',value.lower())if not unicodedata.combining(c))))


def full_key(value):return tuple(sorted(title_key(value).split()))


def doi(value):
    m=re.search(r'10\.5075/epfl-thesis-\d+',str(value),re.I)
    return m[0].lower()if m else None


def anchor_full(anchor):
    query=parse_qs(urlsplit(anchor.get('href')or'').query)
    raw=(query.get('p')or[''])[0]
    return re.sub(r'\s+',' ',raw).strip()if raw else anchor.get_text(' ',strip=True)


def main():
    inv=json.loads((BASE/'legacy-date-class-inventory.json').read_text())
    cat=json.loads((BASE/'legacy-episode-source-inventory.json').read_text())['sources']
    collection=json.loads(gzip.decompress(P.data('collection.json.gz','epfl').read_bytes()))
    pis=json.loads(P.data('pis.json','epfl').read_text())
    nm={p['pi']:Name(p['names'])for p in pis};by_sur=collections.defaultdict(list)
    for pi,n in nm.items():
        for _,surname in n.forms:by_sur[surname].append(pi)
    ctx=SimpleNamespace(nm=nm,nm_full={p['pi']:Name([n for n in p['names']if len((toks(n)or[''])[0])>1]or p['names'])for p in pis},by_sur=by_sur)
    title_dois=collections.defaultdict(set);bylines=collections.defaultdict(list)
    for work in collection['works'].values():
        d=doi(work.get('doi')or work.get('url'))
        if d:
            title_dois[title_key(work['title'])].add(d);bylines[d].extend(work.get('byline')or[])
    targets=collections.defaultdict(list)
    for row in inv['rows']:
        for rel in row['legacy_relations']:
            if rel['type']=='thesis_adviser':targets[title_key(rel.get('role')or'')].append(row)
    facts=[];held=[];seen=set()
    for sha,saved in cat.items():
        if not saved.get('original_bytes_hash_verified'):continue
        receipts=[r for r in saved['receipts']if 'edic-published-theses' in (r.get('url')or r.get('page_url')or'')]
        if not receipts:continue
        receipt=receipts[0];url=receipt.get('capture_url')or receipt.get('url')or receipt.get('page_url')
        raw=open(saved['raw_file'],'rb').read();assert hashlib.sha256(raw).hexdigest()==sha
        dom=BeautifulSoup(raw,'html.parser');archive=re.search(r'/web/(\d{4})\d{4,10}',url)
        stamp=receipt.get('observed')or receipt.get('fetched_at')or''
        capture_year=int(archive[1])if archive else int(str(stamp)[:4])if str(stamp)[:4].isdigit()else None
        for title_node in dom.select('.infoscience_title'):
            title=title_node.get_text(' ',strip=True);key=title_key(title)
            if key not in targets:continue
            card=title_node.find_parent(class_='list-group-item-publication')
            if card is None:continue
            authors=card.select_one('.infoscience_authors');institution=card.select_one('.infoscience_publication_institution');date=card.select_one('.infoscience_publication_date')
            if authors is None or institution is None or date is None:continue
            if institution.get_text(' ',strip=True)!='EPFL':continue
            year_match=re.fullmatch(r'(20\d\d)\.?',date.get_text(' ',strip=True))
            if not year_match:continue
            year=int(year_match[1]);anchors=authors.find_all('a')
            if not anchors or not re.search(r'\(Dir\.\)',authors.get_text(' ',strip=True)):continue
            author=anchor_full(anchors[0]);directors=[anchor_full(a)for a in anchors[1:]]
            record_dois={d for a in card.find_all('a')if(d:=doi(a.get('href')))}
            if len(record_dois)!=1:continue
            doctoral_doi=next(iter(record_dois))
            if title_dois.get(key) and title_dois[key]!={doctoral_doi}:continue
            if not 2016<=year<=2026 or capture_year is None or year>capture_year:continue
            for row in targets[key]:
                names=[row['name']]+list((row.get('preimage')or{}).get('pre_correction_member',{}).get('aliases')or[])
                if title_dois.get(key):names+=bylines[doctoral_doi]
                # A missing work index does not erase a full institutional author
                # plus exact unique same-lab thesis-title binding. Never guess a DOI.
                if not title_dois.get(key) and sum(r['pi']==row['pi'] for r in targets[key])!=1:continue
                identity_bound=any(full_key(author)==full_key(name)for name in names if len(full_key(name))>=2)
                if not identity_bound:
                    held.append(dict(pi=row['pi'],student=row['student'],name=row['name'],title=title,doi=doctoral_doi,year=year,reason='No exact full author form in the existing same-thesis identity chain',author_fullname=author));continue
                matched=[d for d in directors if adviser_named(ctx,row['pi'],d)]
                if not matched:continue
                if row['pi']=='Ronan Boulic'and row['name']=='Eray Molla':
                    held.append(dict(pi=row['pi'],student=row['student'],name=row['name'],title=title,doi=doctoral_doi,year=year,reason='Known presentation2015 versus issue2016 boundary conflict: preserve thesis metadata, do not infer in-window membership'));continue
                stamp_key=(row['pi'],row['student'],sha,doctoral_doi,year)
                if stamp_key in seen:continue
                seen.add(stamp_key)
                quote=card.select_one('.col-md-10').get_text(' ',strip=True)
                facts.append(dict(pi=row['pi'],student=row['student'],name=row['name'],type='thesis_adviser',role='phd',years=[year],
                    years_basis='explicit_institutional_doctoral_thesis_issue_event',degree_conferral_not_asserted=True,programme_span_not_asserted=True,
                    sources=[dict(url=url,sha256=sha,quote=quote)],doctoral_doi=doctoral_doi,title=title,
                    author_visible=anchors[0].get_text(' ',strip=True),author_fullname_same_anchor=author,matched_directors=matched,
                    identity_basis='exact_existing_thesis_title_plus_full_institutional_author_form',indexed_DOI_present=bool(title_dois.get(key)),original_bytes_hash_verified=True))
    out=BASE/'proposed-doctoral-thesis-event-facts.json'
    out.write_text(json.dumps(dict(read_only=True,source_facts_only=True,facts=facts,held=held),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),facts=len(facts),members=len({(f['pi'],f['student'])for f in facts}),held=len(held))))


if __name__=='__main__':main()
