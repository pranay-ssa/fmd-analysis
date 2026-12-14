"""Correct the provenance wording in the new folder: the base meta's md5 matches,
its class totals do not, and verification.txt is the stale one.
"""
import json
import os

OUT = "/home/pranayp/frozen_data_experiments/splits/frozen_lp10_70_15_15_clear_frozen_20261214"

meta_path = os.path.join(OUT, "meta.json")
meta = json.loads(open(meta_path, encoding="utf-8").read())
meta["base_provenance"] = {
    "base_meta_md5_matches_file": True,
    "base_image_path_note": ("the base table stores a bare filename in image_path and the absolute "
                             "path in image_full_path; image_path was normalised to root-relative "
                             "here, which is the convention the augmented tables use and the one "
                             "the trainer resolves"),
    "base_meta_claims_totals": {"P2_LOC": 1570, "P2_DC": 1991},
    "table_on_disk_totals": {"P2_LOC": 1569, "P2_DC": 1841},
    "difference": ("the table on disk is the post-ruling build: 150 P2_DC and 1 P2_LOC cells are 0 "
                   "on pictures carrying P1_MPP, P1_PPM, P1_COC or P2_FOV, per "
                   "docs/decisions/2026-12-10-standalone-rule.md. The base meta.json was rewritten "
                   "with the new labels md5 but kept the old class totals, and the base "
                   "verification.txt still cites labels md5 3a6b04eed104dc40ee16f6a8cfd20236."),
    "action": "the table is taken as the source of truth; this folder's meta is written from it",
}
with open(meta_path, "w", encoding="utf-8") as fh:
    json.dump(meta, fh, indent=1)
    fh.write("\n")

readme = os.path.join(OUT, "README.md")
text = open(readme, encoding="utf-8").read()
old_start = text.index("## The base folder's meta is stale")
text = text[:old_start] + """## The base folder's counts are stale

The base `meta.json` names the right labels md5 (`bb63394a1b52982ea369ce131da749a8`) but keeps the
old class totals: it says P2_DC 1991 and P2_LOC 1570, while the file holds 1841 and 1569. Its
`verification.txt` still cites labels md5 `3a6b04eed104dc40ee16f6a8cfd20236`, an older build.

The 151 cells that differ are all on pictures carrying a standalone tag (P1_MPP, P1_PPM, P1_COC or
P2_FOV), so the file follows the 10 December standalone rule and the meta was only half updated.
The table is taken as the source of truth here, and this folder's meta is written from it.
"""
open(readme, "w", encoding="utf-8").write(text)
print("rewritten", meta_path, "and", readme)
