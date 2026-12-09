"""Complete all retained publication lists without dropping any prior source record."""
import collections
import gzip
import hashlib
import html
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil

spec=importlib.util.spec_from_file_location('_nanjing_complete_sources',Path(__file__).with_name('nanjing_sources.py'))
sources=importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)
P,ROOT=sources.P,sources.ROOT
from dblp_dump_persons import AUTH,DOI,ORC,TITLE,YEAR,base,records,text  # noqa: E402


def main():
    dest=P.data('dblp-dump-persons-school.json.gz','nju')
    page_dest=P.data('dblp-dump-pages-school.json.gz','nju')
    suffix=os.environ.get('NJU_SOURCE_ROUND','')
    assert not suffix or re.fullmatch(r'[a-z0-9-]+',suffix)
    suffix='-'+suffix if suffix else ''
    archive=ROOT/('catalog-before-completion'+suffix)
    archive.mkdir(exist_ok=False)
    shutil.copy2(dest,archive/dest.name)
    if page_dest.exists():
        shutil.copy2(page_dest,archive/page_dest.name)
    prior=json.load(gzip.open(dest,'rt'))
    persons={pid:dict(row,pubs=[])for pid,row in prior['persons'].items()}
    catalog=json.load(gzip.open(ROOT/('original-person-catalog'+suffix+'.json.gz'),'rt'))['persons']
    homes=json.load(gzip.open(ROOT/'dblp-owned-homepages.json.gz','rt'))['persons']
    for row in [*catalog.values(),*homes]:
        assert hashlib.sha256(row['xml'].encode()).hexdigest()==row['sha256']
        pid=row['pid']
        if pid in persons:
            assert persons[pid]['names']==row['names'],pid
        persons[pid]=dict(row,pubs=[])
    owners=collections.defaultdict(set)
    for pid,row in persons.items():
        for name in row['names']:
            owners[name].add(pid)
    pages={}
    for typ,key,body in records():
        if typ in ('www','data'):
            continue
        authors=[(text(a),(ORC.search(attr)or[None,None])[1])for attr,a in AUTH.findall(body)]
        hits={pid for name,_ in authors for pid in owners.get(name,())}
        if not hits:
            continue
        title,year=TITLE.search(body),YEAR.search(body)
        pub=dict(key=key,type=typ,title=text(title.group(1))if title else'',year=int(year.group(1))if year else None,
                 dois=sorted({html.unescape(d).strip().lower()for d in DOI.findall(body)}),authors=[list(a)for a in authors])
        for pid in hits:
            persons[pid]['pubs'].append(pub)
        match=re.search(r'<pages>([^<]*)</pages>',body)
        if match and typ in ('article','inproceedings','incollection'):
            pages[key]=html.unescape(match.group(1)).strip()
    for pid,row in prior['persons'].items():
        old={json.dumps(p,sort_keys=True)for p in row.get('pubs')or[]}
        new={json.dumps(p,sort_keys=True)for p in persons[pid]['pubs']}
        assert old<=new,('Original publication record missing',pid)
    if page_dest.exists():
        old_pages=json.load(gzip.open(page_dest,'rt')).get('pages',{})
        assert all(k not in pages or pages[k]==v for k,v in old_pages.items()),'Page-source disagreement'
        pages={**old_pages,**pages}
    by_name=collections.defaultdict(list)
    for pid,row in persons.items():
        for name in row['names']:
            by_name[base(name)].append(pid)
    for path,value in ((dest,dict(dump=P.DBLP_DUMP_FILE,persons=persons,by_name=dict(by_name))),
                       (page_dest,dict(dump=P.DBLP_DUMP_FILE,pages=pages))):
        temporary=path.with_name(path.name+'.complete.tmp.gz')
        with gzip.open(temporary,'wt')as stream:
            json.dump(value,stream,ensure_ascii=False)
        temporary.replace(path)
    result=dict(prior_persons=len(prior['persons']),persons=len(persons),publications=len({p['key']for r in persons.values()for p in r['pubs']}),
                page_ranges=len(pages),all_prior_persons_and_publications_preserved=True,
                sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in (dest,page_dest)})
    (ROOT/('catalog-completion'+suffix+'-verification.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    assert P.CODE.resolve()==(ROOT/'private-nju').resolve()
    main()
