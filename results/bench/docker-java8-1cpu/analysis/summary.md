# Figure 7 / Table 2 reproduction: `bench-docker-java8-1cpu`

- runs: 50; ACB spread across runs (max over cells): 0.00 bits
- ACB cells matching the paper exactly (to 0.01): 123 / 123
- datasets where the fastest method agrees with the paper: compression 5/22, decompression 3/22
- median run-to-run CV of speeds: compression 7.6%, decompression 7.7%

## Geometric means (paper -> ours)

| metric | method | full: paper | full: ours | low-dp: paper | low-dp: ours |
|---|---|---|---|---|---|
| acb | Gorilla | 49.09 | 49.09 | 46.82 | 46.82 |
| acb | Chimp | 51.18 | 51.18 | 48.31 | 48.31 |
| acb | Elf | 29.72 | 29.72 | 23.18 | 23.18 |
| acb | Elf+ | 27.31 | 27.31 | 20.57 | 20.57 |
| acb | Camel | nan | nan | 14.86 | 14.86 |
| acb | DeXOR | 17.82 | 17.82 | 12.7 | 12.7 |
| comp_speed | Gorilla | 13.94 | 347.69 | 14.95 | 379.86 |
| comp_speed | Chimp | 15.69 | 332.31 | 17.47 | 350.4 |
| comp_speed | Elf | 10.93 | 190.77 | 13.53 | 206.56 |
| comp_speed | Elf+ | 15.14 | 176.71 | 19.92 | 216.59 |
| comp_speed | Camel | nan | nan | 4.23 | 183.41 |
| comp_speed | DeXOR | 14.94 | 128.75 | 24.05 | 213.88 |
| decomp_speed | Gorilla | 41.39 | 502.78 | 44.82 | 565.41 |
| decomp_speed | Chimp | 44.41 | 617.84 | 44.21 | 704.77 |
| decomp_speed | Elf | 31.86 | 385.88 | 30.97 | 423.37 |
| decomp_speed | Elf+ | 25.9 | 341.99 | 33.11 | 417.19 |
| decomp_speed | Camel | nan | nan | 48.28 | 729.86 |
| decomp_speed | DeXOR | 53.12 | 607.18 | 63.29 | 688.81 |

## Spearman rank correlation of per-dataset speed, paper vs ours

| method | compression | decompression |
|---|---|---|
| Gorilla | 0.33 | 0.47 |
| Chimp | -0.02 | 0.35 |
| Elf | -0.02 | 0.30 |
| Elf+ | -0.04 | -0.08 |
| Camel | -0.01 | 0.38 |
| DeXOR | 0.66 | -0.10 |

## Claims

| id | claim | source | value | holds | runs holding |
|---|---|---|---|---|---|
| A1 | DeXOR has the lowest ACB geomean over all 22 datasets | paper Table 2 | DeXOR 17.82 vs best baseline Elf+ 27.31 | yes | - |
| A2 | DeXOR has the lowest ACB geomean on the low-dp datasets (~15% below the best rival, Camel) | paper Table 2 | DeXOR 12.70 vs Camel 14.86 (14.5% lower) | yes | - |
| A3 | DeXOR has the best ACB on every dataset except DPT, SUK, EVC (Camel, by <= 2 bits) | paper Table 2 | DeXOR not best on: DPT (best Camel, +1.13 bits), SUK (best Camel, +1.41 bits), EVC (best Camel, +0.28 bits) | yes | - |
| S1 | Compression speed: DeXOR within 5% of the fastest baseline (full geomean) | paper Table 2 | DeXOR 14.94 vs Chimp 15.69 MB/s (-4.8%) | yes | - |
| S2 | Compression speed, low-dp: DeXOR outruns Elf+ by ~21% and Camel by ~4.7x | paper Table 2 | vs Elf+ +20.7%, vs Camel x5.68 | yes | - |
| S3 | Decompression speed: DeXOR fastest, ~20% above the best rival (full geomean) | paper Table 2 | DeXOR 53.12 vs Chimp 44.41 MB/s (+19.6%) | yes | - |
| S4 | Decompression speed, low-dp: DeXOR beats Camel by ~31% and Gorilla by ~41% | paper Table 2 | vs Camel +31.1%, vs Gorilla +41.2% | yes | - |
| S5 | Decompression speed: DeXOR is fastest on 13 of 22 datasets | paper Table 2 | 13/22 | yes | - |
| A1 | DeXOR has the lowest ACB geomean over all 22 datasets | ours median (50 runs) | DeXOR 17.82 vs best baseline Elf+ 27.31 | yes | 50/50 |
| A2 | DeXOR has the lowest ACB geomean on the low-dp datasets (~15% below the best rival, Camel) | ours median (50 runs) | DeXOR 12.70 vs Camel 14.86 (14.5% lower) | yes | 50/50 |
| A3 | DeXOR has the best ACB on every dataset except DPT, SUK, EVC (Camel, by <= 2 bits) | ours median (50 runs) | DeXOR not best on: DPT (best Camel, +1.13 bits), SUK (best Camel, +1.41 bits), EVC (best Camel, +0.28 bits) | yes | 50/50 |
| S1 | Compression speed: DeXOR within 5% of the fastest baseline (full geomean) | ours median (50 runs) | DeXOR 128.75 vs Gorilla 347.69 MB/s (-63.0%) | NO | 0/50 |
| S2 | Compression speed, low-dp: DeXOR outruns Elf+ by ~21% and Camel by ~4.7x | ours median (50 runs) | vs Elf+ -1.2%, vs Camel x1.17 | NO | 15/50 |
| S3 | Decompression speed: DeXOR fastest, ~20% above the best rival (full geomean) | ours median (50 runs) | DeXOR 607.18 vs Chimp 617.84 MB/s (-1.7%) | NO | 6/50 |
| S4 | Decompression speed, low-dp: DeXOR beats Camel by ~31% and Gorilla by ~41% | ours median (50 runs) | vs Camel -5.6%, vs Gorilla +21.8% | NO | 0/50 |
| S5 | Decompression speed: DeXOR is fastest on 13 of 22 datasets | ours median (50 runs) | 4/22 | NO | 0/50 |
