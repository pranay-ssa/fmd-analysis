"""Ticket 050: verdict impact preview, both proxies, on the 13,778 labelled images.

Rule set as grilled on 2026-12-09 (map: Task 2 pass/fail CSV):
  fail = Missing Lens (P1_NL) or Multiple Lenses (P1_ML)
      or any of the four size-gated classes carrying its size flag
      or (proposed) largest Bubble / Bubble Cluster / Wet Package box over 300 um
Computed at both proxies: longest side max(w,h) and diagonal sqrt(w^2+h^2),
microns = pixels * 15.337 (midpoint of the recorded 15.298-15.376 inversion).
Copies inherit the source verdict.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/impact_preview.py
Stdlib only.
"""
import csv
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(r"D:/fmd-analysis")
FROZEN = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
AUG2 = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124_lp10_trainaug2"
STORE = ROOT / "run/frozen_store_20261124"
OUT = ROOT / "run/passfail_task2_20261209"
OUT.mkdir(parents=True, exist_ok=True)

SCALE = 15.337
CUT_UM = 300.0
CUT_PX = CUT_UM / SCALE

COMPUTED = {"P2_BB": "Bubble", "P2_BC": "Bubble Cluster", "P2_WP": "Wet Package"}
GATED = {"P3_FM": "Foreign Matter", "P3_FIB": "Fiber", "P3_EP": "Extraneous Polymer",
         "P3_HE": "HEMA"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r)
        return header, [row for row in r]


def fnum(v):
    try:
        return float(v)
    except ValueError:
        return 0.0


# ---------- load labelled set ----------
hs, rs = read(FROZEN / "split.csv")
hL, rL = read(FROZEN / "labels_17.csv")
hG, rG = read(FROZEN / "gates_4.csv")
md5i_s = hs.index("md5")
md5i_L, md5i_G = hL.index("md5"), hG.index("md5")
labels = {row[md5i_L]: dict(zip(hL, row)) for row in rL}
gates = {row[md5i_G]: dict(zip(hG, row)) for row in rG}
split_md5 = [row[md5i_s] for row in rs]
splits = {row[md5i_s]: row[hs.index("split")] for row in rs}
lp_cols = [c for c in hL if c in ("P1_NL", "P1_ML")]
gate_cols = [c for c in hG if c.startswith("gate_")]
print(f"split rows={len(split_md5)} labels={len(labels)} gates={len(gates)} "
      f"lp_cols={lp_cols} gate_cols={gate_cols}")
assert len(split_md5) == len(labels) == len(gates) == 13778

# ---------- load boxes ----------
hb, rb = read(STORE / "labels/boxes_v2.csv")
k = hb.index("picture_key")
ci, xtl, ytl, xbr, ybr = (hb.index("code"), hb.index("xtl"), hb.index("ytl"),
                          hb.index("xbr"), hb.index("ybr"))
codes = Counter(row[ci] for row in rb)
print(f"boxes={len(rb)} distinct codes={dict(codes)}")

# per picture, per computed class: largest box by side (and its diagonal)
largest = {}  # md5 -> {class_code: (side, diag)}
for row in rb:
    m, code = row[k], row[ci]
    if code not in COMPUTED or m not in splits:
        continue
    w = abs(fnum(row[xbr]) - fnum(row[xtl]))
    h = abs(fnum(row[ybr]) - fnum(row[ytl]))
    side, diag = max(w, h), math.hypot(w, h)
    cur = largest.setdefault(m, {})
    if code not in cur or side > cur[code][0]:
        cur[code] = (side, diag)

# per gated example pool: gated-class boxes near the boundary with the picture's flag
gated_pool = []
gate_name = {"P3_FM": "gate_foreign_matter", "P3_FIB": "gate_fiber",
             "P3_EP": "gate_extraneous_polymer", "P3_HE": "gate_hema"}
