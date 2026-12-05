"""Take Figure 7 and the plotted values of Figures 9 and 10 out of the DeXOR paper PDF.

    pip install pymupdf
    python -I scripts/extract_paper_figures.py <DeXOR.pdf>

Both figures are vector graphics on page 11 of the PVLDB PDF (vol. 19, no. 5), so every
data point is stored as exact coordinates. For each panel this script finds the axis
ticks and their labels, fits the linear map from page coordinates to data values, and
converts the polyline of each method back into numbers. Methods are identified by line
colour (the matplotlib default colours used in the paper's legend).

Figure 7 (page 9) is copied as an image: everything drawn between the top of its legend
and its caption, so the paper's own caption is left out.

Writes figures/fig7_original_paper.png, data/paper_fig9.csv and data/paper_fig10.csv. These
files are committed, so the rest of the pipeline does not need the PDF; this script
documents where they come from.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PAGE = 10  # page 11, zero-based: Figures 9 and 10
FIG7_PAGE = 8  # page 9: Figure 7

FIG9_COLOURS = {
    (0.122, 0.467, 0.706): "Gorilla",
    (0.173, 0.627, 0.173): "Chimp",
    (0.58, 0.404, 0.741): "Elf",
    (0.839, 0.153, 0.157): "ElfPlus",
    (0.549, 0.337, 0.294): "Camel",
    (1.0, 0.498, 0.055): "DeXOR",
}
FIG10_COLOURS = {
    (0.173, 0.627, 0.173): "AS",
    (0.58, 0.404, 0.741): "PA",
    (0.545, 0.271, 0.075): "PO",
}
BLACK = (0.0, 0.0, 0.0)


def rgb(c):
    return tuple(round(v, 3) for v in c) if c else None


def points(path):
    pts = [path["items"][0][1]]
    pts += [it[2] for it in path["items"]]
    return [(p.x, p.y) for p in pts]


def is_line_path(path):
    return path.get("fill") is None and all(it[0] == "l" for it in path["items"])


def fit(pairs):
    """least-squares line value = a + b * y through (y, value) pairs"""
    n = len(pairs)
    my = sum(y for y, _ in pairs) / n
    mv = sum(v for _, v in pairs) / n
    b = sum((y - my) * (v - mv) for y, v in pairs) / sum((y - my) ** 2 for y, _ in pairs)
    return lambda y: mv + b * (y - my)


def numbers(page):
    """numeric text spans with their centre"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            for s in line["spans"]:
                t = s["text"].strip()
                if re.fullmatch(r"\d+", t):
                    x0, y0, x1, y1 = s["bbox"]
                    out.append((int(t), x0, x1, (y0 + y1) / 2))
    return out


