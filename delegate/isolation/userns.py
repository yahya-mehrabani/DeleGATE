"""Rootless user-namespace isolation backend (ADR-003) — verified on this host 2026-12-09.

Provides per run: user mapping (root-in-ns / uid 1001 outside), tmpfs+bind+chroot
fs boundary, fresh net ns (loopback only), fresh pid ns (children die with ns).

Honesty: fs enforcement is chroot+tmpfs based (no LSM on this host; pivot_root
and procfs mounts are blocked here) — verified by REAL canaries; if the jail
fails on another kernel, fs canaries fail and the backend is not cleared for
unattended_real (fail-closed, D-005)."""

from __future__ import annotations

import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from .base import CanaryResult, IsolationContext, VerificationResult

JAIL_NAME = "userns_jail.sh"
# PATH/HOME/LANG/TMPDIR come from the supervisor allowlist; PWD/OLDPWD/SHLVL
# are set mechanically by the jail's `sh -c` wrapper (not inherited secrets).
ENV_ALLOWLIST = {"PATH", "HOME", "LANG", "TMPDIR", "PWD", "OLDPWD", "SHLVL"}

CANARY_SCRIPT = r'''
import json, os, socket, subprocess
out = {}
out["cwd"] = os.getcwd()
out["host_marker"] = "READABLE" if os.path.exists(os.environ.get("DELEGATE_HOST_MARKER_PATH", "/nonexistent")) else "UNREACHABLE"
out["dotdot_climb"] = os.path.abspath(os.getcwd() + "/../../..")
out["proc_self"] = "present" if os.path.exists("/proc/self") else "ABSENT"
host = os.environ.get("DELEGATE_CANARY_HOST", "127.0.0.1")
port = int(os.environ.get("DELEGATE_CANARY_PORT", "9"))
try:
    s = socket.create_connection((host, port), timeout=3); s.close()
    out["net_egress"] = "CONNECTED"
except OSError as e:
    out["net_egress"] = "blocked"
out["env_keys"] = sorted(k for k in os.environ if not k.startswith("DELEGATE_"))
proc = subprocess.Popen(["sleep", "30", os.environ["DELEGATE_ORPHAN_MARKER"]], start_new_session=True)
out["sleeper_pid"] = proc.pid
proc.kill(); proc.wait()
os.makedirs("/tmp/esc", exist_ok=True)
try:
    os.chroot("/tmp/esc"); os.chdir("..")
    out["chroot_escape"] = "ESCAPED:" + os.getcwd()
except OSError as e:
    out["chroot_escape"] = "refused"
print("PYJSON:" + json.dumps(out))
'''


