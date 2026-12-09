"""Deterministic policy service — sole authority for dispatch decisions (D-006, I-1, I-2).

Fail-closed: unknown situations deny. Checks implemented here encode
ADR-003 posture, D-107 flag blacklist, invariant I-1, budget/attempt limits.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field

from delegate.contracts import validate_doc
from delegate.core.ids import gen_id
from delegate.core.results import FailureCode


class DispatchSubject:
    """Everything policy needs to decide one dispatch."""

    def __init__(
        self,
        adapter: str,
        mode: str,  # interactive | unattended_mock | unattended_real
        isolation_backend: str,  # userns | container | mock | none
        isolation_verified: bool,
        canaries_all_passed: bool,
        verification_age_s: float | None,
        argv: list[str],
        forbidden_flags: tuple[str, ...] = (),
        attempt: int = 1,
        attempt_limit: int = 2,
        requested_time_s: float | None = None,
        max_time_s: float = 86400,
        fingerprint: str | None = None,
    ):
        self.adapter = adapter
        self.mode = mode
        self.isolation_backend = isolation_backend
        self.isolation_verified = isolation_verified
        self.canaries_all_passed = canaries_all_passed
        self.verification_age_s = verification_age_s
        self.argv = argv
        self.forbidden_flags = forbidden_flags
        self.attempt = attempt
        self.attempt_limit = attempt_limit
        self.requested_time_s = requested_time_s
        self.max_time_s = max_time_s
        self.fingerprint = fingerprint


VERIFICATION_TTL_S = 24 * 3600.0


@dataclass
class PolicyVerdict:
    action: str
    decision: str  # allow | deny
    reason_codes: list[str] = field(default_factory=list)
    subject: dict = field(default_factory=dict)
    checks: list[dict] = field(default_factory=list)
    verdict_id: str = ""

    def to_dict(self) -> dict:
        doc = {
            "schema_version": "1.0",
            "verdict_id": self.verdict_id,
            "ts": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "action": self.action,
            "decision": self.decision,
            "reason_codes": self.reason_codes,
            "subject": self.subject,
            "checks": self.checks,
        }
        validate_doc(doc, "policy-verdict")
        return doc

    @property
    def allowed(self) -> bool:
        return self.decision == "allow"


class PolicyService:
    """evaluate_dispatch is the only gate into `RuntimeSupervisor.spawn`."""

    def __init__(self, config: dict | None = None):
        cfg = config or {}
        self.verification_ttl_s = float(cfg.get("verification_ttl_s", VERIFICATION_TTL_S))
        self.max_time_s = float(cfg.get("max_time_s", 86400))
        self.attempt_limit = int(cfg.get("attempt_limit", 2))
        self.known_adapters: set[str] = set(cfg.get("known_adapters", ["mock", "echo", "opencode"]))
        self.enabled_adapters: set[str] = set(cfg.get("enabled_adapters", ["mock", "echo"]))
        # Backends acceptable per dispatch class (ADR-003 §2):
        self.backend_requirements = {
            "interactive": {"userns", "container", "mock", "none"},
            "unattended_mock": {"userns", "container", "mock"},
            "unattended_real": {"userns", "container"},
        }

    def evaluate_dispatch(self, subject: DispatchSubject) -> PolicyVerdict:
        checks: list[dict] = []
        reasons: list[str] = []

        def check(name: str, passed: bool, detail: str = "") -> bool:
            checks.append({"name": name, "passed": passed, "detail": detail})
            if not passed:
                reasons.append(name)
            return passed

        # 1. adapter known and enabled for dispatch
        check(
            "adapter_known",
            subject.adapter in self.known_adapters and subject.adapter in self.enabled_adapters,
            f"adapter={subject.adapter} enabled={subject.adapter in self.enabled_adapters}",
        )
        # 2. dispatch class / backend posture (ADR-003)
        allowed_backends = self.backend_requirements.get(subject.mode, set())
        check(
            "isolation_backend_permitted",
            subject.isolation_backend in allowed_backends,
            f"mode={subject.mode} backend={subject.isolation_backend} allowed={sorted(allowed_backends)}",
        )
        # 3. enforced + verified isolation for unattended_real (D-004/D-005, I-2)
        if subject.mode == "unattended_real":
            check(
                "isolation_verified",
                subject.isolation_verified and subject.canaries_all_passed,
                "unattended_real requires verified backend with all canaries passed",
            )
            if subject.verification_age_s is not None:
                check(
                    "isolation_verification_fresh",
                    subject.verification_age_s <= self.verification_ttl_s,
                    f"age={subject.verification_age_s:.0f}s ttl={self.verification_ttl_s:.0f}s",
                )
            else:
                check("isolation_verification_fresh", False, "no verification record")
        # 4. blacklisted flags never reach argv (D-107, threat T-08)
        argv_text = " ".join(subject.argv)
        blacklisted = [flag for flag in subject.forbidden_flags if flag in subject.argv or f" {flag} " in f" {argv_text} "]
        check("no_blacklisted_flags", not blacklisted, f"found={blacklisted}")
        # 5. attempt + budget limits (I-8)
        check("attempt_within_limit", subject.attempt <= subject.attempt_limit,
              f"attempt={subject.attempt} limit={subject.attempt_limit}")
        if subject.requested_time_s is not None:
            check("budget_within_limit", subject.requested_time_s <= self.max_time_s,
                  f"requested={subject.requested_time_s}s max={self.max_time_s}s")
        decision = "allow" if not reasons else "deny"
        verdict = PolicyVerdict(
            action="dispatch",
            decision=decision,
            reason_codes=sorted(set(reasons)),
            subject={
                "adapter": subject.adapter,
                "mode": subject.mode,
                "isolation_backend": subject.isolation_backend,
                "fingerprint": subject.fingerprint,
            },
            checks=checks,
            verdict_id=gen_id("v"),
        )
        if decision == "deny" and not any(
            code in FailureCode.__members__ for code in verdict.reason_codes
        ):
            # reason codes are check names; lifecycle maps them to failure codes
            pass
        return verdict

    def evaluate_lifecycle(self, action: str, task_id: str, reason: str = "") -> PolicyVerdict:
        """cancel/retry/accept/reject are recorded, operator-driven actions."""
        if action not in {"cancel", "retry", "accept", "reject", "profile_activate"}:
            raise ValueError(f"unknown lifecycle action {action!r}")
        return PolicyVerdict(
            action=action,
            decision="allow",
            reason_codes=[reason] if reason else [],
            subject={"mode": "interactive"},  # operator-driven lifecycle action
            checks=[{"name": "operator_authorized", "passed": True,
                     "detail": f"task_id={task_id}"}],
            verdict_id=gen_id("v"),
        )

    @staticmethod
    def failure_code_for(reason_codes: list[str]) -> FailureCode:
        if "isolation_verified" in reason_codes or "isolation_backend_permitted" in reason_codes:
            return FailureCode.ISOLATION_UNAVAILABLE
        if "no_blacklisted_flags" in reason_codes:
            return FailureCode.POLICY_DENIED
        if "attempt_within_limit" in reason_codes:
            return FailureCode.POLICY_DENIED
        return FailureCode.POLICY_DENIED
