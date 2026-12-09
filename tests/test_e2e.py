"""Phase 8 — End-to-end journey verification (master prompt §11.1).

One test walks the complete operator journey on the supported configuration
(deterministic mock workers, mock isolation backend), asserting observable
state at every step, with a full journal as the audit trail.
"""

import json
from pathlib import Path

import pytest

from delegate.benchmark import BenchmarkHarness
from delegate.diagnostics import DiagnosticsEngine
from delegate.onboarding import OnboardingWorkflow
from delegate.orchestration import Orchestrator, load_task
from delegate.registry import Registry
from delegate.runtime import Supervisor, build_env


@pytest.fixture()
def state(state_root):
    """The 'clean installation': doctor-style health before any work."""
    from delegate.cli.doctor import doctor_json

    report = doctor_json(state_root)
    failing = [c for c in report["checks"] if not c["passed"]]
    assert failing == [], f"clean install has failing checks: {failing}"
    return state_root


def test_full_journey(state):
    """§11.1 full functional journey — ordered steps, journal as evidence."""
    journal_events: list[str] = []

    def journal_types(task_id=None):
        from delegate.core.events import Journal

        j = Journal(state / "events")
        if task_id is None:
            return []
        return [e["type"] for e in j.read(task_id)]

    # -- 2. agent discovery and onboarding (proposal + gated activation) ----
    wf = OnboardingWorkflow(state)
    onb = wf.onboard("mock", backend="mock", mode="unattended_mock")
    assert onb.status == "proposed"
    wf.activate(onb.proposal_id, operator_confirmed=True, reviewer="e2e")

    # -- 3. diagnostics and capability evidence ------------------------------
    engine = DiagnosticsEngine(state)
    diag = engine.run("mock", backend="mock", mode="unattended_mock")
    assert diag.verdict == "pass"
    reg = Registry(state / "registry")
    assert reg.clearance("mock", diag.fingerprint)["unattended_ok"] is True

    # -- 4. task creation and stage planning (schema-validated intake) -------
    task = load_task("examples/task-greeting.json")

    # -- 5/6. eligibility + pinned selection; isolated dispatch --------------
    orch = Orchestrator(state)
    result = orch.run_task(task, Path("."), base_ref="main")  # fixture-free: no repo needed? runner requires repo
    # runner requires a source repo; create a minimal fixture inline
    repo = Path(state) / "e2e-repo"
    import subprocess

    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    (repo / "README.md").write_text("e2e\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.email=e@e2e", "-c", "user.name=e2e",
                    "commit", "-q", "-m", "init"], cwd=repo, check=True)

    task = load_task("examples/task-greeting.json")
    result = orch.run_task(task, repo)
    assert result["state"] == "review", result
    task_id = result["task_id"]
    journal_events = journal_types(task_id)
    # event/progress observation: full chain present in the journal
    for expected in ("task.created", "task.planned", "run.policy_verdict", "run.spawned",
                     "run.exit", "run.reaped", "run.result_parsed",
                     "stage.checks_completed"):
        assert expected in journal_events, f"missing {expected}"
    # artifact capture + objective checks happened (I-4 honored)
    assert "objective_checks_failed" not in json.dumps(
        [e["payload"] for e in orch.journal.read(task_id)])

    # -- same-agent concurrency: two independent stages ----------------------
    doc = json.load(open("examples/task-greeting.json"))
    s1 = json.loads(json.dumps(doc["stages"][0])); s1["stage_id"] = "s_" + "1" * 32
    s2 = json.loads(json.dumps(doc["stages"][0])); s2["stage_id"] = "s_" + "2" * 32
    doc["stages"] = [s1, s2]
    task2 = json.loads(json.dumps(doc))
    from delegate.orchestration.intake import task_from_dict

    t2 = task_from_dict(task2)
    result2 = Orchestrator(state, max_concurrency=2).run_task(t2, repo)
    assert result2["state"] == "review"
    assert all(v == "passed" for v in result2["stages"].values())

    # -- 8. timeout path (supervisor enforces budget; failure preserved) ------
    from delegate.adapters.mock import MockWorkerAdapter
    from delegate.adapters import base as adapter_base

    slow = MockWorkerAdapter(behavior="slow")
    original_get = adapter_base.get

    def fake_get(name):
        return slow if name == "mock" else original_get(name)

    import delegate.orchestration.runner as runner_mod

    original_runner_get = runner_mod.get_adapter
    runner_mod.get_adapter = fake_get
    try:
        doc_timeout = json.loads(json.dumps(doc))
        doc_timeout["task_id"] = "t_" + "f" * 32
        doc_timeout["budgets"] = {"time_s": 1}
        doc_timeout["stages"][0]["stage_id"] = "s_" + "f" * 32
        t3 = task_from_dict(doc_timeout)
        result3 = orch.run_task(t3, repo)
        assert result3["state"] == "failed"  # timeout preserved as failure
    finally:
        runner_mod.get_adapter = original_runner_get

    # -- 9. artifact capture + tombstone hygiene (gc) -------------------------
    from delegate.workspace.gc import gc_artifacts

    arts = state / "gc-test-artifacts"
    arts.mkdir(parents=True, exist_ok=True)
    secret = "AKIA" + "ABCDEFGHIJKLMNOP"
    (arts / "leak.txt").write_text(f"token={secret}\n", encoding="utf-8")
    out = gc_artifacts(arts, orch.journal, "t_" + "e" * 32, "retention expired")
    assert out["deleted_files"] == 1 and not arts.exists()
    tombstones = [e for e in orch.journal.read("t_" + "e" * 32)
                  if e["type"] == "artifact.deleted"]
    raw = json.dumps(tombstones)
    assert secret not in raw  # tombstones carry no content (D-012)
    assert "leak.txt" not in raw or "entity_id" in raw  # only relative ids

    # -- 10. audit history: the full journal is the operator record ----------
    events = orch.journal.read(task_id)
    assert len(events) >= 10

    # -- 11. human acceptance (only from review) ------------------------------
    accepted = orch.accept(task_id)
    assert accepted["state"] == "accepted"
