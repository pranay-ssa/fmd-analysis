"""Probe: are the 150 dropped Dirty Camera cells explained by the standalone rule?

For every picture where the frozen table says P2_DC 0 and the augmented table's
frozen part says 1, print the frozen row's other tags. If those rows carry
P1_MPP, P1_PPM, P1_COC or P2_FOV, the frozen file follows the 10 December
standalone rule and the other two files are pre-ruling. If not, the frozen file
lost cells it should have kept.
Also counts all-zero rows in the frozen table.
"""
import csv
import json

S = "/data/FMD_Data_26082026/frozen_data_20261117/splits"
LP = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
      "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]
STANDALONE = ["P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"]

fz = list(csv.DictReader(open(f"{S}/frozendata_split_lp10_70_15_15/labels_10.csv", newline="",
                               encoding="utf-8")))
aug = [r for r in csv.DictReader(open(f"{S}/frozendata_split_lp10_70_15_15_trainaug2/labels_10.csv",
                                      newline="", encoding="utf-8"))
       if not r["image_path"].startswith("augmented")]

fmap = {r["md5"]: r for r in fz}
amap = {r["md5"]: r for r in aug}
dropped = [m for m in fmap if fmap[m]["P2_DC"] == "0" and amap[m]["P2_DC"] == "1"]
print("P2_DC cells that differ:", len(dropped))

explained = 0
for m in dropped:
    r = fmap[m]
    if any(r[c] == "1" for c in STANDALONE):
        explained += 1
print("of those, rows carrying a standalone tag (MPP/PPM/COC/FOV):", explained)

print("\nfirst 8 rows:")
print(f"{'file':44s} {'MPP':>3s} {'ML':>3s} {'LOC':>4s} {'DC':>3s} {'NL':>3s} {'FL':>3s} {'LD':>3s} {'COC':>4s} {'FOV':>4s} {'PPM':>4s}")
for m in dropped[:8]:
    r = fmap[m]
    name = r["image_path"].split("/")[-1][-44:]
    print(f"{name:44s} " + " ".join(f"{r[c]:>3s}" if len(c) == 3 else f"{r[c]:>4s}"
                                    for c in LP))

zero_rows = [r for r in fz if all(r[c] == "0" for c in LP)]
print("\nall-zero rows in the frozen table:", len(zero_rows))
print("P2_LOC cells that differ:",
      len([m for m in fmap if fmap[m]["P2_LOC"] == "0" and amap[m]["P2_LOC"] == "1"]))
also = [m for m in fmap if fmap[m]["P2_LOC"] == "0" and amap[m]["P2_LOC"] == "1"]
for m in also:
    r = fmap[m]
    print("  LOC row:", r["image_path"].split("/")[-1][:60],
          {c: r[c] for c in STANDALONE})
