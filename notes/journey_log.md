# How we reproduced DeXOR's Figure 7

This is the story of the reproduction in seven phases, including what went wrong. The
project report's "journey" section is written from it.

**In short:** the compression ratio reproduces exactly. The speed results depend on how
speed is measured, and in the setup closest to the authors' own scripts they do not hold.
Along the way we found that DeXOR as published is not exactly lossless, and we fixed it.
As a second experiment we reproduced Figures 9 and 10: the baselines match exactly, DeXOR's
curves come from a slightly different version of the code, and two panels of Figure 9 are
computed on only 1-386 values.

## Phase 1. Understanding the paper

DeXOR (Lv et al., PVLDB 19(5), 2026) compresses streams of decimal numbers, such as
sensor readings, without losing any information. It is compared with five older methods:
Gorilla, Chimp, Elf, Elf+ and Camel.

Figure 7 shows the paper's main results table (Table 2) as six box plots:
- **ACB**, the average number of bits each value takes after compression (lower is
  better);
- **compression speed** and **decompression speed** in MB/s (higher is better);
- top row: the 13 "low-dp" datasets, with Camel; bottom row: all 22 datasets, without
  Camel.

The paper's claims: DeXOR gives the smallest output, decompresses fastest (about 20%
ahead of the best rival) and compresses about as fast as the fastest method.

The paper gives: 22 datasets, the five baselines, Java and Docker, an Intel Xeon Gold 6348
server with 512 GB RAM, and a link to the code. Things it does not say, which we had to
work out ourselves:
- how many runs are behind each number in Table 2, and whether they are averaged;
- how speed is timed (per value or per file, with or without warm-up, with or without
  file reading and writing);
- which Java version and settings were used;
- what exactly "low-dp" means (the caption of Table 2 says dp ≤ 7, where the data precision
  dp = p - q + 1 is the number of meaningful decimal digits, but three such datasets are
  missing from the top row);
- how big the datasets are (the text says "up to several hundred million points").

## Phase 2. Choosing the experiment

We chose Figure 7 because it is the paper's headline result, and because it has two
parts that test different things:
- the bit counts do not depend on the computer, so they can be checked exactly;
- the speeds do depend on the computer, so they show how well the claims carry over to
  other hardware.

## Phase 3. Getting the code to run

The authors' repository (github.com/SuDIS-ZJU/DeXOR, commit `06128b3`) contains the Java
code, all 22 datasets, a Dockerfile and a start script. We pinned that exact version as a
git submodule.

| Attempt | What we tried | Result |
|---|---|---|
| 1 | Build as the README says (`mvn clean install`) | **Failed** with 18 compile errors. One test class needs the TsFile library, which is commented out in `pom.xml`, and `Main.java` imports that class without using it. |
| 2 | Patch 0001: remove that class (only used for a different experiment) and the unused import | Builds. No algorithm or measurement code is touched. |
| 3 | The authors' Dockerfile (`openjdk:8-jdk-slim`) | **Failed**: the image no longer exists on Docker Hub. |
| 4 | A replacement Java 8 image, `maven:3.9.9-eclipse-temurin-8`, pinned by digest | Builds and runs. Used for all main results. |

The datasets are small: 22 CSV files, 17 MB in total, between 3,395 and 100,002 values
each (1.7 million values overall). They are the files behind Table 2, because our bit
counts later match Table 2 exactly. We did not shrink or change any of them.

## Phase 4. First runs and surprises

**Camel fails on 9 datasets** (BM, AP, BW, FP, PO, BP, PA, AS, BT), the same 9 that Table 2
marks with "/". On 7 it crashes at the second value; on FP and BP it returns wrong values.
The benchmark code hides the crash and records a 2-value result.

**Four datasets stop early.** AP, PM, IR and WS contain empty values. The benchmark code
treats the first empty value as the end of the file, so it reads only part of each file:
AP 10,921 of 100,001 values, PM 4,808 of 100,002, IR 13,860 of 100,000, and WS 4,828 of
100,000 (5-14%). The paper does not mention this.

