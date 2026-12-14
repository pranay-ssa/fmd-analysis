"""Probe: base population per augmentation variant, sharper signature.

Read-only, piped to the VM. For a few copies per variant, the 64x64 signature is
compared against every PRISTINE_CONFIRMED picture and a sample of the frozen
store; the top match names the base population.
"""
import glob
import os

import numpy as np
from PIL import Image

ROOT = "/data/FMD_Data_26082026"
PRIST = os.path.join(ROOT, "frozen_data_20261117", "PRISTINE_CONFIRMED")
STORE = os.path.join(ROOT, "frozen_data_20261117", "images")
AUG = os.path.join(ROOT, "augmented_bmp", "8class_20261202")


def sig(path):
    a = np.asarray(Image.open(path).convert("L").resize((64, 64), Image.Resampling.BILINEAR),
                   dtype=np.float32)
    a = a - a.mean()
    n = np.linalg.norm(a)
    return a / n if n else a


def score(s, v):
    return max(float((s * v).sum()), float((s * v[:, ::-1]).sum()),
               float((s * v[::-1, ::-1]).sum()))


def main():
    pristine = [(os.path.basename(p), sig(p))
                for p in sorted(glob.glob(os.path.join(PRIST, "*.bmp")))]
    store = sorted(glob.glob(os.path.join(STORE, "*.bmp")))
    step = max(1, len(store) // 500)
    distract = [(os.path.basename(p), sig(p)) for p in store[::step]]
    print("pristine", len(pristine), "| store sample", len(distract), "of", len(store))

    for var in ("A", "B", "C", "D", "Dfull"):
        files = sorted(glob.glob(os.path.join(AUG, "*", f"*_{var}_*.bmp")))
        print(f"\n== variant {var}: {len(files)} files")
        for path in files[:3]:
            s = sig(path)
            bp, bn = max(((score(s, v), n) for n, v in pristine))
            bs, sn = max(((score(s, v), n) for n, v in distract))
            verdict = "PRISTINE" if bp > bs else "store"
            print(f"  {os.path.basename(path)[:56]}")
            print(f"    pristine {bp:.4f} ({bn[:44]})")
            print(f"    store    {bs:.4f} ({sn[:44]})  ->  {verdict}")


if __name__ == "__main__":
    main()
