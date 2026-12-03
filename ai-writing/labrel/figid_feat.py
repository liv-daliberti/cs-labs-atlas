"""I2b per-figure extraction: for each paper of OUT/sample.parquet (one hash shard per task, resumable), every figure region figid_extract.py used (same
page_figures regions, first MAX_FIGS per paper, so the paper means reproduce I2) with
  * DINOv2-base embedding of the raw crop (CLS + mean patch, 1536 f16) and of the crop with caption and paragraph text blocks painted white (only stored
    when something was masked, else NULL = same as raw),
  * interpretable features (json): geometry (pt, aspect, page share), origin (embedded raster share, vector drawing count), text inside the crop (words,
    caption blocks, paragraph blocks, masked area share), colour (white / grey / chromatic pixel shares, 12-bin hue histogram of chromatic pixels, share of
    chromatic pixels within 40 RGB units of matplotlib tab10 / seaborn deep / seaborn muted, number of tab10 hues present, colour entropy).
Nothing but the shard container is written (no image). -> OUT/feat/<name>-<i>of<n>.sqlite
  figs(k, idx, page, x0, y0, x1, y1, feat text(json), emb_raw blob f16[1536], emb_mask blob f16[1536] or NULL)   papers(k, n_pages, n_figs, err, seconds)
usage: figid_feat.py --shard i --of n [--budget 2900] [--procs 7] [--limit N --keys FILE]"""
import argparse
import colorsys  # noqa: F401
import hashlib
import io
import json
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
PARA_WORDS = 25
TAB10 = np.array([(31, 119, 180), (255, 127, 14), (44, 160, 44), (214, 39, 40), (148, 103, 189), (140, 86, 75), (227, 119, 194), (127, 127, 127),
                  (188, 189, 34), (23, 190, 207)], float)
DEEP = np.array([(76, 114, 176), (221, 132, 82), (85, 168, 104), (196, 78, 82), (129, 114, 179), (147, 120, 96), (218, 139, 195), (140, 140, 140),
                 (204, 185, 116), (100, 181, 205)], float)
MUTED = np.array([(72, 120, 208), (238, 133, 74), (106, 204, 100), (214, 95, 95), (149, 108, 180), (140, 97, 75), (220, 126, 192), (121, 121, 121),
                  (214, 198, 120), (112, 196, 217)], float)


