"""Bounded archive source ladder for the remaining PSU appointment gaps."""
import json
import re
import zlib

import pymupdf
import atlas_paths as P
import cs_related_school as CR
import school_web as W
import stage_gate as G


def main():
    root = P.SCRATCH / 'psu-stage4-1213'
    assert P.data('school-captures.sqlite','psu').is_relative_to(root/'overlay'/'school-data'/'psu')
    c = W.con('psu')
    census = {x['name']:x for x in G.pis_of('psu')}
    _, ov, have = G.periods_have('psu')
    needed = {n:set(G.span_gaps(x)) for n,x in census.items() if not G.period_basis('psu',x,have,ov)}
    path = root/'archive-source-proposals.json'
    out = json.loads(path.read_text()) if path.exists() else []
    done = {(r['name'],r['year']) for r in out if r.get('hits')}
    for seed in json.loads((root/'archive-seeds.json').read_text()):
        names = [n for n in seed['names'] if n in needed]
        years = [y for y in seed['years'] if any(y in needed[n] and (n,y) not in done for n in names)]
        if not names or not years:
            continue
        u = seed['url']
        rows = W.cdx_rows(c,re.sub(r'^https?://','',u),frm=str(min(years)),to=str(max(years)),collapse='timestamp:6')
        for year in years:
            selected = sorted([r for r in rows if r['timestamp'].startswith(str(year))],key=lambda r:abs(int(r['timestamp'][:8])-year*10000-701))[:2]
            for n in names:
                if year in needed[n] and (n,year) not in done and not selected:
                    out.append(dict(name=n,year=year,page_url=u,status='no_200_capture_in_cdx',hits=[]))
            for row in selected:
                cap,st,sha,blocks = W.capture(c,row['timestamp'],row['original'],u,'stage4-bounded-source-ladder')
                text = W.flat(blocks)
                if st == 200:
                    blob = c.execute('select raw_zlib from captures where capture_url=?',(cap,)).fetchone()
                    raw = zlib.decompress(blob[0]) if blob else b''
                    if raw.startswith(b'%PDF'):
                        with pymupdf.open(stream=raw,filetype='pdf') as doc:
                            text=' '.join(' '.join(p.get_text() for p in doc).split())
                for n in names:
                    if year not in needed[n] or (n,year) in done:
                        continue
                    hits=CR.faculty_evidence([('stage4_archive',cap,sha,row['timestamp'],text)],[n]+list(census[n].get('aliases') or [])) if st==200 else []
                    hits=[h for h in hits if h.get('ladder')]
                    out.append(dict(name=n,year=year,page_url=u,url=cap,sha256=sha,status=st,observed=row['timestamp'],hits=hits,text=text if hits else text[:2000]))
                    if hits:done.add((n,year))
                path.write_text(json.dumps(out,indent=1,ensure_ascii=False))
                if all((n,year) in done or year not in needed[n] for n in names):
                    break
            path.write_text(json.dumps(out,indent=1,ensure_ascii=False))
            print(json.dumps(dict(url=u,year=year,found=[n for n in names if (n,year) in done],captures_checked=len(selected))),flush=True)
    print(json.dumps(dict(observations=len(out),proven_person_years=len(done))),flush=True)


if __name__=='__main__':
    main()
