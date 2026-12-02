"""X3: embed title + abstract texts with the study's abstract setup (SPECTER2 + proximity adapter, CLS, fp16; embeddings/embed.py Embedder).

  target_embed.py proposals                 OUT/target/proposals_<mode>_<i>of<n>.sqlite (props) -> target/emb_props_<mode>.npz (keys, X float16)
  target_embed.py industry_orig | industry_allai   industry_sample.parquet (original) or industry_rw.sqlite (rewritten) -> emb_industry_*.npz
Raw vectors, as the store keeps them; the analysis centres and normalises (labrel.space).
"""
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'embeddings'))
sys.path.insert(0, str(HERE))
import labrel as LR  # noqa: E402

T = LR.OUT / 'target'


def embed_rows(rows, out, tag):
    """rows: [(key, title, text)] -> npz (keys, X)."""
    import embed as EM
    if out.exists():
        print('exists', out); return
    E = EM.Embedder('specter2_proximity')
    seqs = [E.encode_abstract(t or '', a or '') for _, t, a in rows]
    order = np.argsort([len(s) for s in seqs])
    X = np.zeros((len(rows), E.cfg['dim']), np.float16)
    t0 = time.time()
    CH = 20000
    for c in range(0, len(order), CH):
        ix = order[c:c + CH]
        v, _ = E.embed([seqs[i] for i in ix])
        X[ix] = v.astype(np.float16)
        print(tag, c + len(ix), len(rows), round(time.time() - t0), flush=True)
    tmp = out.with_name('.tmp-' + out.name)
    np.savez(tmp, keys=np.array([r[0] for r in rows]), X=X)
    Path(str(tmp) + '.npz').replace(out)   # np.savez appends .npz


def main(what):
    if what == 'proposals':
        for mode in ('cond', 'generic'):
            rows = []
            for f in sorted(T.glob(f'proposals_{mode}_*of*.sqlite')):
                db = sqlite3.connect(f'file:{f}?mode=ro', uri=True)
                rows += [(f'{k}##{i}', t, a) for k, i, t, a in db.execute('select key, idx, title, abstract from props where mode=?', (mode,)) if len(a.split()) >= 20]
            if rows:
                embed_rows(rows, T / f'emb_props_{mode}.npz', mode)
    else:
        s = pd.read_parquet(T / 'industry_sample.parquet')
        if what == 'industry_orig':
            embed_rows([(str(w), t, a) for w, t, a in zip(s.w, s.title, s.abstract)], T / 'emb_industry_orig.npz', 'ind-orig')
            return
        db = sqlite3.connect(f'file:{T / "industry_rw.sqlite"}?mode=ro', uri=True)
        title = dict(zip(s.w.astype(str), s.title))
        rows = [(w, title[w], txt) for w, txt in db.execute('select w, text from rw where ok=1')]
        embed_rows(rows, T / 'emb_industry_allai.npz', 'ind-rw')


if __name__ == '__main__':
    main(sys.argv[1])
