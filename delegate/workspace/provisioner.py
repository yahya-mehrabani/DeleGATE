"""Workspace provisioner — one git worktree per run (threat T-14; lifecycle §5).

Path safety: canonicalized, contained under root, symlink refusal (I-10).
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


class WorkspaceError(Exception):
    pass


@dataclass
class WorkspacePaths:
    workspace_id: str
    root: Path
    worktree: Path
    artifacts: Path
    runs: Path
    base_ref: str


def _run_git(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        raise WorkspaceError(f"git {' '.join(args)} failed: {proc.stderr.strip()[:300]}")
    return proc.stdout.strip()


def _contained(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


class WorktreeProvisioner:
    def __init__(self, state_root: Path):
        self.state_root = Path(state_root)
        self.state_root.mkdir(parents=True, exist_ok=True)

    def provision(self, workspace_id: str, source_repo: Path, base_ref: str) -> WorkspacePaths:
        base = self.state_root / "workspaces" / workspace_id
        if base.exists() or base.is_symlink():
            raise WorkspaceError(f"workspace path already exists: {base}")
        base.mkdir(parents=True)
        worktree = base / "wt"
        artifacts = base / "artifacts"
        runs = base / "runs"
        for sub in (worktree, artifacts, runs):
            sub.mkdir()
        # symlink refusal before git touches disk
        if worktree.is_symlink() or not _contained(worktree, self.state_root):
            raise WorkspaceError("workspace path refused (symlink or escape)")
        _run_git(["worktree", "add", "--detach", str(worktree), base_ref], cwd=source_repo)
        return WorkspacePaths(
            workspace_id=workspace_id, root=base, worktree=worktree,
            artifacts=artifacts, runs=runs, base_ref=base_ref,
        )

    def diff_base(self, paths: WorkspacePaths, source_repo: Path) -> str:
        """Capture worker changes vs base ref (artifact handoff via git)."""
        diff = _run_git(["diff", paths.base_ref, "--binary"], cwd=paths.worktree)
        untracked = _run_git(["ls-files", "--others", "--exclude-standard"], cwd=paths.worktree)
        return diff + (f"\n# untracked files:\n# {untracked}" if untracked else "")

    def release(self, paths: WorkspacePaths, source_repo: Path) -> None:
        subprocess.run(["git", "worktree", "remove", "--force", str(paths.worktree)],
                       cwd=source_repo, capture_output=True, text=True, timeout=60)
        import shutil

        shutil.rmtree(paths.root, ignore_errors=True)
