#!/usr/bin/env bash
# Rebuild the authors' code from the pinned upstream commit.
#
#   scripts/setup.sh [variant]
#
#   variant = build      upstream + patches/0001 only (needed to compile at all).
#                        This is the "faithful" build used for the main reproduction.
#             build-io   upstream + patches/0001 + patches/0002 (disk I/O moved out
#                        of the timed region). Used only for the speed sensitivity study.
#             build-strict upstream + patches/0001 + patches/0003 (DeXOR accepts a value on
#                        its decimal path only if it decodes to the identical 64-bit word).
#                        Used only for the "cost of bit-exactness" study.
#             build-exact  upstream + patches/0001 + patches/0004 (DeXOR decoder rebuilds the
#                        exact decimal; encoder falls back to the exception path otherwise).
#             build-exact-io  build-exact + patches/0002, for timing it with the clean benchmark.
#             build-skip   upstream + patches/0001 + patches/0005 (empty values are skipped instead
#                        of ending the file, so AP, PM, IR and WS are read in full).
#
# The jar is compiled with Java 8 inside Docker, like the authors' Dockerfile.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VARIANT="${1:-build}"
UPSTREAM="$ROOT/upstream/DeXOR"
PIN=06128b3df57cc1e8c53681231e235e22eb508c8d
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"

if [ ! -d "$UPSTREAM/.git" ] && [ ! -f "$UPSTREAM/.git" ]; then
  git -C "$ROOT" submodule update --init upstream/DeXOR
fi
HEAD="$(git -C "$UPSTREAM" rev-parse HEAD)"
[ "$HEAD" = "$PIN" ] || { echo "upstream is at $HEAD, expected $PIN" >&2; exit 1; }

DEST="$ROOT/work/$VARIANT"
rm -rf "$DEST"; mkdir -p "$DEST"
rsync -a --exclude .git --exclude tsfile --exclude document "$UPSTREAM/" "$DEST/"

PATCHES=("$ROOT/patches/0001-build-without-tsfile.patch")
case "$VARIANT" in
  build) ;;
  build-io) PATCHES+=("$ROOT/patches/0002-io-outside-timed-region.patch") ;;
  build-strict) PATCHES+=("$ROOT/patches/0003-dexor-strict-bit-exact-check.patch") ;;
  build-exact) PATCHES+=("$ROOT/patches/0004-dexor-exact-decimal-decoder.patch") ;;
  build-exact-io) PATCHES+=("$ROOT/patches/0002-io-outside-timed-region.patch"
                            "$ROOT/patches/0004-dexor-exact-decimal-decoder.patch") ;;
  build-skip) PATCHES+=("$ROOT/patches/0005-skip-empty-values.patch") ;;
  *) echo "unknown variant $VARIANT" >&2; exit 1 ;;
esac
for p in "${PATCHES[@]}"; do
  echo "applying $(basename "$p")"
  (cd "$DEST" && patch -s -p1 < "$p")
done

mkdir -p "$ROOT/work/m2"
docker run --rm -v "$DEST":/app -v "$ROOT/work/m2":/root/.m2 -w /app "$IMAGE" mvn -B -q clean package
ls -la "$DEST/target/OL-TSC-1.0-jar-with-dependencies.jar"
