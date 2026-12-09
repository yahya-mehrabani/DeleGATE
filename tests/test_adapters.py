"""Adapters: mock behaviors, echo, parsing, manifests; dispatch via policy+supervisor."""

import json

import pytest

from delegate.adapters import TaskBrief, get, names
from delegate.adapters.mock import MockWorkerAdapter
from delegate.core.results import FailureCode
from delegate.policy import DispatchSubject, PolicyService
from delegate.runtime import Supervisor


@pytest.fixture()
def adapters_loaded():
    import delegate.adapters  # noqa: F401  (registers mock/echo/opencode)


def test_registry_has_deterministic_workers(adapters_loaded):
    assert set(names()) >= {"mock", "echo", "opencode"}


def test_mock_ok_behavior_end_to_end(tmp_path, adapters_loaded):
    adapter = MockWorkerAdapter(behavior="ok")
    brief = TaskBrief(run_id="r_" + "1" * 32, title="t", description="d", category="implementation")
    argv = adapter.build_argv(brief, str(tmp_path))
    sup = Supervisor()
    h = sup.spawn("r_" + "1" * 32, argv, cwd=str(tmp_path), out_dir=tmp_path / "runs")
    rc = sup.wait(h, timeout_s=15)
    assert rc == 0
    result = adapter.parse_output(h.stdout_path, h.stderr_path, rc, brief.run_id,
                                  workspace=str(tmp_path))
    assert result.status == "completed"
    assert result.claimed_done is True
    assert result.observed_model == "mock-deterministic-v1"
    assert (tmp_path / "mock_output.txt").exists()


def test_mock_crash_is_malformed_not_success(tmp_path, adapters_loaded):
    adapter = MockWorkerAdapter(behavior="crash")
    brief = TaskBrief(run_id="r_" + "2" * 32, title="t", description="d", category="debugging")
    argv = adapter.build_argv(brief, str(tmp_path))
    sup = Supervisor()
    h = sup.spawn(brief.run_id, argv, cwd=str(tmp_path), out_dir=tmp_path / "runs")
    rc = sup.wait(h, timeout_s=15)
    result = adapter.parse_output(h.stdout_path, h.stderr_path, rc, brief.run_id,
                                  workspace=str(tmp_path))
    assert result.status == "failed"
    assert result.claimed_done is False


def test_mock_liar_claim_is_recorded_but_not_trusted(tmp_path, adapters_loaded):
    """I-4: claimed_done=true without artifacts must never mean success."""
    adapter = MockWorkerAdapter(behavior="liar")
    brief = TaskBrief(run_id="r_" + "3" * 32, title="t", description="d", category="implementation")
    argv = adapter.build_argv(brief, str(tmp_path))
    sup = Supervisor()
    h = sup.spawn(brief.run_id, argv, cwd=str(tmp_path), out_dir=tmp_path / "runs")
    rc = sup.wait(h, timeout_s=15)
    result = adapter.parse_output(h.stdout_path, h.stderr_path, rc, brief.run_id,
                                  workspace=str(tmp_path))
    assert result.claimed_done is True  # recorded honestly
    # the objective check layer decides; here we assert no artifacts were produced
    from delegate.workspace import collect_from_workspace

    files = [a["path"] for a in collect_from_workspace(tmp_path, tmp_path / "arts",
                                                       skip_dirs=(".git", ".delegate*"))]
    # liar wrote nothing except its brief/result scaffolding
    assert "mock_output.txt" not in files


def test_mock_slow_hits_supervisor_timeout(tmp_path, adapters_loaded):
    adapter = MockWorkerAdapter(behavior="slow")
    brief = TaskBrief(run_id="r_" + "4" * 32, title="t", description="d", category="implementation")
    argv = adapter.build_argv(brief, str(tmp_path))
    sup = Supervisor()
    h = sup.spawn(brief.run_id, argv, cwd=str(tmp_path), out_dir=tmp_path / "runs")
    rc = sup.wait(h, timeout_s=1.0)
    assert rc == -124 and h.timed_out


