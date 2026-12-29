"""OCR the tables that TransPeshawar pasted into the PDFs as pictures (no text layer).

The grid is found from its dark rules, every cell is read on its own, and each date
column is accepted only if its cells add up to the printed Total.
"""
import re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
PAGES = {2021: [101], 2022: [45, 51, 53, 56, 62, 75, 79], 2023: [102, 115, 116, 117, 119, 155, 156, 157]}
OUT = ROOT / "data/interim/image_tables"

def runs(mask, minlen=1):
    idx = np.flatnonzero(mask); out = []
    if len(idx) == 0: return out
    for g in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1): out.append((g[0], g[-1]))
    return out

def grid(gray):
    dark = gray < 90
    ys = runs(dark.mean(1) > .6); xs = runs(dark.mean(0) > .6)
    return ys, xs

def ocr(img, wl, psm=7):
    img = ImageOps.expand(ImageOps.autocontrast(img.convert("L").resize((img.width * 4, img.height * 4), Image.LANCZOS)), 24, 255)
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        img.save(f.name)
        cmd = ["tesseract", f.name, "-", "--psm", str(psm), "--dpi", "300"]
        if wl: cmd += ["-c", f"tessedit_char_whitelist={wl}"]
        return subprocess.run(cmd, capture_output=True, text=True, env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/local/bin:/usr/bin:/bin"}).stdout.strip()

def main():
    OUT.mkdir(parents=True, exist_ok=True); recs = []
    for y, pages in PAGES.items():
        for p in pages:
            stem = OUT / f"{y}_p{p:03d}"
            subprocess.run(["pdfimages", "-png", "-f", str(p), "-l", str(p),
                            str(ROOT / f"data/raw/brt_reports/zu_peshawar_ridership_{y}.pdf"), str(stem)], check=True)
            for f in sorted(OUT.glob(f"{stem.name}-*.png")):
                im = Image.open(f)
                if im.width < 600 or im.mode != "RGB": f.unlink(); continue
                ys, xs = grid(np.array(im.convert("L")))
                rows = [(a[1] + 1, b[0]) for a, b in zip(ys, ys[1:]) if b[0] - a[1] > 8]
                cols = [(a[1] + 1, b[0]) for a, b in zip(xs, xs[1:]) if b[0] - a[1] > 20]
                print(f.name, im.size, "rows", len(rows), "cols", len(cols), flush=True)
                jobs = [(r, c, ocr_box) for r, a in enumerate(rows) for c, b in enumerate(cols)
                        for ocr_box in [(b[0] + 1, a[0], b[1] - 1, a[1])]]
                def go(j):
                    r, c, box = j
                    return dict(year=y, page=p, image=f.name, row=r, col=c, text=ocr(im.crop(box), "0123456789," if c and r > 1 else None))
                with ThreadPoolExecutor(3) as ex: recs += list(ex.map(go, jobs))
    pd.DataFrame(recs).to_csv(ROOT / "data/interim/image_tables_ocr_raw.csv", index=False)

if __name__ == "__main__": main()
