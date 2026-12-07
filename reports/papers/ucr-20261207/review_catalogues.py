"""Extract literal faculty-role candidates; no reviewed appointment evidence is written."""
import base64
import gzip
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import atlas_paths as P
from oa_identity_candidates import name_match

OUT = Path(os.environ['UCR_REPORT'])
ROLE = re.compile(r'^(?:(?:Full|Distinguished|University|Assistant|Associate|Acting|Adjunct|Visiting|Research|Clinical|Teaching|Cooperating|Affiliated)\s+)*(?:Professors?(?:\s+Emeriti)?|Faculty|Lecturers?(?:\s+with Security of Employment)?)\*?$', re.I)


def main():
    pis = json.loads(P.data('pis.json', 'ucr').read_text())
    aliases = json.loads((OUT / 'name-aliases.json').read_text())
    candidates = []
    for path in sorted(OUT.glob('catalogue-20??.json.gz')):
        doc = json.load(gzip.open(path, 'rt'))
        if not doc.get('raw_base64'):
            print('UNREAD', path.name, doc.get('note'), flush=True)
            continue
        raw = base64.b64decode(doc['raw_base64'])
        assert hashlib.sha256(raw).hexdigest() == doc['sha256']
        cp = OUT / ('catalogue-plain-' + str(doc['year']) + '.json.gz')
        if cp.exists():
            pages = json.load(gzip.open(cp, 'rt'))
        else:
            text = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-', '-'], input=raw, capture_output=True, check=True, timeout=180).stdout.decode('utf8', 'replace')
            pages = text.split('\f')
            with gzip.open(cp, 'wt') as f:
                json.dump(pages, f, ensure_ascii=False)
        role, role_at, line_offset = '', -1000, 0
        for index, page in enumerate(pages):
            lines = [' '.join(line.split()) for line in page.splitlines()]
            for i, line in enumerate(lines):
                if ROLE.fullmatch(line):
                    role, role_at = line, line_offset+i
                if not line or len(line) > 170:
                    continue
                direct = re.match(r'^(.+?)\s*\((?:19|20)\d\d\)\s*$', line)
                faculty = re.match(r'^(.+?)(?:,\s*|\s+)(?:Ph\.D\.?|M\.D\.?|D\.O\.?|D\.Sc\.?)', line)
                raw_name = direct[1] if direct else faculty[1] if faculty else ''
                if not raw_name:
                    continue
                rank = ' '.join(lines[i+1:i+3]) if direct else role if line_offset+i-role_at <= 75 else ''
                if not re.search(r'professor|lecturer|faculty', rank, re.I):
                    continue
                matching = [p for p in pis if any(name_match(n, raw_name, strict=True) for n in p['names'] + aliases.get(p['pi'], {}).get('aliases', []))]
                if len(matching) != 1:
                    continue
                candidates.append(dict(pi=matching[0]['pi'], year=doc['year'], physical_page=index+1,
                    raw_name=raw_name, role=rank, name_line=line, quote=(line + ' ' + rank) if direct else rank + ' [...] ' + line,
                    url=doc['url'], sha256=doc['sha256'], observed=str(doc['year']),
                    context='\n'.join(lines[max(0,i-3):i+5]),
                    category='direct_faculty_entry' if direct else 'faculty_list_role_heading',
                    held=bool(re.search(r'cooperating|affiliated|emerit|adjunct|visiting', rank, re.I))))
            line_offset += len(lines)
        print(doc['year'], 'faculty-role candidates', sum(r['year']==doc['year'] for r in candidates), flush=True)
    (OUT / 'catalogue-faculty-candidates.json').write_text(json.dumps(candidates, indent=2, ensure_ascii=False) + '\n')
    for p in pis:
        rows = [r for r in candidates if r['pi']==p['pi'] and not r['held']]
        print(p['pi'], sorted({r['year'] for r in rows}), flush=True)


if __name__ == '__main__':
    main()
