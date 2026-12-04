# Exactness of DeXOR and the cost of fixing it

## Upstream code, data as the authors' harness reads it

- Gorilla, Chimp, Elf, Elf+: values not bit-exact, max over datasets = 0.00%
- DeXOR: not bit-exact on 22 of 22 datasets, 1.1% to 32.2% of values; not even equal after rounding to the original decimals on AS (4.57%), PA (0.04%), PO (0.31%)

## DeXOR variants (ACB, bits per value; geomean over 22 datasets)

| variant | geomean ACB | change | datasets bit-exact |
|---|---|---|---|
| upstream | 17.822 | | 0/22 |
| 0003 strict encoder check | 25.507 | +43.1% | 22/22 |
| 0004 exact-decimal decoder | 17.825 | +0.02% | 22/22 |

Full files (empty values skipped): upstream geomean ACB 17.899, 0004 17.903, 0004 bit-exact on 22/22.

## Speed of 0004 vs upstream (clean benchmark, Java 8, 1 CPU; mean of 3 alternating rounds of geomean-of-medians)

| variant | compression MB/s | decompression MB/s |
|---|---|---|
| exact | 116.7 | 614.4 |
| orig | 129.9 | 604.7 |

Ratio 0004/upstream: compression 0.898, decompression 1.016. Round-to-round range: compression 111-134, decompression 568-645 MB/s.

## Truncated vs full files (datasets with empty values)

| dataset | method | rows read by harness | rows in file | ACB harness | ACB full |
|---|---|---|---|---|---|
| AP | Gorilla | 10921 | 95928 | 45.93 | 45.61 |
| AP | Chimp | 10921 | 95928 | 56.76 | 56.75 |
| AP | Elf | 10921 | 95928 | 36.81 | 36.70 |
| AP | ElfPlus | 10921 | 95928 | 33.37 | 33.37 |
| AP | Camel | 10921 | 95928 | fails | fails |
| AP | DeXOR | 10921 | 95928 | 14.87 | 14.85 |
| IR | Gorilla | 13860 | 99602 | 39.73 | 43.17 |
| IR | Chimp | 13860 | 99602 | 43.36 | 46.87 |
| IR | Elf | 13860 | 99602 | 18.09 | 19.34 |
| IR | ElfPlus | 13860 | 99602 | 14.91 | 16.20 |
| IR | Camel | 13860 | 99602 | 11.59 | 11.60 |
| IR | DeXOR | 13860 | 99602 | 8.01 | 8.62 |
| PM | Gorilla | 4808 | 93662 | 32.12 | 28.14 |
| PM | Chimp | 4808 | 93662 | 33.31 | 29.38 |
| PM | Elf | 4808 | 93662 | 13.12 | 13.33 |
| PM | ElfPlus | 4808 | 93662 | 9.70 | 10.13 |
| PM | Camel | 4808 | 93662 | 10.79 | 10.31 |
| PM | DeXOR | 4808 | 93662 | 7.12 | 6.98 |
| WS | Gorilla | 4828 | 99132 | 52.77 | 55.47 |
| WS | Chimp | 4828 | 99132 | 51.94 | 54.59 |
| WS | Elf | 4828 | 99132 | 16.44 | 17.41 |
| WS | ElfPlus | 4828 | 99132 | 14.27 | 14.98 |
| WS | Camel | 4828 | 99132 | 10.36 | 10.85 |
| WS | DeXOR | 4828 | 99132 | 10.35 | 10.79 |
