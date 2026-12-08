# Frozen dataset, 24 November 2026 update

The 17 November frozen set plus the 147 add-backs the client approved, with one record per
content-duplicate pair. The 17 November store is unchanged; this folder is the changeset and the
joined view on top of it.

| Measure | Count |
|---|---:|
| Records in the 17 November store | 13,682 |
| Add-backs added | 147 |
| Records in this view | 13,829 |
| Duplicate records dropped (4 pairs) | 4 |
| **Kept pictures** | **13,825** |
| Tag rows | 16,301 (16,306 store minus 8 rows of the 4 dropped records, plus 3) |
| Box rows | 120,243 (119,292 store minus 43 rows of the 4 dropped records, plus 994) |
| Add-back bytes | 737,143,554 (737 MB) |

## Rules applied

- **Add-backs.** The 147 rows of `addback_candidates.csv` whose decision was `pending_client` are
  now in the set. Appended to the manifest, never edited into it. Their boxes and tags are read from
  the prior annotation file that won the label decision (`prior_file`), not from a merged view.
- **Duplicates.** One record per content-duplicate pair. Most boxes wins; on a tie the plain name
  (no `_0.xxxx` score suffix) wins. This is the rule the frozen split already applies, checked
  against its `meta.json` in the builder. The four losers are flagged `duplicate_dropped` in the
  manifest and their 8 tag rows and 43 box rows are left out of the label tables; the pixels stay
  in `images/`, so nothing is deleted.
- **Bubble Irregular folds into Bubble** (`P2_BI` to `P2_BB`), the standing fold. 26 boxes are
  rewritten and listed in `labels/box_folds.csv`.

## What is here

| File | Content |
|---|---|
| `manifest_v2.csv` | 13,829 records, store order then add-backs. `record_status` is `kept` or `duplicate_dropped`; `record_source` is `frozen_20261117` or `addback_20261124` |
| `addbacks_147.csv` | the 147 added records, manifest columns plus `prior_file` and `prior_label` |
| `duplicates_8.csv` | the four pairs: keeper, dropped copy, box counts, rule applied |
| `labels/tags_v2.csv`, `labels/boxes_v2.csv` | store label rows plus the add-back rows |
| `labels/tags_addback.csv`, `labels/boxes_addback.csv` | the add-back rows alone |
| `labels/box_folds.csv` | the 26 Bubble Irregular boxes rewritten to Bubble |
| `meta.json` | counts, class totals and file hashes |
| `audit/addback_files_check.json` | VM check: every add-back file present, size and md5 matching the candidate record |

## Add-backs by class

| Class | Pictures |
|---|---:|
| Bubble (72 plain plus 26 Bubble Irregular folded) | 98 |
| Wet Package | 24 |
| Bubble Cluster | 21 |
| Fiber | 1 |
| Multiple Lens (`P1_ML`, tag only, no boxes) | 3 |
| **Total** | **147** |

## Verification

`experiments/annotations/build_frozen_store_v2.py` builds this folder;
`experiments/annotations/verify_frozen_store_v2.py` recomputes every number from the store, the
prior annotation XMLs, the candidate list and the VM file check, and proves two guards fire.
34 of 34 checks pass.

## Population to quote

- **13,825** pictures in the dataset.
- The training split has not been rebuilt. The 19 November split is 13,631 rows and does not
  contain the 147. Any run on the new dataset needs a new split first, and its numbers are not
  comparable with the 17-column run.
