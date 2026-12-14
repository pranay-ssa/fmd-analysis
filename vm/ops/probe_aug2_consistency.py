"""Probe: is the published trainaug2 table consistent with its own meta.json?

Read-only. Prints the table's md5, split counts, per-column totals, the meta's
declared counts, and every disagreement. Also counts all-zero rows.
"""
import csv
import hashlib
import json
import os
import sys

D = "/data/FMD_Data_26082026/frozen_data_20261117/splits/frozendata_split_lp10_70_15_15_trainaug2"
TABLE = os.path.join(D, "labels_10.csv")
META = os.path.join(D, "meta.json")


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    print("table md5", md5(TABLE))
    with open(TABLE, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    meta = json.loads(open(META, encoding="utf-8").read())
    cols = meta["columns"]
    print("rows", len(rows), "| columns", len(cols))
    splits = {}
    for s in ("train", "val", "test"):
        splits[s] = sum(1 for r in rows if r["split"] == s)
    print("split counts", splits, "| meta", meta["split_counts"])
    bad = 0
    for c in cols:
        total = sum(int(r[c]) for r in rows)
        want = meta["class_totals"].get(c)
        flag = "" if total == want else "   <-- MISMATCH"
        if total != want:
            bad += 1
        print(f"  {c:8s} table {total:6d}  meta {want:6d}{flag}")
    allzero = sum(1 for r in rows
                  if all(r[c].strip() in ("0", "", "0.0") for c in cols))
    print("all-zero rows", allzero)
    print("disagreements", bad,
          "| split ok", splits == meta["split_counts"])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print("ERROR", type(exc).__name__, exc)
        sys.exit(1)
