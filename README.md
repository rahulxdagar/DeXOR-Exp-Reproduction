# Reproducing Figures 7, 9 and 10 of DeXOR (PVLDB 19(5), 2026)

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

**Second experiment:** Figure 9 (ACB of the same six methods on six time-series datasets
sampled at 20-100%, in time order or shuffled) and Figure 10 (DeXOR's ACB as a function of
its exception-handler setting rho). Both measure compressed size only, so they can be checked
exactly. See [Second experiment](#second-experiment-figures-9-and-10).

## Results in one paragraph

The compression ratio reproduces exactly: all 123 ACB cells of Table 2 are equal to two
decimals, in every environment and run. Speed does not reproduce. With the authors' own
harness in a setup that follows their Docker scripts (Java 8, 1 CPU), DeXOR compresses at
half the speed of Gorilla and only ties Chimp in decompression, so none of the five speed
claims holds. The same harness on macOS reproduces, and even exaggerates, the paper's
ranking. The reason is that the harness times disk I/O and calls the timer around every
value. A clean benchmark agrees with the faithful run. We also found that DeXOR as published
is not bit-exact: 1-32% of values come back 1 ulp off. A small decoder change (patch 0004)
makes it bit-exact at no cost in ratio. The authors' benchmark also stops at the first empty
value, so it reads only 5-14% of AP, PM, IR and WS. Reading the whole files (patch 0005)
changes those cells by up to 4 bits but does not change whether any of the paper's claims
holds. Details are in [notes/journey_log.md](notes/journey_log.md).

| | Paper | Ours, authors' harness, Java 8, 1 CPU |
|---|---|---|
| ACB geomean, DeXOR vs best baseline (Elf+) | 17.82 vs 27.31 | 17.82 vs 27.31 |
| Compression MB/s geomean, DeXOR vs fastest | 14.94 vs 15.69 (Chimp) | 65.29 vs 132.28 (Gorilla) |
| Decompression MB/s geomean, DeXOR vs fastest rival | 53.12 vs 44.41 (Chimp) | 158.03 vs 161.68 (Chimp) |

### The paper's Figure 7 next to ours

![The paper's original Figure 7 next to our reproduction](figures/fig7_side_by_side.png)

The same numbers on shared axes (hatched = paper, solid = ours):

![paper vs ours on shared axes](figures/fig7_compare_docker-java8-1cpu.png)

## Second experiment: Figures 9 and 10

The authors ship the 60 input files of Figure 9 (`datasets/Sample/`), and their driver reads
rho from a `-config` file, so both figures run on the faithful build without changes. The
paper's figures are vector graphics, so we read the plotted values back out of the PDF
(`scripts/extract_paper_figures.py`, results in `data/paper_fig9.csv` and
`data/paper_fig10.csv`).

**Figure 9 reproduces exactly for the five baselines and almost for DeXOR.** Of the 330 plotted
points, all 270 of Gorilla, Chimp, Elf, Elf+ and Camel equal ours to two decimals. DeXOR matches
on 34 of 60 points; the other 26 differ by 0.02-0.88 bits, most on CT, where the paper's curve
lies at about 12.15 while the published code gives 11.27-12.07 (and 11.33 at 100%, exactly the
paper's own Table 2 value for the same file).

![Figure 9: ours (lines) over the paper's values (hollow markers)](figures/fig9_ours_vs_paper.png)

**The AP and WS panels are computed on a handful of values.** The benchmark stops at the
first empty value (as in Figure 7), and the shuffled AP and WS files have empty values near
the top:

| File | 20% | 40% | 60% | 80% | 100% |
|---|---|---|---|---|---|
| AP shuffled | 1 | 24 | 9 | 7 | 4 |
| WS shuffled | 386 | 24 | 331 | 4 | 4 |
| AP in time order | 20,000 | 10,061 | 4,432 | 30,626 | 10,921 |
| WS in time order | 2,235 | 3,968 | 4,453 | 6,066 | 4,828 |

(values read; each file has 20,000-100,002 rows). The paper's numbers confirm this: for AP
shuffled at 60% Gorilla's 56.00 bits is 504/9, and at 20% every method except DeXOR shows 64
bits, the cost of one uncompressed value. The two effects the paper describes for these panels,
Gorilla's "poorest ACB at 60% random sampling in AP" and "the Elf series suffers from
disrupted correlations" on WS, come from these few values. With the whole files (empty values
skipped, `results/fig9/full_files/`) every AP and WS curve stays within about 1 bit across
the five ratios: the sampling ratio barely matters, while shuffling raises the ACB of almost
every method, as the paper says (DeXOR on AP: 14.8 bits in time order, 23.4 shuffled; Camel
on WS is the exception). The paper's claim that DeXOR "consistently achieves the lowest ACB"
holds at 49 of the 60 points with whole files (47 of 60 in the paper's own figure): Camel
is lower on DPT in time order (as in Table 2), on CT in time order at 20%, and on shuffled WS
at every ratio (10.85 vs 11.50 bits).

![AP and WS: what the benchmark reads vs the whole file](figures/fig9_full_files.png)

**Figure 10 reproduces in shape, not in level.** As in the paper, ACB drops quickly with rho,
then rises slowly; rho = 0 beats rho = 1 on PO; rho -> infinity is worst; and the default
rho = 8 is the best value for PA and PO and within 0.01 bits of the best for AS. But our
curve lies 0.23 bits below the paper's on AS and 0.08 bits above it on PA (PO within 0.02).
At rho = 8 our values equal the paper's Table 2 (52.28, 57.86, 58.70); the paper's Figure 10
does not (52.51, 57.77, 58.71). Together with the DeXOR points of Figure 9, this suggests that
the paper's DeXOR curves in Figures 9 and 10 come from a different version of DeXOR than its
Table 2 and the published code.

![Figure 10: ours vs the paper](figures/fig10_ours_vs_paper.png)

Summaries: `results/fig9/summary.md`, `results/fig10/summary.md`.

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
| `patches/0005-skip-empty-values.patch` | the benchmark skips empty values instead of stopping at the first one |
| `harness/src/repro/` | our Java tools: `Verify` (losslessness and size), `Bench` (clean timing), `TimerCost`, `Data` |
| `scripts/` | build, run and analysis scripts (see below) |
| `data/paper_table2.csv` | Table 2 of the paper, transcribed |
| `data/paper_fig9.csv`, `data/paper_fig10.csv` | the values plotted in Figures 9 and 10, read from the PDF's vector graphics by `scripts/extract_paper_figures.py` |
| `data/datasets.csv` | dataset abbreviations and the 13 low-dp datasets |
| `results/fig7/<setup>/run_XX/` | raw per-run output of the authors' harness, plus `analysis/` |
| `results/bench/` | clean-benchmark output |
| `results/verify/` | losslessness checks and the ACB of the DeXOR variants |
| `results/fig9/` | Figure 9: authors' harness per sample folder (`harness/`), whole files (`full_files/`), comparison and summary |
| `results/fig10/` | Figure 10: authors' harness for rho = 0..20 and infinity, comparison and summary |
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
scripts/reproduce_all.sh            # everything, about 8 min on an Apple M5 Pro
scripts/reproduce_all.sh analysis   # only rebuild tables and figures from results/
```

Or step by step:

```sh
scripts/setup.sh build                 # upstream + patch 0001, jar in work/build
scripts/build_harness.sh build         # our Java tools against that jar
scripts/run_authors_harness.sh docker-java8-1cpu 10 results/fig7/docker-java8-1cpu
.venv/bin/python -I scripts/analyze_fig7.py results/fig7/docker-java8-1cpu
scripts/run_fig9.sh && .venv/bin/python -I scripts/analyze_fig9.py     # second experiment
scripts/run_fig10.sh && .venv/bin/python -I scripts/analyze_fig10.py
```

`scripts/setup.sh` variants: `build` (faithful), `build-io` (+0002), `build-strict` (+0003),
`build-exact` (+0004), `build-exact-io` (+0002 +0004), `build-skip` (+0005).

## Measurement setups

| Setup | Code | Timing |
|---|---|---|
| Authors' harness, Java 8, 1 CPU | upstream + 0001 | authors' (per value, cold, file I/O inside timer); compressed files inside the container |
| Authors' harness, JDK 27 macOS | upstream + 0001 | same, on the host; compressed files inside the repository folder (where the folder is matters: `scripts/native_location_test.sh`) |
| Authors' harness, I/O untimed | + 0002 | same, but no file I/O inside the timer |
| Authors' harness, empty values skipped | + 0005 | same as the first row; AP, PM, IR and WS read in full (`scripts/analyze_skip_empty.py`) |
| Clean benchmark (`Bench`) | + 0002 | 20 warm-up + 50 timed repetitions, one timer pair per loop, one JVM per method |

## Figures

- `fig7_original_paper.png`: the paper's Figure 7, cropped from page 9 of the PDF without its caption
  (`scripts/extract_paper_figures.py`)
- `fig7_side_by_side.png`: the paper's original Figure 7 next to ours
- `fig7_paper.png`: Figure 7 redrawn from the paper's Table 2
- `fig7_ours_<setup>.png`, `fig7_compare_<setup>.png`: our Figure 7, and paper vs ours
- `fig7_speed_relative_to_gorilla.png`: each method's speed relative to Gorilla, per setup
- `dexor_exactness.png`: ACB of upstream / strict / exact-decimal DeXOR, and values changed
- `fig9_ours_vs_paper.png`: Figure 9, ours (lines) over the paper's plotted values (hollow markers)
- `fig9_full_files.png`: AP and WS in Figure 9, as read by the benchmark and with the whole file
- `fig10_ours_vs_paper.png`: Figure 10, ours vs the paper, with the paper's Table 2 value at rho = 8

## License

The authors' code under `upstream/` keeps its own license. `figures/fig7_original_paper.png`
is Figure 7 of Lv et al., PVLDB 19(5), 2026, (c) the authors, without its caption, used under
[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Our scripts and notes are
for coursework.
