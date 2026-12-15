"""Capture exact dated faculty/profile sources for Guanglan Zhang's gap years."""
import json
import re

import atlas_paths as P
import school_web as W

c=W.con('bu')
urls=['https://www.bu.edu/met/faculty-research/faculty/','https://www.bu.edu/csmet/profile/guanglan-zhang/','https://www.bu.edu/met/profile/guanglan-zhang/']
out=P.SCRATCH/'bu-s34-papers-20261215/guanglan-gap-captures.json'
results=[]
for url in urls:
    rows=W.cdx_rows(c,re.sub('^https?://','',url),frm='2023',to='2025',collapse='timestamp:6')
    for year in (2023,2024,2025):
        candidates=[r for r in rows if r['timestamp'].startswith(str(year))]
        candidates.sort(key=lambda r:abs(int(r['timestamp'][:8])-int(str(year)+'0701')))
        for r in candidates[:2]:
            cap,status,sha,blocks=W.capture(c,r['timestamp'],r['original'],url,'stage4:Guanglan Zhang')
            text=W.flat(blocks)
            hits=[]
            for match in re.finditer(r'Guang\s*lan Zhang',text,re.I):
                hits.append(text[max(0,match.start()-30):match.end()+250])
            result=dict(year=year,url=cap,page=url,status=status,sha256=sha,subject_contexts=hits)
            results.append(result);out.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n');print(json.dumps(result),flush=True)
            if status==200 and any(re.search(r'\b(?:Associate |Assistant )?Professor\b',s) for s in hits):break
