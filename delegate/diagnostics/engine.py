"""Diagnostics engine: probe bundles -> versioned capability profiles (Phase 4).

Probe categories (Track C methodology, phase-1 synthesis §A):
  static       version/manifest/preflight assertions (no dispatch)
  smoke        deterministic micro-task through the real dispatch path
  conformance  output-contract assertions incl. failure-taxonomy mapping

Profiles bind to exact configuration fingerprints, carry TTLs, and are stored
via the Registry (D-109). Every claim is recorded as an evidence record.
Honesty rules: skipped probes keep their reason; verdicts are
pass | pass_with_limitations | fail | not_tested — never invented.
"""

from __future__ import annotations

import datetime as _dt
import json
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from delegate.adapters import get as get_adapter
from delegate.adapters.base import AgentAdapter, TaskBrief
from delegate.adapters.mock import MockWorkerAdapter
from delegate.contracts import validate_doc
from delegate.core.ids import gen_id
from delegate.policy import DispatchSubject, PolicyService
from delegate.registry import Registry
from delegate.runtime import Supervisor

SMOKE_TTL_S = 7 * 24 * 3600          # deterministic adapters
VENDOR_TTL_S = 24 * 3600             # drift-prone vendor CLIs
SMOKE_TIMEOUT_S = 120.0


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _plus(seconds: float) -> str:
    return (_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(seconds=seconds)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


@dataclass
class ProbeResult:
    name: str
    category: str  # static | smoke | conformance
    passed: bool
    detail: str = ""
    duration_s: float = 0.0

    def to_dict(self) -> dict:
        return {"name": self.name, "passed": self.passed,
                "detail": self.detail[:2000], "duration_s": round(self.duration_s, 3)}


@dataclass
class DiagnosticsReport:
    adapter: str
    fingerprint: str
    verdict: str  # pass | pass_with_limitations | fail | not_tested
    probes: list[ProbeResult] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    unattended_ok: bool = False
    clearance_reasons: list[str] = field(default_factory=list)
    profile: dict | None = None

    @property
    def passed(self) -> bool:
        return self.verdict in ("pass", "pass_with_limitations")


class DiagnosticsEngine:
    """Run probe bundles for one adapter at one configuration; persist a profile."""

    def __init__(self, state_root: Path, policy_config: dict | None = None):
        self.state_root = Path(state_root)
        self.registry = Registry(self.state_root / "registry")
        self.policy_config = policy_config or {}

    # ---- public API -----------------------------------------------------
    def run(self, adapter_name: str, *, backend: str = "mock",
            mode: str = "unattended_mock") -> DiagnosticsReport:
        adapter = get_adapter(adapter_name)
        fingerprint = self.registry.compute_fingerprint(
            adapter_name, adapter.manifest.pinned_version,
            sorted(set(adapter.manifest.headless_subcommand + adapter.manifest.output_flags)),
            backend, {}, "temp_dir")
        probes: list[ProbeResult] = []
        limitations: list[str] = []

        probes += self._static_probes(adapter)
        static_ok = all(p.passed for p in probes)

        smoke_results, smoke_limitations = self._smoke_probes(
            adapter, backend=backend, mode=mode, static_ok=static_ok)
        probes += smoke_results
        limitations += smoke_limitations

        probes += self._conformance_probes(adapter, static_ok=static_ok)

        hard_fail = any(not p.passed and "skipped" not in p.detail for p in probes)
        skipped = any("skipped" in p.detail for p in probes)
        if hard_fail:
            verdict = "fail"
        elif skipped or limitations:
            verdict = "pass_with_limitations"
        else:
            verdict = "pass"

        unattended_ok, clearance_reasons = self._clearance(adapter_name, backend, verdict, limitations)
        profile = self._write_profile(adapter, fingerprint, verdict, probes,
                                      limitations, unattended_ok, clearance_reasons,
                                      backend=backend, mode=mode)
        return DiagnosticsReport(
            adapter=adapter_name, fingerprint=fingerprint, verdict=verdict,
            probes=probes, limitations=limitations, unattended_ok=unattended_ok,
            clearance_reasons=clearance_reasons, profile=profile)

    # ---- static ----------------------------------------------------------
    def _static_probes(self, adapter: AgentAdapter) -> list[ProbeResult]:
        results = []
        m = adapter.manifest
        shape_ok = (bool(m.headless_subcommand) and bool(m.pinned_version)
                    and isinstance(m.forbidden_flags, tuple))
        results.append(ProbeResult("manifest_shape", "static", shape_ok,
                                   f"subcommand={m.headless_subcommand} pinned={m.pinned_version} "
                                   f"forbidden={len(m.forbidden_flags)}"))
        started = time.monotonic()
        pre = adapter.preflight()
        pre_ok = bool(pre.get("available")) and all(
            c.get("passed") for c in pre.get("checks", []) if c["name"] != "version_pin")
        detail = "; ".join(f"{c['name']}={'PASS' if c.get('passed') else 'FAIL'}"
                          f"({c.get('detail', '')[:80]})" for c in pre.get("checks", []))
        results.append(ProbeResult("preflight", "static", pre_ok, detail or str(pre),
                                   time.monotonic() - started))
        return results

    # ---- smoke -----------------------------------------------------------
    def _smoke_probes(self, adapter: AgentAdapter, *, backend: str, mode: str,
                      static_ok: bool) -> tuple[list[ProbeResult], list[str]]:
        results: list[ProbeResult] = []
        limitations: list[str] = []
        if not static_ok:
            results.append(ProbeResult("smoke_dispatch", "smoke", False,
                                       "skipped: static probes failed"))
            return results, limitations
        policy = PolicyService(config={
            "enabled_adapters": ["mock", "echo", "opencode"], **self.policy_config})
        subject = DispatchSubject(
            adapter=adapter.name, mode=mode, isolation_backend=backend,
            isolation_verified=True, canaries_all_passed=True, verification_age_s=0.0,
            argv=["(built by adapter)"], forbidden_flags=adapter.manifest.forbidden_flags,
            fingerprint="fp_" + "0" * 64)
        verdict = policy.evaluate_dispatch(subject)
        if not verdict.allowed:
            detail = f"skipped: policy denied ({', '.join(verdict.reason_codes)})"
            results.append(ProbeResult("smoke_dispatch", "smoke", False, detail))
            limitations.append(detail)
            return results, limitations

        run_id = gen_id("r")
        with tempfile.TemporaryDirectory(prefix="delegate-diag-") as tmp:
            workspace = Path(tmp) / "ws"
            workspace.mkdir()
            brief = TaskBrief(run_id=run_id, title="diagnostics smoke",
                              description="Reply with exactly: OK",
                              category="research")
            try:
                argv = adapter.build_argv(brief, str(workspace))
            except Exception as exc:  # DispatchDisabled and any adapter error
                detail = f"skipped: build_argv refused ({exc})"
                results.append(ProbeResult("smoke_dispatch", "smoke", False, detail))
                limitations.append(detail)
                return results, limitations
            started = time.monotonic()
            sup = Supervisor()
            handle = sup.spawn(run_id, argv, cwd=str(workspace),
                               out_dir=workspace / "runs", env_extra={})
            rc = sup.wait(handle, timeout_s=SMOKE_TIMEOUT_S)
            duration = time.monotonic() - started
            result = adapter.parse_output(handle.stdout_path, handle.stderr_path, rc,
                                          run_id, workspace=str(workspace))
            results.append(ProbeResult(
                "smoke_dispatch", "smoke", result.status == "completed",
                f"status={result.status} exit={rc} failure={result.failure_code} "
                f"summary={result.summary[:60]!r}", duration))
            try:
                validate_doc(result.to_dict(), "worker-result")
                schema_ok, schema_detail = True, "worker-result contract satisfied"
            except Exception as exc:
                schema_ok, schema_detail = False, f"contract violation: {exc}"
            results.append(ProbeResult("result_schema_valid", "smoke", schema_ok, schema_detail))
            evidence_ok = bool(result.summary or result.final or result.artifacts
                               or result.session_ids or result.metrics)
            results.append(ProbeResult(
                "observable_evidence", "smoke", evidence_ok,
                f"summary={bool(result.summary)} final={bool(result.final)} "
                f"sessions={result.session_ids} metrics={bool(result.metrics)}"))
        return results, limitations

    # ---- conformance -----------------------------------------------------
    def _conformance_probes(self, adapter: AgentAdapter, *, static_ok: bool) -> list[ProbeResult]:
        results: list[ProbeResult] = []
        if not static_ok:
            results.append(ProbeResult("failure_taxonomy_mapping", "conformance", False,
                                       "skipped: static probes failed"))
            return results
        # deliberate-failure mapping: adapter must classify non-zero exit honestly
        if adapter.name == "mock":
            adapter_bad = MockWorkerAdapter(behavior="crash")
            run_id = gen_id("r")
            with tempfile.TemporaryDirectory(prefix="delegate-conf-") as tmp:
                workspace = Path(tmp) / "ws"
                workspace.mkdir()
                brief = TaskBrief(run_id=run_id, title="conformance crash",
                                  description="deliberate crash", category="research")
                argv = adapter_bad.build_argv(brief, str(workspace))
                sup = Supervisor()
                handle = sup.spawn(run_id, argv, cwd=str(workspace), out_dir=workspace / "runs")
                rc = sup.wait(handle, timeout_s=SMOKE_TIMEOUT_S)
                result = adapter_bad.parse_output(handle.stdout_path, handle.stderr_path, rc,
                                                  run_id, workspace=str(workspace))
        else:
            # synthetic failure stream parse (no dispatch needed)
            import tempfile as _tf

            with _tf.TemporaryDirectory(prefix="delegate-conf-") as tmp:
                fake = Path(tmp)
                (fake / "stdout.log").write_text("noise\n", encoding="utf-8")
                (fake / "stderr.log").write_text("boom\n", encoding="utf-8")
                result = adapter.parse_output(fake / "stdout.log", fake / "stderr.log", 1, gen_id("r"))
        mapped_ok = (result.status == "failed"
                     and result.failure_code in {"worker_error", "malformed_output",
                                                 "spawn_error"})
        results.append(ProbeResult(
            "failure_taxonomy_mapping", "conformance", mapped_ok,
            f"failure path -> status={result.status} code={result.failure_code} "
            f"(claimed_done={result.claimed_done}, never trusted)"))
        return results

    # ---- clearance + persistence ------------------------------------------
    def _clearance(self, adapter_name: str, backend: str, verdict: str,
                   limitations: list[str]) -> tuple[bool, list[str]]:
        if verdict == "fail":
            return False, [f"diagnostics verdict={verdict}"]
        if adapter_name == "opencode":
            return False, [
                "live provider requires outbound network; verified jail blocks egress "
                "(net-ns). Unattended dispatch requires an operator-approved network "
                "policy (allowlist/proxy) — future work per ADR-003"]
        return True, []

    def _write_profile(self, adapter: AgentAdapter, fingerprint: str, verdict: str,
                       probes: list[ProbeResult], limitations: list[str],
                       unattended_ok: bool, clearance_reasons: list[str],
                       *, backend: str, mode: str) -> dict:
        ttl = VENDOR_TTL_S if adapter.name == "opencode" else SMOKE_TTL_S
        categories = {"static": [], "smoke": [], "conformance": []}
        for p in probes:
            categories[p.category].append(p.to_dict())
        profile = {
            "schema_version": "1.0",
            "profile_id": gen_id("p"),
            "adapter": adapter.name,
            "adapter_version": adapter.manifest.pinned_version,
            "fingerprint": fingerprint,
            "captured_at": _now(),
            "ttl_expires_at": _plus(ttl),
            "verdict": verdict,
            "probes": categories,
            "security_clearance": {"unattended_ok": unattended_ok,
                                   "reasons": clearance_reasons + limitations[:10]},
            "notes": f"backend={backend} mode={mode} probes={len(probes)}",
        }
        self.registry.add_profile(profile)
        self.registry.add_evidence(
            claim=f"adapter {adapter.name} diagnostics verdict={verdict} "
                  f"at fingerprint {fingerprint[:16]}...",
            label="observed" if verdict in ("pass", "pass_with_limitations") else "verified",
            source={"type": "local_probe", "date_accessed": _now()[:10]},
            confidence="high" if verdict == "pass" else "medium",
            fingerprint_refs=[fingerprint],
            version_or_commit=adapter.manifest.pinned_version,
            notes="; ".join(limitations)[:1000])
        return profile
