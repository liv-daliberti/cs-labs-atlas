"""Retain local snapshot author proposals; this grants no identity binding."""
import json

import atlas_paths as P
import oa_snapshot as O


def main():
    needles = ['%Saphra%', '%Zaoxing%', '%Sophie Hao%', '%Jean Morrison%']
    out = []
    db, date = O.conn()
    query = 'select id, body from authors where ' + ' or '.join('name like ?' for _ in needles)
    for aid, body in db.execute(query, needles):
        out.append(dict(id=aid, record=O.unpack(body), snapshot=date))
    path = P.SCRATCH / 'bu-s34-papers-20261215' / 'snapshot-author-candidates.json'
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(candidates=len(out), path=str(path))))


if __name__ == '__main__':
    main()
