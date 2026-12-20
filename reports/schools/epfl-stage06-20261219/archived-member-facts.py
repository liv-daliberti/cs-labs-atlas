"""Propose person-local, source-dated roster observations; never apply decisions."""
import gzip
import hashlib
import json
import re
import unicodedata
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import atlas_paths as P
import student_recall as R

BASE=P.SCRATCH/'epfl-stage06-20261219'


def norm(name):
    return sorted(re.findall('[a-z0-9]+',''.join(c for c in unicodedata.normalize('NFKD',name.lower())if not unicodedata.combining(c))))


def main():
    inv=json.loads((BASE/'legacy-date-class-inventory.json').read_text())
    cat=json.loads((BASE/'legacy-episode-source-inventory.json').read_text())['sources']
    people={p['id']:p for p in json.loads(gzip.decompress(P.data('collection.json.gz','epfl').read_bytes()))['people']}
    doms={};facts=[];held=[]
    for row in inv['rows']:
        person=people.get(row['student'],{});sciper=str(person.get('sciper')or'')
        names=[row['name']]+list((row.get('preimage')or{}).get('pre_correction_member',{}).get('aliases')or[])
        for index,relation in enumerate(row['independently_sourced_relations']):
            if relation['years']:continue
            candidates=[]
            for source in relation['sources']:
                url=source.get('capture_url')or source['url'];sha=source.get('sha256');saved=cat.get(sha)or{}
                if any(x in url for x in ('infoscience','search-api','people.epfl.ch','published-theses')):
                    continue
                if not saved.get('original_bytes_hash_verified'):continue
                if sha not in doms:
                    raw=open(saved['raw_file'],'rb').read();assert hashlib.sha256(raw).hexdigest()==sha
                    doms[sha]=BeautifulSoup(raw,'html.parser')
                dom=doms[sha]
                for anchor in dom.find_all('a'):
                    label=anchor.get_text(' ',strip=True)
                    href=anchor.get('href')or'';path=urlsplit(href).path.rstrip('/')
                    exact_profile=bool(sciper and re.fullmatch('/'+re.escape(sciper),path))
                    if not exact_profile and not any(norm(label)==norm(n)for n in names):continue
                    card=anchor.find_parent('tr')
                    if card is None:
                        card=next((p for p in anchor.parents if p.name=='div' and set(p.get('class')or[])&{'pers_bloc','txt_bloc','person','person-card','card'}),None)
                    if card is None:continue
                    quote=card.get_text(' ',strip=True)
                    if len(quote)>800:continue
                    heads=[h.get_text(' ',strip=True)for h in anchor.find_all_previous(['h2','h3','h4'])][:5]
                    phase=next((h for h in heads if re.search(r'\b(?:current|former|past|alumni|previous)\b',h,re.I)),None)
                    if phase and re.search(r'\b(?:former|past|alumni|previous)\b',phase,re.I):continue
                    if re.search('guest.*phd|visiting.*(?:phd|student)',quote,re.I):role='visiting'
                    elif re.search('post.?doc',quote,re.I):role='postdoc'
                    elif re.search('doctoral assistant|ph\.?d\.? student',quote,re.I):role='phd'
                    elif re.search('scientist|research assistant|project assistant',quote,re.I):role='research_staff'
                    elif any(re.fullmatch('ph\.?d\.? students|doctoral students',h,re.I)for h in heads[:1]):role='phd'
                    else:continue
                    flat=lambda s:re.sub(r'\s+',' ',s).strip()
                    raw_text=open(saved['text_file']).read()
                    if flat(quote)not in flat(raw_text):continue
                    archive=re.search(r'/web/(\d{4})\d{4,10}',url)
                    if archive:year=int(archive.group(1));date_basis='archive_capture'
                    else:
                        receipts=[r for r in saved['receipts']if url in [r.get('url'),r.get('page_url'),r.get('capture_url')]]
                        dates=[str(r.get('observed')or r.get('fetched_at')or'')for r in receipts]
                        dates=[d for d in dates if re.match('20\d\d',d)]
                        if not dates:continue
                        year=int(min(dates)[:4]);date_basis='original_live_capture_receipt'
                    if not 2016<=year<=2026:continue
                    candidates.append(dict(type='researched_membership',years=[year],role=role,sources=[dict(url=url,sha256=sha,quote=quote)],
                        source_fact=dict(identity_basis='same_literal_sciper_link'if exact_profile else'full_literal_name_within_PI',literal_name=label,
                                         anchor_href=href,nearby_headings=heads,date_basis=date_basis,original_bytes_hash_verified=True)))
            if candidates:
                unique=[]
                for c in candidates:
                    if c not in unique:unique.append(c)
                facts.append(dict(pi=row['pi'],student=row['student'],name=row['name'],original_relation_index=index,episodes=unique))
            else:held.append(dict(pi=row['pi'],student=row['student'],name=row['name'],original_relation_index=index,
                                  reason='No source-bound dated person-local current-role card verified by this bounded extractor; original remains provenance.'))
    out=BASE/'proposed-reified-roster-facts.json'
    out.write_text(json.dumps(dict(read_only=True,source_facts_only=True,facts=facts,held=held),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),reified_relations=len(facts),episodes=sum(len(x['episodes'])for x in facts),held=len(held))))


if __name__=='__main__':main()
