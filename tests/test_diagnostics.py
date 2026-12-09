"""Diagnostics engine: probe bundles, profiles, TTLs, clearance (Gate 4)."""

import json

import pytest

from delegate.diagnostics import DiagnosticsEngine
from delegate.registry import Registry


@pytest.fixture()
def engine(state_root):
    return DiagnosticsEngine(state_root)


def test_mock_full_profile_pass(engine, state_root):
    report = engine.run("mock", backend="mock", mode="unattended_mock")
    assert report.verdict == "pass", [p.detail for p in report.probes if not p.passed]
    assert report.unattended_ok is True
    names = {(p.category, p.name) for p in report.probes}
    assert ("static", "manifest_shape") in names
    assert ("static", "preflight") in names
    assert ("smoke", "smoke_dispatch") in names
    assert ("smoke", "result_schema_valid") in names
    assert ("conformance", "failure_taxonomy_mapping") in names
    # profile persisted + schema-valid + fingerprint bound
    reg = Registry(state_root / "registry")
    profile = reg.latest_profile("mock", report.fingerprint)
    assert profile is not None and profile["verdict"] == "pass"
    assert profile["ttl_expires_at"] > profile["captured_at"]
    assert profile["security_clearance"]["unattended_ok"] is True
    # evidence recorded
    assert any("diagnostics verdict=pass" in e["claim"] for e in reg.evidence())


def test_echo_profile_pass(engine, state_root):
    report = engine.run("echo", backend="mock", mode="unattended_mock")
    assert report.verdict == "pass", [p.detail for p in report.probes if not p.passed]
    assert report.unattended_ok is True


def test_opencode_smoke_live_interactive(engine, state_root):
    """Owner-authorized live smoke (D-104 scope). Requires opencode on PATH."""
    import shutil

    if not shutil.which("opencode"):
        pytest.skip("opencode binary not on PATH")
    report = engine.run("opencode", backend="none", mode="interactive")
    assert report.verdict in ("pass", "pass_with_limitations")
    assert report.unattended_ok is False  # net-ns blocks live provider; documented
    assert any("network" in r for r in report.clearance_reasons)
    reg = Registry(state_root / "registry")
    profile = reg.latest_profile("opencode", report.fingerprint)
    assert profile["verdict"] in ("pass", "pass_with_limitations")
    # vendor TTL = 24h (shorter than deterministic 7d)
    from delegate.diagnostics.engine import VENDOR_TTL_S, SMOKE_TTL_S

    assert VENDOR_TTL_S < SMOKE_TTL_S


def test_fingerprint_changes_with_backend(engine, state_root):
    r1 = engine.run("mock", backend="mock", mode="unattended_mock")
    r2 = engine.run("mock", backend="userns", mode="unattended_mock")
    assert r1.fingerprint != r2.fingerprint
    reg = Registry(state_root / "registry")
    assert reg.latest_profile("mock", r1.fingerprint) is not None
    assert reg.latest_profile("mock", r2.fingerprint) is not None


def test_stale_profile_detected(engine, state_root):
    report = engine.run("mock", backend="mock", mode="unattended_mock")
    reg = Registry(state_root / "registry")
    profile = reg.latest_profile("mock", report.fingerprint)
    # force expiry
    expired = {**profile, "ttl_expires_at": "1970-01-01T00:00:00Z"}
    (reg.root / "profiles" / f"{profile['profile_id']}.json").write_text(
        json.dumps(expired), encoding="utf-8")
    assert reg.is_current(expired) is False
    clearance = reg.clearance("mock", report.fingerprint)
    assert clearance["unattended_ok"] is False
    assert "stale" in " ".join(clearance["reasons"])


def test_policy_denied_adapter_keeps_skipped_reason(engine, state_root):
    # opencode NOT enabled by operator config -> smoke skipped with reason, honest verdict
    from delegate.diagnostics import DiagnosticsEngine as E

    restricted = E(state_root, policy_config={"enabled_adapters": ["mock", "echo"]})
    import shutil

    if not shutil.which("opencode"):
        pytest.skip("opencode binary not on PATH")
    report = restricted.run("opencode", backend="none", mode="interactive")
    assert report.verdict == "pass_with_limitations"
    skip = [p for p in report.probes if p.name == "smoke_dispatch"]
    assert skip and "skipped" in skip[0].detail


def test_cli_diagnostics_run_and_show(state_root, capsys):
    from delegate.cli.diagnostics_cli import main as diag_main

    rc = diag_main(["run", "--adapter", "mock", "--backend", "mock",
                    "--state-root", str(state_root)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "verdict=pass" in out
    rc = diag_main(["show", "--adapter", "mock", "--state-root", str(state_root)])
    assert rc == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["adapter"] == "mock" and doc["current"] is True


def test_cli_diagnostics_stale_listing(state_root, capsys):
    from delegate.cli.diagnostics_cli import main as diag_main

    diag_main(["run", "--adapter", "mock", "--backend", "mock",
               "--state-root", str(state_root)])
    capsys.readouterr()  # consume run output before parsing stale output
    # expire everything
    reg = Registry(state_root / "registry")
    for path in (reg.root / "profiles").glob("*.json"):
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["ttl_expires_at"] = "1970-01-01T00:00:00Z"
        path.write_text(json.dumps(doc), encoding="utf-8")
    rc = diag_main(["stale", "--state-root", str(state_root)])
    assert rc == 0
    stale = json.loads(capsys.readouterr().out)
    assert len(stale) >= 1
