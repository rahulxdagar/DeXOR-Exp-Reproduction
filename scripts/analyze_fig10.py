"""Compare our runs of the paper's Figure 10 (DeXOR's ACB vs rho) with the paper.

    .venv/bin/python -I scripts/analyze_fig10.py

Inputs
    data/paper_fig10.csv               paper's plotted values (scripts/extract_paper_figures.py)
    data/paper_table2.csv              the paper's Table 2 (run with the default rho = 8)
    results/fig10/rho_<r>/DeXOR.csv    the authors' benchmark with -config "DeXOR{rho:<r>}"
Outputs
    results/fig10/fig10_comparison.csv
    results/fig10/summary.md
    figures/fig10_ours_vs_paper.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results" / "fig10"
NAMES = {"Air-sensor": "AS", "POI-lat": "PA", "POI-lon": "PO"}
RHOS = [str(r) for r in range(21)] + ["inf"]
OURS, PAPER, INK, INK2, GRID = "#008a17", "#666666", "#191919", "#666666", "#e6e6e6"


def main():
    rows = []
    for rho in RHOS:
        t = pd.read_csv(RES / f"rho_{rho}" / "DeXOR.csv")
        for _, r in t.iterrows():
            rows.append(dict(dataset=NAMES[r.Dataset], rho=rho, acb_ours=r.comp_bits))
    paper = pd.read_csv(ROOT / "data" / "paper_fig10.csv", dtype={"rho": str}).rename(columns={"acb": "acb_paper"})
    t = paper.merge(pd.DataFrame(rows), on=["dataset", "rho"], how="outer")
    t["diff"] = (t.acb_ours - t.acb_paper).round(3)
    t["order"] = t.rho.map(RHOS.index)
    t = t.sort_values(["dataset", "order"]).drop(columns="order")
    t.to_csv(RES / "fig10_comparison.csv", index=False, float_format="%.3f")

    tab2 = pd.read_csv(ROOT / "data" / "paper_table2.csv")
    tab2 = tab2[(tab2.metric == "acb") & (tab2.method == "DeXOR")].iloc[0]
    lines = ["# Figure 10: DeXOR's ACB vs rho, our runs vs the paper", "",
             "| Dataset | Table 2 (rho = 8) | Fig. 10 at rho = 8 | ours at rho = 8 | mean ours - paper, rho 0..20 "
             "| best rho: paper | best rho: ours | rho -> inf: paper / ours |", "|---|---|---|---|---|---|---|---|"]
    for ds in ["AS", "PA", "PO"]:
        s = t[(t.dataset == ds) & (t.rho != "inf")]
        inf = t[(t.dataset == ds) & (t.rho == "inf")].iloc[0]
        at8 = s[s.rho == "8"].iloc[0]
        best_p = s.loc[s.acb_paper.idxmin(), "rho"]
        best_o = ", ".join(s[s.acb_ours == s.acb_ours.min()].rho)
        lines.append(f"| {ds} | {float(tab2[ds]):.2f} | {at8.acb_paper:.2f} | {at8.acb_ours:.2f} | "
                     f"{s['diff'].mean():+.2f} | {best_p} | {best_o} | {inf.acb_paper:.2f} / {inf.acb_ours:.2f} |")
    (RES / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.0), layout="constrained")
    x = list(range(21))
    for ax, ds in zip(axes, ["AS", "PA", "PO"]):
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=7.5)
        ax.yaxis.grid(True, color=GRID, linewidth=0.7)
        ax.set_axisbelow(True)
        s = t[(t.dataset == ds) & (t.rho != "inf")]
        inf = t[(t.dataset == ds) & (t.rho == "inf")].iloc[0]
        ax.axhline(inf.acb_ours, color=OURS, ls="--", lw=1)
        ax.axhline(inf.acb_paper, color=PAPER, ls=":", lw=1.2)
        ax.plot(x, s.acb_ours, color=OURS, lw=1.6, marker="o", ms=3, zorder=3)
        ax.plot(x, s.acb_paper, ls="none", marker="o", ms=7, mfc="none", mec=PAPER, mew=0.9, zorder=2)
        ax.plot([8], [float(tab2[ds])], ls="none", marker="X", ms=9, color=INK, zorder=4)
        ax.set_xticks(range(0, 21, 2))
        ax.set_title(ds, fontsize=9.5, color=INK)
        ax.set_xlabel("rho", fontsize=8, color=INK2)
    axes[0].set_ylabel("ACB of DeXOR (bits per value)", fontsize=8, color=INK2)
    handles = [Line2D([], [], color=OURS, lw=1.6, marker="o", ms=3, label="ours (authors' code)"),
               Line2D([], [], color=PAPER, ls="none", marker="o", ms=7, mfc="none", label="paper's Figure 10"),
               Line2D([], [], color=OURS, ls="--", lw=1, label="ours, rho -> inf"),
               Line2D([], [], color=PAPER, ls=":", lw=1.2, label="paper, rho -> inf"),
               Line2D([], [], color=INK, ls="none", marker="X", ms=8, label="paper's Table 2 (rho = 8)")]
    fig.legend(handles=handles, loc="outside lower center", ncol=5, fontsize=8.5, frameon=False)
    fig.suptitle("DeXOR Fig. 10 reproduced: ACB against rho on AS, PA and PO (each panel has its own scale)",
                 fontsize=10.5, color=INK, x=0.01, ha="left")
    fig.savefig(ROOT / "figures" / "fig10_ours_vs_paper.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
