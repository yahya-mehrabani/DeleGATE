"""Agent onboarding workflow (Phase 7, master prompt §10).

Pipeline per master prompt:
  1. discover (executable, version, manifest)   -> adapter.preflight()
  2. classify (auth/network/permissions/forbidden flags) -> manifest facts
  3. diagnostics (probe bundle)                 -> DiagnosticsEngine.run()
  4. versioned capability profile               -> bound to fingerprint (D-109)
  5. guidance proposal (markdown)               -> REVIEW-GATED artifact;
                                                   never executable authority
  6. activation                                 -> explicit operator action only
Idempotent: repeated onboarding for the same configuration produces a new
profile + proposal without side effects on prior evidence (history preserved).
Drift: any relevant change (version, flags, backend, model) yields a new
fingerprint; bound evidence is invalidated via registry (never deleted).
"""

from __future__ import annotations

import datetime as _dt
import json
from dataclasses import dataclass, field
from pathlib import Path

from delegate.adapters import get as get_adapter
from delegate.adapters import names as adapter_names
from delegate.diagnostics import DiagnosticsEngine
from delegate.registry import Registry


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class OnboardingError(Exception):
    pass


@dataclass
class OnboardingReport:
    adapter: str
    fingerprint: str
    diagnostics_verdict: str
    proposal_path: str
    proposal_id: str
    status: str  # proposed (always; activation is a separate operator action)
    drift_detected: bool = False
    invalidated_profiles: int = 0
    notes: list[str] = field(default_factory=list)


