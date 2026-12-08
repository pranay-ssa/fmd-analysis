"""Build the LP10 train-augmented split folder for the December delivery.

Appends the LP-carrying copies of the new 10-class augmentation delivery
(`augmented_bmp/8class_20261202`) to the published LP10 train rows. Baseline
rows are unchanged by name, md5, split and labels; validation and test are not
touched. Publication is a NEW folder; an existing non-empty folder is refused.

Differences from the November builder, all deliberate:
  - the delivery is one table for all ten folders, not one table per class;
  - only rows carrying at least one LP tag enter this head (3,906 of 5,642);
  - a single image root (/data/FMD_Data_26082026) resolves both trees, so no
    symlink farm is created;
  - copy labels are asserted to be a SUBSET of the source's labels, because
    this generation drops co-tags instead of inheriting them;
  - the per-file content md5 of every copy is written beside the table.

Run as pranayp:
  ssh amd-a100-vm 'sudo -u pranayp -H /home/pranayp/fmd-analysis/.venv/bin/python3 - ' \
    < vm/ops/build_lp10_aug2_split.py
"""
import csv, json, os, sys, hashlib

ROOT = "/data/FMD_Data_26082026"
BASE = f"{ROOT}/frozen_data_20261117"
BASE_SPLIT = f"{BASE}/splits/frozendata_split_lp10_70_15_15"
BASE17 = f"{BASE}/splits/frozendata_split_17labels_70_15_15/labels_17.csv"
NEW_SPLIT = f"{BASE}/splits/frozendata_split_lp10_70_15_15_trainaug2"
AUG_CSV = f"{ROOT}/augmented_bmp/8class_20261202/labels_lp10_aug.csv"
BASE_TABLE_MD5 = "3a6b04eed104dc40ee16f6a8cfd20236"
AUG_CSV_MD5 = "72da30dbc6b22b554aaddccc112b5eb0"
LP10 = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]
STAND = {"P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"}
BASE_TOTALS = {"P1_MPP": 1427, "P1_ML": 1514, "P2_LOC": 1570, "P2_DC": 1991, "P1_NL": 721,
               "P1_FL": 586, "P2_LD": 2124, "P1_COC": 816, "P2_FOV": 222, "P1_PPM": 1055}
BASE_SPLIT_COUNTS = {"train": 6446, "val": 1397, "test": 1356}
EXPECT_AUG_ROWS = 5642
EXPECT_ADD = {"P1_MPP": 0, "P1_ML": 924, "P2_LOC": 1187, "P2_DC": 539, "P1_NL": 718,
              "P1_FL": 915, "P2_LD": 136, "P1_COC": 628, "P2_FOV": 844, "P1_PPM": 0}
EXPECT_ROWS = 13105          # 10,352 train + 1,397 val + 1,356 test
EXPECT_TRAIN = 10352
EXPECT_COPIES = 3906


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


# 1. baseline table
m = md5_of(f"{BASE_SPLIT}/labels_10.csv")
if m != BASE_TABLE_MD5:
    die(f"baseline labels_10.csv md5 {m} != {BASE_TABLE_MD5}")
with open(f"{BASE_SPLIT}/labels_10.csv", newline="", encoding="utf-8") as f:
    base_rows = list(csv.DictReader(f))
if len(base_rows) != 9199:
    die(f"baseline rows {len(base_rows)} != 9199")
base_by_name = {}
for r in base_rows:
    if r["image_path"] in base_by_name:
        die(f"duplicate baseline name {r['image_path']}")
    base_by_name[r["image_path"]] = r
counts = {"train": 0, "val": 0, "test": 0}
for r in base_rows:
    counts[r["split"]] += 1
if counts != BASE_SPLIT_COUNTS:
    die(f"baseline split counts {counts}")
base_totals = {c: sum(int(r[c]) for r in base_rows) for c in LP10}
if base_totals != BASE_TOTALS:
    die(f"baseline totals {base_totals}")
print(f"baseline verified: 9,199 rows, md5 {m}, totals OK")

# the 17-column table carries every picture, including the object-only sources that
# a no-LP copy can still come from; source checks run against it
with open(BASE17, newline="", encoding="utf-8") as f:
    rows17 = list(csv.DictReader(f))
base17_by_name = {r["image_path"]: r for r in rows17}
if len(base17_by_name) != len(rows17):
    die("duplicate names in the 17-column table")
print(f"17-column table verified: {len(rows17)} rows")

# 2. delivery table
am = md5_of(AUG_CSV)
if am != AUG_CSV_MD5:
    die(f"aug labels_lp10_aug.csv md5 {am} != {AUG_CSV_MD5}")
with open(AUG_CSV, newline="", encoding="utf-8") as f:
    aug_rows = list(csv.DictReader(f))
if len(aug_rows) != EXPECT_AUG_ROWS:
    die(f"aug rows {len(aug_rows)} != {EXPECT_AUG_ROWS}")