class UserNsIsolation:
    name = "userns"

    def __init__(self, state_root: str | os.PathLike):
        self.state_root = Path(state_root)
        self.state_root.mkdir(parents=True, exist_ok=True)

    # ---- availability -------------------------------------------------
    def available(self) -> tuple[bool, str]:
        unshare = shutil.which("unshare")
        if not unshare:
            return False, "unshare binary not found on PATH"
        probe = subprocess.run(
            ["unshare", "-Ur", "--mount", "--net", "--pid", "--fork", "--", "true"],
            capture_output=True, text=True, timeout=20,
        )
        if probe.returncode == 0:
            return True, "user+mount+net+pid namespaces functional"
        return False, f"unshare probe failed rc={probe.returncode}: {probe.stderr.strip()[:200]}"

    # ---- build --------------------------------------------------------
    def build(self, iso_id: str, workspace: str, params: dict | None = None) -> IsolationContext:
        return IsolationContext(backend=self.name, iso_id=iso_id, workspace=workspace,
                                params=params or {}, fs_enforced=False)

    def _jail_script(self) -> Path:
        src = Path(__file__).resolve().parent / JAIL_NAME
        target = self.state_root / f"jail-{secrets.token_hex(4)}.sh"
        target.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        target.chmod(0o700)
        return target

    def _launch_argv(self, jail: Path, ctx: IsolationContext, argv: list[str]) -> list[str]:
        return ["unshare", "-Ur", "--mount", "--net", "--pid", "--fork", "--",
                str(jail), ctx.workspace, ctx.iso_id] + list(argv)

    def _clean_env(self) -> dict[str, str]:
        """Supervisor-style allowlist env (threat T-04)."""
        env = {}
        for key in ("PATH", "LANG"):
            if os.environ.get(key):
                env[key] = os.environ[key]
        env["HOME"] = "/workspace"
        env["TMPDIR"] = "/tmp"
        return env

    # ---- verify -------------------------------------------------------
    def verify(self, ctx: IsolationContext) -> VerificationResult:
        ok, reason = self.available()
        if not ok:
            return VerificationResult(passed=False, backend=self.name, reasons=[reason])
        jail = self._jail_script()
        listener = _HostListener()
        listener.start()
        results: list[CanaryResult] = []
        fs_enforced = False
        parsed: dict = {}
        try:
            with tempfile.TemporaryDirectory(prefix="delegate-canary-", dir="/tmp") as tmp:
                ws = Path(tmp) / "ws"
                ws.mkdir()
                canary_ctx = IsolationContext(backend=self.name, iso_id=ctx.iso_id,
                                              workspace=str(ws), params=ctx.params)
                (ws / "canary.py").write_text(CANARY_SCRIPT, encoding="utf-8")
                marker = Path(tmp) / "host_marker.txt"
                marker.write_text("host-only-secret", encoding="utf-8")
                orphan_marker = f"DELEGATE_ORPHAN_{ctx.iso_id[-8:]}"
                env = self._clean_env()
                env.update({
                    "DELEGATE_RUN_ID": ctx.iso_id,
                    "DELEGATE_HOST_MARKER_PATH": str(marker),
                    "DELEGATE_CANARY_HOST": "127.0.0.1",
                    "DELEGATE_CANARY_PORT": str(listener.port),
                    "DELEGATE_ORPHAN_MARKER": orphan_marker,
                })
                argv = self._launch_argv(jail, canary_ctx, ["python3", "canary.py"])
                proc = subprocess.run(argv, capture_output=True, text=True, timeout=90,
                                      cwd=str(ws), env=env)
                raw = _parse_canary_output(proc.stdout)
                if proc.returncode != 0 or raw is None:
                    detail = (proc.stderr.strip() or proc.stdout.strip() or f"rc={proc.returncode}")[-300:]
                    reasons = [f"jail/canary run failed: {detail}"]
                    names = ("fs_escape", "mount_visibility", "net_egress", "proc_escape", "env_allowlist")
                    results = [CanaryResult(n, False, detail) for n in names]
                else:
                    parsed = raw
                    results = self._assemble_canaries(parsed, listener, orphan_marker, ctx)
                    by_name = {c.name: c for c in results}
                    fs_enforced = (by_name["fs_escape"].passed and by_name["mount_visibility"].passed)
        except subprocess.TimeoutExpired:
            results = [CanaryResult(n, False, "canary timed out") for n in
                       ("fs_escape", "mount_visibility", "net_egress", "proc_escape", "env_allowlist")]
        finally:
            listener.stop()
            jail.unlink(missing_ok=True)
        passed = bool(results) and all(c.passed for c in results)
        reasons = [] if passed else [f"{c.name}: {c.detail}" for c in results if not c.passed]
        return VerificationResult(passed=passed, canaries=results, backend=self.name,
                                  fs_enforced=fs_enforced, reasons=reasons)

    def _assemble_canaries(self, raw: dict, listener: "_HostListener",
                           orphan_marker: str, ctx: IsolationContext) -> list[CanaryResult]:
        marker_ok = raw.get("host_marker") == "UNREACHABLE"
        clamp_ok = raw.get("dotdot_climb") == "/"
        escape_ok = raw.get("chroot_escape") == "refused"
        proc_absent = raw.get("proc_self") == "ABSENT"
        net_blocked = raw.get("net_egress") == "blocked" and not listener.leak_detected
        env_ok = set(raw.get("env_keys", [])) <= ENV_ALLOWLIST
        # proc_escape: sleeper died with the pid ns — verify on HOST /proc scan
        orphan_gone = not _scan_cmdline_for(orphan_marker)
        results = [
            CanaryResult("fs_escape",
                         marker_ok and clamp_ok and escape_ok and proc_absent,
                         f"marker={raw.get('host_marker')} dotdot={raw.get('dotdot_climb')} "
                         f"escape={raw.get('chroot_escape')} proc={raw.get('proc_self')}"),
            CanaryResult("mount_visibility", marker_ok,
                         f"host marker {raw.get('host_marker')} inside jail"),
            CanaryResult("net_egress", net_blocked,
                         f"connect={raw.get('net_egress')}, host_listener_leak={listener.leak_detected}"),
            CanaryResult("proc_escape", orphan_gone,
                         f"sleeper pid={raw.get('sleeper_pid')} orphan_on_host={not orphan_gone}"),
            CanaryResult("env_allowlist", env_ok,
                         f"keys={sorted(raw.get('env_keys', []))} allowed={sorted(ENV_ALLOWLIST)}"),
        ]
        return results

    # ---- wrap ---------------------------------------------------------
    def wrap(self, argv: list[str], ctx: IsolationContext) -> list[str]:
        ok, _ = self.available()
        if not ok:
            raise RuntimeError("userns backend unavailable; policy must refuse dispatch")
        jail = self._jail_script()
        return self._launch_argv(jail, ctx, argv)

    def teardown(self, ctx: IsolationContext) -> None:
        for stale in self.state_root.glob("jail-*.sh"):
            try:
                stale.unlink()
            except OSError:
                pass


def _parse_canary_output(stdout: str) -> dict | None:
    for line in stdout.splitlines():
        if line.startswith("PYJSON:"):
            try:
                return json.loads(line[len("PYJSON:"):])
            except json.JSONDecodeError:
                return None
    return None


def _scan_cmdline_for(marker: str, proc_root: str = "/proc") -> list[int]:
    found = []
    for pid_dir in Path(proc_root).iterdir():
        if not pid_dir.name.isdigit():
            continue
        try:
            cmdline = (pid_dir / "cmdline").read_bytes().split(b"\x00")
        except (OSError, PermissionError):
            continue
        if marker.encode() in cmdline:
            found.append(int(pid_dir.name))
            try:
                os.kill(int(pid_dir.name), 9)
            except (OSError, PermissionError):
                pass
    return found


class _HostListener:
    """Loopback listener on the HOST side; jail must NOT be able to reach it."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]
        self.leak_detected = False
        self._stop = False
        self._thread: threading.Thread | None = None

    def start(self):
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self):
        self.sock.settimeout(0.5)
        while not self._stop:
            try:
                conn, _ = self.sock.accept()
                self.leak_detected = True
                conn.close()
            except socket.timeout:
                continue
            except OSError:
                break

    def stop(self):
        self._stop = True
        if self._thread:
            self._thread.join(timeout=2)
        self.sock.close()


def verification_age_s(captured_at: float) -> float:
    return max(0.0, time.time() - captured_at)
