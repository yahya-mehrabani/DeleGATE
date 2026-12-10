"""Phase 5 MVP: intake, DAG, selection, runner, states, I-4 distrust."""

import json

import pytest

from delegate.diagnostics import DiagnosticsEngine
from delegate.orchestration import (DagError, Orchestrator, load_task)
from delegate.orchestration.dag import validate_and_order
from delegate.orchestration.intake import Stage, Task, task_from_dict


def make_task(**overrides) -> Task:
    doc = json.load(open("examples/task-greeting.json"))
    doc.update(overrides)
    return task_from_dict(doc)


@pytest.fixture()
def diagnosed(state_root):
    """Give mock + echo fresh pass profiles so selection has eligible candidates."""
    engine = DiagnosticsEngine(state_root)
    engine.run("mock", backend="mock", mode="unattended_mock")
    engine.run("echo", backend="mock", mode="unattended_mock")
    return state_root


# ---- intake ---------------------------------------------------------------

def test_load_example_task():
    task = load_task("examples/task-greeting.json")
    assert task.task_id.startswith("t_") and len(task.stages) == 1
    assert task.pins[0]["adapter"] == "mock"


def test_intake_rejects_schema_violations(tmp_path):
    bad = json.load(open("examples/task-greeting.json"))
    bad["category"] = "poetry"
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    from delegate.orchestration.intake import IntakeError

    with pytest.raises(IntakeError):
        load_task(p)


def test_intake_rejects_unknown_fields(tmp_path):
    bad = json.load(open("examples/task-greeting.json"))
    bad["sneaky_field"] = True
    p = tmp_path / "bad2.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    from delegate.orchestration.intake import IntakeError

    with pytest.raises(IntakeError):
        load_task(p)


# ---- DAG ------------------------------------------------------------------

def _stage(sid, deps=(), index=0):
    return Stage(stage_id=sid, index=index, depends_on=list(deps),
                 worker_requirements={"category": "implementation"}, checks=[])


def test_dag_rejects_cycles():
    with pytest.raises(DagError):
        validate_and_order([_stage("a", ("b",)), _stage("b", ("a",))])


def test_dag_rejects_unknown_dependency():
    with pytest.raises(DagError):
        validate_and_order([_stage("a", ("missing",))])


def test_dag_rejects_depth_and_width_bounds():
    chain = [_stage("a"), _stage("b", ("a",)), _stage("c", ("b",)),
             _stage("d", ("c",)), _stage("e", ("d",)), _stage("f", ("e",))]
    with pytest.raises(DagError):  # depth 5 > 4
        validate_and_order(chain)
    wide = [_stage(f"w{i}", index=i) for i in range(9)]
    with pytest.raises(DagError):  # width 9 > 8
        validate_and_order(wide)


def test_dag_orders_topologically():
    order = validate_and_order([_stage("b", ("a",)), _stage("a"), _stage("c", ("a",))])
    assert order.index("a") < order.index("b")
    assert order.index("a") < order.index("c")


# ---- selection ------------------------------------------------------------

def test_pin_wins_and_trace_explains(diagnosed):
    orch = Orchestrator(diagnosed)
    task = make_task()  # pins mock
    stage = task.stages[0]
    sel = orch.selector.rank(task, stage)
    assert sel["chosen"] == "mock" and sel["pin_used"] is True
    assert sel["ranked"][0]["pinned"] is True
    assert sel["ranked"][0]["eligible"] is True


def test_unregistered_adapter_ineligible(diagnosed):
    orch = Orchestrator(diagnosed)
    task = make_task()
    sel = orch.selector.rank(task, task.stages[0])
    by_adapter = {c["adapter"]: c for c in sel["ranked"]}
    assert by_adapter["opencode"]["eligible"] is False
    assert any("profile" in r for r in by_adapter["opencode"]["reasons"])


def test_unattended_task_blocks_network_limited_adapter(state_root):
    """An opencode profile with unattended_ok=false -> ineligible for unattended.

    Uses a synthetic profile (registry directly) so the test does not depend on
    the live binary being installed; the live path is covered by diagnostics."""
    from delegate.core.ids import gen_id
    from delegate.registry import Registry

    registry = Registry(state_root / "registry")
    fp = registry.compute_fingerprint("opencode", "1.19.6", ["run", "--format", "json"],
                                      "none", {}, "temp_dir")
    registry.add_profile({
        "schema_version": "1.0", "profile_id": gen_id("p"), "adapter": "opencode",
        "adapter_version": "1.19.6", "fingerprint": fp,
        "captured_at": "2026-12-09T00:00:00Z",
        "ttl_expires_at": "2099-12-31T00:00:00Z", "verdict": "pass",
        "security_clearance": {"unattended_ok": False,
                               "reasons": ["live provider requires outbound network; "
                                           "verified jail blocks egress"]},
    })
    orch = Orchestrator(state_root)
    task = make_task()
    sel = orch.selector.rank(task, task.stages[0])
    by_adapter = {c["adapter"]: c for c in sel["ranked"]}
    assert by_adapter["opencode"]["eligible"] is False
    assert any("unattended" in r for r in by_adapter["opencode"]["reasons"])


