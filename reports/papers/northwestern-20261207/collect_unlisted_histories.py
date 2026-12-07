"""Recover dated own faculty profiles for accepted PIs absent from native listings."""
import json
import os
import re
from pathlib import Path
import school_web as W

OUT=Path(os.environ['NW_REPORT'])
TARGETS=[('Daniel Kim','https://www.feinberg.northwestern.edu/faculty-profiles/az/profile.html?xid=34612'),('David M. Liebovitz','https://www.feinberg.northwestern.edu/faculty-profiles/az/profile.html?xid=12353'),('Lance J. Rips','https://psychology.northwestern.edu/people/faculty/core/profiles/lance-rips.html')]
def main():
    con=W.con('northwestern');sources=[];errors=[]
    for name,url in TARGETS:
        try:rows=W.cdx_rows(con,re.sub('^https?://','',url),frm='2016',to='2025',collapse='timestamp:4')
        except RuntimeError as exc:errors.append(dict(pi=name,url=url,error=str(exc)));continue
        print('INDEX',name,len(rows),flush=True);chosen={}
        for r in rows:
            y=int(r['timestamp'][:4])
            if 2016<=y<=2025 and (y not in chosen or abs(int(r['timestamp'][4:8])-701)<abs(int(chosen[y]['timestamp'][4:8])-701)):chosen[y]=r
        for year,r in sorted(chosen.items()):
            try:cap,status,sha,blocks=W.capture(con,r['timestamp'],r['original'],url,'historical-named-faculty-profile')
            except RuntimeError as exc:errors.append(dict(pi=name,url=url,year=year,error=str(exc)));break
            sources.append(dict(pi=name,url=cap,year=year,sha256=sha,status=status,text=' '.join(t for _,t in blocks)))
            print('CAPTURE',name,year,status,flush=True)
        (OUT/'unlisted-history-proposals.json').write_text(json.dumps(dict(sources=sources,errors=errors),indent=1)+'\n')
if __name__=='__main__':main()
