"""Map faculty names in retained multi-year catalogues; accepts no annual appointments."""
import json
import os
import re
import sqlite3
from pathlib import Path
from bs4 import BeautifulSoup
import atlas_paths as P
import school_web as W
from oa_identity_candidates import name_match

OUT=Path(os.environ['RUTGERS_REPORT'])
RANK=re.compile(r'^(?:(?:distinguished|associate|assistant|teaching|research|university|board of governors|adjunct|visiting)\s+)*professors?(?:\s+[IVX]+)?(?:\s+of\s+practice)?\s*[:;]?$',re.I)
STOP=re.compile(r'emerit|lecturers?|instructors?|administrative|courses|admission|requirements',re.I)

def main():
    source=json.loads((OUT/'catalogue-source-pages.json').read_text());pis=json.loads(P.data('pis.json','rutgers').read_text())
    cache=sqlite3.connect(OUT/'history-captures.sqlite',timeout=60);rows=[]
    for page in source:
        if page.get('status')!=200 or not page.get('edition_link'):continue
        edition=page['edition_link']['label'];year=int(re.search(r'20\d\d',edition).group())
        if not 2016<=year<=2026:continue
        raw=cache.execute('select body from pages where url=? and status=200',(page['url'],)).fetchone()
        if not raw:continue
        soup=BeautifulSoup(W.body(raw[0]),'html.parser');body=soup.select_one('span.generic-body')
        if body is None:continue
        rank=None
        for leaf in body.stripped_strings:
            text=' '.join(leaf.split())
            if RANK.fullmatch(text):rank=text;continue
            if STOP.search(text) and (len(text)<100 or text.endswith(':')):rank=None;continue
            if not rank or len(text)>700:continue
            name=text.split(',',1)[0].strip()
            if len(name)>75 or not re.search(r',\s*(?:[BMDS]\.?\s*[ASc]|Ph\.?D|Dip|Graduate)',text,re.I):continue
            hits=[p['pi'] for p in pis if any(name_match(n,name,strict=True) for n in p['names'])]
            if len(hits)==1:rows.append(dict(pi=hits[0],year=year,rank=rank,quote=text,url=page['url'],sha256=page['sha256'],captured_at=page.get('at'),edition=edition,raw_name=name))
    rows=list({(r['pi'],r['year'],r['url']):r for r in rows}.values())
    (OUT/'catalogue-observation-proposals.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    print('Unaccepted catalogue candidates',len(rows))
    for year in sorted({r['year'] for r in rows}):print(year,sorted(r['pi']+' ['+r['rank']+']' for r in rows if r['year']==year))

if __name__=='__main__':main()
