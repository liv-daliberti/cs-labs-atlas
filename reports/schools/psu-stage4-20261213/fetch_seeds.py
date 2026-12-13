"""Fetch exact reviewed source leads into the private school's capture store."""
import hashlib
import json
import re
import urllib.parse

import atlas_paths as P
import school_config as S
import school_web as W


def main():
    out = P.SCRATCH / 'psu-stage4-1213'
    expected = out / 'overlay' / 'school-data' / 'psu'
    assert P.data('school-captures.sqlite', 'psu').is_relative_to(expected), 'Private school tree must be explicit in Slurm environment'
    c = W.con('psu')
    seeds = json.loads((out / 'source-seeds.json').read_text())
    records = []
    for seed in seeds:
        u = seed['url']
        mode = S.host_use('psu', urllib.parse.urlsplit(u).netloc)
        result = None
        if mode == 'live':
            result = W.live(c, u)
            if result:
                st, sha, blocks = result
                record = dict(seed, status=st, sha256=sha, text=W.flat(blocks))
                meta = c.execute('select fetched_at from live where url=?', (u,)).fetchone()
                record['observed'] = meta[0] if meta else None
            else:
                record = dict(seed, status='policy_or_host_refusal')
        elif mode == 'wayback-only':
            rows = W.cdx_rows(c, re.sub(r'^https?://', '', u), frm='2016', to='2026', collapse='timestamp:6')
            if rows:
                r = max(rows, key=lambda x: x['timestamp'])
                cap, st, sha, blocks = W.capture(c, r['timestamp'], r['original'], u, 'stage4-reviewed-source-lead')
                record = dict(seed, url=cap, page_url=u, status=st, sha256=sha, text=W.flat(blocks), observed=r['timestamp'])
            else:
                record = dict(seed, status='no_archived_capture_found')
        else:
            record = dict(seed, status='charter_host_unavailable')
        records.append(record)
        (out / 'seed-source-pages.json').write_text(json.dumps(records, indent=1, ensure_ascii=False))
        print(json.dumps({k:v for k,v in record.items() if k != 'text'}), flush=True)
    # Capture-store hashes remain the originals, and every extracted statement is only a proposal.
    (out / 'seed-input-sha256.txt').write_text(hashlib.sha256((out / 'source-seeds.json').read_bytes()).hexdigest() + '\n')


if __name__ == '__main__':
    main()
