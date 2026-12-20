"""Read only doctoral author/director/date fields in exact saved MARC captures."""
import collections
import gzip
import hashlib
import html
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import atlas_paths as P
from pihier.names import Name,toks
from pihier.students import adviser_named

BASE=P.SCRATCH/'epfl-stage06-20261219'


def key(value):
    return ' '.join(re.findall('[a-z0-9]+',''.join(c for c in unicodedata.normalize('NFKD',str(value).lower())if not unicodedata.combining(c))))


def values(field):return [str(s.text or'').strip()for s in field if s.get('code')=='a']


def source_fields(raw,title):
    positions=[raw.find(v.encode())for v in [title,html.escape(title,quote=False)]]
    positions=[p for p in positions if p>=0]
    if not positions:return []
    pos=min(positions)
    starts=[m.start()for m in re.finditer(rb'<(?:[A-Za-z0-9_]+:)?record(?:\s[^>]*|)>',raw[:pos])]
    if not starts:return []
    end=re.search(rb'</(?:[A-Za-z0-9_]+:)?record\s*>',raw[pos:])
    if not end:return []
    block=raw[starts[-1]:pos+end.end()]
    pattern=rb'<(?:[A-Za-z0-9_]+:)?datafield\b[^>]*\btag=[\"\'](?:245|260|264|502|700|720)[\"\'][^>]*>.*?</(?:[A-Za-z0-9_]+:)?datafield\s*>'
    return [m[0].decode()for m in re.finditer(pattern,block,re.S)]


def main():
    inv=json.loads((BASE/'legacy-date-class-inventory.json').read_text());cat=json.loads((BASE/'legacy-episode-source-inventory.json').read_text())['sources']
    collection=json.loads(gzip.decompress(P.data('collection.json.gz','epfl').read_bytes()));people={p['id']:p for p in collection['people']}
    pis=json.loads(P.data('pis.json','epfl').read_text());nm={p['pi']:Name(p['names'])for p in pis};by_sur=collections.defaultdict(list)
    for pi,name in nm.items():
        for _,surname in name.forms:by_sur[surname].append(pi)
    ctx=SimpleNamespace(nm=nm,nm_full={p['pi']:Name([n for n in p['names']if len((toks(n)or[''])[0])>1]or p['names'])for p in pis},by_sur=by_sur)
    targets=collections.defaultdict(list)
    for row in inv['rows']:
        for relation in row['legacy_relations']:
            if relation['type']=='thesis_adviser':targets[key(relation.get('role'))].append(row)
    facts=[];held=[];seen=set();checked=0
    for sha,saved in cat.items():
        if not saved.get('original_bytes_hash_verified'):continue
        raw=open(saved['raw_file'],'rb').read()
        if b'datafield'not in raw or b'<record'not in raw:continue
        assert hashlib.sha256(raw).hexdigest()==sha
        try:doc=ET.fromstring(raw)
        except ET.ParseError:continue
        checked+=1
        for record in doc.iter():
            if record.tag.rsplit('}',1)[-1]!='record':continue
            fields=[f for f in record if f.tag.rsplit('}',1)[-1]=='datafield']
            titles=[v for f in fields if f.get('tag')=='245'for v in values(f)]
            if len(titles)!=1 or key(titles[0])not in targets:continue
            title=titles[0];committee=' ; '.join(v for f in fields if f.get('tag')=='502'for v in values(f))
            if not re.search(r'thèse|président',committee,re.I):continue
            directors=[]
            for match in re.finditer(r'(?:^|;)\s*([^;]+?)\s*\((?:co[- ]?)?directeurs?(?: de thèse)?\)',committee,re.I):
                for name in re.split(r',\s*(?=Prof|Dr)|\s+et\s+|\s+and\s+',match[1]):
                    name=re.sub(r'^\s*(?:(?:Prof|Dr)\.?\s*)+','',name).strip()
                    if name:directors.append(name)
            if not directors:continue
            publication=[f for f in fields if f.get('tag')in ['260','264']]
            institutions=[str(s.text or'')for f in publication for s in f if s.get('code')=='b']
            if not any('epfl'in key(v).split()for v in institutions):continue
            years={int(s.text)for f in publication for s in f if s.get('code')=='c'and re.fullmatch(r'20\d\d',str(s.text or''))}
            if len(years)!=1:continue
            year=next(iter(years))
            if not 2016<=year<=2026:continue
            authors=[f for f in fields if f.get('tag')in ['100','700']]
            author_names=[v for f in authors for v in values(f)]
            author_ids={str(s.text or'').strip()for f in authors for s in f if s.get('code')=='g'}
            for row in targets[key(title)]:
                person=people.get(row['student'],{});sciper=str(person.get('sciper')or'')
                if sciper and author_ids:
                    bound=sciper in author_ids;identity_basis='literal_same_SCIPER_author'
                else:
                    names=[row['name']]+list((row.get('preimage')or{}).get('pre_correction_member',{}).get('aliases')or[])
                    bound=any(sorted(key(a).split())==sorted(key(n).split())for a in author_names for n in names)
                    identity_basis='full_literal_author_name_and_exact_existing_thesis_title'
                if not bound:continue
                matched=[d for d in directors if adviser_named(ctx,row['pi'],d)]
                if not matched:continue
                if row['pi']=='Ronan Boulic'and row['name']=='Eray Molla':
                    held.append(dict(pi=row['pi'],student=row['student'],name=row['name'],year=year,sha256=sha,reason='Known presentation2015 versus issue2016 boundary: metadata event retained, no inferred2016 membership'));continue
                evidence=source_fields(raw,title)
                if not evidence:continue
                marker=(row['pi'],row['student'],sha,year)
                if marker in seen:continue
                seen.add(marker);receipt=saved['receipts'][0];url=receipt.get('capture_url')or receipt.get('url')or receipt.get('page_url')
                facts.append(dict(pi=row['pi'],student=row['student'],name=row['name'],type='thesis_adviser',role='phd',years=[year],
                    years_basis='explicit_institutional_doctoral_thesis_issue_event',degree_conferral_not_asserted=True,programme_span_not_asserted=True,
                    sources=[dict(url=url,sha256=sha,quote=q)for q in evidence],title=title,author_names=author_names,author_SCIPER=sorted(author_ids),
                    matched_directors=matched,identity_basis=identity_basis,exact_capture_bytes_verified=True,capture_receipt=receipt,
                    original_collection_response_not_claimed_recovered=True))
    out=BASE/'proposed-marc-thesis-event-facts.json'
    out.write_text(json.dumps(dict(read_only=True,source_facts_only=True,metadata_capture_bodies_checked=checked,facts=facts,held=held),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),metadata_bodies_checked=checked,facts=len(facts),members=len({(f['pi'],f['student'])for f in facts}),held=len(held))))


if __name__=='__main__':main()
