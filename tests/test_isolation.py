"""Isolation providers: mock determinism, userns real canaries, fail-closed wrap."""

import os
import subprocess

import pytest

from delegate.isolation import MockIsolation, UserNsIsolation
from delegate.isolation.base import IsolationContext

USERNS_CANARIES = os.environ.get("DELEGATE_SKIP_USERNS_CANARIES") != "1"
unshare_ok = UserNsIsolation("/tmp/delegate-test-tmp").available()[0]


def test_mock_provider_full_pipeline():
    prov = MockIsolation()
    ctx = prov.build("iso-1", "/tmp")
    result = prov.verify(ctx)
    assert result.passed and result.canaries_all_passed
    assert len(result.canaries) == 5
    assert prov.wrap(["echo", "hi"], ctx) == ["echo", "hi"]
    prov.teardown(ctx)


def test_mock_provider_honest_limitations():
    result = MockIsolation().verify(MockIsolation().build("iso-2", "/tmp"))
    assert result.fs_enforced is False  # mock never claims fs enforcement
    assert any("unattended_real" in r for r in result.reasons)


@pytest.mark.skipif(not (USERNS_CANARIES and unshare_ok), reason="userns unavailable or skipped")
def test_userns_canaries_real(userns_provider):
    ctx = userns_provider.build("iso-canary", "/tmp")
    result = userns_provider.verify(ctx)
    assert result.passed, result.reasons
    assert result.fs_enforced is True
    by_name = {c.name: c for c in result.canaries}
    assert by_name["fs_escape"].passed
    assert by_name["mount_visibility"].passed
    assert by_name["net_egress"].passed
    assert by_name["proc_escape"].passed
    assert by_name["env_allowlist"].passed
    userns_provider.teardown(ctx)


@pytest.mark.skipif(not unshare_ok, reason="userns unavailable")
def test_userns_wrap_produces_unshare_argv(userns_provider):
    ctx = userns_provider.build("iso-wrap", "/tmp")
    wrapped = userns_provider.wrap(["echo", "hi"], ctx)
    assert wrapped[0] == "unshare"
    assert "--" in wrapped and wrapped[-2:] == ["echo", "hi"]


@pytest.mark.skipif(not unshare_ok, reason="userns unavailable")
def test_userns_run_inside_jail_fs_boundaries(userns_provider, tmp_path):
    """End-to-end: worker inside jail cannot see host marker, writes land in workspace."""
    ws = tmp_path / "ws"
    ws.mkdir()
    marker = tmp_path / "host_secret.txt"
    marker.write_text("host-only")
    ctx = userns_provider.build("iso-e2e", str(ws))
    result = userns_provider.verify(ctx)
    assert result.passed
    argv = userns_provider.wrap(["python3", "-c",
        "import os,json;print(json.dumps({'sees_marker': os.path.exists('/host_secret.txt'),"
        "'listing': sorted(os.listdir('/')), 'ws_writable': os.access('/workspace', os.W_OK)}))"], ctx)
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=60, cwd=str(ws))
    assert proc.returncode == 0, proc.stderr
    import json as _json

    data = _json.loads(proc.stdout.strip().splitlines()[-1])
    assert data["sees_marker"] is False
    assert "host_secret.txt" not in str(data["listing"])
    assert data["ws_writable"] is True
    userns_provider.teardown(ctx)


def test_userns_unavailable_fails_closed(userns_provider, monkeypatch):
    class BrokenProvider(UserNsIsolation):
        def available(self):
            return False, "unshare missing (simulated)"

    broken = BrokenProvider(userns_provider.state_root)
    ctx = broken.build("iso-x", "/tmp")
    result = broken.verify(ctx)
    assert not result.passed
    assert "unshare missing" in result.reasons[0]


def test_mock_ctx_isolation_fields():
    ctx = MockIsolation().build("iso-3", "/tmp", params={"x": 1})
    assert ctx.backend == "mock" and ctx.params == {"x": 1} and ctx.fs_enforced is False
