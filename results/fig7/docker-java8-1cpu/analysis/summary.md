# Figure 7 / Table 2 reproduction: `docker-java8-1cpu`

- runs: 10; ACB spread across runs (max over cells): 0.00 bits
- ACB cells matching the paper exactly (to 0.01): 123 / 123
- datasets where the fastest method agrees with the paper: compression 4/22, decompression 10/22
- median run-to-run CV of speeds: compression 6.4%, decompression 7.9%

## Geometric means (paper -> ours)

| metric | method | full: paper | full: ours | low-dp: paper | low-dp: ours |
|---|---|---|---|---|---|
| acb | Gorilla | 49.09 | 49.09 | 46.82 | 46.82 |
| acb | Chimp | 51.18 | 51.18 | 48.31 | 48.31 |
| acb | Elf | 29.72 | 29.72 | 23.18 | 23.18 |
| acb | Elf+ | 27.31 | 27.31 | 20.57 | 20.57 |
| acb | Camel | nan | nan | 14.86 | 14.86 |
| acb | DeXOR | 17.82 | 17.82 | 12.7 | 12.7 |
| comp_speed | Gorilla | 13.94 | 132.28 | 14.95 | 136.23 |
| comp_speed | Chimp | 15.69 | 130.03 | 17.47 | 130.69 |
| comp_speed | Elf | 10.93 | 96.15 | 13.53 | 97.5 |
| comp_speed | Elf+ | 15.14 | 101.98 | 19.92 | 104.13 |
| comp_speed | Camel | nan | nan | 4.23 | 67.45 |
| comp_speed | DeXOR | 14.94 | 65.29 | 24.05 | 90.27 |
| decomp_speed | Gorilla | 41.39 | 149.27 | 44.82 | 150.73 |
| decomp_speed | Chimp | 44.41 | 161.68 | 44.21 | 162.78 |
| decomp_speed | Elf | 31.86 | 122.18 | 30.97 | 121.31 |
| decomp_speed | Elf+ | 25.9 | 125.12 | 33.11 | 124.54 |
| decomp_speed | Camel | nan | nan | 48.28 | 148.81 |
| decomp_speed | DeXOR | 53.12 | 158.03 | 63.29 | 162.6 |

## Spearman rank correlation of per-dataset speed, paper vs ours

| method | compression | decompression |
|---|---|---|
| Gorilla | 0.33 | 0.25 |
| Chimp | 0.33 | 0.31 |
| Elf | 0.44 | 0.34 |
| Elf+ | 0.53 | 0.20 |
| Camel | 0.12 | 0.24 |
| DeXOR | 0.67 | 0.15 |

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
| A1 | DeXOR has the lowest ACB geomean over all 22 datasets | ours median (10 runs) | DeXOR 17.82 vs best baseline Elf+ 27.31 | yes | 10/10 |
| A2 | DeXOR has the lowest ACB geomean on the low-dp datasets (~15% below the best rival, Camel) | ours median (10 runs) | DeXOR 12.70 vs Camel 14.86 (14.5% lower) | yes | 10/10 |
| A3 | DeXOR has the best ACB on every dataset except DPT, SUK, EVC (Camel, by <= 2 bits) | ours median (10 runs) | DeXOR not best on: DPT (best Camel, +1.13 bits), SUK (best Camel, +1.41 bits), EVC (best Camel, +0.28 bits) | yes | 10/10 |
| S1 | Compression speed: DeXOR within 5% of the fastest baseline (full geomean) | ours median (10 runs) | DeXOR 65.29 vs Gorilla 132.28 MB/s (-50.6%) | NO | 0/10 |
| S2 | Compression speed, low-dp: DeXOR outruns Elf+ by ~21% and Camel by ~4.7x | ours median (10 runs) | vs Elf+ -13.3%, vs Camel x1.34 | NO | 1/10 |
| S3 | Decompression speed: DeXOR fastest, ~20% above the best rival (full geomean) | ours median (10 runs) | DeXOR 158.03 vs Chimp 161.68 MB/s (-2.3%) | NO | 2/10 |
| S4 | Decompression speed, low-dp: DeXOR beats Camel by ~31% and Gorilla by ~41% | ours median (10 runs) | vs Camel +9.3%, vs Gorilla +7.9% | NO | 4/10 |
| S5 | Decompression speed: DeXOR is fastest on 13 of 22 datasets | ours median (10 runs) | 7/22 | NO | 0/10 |
