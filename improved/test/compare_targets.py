"""For a reader who holds the authors' records: compare out/results.tsv with the printed numbers in test/targets.tsv.
python3 test/compare_targets.py <results.tsv>
Match rule (log/frozen.txt): within 4 percent and the same direction, and rounding to the printed digits.
On made-up records the comparison means nothing, and the script says so."""
import csv
import math
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
res = {r["quantity"]: r["value"] for r in csv.DictReader(open(sys.argv[1]), delimiter="\t")}
if "note" in res:
    print("results come from made-up records: no comparison is meaningful; printed for layout only")
for t in csv.DictReader(open(os.path.join(here, "targets.tsv")), delimiter="\t"):
    q, printed = t["quantity"], t["printed"]
    got = float(res[q]) if q in res else math.nan
    if printed.startswith("<"):
        ok = got < float(printed[1:])
    else:
        want = float(printed)
        dec = len(printed.split(".")[1]) if "." in printed else 0
        ok = abs(got - want) <= 0.04 * abs(want) and math.copysign(1, got) == math.copysign(1, want) and round(got, dec) == want
    print(f"{q}\tours {got:.4f}\tprinted {printed}\t{'match' if ok else 'miss'}\t{t['place']}")
