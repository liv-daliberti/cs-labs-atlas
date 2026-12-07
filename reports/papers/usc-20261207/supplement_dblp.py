"""Recover two primary-verified faculty name variants from one offline dump pass."""
import collections
import gzip
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

import atlas_paths as P
from dblp_dump_pages import PAGES

OUT=Path(os.environ['USC_REPORT'])


def main():
    sys.argv=['dblp_dump_persons.py','usc']
    import dblp_dump_persons as D
    seeds={'https://dblp.org/pid/t/ShangHuaTeng':['Shang-Hua Teng'],'https://dblp.org/pid/22/6935':['T. K. Satish Kumar']}
    owner=collections.defaultdict(set)
    for pid,names in seeds.items():
        for name in names:owner[name].add(pid)
    persons={};xml={};pubs=collections.defaultdict(list);pages={};seen_names=collections.defaultdict(set)
    for typ,key,body in D.records():
        pid='https://dblp.org/pid/'+key.split('/',1)[1]if typ=='www'and key.startswith('homepages/')else None
        if pid in seeds:
            names=[D.text(a)for _,a in D.AUTH.findall(body)];urls=[D.text(u)for u in D.URL.findall(body)];notes=D.NOTE.findall(body)
            assert set(names)<=set(seeds[pid]),('Unseeded original profile name requires a second pass',pid,names)
            persons[pid]=dict(names=names,urls=urls,orcid=sorted({m.group(1)for u in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})',u)]if m}),affiliations=[D.text(v)for t,v in notes if t=='affiliation'],disambiguation=any(t=='disambiguation'for t,_ in notes),pubs=[])
            xml[pid]=dict(sha256=hashlib.sha256(body.encode()).hexdigest(),body=body)
        if typ in ['www','data']:continue
        auths=[(D.text(a),(D.ORC.search(attr)or[None,None])[1])for attr,a in D.AUTH.findall(body)];hit={pid for name,_ in auths for pid in owner.get(name,[])}
        if not hit:continue
        title=D.TITLE.search(body);year=D.YEAR.search(body);ps=PAGES.search(body)
        rec=dict(key=key,type=typ,title=D.text(title.group(1))if title else'',year=int(year.group(1))if year else None,dois=sorted({html.unescape(d).strip().lower()for d in D.DOI.findall(body)}),authors=[list(a)for a in auths])
        for target in hit:pubs[target].append(rec);seen_names[target].update(n for n,_ in auths if n in seeds[target])
        if ps:pages[key]=html.unescape(ps.group(1)).strip()
    assert set(persons)==set(seeds)and all(pubs.values())
    for pid,per in persons.items():
        assert set(per['names'])==seen_names[pid]
        per['pubs']=pubs[pid]
    a=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'));b=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))
    before=len(a['persons']);a['persons'].update(persons);b['profiles'].update(xml);b['pages'].update(pages)
    for name,pids in owner.items():a.setdefault('by_name',{})[D.base(name)]=sorted(set(a.get('by_name',{}).get(D.base(name),[]))|pids)
    for name,value in [('dblp-persons.json.gz',a),('integration-dblp-xml.json.gz',b)]:
        temporary=OUT/(name+'.tmp')
        with gzip.open(temporary,'wt')as f:json.dump(value,f,ensure_ascii=False)
        temporary.replace(OUT/name)
    result=dict(original_profiles=before,profiles_after=len(a['persons']),source_dump=str(P.DBLP_DUMP_XML),source='Existing official monthly dump; no snapshot refresh or live profile substitution',recovered={pid:dict(names=p['names'],publications=len(p['pubs']),in_window=sum(2016<=int(q.get('year')or 0)<=2026 for q in p['pubs']))for pid,p in persons.items()})
    (OUT/'supplemental-dblp-collection.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':main()