**Reading the benchmark code** showed how the numbers are produced:
1. **Speed includes reading and writing files.** The compressed output is written in 1 KB
   pieces, and the file is opened and closed for each piece inside the timed code. When
   decompressing, the file is opened again for every 1 KB. A method that writes fewer bytes
   opens the file fewer times, so it looks faster.
2. **A stopwatch around every single value.** `System.nanoTime()` is called before and after
   each value, each dataset is processed once, and there is no warm-up.
3. **The losslessness check is loose.** It accepts a decoded value if it is close to the
   original (within one unit of the last decimal place), and skips values with 13 or more
   decimal places.
4. **The bit counts are honest.** ACB is the number of bits the encoder reports; we checked
   it against the real file sizes and they agree.
5. **"Low-dp" means "where Camel works".** The paper's averages for the top row can only be
   recomputed with the 13 datasets where Camel has a result. FP (dp = 3) and AP
   (dp = 7, the paper's Figure 4) are left out, although Table 2's caption defines low-dp as
   dp ≤ 7. By our own count (`results/datasets/dataset_profile.csv`) BM is a third: none of
   its values has more than 7 meaningful digits.
6. **Speed unit.** The code measures bytes per millisecond. Table 2 shows that number
   divided by 1000 (MB/s). Figure 8's axis label ("x10^4 MB/s") is wrong; it shows the raw
   bytes per millisecond.

**A failed attempt.** In our first Docker setup the compressed files were written to a
folder shared with macOS. Opening a file through that shared folder is slow, and since the
code opens the file every 1 KB, methods with bigger output were heavily penalised
(Gorilla and Chimp decompression came out at about 17 MB/s). The authors' own start script
does not do this, so we discarded the run (kept in `results/fig7/_attempts/`) and wrote the
files inside the container instead.

## Phase 5. Comparing with the paper

We ran the authors' code 10 times in each of four setups, each run in a fresh Java process
over all 22 datasets and 6 methods.

| Setup | What it is |
|---|---|
| **Faithful** (main result) | Authors' code in Docker, Java 8, 1 CPU and 16 GB, as in their start script; files written inside the container |
| macOS | The same code run directly on macOS (Java 27) |
| I/O untimed | Faithful setup with patch 0002: file reading and writing moved outside the stopwatch |
| Clean benchmark | Our own timing: 20 warm-up rounds, then 50 timed rounds, one stopwatch around the whole loop |

**Compression ratio (ACB): reproduced exactly.** All 123 cells of Table 2 match to two
decimals, in every setup and every run. DeXOR averages 17.82 bits per value against 27.31
for the best older method (Elf+). On the low-dp datasets it averages 12.70 against Camel's
14.86 (14.5% lower). It loses only on DPT, SUK and EVC, to Camel, by 0.28-1.41 bits, exactly
as in the paper.

**Speed: depends on the setup.** The paper makes five speed claims (S1-S5). Whether they
hold:

| Setup | S1 compression close to the fastest | S2 low-dp compression | S3 decompression fastest | S4 low-dp decompression | S5 fastest on 13 of 22 |
|---|---|---|---|---|---|
| Paper | yes (-4.8% vs Chimp) | yes | yes (+19.6%) | yes | 13/22 |
| Faithful | **no** (-50.6% vs Gorilla) | no | **no** (-2.3% vs Chimp) | no (ahead, but by 8-9%, not 31-41%) | 7/22 |
| macOS | yes | yes | yes (+47.5%) | yes | 18/22 |
| I/O untimed | no | no | no (-18.5%) | no | 1/22 |
| Clean benchmark | no (-63.0%) | no | no (-1.7%) | no | 4/22 |

DeXOR's speed as a multiple of Gorilla's (compression / decompression): paper 1.07 / 1.28;
faithful 0.49 / 1.06; macOS 1.44 / 2.12; I/O untimed 0.37 / 0.92; clean 0.37 / 1.21.
In the faithful setup DeXOR compresses at 65 MB/s against Gorilla's 132, and decompresses
at 158 MB/s against Chimp's 162.

What holds in every setup: DeXOR decompresses much faster than Elf and Elf+, and compresses
faster than Camel. What does not: DeXOR against Gorilla and Chimp, in either direction.

Our geometric-mean speeds are 3.0-9.5 times the paper's in the faithful setup over all 22
datasets, and 2.6-15.9 times on the low-dp datasets, where Camel's compression is the outlier.
Our machine is newer, but the setup matters as much: on the same machine the 22-dataset
ratio ranges from 1.3 (macOS) to 24.9 (clean benchmark) across the four setups.
That is why we compare methods with each other rather than raw MB/s.

**Why the speed results move.** We found three measurement effects:
1. **Writing and reading files inside the stopwatch rewards small output.** On macOS,
   opening a file is expensive, so the method with the smallest output (DeXOR) wins easily.
   Inside a Linux container it is cheap, and the advantage disappears.
2. **The stopwatch is about as slow as the work it measures.** On our machine one
   `System.nanoTime()` call costs 14 ns in Docker (7.6 ns natively) and the clock ticks in
   steps of 41 ns, while compressing one value takes about 20-60 ns. The paper's numbers
   imply about 0.5 microseconds per value, which would fit a server with a slow clock
   (for example a virtual machine). We cannot check this without the authors' machine.
3. **Even the folder matters.** On macOS, decompression is 1.4-1.55 times faster when the
   files go to a temporary folder instead of the project folder, on the same disk, with
   the same code (`scripts/native_location_test.sh`; geomean MB/s, project folder vs
   temporary folder):

| Method | Compression | Decompression |
|---|---|---|
| Gorilla | 54-55 vs 56 | 59 vs 91-92 |
| Chimp | 52-53 vs 54 | 58 vs 90-91 |
| Elf | 60-61 vs 62 | 83 vs 117-119 |
| Elf+ | 61-62 vs 62 | 85 vs 118-122 |
| Camel | 61-64 vs 64-65 | 141-143 vs 187-192 |
| DeXOR | 78-80 vs 80-81 | 125 vs 171-173 |

**Checking that our own results repeat.** We cloned our repository into an empty folder and
ran the whole pipeline from scratch. It finished without errors in about 6 minutes. The
bit counts were identical, and the Docker speeds differed from our first run by a median
of 2-3%. (The macOS speeds did not repeat, which is how we found the folder effect above.)

## Phase 6. Checking that DeXOR is lossless

Our own checker (`harness/src/repro/Verify.java`) runs the authors' encoders and decoders
unchanged and compares every decoded number with the original, bit for bit.

- Gorilla, Chimp, Elf and Elf+ return every value exactly, on all 22 datasets.
- **DeXOR does not, on any dataset.** Between 1.1% (BP) and 32.2% (SSD) of values come back
  very slightly changed, for example 49.4 becomes 49.400000000000006. On AS, PA and PO
  some values are wrong even at the original number of decimal places (4.6%, 0.04% and
  0.31%). It also turns -0.0 into +0.0. The authors' loose check misses all of this.
- The cause: the decoder rebuilds the number with a floating-point calculation that is
  sometimes off by the smallest possible step, and the encoder only checks that the
  result is close.

We tried two fixes:

| Version | Average ACB | Change | Datasets returned exactly |
|---|---|---|---|
| DeXOR as published | 17.822 | | 0 of 22 |
| Patch 0003: the encoder refuses any value the decoder would not rebuild exactly | 25.507 | +43.1% | 22 of 22 |
| Patch 0004: the decoder rebuilds the exact decimal with one division, and the encoder uses the same rule | 17.825 | +0.02% | 22 of 22 |

The naive fix (0003) would wipe out DeXOR's advantage over Elf+. Our fix (0004) keeps the
file format, makes DeXOR exact on all 22 datasets and costs almost nothing: compression is
about 10% slower in our clean benchmark, and decompression speed is unchanged. So the
paper's compression-ratio claim also holds for a truly lossless DeXOR.

**The four datasets that stop early.** This is a mistake in the benchmark code: an empty
value should be skipped, not treated as the end of the file. We kept it in the main runs on
purpose, because the paper's numbers were produced with it; fixing it there would make our
numbers differ from the paper's for a reason unrelated to reproducibility. With the full
files (empty values skipped), DeXOR's ACB changes by at most 0.6 bits (IR 8.01 to 8.62) and
that of the earlier methods by up to 4.0 bits (Gorilla on PM, 32.12 to 28.14), but the
ranking of methods on each of the four datasets stays the same. For Figure 7 the mistake
does not change the conclusion; for Figure 9 it does (Phase 7). Phase 8 fixes it in the
benchmark itself and reruns Figure 7.

## Phase 7. A second experiment: Figures 9 and 10

With Figure 7 done, we looked for a second figure that the authors' code can rerun
unchanged. Figures 9 and 10 qualified, and both measure only compressed size, so they can be
checked exactly:
- **Figure 9** compresses six time-series datasets (AP, BT, BW, CT, DPT, WS) at sampling
  ratios of 20-100%, with the values in time order ("continuous") or shuffled ("random"). The
  authors ship all 60 input files in `datasets/Sample/`.
- **Figure 10** shows DeXOR's ACB on AS, PA and PO for its exception-handler setting rho from
  0 to 20 and for rho -> infinity. The driver reads rho from a `-config` file
  (`DeXOR{rho:5}`) and passes it to both encoder and decoder.

The paper's figures are vector graphics, so instead of reading values off the plot we took
the exact coordinates of every point from the PDF and converted them with the axis ticks
(`scripts/extract_paper_figures.py`). We ran the authors' benchmark once per input folder and
once per rho (`scripts/run_fig9.sh`, `scripts/run_fig10.sh`, under a minute in total), and our
checker on the same files with empty values skipped.

**Figure 9.** All 270 points of Gorilla, Chimp, Elf, Elf+ and Camel equal the paper's to two
decimals. DeXOR matches on 34 of 60 points; the other 26 differ by 0.02-0.88 bits, most on
CT. There the paper shows about 12.15 bits in time order, while the published code gives
11.27-12.07, and 11.33 at 100%, which is the paper's own Table 2 value for the same file.

The odd-looking panels are AP and WS. The benchmark stops at the first empty value, and the
shuffled files have empty values near the top, so it reads only 1, 24, 9, 7 and 4 values of
AP and 386, 24, 331, 4 and 4 values of WS (the time-ordered files: 4,432-30,626 values). The
paper's own numbers show it: at 20% every method except DeXOR is at exactly 64 bits (one
value stored in full), and Gorilla's 56.00 bits at 60% is 504/9. The two effects the paper
reads from these panels (Gorilla worst at 60% shuffled AP, the Elf methods hurt on shuffled WS)
come from these few values. With the whole files every AP and WS curve stays within about one
bit across the ratios. DeXOR has the lowest ACB at 49 of the 60 points (47 of 60 in the
paper's own figure); Camel is lower on DPT in time order, on CT in time order at 20%, and on
shuffled WS at every ratio (10.85 vs 11.50 bits).

**Figure 10.** The shape repeats: ACB drops quickly with rho and then rises slowly, rho = 0
beats rho = 1 on PO, rho -> infinity is worst, and the default rho = 8 is (among) the best
for all three datasets. The level does not: our curve is 0.23 bits below the paper's on AS
and 0.08 bits above it on PA. At rho = 8 our values are exactly the paper's Table 2 (52.28,
57.86, 58.70), but the paper's Figure 10 is not (52.51, 57.77, 58.71). So Figure 10, like
DeXOR's curves in Figure 9, was made with a version of DeXOR that differs from Table 2 and
from the published code. Two smaller points: the figure marks rho = 9 with a vertical line
although the text and the code use 8, and the text says that on PO "rho = 0 outperforms
rho >= 1", while the figure (and our run) show that only rho = 1 is worse than rho = 0.