print(f"delivery verified: {len(aug_rows)} rows, md5 {am}")

usable, dropped_no_lp = [], 0
dropped_cells = 0        # over the whole delivery, including rows that leave this head
dropped_cells_used = 0   # among rows that enter this head
for a in aug_rows:
    if a["split"] != "train":
        die(f"aug row not train: {a['image_path']}")
    labels = [c for c in LP10 if a[c] == "1"]
    src_name = a["source_image"]
    src = base17_by_name.get(src_name)
    if src is None:
        die(f"source not in the 17-column table: {src_name}")
    if src["split"] != "train":
        die(f"source not train: {src_name} ({src['split']})")
    lost = sum(1 for c in LP10 if src[c] == "1" and a[c] == "0")
    dropped_cells += lost
    if not labels:
        dropped_no_lp += 1
        continue
    if src_name not in base_by_name:
        die(f"copy carries an LP tag but its source is outside the LP10 table: {src_name}")
    dropped_cells_used += lost
    for c in labels:
        if src[c] != "1":
            die(f"copy claims {c} its source lacks: {a['image_path']}")
    if any(c in STAND for c in labels) and len(labels) > 1:
        die(f"standalone violation in copy: {a['image_path']} {labels}")
    dropped_cells += sum(1 for c in LP10 if src[c] == "1" and a[c] == "0")
    rel = a["image_full_path"]
    if not rel.startswith(ROOT + "/"):
        die(f"copy path outside root: {rel}")
    usable.append({
        "md5": src["md5"],
        "image_path": rel[len(ROOT) + 1:],
        "image_full_path": rel,
        "split": "train",
        **{c: a[c] for c in LP10},
    })
if len(usable) != EXPECT_COPIES:
    die(f"usable copies {len(usable)} != {EXPECT_COPIES}")
print(f"copies: {len(usable)} usable, {dropped_no_lp} without an LP tag, "
      f"{dropped_cells} LP cells dropped by the delivery over all rows "
      f"({dropped_cells_used} among the rows used here)")

# 3. merged rows
merged = []
for r in base_rows:
    merged.append({
        "md5": r["md5"],
        "image_path": f"frozen_data_20261117/images/{r['image_path']}",
        "image_full_path": r.get("image_full_path", f"{BASE}/images/{r['image_path']}"),
        "split": r["split"],
        **{c: r[c] for c in LP10},
    })
base_names = set(base_by_name)
aug_base_names = {os.path.basename(r["image_path"]) for r in usable}
if base_names & aug_base_names:
    die("copy basenames collide with baseline")
if len(aug_base_names) != len(usable):
    die("duplicate copy basenames")
merged.extend(usable)

scounts = {"train": 0, "val": 0, "test": 0}
for r in merged:
    scounts[r["split"]] += 1
if scounts != {"train": EXPECT_TRAIN, "val": 1397, "test": 1356}:
    die(f"merged split counts {scounts}")
if len(merged) != EXPECT_ROWS:
    die(f"merged rows {len(merged)} != {EXPECT_ROWS}")
totals = {c: sum(int(r[c]) for r in merged) for c in LP10}
for c in LP10:
    if totals[c] != BASE_TOTALS[c] + EXPECT_ADD[c]:
        die(f"{c} total {totals[c]} != {BASE_TOTALS[c]} + {EXPECT_ADD[c]}")
added = {c: sum(int(r[c]) for r in usable) for c in LP10}
if added != EXPECT_ADD:
    die(f"added totals {added} != {EXPECT_ADD}")
print("added totals:", added)

# 4. validation and test identity
for split in ("val", "test"):
    want = {(r["md5"], r["image_path"]) for r in base_rows if r["split"] == split}
    got = {(r["md5"], os.path.basename(r["image_path"])) for r in merged if r["split"] == split}
    if want != got:
        die(f"{split} rows differ from baseline: {len(want ^ got)} symmetric difference")
print("validation and test identical to the baseline table")

# 5. every path resolves
missing = [r["image_path"] for r in merged if not os.path.exists(f"{ROOT}/{r['image_path']}")]
if missing:
    die(f"{len(missing)} image paths do not resolve, e.g. {missing[:3]}")
print(f"all {len(merged)} image paths resolve")

# 6. content identity of the copies
content = {}
for r in usable:
    content[r["image_path"]] = md5_of(f"{ROOT}/{r['image_path']}")
if len(set(content.values())) != len(content):
    die("copies are not distinct by content md5")
base_hashes = {r["md5"] for r in base_rows}
clash = [p for p, h in content.items() if h in base_hashes]
if clash:
    die(f"copy pixels equal a baseline picture: {clash[:3]}")
print(f"copies: {len(content)} distinct content hashes, none equal to a baseline md5")

