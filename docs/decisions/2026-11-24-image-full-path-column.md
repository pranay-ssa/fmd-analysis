---
title: The splits carry the full image path as a second column
date: 2026-11-24
type: decision
status: active
where: docs/decisions/2026-11-24-image-full-path-column.md
---

# The splits carry the full image path as a second column

## Decision

Every published split table has both names, in this order:

```
md5, image_path, image_full_path, split, <label columns>
```

- `image_path` is the bare file name. It stays the key.
- `image_full_path` is `images.root + "/" + image_path`, generated at build time for the A100 box.
  `meta.json` records `images.root`.
- Readers are told to use the full path to open a picture, and to fall back to `image_path` against
  `images.root` if it ever stops opening.
- `meta.json` and every folder README state that the pictures are read in place and are not copied:
  about 69 GB, and moving them needs permission.

## Why

The dataset is not copied per experiment. One copy sits on the shared box, teammates have neither the
permission nor the disk to move it, and asking everyone to type the prefix by hand is how paths
diverge. Supplying the absolute path is the difference between a table that opens with no code and a
table that needs a helper first.

Keeping the bare name beside it is what makes the choice safe. A table keyed only on an absolute
path cannot be re-rooted, and this store has already moved once (`/home/pranayp` to `/data`). A stale
absolute path fails loudly and the fix is a one-line join.

## What was verified

- All 13,778 / 9,199 / 10,172 full paths exist on the box, checked by `os.path.isfile` over each
  published table.
- `image_full_path == images.root + image_path` for every row, now a verifier check in both split
  verifiers.
- Stripping the new column from each rebuilt table reproduces the previous file byte for byte, so
  the assignment, the labels and the row order did not move. `gates_4.csv` md5 is unchanged.

## Consequences

- The column can go stale if the picture root is ever moved. That is accepted: the bare name is
  authoritative, `md5` is the identity, and a rebuild regenerates the column from `images.root`.
- Adding the column changed every label table's md5. The old hashes in the docs were replaced.
- The folders were rebuilt in place, not versioned, because no experiment had consumed them yet.
  Once something reads a published split, a schema change gets a new folder instead.
