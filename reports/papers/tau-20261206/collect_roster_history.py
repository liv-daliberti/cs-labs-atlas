"""Recover dated 2016-2025 official roster evidence for existing Tel Aviv PIs."""
import json
import os
import re
import zlib
from pathlib import Path

import atlas_paths as P
import listing_formats as L
import school_config as S
import school_web as W
from oa_identity_candidates import name_match

OUT=Path(os.environ['TAU_REPORT'])


def main():
    root=Path(os.environ['TAU_PRIVATE_ROOT'])
    assert P.data('school-captures.sqlite','tau').is_relative_to(root)
    con=W.con('tau');pis=json.loads(P.data('pis.json','tau').read_text());sources=[];errors=[]
    for department in S.get('tau')['departments']:
        if department['code'] not in ['CS','EE','MATH']:continue
        for slot in department.get('listings',[]):
            url=slot['url']
            print('ARCHIVE INDEX',department['code'],url,flush=True)
            try:rows=W.cdx_rows(con,re.sub('^https?://','',url),frm='2016',to='2025',collapse='timestamp:4')
            except RuntimeError as exc:
                errors.append(dict(url=url,error=str(exc)));continue
            print('INDEX ROWS',len(rows),flush=True)
            chosen={}
            for row in rows:
                year=int(row['timestamp'][:4])
                if 2016<=year<=2025 and (year not in chosen or abs(int(row['timestamp'][4:8])-701)<abs(int(chosen[year]['timestamp'][4:8])-701)):chosen[year]=row
            for year,row in sorted(chosen.items()):
                try:cap,status,sha,blocks=W.capture(con,row['timestamp'],row['original'],url,'historical-faculty:'+department['code'])
                except RuntimeError as exc:
                    errors.append(dict(url=url,year=year,error=str(exc)));break
                source=dict(url=cap,year=year,sha256=sha,status=status,department=department['code'],format=slot['format'],matches=[])
                if status==200:
                    raw=con.execute('select raw_zlib from captures where capture_url=?',(cap,)).fetchone()[0]
                    body=W.body(raw);html=body.decode('utf8','replace')
                    parser=L.FORMATS[slot['format']][0];parsed=parser(html);source['parsed_rows']=len(parsed)
                    source['text']=' '.join(t for _,t in blocks)
                    for faculty in parsed:
                        if 'Prof.' not in faculty.get('titles',[]):continue
                        targets=[p for p in pis if any(name_match(n,faculty['name_listed'],strict=True) for n in p['names']+[p['pi']])]
                        if len(targets)!=1:continue
                        source['matches'].append(dict(pi=targets[0]['pi'],literal_name=faculty['name_listed'],quote=' '.join(faculty['quote_parts']),rank='Prof.'))
                sources.append(source)
                (OUT/'roster-history-proposals.json').write_text(json.dumps(dict(sources=sources,errors=errors),indent=1,ensure_ascii=False)+'\n')
                print('ARCHIVED',department['code'],year,status,len(source['matches']),flush=True)
    (OUT/'roster-history-proposals.json').write_text(json.dumps(dict(sources=sources,errors=errors),indent=1,ensure_ascii=False)+'\n')


if __name__=='__main__':main()