for row in rb:
    m, code = row[k], row[ci]
    if code in gate_name and m in gates:
        w = abs(fnum(row[xbr]) - fnum(row[xtl]))
        h = abs(fnum(row[ybr]) - fnum(row[ytl]))
        side, diag = max(w, h), math.hypot(w, h)
        if 16.0 <= side <= 24.0:
            gated_pool.append((m, code, w, h, side, diag,
                               gates[m].get(gate_name[code], "0")))


# ---------- verdicts ----------
def causes(md5, proxy):
    """Return the set of fail causes for one picture at one proxy."""
    out = set()
    lab = labels[md5]
    for c in lp_cols:
        if fnum(lab.get(c, 0)) >= 0.5:
            out.add(c)
    g = gates[md5]
    for c in gate_cols:
        if fnum(g.get(c, 0)) >= 0.5:
            out.add(c)
    for code, (side, diag) in largest.get(md5, {}).items():
        length = side if proxy == "side" else diag
        if length > CUT_PX:
            out.add(code)
    return out


# implementation 1: per-picture cause sets
res = {}
for proxy in ("side", "diag"):
    fail_causes = {m: causes(m, proxy) for m in split_md5}
    fail = {m for m, c in fail_causes.items() if c}
    res[proxy] = {"fail_causes": fail_causes, "fail": fail,
                  "pass": set(split_md5) - fail}
    print(f"proxy={proxy}: fail={len(fail)} pass={len(split_md5) - len(fail)}")

delta = res["diag"]["fail"] - res["side"]["fail"]
only_diag = {m for m in delta if not (res["side"]["fail_causes"][m]
                                      - set(largest.get(m, {})))}
print(f"fail under diagonal but not under longest side: {len(delta)} "
      f"(of which flip caused by the measuring choice alone: {len(only_diag)})")

# per-cause counts, non-exclusive, both proxies
cause_counts = {}
for proxy in ("side", "diag"):
    cc = Counter()
    for m, cset in res[proxy]["fail_causes"].items():
        for c in cset:
            cc[c] += 1
    cause_counts[proxy] = dict(cc)
print("cause counts:", json.dumps(cause_counts, indent=1))

# computed-class detail
comp_detail = {}
for code, name in COMPUTED.items():
    pics = [m for m in split_md5 if code in largest.get(m, {})]
    d = {"pictures_with_class_box": len(pics)}
    for proxy in ("side", "diag"):
        over = sum(1 for m in pics
                   if (largest[m][code][0] if proxy == "side" else largest[m][code][1]) > CUT_PX)
        d[f"over_cut_{proxy}"] = over
    comp_detail[code] = d
print("computed classes:", json.dumps(comp_detail, indent=1))

# ---------- copies inheritance ----------
ha, ra = read(AUG2 / "labels_10.csv")
apathi = ha.index("image_path")
amd5i = ha.index("md5")
copies = [row for row in ra if "augmented" in row[apathi]]
inh = Counter("Fail" if m in res["side"]["fail"] else "Pass" for m in (row[amd5i] for row in copies))
print(f"copies={len(copies)} inherited verdicts={dict(inh)}")
unresolved = sum(1 for row in copies if row[amd5i] not in splits)
print(f"copies whose source md5 is not in the labelled set: {unresolved}")

# ---------- implementation 2: independent recomputation of headline numbers ----------
fail2_side, fail2_diag = set(), set()
gate_any = {m for m in split_md5
            if any(fnum(gates[m].get(c, 0)) >= 0.5 for c in gate_cols)}
lp_any = {m for m in split_md5
          if any(fnum(labels[m].get(c, 0)) >= 0.5 for c in lp_cols)}
for m in split_md5:
    s_ok = all(largest[m][c][0] <= CUT_PX for c in largest.get(m, {}))
    d_ok = all(largest[m][c][1] <= CUT_PX for c in largest.get(m, {}))
    if m in gate_any or m in lp_any or not s_ok:
        fail2_side.add(m)
    if m in gate_any or m in lp_any or not d_ok:
        fail2_diag.add(m)
ok = (len(fail2_side) == len(res["side"]["fail"])
      and len(fail2_diag) == len(res["diag"]["fail"])
      and fail2_side == res["side"]["fail"] and fail2_diag == res["diag"]["fail"])
