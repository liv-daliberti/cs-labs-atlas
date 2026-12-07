"""Search the official predecessor and prior .html faculty listing URLs."""
import json
import os
import re
from pathlib import Path
import school_web as W

OUT=Path(os.environ['NW_REPORT'])
URLS=[('CS','https://www.mccormick.northwestern.edu/computer-science/people/faculty.html'),('EECS','https://www.mccormick.northwestern.edu/electrical-engineering-computer-science/people/faculty.html'),('EECS','https://www.mccormick.northwestern.edu/electrical-engineering-computer-science/people/faculty/')]
def main():
    con=W.con('northwestern');sources=[];errors=[]
    for dept,url in URLS:
        try:rows=W.cdx_rows(con,re.sub('^https?://','',url),frm='2016',to='2022',collapse='timestamp:4')
        except RuntimeError as exc:errors.append(dict(url=url,error=str(exc)));continue
        print('INDEX',dept,url,len(rows),flush=True)
        chosen={}
        for r in rows:
            y=int(r['timestamp'][:4])
            if 2016<=y<=2022 and (y not in chosen or abs(int(r['timestamp'][4:8])-701)<abs(int(chosen[y]['timestamp'][4:8])-701)):chosen[y]=r
        for year,r in sorted(chosen.items()):
            try:cap,status,sha,blocks=W.capture(con,r['timestamp'],r['original'],url,'historical-faculty:'+dept)
            except RuntimeError as exc:errors.append(dict(url=url,year=year,error=str(exc)));break
            sources.append(dict(url=cap,year=year,sha256=sha,status=status,department=dept,format='northwestern_mccormick_faculty',matches=[]))
            print('CAPTURE',dept,year,status,flush=True)
        (OUT/'prior-roster-proposals.json').write_text(json.dumps(dict(sources=sources,errors=errors),indent=1)+'\n')
if __name__=='__main__':main()