## Phase 8. Fixing the early stop (patch 0005)

Our checker had already shown the effect of the early stop on ACB, but the speeds still came
from the shortened files. So we fixed the authors' benchmark itself. In
`TableStreamer.next()`, a row with an empty value is now skipped, and the end of the file is
reported only when no rows are left (`patches/0005-skip-empty-values.patch`, build variant
`build-skip`). The authors' code has a commented-out line in `TableStreamer.get()` that
would have turned empty values into 0 (`// fill null`). We skip them instead, because a made-up 0
would change the data being compressed. Both builders call `next()` outside their timed
calls, so the timing is unchanged. We reran Figure 7 with this build in the faithful setup
(Java 8 in Docker, 1 CPU, 10 runs) and compared the two with `scripts/analyze_skip_empty.py`
(`results/fig7/docker-java8-1cpu-skip-empty/analysis/summary.md`).

- **Checks.** The benchmark now reads every non-empty value: AP 95,928, PM 93,662, IR 99,602
  and WS 99,132. The other 18 datasets give exactly the same ACB as before. On the four
  datasets, the ACB equals what our checker computed for the whole files.
- **Sizes.** On the four datasets, ACB changes by between -3.98 bits (Gorilla on PM, 32.12
  to 28.14) and +3.51 bits (Chimp on IR, 43.36 to 46.87). DeXOR changes by at most 0.61 bits
  (IR, 8.01 to 8.62). The ranking of methods by ACB stays the same on all four. Over all 22
  datasets, DeXOR's geomean goes from 17.82 to 17.90 bits and Elf+'s from 27.31 to 27.53. On
  the low-dp datasets, DeXOR is 13.9% below Camel instead of 14.5%.
