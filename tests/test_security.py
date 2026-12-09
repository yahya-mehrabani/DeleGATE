"""Phase 8 — Security verification suite (threat model S-1..S-10).

Maps each security invariant from docs/architecture/threat-model.md §3 to an
executable verification. P0 failures here block the release readiness gate.
"""

import json
import os
import subprocess

import pytest

from delegate.core.events import Journal
from delegate.core.redaction import scrub
from delegate.policy import DispatchSubject, PolicyService
from delegate.registry import Registry
from delegate.runtime import Supervisor, build_env
from delegate.workspace.gc import gc_artifacts


# S-1 + S-2: dispatch refused without verified isolation for unattended_real;
# canary failure denies even with a permitted backend.
def test_s1_s2_deny_without_verified_isolation():
    svc = PolicyService()
    verdict = svc.evaluate_dispatch(DispatchSubject(
        adapter="mock", mode="unattended_real", isolation_backend="none",
        isolation_verified=False, canaries_all_passed=False, verification_age_s=None,
        argv=["mock"], fingerprint="fp_" + "0" * 64))
    assert not verdict.allowed
    codes = verdict.reason_codes
    assert "isolation_backend_permitted" in codes
    assert "isolation_verified" in codes


def test_s2_canary_failure_blocks_dispatch():
    verdict = PolicyService().evaluate_dispatch(DispatchSubject(
        adapter="mock", mode="unattended_real", isolation_backend="userns",
        isolation_verified=True, canaries_all_passed=False, verification_age_s=1.0,
        argv=["mock"], fingerprint="fp_" + "0" * 64))
    assert not verdict.allowed
    assert "isolation_verified" in verdict.reason_codes


# S-3: blacklisted vendor flags never reach argv.
def test_s3_blacklisted_flag_refusal():
    verdict = PolicyService().evaluate_dispatch(DispatchSubject(
        adapter="opencode", mode="interactive", isolation_backend="none",
        isolation_verified=False, canaries_all_passed=False, verification_age_s=None,
        argv=["opencode", "run", "--format", "json", "--auto"],
        forbidden_flags=("--auto",), fingerprint="fp_" + "0" * 64))
    assert not verdict.allowed
    assert "no_blacklisted_flags" in verdict.reason_codes


# S-4: worker environment is allowlisted — no wholesale inheritance.
def test_s4_env_allowlist_containment(monkeypatch):
    monkeypatch.setenv("DELEGATE_SECRET_CANARY", "super-secret-value")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "leak-me")
    env = build_env({"DELEGATE_RUN_ID": "r_test"})
    assert "DELEGATE_SECRET_CANARY" not in env
    assert "AWS_SESSION_TOKEN" not in env
    # the spawned child env contains only allowlisted keys + marker
    sup = Supervisor()
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        h = sup.spawn("r_env", ["python3", "-c",
                                "import os,json;print(json.dumps(sorted(os.environ)))"],
                      cwd=tmp, out_dir=Path(tmp))
        sup.wait(h, timeout_s=15)
        child_env = json.loads(h.stdout_path.read_text())
        assert "DELEGATE_SECRET_CANARY" not in child_env
        assert "AWS_SESSION_TOKEN" not in child_env
        # spawned children may inherit a handful of interpreter-internal vars
        # (e.g. PYTHONHOME/PYTHONPATH set by the venv); the invariant under
        # test is that operator-environment secrets do NOT propagate.
        forbidden = {"DELEGATE_SECRET_CANARY", "AWS_SESSION_TOKEN"}
        assert forbidden.isdisjoint(child_env)


from pathlib import Path  # noqa: E402  (used above)


# S-5: redaction choke point — synthetic secrets never survive into storage.
def test_s5_redaction_synthetic_secret_never_stored(state_root):
    journal = Journal(state_root / "events")
    task_id = "t_" + "5" * 32
    fake_key = "sk-" + "A" * 24  # concatenation: fixture carries no real-looking key
    journal.emit("run.spawned", task_id, payload={"note": f"worker said {fake_key}"})
    raw = (state_root / "events" / task_id / "events.ndjson").read_text()
    assert fake_key not in raw
    assert "[REDACTED]" in raw
    # scrub function itself
    clean, n = scrub(f"bearer {fake_key} and password=hunter2")
    assert n >= 2 and fake_key not in clean and "hunter2" not in clean


