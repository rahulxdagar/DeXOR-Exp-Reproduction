# Draft email to the DeXOR authors

To: corresponding author of "DeXOR: Enabling XOR in Decimal Space for Streaming Lossless
Compression of Floating-point Data" (PVLDB 19(5)); cc the other authors if addresses are listed
Subject: Reproducing Figure 7 of DeXOR (PVLDB 19(5)): a few questions about the speed setup

---

Dear authors,

We are graduate students at the University of Ottawa. For a course on data management
(CSI5137) we are reproducing Figure 7 / Table 2 of your DeXOR paper with the code at
github.com/SuDIS-ZJU/DeXOR (commit 06128b3). Thank you for publishing the code and all 22
datasets; this made the reproduction possible.

The compression ratio results reproduce exactly. All 123 ACB cells of Table 2 come out
identical, and DeXOR's advantage over Elf+ and Camel holds. The speed results depend
strongly on the environment, and we would like to make sure we have understood your setup
correctly:

1. **Runs and aggregation.** How many runs is each speed cell in Table 2 based on, and is it
   the mean or the median? (Fig. 8 says "mean over 10 runs"; Table 2 does not say.)
2. **Environment for the speed runs.** Did you run them inside the Docker container from
   `start.sh` with `--cpus=1`, and where were the compressed files written: inside the
   container, a mounted host directory, or network storage? Was the server a virtual machine?
   We ask because `StreamWriter` and `StreamReader` open the file every 1 KB inside the timed
   `encode()` and `decode()` calls, and `System.nanoTime()` is called around every value. Both
   costs vary a lot between machines. With the files on a macOS file system DeXOR is the
   fastest by a wide margin; with them inside a Linux container, Gorilla and Chimp compress
   about twice as fast as DeXOR, and decompression is roughly a tie with Chimp.
3. **Which datasets are "low-dp".** The 13 datasets in the top row of Fig. 7 are exactly
   those where Camel works. FP (dp 3) and AP (dp 7) are not among them, although the caption
   says dp <= 7. Is the criterion Camel's limit of 4 decimal places?
4. **Empty values.** Four CSV files contain empty values (AP, PM, IR, WS). `CompBuilder`
   treats the parse error as the end of the file, so Table 2 uses only the first 5-14% of
   these files. Is this intended? On the full files the ranking does not change.
5. **Bit-exactness.** The encoder accepts the decimal path when `|alpha + beta*10^q - v| < 10^q`,
   and the decoder returns the floating-point sum `alpha + beta*10^q`. On every dataset
   1-32% of values come back 1 ulp away from the original (e.g. 49.4 -> 49.400000000000006),
   and -0.0 comes back as +0.0. The harness check (`|v - decoded| < 10^-dp`) does not flag
   these values. We found that rebuilding the value as one correctly rounded division,
   `(prefix*10^delta + beta) / 10^-q`, and letting the encoder use the same rule, makes DeXOR
   bit-exact on all 22 datasets. ACB rises by 0.02%, decompression speed is unchanged, and
   compression is about 10% slower in our benchmark.
   Would you be interested in this as a pull request?

Two smaller points, in case they are useful:

- The README build (`mvn clean install`) fails: `TsfileTestBuilder.java` needs the TsFile
  dependency, which is commented out in `pom.xml`, and `Main.java` imports it. Also, the
  Dockerfile's base image `openjdk:8-jdk-slim` is no longer on Docker Hub
  (`eclipse-temurin:8` works).
- The axis of Fig. 8 says "x10^4 MB/s", but the numbers there seem to be bytes per
  millisecond (Table 2 = those numbers / 1000).

Our scripts, patches and raw results are at: <REPO LINK>

Thank you for your time. Any answer, even a short one, would help us a lot.

Best regards,
Rahul Rahul and Prabhjot Singh
University of Ottawa, CSI5137 (Fall 2026)
