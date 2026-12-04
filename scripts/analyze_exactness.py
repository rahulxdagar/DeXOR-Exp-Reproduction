"""Is DeXOR lossless, and what does it cost to make it so?

Usage:
    python scripts/analyze_exactness.py

Reads the outputs of harness/src/repro/Verify.java and Bench.java:

    results/verify/verify_prefix.csv           all methods, upstream code, harness data (prefix)
    results/verify/verify_prefix_strict.csv    DeXOR + patch 0003 (encoder-only strict check)
    results/verify/verify_prefix_exact.csv     DeXOR + patch 0004 (exact-decimal decoder)
    results/verify/verify_skip-empty.csv       all methods, upstream code, full data
    results/verify/verify_skip-empty_exact.csv DeXOR + patch 0004, full data
    results/bench/dexor-exact-paired/{orig,exact}-rN/DeXOR.csv   paired speed runs

and writes:

    results/verify/exactness_by_method.csv   share of values decoded bit-exactly, per method/dataset
    results/verify/dexor_variants.csv        DeXOR ACB and exactness: upstream vs 0003 vs 0004
    results/verify/truncation_effect.csv     ACB on the harness prefix vs the full file (AP PM IR WS)
    results/bench/dexor-exact-paired/summary.csv   speed of upstream vs 0004 DeXOR
    results/verify/exactness_summary.md      readable digest
    figures/dexor_exactness.png              ACB of the three DeXOR variants + share not bit-exact
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
V = ROOT / "results" / "verify"
B = ROOT / "results" / "bench" / "dexor-exact-paired"
FIG = ROOT / "figures"

DATASETS = pd.read_csv(ROOT / "data" / "datasets.csv")
ABBR = dict(zip(DATASETS.file.str.replace(".csv", "", regex=False), DATASETS.abbr))
INK, INK2, GRID, BAND = "#191919", "#666666", "#e6e6e6", "#f4f4f4"
GREEN = "#008a17"  # DeXOR's colour in every figure of this repo


def geomean(x):
    x = np.asarray(x, float)
    return float(np.exp(np.log(x).mean()))


def pct(a, b):
    return 100.0 * a / b


def main():
    pre = pd.read_csv(V / "verify_prefix.csv")
    full = pd.read_csv(V / "verify_skip-empty.csv")
    strict = pd.read_csv(V / "verify_prefix_strict.csv")
    exact = pd.read_csv(V / "verify_prefix_exact.csv")
    exact_full = pd.read_csv(V / "verify_skip-empty_exact.csv")
    for d in (pre, full, strict, exact, exact_full):
        d["abbr"] = d.dataset.map(ABBR)
        d["not_bit_exact_pct"] = 100 - pct(d.n_bit_exact, d.n_values)
        d["not_decimal_exact_pct"] = 100 - pct(d.n_decimal_exact, d.n_values)

    # 1. exactness of every method (upstream code), on the harness's data and on the full files
    by = []
    for mode, d in (("prefix", pre), ("full", full)):
        t = d[["abbr", "method", "n_values", "not_bit_exact_pct", "not_decimal_exact_pct",
               "first_bad_original", "first_bad_decoded", "encode_error", "decode_error"]].copy()
        t.insert(0, "data", mode)
        by.append(t)
    by = pd.concat(by)
    by.to_csv(V / "exactness_by_method.csv", index=False, float_format="%.4f")

    # 2. DeXOR variants
    up = pre[pre.method == "DeXOR"].set_index("abbr")
    st, ex = strict.set_index("abbr"), exact.set_index("abbr")
    var = pd.DataFrame({
        "n_values": up.n_values,
        "upstream_not_bit_exact_pct": up.not_bit_exact_pct,
        "upstream_not_decimal_exact_pct": up.not_decimal_exact_pct,
        "upstream_acb": up.acb_self,
        "strict0003_not_bit_exact_pct": st.not_bit_exact_pct,
        "strict0003_acb": st.acb_self,
        "exact0004_not_bit_exact_pct": ex.not_bit_exact_pct,
        "exact0004_acb": ex.acb_self,
    }).loc[DATASETS.abbr]
    var["strict0003_acb_change_pct"] = 100 * (var.strict0003_acb / var.upstream_acb - 1)
    var["exact0004_acb_change_pct"] = 100 * (var.exact0004_acb / var.upstream_acb - 1)
    var.to_csv(V / "dexor_variants.csv", float_format="%.4f")

    # 3. truncation: ACB on the prefix the harness reads vs on the full file
    tr = pre.merge(full, on=["abbr", "method"], suffixes=("_prefix", "_full"))
    tr = tr[tr.n_values_prefix != tr.n_values_full][
        ["abbr", "method", "n_values_prefix", "n_values_full", "acb_self_prefix", "acb_self_full",
         "encode_error_prefix", "encode_error_full"]]
    tr.to_csv(V / "truncation_effect.csv", index=False, float_format="%.4f")

    # 4. speed of the exact-decimal variant (paired, alternating rounds)
    rows = []
    for f in sorted(B.glob("*-r*/DeXOR.csv")):
        variant, rnd = f.parent.name.split("-r")
        d = pd.read_csv(f)
        assert (d.status == "ok").all(), f
        med = d.groupby("dataset")[["comp_MBps", "decomp_MBps"]].median()
        rows.append({"variant": variant, "round": int(rnd),
                     "comp_geomean_MBps": geomean(med.comp_MBps), "decomp_geomean_MBps": geomean(med.decomp_MBps)})
    sp = pd.DataFrame(rows).sort_values(["variant", "round"])
    sp.to_csv(B / "summary.csv", index=False, float_format="%.2f")
    spm = sp.groupby("variant")[["comp_geomean_MBps", "decomp_geomean_MBps"]].mean()

    # 5. digest
    others = by[(by.data == "prefix") & by.method.isin(["Gorilla", "Chimp", "Elf", "ElfPlus"])]
    L = ["# Exactness of DeXOR and the cost of fixing it", ""]
    L += ["## Upstream code, data as the authors' harness reads it", "",
          f"- Gorilla, Chimp, Elf, Elf+: values not bit-exact, max over datasets = "
          f"{others.not_bit_exact_pct.max():.2f}%",
          f"- DeXOR: not bit-exact on {int((up.not_bit_exact_pct > 0).sum())} of 22 datasets, "
          f"{up.not_bit_exact_pct.min():.1f}% to {up.not_bit_exact_pct.max():.1f}% of values; "
          f"not even equal after rounding to the original decimals on "
          + ", ".join(f"{a} ({v:.2f}%)" for a, v in up.not_decimal_exact_pct.items() if v > 0), ""]
    L += ["## DeXOR variants (ACB, bits per value; geomean over 22 datasets)", "",
          "| variant | geomean ACB | change | datasets bit-exact |", "|---|---|---|---|",
          f"| upstream | {geomean(var.upstream_acb):.3f} | | {int((var.upstream_not_bit_exact_pct == 0).sum())}/22 |",
          f"| 0003 strict encoder check | {geomean(var.strict0003_acb):.3f} | "
          f"{100 * (geomean(var.strict0003_acb) / geomean(var.upstream_acb) - 1):+.1f}% | "
          f"{int((var.strict0003_not_bit_exact_pct == 0).sum())}/22 |",
          f"| 0004 exact-decimal decoder | {geomean(var.exact0004_acb):.3f} | "
          f"{100 * (geomean(var.exact0004_acb) / geomean(var.upstream_acb) - 1):+.2f}% | "
          f"{int((var.exact0004_not_bit_exact_pct == 0).sum())}/22 |", "",
          f"Full files (empty values skipped): upstream geomean ACB "
          f"{geomean(full[full.method == 'DeXOR'].acb_self):.3f}, 0004 {geomean(exact_full.acb_self):.3f}, "
          f"0004 bit-exact on {int((exact_full.n_bit_exact == exact_full.n_values).sum())}/22.", ""]
    L += ["## Speed of 0004 vs upstream (clean benchmark, Java 8, 1 CPU; mean of "
          f"{sp['round'].nunique()} alternating rounds of geomean-of-medians)", "",
          "| variant | compression MB/s | decompression MB/s |", "|---|---|---|"]
    L += [f"| {v} | {r.comp_geomean_MBps:.1f} | {r.decomp_geomean_MBps:.1f} |" for v, r in spm.iterrows()]
    L += ["", f"Ratio 0004/upstream: compression {spm.loc['exact'].comp_geomean_MBps / spm.loc['orig'].comp_geomean_MBps:.3f}, "
          f"decompression {spm.loc['exact'].decomp_geomean_MBps / spm.loc['orig'].decomp_geomean_MBps:.3f}. "
          f"Round-to-round range: compression {sp.comp_geomean_MBps.min():.0f}-{sp.comp_geomean_MBps.max():.0f}, "
          f"decompression {sp.decomp_geomean_MBps.min():.0f}-{sp.decomp_geomean_MBps.max():.0f} MB/s.", ""]
    L += ["## Truncated vs full files (datasets with empty values)", "",
          "| dataset | method | rows read by harness | rows in file | ACB harness | ACB full |", "|---|---|---|---|---|---|"]
    def cell(acb, err):
        return "fails" if isinstance(err, str) else f"{acb:.2f}"

    L += [f"| {r.abbr} | {r.method} | {r.n_values_prefix} | {r.n_values_full} | "
          f"{cell(r.acb_self_prefix, r.encode_error_prefix)} | {cell(r.acb_self_full, r.encode_error_full)} |"
          for r in tr.itertuples()]
    (V / "exactness_summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))

    figure(var)


def figure(var: pd.DataFrame):
    var = var.sort_values("upstream_acb")
    y = np.arange(len(var))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 6.4), sharey=True, constrained_layout=True,
                                 gridspec_kw={"width_ratios": [2.2, 1]})
    for i in range(0, len(y), 2):
        for ax in (a1, a2):
            ax.axhspan(i - 0.5, i + 0.5, color=BAND, zorder=0, lw=0)
    for i, r in enumerate(var.itertuples()):
        a1.plot([r.upstream_acb, r.strict0003_acb], [i, i], color=GRID, lw=2, zorder=1, solid_capstyle="round")
    a1.scatter(var.strict0003_acb, y, s=46, marker="s", color=INK2, edgecolor="white", lw=1, zorder=3,
               label="0003: strict check in the encoder only")
    a1.scatter(var.upstream_acb, y, s=64, color=GREEN, edgecolor="white", lw=1, zorder=4,
               label="Upstream DeXOR (not bit-exact)")
    a1.scatter(var.exact0004_acb, y, s=150, facecolor="none", edgecolor=INK, lw=1.4, zorder=5,
               label="0004: exact-decimal decoder (bit-exact)")
    a1.set_xlabel("ACB, bits per value (lower is better)", fontsize=9, color=INK2)
    a1.set_title("Compressed size of three DeXOR variants", fontsize=10, color=INK, loc="left")
    h, l = a1.get_legend_handles_labels()
    order = [1, 2, 0]  # upstream, 0004, 0003
    a1.legend([h[i] for i in order], [l[i] for i in order], loc="lower right", fontsize=8, frameon=True,
              facecolor="white", edgecolor=GRID)

    a2.barh(y, var.upstream_not_bit_exact_pct, height=0.6, color=GREEN, zorder=3)
    for i, v in enumerate(var.upstream_not_bit_exact_pct):
        a2.text(v + 0.6, i, f"{v:.1f}%", va="center", fontsize=7.5, color=INK)
    a2.set_xlim(0, max(var.upstream_not_bit_exact_pct) * 1.22)
    a2.set_xlabel("% of values upstream DeXOR does not\nreturn bit-for-bit (0003 and 0004: 0%)",
                  fontsize=9, color=INK2)
    a2.set_title("Values changed by upstream DeXOR", fontsize=10, color=INK, loc="left")

    a1.set_yticks(y, var.index, fontsize=8, color=INK)
    a1.set_ylim(-0.6, len(y) - 0.4)
    for ax in (a1, a2):
        ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
        ax.tick_params(colors=INK2, labelsize=8, length=0)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(INK2)
    fig.suptitle("DeXOR's losslessness can be fixed at no cost in size (datasets as read by the authors' harness)",
                 fontsize=11, color=INK, x=0.01, ha="left")
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / "dexor_exactness.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