class OnboardingWorkflow:
    def __init__(self, state_root: Path):
        self.state_root = Path(state_root)
        self.proposals_dir = self.state_root / "onboarding" / "proposals"
        self.proposals_dir.mkdir(parents=True, exist_ok=True)

    # ---- main workflow ---------------------------------------------------
    def onboard(self, adapter_name: str, *, backend: str = "mock",
                mode: str = "unattended_mock", drift_check: bool = True) -> OnboardingReport:
        if adapter_name not in adapter_names():
            raise OnboardingError(
                f"unknown adapter {adapter_name!r}; available: {adapter_names()}. "
                f"Unknown/unsupported agents are reported honestly, never guessed.")
        adapter = get_adapter(adapter_name)
        registry = Registry(self.state_root / "registry")
        notes: list[str] = []

        # 1-2. discover + classify (preflight carries binary/version facts)
        preflight = adapter.preflight()
        notes.append(f"preflight available={preflight.get('available')}")

        # drift: compare current manifest version vs latest profile's recorded
        # adapter_version for this adapter — a mismatch means the fingerprint
        # world changed and bound evidence must be invalidated (D-109).
        drift_detected = False
        invalidated = 0
        if drift_check:
            drift_detected, invalidated = self._check_and_invalidate_drift(
                adapter_name, adapter.manifest.pinned_version, registry)
            if drift_detected:
                notes.append(f"drift detected: {invalidated} profile(s) invalidated")

        # 3-4. diagnostics -> versioned profile (idempotent: fresh profile each run)
        engine = DiagnosticsEngine(self.state_root)
        report = engine.run(adapter_name, backend=backend, mode=mode)
        fingerprint = report.fingerprint

        # 5. guidance proposal (markdown, REVIEW-GATED)
        proposal_id, proposal_path = self._write_proposal(
            adapter, fingerprint, report, preflight, backend, mode)

        return OnboardingReport(
            adapter=adapter_name, fingerprint=fingerprint,
            diagnostics_verdict=report.verdict,
            proposal_path=proposal_path, proposal_id=proposal_id,
            status="proposed",  # always: activation is a separate operator action
            drift_detected=drift_detected, invalidated_profiles=invalidated,
            notes=notes)

    # ---- drift -----------------------------------------------------------
    def _check_and_invalidate_drift(self, adapter_name: str, current_version: str,
                                    registry: Registry) -> tuple[bool, int]:
        profiles = registry.profiles_for(adapter_name)
        if not profiles:
            return False, 0
        latest = max(profiles, key=lambda d: d["captured_at"])
        if latest["adapter_version"] == current_version:
            return False, 0
        # version drifted: every profile bound to ANY fingerprint of this
        # adapter with the OLD version is stale evidence (never deleted)
        count = 0
        for profile in profiles:
            if profile["adapter_version"] != current_version:
                registry.invalidate_fingerprint(profile["fingerprint"],
                                                f"adapter version drifted: "
                                                f"{profile['adapter_version']} -> {current_version}")
                count += 1
        self._journal_drift(adapter_name, current_version, count)
        return True, count

    def _journal_drift(self, adapter_name: str, new_version: str, count: int) -> None:
        from delegate.core.events import Journal
        from delegate.core.ids import fingerprint

        journal = Journal(self.state_root / "events")
        # deterministic, schema-valid task id per adapter (hex suffix)
        audit_task = "t_" + fingerprint({"onboarding_audit": adapter_name})[3:35]
        journal.emit("profile.invalidated", audit_task,
                     payload={"adapter": adapter_name, "new_version": new_version,
                              "invalidated_profiles": count,
                              "reason": "configuration drift (version change)"})

    # ---- guidance proposal -------------------------------------------------
    def _write_proposal(self, adapter, fingerprint: str, diag_report,
                        preflight: dict, backend: str, mode: str) -> tuple[str, str]:
        proposal_id = f"prop_{adapter.name}_{fingerprint[3:15]}"
        m = adapter.manifest
        clearance = diag_report.unattended_ok
        lines = [
            f"# Agent Guidance Proposal — {m.adapter}",
            "",
            f"- proposal_id: `{proposal_id}`",
            f"- status: **PROPOSED — requires operator review before any activation**",
            f"- generated: {_now()} by DeleGATE onboarding workflow (Phase 7)",
            f"- configuration fingerprint: `{fingerprint}`",
            f"- pinned adapter version: `{m.pinned_version}` (E-source: manifest, D-106)",
            f"- backend/mode at capture: `{backend}` / `{mode}`",
            f"- diagnostics verdict: **{diag_report.verdict}**",
            f"- unattended dispatch clearance: **{'GRANTED' if clearance else 'DENIED'}**",
            "",
            "## 1. Invocation contract (from version-pinned manifest — `--help` is not the contract, D-106)",
            "",
            f"- headless subcommand: `{m.headless_subcommand}`",
            f"- output flags: `{m.output_flags}`",
            f"- JSON-schema-constrained finals: {m.supports_json_schema_final}",
            f"- forbidden flags (policy-blacklisted, D-107): `{list(m.forbidden_flags)}`",
            "",
            "## 2. Operational facts observed at onboarding",
            "",
        ]
        for p in diag_report.probes:
            mark = "PASS" if p.passed else "FAIL"
            lines.append(f"- [{mark}] {p.category}/{p.name}: {p.detail[:180]}")
        lines += ["", "## 3. Known limitations & clearance reasons", ""]
        if diag_report.unattended_ok:
            lines.append("- unattended dispatch: permitted within verified isolation posture")
        else:
            for r in diag_report.clearance_reasons:
                lines.append(f"- unattended dispatch DENIED: {r}")
        for lim in diag_report.limitations:
            lines.append(f"- limitation: {lim}")
        lines += [
            "",
            "## 4. Governing rules (non-negotiable, restated for every proposal)",
            "",
            "- This proposal is documentation, NOT executable authority.",
            "- It must never disable approvals, raise permission tiers, weaken isolation,",
            "  export credentials, install tools, change deterministic policy, or alter",
            "  evidence-trust rules (master prompt §10 governance).",
            "- Activation requires explicit operator review recorded via policy verdict.",
            "- Any fingerprint change invalidates this proposal's evidence (D-109).",
            "",
            "## 5. Evidence chain",
            "",
            f"- capability profile: `{diag_report.profile['profile_id'] if diag_report.profile else 'n/a'}`",
            f"- probe results: {sum(1 for p in diag_report.probes if p.passed)}/"
            f"{len(diag_report.probes)} passed",
            "",
        ]
        path = self.proposals_dir / f"{proposal_id}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        return proposal_id, str(path)

    # ---- activation (operator-gated) ----------------------------------------
    def activate(self, proposal_id: str, *, operator_confirmed: bool,
                 reviewer: str = "") -> dict:
        """Record activation of a proposal. Requires explicit operator confirmation;
        refuses silently-unconfirmed activation (master prompt §10 step 8)."""
        if not operator_confirmed:
            raise OnboardingError(
                "activation requires explicit operator confirmation "
                "(proposals are never auto-activated)")
        path = self.proposals_dir / f"{proposal_id}.md"
        if not path.exists():
            raise OnboardingError(f"unknown proposal {proposal_id!r}")
        from delegate.policy import PolicyService

        verdict = PolicyService().evaluate_lifecycle("profile_activate", proposal_id, reviewer)
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            if line.startswith("- status:"):
                lines[i] = (f"- status: **ACTIVE (activated {_now()} by {reviewer or 'operator'}; "
                            f"verdict {verdict.verdict_id})**")
                break
        path.write_text("\n".join(lines), encoding="utf-8")
        return {"proposal_id": proposal_id, "status": "active",
                "verdict_id": verdict.verdict_id}
