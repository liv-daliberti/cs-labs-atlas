"""Deduplicate reviewed source labels while retaining every bibliography identifier."""
import collections
import csv
import json
import os
from pathlib import Path
from pihier.common import ndoi
OUT=Path(os.environ['USC_REPORT'])
def main():
    path=OUT/'faculty-bibliography-combined-2016-2026.csv';original=OUT/'faculty-bibliography-source-entries-2016-2026.csv'
    if 'source_entries'not in next(csv.reader(path.open())):original.write_bytes(path.read_bytes())
    mapping=json.loads((OUT/'faculty-entry-map.json').read_text())['canonical_for'];merged={};rows=list(csv.DictReader(original.open()))
    for r in rows:
        source=r['pi'];r['pi']=mapping[source];key=(r['pi'],'doi:'+ndoi(r['doi'])if r['doi']else'oa:'+r['openalex']if r['openalex']else'dblp:'+r['dblp']if r['dblp']else'url:'+r['paper_url'])
        if key not in merged:
            r.update(source_entries=[],source_openalex_ids=[],source_record_sha256s=[]);merged[key]=r
        m=merged[key];m['source_entries'].append(source)
        for k,target in [('openalex','source_openalex_ids'),('source_sha256','source_record_sha256s')]:
            if r.get(k):m[target].append(r[k])
        for k in ['dblp','dblp_source_sha256']:
            m[k]='; '.join(sorted(set(filter(None,m[k].split('; ')+r[k].split('; ')))))
    out=list(merged.values())
    for r in out:
        for k in ['source_entries','source_openalex_ids','source_record_sha256s']:r[k]=json.dumps(sorted(set(r[k])),ensure_ascii=False)
    out.sort(key=lambda r:(r['pi'],-int(r['year']),r['title']))
    with path.open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    summary=json.loads((OUT/'takeover-combined-bibliography-result.json').read_text());summary.update(source_faculty_entries=183,faculty=179,faculty_with_records=len({r['pi']for r in out}),source_entry_bibliography_links=len(rows),duplicate_label_or_identifier_rows_consolidated=len(rows)-len(out),combined_faculty_bibliography_records=len(out),records_by_faculty=dict(sorted(collections.Counter(r['pi']for r in out).items())),records_by_year={str(y):sum(int(r['year'])==y for r in out)for y in range(2016,2027)})
    (OUT/'takeover-combined-bibliography-result.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n');print('Canonical bibliography',len(out),'links;',len(rows)-len(out),'duplicate source-label/identifier rows consolidated',flush=True)
if __name__=='__main__':main()
