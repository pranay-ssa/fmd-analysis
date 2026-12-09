#!/usr/bin/env python3
"""Inference pass over the clean picture population: 42 Clear plus 196 new pristine.

Scores one arm of the lens-presentation head on pictures that carry no label and
reports what the model fires on them. CPU only: 238 pictures at 224x224 do not
need the A100, and the box's nvidia-smi is broken pending a reboot.

    ssh amd-a100-vm 'sudo -n -u pranayp -H /usr/bin/python3.12 -' \
        < vm/ops/infer_clear_pristine.py

Reads nothing but the store manifest and the run's own checkpoint and
thresholds; writes results.csv and summary.json beside a chosen output folder.
"""
import argparse
import csv
import json
import statistics
import time
from pathlib import Path

STORE = Path("/data/FMD_Data_26082026/frozen_data_20261117")
DEFAULT_ARM = Path("/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/"
                   "20261204_resnet50_224_seed42_lp10aug2")
DEFAULT_OUT = Path("/home/pranayp/frozen_data_experiments/multilabel_lp10/"
                   "clear_inference_20261209")

# Order is the trainer's LP10_COLUMNS; the checkpoint's fc row order matches it.
COLUMNS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
           "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]


def truthy(value):
    return value.strip().lower() in ("1", "true", "yes")


def falsy(value):
    return value.strip().lower() in ("0", "false", "no")


def build_population():
    """The 42 Clear pictures of the store, then the 196 genuinely new pristine.

    Clear is the store's own flag: a Clear-folder picture with no mark. The
    pristine batch is the 200-picture delivery minus every content fingerprint
    the store already holds, which is 4 pictures.
    """
    store_rows = list(csv.DictReader(open(STORE / "manifest.csv", newline="")))
    clear = [r["basename"] for r in store_rows
             if truthy(r["is_clear_source"]) and falsy(r["has_marks"])]
    store_keys = {r["picture_key"].strip().lower() for r in store_rows}

    new, duplicates = [], []
    for r in csv.DictReader(open(STORE / "PRISTINE_CONFIRMED" / "manifest.csv",
                                 newline="")):
        name = Path(r["local_path"]).name
        if r["content_md5"].strip().lower() in store_keys:
            duplicates.append(name)
        else:
            new.append(name)

    items = ([("clear", STORE / "images" / n, n) for n in sorted(clear)]
             + [("pristine_new", STORE / "PRISTINE_CONFIRMED" / n, n)
                for n in sorted(new)])
    return items, duplicates


def load_arm(run_dir):
    import torch
    from torchvision import models

    thresholds = json.load(open(run_dir / "thresholds.json"))
    cuts = {c: float(th["threshold"])
            for c, th in thresholds["per_class"].items()}
    missing = [c for c in COLUMNS if c not in cuts]
    if missing:
        raise SystemExit(f"{run_dir}: thresholds.json is missing {missing}")

    model = models.resnet50(weights=None)
    model.fc = torch.nn.Linear(model.fc.in_features, len(COLUMNS))
    state = torch.load(run_dir / "final.pt", map_location="cpu",
                       weights_only=True)
    model.load_state_dict(state)
    model.eval()
    return model, cuts


def score(items, model, batch_size, threads):
    import torch
    from PIL import Image
    from torchvision import transforms

    torch.set_num_threads(threads)
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225]),
    ])

    # Every read that succeeds lands in `valid` and `scores` in the same order,
    # so the rows and the probability rows zip without relying on indices.
    scores, valid, failures = [], [], []
    started = time.time()
    with torch.no_grad():
        for start in range(0, len(items), batch_size):
            chunk = items[start:start + batch_size]
            tensors = []
            for group, path, name in chunk:
                try:
                    with Image.open(path) as img:
                        tensors.append(transform(img.convert("RGB")))
                    valid.append((group, path, name))
                except Exception as exc:          # a read failure is reported, not hidden
                    failures.append({"group": group, "name": name,
                                     "error": f"{type(exc).__name__}: {exc}"})
            if not tensors:
                continue
            scores.append(torch.sigmoid(model(torch.stack(tensors))).numpy())
    return numpy_concat(scores), valid, failures, time.time() - started


