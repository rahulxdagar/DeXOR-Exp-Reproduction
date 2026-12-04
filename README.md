# Reproducing Figure 7 of DeXOR (PVLDB 19(5), 2026)

Course project for CSI5137 (Data Management), University of Ottawa, Fall 2026.
Group 17: Rahul Rahul and Prabhjot Singh.

Paper: Lv et al., *DeXOR: Enabling XOR in Decimal Space for Streaming Lossless Compression of
Floating-point Data*, PVLDB 19(5), 2026. Authors' code:
[SuDIS-ZJU/DeXOR](https://github.com/SuDIS-ZJU/DeXOR), included here as a git submodule
pinned at commit `06128b3`.

**Target:** Figure 7, box plots of Table 2: compression ratio (ACB, average compressed bits
per value), compression speed and decompression speed for DeXOR, Gorilla, Chimp, Elf, Elf+ and
Camel on 22 datasets. The top row shows the 13 "low-dp" datasets with Camel; the bottom row
shows all 22 datasets without Camel.

## Results in one paragraph

The compression ratio reproduces exactly: all 123 ACB cells of Table 2 are equal to two
decimals, in every environment and run. Speed does not reproduce. With the authors' own
harness in a setup that follows their Docker scripts (Java 8, 1 CPU), DeXOR compresses at
half the speed of Gorilla and only ties Chimp in decompression, so none of the five speed
claims holds. The same harness on macOS reproduces, and even exaggerates, the paper's
ranking. The reason is that the harness times disk I/O and calls the timer around every
value. A clean benchmark agrees with the faithful run. We also found that DeXOR as published
is not bit-exact: 1-32% of values come back 1 ulp off. A small decoder change (patch 0004)
makes it bit-exact at no cost in ratio. Details are in [notes/journey_log.md](notes/journey_log.md).

| | Paper | Ours, authors' harness, Java 8, 1 CPU |
|---|---|---|
| ACB geomean, DeXOR vs best baseline (Elf+) | 17.82 vs 27.31 | 17.82 vs 27.31 |
| Compression MB/s geomean, DeXOR vs fastest | 14.94 vs 15.69 (Chimp) | 65.29 vs 132.28 (Gorilla) |
| Decompression MB/s geomean, DeXOR vs fastest rival | 53.12 vs 44.41 (Chimp) | 158.03 vs 161.68 (Chimp) |

### The paper's Figure 7 next to ours

![The paper's original Figure 7 next to our reproduction](figures/fig7_side_by_side.png)

The same numbers on shared axes (hatched = paper, solid = ours):

![paper vs ours on shared axes](figures/fig7_compare_docker-java8-1cpu.png)

## Test machine

| | Paper (Section 6.1 and the authors' scripts) | Ours |
|---|---|---|
| Machine | server with an Intel Xeon Gold 6348 (28 cores, 2.6 GHz base: Intel's spec, not stated in the paper) | MacBook Pro (Mac17,9), Apple M5 Pro, 15 cores (5 Super + 10 Performance) |
| Memory | 512 GB | 24 GB |
| Storage | not stated | internal SSD, APFS |
| Operating system | not stated | macOS 27.2.1 |
| Container | Docker; `start.sh` limits a run to 1 CPU and 16 GB | Docker Desktop 29.10.1 (Linux 7.0.14 VM), same limits: 1 CPU, 16 GB |
| Java | not stated; the Dockerfile uses `openjdk:8-jdk-slim` (no longer available) | Temurin OpenJDK 1.8.0_452 in Docker; Homebrew OpenJDK 27 for the native macOS setup |

Full record: `results/machine/machine_info.txt` (written by `scripts/machine_info.sh`).
Because the machines differ, we compare rankings and ratios between methods, not absolute
MB/s.

## Repository layout

| Path | What it is |
|---|---|
| `upstream/DeXOR` | the authors' repository (submodule, unmodified) |
| `patches/0001-build-without-tsfile.patch` | the only change needed to build: drops the IoTDB/TsFile test class that does not compile |
| `patches/0002-io-outside-timed-region.patch` | sensitivity study: compressed file written/read outside the timed calls |
| `patches/0003-dexor-strict-bit-exact-check.patch` | DeXOR encoder rejects values its decoder would not rebuild exactly |
| `patches/0004-dexor-exact-decimal-decoder.patch` | DeXOR decoder rebuilds the exact decimal; encoder mirrors it |
| `harness/src/repro/` | our Java tools: `Verify` (losslessness and size), `Bench` (clean timing), `TimerCost`, `Data` |
| `scripts/` | build, run and analysis scripts (see below) |
| `data/paper_table2.csv` | Table 2 of the paper, transcribed |
| `data/datasets.csv` | dataset abbreviations and the 13 low-dp datasets |
| `results/fig7/<setup>/run_XX/` | raw per-run output of the authors' harness, plus `analysis/` |
| `results/bench/` | clean-benchmark output |
| `results/verify/` | losslessness checks and the ACB of the DeXOR variants |
| `results/timer/`, `results/datasets/` | timer cost; dataset profile (rows, empty values, precision) |
| `results/machine/` | test machine and software versions |
| `figures/` | all figures |
| `notes/journey_log.md` | what we did, in order, including the failed attempts |
| `notes/open_questions.md` | gaps in the paper and how we filled each one |

Build products go to `work/` (ignored by git).

## How to reproduce

Requirements: git, Docker (we used Docker 29.10 on an Apple M5 Pro, macOS), Python 3.12+
(we used 3.14; exact package versions in `requirements.lock.txt`).
All Java code is built and run with Java 8 (`maven:3.9.9-eclipse-temurin-8`, pinned by
digest), because the authors' Dockerfile image `openjdk:8-jdk-slim` no longer exists.

```sh
git clone --recurse-submodules https://github.com/rahulxdagar/DeXOR-Exp-Reproduction.git
cd DeXOR-Exp-Reproduction
scripts/reproduce_all.sh            # everything, about 6 min on an Apple M5 Pro
scripts/reproduce_all.sh analysis   # only rebuild tables and figures from results/
```

Or step by step:

```sh
scripts/setup.sh build                 # upstream + patch 0001, jar in work/build
scripts/build_harness.sh build         # our Java tools against that jar
scripts/run_authors_harness.sh docker-java8-1cpu 10 results/fig7/docker-java8-1cpu
.venv/bin/python -I scripts/analyze_fig7.py results/fig7/docker-java8-1cpu
```

`scripts/setup.sh` variants: `build` (faithful), `build-io` (+0002), `build-strict` (+0003),
`build-exact` (+0004), `build-exact-io` (+0002 +0004).

## Measurement setups

| Setup | Code | Timing |
|---|---|---|
| Authors' harness, Java 8, 1 CPU | upstream + 0001 | authors' (per value, cold, file I/O inside timer); compressed files inside the container |
| Authors' harness, JDK 27 macOS | upstream + 0001 | same, on the host; compressed files inside the repository folder (where the folder is matters: `scripts/native_location_test.sh`) |
| Authors' harness, I/O untimed | + 0002 | same, but no file I/O inside the timer |
| Clean benchmark (`Bench`) | + 0002 | 20 warm-up + 50 timed repetitions, one timer pair per loop, one JVM per method |

## Figures

- `fig7_original_paper.png`: the paper's Figure 7, cropped unchanged from page 9 of the PDF
- `fig7_side_by_side.png`: the paper's original Figure 7 next to ours
- `fig7_paper.png`: Figure 7 redrawn from the paper's Table 2
- `fig7_ours_<setup>.png`, `fig7_compare_<setup>.png`: our Figure 7, and paper vs ours
- `fig7_speed_relative_to_gorilla.png`: each method's speed relative to Gorilla, per setup
- `dexor_exactness.png`: ACB of upstream / strict / exact-decimal DeXOR, and values changed

## License

The authors' code under `upstream/` keeps its own license. `figures/fig7_original_paper.png`
is Figure 7 of Lv et al., PVLDB 19(5), 2026, (c) the authors, used unchanged under
[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Our scripts and notes are
for coursework.
