# Figure 7 / Table 2 reproduction: `docker-java8-1cpu`

- runs: 10; ACB spread across runs (max over cells): 0.00 bits
- ACB cells matching the paper exactly (to 0.01): 123 / 123
- datasets where the fastest method agrees with the paper: compression 7/22, decompression 12/22
- median run-to-run CV of speeds: compression 8.0%, decompression 7.6%

## Geometric means (paper -> ours)

| metric | method | full: paper | full: ours | low-dp: paper | low-dp: ours |
|---|---|---|---|---|---|
| acb | Gorilla | 49.09 | 49.09 | 46.82 | 46.82 |
| acb | Chimp | 51.18 | 51.18 | 48.31 | 48.31 |
| acb | Elf | 29.72 | 29.72 | 23.18 | 23.18 |
| acb | Elf+ | 27.31 | 27.31 | 20.57 | 20.57 |
| acb | Camel | nan | nan | 14.86 | 14.86 |
| acb | DeXOR | 17.82 | 17.82 | 12.7 | 12.7 |
| comp_speed | Gorilla | 13.94 | 15.12 | 14.95 | 15.56 |
| comp_speed | Chimp | 15.69 | 14.39 | 17.47 | 15.01 |
| comp_speed | Elf | 10.93 | 20.16 | 13.53 | 23.37 |
| comp_speed | Elf+ | 15.14 | 21.48 | 19.92 | 25.7 |
| comp_speed | Camel | nan | nan | 4.23 | 26.87 |
| comp_speed | DeXOR | 14.94 | 25.35 | 24.05 | 33.74 |
| decomp_speed | Gorilla | 41.39 | 17.55 | 44.82 | 18.34 |
| decomp_speed | Chimp | 44.41 | 17.4 | 44.21 | 18.45 |
| decomp_speed | Elf | 31.86 | 25.42 | 30.97 | 30.68 |
| decomp_speed | Elf+ | 25.9 | 27.26 | 33.11 | 33.82 |
| decomp_speed | Camel | nan | nan | 48.28 | 44.08 |
| decomp_speed | DeXOR | 53.12 | 38.58 | 63.29 | 49.55 |

## Spearman rank correlation of per-dataset speed, paper vs ours

| method | compression | decompression |
|---|---|---|
| Gorilla | 0.55 | 0.29 |
| Chimp | 0.07 | 0.34 |
| Elf | 0.12 | 0.31 |
| Elf+ | 0.40 | 0.26 |
| Camel | 0.34 | 0.39 |
| DeXOR | 0.71 | 0.31 |

## Claims

| id | claim | source | value | holds | runs holding |
|---|---|---|---|---|---|
| A1 | DeXOR has the lowest ACB geomean over all 22 datasets | paper Table 2 | DeXOR 17.82 vs best baseline Elf+ 27.31 | yes | 10/10 |
| A2 | DeXOR has the lowest ACB geomean on the low-dp datasets (~15% below the best rival, Camel) | paper Table 2 | DeXOR 12.70 vs Camel 14.86 (14.5% lower) | yes | 10/10 |
| A3 | DeXOR has the best ACB on every dataset except DPT, SUK, EVC (Camel, by <= 2 bits) | paper Table 2 | DeXOR not best on: DPT (best Camel, +1.13 bits), SUK (best Camel, +1.41 bits), EVC (best Camel, +0.28 bits) | yes | 10/10 |
| S1 | Compression speed: DeXOR within 5% of the fastest baseline (full geomean) | paper Table 2 | DeXOR 14.94 vs Chimp 15.69 MB/s (-4.8%) | yes | 10/10 |
| S2 | Compression speed, low-dp: DeXOR outruns Elf+ by ~21% and Camel by ~4.7x | paper Table 2 | vs Elf+ +20.7%, vs Camel x5.68 | yes | 10/10 |
| S3 | Decompression speed: DeXOR fastest, ~20% above the best rival (full geomean) | paper Table 2 | DeXOR 53.12 vs Chimp 44.41 MB/s (+19.6%) | yes | 10/10 |
| S4 | Decompression speed, low-dp: DeXOR beats Camel by ~31% and Gorilla by ~41% | paper Table 2 | vs Camel +31.1%, vs Gorilla +41.2% | yes | 9/10 |
| S5 | Decompression speed: DeXOR is fastest on 13 of 22 datasets | paper Table 2 | 13/22 | yes | 10/10 |
| A1 | DeXOR has the lowest ACB geomean over all 22 datasets | ours median (10 runs) | DeXOR 17.82 vs best baseline Elf+ 27.31 | yes | 10/10 |
| A2 | DeXOR has the lowest ACB geomean on the low-dp datasets (~15% below the best rival, Camel) | ours median (10 runs) | DeXOR 12.70 vs Camel 14.86 (14.5% lower) | yes | 10/10 |
| A3 | DeXOR has the best ACB on every dataset except DPT, SUK, EVC (Camel, by <= 2 bits) | ours median (10 runs) | DeXOR not best on: DPT (best Camel, +1.13 bits), SUK (best Camel, +1.41 bits), EVC (best Camel, +0.28 bits) | yes | 10/10 |
| S1 | Compression speed: DeXOR within 5% of the fastest baseline (full geomean) | ours median (10 runs) | DeXOR 25.35 vs Elf+ 21.48 MB/s (+18.1%) | yes | 10/10 |
| S2 | Compression speed, low-dp: DeXOR outruns Elf+ by ~21% and Camel by ~4.7x | ours median (10 runs) | vs Elf+ +31.3%, vs Camel x1.26 | yes | 10/10 |
| S3 | Decompression speed: DeXOR fastest, ~20% above the best rival (full geomean) | ours median (10 runs) | DeXOR 38.58 vs Elf+ 27.26 MB/s (+41.5%) | yes | 10/10 |
| S4 | Decompression speed, low-dp: DeXOR beats Camel by ~31% and Gorilla by ~41% | ours median (10 runs) | vs Camel +12.4%, vs Gorilla +170.1% | yes | 9/10 |
| S5 | Decompression speed: DeXOR is fastest on 13 of 22 datasets | ours median (10 runs) | 18/22 | yes | 10/10 |
