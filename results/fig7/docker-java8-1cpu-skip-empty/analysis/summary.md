# Patch 0005 (empty values skipped): effect on Figure 7

Both setups: the authors' benchmark, Java 8 in Docker with 1 CPU, 10 runs, median per cell.

## Checks

- values read on AP, PM, IR, WS: AP 95,928, PM 93,662, IR 99,602, WS 99,132; non-empty values in the files: AP 95,928, PM 93,662, IR 99,602, WS 99,132
- ACB spread across the 10 runs (max over cells): 0.00 bits
- largest ACB change on the other 18 datasets: 0.00 bits
- largest difference from our checker's whole-file ACB on the four datasets: 0.00 bits

## The four datasets (faithful -> patch 0005)

| dataset | method | values | ACB | comp. MB/s | decomp. MB/s |
|---|---|---|---|---|---|
| AP | Chimp | 10,921 -> 95,928 | 56.76 -> 56.75 | 117.9 -> 131.1 | 159.1 -> 164.1 |
| AP | DeXOR | 10,921 -> 95,928 | 14.87 -> 14.85 | 70.0 -> 82.0 | 170.9 -> 182.2 |
| AP | Elf | 10,921 -> 95,928 | 36.81 -> 36.70 | 108.4 -> 107.9 | 120.1 -> 128.1 |
| AP | Elf+ | 10,921 -> 95,928 | 33.37 -> 33.37 | 108.5 -> 118.3 | 128.0 -> 131.2 |
| AP | Gorilla | 10,921 -> 95,928 | 45.93 -> 45.61 | 128.9 -> 131.4 | 150.6 -> 158.2 |
| IR | Camel | 13,860 -> 99,602 | 11.59 -> 11.60 | 72.0 -> 90.1 | 186.6 -> 204.4 |
| IR | Chimp | 13,860 -> 99,602 | 43.36 -> 46.87 | 141.7 -> 150.9 | 184.6 -> 192.8 |
| IR | DeXOR | 13,860 -> 99,602 | 8.01 -> 8.62 | 132.4 -> 138.6 | 182.8 -> 190.2 |
| IR | Elf | 13,860 -> 99,602 | 18.09 -> 19.34 | 124.0 -> 128.6 | 139.8 -> 147.2 |
| IR | Elf+ | 13,860 -> 99,602 | 14.91 -> 16.20 | 129.1 -> 137.1 | 153.3 -> 156.2 |
| IR | Gorilla | 13,860 -> 99,602 | 39.73 -> 43.17 | 157.5 -> 162.7 | 179.1 -> 180.3 |
| PM | Camel | 4,808 -> 93,662 | 10.79 -> 10.31 | 108.5 -> 109.2 | 155.3 -> 199.8 |
| PM | Chimp | 4,808 -> 93,662 | 33.31 -> 29.38 | 147.8 -> 168.7 | 211.1 -> 237.7 |
| PM | DeXOR | 4,808 -> 93,662 | 7.12 -> 6.98 | 146.6 -> 162.3 | 190.3 -> 214.2 |
| PM | Elf | 4,808 -> 93,662 | 13.12 -> 13.33 | 125.3 -> 145.6 | 144.2 -> 172.3 |
| PM | Elf+ | 4,808 -> 93,662 | 9.70 -> 10.13 | 141.8 -> 151.2 | 151.3 -> 184.9 |
| PM | Gorilla | 4,808 -> 93,662 | 32.12 -> 28.14 | 173.6 -> 202.8 | 197.0 -> 223.8 |
| WS | Camel | 4,828 -> 99,132 | 10.36 -> 10.85 | 112.2 -> 106.8 | 185.5 -> 216.7 |
| WS | Chimp | 4,828 -> 99,132 | 51.94 -> 54.59 | 136.3 -> 144.8 | 150.5 -> 177.2 |
| WS | DeXOR | 4,828 -> 99,132 | 10.35 -> 10.79 | 133.4 -> 135.8 | 160.8 -> 176.3 |
| WS | Elf | 4,828 -> 99,132 | 16.44 -> 17.41 | 117.2 -> 131.2 | 116.4 -> 133.7 |
| WS | Elf+ | 4,828 -> 99,132 | 14.27 -> 14.98 | 125.8 -> 136.9 | 111.9 -> 137.4 |
| WS | Gorilla | 4,828 -> 99,132 | 52.77 -> 55.47 | 138.0 -> 144.4 | 142.1 -> 160.8 |

Fastest method on each of the four datasets (faithful -> patch 0005):

- comp_speed: AP Gorilla -> Gorilla, PM Gorilla -> Gorilla, IR Gorilla -> Gorilla, WS Gorilla -> Chimp
- decomp_speed: AP DeXOR -> DeXOR, PM Chimp -> Chimp, IR Camel -> Camel, WS Camel -> Camel

## Geometric means over the 22 datasets (faithful -> patch 0005)

