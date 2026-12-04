"""Rebuild DeXOR's Table 2 / Figure 7 from our runs and compare with the paper.

Usage:
    python scripts/analyze_fig7.py <env_dir> [<env_dir> ...]

Each <env_dir> (e.g. results/fig7/docker-java8-1cpu) holds run_XX/<Method>.csv files
written by the authors' harness. For each env this writes into <env_dir>/analysis/:

    long.csv            every (run, method, dataset) measurement, speeds in MB/s
    table2_ours.csv     our Table 2 (median over runs), same layout as data/paper_table2.csv
    acb_compare.csv     our ACB vs the paper's, cell by cell
    speed_compare.csv   our median speeds vs the paper's, cell by cell
    claims.csv          the paper's claims about Table 2 / Fig. 7, checked on our data
    variability.csv     run-to-run spread of the speed measurements
    summary.md          a readable digest of all of the above

and figures into figures/:
    fig7_paper.png                   Fig. 7 redrawn from the paper's Table 2
    fig7_ours_<env>.png              Fig. 7 drawn from our measurements
    fig7_compare_<env>.png           paper vs ours, paired boxes per method

Units: the harness writes speed as (values * 8 bytes) / milliseconds, i.e. bytes/ms.
The paper's Table 2 reports that number divided by 1000 (MB/s, 1 MB = 10^6 bytes);
we do the same.
"""
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"

METHODS = ["Gorilla", "Chimp", "Elf", "ElfPlus", "Camel", "DeXOR"]
LABEL = {"ElfPlus": "Elf+"}
# validated categorical palette (fixed order, see report appendix)
COLOR = dict(zip(METHODS, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]))
METRICS = [
    ("acb", "ACB (bits per value)", "lower is better"),
    ("comp_speed", "Compression speed (MB/s)", "higher is better"),
    ("decomp_speed", "Decompression speed (MB/s)", "higher is better"),
]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

DATASETS = pd.read_csv(ROOT / "data" / "datasets.csv")
ABBR = dict(zip(DATASETS.file, DATASETS.abbr))
ORDER = DATASETS.abbr.tolist()
LOW = DATASETS[DATASETS.camel_ok == 1].abbr.tolist()  # the 13 datasets of the paper's low-dp row


def lab(m):
    return LABEL.get(m, m)


