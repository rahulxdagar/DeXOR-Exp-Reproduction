"""Profile the 22 datasets used in DeXOR's Table 2 / Figure 7.

For each CSV this reports:
  rows_in_file   number of data rows (header excluded)
  empty_rows     rows whose value field is empty (missing readings)
  rows_used      rows the authors' harness actually compresses: it stops at the
                 first row that Double.parseDouble cannot parse, because
                 CompBuilder treats any exception as end-of-file
  dp_*           data precision dp = p - q + 1 as defined in Section 4.1 of the
                 paper (p = highest non-zero decimal position, q = lowest one),
                 computed on the rows the harness uses
  dec_places_max largest number of digits after the decimal point

Usage: python scripts/dataset_stats.py <datasets_dir> <out_csv>
"""
import csv
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np


def precision(s: str):
    """Return (dp, decimal_places) for a decimal string, or None if not a finite number."""
    try:
        d = Decimal(s.strip())
    except InvalidOperation:
        return None
    if not d.is_finite():
        return None
    decimals = max(0, -d.as_tuple().exponent) if "." in s else 0
    if d == 0:
        return 1, decimals
    t = d.normalize().as_tuple()  # strips trailing zeros
    q = t.exponent  # position of the lowest non-zero digit
    p = q + len(t.digits) - 1  # position of the highest non-zero digit
    return p - q + 1, decimals


def main(src: str, out: str) -> None:
    meta = {r["file"]: r for r in csv.DictReader(open(Path(__file__).parent.parent / "data" / "datasets.csv"))}
    rows = []
    for file, m in meta.items():
        path = Path(src) / f"{file}.csv"
        values = [line.rstrip("\n").split(",")[1] if "," in line else "" for line in open(path)][1:]
        empty = sum(1 for v in values if v.strip() == "")
        used = 0
        for v in values:
            try:
                float(v)
            except ValueError:
                break
            used += 1
        prec = [precision(v) for v in values[:used]]
        dp = np.array([p[0] for p in prec if p])
        dec = np.array([p[1] for p in prec if p])
        rows.append(
            dict(
                abbr=m["abbr"], file=file, kind=m["kind"], camel_ok=m["camel_ok"],
                rows_in_file=len(values), empty_rows=empty, rows_used=used,
                used_pct=round(100 * used / len(values), 1),
                dp_mean=round(dp.mean(), 2), dp_median=float(np.median(dp)), dp_max=int(dp.max()),
                dec_places_max=int(dec.max()),
            )
        )
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
