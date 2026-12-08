"""Build the LP10 train-augmented split folder on the A100 box - BMP format.

Second publication of the augmented arm, after the owner converted the
augmented set to BMP (the lead's final format) and deleted the PNG tree.
The manifests were verified identical to the PNG-era generation row by row
(same 2,792 output stems, sources, source md5s and labels; only the extension
and path prefix changed), so this folder supersedes
frozendata_split_lp10_70_15_15_trainaug and its run.

Same guarantees as the first builder: baseline table verified against its
published md5, every augmented row re-verified against it, a NEW published
folder (never overwriting), a symlink farm so one image root resolves both
trees, and a farm read test. New here: a per-file content-md5 sidecar for the
2,792 BMPs, closing the unique-identifier follow-up.

Run as pranayp:
  ssh amd-a100-vm 'sudo -u pranayp -H /home/pranayp/fmd-analysis/.venv/bin/python3 - ' \
    < vm/ops/build_lp10_trainaug_bmp.py
"""
import csv, json, os, sys, hashlib

BASE = "/data/FMD_Data_26082026/frozen_data_20261117"
BASE_SPLIT = f"{BASE}/splits/frozendata_split_lp10_70_15_15"
NEW_SPLIT = f"{BASE}/splits/frozendata_split_lp10_70_15_15_trainaug_bmp"
FARM = f"{BASE}/images_aug_lp10"
AUG_ROOT = "/home/amd100-user/FMD_Data_26082026/augmented_bmp"
DEAD_ROOT = "/home/srikantht/augmented"
BASE_TABLE_MD5 = "3a6b04eed104dc40ee16f6a8cfd20236"
LP10 = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]
CLS = [("COC", "P1_COC"), ("FL", "P1_FL"), ("FOV", "P2_FOV"), ("NL", "P1_NL")]
EXPECT_N = {"COC": 566, "FL": 687, "FOV": 844, "NL": 695}
BASE_TOTALS = {"P1_MPP": 1427, "P1_ML": 1514, "P2_LOC": 1570, "P2_DC": 1991, "P1_NL": 721,
               "P1_FL": 586, "P2_LD": 2124, "P1_COC": 816, "P2_FOV": 222, "P1_PPM": 1055}


def md5_of(path, buf=1 << 20):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while True:
            b = f.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def die(msg):
    print("FAIL:", msg)
    sys.exit(1)


# 1. baseline table verified against the published md5
m = md5_of(f"{BASE_SPLIT}/labels_10.csv")
if m != BASE_TABLE_MD5:
    die(f"baseline labels_10.csv md5 {m} != {BASE_TABLE_MD5}")
with open(f"{BASE_SPLIT}/labels_10.csv", newline="", encoding="utf-8") as f:
    base_rows = list(csv.DictReader(f))
if len(base_rows) != 9199:
    die(f"baseline row count {len(base_rows)} != 9199")
by_stem = {}
for r in base_rows:
    stem = os.path.splitext(os.path.basename(r["image_path"]))[0]
    by_stem[stem] = r
print(f"baseline table verified: {len(base_rows)} rows, md5 {m}")

