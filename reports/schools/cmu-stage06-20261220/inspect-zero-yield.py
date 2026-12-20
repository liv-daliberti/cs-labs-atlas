"""Read-only author metadata for the two newly exposed CMU zero-yield PIs."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import zlib

import atlas_paths as P

out = Path(os.environ['CMU_ZERO_YIELD_OUT'])
assert out.resolve().is_relative_to(P.SCRATCH.resolve()) and not out.exists()
matches = {'Irene Kaplow': [], 'Richard Scheines': []}
for filename, table, identity in [('openalex-sweep.sqlite', 'pages', 'year, page'),
                                  ('pi-works.sqlite', 'works', 'id')]:
    path = P.data(filename, 'cmu')
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as conn:
        for row in conn.execute('select ' + identity + ',body from ' + table):
            raw = zlib.decompress(row[-1])
            if b'kaplow' not in raw.lower() and b'scheines' not in raw.lower():
                continue
            doc = json.loads(raw)
            works = doc if isinstance(doc, list) else [doc]
            for work in works:
                for author in work.get('authorships') or []:
                    names = [author.get('raw_author_name') or '', (author.get('author') or {}).get('display_name') or '']
                    for pi in matches:
                        if not any(pi.split()[-1].casefold() in name.casefold().split() for name in names):
                            continue
                        matches[pi].append(dict(store=str(path), table=table, row_key=list(row[:-1]),
                                                original_json_sha256=hashlib.sha256(raw).hexdigest(),
                                                work={k: work.get(k) for k in ['id', 'doi', 'title', 'publication_year', 'type']},
                                                authorship=author,
                                                coauthors=[(a.get('author') or {}).get('display_name') for a in work.get('authorships') or []]))
payload = dict(school='cmu', scientific_inputs_changed=False, native_written=False,
               interpretation='Surname matches are identity-review candidates, never approval or absence evidence.',
               cases=matches)
out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
print(json.dumps({pi: len(rows) for pi, rows in matches.items()}))
