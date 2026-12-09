"""Supervisor: detached spawn, timeout, cancel, reap, orphan scan (I-7, I-8)."""

import os
import signal
import subprocess
import time

import pytest

from delegate.runtime import Supervisor, build_env
from delegate.runtime.supervisor import ALLOWED_ENV_KEYS


def test_build_env_is_allowlisted(monkeypatch):
    monkeypatch.setenv("SECRET_TOKEN", "should-not-pass")
    monkeypatch.setenv("PATH", "/usr/bin")
    env = build_env({"DELEGATE_RUN_ID": "r_test"})
    assert "SECRET_TOKEN" not in env
    assert env["PATH"] == "/usr/bin"
    assert env["DELEGATE_RUN_ID"] == "r_test"
    assert set(env) <= set(ALLOWED_ENV_KEYS)


def test_spawn_wait_exit_code(tmp_path):
    sup = Supervisor()
    h = sup.spawn("r_exit", ["python3", "-c", "print('hi')"], cwd=str(tmp_path), out_dir=tmp_path)
    rc = sup.wait(h, timeout_s=10)
    assert rc == 0
    assert h.stdout_path.read_text().strip() == "hi"


def test_timeout_kills_and_reaps(tmp_path):
    sup = Supervisor()
    h = sup.spawn("r_slow", ["python3", "-c", "import time; time.sleep(60)"],
                  cwd=str(tmp_path), out_dir=tmp_path)
    started = time.monotonic()
    rc = sup.wait(h, timeout_s=1.5)
    elapsed = time.monotonic() - started
    assert rc == -124 and h.timed_out
    assert elapsed < 5
    assert h.popen.poll() is not None  # reaped


def test_cancel_is_idempotent_and_reaps(tmp_path):
    sup = Supervisor()
    h = sup.spawn("r_cancel", ["python3", "-c", "import time; time.sleep(60)"],
                  cwd=str(tmp_path), out_dir=tmp_path)
    time.sleep(0.3)
    sup.cancel(h)
    first = h.popen.poll()
    sup.cancel(h)
    sup.cancel(h)
    assert first is not None


def test_process_group_spawn_detached(tmp_path):
    sup = Supervisor()
    h = sup.spawn("r_grp", ["python3", "-c", "import os; print(os.getpgrp())"],
                  cwd=str(tmp_path), out_dir=tmp_path)
    sup.wait(h, timeout_s=10)
    pgrp = int(h.stdout_path.read_text().strip())
    assert pgrp == h.popen.pid  # own process group (setsid)


def test_orphan_scan_kills_marker_processes(tmp_path):
    marker = f"DELEGATE_ORPHAN_TEST_{os.getpid()}"
    env = build_env({})
    proc = subprocess.Popen(["python3", "-c", "import time; time.sleep(30)", marker],
                            env={**os.environ, "DELEGATE_RUN_ID": marker},
                            start_new_session=True)
    time.sleep(0.5)
    sup = Supervisor()
    reaped = sup.orphan_scan(marker, kill=True)
    assert proc.pid in reaped
    proc.wait(timeout=5)  # collect zombie before kill(0) probe
    with pytest.raises(ProcessLookupError):
        os.kill(proc.pid, 0)
    # re-scan finds nothing
    assert sup.orphan_scan(marker, kill=False) == []


def test_spawn_error_surface(tmp_path):
    sup = Supervisor()
    h = sup.spawn("r_missing", ["/nonexistent-binary-xyz"], cwd=str(tmp_path), out_dir=tmp_path)
    rc = sup.wait(h, timeout_s=5)
    assert rc != 0
    assert "No such file" in h.stderr_path.read_text() or rc in (127, 126, -8)