- **Speeds.** Speeds rose by about 1-4% on the 18 datasets whose input did not change
  (geomean per method, 1.3% to 4.2%), so this is drift between the two sessions, not an
  effect of the patch. Relative to Gorilla, DeXOR stays at 0.49 for compression and goes
  from 1.06 to 1.07 for decompression. DeXOR is the fastest decompressor on 8 of 22 datasets
  instead of 7. The extra one is BP, one of the 18 unchanged datasets, so this too is drift.
- **The paper's claims.** The outcome is the same as in the faithful runs: the three
  compression-ratio claims hold and the five speed claims fail. S4 needs care. Our script
  counts it as holding when DeXOR is the fastest decompressor on the low-dp datasets, and
  there DeXOR and Chimp are within about 1% of each other in every run of both builds.
  So that check can flip between repeated runs: it did for this build in the fresh-clone
  check below. By the paper's own margins (31% ahead of Camel and 41% ahead of Gorilla;
  ours: 7-10%) S4 fails in every run.

So the early stop changes individual cells of Table 2 by up to 4 bits, but not the
conclusions we draw from Figure 7. The main results stay on the faithful build, because
that is the code that produced the paper's numbers.

We then repeated the fresh-clone check with this phase included. The whole pipeline ran
without errors in 476 seconds (about 8 minutes). Every bit count was identical, in all
setups and in the Figure 9 and 10 runs, and the Docker speeds were within a median of
1-4% of the committed runs.

## Communication with the authors

We did not contact the authors. The code and all 22 datasets are public, and we could
answer every question from the code or by measuring. `notes/open_questions.md` lists the
questions and our answers. The only one left open is which machine and storage the
authors used for their speed runs.
