"""Compare our runs of the paper's Figure 9 with the values plotted in the paper.

    .venv/bin/python -I scripts/analyze_fig9.py

Inputs
    data/paper_fig9.csv                      paper's plotted values (scripts/extract_paper_figures.py)
    results/fig9/harness/<DS>_<kind>/run_1/  the authors' benchmark (scripts/run_fig9.sh)
    results/fig9/full_files/<DS>_<kind>.csv  our checker on the same files, empty values skipped
Outputs
    results/fig9/fig9_comparison.csv         one row per (dataset, sampling, ratio, method)
    results/fig9/summary.md
    figures/fig9_ours_vs_paper.png           the 12 panels: ours (lines) and the paper (hollow markers)
    figures/fig9_full_files.png              AP and WS: what the benchmark reads vs the whole file
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results" / "fig9"
FIG = ROOT / "figures"
METHODS = ["Gorilla", "Chimp", "Elf", "ElfPlus", "Camel", "DeXOR"]
LABEL = {"ElfPlus": "Elf+"}
COLOR = dict(zip(METHODS, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]))
MARKER = dict(zip(METHODS, ["o", "s", "D", "p", "^", "*"]))  # the paper's marker shapes
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
DATASETS = ["AP", "BT", "BW", "CT", "DPT", "WS"]
KINDS = ["continuous", "random"]
RATIOS = [20, 40, 60, 80, 100]
NO_CAMEL = {"AP", "BT", "BW"}  # high-dp: Camel crashes, the paper leaves it out
TOL = 0.011  # extraction is exact to about 0.005 bits, the benchmark prints two decimals


def lab(m):
    return LABEL.get(m, m)


def load_harness():
    rows = []
    for ds in DATASETS:
        for kind in KINDS:
            for m in METHODS:
                f = RES / "harness" / f"{ds}_{kind}" / "run_1" / f"{m}.csv"
                r = list(csv.reader(open(f)))
                for x in r[1:]:
                    rec = dict(zip(r[0], x))  # Camel's failed rows lack the decompression column
                    rows.append(dict(dataset=ds, sampling=kind, ratio_pct=int(rec["Dataset"].rstrip("%")),
                                     method=m, values_read=int(float(rec["total"])), acb_ours=float(rec["comp_bits"])))
    return pd.DataFrame(rows)


def load_full():
    rows = []
    for ds in DATASETS:
        for kind in KINDS:
            t = pd.read_csv(RES / "full_files" / f"{ds}_{kind}.csv")
            for _, r in t.iterrows():
                ok = pd.isna(r.encode_error) and pd.isna(r.decode_error) and r.n_encoded == r.n_values
                rows.append(dict(dataset=ds, sampling=kind, ratio_pct=int(r.dataset.rstrip("%")), method=r.method,
                                 values_nonempty=int(r.n_values), acb_full_file=r.acb_self if ok else float("nan")))
    return pd.DataFrame(rows)


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=7.5)
    ax.yaxis.grid(True, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)


def methods_for(ds):
    return [m for m in METHODS if not (m == "Camel" and ds in NO_CAMEL)]


def fig_compare(t):
    fig, axes = plt.subplots(2, 6, figsize=(10.5, 4.6), layout="constrained")
    for i, kind in enumerate(KINDS):
        for j, ds in enumerate(DATASETS):
            ax = axes[i, j]
            style(ax)
            for m in methods_for(ds):
                s = t[(t.dataset == ds) & (t.sampling == kind) & (t.method == m)].sort_values("ratio_pct")
                ax.plot(s.ratio_pct, s.acb_ours, color=COLOR[m], lw=1.3, marker=MARKER[m], ms=3.2, zorder=3)
                ax.plot(s.ratio_pct, s.acb_paper, ls="none", marker=MARKER[m], ms=8, mfc="none", mec=COLOR[m],
                        mew=0.9, zorder=2)
            ax.set_title(f"{ds} ({kind})", fontsize=9.5, color=INK)
            ax.set_xticks(RATIOS, [str(r) for r in RATIOS], fontsize=7)
            if i == 1:
                ax.set_xlabel("Sampling ratio (%)", fontsize=8, color=INK2)
            if j == 0:
                ax.set_ylabel("ACB (bits per value)", fontsize=8, color=INK2)
    handles = [Line2D([], [], color=COLOR[m], marker=MARKER[m], ms=5, lw=1.3, label=lab(m)) for m in METHODS]
    handles += [Line2D([], [], color=INK2, lw=1.3, marker="o", ms=3.2, label="ours (line)"),
                Line2D([], [], color=INK2, ls="none", marker="o", ms=8, mfc="none", label="paper (hollow)")]
    fig.legend(handles=handles, loc="outside lower center", ncol=8, fontsize=8.5, frameon=False)
    fig.suptitle("DeXOR Fig. 9 reproduced: the authors' benchmark (lines) over the paper's plotted values "
                 "(hollow markers)", fontsize=10.5, color=INK, x=0.01, ha="left")
    fig.savefig(FIG / "fig9_ours_vs_paper.png", dpi=200)
    plt.close(fig)


def fig_full(t):
    panels = [("AP", "continuous"), ("AP", "random"), ("WS", "continuous"), ("WS", "random")]
    fig, axes = plt.subplots(1, 4, figsize=(10.5, 3.3), layout="constrained")
    for ax, (ds, kind) in zip(axes, panels):
        style(ax)
        sub = t[(t.dataset == ds) & (t.sampling == kind)]
        for m in methods_for(ds):
            s = sub[sub.method == m].sort_values("ratio_pct")
            ax.plot(s.ratio_pct, s.acb_ours, color=COLOR[m], lw=0.9, ls="--", marker=MARKER[m], ms=6, mfc="none",
                    mew=0.8, zorder=2)
            ax.plot(s.ratio_pct, s.acb_full_file, color=COLOR[m], lw=1.6, marker=MARKER[m], ms=3.5, zorder=3)
        read = sub[sub.method == "Gorilla"].sort_values("ratio_pct")
        ax.set_xticks(RATIOS, [f"{r}%\n{n:,}" for r, n in zip(read.ratio_pct, read.values_read)], fontsize=7)
        ax.set_title(f"{ds} ({kind})", fontsize=9.5, color=INK)
        ax.set_xlabel("sampling ratio / values read", fontsize=8, color=INK2)
        ax.set_ylim(0, 66)
    axes[0].set_ylabel("ACB (bits per value)", fontsize=7.5, color=INK2)
    handles = [Line2D([], [], color=COLOR[m], marker=MARKER[m], ms=5, lw=1.4, label=lab(m)) for m in METHODS]
    handles += [Line2D([], [], color=INK2, lw=0.9, ls="--", marker="o", ms=6, mfc="none",
                       label="as read by the benchmark (= paper)"),
                Line2D([], [], color=INK2, lw=1.6, marker="o", ms=3.5, label="whole file, empty values skipped")]
    fig.legend(handles=handles, loc="outside lower center", ncol=4, fontsize=8.5, frameon=False)
    fig.suptitle("AP and WS in Fig. 9: the benchmark stops at the first empty value; whole files give flat curves",
                 fontsize=10.5, color=INK, x=0.01, ha="left")
    fig.savefig(FIG / "fig9_full_files.png", dpi=200)
    plt.close(fig)


def main():
    paper = pd.read_csv(ROOT / "data" / "paper_fig9.csv").rename(columns={"acb": "acb_paper"})
    t = paper.merge(load_harness(), on=["dataset", "sampling", "ratio_pct", "method"], how="left")
    t = t.merge(load_full(), on=["dataset", "sampling", "ratio_pct", "method"], how="left")
    t["diff"] = (t.acb_ours - t.acb_paper).round(3)
    t["match"] = t["diff"].abs() <= TOL
    t = t.sort_values(["dataset", "sampling", "method", "ratio_pct"])
    t.to_csv(RES / "fig9_comparison.csv", index=False, float_format="%.3f")

    lines = ["# Figure 9: our runs vs the paper", "",
             f"Points plotted in the paper: {len(t)}; equal to ours within {TOL} bits: {int(t.match.sum())}.", "",
             "| Method | points | equal | largest difference (bits) |", "|---|---|---|---|"]
    for m in METHODS:
        s = t[t.method == m]
        lines.append(f"| {lab(m)} | {len(s)} | {int(s.match.sum())} | {s['diff'].abs().max():.2f} |")
    lines += ["", "DeXOR points that differ:", "", "| Panel | ratio | paper | ours |", "|---|---|---|---|"]
    for _, r in t[(t.method == "DeXOR") & ~t.match].iterrows():
        lines.append(f"| {r.dataset} ({r.sampling}) | {r.ratio_pct}% | {r.acb_paper:.2f} | {r.acb_ours:.2f} |")
    lines += ["", "Values the benchmark reads (it stops at the first empty value) vs non-empty values:", "",
              "| File | " + " | ".join(f"{r}%" for r in RATIOS) + " |", "|---" * 6 + "|"]
    g = t[t.method == "Gorilla"]
    for ds in DATASETS:
        for kind in KINDS:
            s = g[(g.dataset == ds) & (g.sampling == kind)].sort_values("ratio_pct")
            lines.append(f"| {ds} {kind} | " + " | ".join(f"{a:,} of {b:,}" for a, b in
                                                         zip(s.values_read, s.values_nonempty)) + " |")
    lines += ["", "Whole files (empty values skipped): range of ACB over the five ratios", "",
              "| Panel | " + " | ".join(lab(m) for m in METHODS) + " |", "|---" * 7 + "|"]
    for ds in DATASETS:
        for kind in KINDS:
            cells = []
            for m in METHODS:
                s = t[(t.dataset == ds) & (t.sampling == kind) & (t.method == m)].acb_full_file
                cells.append("–" if s.isna().all() or (m == "Camel" and ds in NO_CAMEL)
                             else f"{s.min():.2f}–{s.max():.2f}")
            lines.append(f"| {ds} ({kind}) | " + " | ".join(cells) + " |")
    (RES / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:12]))

    fig_compare(t)
    fig_full(t)


if __name__ == "__main__":
    main()
