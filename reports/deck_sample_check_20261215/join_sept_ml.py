"""How the 1,437 September 'Multiple Lenses' pictures are labelled in the frozen set."""
import csv
import json
from collections import Counter, defaultdict

D = "reports/deck_sample_check_20261215"
names = set(json.load(open(f"{D}/sept_ml_names.json")))
by = defaultdict(set)
for r in csv.DictReader(open(f"{D}/frozen_tags.csv", newline="", encoding="utf-8")):
    by[r["basename"]].add(r["code"])

present = [n for n in names if n in by]
print(f"September Multiple Lenses folder: {len(names)} | in the frozen set: {len(present)} | not: {len(names) - len(present)}")
c = Counter()
for n in present:
    t = by[n]
    c[("ML" if "P1_ML" in t else "no ML") + " / " + ("FL" if "P1_FL" in t else "no FL")] += 1
for k, v in c.most_common():
    print(f"  {k}: {v}")

flonly = [n for n in present if "P1_FL" in by[n] and "P1_ML" not in by[n]]
print(f"FL without ML: {len(flonly)}")
for n in flonly[:5]:
    print("  example:", n[:64], sorted(by[n]))

tot = Counter()
for b, t in by.items():
    if "P1_FL" in t:
        tot["FL only" if "P1_ML" not in t else "FL and ML"] += 1
print("Frozen set, all Folded Lens pictures:", dict(tot))
