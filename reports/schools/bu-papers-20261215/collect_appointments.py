"""Retain primary BU appointment sources with the project's polite fetcher."""
import hashlib
import json
import os
import sys
import zlib

import atlas_paths as P
import school_web as W

urls = sys.argv[1:] or [
'https://www.bu.edu/met/files/2026/04/Canan_Gunes_Corlu_CV_March2026.pdf',
'https://www.bu.edu/met/news/vodenska-promotion/',
'https://www.bu.edu/csmet/profile/shengzhi-zhang/',
'https://www.bu.edu/csmet/profile/reza-rawassizadeh/',
'https://www.bu.edu/hic/files/2024/06/Annual-Report_FY23.pdf',
'https://www.bu.edu/hic/files/2024/10/Hariri-Institute-FY24-Annual-Report.pdf',
'https://www.bu.edu/hic/about-hic/',
'https://www.bu.edu/csmet/profile/guanglan-zhang/',
'https://www.bu.edu/met/profile/lou-chitkushev/',
]
out = P.SCRATCH / 'bu-s34-papers-20261215' / 'appointment-sources'
out.mkdir(exist_ok=True)
c = W.con('bu')
manifest=out/os.environ.get('APPOINTMENT_MANIFEST','manifest.json')
results=json.loads(manifest.read_text()) if manifest.exists() else []
redirect_depth = dict.fromkeys(urls, 0)
for url in urls:
    response=W.live(c,url,same_origin=True,min_delay=15)
    row=c.execute('select status,sha256,raw_zlib,content_type from live where url=?',(url,)).fetchone()
    result={'url':url,'response':response[:2] if response else None}
    if row and row[0]==200:
        body=zlib.decompress(row[2]); assert hashlib.sha256(body).hexdigest()==row[1]
        suffix='.pdf' if body.startswith(b'%PDF') else '.html'
        path=out/(row[1]+suffix);path.write_bytes(body)
        if suffix=='.pdf':
            import fitz
            doc=fitz.open(stream=body,filetype='pdf');text='\n'.join(p.get_text() for p in doc)
        else:
            text=W.flat(response[2])
        path.with_suffix('.txt').write_text(text)
        result.update(path=str(path),sha256=row[1],characters=len(text))
    results.append(result)
    manifest.write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(result),flush=True)
    if os.environ.get('FOLLOW_OWNED_SAME_HOST') == '1' and redirect_depth[url] < 3:
        from profile_websites_school import same_host_redirect
        target = same_host_redirect(c, url)
        if target and target not in redirect_depth:
            # The native helper checks the retained Location and same host
            # (www and scheme variants included). Each hop rechecks policy,
            # robots, TLS and pacing through W.live; no refusal is bypassed.
            redirect_depth[target] = redirect_depth[url] + 1
            urls.append(target)
