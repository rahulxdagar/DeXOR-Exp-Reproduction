#!/usr/bin/env bash
# Re-run every experiment in this repository, then rebuild all tables and figures.
#
#   scripts/reproduce_all.sh            everything (about 8 minutes on an Apple M5 Pro)
#   scripts/reproduce_all.sh analysis   only rebuild tables and figures from results/
#
# Needs: git, Docker, Python 3 (a virtualenv in .venv is created from requirements.lock.txt).
# The native-JDK run needs a JDK on the host (NATIVE_JAVA, default: Homebrew openjdk).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
IMAGE="maven:3.9.9-eclipse-temurin-8@sha256:e20e4fc05fb5480c884a1f750c362ed0e91aca15cec5736e12796713710ec9b3"
METHODS="Gorilla Chimp Elf ElfPlus Camel DeXOR"

[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.lock.txt; }
PY=(.venv/bin/python -I)

if [ "${1:-}" != analysis ]; then
  # 1. builds: upstream + patches, compiled with Java 8 in Docker
  for v in build build-io build-strict build-exact build-exact-io build-skip; do
    scripts/setup.sh "$v"
    scripts/build_harness.sh "$v"
  done

  # 2. test machine and software versions; dataset profile
  scripts/machine_info.sh > /dev/null
  "${PY[@]}" scripts/dataset_stats.py upstream/DeXOR/datasets/Overall results/datasets/dataset_profile.csv

  # 3. Figure 7 with the authors' harness: faithful, native, I/O untimed, empty values skipped (10 runs each)
  scripts/run_authors_harness.sh docker-java8-1cpu 10 results/fig7/docker-java8-1cpu
  scripts/run_authors_harness.sh native-jdk 10 results/fig7/native-jdk27
  BUILD_VARIANT=build-io scripts/run_authors_harness.sh docker-java8-1cpu 10 results/fig7/docker-java8-1cpu-io-outside
  BUILD_VARIANT=build-skip scripts/run_authors_harness.sh docker-java8-1cpu 10 results/fig7/docker-java8-1cpu-skip-empty

  # 4. clean benchmark (20 warm-up + 50 timed repetitions, one JVM per method)
  scripts/run_bench.sh results/bench/docker-java8-1cpu 20 50

  # 5. losslessness: upstream, strict (0003), exact-decimal (0004); harness prefix and full files
  verify() { # variant out mode methods...
    local v="$1" out="$2" mode="$3"; shift 3
    docker run --rm -v "$ROOT":/repo -w /repo "$IMAGE" sh -c "mkdir -p /tmp/v && java -cp \
      work/$v/target/OL-TSC-1.0-jar-with-dependencies.jar:work/$v/harness-classes repro.Verify \
      upstream/DeXOR/datasets/Overall /tmp/v results/verify/$out.csv $mode $*"
  }
  mkdir -p results/verify
  verify build verify_prefix prefix $METHODS
  verify build verify_skip-empty skip-empty $METHODS
  verify build-strict verify_prefix_strict prefix DeXOR
  verify build-exact verify_prefix_exact prefix DeXOR
  verify build-exact verify_skip-empty_exact skip-empty DeXOR

  # 6. speed of the exact-decimal DeXOR vs upstream, alternating rounds
  for r in 1 2 3; do
    BUILD_VARIANT=build-io scripts/run_bench.sh results/bench/dexor-exact-paired/orig-r$r 20 50 DeXOR
    BUILD_VARIANT=build-exact-io scripts/run_bench.sh results/bench/dexor-exact-paired/exact-r$r 20 50 DeXOR
  done

  # 7. cost and granularity of System.nanoTime()
  mkdir -p results/timer
  {
    for i in 1 2 3; do
      docker run --rm --cpu-period=100000 --cpu-quota=100000 -v "$ROOT":/repo:ro -w /repo "$IMAGE" \
        java -cp work/build/harness-classes repro.TimerCost | sed 's/^/docker-java8-1cpu /'
    done
    for i in 1 2 3; do
      "${NATIVE_JAVA:-/opt/homebrew/opt/openjdk/bin/java}" -cp work/build/harness-classes repro.TimerCost \
        | sed 's/^/native-jdk27 /'
    done
  } > results/timer/timer_cost.txt

  # 8. second experiment: the paper's Figures 9 (sampling) and 10 (rho); ACB only, one run each
  scripts/run_fig9.sh
  scripts/run_fig10.sh
fi

# 9. tables and figures
"${PY[@]}" scripts/analyze_fig7.py results/fig7/docker-java8-1cpu results/fig7/native-jdk27 \
  results/fig7/docker-java8-1cpu-io-outside results/bench/docker-java8-1cpu
"${PY[@]}" scripts/analyze_exactness.py
"${PY[@]}" scripts/analyze_skip_empty.py
"${PY[@]}" scripts/fig7_side_by_side.py docker-java8-1cpu
"${PY[@]}" scripts/size_speed_correlation.py
"${PY[@]}" scripts/analyze_fig9.py
"${PY[@]}" scripts/analyze_fig10.py
echo "done: see results/ and figures/"
