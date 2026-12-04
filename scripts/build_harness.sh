#!/usr/bin/env bash
# Compile our harness (harness/src) against an upstream build, with Java 8 in Docker.
#   scripts/build_harness.sh [build|build-io|build-strict|build-exact|build-exact-io]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VARIANT="${1:-build}"
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"
OUT="$ROOT/work/$VARIANT/harness-classes"
rm -rf "$OUT"; mkdir -p "$OUT"
docker run --rm -v "$ROOT":/repo -w /repo "$IMAGE" sh -c \
  "javac -encoding UTF-8 -cp work/$VARIANT/target/OL-TSC-1.0-jar-with-dependencies.jar -d work/$VARIANT/harness-classes harness/src/repro/*.java"
echo "compiled harness into $OUT"
