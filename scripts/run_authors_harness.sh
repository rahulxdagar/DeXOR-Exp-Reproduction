#!/usr/bin/env bash
# Run the authors' own benchmark driver (org.example.Main -> TestBuilder) N times,
# each run in a fresh JVM, and keep every per-run CSV it writes.
#
#   scripts/run_authors_harness.sh <env> <runs> <out_dir> [input_dir] [methods...]
#
# Env var BUILD_VARIANT=build-io runs the jar with patches/0002 (I/O outside timing).
#
#   env = docker-java8-1cpu  Java 8 (Temurin) in Docker, 1 CPU, 16 GB: mirrors the
#                            authors' start.sh (--cpu-period=100000 --cpu-quota=100000
#                            --memory=16g) and Dockerfile (OpenJDK 8)
#         docker-java8-all   same image, no CPU limit
#         native-jdk         the Homebrew JDK on the host (macOS, arm64)
#
# The jar must already exist (scripts/setup.sh builds it into work/build/target).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_NAME="$1"; RUNS="$2"; OUT="$3"; shift 3
INPUT="${1:-datasets/Overall}"; [ $# -gt 0 ] && shift
METHODS=("$@"); [ ${#METHODS[@]} -eq 0 ] && METHODS=(Gorilla Chimp Elf ElfPlus Camel DeXOR)

BUILD="$ROOT/work/${BUILD_VARIANT:-build}"   # BUILD_VARIANT=build-io for patch 0002
JAR="target/OL-TSC-1.0-jar-with-dependencies.jar"
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"
NATIVE_JAVA="${NATIVE_JAVA:-/opt/homebrew/opt/openjdk/bin/java}"

[ -f "$BUILD/$JAR" ] || { echo "missing $BUILD/$JAR, run scripts/setup.sh first" >&2; exit 1; }
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"

{
  echo "env=$ENV_NAME build=${BUILD_VARIANT:-build} runs=$RUNS input=$INPUT methods=${METHODS[*]}"
  echo "date=$(date -u +%Y-%m-%dT%H:%M:%SZ) host=$(uname -srm)"
  echo "cpu=$(sysctl -n machdep.cpu.brand_string 2>/dev/null || true)"
} > "$OUT/run_info.txt"

for i in $(seq -w 1 "$RUNS"); do
  RUN_DIR="$OUT/run_$i"
  rm -rf "$RUN_DIR"; mkdir -p "$RUN_DIR"
  case "$ENV_NAME" in
    docker-java8-1cpu|docker-java8-all)
      LIMITS=(--memory=16g)
      [ "$ENV_NAME" = docker-java8-1cpu ] && LIMITS+=(--cpu-period=100000 --cpu-quota=100000)
      # Compressed files go to the container's own filesystem (/tmp/storage), as in the
      # authors' start.sh, which mounts only src/. Writing them through a macOS bind mount
      # instead makes every file open inside the timed region far slower (see notes).
      docker run --rm "${LIMITS[@]}" -v "$BUILD":/app:ro -v "$RUN_DIR":/out -w /app "$IMAGE" sh -c \
        "java -jar $JAR -in $INPUT -out /tmp/storage -log /out -m ${METHODS[*]} > /out/stdout.log 2>&1; \
         cd /tmp/storage && find . -type f -exec stat -c '%n,%s' {} \; | sed 's#^\./##' | sort > /out/compressed_sizes.csv"
      [ "$i" = "$(printf "%0${#RUNS}d" 1)" ] && docker run --rm "$IMAGE" java -version > "$OUT/java_version.txt" 2>&1
      ;;
    native-jdk)
      (cd "$BUILD" && "$NATIVE_JAVA" -jar "$JAR" -in "$INPUT" -out "$RUN_DIR/storage" -log "$RUN_DIR" \
        -m "${METHODS[@]}" > "$RUN_DIR/stdout.log" 2>&1)
      "$NATIVE_JAVA" -version > "$OUT/java_version.txt" 2>&1
      # keep compressed-file sizes (for the ACB-vs-file-size check), drop the binaries
      (cd "$RUN_DIR/storage" && find . -type f -exec stat -f '%N,%z' {} \;) | sed 's#^\./##' | sort \
        > "$RUN_DIR/compressed_sizes.csv"
      rm -rf "$RUN_DIR/storage"
      # the driver logs absolute paths: keep the log independent of the local folder
      R="$ROOT" perl -pi -e 's/\Q$ENV{R}\E/<repo>/g; s#(/private)?/var/folders/[^/]+/[^/]+/T/tmp\.[A-Za-z0-9]+#<tmp>#g' \
        "$RUN_DIR/stdout.log"
      ;;
    *) echo "unknown env $ENV_NAME" >&2; exit 1 ;;
  esac
  echo "[$ENV_NAME] run $i done: $(grep -c 'compress.*success' "$RUN_DIR/stdout.log") ok, $(grep -c 'failed' "$RUN_DIR/stdout.log") failed"
done
