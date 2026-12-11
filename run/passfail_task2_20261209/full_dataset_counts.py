"""Full-dataset verdict counts: the 13,778 labelled originals plus all 5,642 delivered
augmented images (confirmed dataset members; every copy carries its source's verdict).

Copy to source join: labels_lp10_aug.csv `source_image` (bare name) -> split.csv image_path.
Table md5-verified against trainaug2 meta.json before this script runs.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/full_dataset_counts.py
Stdlib only.
"""
import csv
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
FROZEN = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
STORE = ROOT / "run/frozen_store_20261124"
SCALE = 15.337
CUT_PX = 300.0 / SCALE
COMPUTED = {"P2_BB": "Bubble", "P2_BC": "Bubble Cluster", "P2_WP": "Wet Package"}
DELIVERED = 5642


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        return next(r), list(r)


def fnum(v):
    try:
        return float(v)
    except ValueError:
        return 0.0


hs, rs = read(FROZEN / "split.csv")
hL, rL = read(FROZEN / "labels_17.csv")
hG, rG = read(FROZEN / "gates_4.csv")
md5i_s = hs.index("md5")
pathi_s = hs.index("image_path")
md5i_L, md5i_G = hL.index("md5"), hG.index("md5")
path_by_md5 = {r[md5i_s]: r[pathi_s] for r in rs}
md5_by_path = {r[pathi_s]: r[md5i_s] for r in rs}
labels = {r[md5i_L]: dict(zip(hL, r)) for r in rL}
gates = {r[md5i_G]: dict(zip(hG, r)) for r in rG}
split_md5 = [r[md5i_s] for r in rs]
lp_cols = [c for c in hL if c in ("P1_NL", "P1_ML")]
gate_cols = [c for c in hG if c.startswith("gate_")]
assert len(split_md5) == 13778

hb, rb = read(STORE / "labels/boxes_v2.csv")
k, ci = hb.index("picture_key"), hb.index("code")
xi = [hb.index(c) for c in ("xtl", "ytl", "xbr", "ybr")]
largest = {}
for row in rb:
    m, code = row[k], row[ci]
    if code not in COMPUTED or m not in labels:
        continue
    w = abs(fnum(row[xi[2]]) - fnum(row[xi[0]]))
    h = abs(fnum(row[xi[3]]) - fnum(row[xi[1]]))
    cur = largest.setdefault(m, {})
    if code not in cur or max(w, h) > cur[code][0]:
        cur[code] = (max(w, h), math.hypot(w, h))

lp_any = {m for m in split_md5
          if any(fnum(labels[m].get(c, 0)) >= 0.5 for c in lp_cols)}
gate_any = {m for m in split_md5
            if any(fnum(gates[m].get(c, 0)) >= 0.5 for c in gate_cols)}
current_fail = lp_any | gate_any


def comp_cause(m, proxy):
    out = set()
    for code, (side, diag) in largest.get(m, {}).items():
        length = side if proxy == "side" else diag
        if length > CUT_PX:
            out.add(code)
    return out


fail_side = {m for m in split_md5
             if m in current_fail or comp_cause(m, "side")}
fail_diag = {m for m in split_md5
             if m in current_fail or comp_cause(m, "diag")}
delta_orig = fail_diag - fail_side
print(f"originals: current fail={len(current_fail)} side={len(fail_side)} "
      f"diag={len(fail_diag)} delta={len(delta_orig)}")

# ---------- the delivery ----------
hd, rd = read(HERE / "labels_lp10_aug.csv")
si, pi = hd.index("source_image"), hd.index("image_path")
copies = []
unresolved = 0
for r in rd:
    src = md5_by_path.get(r[si])
    if src is None:
        unresolved += 1
        continue
    copies.append((r[pi], src))
print(f"delivered rows={len(rd)} copies resolved={len(copies)} unresolved={unresolved}")
assert len(copies) == DELIVERED

n = len(split_md5) + len(copies)
fd = {}
fd["images"] = n
fd["originals"] = len(split_md5)
fd["copies"] = len(copies)
fd["unresolved_sources"] = unresolved
for name, fset in (("current", current_fail), ("side", fail_side), ("diag", fail_diag)):
    cf = sum(1 for _, src in copies if src in fset)
    fail_full = len(fset) + cf
    fd[f"fail_{name}"] = fail_full
    fd[f"pass_{name}"] = n - fail_full
