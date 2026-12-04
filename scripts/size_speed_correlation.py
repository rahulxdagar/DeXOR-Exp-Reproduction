"""Does a smaller compressed output go with a higher measured speed?

    .venv/bin/python -I scripts/size_speed_correlation.py

For each dataset, rank the five methods that run on all 22 datasets (Gorilla, Chimp, Elf,
Elf+, DeXOR) by compressed size and by speed, and take the Spearman correlation between
"smaller output" (-ACB) and "faster". Report the mean over the 22 datasets, for the paper's
Table 2 and for each of our setups. A value near +1 means the method with the smallest
output is almost always the fastest; near 0 means no link.

If the timed region includes writing and reading the compressed file, smaller output means
less I/O, so a strong positive value hints that the measurement rewards size.
Writes results/size_speed_correlation.csv.
"""
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
METHODS = ["Gorilla", "Chimp", "Elf", "ElfPlus", "DeXOR"]
SOURCES = {
    "Paper (Table 2)": ROOT / "data/paper_table2.csv",
    "Authors' harness, Java 8, 1 CPU": ROOT / "results/fig7/docker-java8-1cpu/analysis/table2_ours.csv",
    "Authors' harness, JDK 27 macOS": ROOT / "results/fig7/native-jdk27/analysis/table2_ours.csv",
    "Authors' harness, I/O untimed": ROOT / "results/fig7/docker-java8-1cpu-io-outside/analysis/table2_ours.csv",
    "Clean benchmark": ROOT / "results/bench/docker-java8-1cpu/analysis/table2_ours.csv",
}

rows = []
for name, path in SOURCES.items():
    t = pd.read_csv(path).set_index(["metric", "method"])
    datasets = [c for c in t.columns if not c.startswith("GEOMEAN")]
    out = {"setup": name}
    for metric in ["comp_speed", "decomp_speed"]:
        rhos = []
        for d in datasets:
            size = [-float(t.loc[("acb", m), d]) for m in METHODS]
            speed = [float(t.loc[(metric, m), d]) for m in METHODS]
            rhos.append(spearmanr(size, speed).statistic)
        out[metric] = round(sum(rhos) / len(rhos), 2)
    rows.append(out)

res = pd.DataFrame(rows)
res.to_csv(ROOT / "results/size_speed_correlation.csv", index=False)
print(res.to_string(index=False))
