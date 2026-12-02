"""I2 extraction + embedding, one shard of OUT/sample.parquet per task (GPU, resumable).

Per paper (one PDF open): figure and table captions (text blocks that start 'Figure N' / 'Fig. N' / 'Table N'), the figure regions (ai-writing/figlab/extract.py's
page_figures: embedded images and vector drawings merged by proximity), each region rendered in memory at DPI, padded to a square on white and embedded with DINOv2
base (CLS + mean patch, 2 x 768, each L2-normalised; figlab/embed.py's recipe); the paper vector is the mean of its figure vectors. The caption text of the paper
(concatenated in page order) is embedded with SPECTER2 base (512-token windows, CLS, mean). Nothing but the shard container is written: no image leaves the node.
-> OUT/shards/<name>-<i>of<n>.sqlite   papers(k, n_pages, n_caps, n_figs, err, seconds, captions text, cap_emb blob f16[768], img_emb blob f16[1536])
usage: figid_extract.py --name pool|pilot --shard i --of n [--budget 3000] [--no-images]"""
import argparse
import hashlib
import io
import re
import shutil
import signal
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'figlab'))
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
import atlas_paths as P  # noqa: E402

OUT = Path(P.HOMOGENIZATION_STUDY) / 'work' / 'ai40-20261130' / 'labrel' / 'figures-id'
MAX_PAGES, MAX_FIGS, DPI, PAPER_SECONDS = 30, 16, 100, 90
CAP_RX = re.compile(r'^\s*(fig(ure)?\.?|tab(le)?\.?)\s*[A-Z]?\d+\s*[.:|\-]', re.I)
CAP_CHARS, MAX_CAPS = 700, 40


def one_paper(args):
    """(k, n_pages, caption list, [uint8 224x224x3 arrays], err, seconds); runs in a worker process."""
    import pymupdf
    import extract as FX
    k, pdf, images = args
    t0 = time.time()
    caps, ims, n_pages, err = [], [], 0, None
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError(f'over {PAPER_SECONDS} s')))
    signal.alarm(PAPER_SECONDS)
    try:
        doc = pymupdf.open(pdf)
        n_pages = doc.page_count
        for pno in range(min(n_pages, MAX_PAGES)):
            page = doc[pno]
            blocks = page.get_text('blocks')
            for i, b in enumerate(blocks):
                if b[6] != 0:
                    continue
                t = ' '.join((b[4] or '').split())
                if CAP_RX.match(t) and len(caps) < MAX_CAPS:
                    if len(t) < 60 and i + 1 < len(blocks) and blocks[i + 1][6] == 0:   # label and text in separate blocks
                        t += ' ' + ' '.join((blocks[i + 1][4] or '').split())
                    caps.append(t[:CAP_CHARS])
            if images and len(ims) < MAX_FIGS:
                from PIL import Image
                for g, _ in FX.page_figures(page):
                    if len(ims) >= MAX_FIGS:
                        break
                    pix = page.get_pixmap(clip=g, dpi=DPI, alpha=False)
                    im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
                    s = max(im.size)
                    c = Image.new('RGB', (s, s), 'white')
                    c.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
                    ims.append(np.asarray(c.resize((224, 224), Image.BICUBIC), dtype=np.uint8))
    except Exception as e:   # damaged or encrypted PDFs are recorded, not fatal
        err = f'{type(e).__name__}: {e}'[:200]
    finally:
        signal.alarm(0)
    return k, n_pages, caps, ims, err, time.time() - t0


class Dino:
    def __init__(self):
        import torch
        from transformers import AutoModel
        self.t = torch
        self.m = AutoModel.from_pretrained('facebook/dinov2-base', torch_dtype=torch.float16).cuda().eval()
        self.mean = torch.tensor([0.485, 0.456, 0.406], device='cuda').view(1, 3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225], device='cuda').view(1, 3, 1, 1)

    def __call__(self, arr):
        t = self.t
        x = t.from_numpy(np.stack(arr)).cuda().permute(0, 3, 1, 2).float() / 255
        x = ((x - self.mean) / self.std).half()
        with t.no_grad():
            h = self.m(pixel_values=x).last_hidden_state.float()
        v = t.cat([t.nn.functional.normalize(h[:, 0], dim=1), t.nn.functional.normalize(h[:, 1:].mean(1), dim=1)], 1)
        return v.cpu().numpy()