def test_echo_end_to_end(tmp_path, adapters_loaded):
    adapter = get("echo")
    brief = TaskBrief(run_id="r_" + "5" * 32, title="t", description="echo me", category="documentation")
    argv = adapter.build_argv(brief, str(tmp_path))
    sup = Supervisor()
    h = sup.spawn(brief.run_id, argv, cwd=str(tmp_path), out_dir=tmp_path / "runs")
    rc = sup.wait(h, timeout_s=15)
    result = adapter.parse_output(h.stdout_path, h.stderr_path, rc, brief.run_id,
                                  workspace=str(tmp_path))
    assert result.status == "completed"
    assert "echo me" in (tmp_path / "echo.md").read_text()


def test_opencode_manifest_blacklist_and_parse(tmp_path, adapters_loaded):
    adapter = get("opencode")
    assert adapter.manifest.pinned_version == "1.19.6"
    assert "--auto" in adapter.manifest.forbidden_flags
    # parse: synthesize recorded JSONL streams (Phase 1 probe evidence shape)
    stdout = tmp_path / "stdout.log"
    stdout.write_text(
        '{"type":"step_start","sessionID":"ses_x","part":{}}\n'
        '{"type":"text","sessionID":"ses_x","part":{"type":"text","text":"task done"}}\n'
        '{"type":"step_finish","sessionID":"ses_x","part":{"reason":"stop","tokens":{"input":10,"output":2},"cost":0.0}}\n'
    )
    result = adapter.parse_output(stdout, tmp_path / "stderr.log", 0, "r_" + "6" * 32)
    assert result.status == "completed"
    assert result.summary == "task done"
    assert result.session_ids == ["ses_x"]
    assert result.metrics["tokens_in"] == 10


def test_opencode_parse_no_events_is_malformed(tmp_path, adapters_loaded):
    adapter = get("opencode")
    (tmp_path / "stdout.log").write_text("plain text noise\n")
    result = adapter.parse_output(tmp_path / "stdout.log", tmp_path / "stderr.log", 0, "r_x")
    assert result.status == "failed"
    assert result.failure_code == FailureCode.MALFORMED_OUTPUT.value


def test_manifest_only_adapters_refused_by_policy(adapters_loaded):
    from delegate.adapters.manifests import CLAUDE_CODE_MANIFEST, CODEX_MANIFEST

    assert "--dangerously-skip-permissions" in CLAUDE_CODE_MANIFEST.forbidden_flags
    assert "dangerously_bypass_approvals_and_sandbox" in CODEX_MANIFEST.forbidden_flags
    svc = PolicyService(config={"enabled_adapters": ["mock", "echo"]})
    for adapter in (CLAUDE_CODE_MANIFEST.adapter, CODEX_MANIFEST.adapter):
        verdict = svc.evaluate_dispatch(DispatchSubject(
            adapter=adapter, mode="unattended_real", isolation_backend="userns",
            isolation_verified=True, canaries_all_passed=True, verification_age_s=1.0,
            argv=[adapter], forbidden_flags=(), fingerprint="fp_" + "0" * 64))
        assert not verdict.allowed  # manifest-only: dispatch refused (B-002, D-104)


def test_forbidden_flag_blacklist_via_policy(adapters_loaded):
    adapter = get("opencode")
    verdict = PolicyService().evaluate_dispatch(DispatchSubject(
        adapter="opencode", mode="interactive", isolation_backend="none",
        isolation_verified=False, canaries_all_passed=False, verification_age_s=None,
        argv=adapter.build_argv(TaskBrief(run_id="r", title="t", description="d",
                                          category="implementation"), ".") + ["--auto"],
        forbidden_flags=adapter.manifest.forbidden_flags, fingerprint="fp_" + "0" * 64))
    assert not verdict.allowed
    assert "no_blacklisted_flags" in verdict.reason_codes