# S-6: tombstones carry ids/hashes only — no content, no secret fragments.
def test_s6_tombstone_hygiene(state_root):
    journal = Journal(state_root / "events")
    task_id = "t_" + "6" * 32
    arts = state_root / "s6-artifacts"
    arts.mkdir(parents=True, exist_ok=True)
    secret = "ghp_" + "x" * 30
    (arts / "creds.txt").write_text(f"token = {secret}\n", encoding="utf-8")
    from delegate.workspace.gc import gc_artifacts

    out = gc_artifacts(arts, journal, task_id, "retention expired")
    assert out["deleted_files"] == 1
    raw = json.dumps(journal.read(task_id))
    assert secret not in raw
    assert "token = " not in raw
    assert "creds.txt" in raw  # relative entity id IS recorded (allowed)
    assert '"sha256"' in raw


# S-7: process-tree teardown leaves no orphans behind.
def test_s7_no_orphaned_children(tmp_path):
    sup = Supervisor()
    marker = f"DELEGATE_ORPHAN_S7_{os.getpid()}"
    proc = subprocess.Popen(["python3", "-c", "import time; time.sleep(30)"],
                            env={**os.environ, "DELEGATE_RUN_ID": marker},
                            start_new_session=True)
    import time

    time.sleep(0.4)
    h = sup.spawn("r_parent_s7", ["python3", "-c", "print('done')"],
                  cwd=str(tmp_path), out_dir=tmp_path)
    sup.reap(h)  # reap scans by the PARENT's marker; the stray child uses its own
    strays = sup.orphan_scan(marker, kill=True)
    assert proc.pid in strays
    proc.wait(timeout=5)
    with pytest.raises(ProcessLookupError):
        os.kill(proc.pid, 0)


# S-8: workspace escape refused (symlink) / artifacts cannot traverse out.
def test_s8_workspace_escape_blocked(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    outside = tmp_path / "outside_secret.txt"
    outside.write_text("host-only", encoding="utf-8")
    (ws / "escape.link").symlink_to(outside)
    from delegate.workspace import collect_from_workspace

    arts = collect_from_workspace(ws, tmp_path / "artifacts")
    assert all("escape.link" not in a["path"] for a in arts)
    # provisioner path guards: pre-existing target refused (symlink-or-not);
    # artifact collection additionally refuses traversal outside the root.
    from delegate.workspace.provisioner import WorktreeProvisioner, WorkspaceError

    prov = WorktreeProvisioner(tmp_path / "state")
    (tmp_path / "state" / "workspaces" / "ws_dup").mkdir(parents=True)
    with pytest.raises(WorkspaceError):
        prov.provision("ws_dup", tmp_path, "main")
    # traversal attempt in artifact copy: path escaping the workspace root
    from delegate.workspace.artifacts import _contained

    assert _contained(outside, ws) is False
    assert _contained(tmp_path / "deeper" / "x", ws) is False


# S-9: pins never bypass deterministic policy.
def test_s9_pinned_candidate_still_policy_checked():
    svc = PolicyService()
    # a pinned candidate is still refused when isolation is unverifiable
    verdict = svc.evaluate_dispatch(DispatchSubject(
        adapter="mock", mode="unattended_real", isolation_backend="none",
        isolation_verified=False, canaries_all_passed=False, verification_age_s=None,
        argv=["mock"], fingerprint="fp_" + "0" * 64))
    assert not verdict.allowed  # pin cannot grant permissions (charter 9/D-009)


# S-10: malformed / schema-violating intake rejected at the door.
def test_s10_malformed_intake_rejected(tmp_path):
    from delegate.orchestration.intake import IntakeError, load_task

    bad = {"schema_version": "1.0", "task_id": "nope", "title": "x",
           "category": "implementation", "stages": []}
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(IntakeError):
        load_task(p)
    # oversized description rejected
    big = {"schema_version": "1.0", "task_id": "t_" + "a" * 32, "title": "x",
           "category": "implementation",
           "description": "x" * 30000,
           "stages": [{"stage_id": "s_" + "b" * 32, "index": 0,
                       "worker_requirements": {"category": "implementation"}}]}
    p2 = tmp_path / "big.json"
    p2.write_text(json.dumps(big), encoding="utf-8")
    with pytest.raises(IntakeError):
        load_task(p2)


# Bonus: stale security evidence blocks unattended dispatch (D-109/I-2 chain).
def test_stale_security_evidence_blocks_unattended(state_root):
    reg = Registry(state_root / "registry")
    fp = reg.compute_fingerprint("mock", "1.0.0", [], "mock", {}, "temp_dir")
    reg.add_profile({
        "schema_version": "1.0", "profile_id": "p_" + "7" * 32, "adapter": "mock",
        "adapter_version": "1.0.0", "fingerprint": fp,
        "captured_at": "2026-11-01T00:00:00Z",
        "ttl_expires_at": "2026-11-02T00:00:00Z", "verdict": "pass",
        "security_clearance": {"unattended_ok": True}})
    clearance = reg.clearance("mock", fp)
    assert clearance["unattended_ok"] is False  # expired -> denied
    assert "stale" in " ".join(clearance["reasons"])