# 2. augmented rows re-verified against the baseline table
aug_out = []
aug_md5 = {}
for clsdir, code in CLS:
    p = f"{AUG_ROOT}/{clsdir}/labels_lp10_aug.csv"
    aug_md5[clsdir] = md5_of(p)
    with open(p, newline="", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    if len(csv_rows) != EXPECT_N[clsdir]:
        die(f"{clsdir}: {len(csv_rows)} rows != {EXPECT_N[clsdir]}")
    seen = set()
    for a in csv_rows:
        if a["split"] != "train":
            die(f"{clsdir}: aug row not train: {a['image_path']}")
        if a[code] != "1":
            die(f"{clsdir}: class column not 1: {a['image_path']}")
        stem = os.path.splitext(os.path.basename(a["source_image"]))[0]
        src = by_stem.get(stem)
        if src is None:
            die(f"{clsdir}: source not in baseline: {a['source_image']}")
        if src["split"] != "train":
            die(f"{clsdir}: source not train: {a['source_image']}")
        if a["source_md5"] != src["md5"]:
            die(f"{clsdir}: source_md5 mismatch: {a['source_image']}")
        if any(a[c] != src[c] for c in LP10):
            die(f"{clsdir}: label columns differ from source: {a['image_path']}")
        rel = f"images_aug_lp10/{clsdir}/{a['image_path']}"
        if rel in seen:
            die(f"duplicate output path: {rel}")
        seen.add(rel)
        aug_out.append({
            "md5": a["source_md5"],
            "image_path": rel,
            "image_full_path": f"{FARM}/{clsdir}/{a['image_path']}",
            "split": "train",
            **{c: a[c] for c in LP10},
        })
    print(f"{clsdir}: {len(csv_rows)} aug rows verified (csv md5 {aug_md5[clsdir]})")

base_names = {r["image_path"] for r in base_rows}
coll = [r["image_path"] for r in aug_out if os.path.basename(r["image_path"]) in base_names]
if coll:
    die(f"aug basenames collide with baseline: {coll[:3]}")

# 3. symlink farm: the previous farm links point at the deleted PNG tree; any
# link that dangles to that dead root is replaced, anything else is a refusal.
os.makedirs(FARM, exist_ok=True)
for clsdir, _ in CLS:
    link = f"{FARM}/{clsdir}"
    target = f"{AUG_ROOT}/{clsdir}/images"
    if os.path.islink(link):
        old = os.readlink(link)
        if old.startswith(DEAD_ROOT):
            os.remove(link)
        elif old != target:
            die(f"symlink {link} -> {old} is not the dead PNG root nor the new target")
    elif os.path.exists(link):
        die(f"{link} exists and is not a symlink")
    if not os.path.islink(link):
        os.symlink(target, link)

# every referenced BMP must exist behind the farm
missing = [r["image_full_path"] for r in aug_out if not os.path.exists(r["image_full_path"])]
if missing:
    die(f"{len(missing)} augmented BMPs missing behind the farm, e.g. {missing[:3]}")
print("farm rebuilt: 4 links point at the BMP tree; all 2,792 referenced files exist")

if os.path.exists(NEW_SPLIT):
    leftovers = os.listdir(NEW_SPLIT)
    # a previous attempt may have written only its sidecar before dying; that is
    # our own partial artifact, not published evidence - clear it and continue.
    if leftovers and all(n == "images_md5.csv" for n in leftovers):
        for n in leftovers:
            os.remove(os.path.join(NEW_SPLIT, n))
    elif leftovers:
        die(f"refusing to overwrite non-empty folder: {NEW_SPLIT} ({leftovers[:3]})")
os.makedirs(NEW_SPLIT, exist_ok=True)

# 4. per-file content md5 sidecar for the BMPs (the unique-identifier follow-up)
sidecar_path = None
sidecar_md5 = None
if "--skip-md5-sidecar" not in sys.argv:
    from PIL import Image  # noqa: E402  (box venv)
    import random  # noqa: E402

    random.seed(7)
    for r in random.sample(aug_out, 8):
        with Image.open(r["image_full_path"]) as im:
            if im.size != (2448, 2048):
                die(f"{r['image_full_path']}: size {im.size}")
    print("farm read test: 8 BMPs OK through the symlinks (2448x2048)")

    sidecar_path = f"{NEW_SPLIT}/images_md5.csv"
    with open(sidecar_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image_path", "md5"])
        for r in aug_out:
            w.writerow([r["image_path"], md5_of(r["image_full_path"])])
    sidecar_md5 = md5_of(sidecar_path)
    print(f"sidecar images_md5.csv written for {len(aug_out)} files (md5 {sidecar_md5})")

# 5. merged table + self-computed meta
merged = []
for r in base_rows:
    merged.append({
        "md5": r["md5"],
        "image_path": f"images/{r['image_path']}",
        "image_full_path": r.get("image_full_path", f"{BASE}/images/{r['image_path']}"),
        "split": r["split"],
        **{c: r[c] for c in LP10},
    })
merged.extend(aug_out)

counts = {"train": 0, "val": 0, "test": 0}
totals = {c: 0 for c in LP10}
for r in merged:
    counts[r["split"]] += 1
    for c in LP10:
        totals[c] += int(r[c])
if counts != {"train": 9238, "val": 1397, "test": 1356}:
    die(f"merged split counts {counts}")
base_recomputed = {c: 0 for c in LP10}
for r in base_rows:
    for c in LP10:
        base_recomputed[c] += int(r[c])
if base_recomputed != BASE_TOTALS:
    die(f"baseline totals changed: {base_recomputed}")
aug_totals = {c: 0 for c in LP10}
for r in aug_out:
    for c in LP10:
        aug_totals[c] += int(r[c])
for clsdir, code in CLS:
    if aug_totals[code] != EXPECT_N[clsdir]:
        die(f"{code} aug total {aug_totals[code]} != {EXPECT_N[clsdir]}")
print("aug totals (all ten columns):", aug_totals)

table_path = f"{NEW_SPLIT}/labels_10.csv"
with open(table_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["md5", "image_path", "image_full_path", "split"] + LP10)
    w.writeheader()
    w.writerows(merged)
tmd5 = md5_of(table_path)

meta = {
    "name": "frozen_70_15_15_20261124_lp10_trainaug_bmp",
    "date": "2026-11-27",
    "head": "LP presentation tags",
    "assignment": ("baseline lp10 rows unchanged (assignment inherited from "
                   "frozen_70_15_15_20261124); 2,792 augmented copies appended, all train; "
                   "val and test membership identical to the baseline folder"),
    "parent": {"folder": "frozendata_split_lp10_70_15_15", "labels_10.csv": BASE_TABLE_MD5},
    "supersedes": {
        "folder": "frozendata_split_lp10_70_15_15_trainaug",
        "run": "20261127_resnet50_224_seed42_lp10aug",
        "reason": ("the augmented set was converted to BMP, the lead's final format, and the "
                   "PNG tree was deleted by its owner; manifests verified identical row by "
                   "row before publishing"),
    },
    "augmentation": {
        "source": AUG_ROOT,
        "classes": {c: code for c, code in CLS},
        "rows": len(aug_out),
        "techniques": ("A = two safe transforms (brightness, contrast, gamma, gauss_noise, "
                       "vignette, hflip, rot180); D = LaMa erase of safe bubble boxes, then A; "
                       "labels inherited from the source row"),
        "csv_md5": aug_md5,
        "generators": "/home/srikantht/scripts/agumentation/augment_{coc,fl,fov,nl}.py",
    },
    "images": {
        "root": BASE,
        "note": ("image_path is root-relative: frozen rows images/<basename>.bmp, augmented rows "
                 "images_aug_lp10/<CLS>/<file>.bmp; images_aug_lp10/<CLS> is a symlink to "
                 "/home/amd100-user/FMD_Data_26082026/augmented_bmp/<CLS>/images, nothing copied."),
        "identity": ("the md5 column of augmented rows carries the SOURCE image md5 (decision of "
                     "2026-11-27); the per-file content md5 of every augmented BMP is in "
                     "images_md5.csv beside this table."),
    },
    "no_split_csv": ("the trainer's md5-keyed split.csv cross-check cannot hold once rows share "
                     "a source md5; the file is deliberately absent and the trainer skips it"),
    "columns": LP10,
    "split_counts": counts,
    "class_totals": totals,
    "files": {"labels_10.csv": tmd5, "images_md5.csv": sidecar_md5},
}
with open(f"{NEW_SPLIT}/meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=1)
os.chmod(table_path, 0o644)
os.chmod(f"{NEW_SPLIT}/meta.json", 0o644)

print(f"merged rows: {len(merged)}  splits: {counts}")
print("class totals:", totals)
print(f"labels_10.csv md5: {tmd5}")
print(f"published: {NEW_SPLIT}")
