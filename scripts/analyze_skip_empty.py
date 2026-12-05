"""Effect of patch 0005 (empty values skipped) on Figure 7.

    .venv/bin/python -I scripts/analyze_skip_empty.py

The authors' benchmark stops at the first empty value, so AP, PM, IR and WS are read only
up to it (5-14% of each file). Patch 0005 skips empty values instead. This script compares
the faithful runs with the patched runs, both 10 runs of the authors' benchmark in the same
setup (Java 8 in Docker, 1 CPU):

    results/fig7/docker-java8-1cpu/              faithful build (the main reproduction)
    results/fig7/docker-java8-1cpu-skip-empty/   build-skip: patches 0001 + 0005

Checks: the other 18 datasets give the same ACB as before; on the four datasets the
benchmark now reads every non-empty value and its ACB equals our checker's whole-file ACB
(results/verify/truncation_effect.csv). Then it compares sizes, speeds and the paper's
speed claims with and without the fix.

Writes results/fig7/docker-java8-1cpu-skip-empty/analysis/ (long.csv, table2_ours.csv,
four_datasets.csv, claims.csv, summary.md). No figure: analyze_fig7.py draws the figures.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves the script folder off sys.path
from analyze_fig7 import LOW, METHODS, ORDER, check_claims, geomean, lab, load_runs, wide_table  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FAITHFUL = ROOT / "results" / "fig7" / "docker-java8-1cpu"
FIXED = ROOT / "results" / "fig7" / "docker-java8-1cpu-skip-empty"
FOUR = ["AP", "PM", "IR", "WS"]
OTHERS = [a for a in ORDER if a not in FOUR]


def medians(runs):
    return (runs.groupby(["method", "abbr"])
            .agg(acb=("acb", "median"), comp_speed=("comp_speed", "median"),
                 decomp_speed=("decomp_speed", "median"), n_values=("n_values", "first"))
            .reset_index())


def claims(runs, cells, tag):
    res = pd.DataFrame(check_claims(cells, tag))
    per_run = []
    for _, g in runs.groupby("run"):
        per_run += check_claims(g[["method", "abbr", "acb", "comp_speed", "decomp_speed"]], "run")
    pr = pd.DataFrame(per_run).groupby("id").holds.agg(["sum", "count"]).reset_index()
    return res.merge(pr.rename(columns={"sum": "runs_holding", "count": "runs"}), on="id")


def main():
    out = FIXED / "analysis"
    out.mkdir(exist_ok=True)
    r0, r1 = load_runs(FAITHFUL), load_runs(FIXED)
    r1.to_csv(out / "long.csv", index=False)
    c0, c1 = medians(r0), medians(r1)
    wide_table(c1).to_csv(out / "table2_ours.csv", index=False)

    # --- checks
    prof = pd.read_csv(ROOT / "results" / "datasets" / "dataset_profile.csv").set_index("abbr")
    nonempty = (prof.rows_in_file - prof.empty_rows)[FOUR]
    read = c1[c1.method == "Gorilla"].set_index("abbr").n_values[FOUR]
    spread = r1.groupby(["method", "abbr"]).acb.agg(lambda s: s.max() - s.min()).max()
    m = c0.merge(c1, on=["method", "abbr"], suffixes=("_0", "_1"))
    others_diff = (m[m.abbr.isin(OTHERS)].acb_1 - m[m.abbr.isin(OTHERS)].acb_0).abs().max()
    trunc = pd.read_csv(ROOT / "results" / "verify" / "truncation_effect.csv")
    chk = trunc.merge(c1, on=["abbr", "method"]).dropna(subset=["acb", "acb_self_full"])
    checker_diff = (chk.acb - chk.acb_self_full.round(2)).abs().max()

    # --- the four datasets, before and after
    four = m[m.abbr.isin(FOUR)][["abbr", "method", "n_values_0", "n_values_1", "acb_0", "acb_1",
                                  "comp_speed_0", "comp_speed_1", "decomp_speed_0", "decomp_speed_1"]]
    four = four.sort_values(["abbr", "method"]).round(2)
    four.to_csv(out / "four_datasets.csv", index=False)

    # --- geometric means and the paper's claims
    def g(c, metric, meth, grp):
        s = c[c.method == meth].set_index("abbr")[metric]
        return geomean(s[LOW if grp == "low" else ORDER].values)

    cl0 = claims(r0, c0, "faithful")
    cl1 = claims(r1, c1, "patch 0005")
    cl = cl0[["id", "claim", "value", "holds", "runs_holding", "runs"]].merge(
        cl1[["id", "value", "holds", "runs_holding", "runs"]], on="id", suffixes=("_faithful", "_fixed"))
    cl.to_csv(out / "claims.csv", index=False)

    L = ["# Patch 0005 (empty values skipped): effect on Figure 7", "",
         "Both setups: the authors' benchmark, Java 8 in Docker with 1 CPU, 10 runs, median per cell.", "",
         "## Checks", "",
         f"- values read on AP, PM, IR, WS: {', '.join(f'{a} {read[a]:,}' for a in FOUR)}; "
         f"non-empty values in the files: {', '.join(f'{a} {nonempty[a]:,}' for a in FOUR)}",
         f"- ACB spread across the 10 runs (max over cells): {spread:.2f} bits",
         f"- largest ACB change on the other 18 datasets: {others_diff:.2f} bits",
         f"- largest difference from our checker's whole-file ACB on the four datasets: {checker_diff:.2f} bits", "",
         "## The four datasets (faithful -> patch 0005)", "",
         "| dataset | method | values | ACB | comp. MB/s | decomp. MB/s |", "|---|---|---|---|---|---|"]
    for _, r in four.iterrows():
        if pd.isna(r.acb_1):
            continue
        L.append(f"| {r.abbr} | {lab(r.method)} | {int(r.n_values_0):,} -> {int(r.n_values_1):,} | "
                 f"{r.acb_0:.2f} -> {r.acb_1:.2f} | {r.comp_speed_0:.1f} -> {r.comp_speed_1:.1f} | "
                 f"{r.decomp_speed_0:.1f} -> {r.decomp_speed_1:.1f} |")
    L += ["", "Fastest method on each of the four datasets (faithful -> patch 0005):", ""]
    for metric in ("comp_speed", "decomp_speed"):
        w0 = c0.pivot(index="abbr", columns="method", values=metric)
        w1 = c1.pivot(index="abbr", columns="method", values=metric)
        L.append(f"- {metric}: " + ", ".join(f"{a} {lab(w0.loc[a].idxmax())} -> {lab(w1.loc[a].idxmax())}"
                                              for a in FOUR))
    L += ["", "## Geometric means over the 22 datasets (faithful -> patch 0005)", "",
          "| metric | method | all 22 | low-dp |", "|---|---|---|---|"]
    for metric in ("acb", "comp_speed", "decomp_speed"):
        for meth in METHODS:
            full = "-" if meth == "Camel" else f"{g(c0, metric, meth, 'full'):.2f} -> {g(c1, metric, meth, 'full'):.2f}"
            L.append(f"| {metric} | {lab(meth)} | {full} | "
                     f"{g(c0, metric, meth, 'low'):.2f} -> {g(c1, metric, meth, 'low'):.2f} |")
    L += ["", "Speed change on the other 18 datasets, whose input is unchanged (patch 0005 / faithful, "
          "geometric mean over the 18): this is the drift between the two sessions.", ""]
    for metric in ("comp_speed", "decomp_speed"):
        parts = []
        for meth in METHODS:
            s = m[(m.method == meth) & m.abbr.isin(OTHERS)].dropna(subset=[f"{metric}_0", f"{metric}_1"])
            parts.append(f"{lab(meth)} {geomean((s[f'{metric}_1'] / s[f'{metric}_0']).values):.3f}")
        L.append(f"- {metric}: " + ", ".join(parts))
    rel = {}
    for tag, c in (("faithful", c0), ("patch 0005", c1)):
        rel[tag] = tuple(g(c, met, "DeXOR", "full") / g(c, met, "Gorilla", "full")
                         for met in ("comp_speed", "decomp_speed"))
    L += ["", "DeXOR's speed as a multiple of Gorilla's (compression / decompression): " +
          "; ".join(f"{k} {v[0]:.2f} / {v[1]:.2f}" for k, v in rel.items()), "",
          "## The paper's claims", "",
          "| id | claim | faithful | patch 0005 |", "|---|---|---|---|"]
    for _, r in cl.iterrows():
        L.append(f"| {r.id} | {r.claim} | {'holds' if r.holds_faithful else 'fails'} ({r.value_faithful}; "
                 f"{r.runs_holding_faithful}/{r.runs_faithful} runs) | {'holds' if r.holds_fixed else 'fails'} "
                 f"({r.value_fixed}; {r.runs_holding_fixed}/{r.runs_fixed} runs) |")
    (out / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