def colour_features(rgb):
    """rgb uint8 HxWx3 -> dict of colour shares (the figure's own pixels at DPI)."""
    a = rgb.reshape(-1, 3).astype(np.int16)
    if len(a) > 120000:
        a = a[np.random.default_rng(0).choice(len(a), 120000, replace=False)]
    mx, mn = a.max(1), a.min(1)
    white = mn >= 235
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    grey = ~white & (sat < 0.15)
    chrom = ~white & ~grey & (mx >= 50)
    n = len(a)
    out = dict(white=float(white.mean()), grey=float(grey.mean()), chrom=float(chrom.mean()))
    nonwhite = max(int((~white).sum()), 1)
    out['chrom_of_nonwhite'] = float(chrom.sum() / nonwhite)
    if chrom.sum() >= 30:
        c = a[chrom].astype(float)
        r, g, b = c[:, 0] / 255, c[:, 1] / 255, c[:, 2] / 255
        mxc, mnc = c.max(1) / 255, c.min(1) / 255
        d = np.maximum(mxc - mnc, 1e-9)
        h = np.where(mxc == r, ((g - b) / d) % 6, np.where(mxc == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
        out['hue'] = np.round(np.bincount((h * 12).astype(int) % 12, minlength=12) / len(h), 4).tolist()
        for name, pal in (('tab10', TAB10), ('deep', DEEP), ('muted', MUTED)):
            dist = np.sqrt(((c[:, None, :] - pal[None]) ** 2).sum(2))
            near = dist.min(1) < 40
            out[name + '_share'] = float(near.mean())
            used = np.bincount(dist.argmin(1)[near], minlength=10)
            out[name + '_n'] = int((used >= max(0.03 * len(c), 20)).sum())
        out['mean_sat'] = float(sat[chrom].mean())
    else:
        out.update(hue=None, tab10_share=None, deep_share=None, muted_share=None, tab10_n=0, deep_n=0, muted_n=0, mean_sat=None)
    q = (a[~white] >> 5)
    if len(q):
        code = q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]
        p = np.bincount(code, minlength=512) / len(code)
        p = p[p > 0]
        out['colour_entropy'] = float(-(p * np.log2(p)).sum())
    else:
        out['colour_entropy'] = 0.0
    return out


def text_stats(page, g, imgs, draws):
    """words / caption blocks / paragraph blocks inside the crop rectangle g, raster share and vector count; returns (feat dict, rects to mask)."""
    import pymupdf
    mask, ncap, npara, nwords = [], 0, 0, 0
    for b in page.get_text('blocks', clip=g):
        if b[6] != 0:
            continue
        t = ' '.join((b[4] or '').split())
        w = len(t.split())
        nwords += w
        r = pymupdf.Rect(b[:4])
        if CAP_RX.match(t):
            ncap += 1
            mask.append(r)
        elif w >= PARA_WORDS:
            npara += 1
            mask.append(r)
    area = max(g.width * g.height, 1.0)
    ras = sum((g & i).get_area() for i in imgs if g.intersects(i))
    nvec = sum(1 for r in draws if g.contains(r))
    masked = min(sum((m & g).get_area() for m in mask) / area, 1.0)
    return dict(words=nwords, caps=ncap, paras=npara, masked=round(masked, 4), raster=round(min(ras / area, 1.0), 4), vec=nvec), mask


def one_paper(args):
    import pymupdf
    from PIL import Image, ImageDraw

    import extract as FX
    k, pdf = args
    t0 = time.time()
    figs, n_pages, err = [], 0, None
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError(f'over {PAPER_SECONDS} s')))
    signal.alarm(PAPER_SECONDS)
    try:
        doc = pymupdf.open(pdf)
        n_pages = doc.page_count
        for pno in range(min(n_pages, MAX_PAGES)):
            if len(figs) >= MAX_FIGS:
                break
            page = doc[pno]
            imgs = [pymupdf.Rect(b['bbox']) for b in page.get_text('dict')['blocks'] if b.get('type') == 1]
            draws = [pymupdf.Rect(d['rect']) for d in page.get_drawings()]
            for gi, (g, _) in enumerate(FX.page_figures(page)):
                if len(figs) >= MAX_FIGS:
                    break
                pix = page.get_pixmap(clip=g, dpi=DPI, alpha=False)
                im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
                tf, mask = text_stats(page, g, imgs, draws)
                tf.update(w=round(g.width, 1), h=round(g.height, 1), aspect=round(g.width / max(g.height, 1), 3),
                          page_share=round(g.width * g.height / max(page.rect.width * page.rect.height, 1), 4), pno=pno)
                tf.update(colour_features(np.asarray(im)))

                def sq(img):
                    s = max(img.size)
                    c = Image.new('RGB', (s, s), 'white')
                    c.paste(img, ((s - img.width) // 2, (s - img.height) // 2))
                    return np.asarray(c.resize((224, 224), Image.BICUBIC), dtype=np.uint8)
                raw = sq(im)
                msk = None
                if mask:
                    im2 = im.copy()
                    dr = ImageDraw.Draw(im2)
                    sc = DPI / 72.0
                    for m in mask:
                        dr.rectangle([(m.x0 - g.x0) * sc - 1, (m.y0 - g.y0) * sc - 1, (m.x1 - g.x0) * sc + 1, (m.y1 - g.y0) * sc + 1], fill=(255, 255, 255))
                    msk = sq(im2)
                figs.append((len(figs), pno, g.x0, g.y0, g.x1, g.y1, json.dumps(tf), raw, msk))
    except Exception as e:
        err = f'{type(e).__name__}: {e}'[:200]
    finally:
        signal.alarm(0)
    return k, n_pages, figs, err, time.time() - t0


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
        out = []
        for i in range(0, len(arr), 64):
            x = t.from_numpy(np.stack(arr[i:i + 64])).cuda().permute(0, 3, 1, 2).float() / 255
            x = ((x - self.mean) / self.std).half()
            with t.no_grad():
                h = self.m(pixel_values=x).last_hidden_state.float()
            out.append(t.cat([t.nn.functional.normalize(h[:, 0], dim=1), t.nn.functional.normalize(h[:, 1:].mean(1), dim=1)], 1).cpu().numpy())
        return np.concatenate(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', default='feat')
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--of', type=int, default=1)
    ap.add_argument('--budget', type=int, default=2900)
    ap.add_argument('--procs', type=int, default=7)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--keys', default='')
    ap.add_argument('--dst-dir', default=str(OUT / 'feat'))
    ap.add_argument('--no-gpu', action='store_true')
    a = ap.parse_args()
    s = pd.read_parquet(OUT / 'sample.parquet')
    if a.keys:
        s = s[s['k'].isin(set(Path(a.keys).read_text().split()))]
    s = s[[int(hashlib.sha1(k.encode()).hexdigest()[:8], 16) % a.of == a.shard for k in s['k']]]
    if a.limit:
        s = s.iloc[:a.limit]
    dst = Path(a.dst_dir) / f'{a.name}-{a.shard}of{a.of}.sqlite'
    dst.parent.mkdir(parents=True, exist_ok=True)
    loc = Path('/tmp') / f'figfeat-{a.shard}-{time.time_ns()}.sqlite'
    if dst.exists():
        shutil.copyfile(dst, loc)
    db = sqlite3.connect(loc)
    db.execute('create table if not exists papers(k text primary key, n_pages int, n_figs int, err text, seconds real)')
    db.execute('create table if not exists figs(k text, idx int, page int, x0 real, y0 real, x1 real, y1 real, feat text, emb_raw blob, emb_mask blob, primary key(k, idx))')
    done = {r[0] for r in db.execute('select k from papers')}
    todo = [(r.k, r.pdf) for r in s.itertuples() if r.k not in done]
    print(f'shard {a.shard}/{a.of}: {len(s)} papers, {len(done)} done, {len(todo)} todo', flush=True)
    dino = None if a.no_gpu else Dino()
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
            for k, n_pages, figs, err, sec in ex.map(one_paper, todo[c0:c0 + 8 * a.procs]):
                if figs:
                    raw = dino([f[7] for f in figs]) if dino is not None else None
                    mi = [i for i, f in enumerate(figs) if f[8] is not None]
                    mk = dino([figs[i][8] for i in mi]) if (mi and dino is not None) else np.zeros((0, 1536), np.float32)
                    mmap = dict(zip(mi, mk))
                    for i, f in enumerate(figs):
                        db.execute('insert or replace into figs values (?,?,?,?,?,?,?,?,?,?)',
                                   (k, f[0], f[1], f[2], f[3], f[4], f[5], f[6], None if raw is None else raw[i].astype(np.float16).tobytes(),
                                    mmap[i].astype(np.float16).tobytes() if i in mmap else None))
                db.execute('insert or replace into papers values (?,?,?,?,?)', (k, n_pages, len(figs), err, round(sec, 2)))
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
