# Reproduction journey log: DeXOR Figure 7

Working notes kept during the reproduction, in the order things happened. The project
report's "journey" section is written from this file. Times are local (EST), 2026-12-04
unless noted.

## 0. Target and rationale (from the Paper Declaration)

- Paper: Lv et al., "DeXOR: Enabling XOR in Decimal Space for Streaming Lossless
  Compression of Floating-point Data", PVLDB 19(5), 2026.
- Target: **Figure 7**, six box plots of Table 2 (ACB, compression speed,
  decompression speed; top row low-dp datasets with Camel, bottom row all 22 datasets
  without Camel).
- Why: it is the paper's headline result (about 15% better ratio, 20% faster
  decompression); ACB is machine-independent and can be checked exactly, speeds are not
  and test how well the claim travels to other hardware.

## 1. Reading the paper for what the experiment needs

Facts the paper gives (Section 6.1): 22 datasets (14 time series, 8 not); baselines
Gorilla, Chimp, Elf, Elf+, Camel; ACB = compressed bits per value; speed in MB/s;
Java, Docker; Intel Xeon Gold 6348, 512 GB RAM; artifact at github.com/SuDIS-ZJU/DeXOR.

Gaps in the paper (to be filled by us):
- number of runs behind Table 2 (Fig. 8 says "mean over 10 runs", Table 2 says nothing);
- how speed is timed (per value? warm-up? I/O included?);
- JVM version and flags; CPU limits for the Table 2 runs;
- exact meaning of "low-dp": caption says dp <= 7, Fig. 9 calls AP (dp = 7) high-dp;
- dataset sizes: text says "up to several hundred million points".

## 2. Getting the code

- `git clone https://github.com/SuDIS-ZJU/DeXOR` -> commit
  `06128b3df57cc1e8c53681231e235e22eb508c8d` (2026-07-27, "Create LICENSE"). Pinned as a
  git submodule so the exact version is recorded.
- Repo contains: Java/Maven project (`src/`), all 22 datasets of Table 2 under
  `datasets/Overall`, a TsFile fork (`tsfile/`, for the IoTDB experiment, Table 6), an
  appendix PDF (proofs only, no experimental details), `Dockerfile`, `start.sh`,
  `config.txt`.
- Datasets in the repo are small: at most 100,003 rows each (1.7 M rows in total), not
  "hundreds of millions". Our ACB later matches Table 2 exactly, so these files are the
  ones behind Table 2.

## 3. Build attempts

| # | What we tried | Result |
|---|---|---|
| 1 | README: `mvn clean install` (Maven 3.10, JDK 27) | **Failed**, 18 compile errors: `Experiment/TsfileTestBuilder.java` imports `org.apache.tsfile.*`, the TsFile dependency is commented out in `pom.xml`, and `Main.java` has `import static Experiment.TsfileTestBuilder.test_vector_tsfile` although it never calls it. |
| 2 | Patch 0001: delete `TsfileTestBuilder.java` (only used for the IoTDB vector test, Table 7) and the unused import | Builds with JDK 27 (warnings: source/target 8 obsolete). No algorithm or measurement code touched. |
| 3 | Authors' `Dockerfile` (`FROM openjdk:8-jdk-slim`) | **Failed**: image no longer exists on Docker Hub ("not found"); the official `openjdk` images were withdrawn. |
| 4 | Replacement image `maven:3.9.9-eclipse-temurin-8` (Temurin OpenJDK 1.8.0_452, pinned by digest) | Builds and runs. Used for all main results, to stay close to the authors' Java 8. |

Alternative not taken: building the bundled TsFile fork and re-enabling the dependency.
Not needed for Fig. 7 (only for Tables 6-7) and much heavier.

## 4. First smoke run (native JDK 27, ~6 s for all 22 datasets x 6 methods)

- Camel fails on exactly the 9 datasets Table 2 marks "/" (BM, AP, BW, FP, PO, BP, PA,
  AS, BT): on 7 the encoder throws `ArrayIndexOutOfBoundsException` at value 2, on FP and
  BP decompression returns wrong values. The harness swallows the exception
  (`catch (Exception ignored)`) and records a "2-value dataset".
- ACB of DeXOR, Gorilla, Camel equal to Table 2 to the last digit.
- `total` column shows four datasets stop early: AP 10,921 of 100,001 rows, PM 4,808 of
  100,002, IR 13,860 of 100,000, WS 4,828 of 100,000.

## 5. Investigating the harness (`Experiment/*`, `utils/*`)

Findings, each confirmed by reading the code and by measurement:

1. **Missing values truncate four datasets.** The CSVs contain empty values (AP 4,073,
   PM 6,340, IR 398, WS 868). `Double.parseDouble("")` throws, `CompBuilder` treats any
   exception as end-of-file. Table 2's AP/PM/IR/WS numbers therefore cover only the first
   4.8-13.9% of each file. Not mentioned in the paper.
2. **The "low-dp" group is "where Camel works".** Recomputing the paper's geomean columns
   from its own per-dataset numbers reproduces them only with the 13 datasets where Camel
   has a value. FP (median dp 3) and AP (dp 7) are excluded although the caption says
   dp <= 7; the real criterion is Camel's limit of <= 4 decimal places (README) plus
   outliers.
3. **Speed unit.** Harness speed = (values x 8 bytes) / milliseconds = bytes/ms. Table 2
   equals that / 1000 = MB/s. Fig. 8's axis "x10^4 MB/s" shows the raw bytes/ms.
4. **Timing includes disk I/O.** `StreamWriter` writes a 1 KB buffer by opening and
   closing the file each time it fills; `StreamReader` re-opens the file and skips to
   the last offset every 1 KB. Both happen inside the timed `encode()` / `decode()`
   call. Fewer output bytes => fewer file opens => higher measured speed, so measured
   speed partly rewards compression ratio.
5. **Per-value timing, no warm-up.** `System.nanoTime()` is called around every single
   value; each dataset is processed once in a cold JVM; algorithm order comes from a
   `HashSet` of enums (identity hash: changes between JVM runs).
6. **The harness's losslessness check is approximate.** `DecompBuilder` accepts
   `|v - decoded| < 10^-(decimal places)` and skips values with >= 13 decimal places.
7. **ACB = bits reported by the encoder**, not file size (checked later: they agree).
8. Minor: code caps the exception handler width `EL` at 10 bits, paper says 1-12;
   `config.txt` enables the "prior-knowledge" skip mode the paper says is disabled
   (not used by default, `Main` passes no config).

## 6. Main runs: authors' harness, unchanged, 10 runs each

Script: `scripts/run_authors_harness.sh`. Each run = fresh JVM, all 22 datasets x 6
methods, compressed-file sizes kept.

| Attempt | Environment | Outcome |
|---|---|---|
| A | Docker Java 8, 1 CPU, 16 GB, compressed files written to a **macOS bind mount** | ACB 123/123 cells identical to Table 2. Speeds: DeXOR still fastest, but Gorilla/Chimp decompression only ~17 MB/s (paper ~41-44). Cause: the bind mount (virtiofs) makes each file open slow, and the harness opens the file every 1 KB inside the timer, so high-ACB methods are penalised more. **Our artefact, not the authors' setup** (their `start.sh` mounts only `src/`). Kept in `results/fig7/_attempts/`. |
| B | Same, compressed files written inside the container (`/tmp/storage`) | main "faithful" result (`results/fig7/docker-java8-1cpu`) |
| C | Native JDK 27 on macOS (no CPU limit) | `results/fig7/native-jdk27` |
| D | B + patch 0002 (I/O outside the timed region) | `results/fig7/docker-java8-1cpu-io-outside` |

