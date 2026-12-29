"""Re-read OCR columns that fail their checksum, using several OCR settings.

A column is accepted only when one combination of candidate readings adds up to a
candidate reading of the printed Total. Columns with no such combination are reported.
"""
import itertools, re, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
from ocr_image_tables import OUT, ROOT, grid, ocr

num = lambda s: int(re.sub(r"\D", "", str(s)) or 0)
VARIANTS = [(3, 7, 4), (3, 8, 6), (4, 7, 2), (2, 13, 5), (3, 6, 3), (4, 8, 3)]   # inset px, psm, scale

def read(im, box, inset, psm, scale):
    c = im.crop((box[0] + inset, box[1] + max(1, inset - 1), box[2] - inset, box[3] - max(1, inset - 1))).convert("L")
    c = c.resize((int(c.width * scale / 4), int(c.height * scale / 4)), Image.LANCZOS) if scale != 4 else c
    return num(ocr(c, "0123456789,", psm))

def solve(cands, lo=0, hi=0):
    """cands: per row, readings ordered most common first; last row is Total. Fewest departures wins.
    lo..hi: allowed (sum of rows - printed Total). Corridor tables from 2022 on print a total
    that is a few riders below the sum of their rows, on every text page too, so exact
    equality there would force wrong digits."""
    *cells, tots = cands
    base = [c[0] for c in cells]; s = sum(base)
    alts = [(i, a - c[0]) for i, c in enumerate(cells) for a in c[1:]]
    for t in tots:
        if t < 1000: continue                # an all-blank misread "adds up" to zero
        for k in range(0, 5):
            hits = []
            for combo in itertools.combinations(alts, k):
                if len({i for i, _ in combo}) == k and lo <= s + sum(d for _, d in combo) - t <= hi: hits.append(combo)
                if len(hits) > 1: break
            if hits:
                v = base[:]
                for i, d in hits[0]: v[i] += d
                return v + [t], len(hits) == 1
            if len(alts) > 60 and k >= 2 or len(alts) > 30 and k >= 3: break
    return None, False

def main():
    o = pd.read_csv(ROOT / "data/interim/image_tables_ocr_raw.csv", dtype={"text": str}); rows, fails = [], []
    for name, g in o.groupby("image"):
        t = g.pivot(index="row", columns="col", values="text").fillna("")
        im = Image.open(OUT / name); ys, xs = grid(np.array(im.convert("L")))
        R = [(a[1] + 1, b[0]) for a, b in zip(ys, ys[1:]) if b[0] - a[1] > 8]
        C = [(a[1] + 1, b[0]) for a, b in zip(xs, xs[1:]) if b[0] - a[1] > 20]
        band = (2, 14) if name[:9] in ("2022_p045", "2022_p051", "2022_p053", "2022_p056") else (0, 0)
        labels = t[0].tolist()[2:]
        for c in range(1, min(len(C), 15)):
            votes = [Counter({num(t.loc[r, c]): 1}) for r in range(2, len(R))]
            order = lambda: [[v for v, _ in k.most_common()] for k in votes]
            sol, uniq = solve(order(), *band)
            for v in VARIANTS:
                if sol and uniq: break
                with ThreadPoolExecutor(3) as ex:
                    got = list(ex.map(lambda r: read(im, (C[c][0], R[r][0], C[c][1], R[r][1]), *v), range(2, len(R))))
                for k, x in zip(votes, got): k[x] += 1
                sol, uniq = solve(order(), *band)
            if not sol: fails.append((name, c, order())); print("UNRESOLVED", name, c, flush=True)
            for i, lab in enumerate(labels):
                rows.append(dict(image=name, col=c, header=t.loc[1, c], row=i, label=lab,
                                 value=(sol or [k[0] for k in order()])[i], reconciled=bool(sol), unique=uniq))
        print(name, "done", flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "data/interim/image_tables_resolved.csv", index=False)
    print("unresolved columns:", len(fails))
    for f in fails: print(f)

if __name__ == "__main__": main()
