#!/usr/bin/env bash
# Clean throughput benchmark (harness/src/repro/Bench.java) on the patch-0002 build.
#   scripts/run_bench.sh <out_dir> [warmup] [reps] [methods...]
# Each method runs in its own JVM, in Docker with Java 8 and 1 CPU like the main runs.
# BUILD_VARIANT selects the build (default build-io; build-exact-io = DeXOR with patch 0004).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$1"; WARMUP="${2:-10}"; REPS="${3:-20}"; shift $(( $# < 3 ? $# : 3 ))
METHODS=("$@"); [ ${#METHODS[@]} -eq 0 ] && METHODS=(Gorilla Chimp Elf ElfPlus Camel DeXOR)
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"
VARIANT="${BUILD_VARIANT:-build-io}"
CP="work/$VARIANT/target/OL-TSC-1.0-jar-with-dependencies.jar:work/$VARIANT/harness-classes"
[ -d "$ROOT/work/$VARIANT/harness-classes" ] || "$ROOT/scripts/build_harness.sh" "$VARIANT"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
echo "variant=$VARIANT warmup=$WARMUP reps=$REPS methods=${METHODS[*]} date=$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$OUT/run_info.txt"
for m in "${METHODS[@]}"; do
  docker run --rm --memory=16g --cpu-period=100000 --cpu-quota=100000 \
    -v "$ROOT":/repo:ro -v "$OUT":/out -w /repo "$IMAGE" \
    java -cp "$CP" repro.Bench upstream/DeXOR/datasets/Overall /tmp/bench "/out/$m.csv" "$WARMUP" "$REPS" "$m"
done