First look at D (from attempt A's I/O-outside run): with I/O outside the timer the
speed ranking reverses. Gorilla/Chimp compress fastest (~165 MB/s vs DeXOR ~64) and
Chimp decompresses fastest (239 vs DeXOR 196 MB/s).

## 7. Bit-exactness check (our verifier, `harness/src/repro/Verify.java`)

Uses the authors' encoder/decoder classes unchanged; compares every decoded double
with the original as raw 64-bit words, and also as decimals.

- Gorilla, Chimp, Elf, Elf+: 100% bit-exact on all 22 datasets.
- **DeXOR: not bit-exact on any dataset**; 1.1% (BP) to 32.2% (SSD) of values differ,
  almost always by 1 ulp (e.g. 49.4 -> 49.400000000000006).
- DeXOR on AS, PA, PO: 4.6%, 0.04%, 0.31% of values are not even equal after rounding
  to the original decimals; the harness misses them because it skips >= 13 decimals.
- DeXOR turns `-0.0` (present in IR-bio-temp) into `+0.0`.
- Cause in code: the encoder accepts the decimal path if
  `|alpha + beta*10^q - value| < 10^q` (`DeXORTools.comp(..., pow)`), a tolerance of one
  unit of the last decimal, while the paper (Sec. 5.3) says the exception condition is
  `v' != alpha + beta*10^q`. The decoder returns `alpha + beta*10^q` in floating point.
- Encoder-reported bits vs actual file size: equal within <= 7 bits (byte padding) for
  every successful cell, so ACB itself is honest.

## 8. Results of the main runs (Figure 7 / Table 2 claims)

Analysis: `scripts/analyze_fig7.py`. Claims are the statements the paper makes about
Table 2 / Fig. 7, checked on the median of our runs and on every single run.

**ACB (claims A1-A3): reproduced exactly.** 123 of 123 cells equal Table 2 to two
decimals, in every environment and every run (zero spread, the code is deterministic).
Geomean full: DeXOR 17.82 vs best baseline Elf+ 27.31; low-dp: DeXOR 12.70 vs Camel 14.86
(-14.5%); DeXOR loses only on DPT, SUK, EVC (to Camel, by 0.28-1.41 bits). Independently
recomputed by our verifier (encoder bits): also 123/123.

**Speed (claims S1-S5): depends entirely on how it is measured.**

| Setup | S1 comp. near best | S2 low-dp comp. | S3 decomp. fastest | S4 low-dp decomp. | S5 fastest on 13/22 |
|---|---|---|---|---|---|
| Paper | yes (-4.8% vs Chimp) | yes | yes (+19.6%) | yes | 13/22 |
| Authors' harness, Java 8, 1 CPU (faithful) | no (-50.6% vs Gorilla), 0/10 runs | no, 1/10 | no (-2.3% vs Chimp), 2/10 | no, 4/10 | 7/22 |
| Authors' harness, JDK 27 macOS | yes, 10/10 | yes, 10/10 | yes (+47.5%), 10/10 | yes, 10/10 | 18/22 |
| Authors' harness, I/O untimed (patch 0002) | no, 0/10 | no, 0/10 | no (-18.5%), 0/10 | no, 1/10 | 1/22 |
| Clean benchmark (warm-up, loop timing) | no (-63.0%), 0/50 | no, 15/50 | no (-1.7%), 6/50 | no, 0/50 | 4/22 |

DeXOR speed relative to Gorilla, geomean over 22 datasets (compression / decompression):
paper 1.07 / 1.28; faithful 0.49 / 1.06; macOS 1.44 / 2.12; I/O untimed 0.37 / 0.92;
clean 0.37 / 1.21 (`figures/fig7_speed_relative_to_gorilla.png`).

Other observations:
- Our absolute speeds are 8-40x the paper's (e.g. faithful Gorilla compression 132 MB/s
  vs 15.7). The paper's numbers imply ~0.5 us per value; ours ~60 ns.
- Per-dataset speeds correlate weakly with the paper's (Spearman 0.15-0.67).
- Run-to-run coefficient of variation of a cell: about 6-11%.
- Robust in every setup: DeXOR decompresses much faster than Elf and Elf+, and compresses
  faster than Camel. Not robust: DeXOR vs Gorilla/Chimp, in either direction.

## 9. Why the speed results move: two measurement effects

1. **Disk I/O inside the timer rewards small output.** Within each dataset, correlation
   (Spearman, across the 5 methods) between "smaller output" and "faster":
   macOS native +0.63 (comp) / +0.95 (decomp); faithful Docker -0.67 / -0.05; I/O
   untimed -0.70 / -0.42; clean -0.60 / -0.06; paper +0.20 / +0.10. The macOS file system
   makes the per-KB file open expensive, so the method with the smallest output (DeXOR)
   wins by a large margin there. With the file in a Linux container it is cheap and the
   effect disappears. The paper's numbers show only a weak version of the pattern.
2. **Per-value timing is coarse and costly.** `TimerCost` (results/timer/timer_cost.txt):
   `System.nanoTime()` costs 14 ns in Docker Java 8 and 7.6 ns natively, and ticks in
   steps of 41 ns on this machine; 74-85% of back-to-back pairs read 0. One value takes
   about 20-60 ns to encode, so the harness timer is of the same size as the work it
   measures. On a server with a slow clock source (e.g. some VMs), timer cost could
   dominate, which would fit the paper's slow, closely bunched speeds. We cannot check
   this without access to the authors' machine (`notes/open_questions.md`, question 2).

## 10. Is DeXOR lossless? Cost of making it bit-exact

Analysis: `scripts/analyze_exactness.py`, digest in `results/verify/exactness_summary.md`,
figure `figures/dexor_exactness.png`.

| Variant | Geomean ACB | Change | Bit-exact datasets |
|---|---|---|---|
| Upstream DeXOR | 17.822 | | 0/22 |
| Patch 0003: strict check in the encoder only | 25.507 | +43.1% | 22/22 |
| Patch 0004: decoder rebuilds the exact decimal, encoder mirrors it | 17.825 | +0.02% | 22/22 |

