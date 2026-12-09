"""Data-lifecycle garbage collection with tombstone events (D-012, reliability §4).

Tombstones record ONLY: entity id, sha256, deletion reason, timestamp — never
content, never paths that could reveal secrets, never secret-derived metadata.
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path


def _sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def gc_artifacts(artifacts_dir: Path, journal, task_id: str, reason: str) -> dict:
    """Delete artifact files under artifacts_dir, emitting one tombstone event
    per deleted file (id = relative path, sha256 = pre-deletion hash)."""
    artifacts_dir = Path(artifacts_dir)
    deleted = 0
    if artifacts_dir.exists():
        for path in sorted(artifacts_dir.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            data = path.read_bytes()
            rel = path.relative_to(artifacts_dir)
            journal.emit("artifact.deleted", task_id,
                         payload={"entity_id": str(rel), "sha256": _sha256_of_bytes(data),
                                  "bytes": len(data), "reason": reason})
            path.unlink()
            deleted += 1
        # prune now-empty directories (content never logged)
        for sub in sorted(artifacts_dir.rglob("*"), reverse=True):
            if sub.is_dir() and not any(sub.iterdir()):
                sub.rmdir()
        if artifacts_dir.is_dir() and not any(artifacts_dir.iterdir()):
            artifacts_dir.rmdir()
    return {"deleted_files": deleted, "reason": reason}


def gc_workspace(workspace_root: Path, journal, task_id: str, reason: str) -> dict:
    """Tombstone + remove a workspace root directory tree (post-terminal cleanup)."""
    workspace_root = Path(workspace_root)
    file_count = 0
    if workspace_root.exists():
        for path in workspace_root.rglob("*"):
            if path.is_file() and not path.is_symlink():
                file_count += 1
        shutil.rmtree(workspace_root, ignore_errors=True)
    journal.emit("workspace.released", task_id,
                 payload={"entity_kind": "workspace", "files_removed": file_count,
                          "reason": reason, "content_recorded": False})
    return {"removed": workspace_root.exists() is False, "files_removed": file_count}