def titles(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            t = "".join(s["text"] for s in line["spans"]).strip()
            m = re.fullmatch(r"(AP|BT|BW|CT|DPT|WS) \((continuous|random)\)", t)
            if m:
                x0, y0, x1, y1 = line["bbox"]
                out.append((m.group(1), m.group(2), (x0 + x1) / 2, y1))
    return out


def fig9(page, drawings):
    fig_bottom = page.search_for("Figure 9:")[0].y0
    blacks = [d for d in drawings if rgb(d.get("color")) == BLACK and len(d["items"]) == 1
              and d["items"][0][0] == "l" and d["rect"].y1 < fig_bottom]
    # x ticks: short vertical marks; y ticks: short horizontal marks
    xticks, yticks = [], []
    for d in blacks:
        (x0, y0), (x1, y1) = points(d)
        if abs(x0 - x1) < 0.01 and 0.5 < abs(y1 - y0) < 3:
            xticks.append((x0, min(y0, y1)))
        elif abs(y0 - y1) < 0.01 and 0.5 < abs(x1 - x0) < 3:
            yticks.append((max(x0, x1), y0))
    # panels: 5 x ticks in a row share the same baseline
    rows = defaultdict(list)
    for x, y in xticks:
        rows[round(y, 1)].append(x)
    panels = []
    for base, xs in rows.items():
        xs = sorted(set(round(x, 3) for x in xs))
        for i in range(0, len(xs), 5):
            panels.append({"base": base, "xs": xs[i:i + 5]})
    nums = numbers(page)
    tit = titles(page)
    for pnl in panels:
        left = max(x for x, _ in yticks if x < pnl["xs"][0] and pnl["xs"][0] - x < 5)
        pnl["left"] = left
        ticks = [y for x, y in yticks if abs(x - left) < 0.05 and pnl["base"] - 40 < y <= pnl["base"] + 0.1]
        pairs = []
        for y in ticks:
            lab = [v for v, lx0, lx1, ly in nums if abs(ly - y) < 3 and 0 < left - lx1 < 6]
            if len(lab) == 1:
                pairs.append((y, lab[0]))
        assert len(pairs) >= 2, pnl
        pnl["ymap"] = fit(pairs)
        cx = (pnl["xs"][0] + pnl["xs"][-1]) / 2
        cand = [t for t in tit if abs(t[2] - cx) < 25 and 0 < pnl["base"] - t[3] < 45]
        assert len(cand) == 1, (pnl, cand)
        pnl["dataset"], pnl["kind"] = cand[0][0], cand[0][1]
    rows_out, seen = [], set()
    for d in drawings:
        method = FIG9_COLOURS.get(rgb(d.get("color")))
        if not method or not is_line_path(d) or d["rect"].y1 > fig_bottom:
            continue
        pts = points(d)
        pnl = next((p for p in panels if any(abs(pts[0][0] - x) < 0.05 for x in p["xs"])
                    and p["base"] - 40 < pts[0][1] < p["base"] + 5), None)
        if pnl is None:
            continue  # legend
        for x, y in pts:
            ratio = 20 * (1 + min(range(5), key=lambda i: abs(pnl["xs"][i] - x)))
            key = (pnl["dataset"], pnl["kind"], ratio, method)
            if key in seen:
                continue  # some lines are drawn twice
            seen.add(key)
            rows_out.append((*key, pnl["ymap"](y)))
    return sorted(rows_out)


def fig10(page, drawings):
    cap = page.search_for("Figure 10:")[0]
    region = lambda r: r.y1 <= cap.y0 and r.y0 > cap.y0 - 120 and r.x1 < cap.x0 + 300
    grey = [d for d in drawings if rgb(d.get("color")) == (0.827, 0.827, 0.827) and region(d["rect"])]
    vert = sorted({round(points(d)[0][0], 3) for d in grey if abs(points(d)[0][0] - points(d)[1][0]) < 0.01})
    horiz = sorted({round(points(d)[0][1], 3) for d in grey if abs(points(d)[0][1] - points(d)[1][1]) < 0.01})
    nums = numbers(page)
    # label each horizontal grid line with the number printed left of it
    left = min(vert)
    pairs = []
    for y in horiz:
        lab = [v for v, lx0, lx1, ly in nums if abs(ly - y) < 3 and 0 < left - lx1 < 15]
        if len(lab) == 1:
            pairs.append((y, lab[0]))
    ymap = fit(pairs)
    assert len(vert) == 21, vert  # rho = 0..20
    out = []
    for d in drawings:
        ds = FIG10_COLOURS.get(rgb(d.get("color")))
        if not ds or not is_line_path(d) or not region(d["rect"]) or len(d["items"]) != 20:
            continue
        dashed = bool(d.get("dashes")) and d["dashes"] not in ("[] 0", "[] 0.0")
        for x, y in points(d):
            rho = min(range(21), key=lambda i: abs(vert[i] - x))
            out.append((ds, "inf" if dashed else str(rho), ymap(y)))
    pink = [d for d in drawings if rgb(d.get("color")) == (1.0, 0.6, 0.6) and region(d["rect"])]
    marked = [min(range(21), key=lambda i: abs(vert[i] - points(d)[0][0])) for d in pink]
    # the dashed lines are constant: keep one value per dataset
    res, seen = [], set()
    for ds, rho, v in out:
        if rho == "inf":
            if (ds, "inf") in seen:
                continue
            seen.add((ds, "inf"))
        res.append((ds, rho, v))
    return res, marked


def fig7_image(doc, out):
    """Figure 7 without its caption: the drawings and text between its legend and caption."""
    page = doc[FIG7_PAGE]
    cap = page.search_for("Figure 7:")[0]
    legend = next(r for r in page.search_for("DeXOR (ours)") if r.y1 < cap.y0)
    # white-filled paths are the tiles of the hatch patterns; they are clipped when drawn and
    # reach outside the figure, so they are left out of the bounds
    parts = [d["rect"] for d in page.get_drawings() if rgb(d.get("fill")) != (1.0, 1.0, 1.0)]
    parts += [pymupdf.Rect(b["bbox"]) for b in page.get_text("dict")["blocks"]]
    box = None
    for r in parts:
        if r.y0 >= legend.y0 - 12 and r.y1 <= cap.y0 and r.x0 >= cap.x0 - 60:
            box = r if box is None else box | r
    page.get_pixmap(dpi=500, clip=box + (-2, -2, 2, 2)).save(out)
    return box


def main():
    doc = pymupdf.open(sys.argv[1])
    box = fig7_image(doc, ROOT / "figures/fig7_original_paper.png")
    print(f"Figure 7: page 9, x {box.x0:.1f}-{box.x1:.1f}, y {box.y0:.1f}-{box.y1:.1f} pt (caption left out)")
    page = doc[PAGE]
    drawings = page.get_drawings()
    f9 = fig9(page, drawings)
    with open(ROOT / "data/paper_fig9.csv", "w") as f:
        f.write("dataset,sampling,ratio_pct,method,acb\n")
        for ds, kind, ratio, m, v in f9:
            f.write(f"{ds},{kind},{ratio},{m},{v:.3f}\n")
    f10, marked = fig10(page, drawings)
    with open(ROOT / "data/paper_fig10.csv", "w") as f:
        f.write("dataset,rho,acb\n")
        for ds, rho, v in sorted(f10, key=lambda r: (r[0], 99 if r[1] == "inf" else int(r[1]))):
            f.write(f"{ds},{rho},{v:.3f}\n")
    print(f"Figure 9: {len(f9)} points; Figure 10: {len(f10)} points; vertical marker at rho = {marked}")


if __name__ == "__main__":
    main()
