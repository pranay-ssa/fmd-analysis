"""Build the client-facing zip of the Clear model package.

The repository copy of the README carries the five-line repo header; the copy
inside the zip does not (reader-facing rule: no internal paths). Everything
else is byte-identical between the package folder and the zip.

Usage:
    env -u PYTHONPATH .venv/Scripts/python.exe reports/clear_model_package_20261215/build_zip.py
"""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "handover/FMD_Clear_Model_Package_20261215"
ARC = "FMD_Clear_Model_Package"
ZIP = ROOT / "handover/FMD_Clear_Model_Package_20261215.zip"
FILES = ["README.md", "predict.py", "config.json", "requirements.txt", "final.pt"]


def strip_repo_header(text):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            rest = lines[i + 1:]
            if rest and not rest[0].strip():
                rest = rest[1:]
            return "".join(rest)
    return text


def md5(data):
    return hashlib.md5(data).hexdigest()


def main():
    missing = [f for f in FILES if not (PKG / f).is_file()]
    if missing:
        raise SystemExit("missing package files: %s" % ", ".join(missing))
    cfg = json.loads((PKG / "config.json").read_text(encoding="utf-8"))
    if len(cfg["classes"]) != 11:
        raise SystemExit("config must hold 11 classes, found %d" % len(cfg["classes"]))

    readme = strip_repo_header((PKG / "README.md").read_text(encoding="utf-8"))
    if readme.startswith("---") or "handover/" in readme or "reports/" in readme:
        raise SystemExit("client README still carries internal metadata")

    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            if name == "README.md":
                data = readme.encode("utf-8")
            else:
                data = (PKG / name).read_bytes()
            z.writestr("%s/%s" % (ARC, name), data)
    print(ZIP)
    print("zip md5", md5(ZIP.read_bytes()))
    for name in FILES:
        src = (PKG / name).read_bytes()
        if name == "README.md":
            src = readme.encode("utf-8")
        print("  %-18s %10d bytes  md5 %s" % (name, len(src), md5(src)))


if __name__ == "__main__":
    main()