class Specter:
    def __init__(self):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.t = torch
        self.tok = AutoTokenizer.from_pretrained('allenai/specter2_base')
        self.m = AutoModel.from_pretrained('allenai/specter2_base', torch_dtype=torch.float16).cuda().eval()

    def __call__(self, text, cap=8):
        ids = self.tok(text, add_special_tokens=False)['input_ids']
        w = [ids[i:i + 510] for i in range(0, len(ids), 510)] or [[]]
        if len(w) > 1 and len(w[-1]) < 64:
            w.pop()
        w = w[:cap]
        seqs = [[self.tok.cls_token_id] + x + [self.tok.sep_token_id] for x in w]
        L = max(map(len, seqs))
        x = self.t.tensor([s + [self.tok.pad_token_id] * (L - len(s)) for s in seqs]).cuda()
        a = (x != self.tok.pad_token_id).long()
        with self.t.no_grad():
            h = self.m(input_ids=x, attention_mask=a).last_hidden_state[:, 0].float()
        return h.mean(0).cpu().numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', default='pool')
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--of', type=int, default=1)
    ap.add_argument('--budget', type=int, default=3000)
    ap.add_argument('--procs', type=int, default=8)
    ap.add_argument('--no-images', action='store_true')
    a = ap.parse_args()
    s = pd.read_parquet(OUT / 'sample.parquet')
    if a.name == 'pilot':
        s = s[s['pilot'] == 1]
    s = s[[int(hashlib.sha1(k.encode()).hexdigest()[:8], 16) % a.of == a.shard for k in s['k']]]
    dst = OUT / 'shards' / f'{a.name}-{a.shard}of{a.of}.sqlite'
    dst.parent.mkdir(parents=True, exist_ok=True)
    loc = Path('/tmp') / f'figid-{a.name}-{a.shard}-{time.time_ns()}.sqlite'
    if dst.exists():
        shutil.copyfile(dst, loc)
    db = sqlite3.connect(loc)
    db.execute('create table if not exists papers(k text primary key, n_pages int, n_caps int, n_figs int, err text, seconds real, captions text, cap_emb blob, img_emb blob)')
    done = {r[0] for r in db.execute('select k from papers')}
    todo = [(r.k, r.pdf, not a.no_images) for r in s.itertuples() if r.k not in done]
    print(f'shard {a.shard}/{a.of}: {len(s)} papers, {len(done)} done, {len(todo)} todo', flush=True)
    dino, spec = (Dino() if not a.no_images else None), Specter()
    t0, n = time.time(), 0

    def save():
        db.commit()
        tmp = dst.with_suffix('.tmp')
        shutil.copyfile(loc, tmp)
        tmp.replace(dst)

    with ProcessPoolExecutor(a.procs) as ex:
        for c0 in range(0, len(todo), 8 * a.procs):
            if time.time() - t0 > a.budget:
                break
            for k, n_pages, caps, ims, err, sec in ex.map(one_paper, todo[c0:c0 + 8 * a.procs]):
                ce = spec(' '.join(caps)).astype(np.float16) if caps else None
                ie = None
                if ims and dino is not None:
                    v = np.concatenate([dino(ims[i:i + 64]) for i in range(0, len(ims), 64)])
                    ie = v.mean(0).astype(np.float16)
                db.execute('insert or replace into papers values (?,?,?,?,?,?,?,?,?)',
                           (k, n_pages, len(caps), len(ims), err, round(sec, 2), '\n'.join(caps),
                            None if ce is None else ce.tobytes(), None if ie is None else ie.tobytes()))
                n += 1
            if (c0 // (8 * a.procs)) % 5 == 4:
                save()
                print(f'{len(done) + n}/{len(s)} papers, {time.time() - t0:.0f} s', flush=True)
    save()
    left = len(todo) - n
    print(f'shard {a.shard}: wrote {n}, left {left}', flush=True)
    loc.unlink()
    sys.exit(75 if left else 0)


if __name__ == '__main__':
    main()
