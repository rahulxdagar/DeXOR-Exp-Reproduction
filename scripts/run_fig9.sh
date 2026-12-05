#!/usr/bin/env bash
# Figure 9 of the paper: ACB on six time-series datasets at sampling ratios 20-100%,
# with the values in time order ("continuous") or shuffled ("random").
# The authors ship the 60 input files in upstream/DeXOR/datasets/Sample/<DS>_<kind>/<pct>%.csv.
#
#   scripts/run_fig9.sh                 (writes results/fig9/)
#
# 1. the authors' own benchmark (faithful build, Java 8 in Docker, 1 CPU), once per folder;
#    ACB does not depend on the machine, so one run is enough
# 2. our checker on the same files with empty values skipped, so every value is used
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/results/fig9"
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"
METHODS="Gorilla Chimp Elf ElfPlus Camel DeXOR"
mkdir -p "$OUT/harness" "$OUT/full_files"

for ds in AP BT BW CT DPT WS; do
  for kind in continuous random; do
    f="${ds}_${kind}"
    "$ROOT/scripts/run_authors_harness.sh" docker-java8-1cpu 1 "$OUT/harness/$f" "datasets/Sample/$f" $METHODS
    docker run --rm -v "$ROOT":/repo -w /repo "$IMAGE" sh -c "mkdir -p /tmp/v && java -cp \
      work/build/target/OL-TSC-1.0-jar-with-dependencies.jar:work/build/harness-classes repro.Verify \
      upstream/DeXOR/datasets/Sample/$f /tmp/v results/fig9/full_files/$f.csv skip-empty $METHODS" > /dev/null
  done
done
echo "Figure 9 runs written to $OUT"
