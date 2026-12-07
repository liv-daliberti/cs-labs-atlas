"""Read every frozen OA page for exact Fuqing name forms; no identity verdict."""
import collections
import gzip
import hashlib
import json
import re
import sqlite3
import zlib
from pathlib import Path
import atlas_paths as P

root = P.SCRATCH / 'stage5-pku-20261206'
out = root / 'fuqing-full-frozen-name-scan.json.gz'
assert not out.exists()
seal_path = root / 'native-final-bounded-successor/input-seal.json'
seal = json.loads(seal_path.read_text())
source = Path(next(p for p in seal['all_private_native_inputs'] if p.endswith('openalex-sweep.sqlite')))
def stat():
    s=source.stat()
    return dict(bytes=s.st_size, modified_ns=s.st_mtime_ns)
before=stat()
c=sqlite3.connect('file:'+str(source)+'?mode=ro&immutable=1', uri=True)
coverage=c.execute('select year,count(*),sum(n),max(count) from pages group by year order by year').fetchall()
forms=['Yang, Fuqing', 'Yang Fuqing', 'Fuqing Yang', '杨芙清']
def exact(value):
    return value == '杨芙清' or re.sub('[^a-z]', '', value.casefold()) in {'fuqingyang','yangfuqing'}
pages=[]; matches=[]; counts=collections.Counter(); total=0
for year,page,fetched,body in c.execute('select year,page,fetched_at,body from pages order by year,page'):
    works=json.loads(zlib.decompress(body));total+=len(works)
    page_meta=dict(year=year,page=page,fetched_at=fetched,rows=len(works),compressed_source_sha256=hashlib.sha256(body).hexdigest())
    pages.append(page_meta)
    for work in works:
        hits=[]
        for pos,a in enumerate(work.get('authorships') or []):
            found={field:val for field,val in [('raw_author_name',a.get('raw_author_name') or ''),('author.display_name',(a.get('author') or {}).get('display_name') or '')] if exact(val)}
            if found: hits.append(dict(position=pos,exact_name_fields=found,original_authorship=a))
        if hits:
            counts[str(year)]+=1
            matches.append(dict(stored_page=page_meta,matched_byline_positions=hits,original_captured_work=work))
    print('FUQING_PAGE',year,page,len(works),len(matches),flush=True)
c.close()
after=stat();assert before==after
result=dict(source=str(source),input_seal=str(seal_path),input_seal_sha256=hashlib.sha256(seal_path.read_bytes()).hexdigest(),source_before=before,source_after=after,unchanged=True,search_forms=forms,matching_rule='Exact complete Latin letters after punctuation/space/case normalization; exact CJK; both raw name and provider display name inspected independently. No substring, surname-only, or invented alias.',scope='All existing frozen institutional OA pages across full stored window; target2025/2026 separately counted. No refresh or global absence inference.',coverage=coverage,total_works_read=total,total_pages_read=len(pages),matched_works_by_year=dict(counts),target2025_2026_matches=sum(v for k,v in counts.items() if k in {'2025','2026'}),all_pages=pages,matches=matches,identity_or_admission_verdict=None)
out.write_bytes(gzip.compress(json.dumps(result,ensure_ascii=False).encode(),mtime=0))
print('FUQING_FROZEN_SCAN_FINISHED',total,dict(counts),len(matches),hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