print(f"SECOND IMPLEMENTATION MATCH: {ok}")

# ---------- example candidates ----------
geo = {}
for row in rb:
    m, code = row[k], row[ci]
    if code in COMPUTED and m in splits:
        w = abs(fnum(row[xbr]) - fnum(row[xtl]))
        h = abs(fnum(row[ybr]) - fnum(row[ytl]))
        key = (m, code)
        if key not in geo or max(w, h) > geo[key][2]:
            geo[key] = (w, h, max(w, h), math.hypot(w, h))
comp_cands = []
for (m, code), (w, h, side, diag) in geo.items():
    comp_cands.append({
        "md5": m, "class": COMPUTED[code], "w_px": round(w, 3), "h_px": round(h, 3),
        "side_px": round(side, 3), "diag_px": round(diag, 3),
        "side_um": round(side * SCALE, 1), "diag_um": round(diag * SCALE, 1),
        "verdict_side": "Fail" if side > CUT_PX else "Pass",
        "verdict_diag": "Fail" if diag > CUT_PX else "Pass",
        "flips": (side <= CUT_PX) and (diag > CUT_PX),
        "split": splits[m],
    })
comp_cands.sort(key=lambda c: (not c["flips"], abs(min(c["side_px"], c["diag_px"]) - CUT_PX)))
with open(OUT / "example_candidates_computed.csv", "w", newline="", encoding="utf-8") as f:
    wtr = csv.DictWriter(f, fieldnames=list(comp_cands[0]))
    wtr.writeheader()
    wtr.writerows(comp_cands)
flip_rows = [c for c in comp_cands if c["flips"]]
print(f"computed-branch boxes total={len(comp_cands)} flip-zone boxes={len(flip_rows)}")
if flip_rows[:5]:
    for c in flip_rows[:5]:
        print("  flip example:", c)

gated_cands = sorted(gated_pool, key=lambda t: abs(t[4] - CUT_PX))[:10]
with open(OUT / "example_candidates_gated.csv", "w", newline="", encoding="utf-8") as f:
    f.write("md5,code,w_px,h_px,side_px,diag_px,gate_flag\n")
    for t in gated_cands:
        f.write(f"{t[0]},{t[1]},{t[2]:.3f},{t[3]:.3f},{t[4]:.3f},{t[5]:.3f},{t[6]}\n")
print("gated near-boundary candidates:", len(gated_cands))

# ---------- summary ----------
# current-rule fail (no computed branch) for the headline delta
current_fail = lp_any | gate_any
print(f"current rule (lp or gate) fail={len(current_fail)} "
      f"pass={len(split_md5) - len(current_fail)}")
print(f"proposed adds: side {len(res['side']['fail']) - len(current_fail)}, "
      f"diag {len(res['diag']['fail']) - len(current_fail)}")

summary = {
    "scale_um_per_px": SCALE, "cut_um": CUT_UM, "cut_px": round(CUT_PX, 3),
    "labelled_images": len(split_md5),
    "fail_current_rule": len(current_fail),
    "fail_side": len(res["side"]["fail"]), "fail_diag": len(res["diag"]["fail"]),
    "pass_side": len(split_md5) - len(res["side"]["fail"]),
    "pass_diag": len(split_md5) - len(res["diag"]["fail"]),
    "added_fail_side": len(res["side"]["fail"]) - len(current_fail),
    "added_fail_diag": len(res["diag"]["fail"]) - len(current_fail),
    "delta_diag_minus_side": len(delta),
    "delta_caused_by_measure_only": len(only_diag),
    "cause_counts_nonexclusive": cause_counts,
    "computed_class_detail": comp_detail,
    "flip_zone_boxes": len(flip_rows),
    "copies_head": len(copies),
    "copies_inherited": dict(inh),
    "copies_source_unresolved": unresolved,
    "second_implementation_match": ok,
}
(OUT / "impact_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
print("summary written:", OUT / "impact_summary.json")
