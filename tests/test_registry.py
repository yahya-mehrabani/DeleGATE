"""Registry: fingerprints, TTL, clearance, invalidation (D-109, I-5)."""

import datetime as _dt
import json
import uuid

import pytest

from delegate.registry import Registry


def make_profile(adapter="mock", fp="fp_" + "0" * 64, captured="2026-12-09T12:00:00Z",
                 ttl="2026-12-30T12:00:00Z", unattended_ok=True):
    return {
        "schema_version": "1.0", "profile_id": "p_" + uuid.uuid4().hex,
        "adapter": adapter, "adapter_version": "1.0.0", "fingerprint": fp,
        "captured_at": captured, "ttl_expires_at": ttl, "verdict": "pass",
        "security_clearance": {"unattended_ok": unattended_ok, "reasons": []},
    }


def test_fingerprint_binding_and_lookup(state_root):
    reg = Registry(state_root / "registry")
    fp = reg.compute_fingerprint("mock", "1.0.0", ["-c"], "mock", {}, "worktree")
    profile = make_profile(fp=fp)
    reg.add_profile(profile)
    assert reg.latest_profile("mock", fp)["profile_id"] == profile["profile_id"]
    assert reg.latest_profile("mock", "fp_" + "f" * 64) is None
    assert reg.profiles_for("echo") == []


def test_clearance_stale_profile_denies(state_root):
    reg = Registry(state_root / "registry")
    fp = reg.compute_fingerprint("mock", "1.0.0", [], "mock", {}, "worktree")
    past = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    soon = (_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    reg.add_profile(make_profile(fp=fp, captured=past, ttl=soon))
    clearance = reg.clearance("mock", fp)
    assert clearance["unattended_ok"] is True  # not yet expired
    import time as _t

    _t.sleep(1.2)
    clearance = reg.clearance("mock", fp)
    assert clearance["unattended_ok"] is False
    assert "stale" in " ".join(clearance["reasons"])


def test_clearance_no_profile_denies(state_root):
    reg = Registry(state_root / "registry")
    clearance = reg.clearance("mock", "fp_" + "e" * 64)
    assert clearance["unattended_ok"] is False
    assert clearance["reasons"] == ["no profile for fingerprint"]


def test_invalidate_fingerprint_marks_all_stale(state_root):
    reg = Registry(state_root / "registry")
    fp = reg.compute_fingerprint("mock", "1.0.0", [], "userns", {}, "worktree")
    p1 = reg.add_profile(make_profile(fp=fp))
    p2 = reg.add_profile(make_profile(fp=fp))
    count = reg.invalidate_fingerprint(fp, "kernel change detected")
    assert count == 2
    for profile in (p1, p2):
        doc = json.loads((reg.root / "profiles" / f"{profile['profile_id']}.json").read_text())
        assert doc["verdict"] == "not_tested"
        assert doc["ttl_expires_at"] == "1970-01-01T00:00:00Z"
        assert "invalidated: kernel change" in doc["notes"]
    assert reg.clearance("mock", fp)["unattended_ok"] is False


def test_evidence_roundtrip_and_labels(state_root):
    reg = Registry(state_root / "registry")
    doc = reg.add_evidence("OpenCode 1.19.6 emits JSONL headlessly", "observed",
                           {"type": "local_probe", "date_accessed": "2026-12-09"},
                           confidence="high")
    all_ev = reg.evidence()
    assert doc in all_ev
    with pytest.raises(Exception):
        reg.add_evidence("bad", "definitely_true",
                         {"type": "local_probe", "date_accessed": "2026-12-09"})


def test_profile_schema_enforced(state_root):
    reg = Registry(state_root / "registry")
    bad = make_profile()
    del bad["captured_at"]
    with pytest.raises(Exception):
        reg.add_profile(bad)
