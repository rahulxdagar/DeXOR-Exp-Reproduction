#!/usr/bin/env bash
# Does the folder the compressed files are written to change the authors' harness speeds?
#
#   scripts/native_location_test.sh [runs_per_round=5]
#
# Runs the authors' harness natively (native-jdk) in alternating rounds: compressed files
# inside this repository (results/...), then in a temporary folder outside it, twice.
# Same machine, same jar, same JDK; only the output folder changes.
# Writes results/fig7/_attempts/native-location-test/{proj-a,tmp-a,proj-b,tmp-b,summary.csv}.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
RUNS="${1:-5}"
OUT="results/fig7/_attempts/native-location-test"
TMP="$(mktemp -d)"
rm -rf "$OUT"; mkdir -p "$OUT"
for r in a b; do
  scripts/run_authors_harness.sh native-jdk "$RUNS" "$OUT/proj-$r" > /dev/null
  scripts/run_authors_harness.sh native-jdk "$RUNS" "$TMP/tmp-$r" > /dev/null
  cp -R "$TMP/tmp-$r" "$OUT/tmp-$r"
done
rm -rf "$TMP"

# geomean over datasets of the per-dataset median speed, MB/s
.venv/bin/python -I - "$OUT" <<'EOF'
import sys, glob, os
import numpy as np, pandas as pd
out = sys.argv[1]
rows = []
for d in sorted(glob.glob(f"{out}/*-?")):
    for f in glob.glob(f"{d}/run_*/*.csv"):
        method = os.path.basename(f)[:-4]
        if method == "compressed_sizes":
            continue
        df = pd.read_csv(f)
        df = df[df.total > 2]                      # Camel's failed datasets
        df["method"], df["round"] = method, os.path.basename(d)
        rows.append(df)
a = pd.concat(rows)
med = a.groupby(["round", "method", "Dataset"])[["comp_speed", "decomp_speed"]].median()
gm = med.groupby(["round", "method"]).agg(lambda s: np.exp(np.log(s).mean()) / 1000).round(1)
gm.reset_index().to_csv(f"{out}/summary.csv", index=False)
print(gm.unstack("round").to_string())
EOF
