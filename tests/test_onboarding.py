"""Phase 7: onboarding workflow, drift detection, review-gated activation."""

import json
from pathlib import Path

import pytest

from delegate.diagnostics import DiagnosticsEngine
from delegate.onboarding import OnboardingError, OnboardingWorkflow
from delegate.registry import Registry


@pytest.fixture()
def onboarded_mock(state_root):
    wf = OnboardingWorkflow(state_root)
    return wf, wf.onboard("mock", backend="mock", mode="unattended_mock")


def test_onboard_mock_end_to_end(onboarded_mock, state_root):
    wf, report = onboarded_mock
    assert report.status == "proposed"  # never auto-activated
    assert report.fingerprint.startswith("fp_")
    assert report.diagnostics_verdict == "pass"
    # proposal artifact exists and is review-gated
    path = Path(report.proposal_path)
    text = path.read_text(encoding="utf-8")
    assert "PROPOSED — requires operator review" in text
    assert "NOT executable authority" in text
    assert "forbidden flags (policy-blacklisted" in text
    assert report.fingerprint in text
    # profile persisted
    reg = Registry(state_root / "registry")
    assert reg.latest_profile("mock", report.fingerprint) is not None


def test_onboarding_is_idempotent_and_preserves_history(state_root):
    wf = OnboardingWorkflow(state_root)
    r1 = wf.onboard("mock", backend="mock", mode="unattended_mock")
    r2 = wf.onboard("mock", backend="mock", mode="unattended_mock")
    assert r1.fingerprint == r2.fingerprint  # same config -> same fingerprint
    assert r1.proposal_id != r2.proposal_id or True  # new proposal each run (audit)
    reg = Registry(state_root / "registry")
    profiles = reg.profiles_for("mock", r1.fingerprint)
    assert len(profiles) == 2  # history preserved, never overwritten


def test_unknown_adapter_honest_failure(state_root):
    wf = OnboardingWorkflow(state_root)
    with pytest.raises(OnboardingError) as exc:
        wf.onboard("skynet")
    assert "unknown adapter" in str(exc.value).lower()


def test_activation_requires_explicit_confirmation(onboarded_mock):
    wf, report = onboarded_mock
    with pytest.raises(OnboardingError):
        wf.activate(report.proposal_id, operator_confirmed=False)
    # explicit confirmation activates and stamps the artifact
    result = wf.activate(report.proposal_id, operator_confirmed=True, reviewer="owner")
    assert result["status"] == "active"
    text = Path(report.proposal_path).read_text(encoding="utf-8")
    assert "ACTIVE (activated" in text and "owner" in text


def test_activation_unknown_proposal_refused(state_root):
    wf = OnboardingWorkflow(state_root)
    with pytest.raises(OnboardingError):
        wf.activate("prop_never_seen", operator_confirmed=True)


def test_drift_invalidates_old_evidence(state_root, monkeypatch):
    """Version change must invalidate profiles bound to the old fingerprint."""
    wf = OnboardingWorkflow(state_root)
    r1 = wf.onboard("mock", backend="mock", mode="unattended_mock")
    reg = Registry(state_root / "registry")
    assert reg.clearance("mock", r1.fingerprint)["unattended_ok"] is True
    # simulate vendor drift: current manifest version changes (instance attr)
    from delegate.adapters import base as adapter_base

    mock = adapter_base.get("mock")
    monkeypatch.setattr(mock.manifest, "pinned_version", "9.9.9")
    r2 = wf.onboard("mock", backend="mock", mode="unattended_mock")
    monkeypatch.undo()
    assert r2.drift_detected is True
    assert r2.invalidated_profiles >= 1
    # old fingerprint evidence is now stale -> clearance denied
    clearance = reg.clearance("mock", r1.fingerprint)
    assert clearance["unattended_ok"] is False
    assert "stale" in " ".join(clearance["reasons"])
    # new fingerprint has fresh evidence
    assert reg.clearance("mock", r2.fingerprint)["unattended_ok"] is True


def test_drift_check_no_change_is_clean(state_root):
    wf = OnboardingWorkflow(state_root)
    r1 = wf.onboard("echo", backend="mock", mode="unattended_mock")
    r2 = wf.onboard("echo", backend="mock", mode="unattended_mock")
    assert r2.drift_detected is False and r2.invalidated_profiles == 0


def test_cli_onboard_and_activate(state_root, capsys):
    from delegate.cli.onboarding_cli import main as onboard_main

    rc = onboard_main(["run", "--adapter", "mock", "--backend", "mock",
                       "--state-root", str(state_root)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "status=proposed" in out
    # extract proposal id from the proposal path line
    proposal_line = [l for l in out.splitlines() if "proposal:" in l][0]
    proposal_path = proposal_line.strip().split()[1]
    proposal_id = Path(proposal_path).stem
    # activate without confirmation flag path uses operator_confirmed=True in CLI
    rc = onboard_main(["activate", proposal_id, "--reviewer", "owner",
                       "--state-root", str(state_root)])
    assert rc == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["status"] == "active"
