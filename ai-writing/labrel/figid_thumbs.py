"""I2b thumbnails: render the figure regions named in a request file as small webp (max 320 px wide). The request lists (k, idx, name, license, source_url);
a figure is written ONLY when its licence is an explicit open licence (CC*, public domain) and the stored PDF is the licensed copy (file name = reader sha256).
Same region order as figid_feat.py (idx = running figure number, first MAX_FIGS per paper); caption and paragraph text blocks inside the crop are painted white.
usage: figid_thumbs.py REQUEST.json OUTDIR     (REQUEST: list of {k, idx, name, pdf, sha256, license})  -> OUTDIR/<name>.webp + OUTDIR/_written.json"""
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import figid_feat as FE  # noqa: E402

OPEN = {'cc-by', 'cc-by-sa', 'cc-by-nc', 'cc-by-nc-sa', 'cc-by-nd', 'cc-by-nc-nd', 'cc0', 'public-domain'}
WIDTH, DPI_T = 320, 170


def render(pdf, want):
    """{idx: PIL image} for the wanted figure numbers of one PDF."""
    import pymupdf
    from PIL import Image, ImageDraw

    import extract as FX
    out, n = {}, 0
    doc = pymupdf.open(pdf)
    for pno in range(min(doc.page_count, FE.MAX_PAGES)):
        if n >= FE.MAX_FIGS or n > max(want):
            break
        page = doc[pno]
        imgs = [pymupdf.Rect(b['bbox']) for b in page.get_text('dict')['blocks'] if b.get('type') == 1]
        draws = [pymupdf.Rect(d['rect']) for d in page.get_drawings()]
        for g, _ in FX.page_figures(page):
            if n >= FE.MAX_FIGS:
                break
            if n in want:
                pix = page.get_pixmap(clip=g, dpi=DPI_T, alpha=False)
                im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
                _, mask = FE.text_stats(page, g, imgs, draws)
                dr = ImageDraw.Draw(im)
                sc = DPI_T / 72.0
                for m in mask:
                    dr.rectangle([(m.x0 - g.x0) * sc - 1, (m.y0 - g.y0) * sc - 1, (m.x1 - g.x0) * sc + 1, (m.y1 - g.y0) * sc + 1], fill=(255, 255, 255))
                if im.width > WIDTH:
                    im = im.resize((WIDTH, max(1, round(im.height * WIDTH / im.width))), Image.LANCZOS)
                out[n] = im
            n += 1
    return out


def main():
    req = json.load(open(sys.argv[1]))
    dst = Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    by = {}
    for r in req:
        by.setdefault((r['k'], r['pdf']), []).append(r)
    done = []
    for (k, pdf), rs in by.items():
        for r in rs:
            assert r['license'] in OPEN, (k, r['license'])
            assert r['sha256'] and r['sha256'] in pdf, (k, 'pdf is not the licensed copy')
        try:
            ims = render(pdf, {r['idx'] for r in rs})
        except Exception as e:
            print('fail', k, type(e).__name__, str(e)[:80], flush=True)
            continue
        for r in rs:
            im = ims.get(r['idx'])
            if im is None:
                continue
            fn = dst / f"{r['name']}.webp"
            im.save(fn, 'WEBP', quality=78, method=6)
            done.append(dict(name=r['name'], k=k, idx=r['idx'], w=im.width, h=im.height, bytes=fn.stat().st_size))
    (dst / '_written.json').write_text(json.dumps(done, indent=1))
    print(len(done), 'thumbnails', sum(d['bytes'] for d in done), 'bytes')


if __name__ == '__main__':
    main()
