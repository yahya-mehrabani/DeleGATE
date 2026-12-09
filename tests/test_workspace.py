"""Workspace provisioner: worktree lifecycle, path safety, artifacts (I-10, T-01)."""

import subprocess

import pytest

from delegate.workspace import (WorktreeProvisioner, collect_from_workspace,
                                collect_run_outputs)
from delegate.workspace.provisioner import WorkspaceError


def test_provision_and_release(source_repo, state_root):
    prov = WorktreeProvisioner(state_root / "workspaces")
    paths = prov.provision("ws_1", source_repo, "main")
    assert (paths.worktree / "README.md").exists()
    assert (paths.worktree / ".git").exists()  # worktree marker
    # diff base is empty (no changes)
    assert prov.diff_base(paths, source_repo) == ""
    prov.release(paths, source_repo)
    assert not paths.root.exists()


def test_refuse_duplicate_workspace(source_repo, state_root):
    prov = WorktreeProvisioner(state_root / "workspaces")
    paths = prov.provision("ws_dup", source_repo, "main")
    with pytest.raises(WorkspaceError):
        prov.provision("ws_dup", source_repo, "main")
    prov.release(paths, source_repo)


def test_worker_changes_visible_in_diff(source_repo, state_root):
    prov = WorktreeProvisioner(state_root / "workspaces")
    paths = prov.provision("ws_diff", source_repo, "main")
    (paths.worktree / "src" / "app.py").write_text("print('changed by worker')\n")
    diff = prov.diff_base(paths, source_repo)
    assert "changed by worker" in diff
    prov.release(paths, source_repo)


def test_artifacts_containment_and_hashing(tmp_path):
    ws = tmp_path / "ws"
    (ws / "sub").mkdir(parents=True)
    (ws / "sub" / "result.txt").write_text("worker output")
    outside = tmp_path / "outside.txt"
    outside.write_text("host secret")
    # symlink escape attempt: file in workspace pointing outside
    (ws / "escape.link").symlink_to(outside)
    arts = collect_from_workspace(ws, tmp_path / "artifacts")
    names = [a["path"] for a in arts]
    assert "sub/result.txt" in names
    assert all("escape.link" not in n for n in names)
    for a in arts:
        assert len(a["sha256"]) == 64 and a["bytes"] > 0


def test_artifacts_size_caps(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "big.bin").write_bytes(b"x" * (11 * 1024 * 1024))
    (ws / "small.txt").write_text("ok")
    arts = collect_from_workspace(ws, tmp_path / "artifacts", max_file=10 * 1024 * 1024)
    names = [a["path"] for a in arts]
    assert "small.txt" in names and "big.bin" not in names


def test_run_outputs_collected(tmp_path):
    run_dir = tmp_path / "runs" / "r_1"
    run_dir.mkdir(parents=True)
    (run_dir / "stdout.log").write_text("log line\n")
    (run_dir / "diff.patch").write_text("diff --git a/x b/x\n")
    arts = collect_run_outputs(run_dir, tmp_path / "artifacts")
    kinds = {a["kind"]: a["path"] for a in arts}
    assert kinds["log"] == "stdout.log" and kinds["diff"] == "diff.patch"