| metric | method | all 22 | low-dp |
|---|---|---|---|
| acb | Gorilla | 49.09 -> 49.07 | 46.82 -> 46.83 |
| acb | Chimp | 51.18 -> 51.18 | 48.31 -> 48.31 |
| acb | Elf | 29.72 -> 29.91 | 23.18 -> 23.43 |
| acb | Elf+ | 27.31 -> 27.53 | 20.57 -> 20.85 |
| acb | Camel | - | 14.86 -> 14.87 |
| acb | DeXOR | 17.82 -> 17.90 | 12.70 -> 12.80 |
| comp_speed | Gorilla | 132.28 -> 136.22 | 136.23 -> 140.14 |
| comp_speed | Chimp | 130.03 -> 133.55 | 130.69 -> 135.40 |
| comp_speed | Elf | 96.15 -> 98.93 | 97.50 -> 100.41 |
| comp_speed | Elf+ | 101.98 -> 104.99 | 104.13 -> 108.52 |
| comp_speed | Camel | - | 67.45 -> 69.28 |
| comp_speed | DeXOR | 65.29 -> 67.41 | 90.27 -> 93.02 |
| decomp_speed | Gorilla | 149.27 -> 153.53 | 150.73 -> 156.92 |
| decomp_speed | Chimp | 161.68 -> 168.75 | 162.78 -> 172.32 |
| decomp_speed | Elf | 122.18 -> 127.27 | 121.31 -> 126.32 |
| decomp_speed | Elf+ | 125.12 -> 131.06 | 124.54 -> 131.43 |
| decomp_speed | Camel | - | 148.81 -> 159.54 |
| decomp_speed | DeXOR | 158.03 -> 164.27 | 162.60 -> 170.61 |

Speed change on the other 18 datasets, whose input is unchanged (patch 0005 / faithful, geometric mean over the 18): this is the drift between the two sessions.

- comp_speed: Gorilla 1.022, Chimp 1.013, Elf 1.019, Elf+ 1.019, Camel 1.017, DeXOR 1.021
- decomp_speed: Gorilla 1.017, Chimp 1.033, Elf 1.026, Elf+ 1.032, Camel 1.042, DeXOR 1.030

DeXOR's speed as a multiple of Gorilla's (compression / decompression): faithful 0.49 / 1.06; patch 0005 0.49 / 1.07

## The paper's claims

| id | claim | faithful | patch 0005 |
|---|---|---|---|
| A1 | DeXOR has the lowest ACB geomean over all 22 datasets | holds (DeXOR 17.82 vs best baseline Elf+ 27.31; 10/10 runs) | holds (DeXOR 17.90 vs best baseline Elf+ 27.53; 10/10 runs) |
| A2 | DeXOR has the lowest ACB geomean on the low-dp datasets (~15% below the best rival, Camel) | holds (DeXOR 12.70 vs Camel 14.86 (14.5% lower); 10/10 runs) | holds (DeXOR 12.80 vs Camel 14.87 (13.9% lower); 10/10 runs) |
| A3 | DeXOR has the best ACB on every dataset except DPT, SUK, EVC (Camel, by <= 2 bits) | holds (DeXOR not best on: DPT (best Camel, +1.13 bits), SUK (best Camel, +1.41 bits), EVC (best Camel, +0.28 bits); 10/10 runs) | holds (DeXOR not best on: DPT (best Camel, +1.13 bits), SUK (best Camel, +1.41 bits), EVC (best Camel, +0.28 bits); 10/10 runs) |
| S1 | Compression speed: DeXOR within 5% of the fastest baseline (full geomean) | fails (DeXOR 65.29 vs Gorilla 132.28 MB/s (-50.6%); 0/10 runs) | fails (DeXOR 67.41 vs Gorilla 136.22 MB/s (-50.5%); 0/10 runs) |
| S2 | Compression speed, low-dp: DeXOR outruns Elf+ by ~21% and Camel by ~4.7x | fails (vs Elf+ -13.3%, vs Camel x1.34; 1/10 runs) | fails (vs Elf+ -14.3%, vs Camel x1.34; 1/10 runs) |
| S3 | Decompression speed: DeXOR fastest, ~20% above the best rival (full geomean) | fails (DeXOR 158.03 vs Chimp 161.68 MB/s (-2.3%); 2/10 runs) | fails (DeXOR 164.27 vs Chimp 168.75 MB/s (-2.7%); 1/10 runs) |
| S4 | Decompression speed, low-dp: DeXOR beats Camel by ~31% and Gorilla by ~41% | fails (vs Camel +9.3%, vs Gorilla +7.9%; 4/10 runs) | fails (vs Camel +6.9%, vs Gorilla +8.7%; 2/10 runs) |
| S5 | Decompression speed: DeXOR is fastest on 13 of 22 datasets | fails (7/22; 0/10 runs) | fails (8/22; 0/10 runs) |