def numpy_concat(parts):
    import numpy as np
    return np.concatenate(parts, axis=0) if parts else np.zeros((0, len(COLUMNS)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", type=Path, default=DEFAULT_ARM)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--threads", type=int, default=16)
    args = parser.parse_args()

    items, duplicates = build_population()
    print(f"population: {len(items)} pictures "
          f"({sum(1 for g, _, _ in items if g == 'clear')} clear, "
          f"{sum(1 for g, _, _ in items if g == 'pristine_new')} pristine new); "
          f"{len(duplicates)} pristine duplicates excluded", flush=True)
    missing = [name for _, path, name in items if not path.is_file()]
    if missing:
        raise SystemExit(f"{len(missing)} pictures not on disk, first: {missing[0]}")

    model, cuts = load_arm(args.arm)
    print(f"arm: {args.arm.name}, cuts: "
          + ", ".join(f"{c}={cuts[c]:.2f}" for c in COLUMNS), flush=True)

    probs, valid, failures, elapsed = score(items, model, args.batch, args.threads)
    if failures:
        print(f"WARNING: {len(failures)} pictures failed to read", flush=True)
    print(f"scored {len(probs)} pictures in {elapsed:.1f}s "
          f"({len(probs) / max(elapsed, 1e-9):.1f} pictures/s)", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for (group, _path, name), p in zip(valid, probs):
        fired_chosen = [c for c in COLUMNS if p[COLUMNS.index(c)] >= cuts[c]]
        fired_half = [c for c in COLUMNS if p[COLUMNS.index(c)] >= 0.5]
        top = COLUMNS[int(p.argmax())]
        row = {"group": group, "name": name}
        row.update({c: round(float(p[COLUMNS.index(c)]), 6) for c in COLUMNS})
        row.update({
            "max_prob": round(float(p.max()), 6),
            "top_tag": top,
            "n_fired_chosen": len(fired_chosen),
            "fired_chosen": ";".join(fired_chosen),
            "n_fired_0.5": len(fired_half),
            "fired_0.5": ";".join(fired_half),
        })
        rows.append(row)

    fields = (["group", "name"] + COLUMNS
              + ["max_prob", "top_tag", "n_fired_chosen", "fired_chosen",
                 "n_fired_0.5", "fired_0.5"])
    with open(args.out / "results.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    summary = summarize(rows, cuts, args.arm, len(duplicates), elapsed, failures)
    with open(args.out / "summary.json", "w") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))


def summarize(rows, cuts, arm, n_duplicates, elapsed, failures):
    """What the arm fires on a population that carries no label at all."""
    out = {
        "arm": arm.name,
        "pictures": len(rows),
        "duplicates_excluded": n_duplicates,
        "seconds": round(elapsed, 1),
        "read_failures": len(failures),
        "cuts": cuts,
        "groups": {},
        "per_tag": {},
    }
    for group in ("clear", "pristine_new", "all"):
        subset = rows if group == "all" else [r for r in rows if r["group"] == group]
        if not subset:
            continue
        maxes = sorted(r["max_prob"] for r in subset)
        out["groups"][group] = {
            "pictures": len(subset),
            "with_any_tag_at_chosen_cut": sum(1 for r in subset
                                              if r["n_fired_chosen"] > 0),
            "with_any_tag_at_0.5": sum(1 for r in subset if r["n_fired_0.5"] > 0),
            "max_prob_min": maxes[0],
            "max_prob_median": round(statistics.median(maxes), 4),
            "max_prob_p90": maxes[min(len(maxes) - 1, int(0.9 * len(maxes)))],
            "max_prob_max": maxes[-1],
            "top_tag_counts": {
                t: sum(1 for r in subset if r["top_tag"] == t)
                for t in sorted({r["top_tag"] for r in subset},
                                key=lambda t: -sum(1 for r in subset
                                                   if r["top_tag"] == t))
            },
        }
    for c in COLUMNS:
        out["per_tag"][c] = {
            "cut": cuts[c],
            "fired_at_chosen_cut": sum(1 for r in rows if c in r["fired_chosen"].split(";")),
            "fired_at_0.5": sum(1 for r in rows if c in r["fired_0.5"].split(";")),
        }
    return out


if __name__ == "__main__":
    main()