def geomean(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return float(np.exp(np.log(x).mean())) if len(x) else np.nan


# ---------------------------------------------------------------- loading
def load_paper():
    t = pd.read_csv(ROOT / "data" / "paper_table2.csv")
    long = t.melt(id_vars=["metric", "method"], value_vars=ORDER, var_name="abbr", value_name="value")
    return long.pivot_table(index=["method", "abbr"], columns="metric", values="value").reset_index()


def load_runs(env_dir: Path) -> pd.DataFrame:
    rows = []
    for run_dir in sorted(p for p in env_dir.glob("run_*") if p.is_dir()):
        run = int(run_dir.name.split("_")[1])
        for m in METHODS:
            f = run_dir / f"{m}.csv"
            if not f.exists():
                continue
            df = pd.read_csv(f)
            for _, r in df.iterrows():
                ok = "decomp_speed" in df.columns and not pd.isna(r.get("decomp_speed"))
                rows.append(dict(
                    run=run, method=m, dataset=r.Dataset, abbr=ABBR[r.Dataset], n_values=int(r.total), ok=ok,
                    # a cell only counts if decompression succeeded, like the "/" cells of the paper
                    acb=r.comp_bits if ok else np.nan,
                    comp_speed=r.comp_speed / 1000 if ok else np.nan,
                    decomp_speed=r.decomp_speed / 1000 if ok else np.nan,
                ))
    return pd.DataFrame(rows)


def load_bench(env_dir: Path, paper: pd.DataFrame) -> pd.DataFrame:
    """Output of our clean benchmark (Bench.java): one row per timed repetition.

    Bench does not measure size; ACB is taken from our verifier run on the same code and the
    same (prefix) data, results/verify/verify_prefix.csv (encoder-reported bits per value).
    Camel's cells on the 9 datasets where it is not lossless are dropped, as in the paper.
    """
    ver = pd.read_csv(ROOT / "results" / "verify" / "verify_prefix.csv")
    acb = ver.assign(abbr=ver.dataset.map(ABBR)).set_index(["method", "abbr"]).acb_self.round(2)
    frames = []
    for m in METHODS:
        f = env_dir / f"{m}.csv"
        if not f.exists():
            continue
        df = pd.read_csv(f)
        df = df[df.status == "ok"]
        df = df.assign(abbr=df.dataset.map(ABBR))
        if m == "Camel":
            df = df[df.abbr.isin(LOW)]
        frames.append(pd.DataFrame(dict(
            run=df.rep, method=m, dataset=df.dataset, abbr=df.abbr, n_values=df.n_values, ok=True,
            acb=[acb.get((m, a), np.nan) for a in df.abbr],
            comp_speed=df.comp_MBps, decomp_speed=df.decomp_MBps)))
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------- tables
def wide_table(cells: pd.DataFrame) -> pd.DataFrame:
    out = []
    for metric, _, _ in METRICS:
        for m in METHODS:
            s = cells[cells.method == m].set_index("abbr")[metric].reindex(ORDER)
            row = {"metric": metric, "method": m, **s.round(2).to_dict()}
            row["GEOMEAN_FULL"] = round(geomean(s.values), 2) if s.notna().all() else np.nan
            row["GEOMEAN_LOWDP"] = round(geomean(s[LOW].values), 2)
            out.append(row)
    return pd.DataFrame(out)


def check_claims(cells: pd.DataFrame, tag: str) -> list:
    """The paper's quantitative statements about Table 2 / Fig. 7 (Section 6.2 and abstract)."""
    p = cells.pivot(index="abbr", columns="method", values=["acb", "comp_speed", "decomp_speed"])
    g = {(met, m, grp): geomean(p[met][m][LOW if grp == "low" else ORDER])
         for met, _, _ in METRICS for m in METHODS for grp in ("full", "low")}
    acb, dec = p["acb"], p["decomp_speed"]
    res = []

    def add(cid, claim, value, holds):
        res.append(dict(source=tag, id=cid, claim=claim, value=value, holds=bool(holds)))

    best_base_full = min((g[("acb", m, "full")], m) for m in METHODS if m not in ("DeXOR", "Camel"))
    add("A1", "DeXOR has the lowest ACB geomean over all 22 datasets",
        f"DeXOR {g[('acb','DeXOR','full')]:.2f} vs best baseline {lab(best_base_full[1])} {best_base_full[0]:.2f}",
        g[("acb", "DeXOR", "full")] < best_base_full[0])
    best_base_low = min((g[("acb", m, "low")], m) for m in METHODS if m != "DeXOR")
    add("A2", "DeXOR has the lowest ACB geomean on the low-dp datasets (~15% below the best rival, Camel)",
        f"DeXOR {g[('acb','DeXOR','low')]:.2f} vs {lab(best_base_low[1])} {best_base_low[0]:.2f} "
        f"({100*(1-g[('acb','DeXOR','low')]/best_base_low[0]):.1f}% lower)",
        g[("acb", "DeXOR", "low")] < best_base_low[0])
    losses = [a for a in ORDER if acb.loc[a].drop("DeXOR").min() < acb.loc[a, "DeXOR"]]
    add("A3", "DeXOR has the best ACB on every dataset except DPT, SUK, EVC (Camel, by <= 2 bits)",
        "DeXOR not best on: " + (", ".join(f"{a} (best {lab(acb.loc[a].drop('DeXOR').idxmin())}, "
                                           f"+{acb.loc[a,'DeXOR']-acb.loc[a].drop('DeXOR').min():.2f} bits)"
                                           for a in losses) or "none"),
        set(losses) == {"DPT", "SUK", "EVC"})
    fastest_c = max((g[("comp_speed", m, "full")], m) for m in METHODS if m not in ("DeXOR", "Camel"))
    add("S1", "Compression speed: DeXOR within 5% of the fastest baseline (full geomean)",
        f"DeXOR {g[('comp_speed','DeXOR','full')]:.2f} vs {lab(fastest_c[1])} {fastest_c[0]:.2f} MB/s "
        f"({100*(g[('comp_speed','DeXOR','full')]/fastest_c[0]-1):+.1f}%)",
        g[("comp_speed", "DeXOR", "full")] >= 0.95 * fastest_c[0])
    add("S2", "Compression speed, low-dp: DeXOR outruns Elf+ by ~21% and Camel by ~4.7x",
        f"vs Elf+ {100*(g[('comp_speed','DeXOR','low')]/g[('comp_speed','ElfPlus','low')]-1):+.1f}%, "
        f"vs Camel x{g[('comp_speed','DeXOR','low')]/g[('comp_speed','Camel','low')]:.2f}",
        g[("comp_speed", "DeXOR", "low")] > g[("comp_speed", "ElfPlus", "low")]
        and g[("comp_speed", "DeXOR", "low")] > g[("comp_speed", "Camel", "low")])
    fastest_d = max((g[("decomp_speed", m, "full")], m) for m in METHODS if m not in ("DeXOR", "Camel"))
    add("S3", "Decompression speed: DeXOR fastest, ~20% above the best rival (full geomean)",
        f"DeXOR {g[('decomp_speed','DeXOR','full')]:.2f} vs {lab(fastest_d[1])} {fastest_d[0]:.2f} MB/s "
        f"({100*(g[('decomp_speed','DeXOR','full')]/fastest_d[0]-1):+.1f}%)",
        g[("decomp_speed", "DeXOR", "full")] > fastest_d[0])
    add("S4", "Decompression speed, low-dp: DeXOR beats Camel by ~31% and Gorilla by ~41%",
        f"vs Camel {100*(g[('decomp_speed','DeXOR','low')]/g[('decomp_speed','Camel','low')]-1):+.1f}%, "
        f"vs Gorilla {100*(g[('decomp_speed','DeXOR','low')]/g[('decomp_speed','Gorilla','low')]-1):+.1f}%",
        g[("decomp_speed", "DeXOR", "low")] > max(g[("decomp_speed", m, "low")] for m in METHODS if m != "DeXOR"))
    wins = int(sum(dec.loc[a].idxmax() == "DeXOR" for a in ORDER))
    add("S5", "Decompression speed: DeXOR is fastest on 13 of 22 datasets", f"{wins}/22", wins >= 13)
    return res


# ---------------------------------------------------------------- figures
def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def draw_boxes(ax, groups, positions, colors, hatches=None, width=0.6):
    bp = ax.boxplot(groups, positions=positions, widths=width, whis=1.5, patch_artist=True,
                    showfliers=False, medianprops=dict(color=INK, linewidth=1.6),
                    whiskerprops=dict(color=INK2), capprops=dict(color=INK2))
    for i, patch in enumerate(bp["boxes"]):
        patch.set_facecolor(colors[i])
        patch.set_edgecolor("white" if not hatches or not hatches[i] else colors[i])
        patch.set_linewidth(1.5)
        if hatches and hatches[i]:
            patch.set_facecolor("white")
            patch.set_hatch(hatches[i])
    rng = np.random.default_rng(0)
    for x, vals, c in zip(positions, groups, colors):
        jitter = rng.uniform(-width * 0.28, width * 0.28, len(vals))
        ax.scatter(np.full(len(vals), x) + jitter, vals, s=10, color=c, edgecolor=INK, linewidth=0.4, zorder=3)


def fig7(cells: pd.DataFrame, title: str, out: Path, ylims=None):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.2), constrained_layout=True)
    for row, (grp, names, methods) in enumerate([
        ("Low-dp (13 datasets)", LOW, METHODS),
        ("Full-dp (22 datasets)", ORDER, [m for m in METHODS if m != "Camel"]),
    ]):
        for col, (metric, ylabel, note) in enumerate(METRICS):
            ax = axes[row, col]
            groups = [cells[(cells.method == m) & cells.abbr.isin(names)][metric].dropna().values for m in methods]
            draw_boxes(ax, groups, list(range(len(methods))), [COLOR[m] for m in methods])
            ax.set_xticks(range(len(methods)), [lab(m) for m in methods], fontsize=8, color=INK)
            ax.set_title(f"[{grp.split(' ')[0]}] {ylabel.split(' (')[0]}", fontsize=9, color=INK, loc="left")
            ax.set_ylabel(f"{ylabel}\n{note}", fontsize=8, color=INK2)
            if ylims:
                ax.set_ylim(*ylims[(row, col)])
            style(ax)
    fig.suptitle(title, fontsize=11, color=INK, x=0.01, ha="left")
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig7_compare(paper: pd.DataFrame, ours: pd.DataFrame, env: str, out: Path):
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.6), constrained_layout=True)
    for row, (grp, names, methods) in enumerate([
        ("Low-dp", LOW, METHODS), ("Full-dp", ORDER, [m for m in METHODS if m != "Camel"])]):
        for col, (metric, ylabel, note) in enumerate(METRICS):
            ax = axes[row, col]
            groups, pos, cols, hat = [], [], [], []
            for i, m in enumerate(methods):
                for j, (src, h) in enumerate([(paper, "////"), (ours, None)]):
                    groups.append(src[(src.method == m) & src.abbr.isin(names)][metric].dropna().values)
                    pos.append(i * 1.0 + (j - 0.5) * 0.36)
                    cols.append(COLOR[m])
                    hat.append(h)
            draw_boxes(ax, groups, pos, cols, hat, width=0.32)
            ax.set_xticks(range(len(methods)), [lab(m) for m in methods], fontsize=8, color=INK)
            ax.set_title(f"[{grp}] {ylabel.split(' (')[0]}", fontsize=9, color=INK, loc="left")
            ax.set_ylabel(f"{ylabel}\n{note}", fontsize=8, color=INK2)
            style(ax)
    handles = [Patch(facecolor="white", edgecolor=INK2, hatch="////", label="Paper (Table 2)"),
               Patch(facecolor=INK2, edgecolor="white", label=f"Ours ({NICE.get(env, env)}, median of repeated runs)")]
    fig.legend(handles=handles, loc="outside lower center", ncol=2, fontsize=8, frameon=False)
    fig.suptitle("DeXOR Fig. 7: paper vs. reproduction (left box of each pair = paper, right = ours)",
                 fontsize=11, color=INK, x=0.01, ha="left")
    fig.savefig(out, dpi=200)
    plt.close(fig)


