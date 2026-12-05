#!/usr/bin/env bash
# Figure 10 of the paper: DeXOR's ACB on AS, PA and PO for rho = 0..20 and rho -> infinity.
# rho is a setting of DeXOR's exception handler (paper Section 5.2; default 8). The authors'
# driver reads it from a config file passed with -config, as a line "DeXOR{rho:<value>}",
# and gives it to both the encoder and the decoder.
#
#   scripts/run_fig10.sh [out_dir]      (default results/fig10)
#
# Faithful build, Java 8 in Docker with 1 CPU, one run per rho (ACB does not depend on
# the machine). "inf" is run as rho = 1000000000, which the counter never reaches.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/results/fig10}"
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"
JAR="target/OL-TSC-1.0-jar-with-dependencies.jar"
[ -f "$ROOT/work/build/$JAR" ] || { echo "run scripts/setup.sh first" >&2; exit 1; }
rm -rf "$OUT"; mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"

docker run --rm --memory=16g --cpu-period=100000 --cpu-quota=100000 \
  -v "$ROOT/work/build":/app:ro -v "$OUT":/out -w /app "$IMAGE" sh -c '
    mkdir -p /tmp/in
    cp datasets/Overall/Air-sensor.csv datasets/Overall/POI-lat.csv datasets/Overall/POI-lon.csv /tmp/in/
    for rho in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 inf; do
      v=$rho; [ "$rho" = inf ] && v=1000000000
      echo "DeXOR{rho:$v}" > /tmp/config.txt
      rm -rf /tmp/storage
      java -jar '"$JAR"' -in /tmp/in -out /tmp/storage -log /out/rho_$rho -m DeXOR -config /tmp/config.txt \
        > /out/rho_$rho.log 2>&1
      echo "rho=$rho: $(grep -c "success" /out/rho_$rho.log) ok, $(grep -c "failed" /out/rho_$rho.log) failed"
    done'
echo "Figure 10 runs written to $OUT"