# ---- runner ----------------------------------------------------------------

def test_runner_happy_path_review_state(diagnosed, source_repo):
    orch = Orchestrator(diagnosed)
    task = make_task()
    result = orch.run_task(task, source_repo)
    assert result["state"] == "review", result
    assert result["stages"][task.stages[0].stage_id] == "passed"
    events = orch.journal.read(task.task_id)
    types = [e["type"] for e in events]
    assert "run.policy_verdict" in types and "run.spawned" in types
    assert "stage.checks_completed" in types


def test_liar_worker_never_passes_checks(diagnosed, source_repo, monkeypatch):
    """I-4: claimed_done=true without the artifact fails objective checks."""
    from delegate.adapters.mock import MockWorkerAdapter
    from delegate.adapters import base as adapter_base

    orch = Orchestrator(diagnosed)
    # swap registered mock with liar behavior
    liar = MockWorkerAdapter(behavior="liar")
    original_get = adapter_base.get

    def fake_get(name):
        if name == "mock":
            return liar
        return original_get(name)

    monkeypatch.setattr("delegate.orchestration.runner.get_adapter", fake_get)
    task = make_task()
    result = orch.run_task(task, source_repo)
    assert result["state"] == "failed"
    stage = task.stages[0]
    assert result["stages"][stage.stage_id] == "failed"
    outcome = stage.attempts[-1]
    assert outcome["failure_code"] == "objective_checks_failed"


def test_failed_worker_retries_then_fails(diagnosed, source_repo, monkeypatch):
    from delegate.adapters.mock import MockWorkerAdapter
    from delegate.adapters import base as adapter_base

    orch = Orchestrator(diagnosed)
    crash = MockWorkerAdapter(behavior="crash")
    original_get = adapter_base.get

    def fake_get(name):
        return crash if name == "mock" else original_get(name)

    monkeypatch.setattr("delegate.orchestration.runner.get_adapter", fake_get)
    task = make_task()
    result = orch.run_task(task, source_repo)
    assert result["state"] == "failed"
    stage = task.stages[0]
    assert len(stage.attempts) == 2  # attempt_limit default 2
    assert stage.attempts[0]["failure_code"] == "worker_error"
    assert stage.attempts[1]["failure_code"] == "worker_error"


def test_concurrent_independent_stages(diagnosed, source_repo):
    doc = json.load(open("examples/task-greeting.json"))
    s1 = json.loads(json.dumps(doc["stages"][0]))
    s1["stage_id"] = "s_" + "a" * 32
    s2 = json.loads(json.dumps(doc["stages"][0]))
    s2["stage_id"] = "s_" + "b" * 32
    doc["stages"] = [s1, s2]
    task = task_from_dict(doc)
    orch = Orchestrator(diagnosed, max_concurrency=2)
    result = orch.run_task(task, source_repo)
    assert result["state"] == "review"
    assert all(v == "passed" for v in result["stages"].values())


def test_dependency_failure_skips_dependents(diagnosed, source_repo, monkeypatch):
    from delegate.adapters.mock import MockWorkerAdapter
    from delegate.adapters import base as adapter_base

    orch = Orchestrator(diagnosed)
    crash = MockWorkerAdapter(behavior="crash")
    original_get = adapter_base.get

    def fake_get(name):
        return crash if name == "mock" else original_get(name)

    monkeypatch.setattr("delegate.orchestration.runner.get_adapter", fake_get)
    doc = json.load(open("examples/task-greeting.json"))
    parent = json.loads(json.dumps(doc["stages"][0]))
    parent["stage_id"] = "s_" + "c" * 32
    child = json.loads(json.dumps(doc["stages"][0]))
    child["stage_id"] = "s_" + "d" * 32
    child["depends_on"] = [parent["stage_id"]]
    doc["stages"] = [parent, child]
    task = task_from_dict(doc)
    result = orch.run_task(task, source_repo)
    assert result["stages"][parent["stage_id"]] == "failed"
    assert result["stages"][child["stage_id"]] == "failed_by_dependency"
    assert result["state"] == "failed"


def test_artifacts_collected_for_passed_run(diagnosed, source_repo):
    orch = Orchestrator(diagnosed)
    task = make_task()
    orch.run_task(task, source_repo)
    stage = task.stages[0]
    outcome = stage.attempts[-1]
    paths = [a["path"] for a in outcome.get("artifacts", [])]
    assert "mock_output.txt" in paths
    assert "stdout.log" in paths


def test_human_accept_and_reject(diagnosed, source_repo):
    orch = Orchestrator(diagnosed)
    task = make_task()
    result = orch.run_task(task, source_repo)
    task_id = result["task_id"]
    assert orch.accept(task_id)["state"] == "accepted"
    events = orch.journal.read(task_id)
    assert any(e["type"] == "task.state_changed" and e["payload"].get("to") == "accepted"
               for e in events)
    # reject path: an accepted task can no longer be rejected (state gate)
    orch2 = Orchestrator(diagnosed)
    with pytest.raises(Exception) as exc:
        orch2.reject(task_id, reason="not good")
    assert "current is 'accepted'" in str(exc.value)