def relative_to_gorilla(cells: pd.DataFrame) -> pd.DataFrame:
    """Speed of each method divided by Gorilla's speed on the same dataset (removes the machine factor)."""
    out = cells.copy()
    for metric in ("comp_speed", "decomp_speed"):
        ref = cells[cells.method == "Gorilla"].set_index("abbr")[metric]
        out[metric] = out[metric] / out.abbr.map(ref)
    return out


def fig7_relative(paper: pd.DataFrame, envs: dict, out: Path):
    """Geomean speed relative to Gorilla (22 datasets), one row per measurement setup."""
    methods = ["Chimp", "Elf", "ElfPlus", "DeXOR"]
    marker = {"Chimp": "s", "Elf": "^", "ElfPlus": "D", "DeXOR": "o"}
    dodge = {"Chimp": -0.21, "Elf": -0.07, "ElfPlus": 0.07, "DeXOR": 0.21}  # keep ties visible
    sources = [("Paper (Table 2)", paper)] + list(envs.items())
    rows = []
    for name, cells in sources:
        rel = relative_to_gorilla(cells)
        for m in methods:
            for metric in ("comp_speed", "decomp_speed"):
                rows.append(dict(setup=name, method=m, metric=metric,
                                 ratio=geomean(rel[rel.method == m][metric].values)))
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "speed_relative_to_gorilla.csv", index=False)
    names = [n for n, _ in sources]
    fig, axes = plt.subplots(1, 2, figsize=(11, 0.55 * len(names) + 1.6), sharey=True, constrained_layout=True)
    for ax, (metric, ylabel, _) in zip(axes, METRICS[1:]):
        for y, name in enumerate(names):
            ax.axhspan(y - 0.42, y + 0.42, color="#f5f5f5" if y % 2 == 0 else "white", zorder=0)
            for m in methods:
                r = df[(df.setup == name) & (df.method == m) & (df.metric == metric)].ratio.iloc[0]
                ax.scatter(r, y + dodge[m], s=110 if m == "DeXOR" else 60, marker=marker[m], color=COLOR[m],
                           edgecolor="white", linewidth=1.5, zorder=3)
            d = df[(df.setup == name) & (df.method == "DeXOR") & (df.metric == metric)].ratio.iloc[0]
            ax.annotate(f"DeXOR {d:.2f}x", (d, y + dodge["DeXOR"]), xytext=(9, 0), textcoords="offset points",
                        ha="left", va="center", fontsize=7.5, color=INK)
        ax.axvline(1, color=INK2, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
        ax.text(1, -0.62, "Gorilla = 1x", ha="center", va="center", fontsize=8, color=INK2,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
        ax.set_xscale("log")
        ax.set_xlim(0.3, 3.3)
        ax.set_xticks([0.33, 0.5, 1, 2, 3], ["0.33x", "0.5x", "1x", "2x", "3x"])
        ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.set_yticks(range(len(names)), names, fontsize=8.5, color=INK)
        ax.set_ylim(len(names) - 0.5, -0.8)
        ax.set_xlabel(f"{ylabel.split(' (')[0]}: geomean over 22 datasets, relative to Gorilla", fontsize=8.5,
                      color=INK2)
        style(ax)
        ax.yaxis.grid(False)
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker=marker[m], linestyle="", markersize=9 if m == "DeXOR" else 7,
                      color=COLOR[m], label=lab(m)) for m in methods]
    fig.legend(handles=handles, loc="outside lower center", ncol=len(methods), fontsize=8.5, frameon=False)
    fig.suptitle("Speed of each method relative to Gorilla, by measurement setup (right of the dashed line = faster)",
                 fontsize=10.5, color=INK, x=0.01, ha="left")
    fig.savefig(out, dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------- main
def analyze(env_dir: Path, paper: pd.DataFrame):
    is_bench = env_dir.parent.name == "bench"
    env = ("bench-" if is_bench else "") + env_dir.name
    out = env_dir / "analysis"
    out.mkdir(exist_ok=True)
    runs = load_bench(env_dir, paper) if is_bench else load_runs(env_dir)
    runs.to_csv(out / "long.csv", index=False)
    n_runs = runs.run.nunique()

    # ACB must not change between runs (it is a bit count, not a timing)
    acb_spread = runs.groupby(["method", "abbr"]).acb.agg(lambda s: s.max() - s.min()).max()

    cells = (runs.groupby(["method", "abbr"])
             .agg(acb=("acb", "median"), comp_speed=("comp_speed", "median"),
                  decomp_speed=("decomp_speed", "median"), n_values=("n_values", "first"))
             .reset_index())
    wide_table(cells).to_csv(out / "table2_ours.csv", index=False)

    m = cells.merge(paper, on=["method", "abbr"], suffixes=("_ours", "_paper"))
    acb = m[["method", "abbr", "acb_ours", "acb_paper"]].copy()
    acb["diff"] = (acb.acb_ours - acb.acb_paper).round(2)
    acb["match"] = (acb["diff"].abs() <= 0.005) | (acb.acb_ours.isna() & acb.acb_paper.isna())
    acb.to_csv(out / "acb_compare.csv", index=False)

    sp = m[["method", "abbr", "comp_speed_ours", "comp_speed_paper", "decomp_speed_ours", "decomp_speed_paper"]].copy()
    sp.to_csv(out / "speed_compare.csv", index=False)

    # run-to-run variability of the speeds
    var = (runs.dropna(subset=["comp_speed"]).groupby(["method", "abbr"])
           .agg(comp_cv=("comp_speed", lambda s: s.std() / s.mean()),
                decomp_cv=("decomp_speed", lambda s: s.std() / s.mean()),
                comp_min=("comp_speed", "min"), comp_max=("comp_speed", "max"),
                decomp_min=("decomp_speed", "min"), decomp_max=("decomp_speed", "max"))
           .reset_index())
    var.to_csv(out / "variability.csv", index=False)

    # rank agreement: per dataset, which method is fastest? (paper vs our median)
    agree = {}
    for metric in ("comp_speed", "decomp_speed"):
        pw = paper.pivot(index="abbr", columns="method", values=metric)
        ow = cells.pivot(index="abbr", columns="method", values=metric)
        agree[metric] = int(sum(pw.loc[a].idxmax() == ow.loc[a].idxmax() for a in ORDER))
    # Spearman rank correlation across datasets, per method (does the per-dataset pattern carry over?)
    rho = {}
    for metric in ("comp_speed", "decomp_speed"):
        for meth in METHODS:
            a = m[m.method == meth][[f"{metric}_ours", f"{metric}_paper"]].dropna()
            rho[(metric, meth)] = a.rank().corr().iloc[0, 1] if len(a) > 2 else np.nan

    # claims: on our medians, on the paper's own numbers (sanity), and per run
    claims = check_claims(paper, "paper Table 2") + check_claims(cells, f"ours median ({n_runs} runs)")
    per_run = []
    for r, g in runs.groupby("run"):
        per_run += check_claims(g[["method", "abbr", "acb", "comp_speed", "decomp_speed"]], f"run {r}")
    pr = pd.DataFrame(per_run).groupby(["id"]).holds.agg(["sum", "count"]).reset_index()
    claims_df = pd.DataFrame(claims).merge(pr.rename(columns={"sum": "runs_holding", "count": "runs"}),
                                           on="id", how="left")
    is_paper = claims_df.source == "paper Table 2"  # per-run counts only make sense for our runs
    claims_df["runs_holding"] = claims_df.runs_holding.astype(object).where(~is_paper, "-")
    claims_df["runs"] = claims_df.runs.astype(object).where(~is_paper, "-")
    claims_df.to_csv(out / "claims.csv", index=False)

    ours_t = wide_table(cells).set_index(["metric", "method"])
    pap_t = pd.read_csv(ROOT / "data" / "paper_table2.csv").set_index(["metric", "method"])
    lines = [f"# Figure 7 / Table 2 reproduction: `{env}`", "",
             f"- runs: {n_runs}; ACB spread across runs (max over cells): {acb_spread:.2f} bits",
             f"- ACB cells matching the paper exactly (to 0.01): {int(acb.match.sum())} / {len(acb)}",
             f"- datasets where the fastest method agrees with the paper: compression {agree['comp_speed']}/22, "
             f"decompression {agree['decomp_speed']}/22",
             f"- median run-to-run CV of speeds: compression {var.comp_cv.median():.1%}, "
             f"decompression {var.decomp_cv.median():.1%}", "",
             "## Geometric means (paper -> ours)", "",
             "| metric | method | full: paper | full: ours | low-dp: paper | low-dp: ours |",
             "|---|---|---|---|---|---|"]
    for (metric, meth), r in ours_t.iterrows():
        p = pap_t.loc[(metric, meth)]
        lines.append(f"| {metric} | {lab(meth)} | {p.GEOMEAN_FULL} | {r.GEOMEAN_FULL} | {p.GEOMEAN_LOWDP} | {r.GEOMEAN_LOWDP} |")
    lines += ["", "## Spearman rank correlation of per-dataset speed, paper vs ours", "",
              "| method | compression | decompression |", "|---|---|---|"]
    for meth in METHODS:
        lines.append(f"| {lab(meth)} | {rho[('comp_speed', meth)]:.2f} | {rho[('decomp_speed', meth)]:.2f} |")
    lines += ["", "## Claims", "", "| id | claim | source | value | holds | runs holding |", "|---|---|---|---|---|---|"]
    for _, c in claims_df.iterrows():
        held = "-" if c.runs == "-" else f"{c.runs_holding}/{c.runs}"
        lines.append(f"| {c.id} | {c.claim} | {c.source} | {c.value} | {'yes' if c.holds else 'NO'} | {held} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n")

    FIG.mkdir(exist_ok=True)
    fig7(cells, f"DeXOR Fig. 7 reproduced: {NICE.get(env, env)} (median of {n_runs} runs)", FIG / f"fig7_ours_{env}.png")
    fig7_compare(paper, cells, env, FIG / f"fig7_compare_{env}.png")
    print((out / "summary.md").read_text())
    return env, cells


NICE = {
    "docker-java8-1cpu": "Authors' harness, Java 8, 1 CPU",
    "native-jdk27": "Authors' harness, JDK 27 macOS",
    "docker-java8-1cpu-io-outside": "Authors' harness, I/O untimed",
    "bench-docker-java8-1cpu": "Clean benchmark",
}


def main():
    paper = load_paper()
    FIG.mkdir(exist_ok=True)
    fig7(paper, "DeXOR Fig. 7 redrawn from the paper's Table 2", FIG / "fig7_paper.png")
    envs = {}
    for d in sys.argv[1:]:
        env, cells = analyze(Path(d), paper)
        envs[NICE.get(env, env)] = cells
    if envs:
        fig7_relative(paper, envs, FIG / "fig7_speed_relative_to_gorilla.png")


if __name__ == "__main__":
    main()
