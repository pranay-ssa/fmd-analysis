"""Copy the split tables named by the frozen run records into the local MLflow dataset store.

Reads every frozen-phase run record, collects the distinct split table md5 values, pulls
each table from the VM, and keeps it only when the md5 of the bytes equals the md5 the
run record carries. When the recorded path now holds a different md5 (for example after a
re-export), the script also checks the sibling folders whose name ends in that path plus
`_superseded_<date>`, and keeps the copy whose bytes match the recorded md5. The images
stay on the VM; only the split tables (a few MB each) are copied.

    python tools/mlflow_local/fetch_split_tables.py [--dest D:/mlflow/datasets]

Remote host: FMD_VM_HOST (default amd-a100-vm). Uses the Windows OpenSSH client.
Writes <dest>/<md5>/<file name> and <dest>/manifest.json.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import posixpath
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
VM_HOST = os.environ.get("FMD_VM_HOST", "amd-a100-vm")
SSH_EXE = os.environ.get("FMD_SSH_EXE", "C:/Windows/System32/OpenSSH/ssh.exe")


def collect_tables() -> dict:
    """Return {md5: {'paths': set, 'runs': set}} from the frozen run records."""
    tables: dict = {}

    def add(md5: str, path: str, run: str) -> None:
        entry = tables.setdefault(md5, {"paths": set(), "runs": set()})
        entry["paths"].add(path)
        entry["runs"].add(run)

    for f in sorted(glob.glob(str(REPO / "experiments/frozen_data_experiments/multilabel_lp10/runs/*/run.json"))):
        d = json.loads(Path(f).read_text())
        cfg = d.get("config", {})
        if cfg.get("table") and cfg.get("table_md5"):
            add(cfg["table_md5"], cfg["table"], d["run_id"])

    ss = REPO / "experiments/frozen_data_experiments/multilabel_cnn/runs/20261119_resnet50_224_seed42/stage_status.json"
    d = json.loads(ss.read_text())
    sp = d.get("split", {})
    if sp.get("labels_md5") and sp.get("path"):
        add(sp["labels_md5"], f"{sp['path']}/labels_17.csv", d["run_id"])
    return tables


def _wrap(path: str, body: str) -> str:
    """Run a shell body on the VM as pranayp for /home paths, as the login user for /data."""
    if path.startswith("/home/"):
        return f"sudo -n -u pranayp bash -c {shadow(body)}"
    return f"bash -c {shadow(body)}"


def shadow(text: str) -> str:
    return "'" + text.replace("'", "'\"'\"'") + "'"


def remote_run(command: str, out_file: Path | None = None) -> tuple[int, bytes, str]:
    if out_file is not None:
        with out_file.open("wb") as fh:
            proc = subprocess.run(
                [SSH_EXE, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", VM_HOST, command],
                stdout=fh, stderr=subprocess.PIPE,
            )
        return proc.returncode, b"", proc.stderr.decode("utf-8", "replace")
    proc = subprocess.run(
        [SSH_EXE, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", VM_HOST, command],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return proc.returncode, proc.stdout, proc.stderr.decode("utf-8", "replace")


def resolve_remote_path(recorded_path: str, md5: str) -> tuple[str | None, str]:
    """Find the remote file whose bytes hash to md5.

    Checks the recorded path and any sibling folder named <folder>_superseded_<date>
    that holds a file with the same name. Returns (path, note).
    """
    parent = posixpath.dirname(recorded_path)
    name = posixpath.basename(recorded_path)
    body = (
        f'for d in "{parent}" "{parent}"_superseded_*; do '
        f'p="$d/{name}"; [ -f "$p" ] && md5sum "$p"; done'
    )
    code, out, err = remote_run(_wrap(recorded_path, body))
    if code != 0 and not out:
        return None, err.strip()[:200]
    for line in out.decode("utf-8", "replace").splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0] == md5:
            found = parts[1].strip()
            note = "" if found == recorded_path else f"found under superseded folder {posixpath.dirname(found)}"
            return found, note
    return None, "no remote copy has the recorded md5"


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch frozen split tables from the VM")
    parser.add_argument("--dest", default=os.environ.get("MLFLOW_LOCAL_DATA", "D:/mlflow/datasets"))
    args = parser.parse_args()
    dest = Path(args.dest)
    dest.mkdir(parents=True, exist_ok=True)

    tables = collect_tables()
    manifest_path = dest / "manifest.json"
    manifest = {"tables": [], "not_found": []}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
    rows = {row["md5"]: row for row in manifest.get("tables", [])}
    missing: list = []

    for i, (md5, info) in enumerate(sorted(tables.items()), 1):
        recorded_path = sorted(info["paths"])[0]
        label = f"[{i}/{len(tables)}] {md5[:8]} {recorded_path}"
        if len(info["paths"]) > 1:
            print(f"WARNING: md5 {md5} is referenced by different paths: {sorted(info['paths'])}")
        target = dest / md5 / posixpath.basename(recorded_path)
        if target.exists() and hashlib.md5(target.read_bytes()).hexdigest() == md5:
            print(f"{label} -> already present")
            rows[md5]["vm_path"] = rows[md5].get("vm_path", recorded_path)
            continue

        remote_path, note = resolve_remote_path(recorded_path, md5)
        if not remote_path:
            print(f"{label} -> NOT FOUND: {note}")
            missing.append({"md5": md5, "recorded_path": recorded_path, "note": note, "runs": sorted(info["runs"])})
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        code, _, err = remote_run(_wrap(remote_path, f"cat '{remote_path}'"), out_file=target)
        if code != 0:
            target.unlink(missing_ok=True)
            print(f"{label} -> FAILED to copy: {err.strip()[:200]}")
            missing.append({"md5": md5, "recorded_path": recorded_path, "note": err.strip()[:200], "runs": sorted(info["runs"])})
            continue
        got = hashlib.md5(target.read_bytes()).hexdigest()
        if got != md5:
            target.unlink()
            print(f"{label} -> MD5 MISMATCH: record {md5}, pulled bytes {got}")
            missing.append({"md5": md5, "recorded_path": recorded_path, "note": f"pulled bytes md5 {got}", "runs": sorted(info["runs"])})
            continue
        print(f"{label} -> saved ({target.stat().st_size:,} bytes){' [' + note + ']' if note else ''}")
        rows[md5] = {
            "md5": md5,
            "recorded_path": recorded_path,
            "vm_path": remote_path,
            "local_path": target.as_posix(),
            "bytes": target.stat().st_size,
            "note": note,
            "runs": sorted(info["runs"]),
            "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    out = {"tables": [rows[k] for k in sorted(rows)], "not_found": missing}
    manifest_path.write_text(json.dumps(out, indent=1))
    print(f"manifest: {manifest_path} ({len(rows)} tables, {len(missing)} not found)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
