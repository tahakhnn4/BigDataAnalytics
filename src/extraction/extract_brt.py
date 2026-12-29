"""Extract hourly / station / feeder-stop ridership from the official TransPeshawar PDFs.

Values are matched to date columns by x-position, not by token order, so a blank
cell stays missing instead of shifting its neighbours. Printed column totals are kept
separately and used only for reconciliation.
"""
import html, re, subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pandas as pd, pdfplumber

ROOT = Path(__file__).resolve().parents[2]
DAYROW = re.compile(r"^(Day|Station|Stations|Hours|DAY|Average)\b|^\d+$", re.I)
YEARS = (2021, 2022, 2023)               # 2024 is excluded by design
DATE = re.compile(r"^\d{1,2}-[A-Za-z]{3}-\d{2,4}$")
NUM = re.compile(r"^-?\d[\d,]*(\.\d+)?$|^-$")
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
ROUTE = re.compile(r"\b(X?[DE]R)\s*[-–]\s*0?(\d+[AB]?)", re.I)

def page_words(year, pno):
    """Poppler word boxes: unlike pdfplumber these survive the letter-spaced small text."""
    pdf = ROOT / f"data/raw/brt_reports/zu_peshawar_ridership_{year}.pdf"
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(pno), "-l", str(pno), str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    return [dict(x0=float(a), top=float(b), x1=float(c), bottom=float(d), text=html.unescape(t))
            for a, b, c, d, t in WORD.findall(out)]

def lines_of(words):
    words = sorted(words, key=lambda w: (w["top"] + w["bottom"]) / 2)
    out, cur, y = [], [], None
    for w in words:
        c = (w["top"] + w["bottom"]) / 2
        if y is None or abs(c - y) <= 2.6: cur.append(w)
        else: out.append(cur); cur = [w]
        y = c if len(cur) == 1 else y
    if cur: out.append(cur)
    return [sorted(l, key=lambda w: w["x0"]) for l in out]

def parse_page(args):
    year, pno = args
    rows, junk, orphans, title = [], [], [], ""
    lines = lines_of(page_words(year, pno))
    cols, table = None, 0
    for l in lines:
        text = " ".join(w["text"] for w in l)
        if "RIDERSHIP DATA" in text.upper() or ROUTE.search(text) and cols is None: title += " " + text
        ds = [w for w in l if DATE.match(w["text"])]
        if len(ds) >= 1:
            cols = [((w["x0"] + w["x1"]) / 2, w["text"]) for w in ds]; table += 1
            gap = min([b[0] - a[0] for a, b in zip(cols, cols[1:])] or [40])
            left = ds[0]["x0"] - gap * .35
            continue
        if cols is None: continue
        ymid = sum((w["top"] + w["bottom"]) / 2 for w in l) / len(l)
        label_w, vals = [], []
        for w in l:
            c = (w["x0"] + w["x1"]) / 2
            j = min(range(len(cols)), key=lambda k: abs(cols[k][0] - c))
            if NUM.match(w["text"]) and abs(cols[j][0] - c) < gap * .5: vals.append((j, w["text"]))
            elif c < cols[0][0] - gap * .3: label_w.append(w["text"])
        label = " ".join(label_w).strip()
        if not vals:                                   # label sitting on its own baseline
            if label and not DAYROW.match(text): orphans.append((ymid, table, label))
            continue
        seen = {}
        for j, v in vals:
            if j in seen: junk.append((year, pno, "COLLISION " + text))
            seen[j] = v
        for j, (_, d) in enumerate(cols):
            v = seen.get(j)
            v = None if v in (None, "-") else float(v.replace(",", ""))
            rows.append([year, pno, table, title.strip(), label, d, v, seen.get(j), ymid])
    need = sorted({(r[2], r[8]) for r in rows if not r[4]})
    for y, t, lab in orphans:
        near = [n for n in need if n[0] == t and abs(n[1] - y) < 6]
        if not near: junk.append((year, pno, "EMPTY ROW " + lab)); continue
        n = min(near, key=lambda n: abs(n[1] - y))
        for r in rows:
            if (r[2], r[8]) == n: r[4] = (r[4] + " " + lab).strip()
    return [r[:8] for r in rows], junk

def main():
    jobs = []
    for y in YEARS:
        with pdfplumber.open(ROOT / f"data/raw/brt_reports/zu_peshawar_ridership_{y}.pdf") as p:
            jobs += [(y, i) for i in range(7, len(p.pages) + 1)]
    rows, junk = [], []
    with ProcessPoolExecutor() as ex:
        for r, j in ex.map(parse_page, jobs, chunksize=8): rows += r; junk += j
    df = pd.DataFrame(rows, columns=["report_year", "page", "table", "title", "label", "date_raw", "value", "raw"])
    df.to_csv(ROOT / "data/interim/brt_cells_raw.csv", index=False)
    pd.DataFrame(junk, columns=["report_year", "page", "text"]).to_csv(ROOT / "data/interim/brt_unparsed_lines.csv", index=False)
    print(len(df), "cells;", len(junk), "unparsed lines")

if __name__ == "__main__": main()
