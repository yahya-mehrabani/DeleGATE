"""Artifact collection: contained copy + hashing + size caps (threat T-01/T-13)."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_RUN_BYTES = 200 * 1024 * 1024


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _contained(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def collect_from_workspace(workspace: Path, artifacts_dir: Path,
                           skip_dirs: tuple[str, ...] = (".git",),
                           max_file: int = MAX_FILE_BYTES,
                           max_run: int = MAX_RUN_BYTES) -> list[dict]:
    """Copy worker-produced files into artifacts dir with containment + caps."""
    collected: list[dict] = []
    total = 0
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    for src in sorted(workspace.rglob("*")):
        if not src.is_file() or src.is_symlink():
            continue
        if not _contained(src, workspace):
            continue  # escape attempt: silently excluded (event logged by caller)
        if any(part in skip_dirs for part in src.parts):
            continue
        size = src.stat().st_size
        if size > max_file or total + size > max_run:
            continue  # cap exceeded: excluded, never truncated silently
        rel = src.relative_to(workspace)
        dest = artifacts_dir / "files" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        total += size
        collected.append({
            "kind": "file", "path": str(rel), "sha256": sha256_of(dest),
            "bytes": size,
        })
    return collected


def collect_run_outputs(run_dir: Path, artifacts_dir: Path) -> list[dict]:
    """stdout/stderr/diff files for a run (redaction applied by caller before write)."""
    collected = []
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    for name in ("stdout.log", "stderr.log", "diff.patch", "events.ndjson"):
        src = run_dir / name
        if src.exists() and src.is_file():
            data = src.read_bytes()[: MAX_FILE_BYTES]
            dest = artifacts_dir / name
            dest.write_bytes(data)
            collected.append({
                "kind": "log" if name.endswith(".log") else "diff" if name == "diff.patch" else "events",
                "path": name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
            })
    return collected