# 7. publish
if os.path.exists(NEW_SPLIT) and os.listdir(NEW_SPLIT):
    die(f"refusing to overwrite non-empty folder: {NEW_SPLIT} ({os.listdir(NEW_SPLIT)[:3]})")
os.makedirs(NEW_SPLIT, exist_ok=True)

table_path = f"{NEW_SPLIT}/labels_10.csv"
with open(table_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["md5", "image_path", "image_full_path", "split"] + LP10)
    w.writeheader()
    w.writerows(merged)
tmd5 = md5_of(table_path)

sidecar = f"{NEW_SPLIT}/images_md5.csv"
with open(sidecar, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image_path", "md5"])
    for p, h in content.items():
        w.writerow([p, h])
smd5 = md5_of(sidecar)

meta = {
    "name": "frozen_70_15_15_20261124_lp10_trainaug2",
    "date": "2026-12-04",
    "head": "LP presentation tags",
    "assignment": ("baseline lp10 rows unchanged (assignment inherited from "
                   "frozen_70_15_15_20261124); 3,906 LP-carrying copies of the December delivery "
                   "appended, all train; val and test membership identical to the baseline folder"),
    "parent": {"folder": "frozendata_split_lp10_70_15_15", "labels_10.csv": BASE_TABLE_MD5},
    "augmentation": {
        "source": f"{ROOT}/augmented_bmp/8class_20261202",
        "table": AUG_CSV,
        "table_md5": am,
        "delivered_rows": len(aug_rows),
        "rows_used": len(usable),
        "rows_without_lp_tag": dropped_no_lp,
        "lp_cotag_cells_dropped_delivery": dropped_cells,
        "lp_cotag_cells_dropped_used": dropped_cells_used,
        "rule": "a copy enters this head only if it carries at least one LP tag; its labels are the delivery's row, which is a subset of the source's labels",
        "variants": "A, B, C, D and Dfull, as delivered; names carry a variant letter and a serial, not the transform list",
    },
    "images": {
        "root": ROOT,
        "note": ("image_path is root-relative: baseline rows frozen_data_20261117/images/<name>.bmp, "
                 "copies augmented_bmp/8class_20261202/<CLS>/<file>.bmp. One root resolves both trees."),
        "identity": ("the md5 column of copy rows carries the SOURCE image md5 (the 27 November "
                     "decision); the per-file content md5 of every copy is in images_md5.csv"),
    },
    "no_split_csv": ("the trainer's md5-keyed split.csv cross-check cannot hold once rows share a "
                     "source md5; the file is deliberately absent and the trainer skips it"),
    "columns": LP10,
    "split_counts": scounts,
    "class_totals": totals,
    "class_added": added,
    "files": {"labels_10.csv": tmd5, "images_md5.csv": smd5},
}
with open(f"{NEW_SPLIT}/meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=1)

readme = f"""# LP10 train-augmented split, December delivery

The ten lens-presentation columns, on the baseline train rows plus the LP-carrying
copies of the December augmentation delivery. Validation and test are the baseline's,
picture for picture.

| Split | Rows |
|---|---:|
| Train | {scounts['train']} |
| Validation | {scounts['val']} |
| Test | {scounts['test']} |
| **Rows** | **{len(merged)}** |

{len(base_rows)} baseline rows plus {len(usable)} copies. The delivery holds
{len(aug_rows)} files; {dropped_no_lp} carry no LP tag and stay out of this head.

## Files

| File | Content |
|---|---|
| `labels_10.csv` | read this one: md5, image_path, image_full_path, split, then the ten columns |
| `images_md5.csv` | per-file content md5 of every copy |
| `meta.json` | counts, totals, parent hash, delivery hash |

No `split.csv`: copies share their source md5 by decision, so the md5-keyed
cross-check cannot hold and the trainer skips the file when it is absent.

Image root: `{ROOT}`. Baseline rows open at `frozen_data_20261117/images/<name>.bmp`;
copies at `augmented_bmp/8class_20261202/<CLS>/<file>.bmp`.

## Added pictures per class

| Class | Copies carrying it |
|---|---:|
""" + "\n".join(f"| {c} | {added[c]} |" for c in LP10) + f"""

`labels_10.csv` md5: `{tmd5}`
`images_md5.csv` md5: `{smd5}`
"""
with open(f"{NEW_SPLIT}/README.md", "w", encoding="utf-8") as f:
    f.write(readme)

for p in ("labels_10.csv", "images_md5.csv", "meta.json", "README.md"):
    os.chmod(f"{NEW_SPLIT}/{p}", 0o644)
os.chmod(NEW_SPLIT, 0o755)

print(f"merged rows: {len(merged)} splits: {scounts}")
print("class totals:", totals)
print(f"labels_10.csv md5: {tmd5}")
print(f"images_md5.csv md5: {smd5}")
print(f"published: {NEW_SPLIT}")
