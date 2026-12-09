"""Mock isolation backend — deterministic, for tests and unattended_mock dispatch only.

Never eligible for real-agent unattended dispatch (policy denies: backend
`mock` not in unattended_real allowlist). Canaries always pass so the mock
path exercises the full verification pipeline deterministically.
"""

from __future__ import annotations

from .base import CanaryResult, IsolationContext, VerificationResult

CANARY_NAMES = ("fs_escape", "net_egress", "proc_escape", "env_allowlist", "mount_visibility")


class MockIsolation:
    name = "mock"

    def available(self) -> tuple[bool, str]:
        return True, "mock backend always available (tests / unattended_mock only)"

    def build(self, iso_id: str, workspace: str, params: dict | None = None) -> IsolationContext:
        return IsolationContext(backend="mock", iso_id=iso_id, params=params or {}, workspace=workspace)

    def verify(self, ctx: IsolationContext) -> VerificationResult:
        canaries = [CanaryResult(name=n, passed=True, detail="mock backend (synthetic pass)") for n in CANARY_NAMES]
        return VerificationResult(passed=True, canaries=canaries, backend="mock", fs_enforced=False,
                                  reasons=["mock backend is not eligible for unattended_real"])

    def wrap(self, argv: list[str], ctx: IsolationContext) -> list[str]:
        return list(argv)

    def teardown(self, ctx: IsolationContext) -> None:
        return None
