"""Isolation provider protocol + dataclasses (ADR-002 §2.3, ADR-003)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class IsolationContext:
    backend: str                 # userns | container | mock
    iso_id: str
    params: dict = field(default_factory=dict)
    workspace: str = ""          # path bind-mounted/chrooted as /workspace (userns)
    fs_enforced: bool = False    # True only after successful jail smoke + canaries


@dataclass
class CanaryResult:
    name: str                    # fs_escape | net_egress | proc_escape | env_allowlist | mount_visibility
    passed: bool
    detail: str


@dataclass
class VerificationResult:
    passed: bool
    canaries: list[CanaryResult] = field(default_factory=list)
    backend: str = ""
    fs_enforced: bool = False
    reasons: list[str] = field(default_factory=list)

    @property
    def canaries_all_passed(self) -> bool:
        return bool(self.canaries) and all(c.passed for c in self.canaries)


class IsolationProvider(Protocol):
    """Every backend implements this; dispatch composition wraps argv (ADR-002)."""

    name: str

    def available(self) -> tuple[bool, str]:
        """(available, reason) — honest kernel/tooling probe."""
        ...

    def build(self, iso_id: str, workspace: str, params: dict | None = None) -> IsolationContext: ...

    def verify(self, ctx: IsolationContext) -> VerificationResult:
        """Run canaries; no silent fallback (ADR-003 §6)."""
        ...

    def wrap(self, argv: list[str], ctx: IsolationContext) -> list[str]:
        """Return argv that runs `argv` inside the enforced boundary."""
        ...

    def teardown(self, ctx: IsolationContext) -> None: ...