- 0003 is the naive fix: keep the decoder, reject every value it would not rebuild
  exactly. Up to 3x worse on IR, about 2x on AP, BL, SSD, SDE, SUSA. Would remove DeXOR's ratio
  advantage over Elf+ (27.31).
- 0004 keeps the bit layout and only changes how the decoder turns (prefix, beta, q) into
  a double: integer N = prefix * 10^delta + beta, then N / 10^-q in one correctly rounded
  division (exact for |N| < 2^53, |q| <= 22). The encoder takes the decimal path only if
  this returns the identical word (also fixes -0.0). 18 datasets unchanged to 3 decimals,
  largest change +0.4% (AS). On the full files (empty values skipped) also 22/22 exact,
  geomean 17.899 -> 17.903.
- Speed of 0004 (clean benchmark, 3 alternating rounds of upstream vs 0004): compression
  0.90x (129.9 -> 116.7 MB/s), decompression 1.02x (604.7 -> 614.4), inside the
  round-to-round range (compression 111-134, decompression 568-645).
- Conclusion: the 1-ulp errors are an implementation detail of the decoder, not a cost
  hidden in the ratio; the ratio claim stands for a truly lossless DeXOR.
- Side finding: on the full IR file, Gorilla also returns +0.0 for 4 of its 33 -0.0
  values; these rows lie after the harness's cut-off, so Table 2 is unaffected.

## 11. Truncated vs full files (AP, PM, IR, WS)

Verifier in "skip-empty" mode (`results/verify/truncation_effect.csv`). With the full
files, DeXOR's ACB moves by at most 0.6 bits (IR 8.01 -> 8.62); the ranking of methods on
these four datasets does not change (DeXOR best on AP, PM, IR; on WS it ties with Camel,
10.79 vs 10.85). The truncation is a reporting problem, not a change to the conclusion.

## 12. Communication with the authors

Decision (2026-12-04): we did not contact the authors. The code and all 22 datasets
behind Table 2 are public, and every gap we hit could be filled from the code or by
measuring. The open questions and how we answered each one are listed in
`notes/open_questions.md`. The only question left open is which machine and storage the
authors used for the speed runs (Section 9).

## 13. Fresh-clone check, run time, and where the files go

To test the repository as a grader would use it, we cloned it into an empty temporary
folder (the submodule fetched from GitHub) and ran `scripts/reproduce_all.sh` once.

- Finished without errors in **357 s (about 6 minutes)** on the M5 Pro: builds of all five
  variants ~40 s; each 10-run setup of the authors' harness ~55 s; clean benchmark ~50 s;
  losslessness checks ~11 s; paired benchmark of patch 0004 ~80 s; timer test and
  analysis ~15 s.
- ACB identical to the committed results in all three harness setups (largest
  difference 0).
- Docker speeds: the median cell differs from the committed run by 2-3%.
- Native macOS speeds did not repeat: decompression cells differed by a median of 51%.
  The only difference was the folder. In the native setup the harness writes its
  compressed files inside the repository, and the fresh clone lived in a temporary
  folder outside the project.

Follow-up test, `scripts/native_location_test.sh`: two alternating rounds of 5 runs
each, with the compressed files in the repository and then in a temporary folder. Same
disk (APFS), JDK and jar. Geomean MB/s, repository folder vs temporary folder
(`results/fig7/_attempts/native-location-test/summary.csv`):

| Method | Compression | Decompression |
|---|---|---|
| Gorilla | 54-55 vs 56 | 59 vs 91-92 |
| Chimp | 52-53 vs 54 | 58 vs 90-91 |
| Elf | 60-61 vs 62 | 83 vs 117-119 |
| Elf+ | 61-62 vs 62 | 85 vs 118-122 |
| Camel | 61-64 vs 64-65 | 141-143 vs 187-192 |
| DeXOR | 78-80 vs 80-81 | 125 vs 171-173 |

Decompression is 1.4-1.55x faster outside the project folder, while compression barely
changes. The decoder re-opens the file every 1 KB inside the timer, so this is the
cost of opening a file in that folder. Something that watches the project folder but
not the temporary one adds that cost. Spotlight indexing and the editor's file watcher
are candidates; we did not test which. Gorilla and Chimp lose the most because they
produce the most bytes, and therefore the most file opens. DeXOR's decompression lead
over Gorilla drops from 2.1x to 1.9x. This is a third, very direct example that the
harness's speeds measure the file system as well as the algorithm.

## 14. Still to do

- Optional: a second figure or table, if time allows.
- Report.
