# Questions the paper leaves open, and how we answered them

We did not contact the authors. The code (github.com/SuDIS-ZJU/DeXOR, commit `06128b3`)
and all 22 datasets behind Table 2 are public, so we could answer each gap ourselves,
either from the code or by measuring. Only the first part of question 2 (the authors'
machine and storage) and question 6 (which version of DeXOR produced Figures 9 and 10)
cannot be settled without the authors.

| # | Open question | How we answered it | Where |
|---|---|---|---|
| 1 | How many runs is each speed cell of Table 2 based on, and is it the mean or the median? Fig. 8 says "mean over 10 runs"; Table 2 says nothing. | We ran 10 fresh-JVM runs per setup, like Fig. 8, and report the median per cell. We also checked every claim on each single run, so the conclusions do not depend on how runs are aggregated. | `journey_log.md` Phase 5 |
| 2 | Where were the speed runs done: inside the `start.sh` container with `--cpus=1`, on a VM, and where were the compressed files written? | Not answerable from the paper. `StreamWriter` and `StreamReader` open the file every 1 KB inside the timed calls, and `System.nanoTime()` is called around every value. Both costs depend on the machine. We bracketed the unknown with four setups: Docker Java 8 with 1 CPU, native macOS, I/O outside the timer, and a clean benchmark. We also measured the timer's cost. | `journey_log.md` Phase 5 |
| 3 | Which datasets are "low-dp"? Table 2's caption says dp ≤ 7 (dp = p - q + 1, the number of meaningful decimal digits), yet FP (dp 3) and AP (dp 7, both from the paper's Fig. 4) are missing from the top row of Fig. 7, and by our own count so is BM (at most 7 meaningful digits). | We recomputed the paper's geomean columns from its own per-dataset numbers. They match only when the group is the 13 datasets where Camel works. | `journey_log.md` Phase 4 |
| 4 | Is it intended that Table 2 (and Fig. 9) uses only part of AP, PM, IR and WS? | These four CSVs contain empty values. `CompBuilder` treats the parse error as end of file, so it reads only the first 5–14% of each. We kept this behaviour for the faithful runs. Patch 0005 makes the benchmark skip empty values instead. Rerunning Figure 7 with it changes the ACB of these four datasets by up to 4 bits, but the ranking by ACB stays the same, and so do our conclusions about the paper's claims. In Fig. 9 the effect is much larger: the shuffled AP and WS files are read for only 1-386 values. | `journey_log.md` Phases 4, 6, 7 and 8 |
| 5 | Is DeXOR bit-exact? | No. On every dataset 1–32% of values come back 1 ulp away (e.g. 49.4 → 49.400000000000006), and −0.0 comes back as +0.0. The harness check is loose enough to miss this. Patch 0004 rebuilds the value as one correctly rounded division and makes DeXOR bit-exact on all 22 datasets. ACB rises by 0.02%. | `journey_log.md` Phase 6 |
| 6 | Which version of DeXOR produced Figures 9 and 10? | Not answerable from the paper. With the published code, all 270 baseline points of Fig. 9 match, but 26 of 60 DeXOR points differ (by up to 0.88 bits on CT), and our Fig. 10 curve is 0.23 bits lower than the paper's on AS and 0.08 bits higher on PA. Our values at rho = 8 equal Table 2; the paper's Fig. 10, and its Fig. 9 at 100% on CT and DPT, do not. | `journey_log.md` Phase 7 |

Smaller points we found and worked around:

- The README build (`mvn clean install`) fails. `TsfileTestBuilder.java` needs the TsFile
  dependency, which is commented out in `pom.xml`, and `Main.java` imports it. Patch
  0001 removes the class.
- The Dockerfile's base image `openjdk:8-jdk-slim` is no longer on Docker Hub. We use
  `maven:3.9.9-eclipse-temurin-8`, pinned by digest.
- The axis of Fig. 8 says "x10^4 MB/s", but the numbers are bytes per millisecond
  (Table 2 = those numbers / 1000).
- Fig. 10 marks rho = 9 with a vertical line, but the text and the code's default use 8.
- The text says that on PO "rho = 0 outperforms rho >= 1"; the figure and our run show that
  only rho = 1 is worse than rho = 0.