fd["added_fail_side"] = fd["fail_side"] - fd["fail_current"]
fd["added_fail_diag"] = fd["fail_diag"] - fd["fail_current"]
copies_in_delta = sum(1 for _, src in copies if src in delta_orig)
fd["delta_full"] = len(delta_orig) + copies_in_delta
fd["delta_originals_only"] = len(delta_orig)

# per-cause full-dataset counts (non-exclusive), both proxies
cause_counts = {}
for proxy in ("side", "diag"):
    cc = Counter()
    for m in split_md5:
        cs = set()
        lab = labels[m]
        for c_ in lp_cols:
            if fnum(lab.get(c_, 0)) >= 0.5:
                cs.add(c_)
        g = gates[m]
        for c_ in gate_cols:
            if fnum(g.get(c_, 0)) >= 0.5:
                cs.add(c_)
        cs |= comp_cause(m, proxy)
        for c_ in cs:
            cc[c_] += 1
    copies_by_src = Counter(src for _, src in copies)
    for src, mult in copies_by_src.items():
        cs = set()
        lab = labels[src]
        for c_ in lp_cols:
            if fnum(lab.get(c_, 0)) >= 0.5:
                cs.add(c_)
        g = gates[src]
        for c_ in gate_cols:
            if fnum(g.get(c_, 0)) >= 0.5:
                cs.add(c_)
        cs |= comp_cause(src, proxy)
        for c_ in cs:
            cc[c_] += mult
    cause_counts[proxy] = dict(cc)
fd["cause_counts_nonexclusive"] = cause_counts

# independent recomputation of the headline full-dataset numbers
# (correct formula: originals = current_fail + side_only/diag_only; copies follow their source)
side_only = {m for m in split_md5 if m not in current_fail and comp_cause(m, "side")}
fd_fail_side2 = (len(current_fail) + len(side_only)
                 + sum(1 for _, s in copies if s in current_fail)
                 + sum(1 for _, s in copies if s in side_only))
diag_only = {m for m in split_md5 if m not in current_fail and comp_cause(m, "diag")}
fd_fail_diag2 = (len(current_fail) + len(diag_only)
                 + sum(1 for _, s in copies if s in current_fail)
                 + sum(1 for _, s in copies if s in diag_only))
fd["lp_union_full"] = len(lp_any) + sum(1 for _, s in copies if s in lp_any)
fd["gate_union_full"] = len(gate_any) + sum(1 for _, s in copies if s in gate_any)
fd["copies_fail_current"] = sum(1 for _, s in copies if s in current_fail)
fd["copies_pass_current"] = len(copies) - fd["copies_fail_current"]
ok = (fd_fail_side2 == fd["fail_side"] and fd_fail_diag2 == fd["fail_diag"]
      and fd["lp_union_full"] + fd["gate_union_full"] >= fd["fail_current"])
print("check components:",
      "cur_orig", len(current_fail),
      "cur_copies", sum(1 for _, s in copies if s in current_fail),
      "side_only", len(side_only), "side_only_copies", sum(1 for _, s in copies if s in side_only),
      "diag_only", len(diag_only), "diag_only_copies", sum(1 for _, s in copies if s in diag_only),
      "| fd_fail_side2", fd_fail_side2, "fd_fail_diag2", fd_fail_diag2,
      "| fd.fail_side", fd["fail_side"], "fd.fail_diag", fd["fail_diag"])
print(f"SECOND IMPLEMENTATION MATCH: {ok}")

print(json.dumps({k2: v for k2, v in fd.items()
                  if k2 not in ("cause_counts_nonexclusive",)}, indent=1))
print("full cause counts (side):",
      {k2: v for k2, v in cause_counts["side"].items()})

sp = HERE / "impact_summary.json"
s = json.loads(sp.read_text(encoding="utf-8"))
s["full_dataset"] = fd
s["full_dataset"]["second_implementation_match"] = ok
sp.write_text(json.dumps(s, indent=1), encoding="utf-8")
print("impact_summary.json updated with full_dataset block")
