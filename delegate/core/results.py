"""Normalized worker results, run states, failure taxonomy (component-lifecycle §3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class WorkerRunState(str, Enum):
    PENDING = "pending"
    PROVISIONING = "provisioning"
    VERIFYING = "verifying"
    RUNNING = "running"
    REAPING = "reaping"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class FailureCode(str, Enum):
    POLICY_DENIED = "policy_denied"
    ISOLATION_UNAVAILABLE = "isolation_unavailable"
    CANARY_FAILED = "canary_failed"
    SPAWN_ERROR = "spawn_error"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    MALFORMED_OUTPUT = "malformed_output"
    OBJECTIVE_CHECKS_FAILED = "objective_checks_failed"
    WORKER_ERROR = "worker_error"
    ORPHAN_RISK = "orphan_risk"


TERMINAL_STATES = {
    WorkerRunState.COMPLETED,
    WorkerRunState.FAILED,
    WorkerRunState.TIMEOUT,
    WorkerRunState.CANCELLED,
}


@dataclass
class WorkerResult:
    """Schema-validated terminal result (contract: worker-result.schema.json)."""

    run_id: str
    adapter: str
    status: str  # completed|failed|timeout|cancelled|spawn_error
    failure_code: str | None = None
    exit_code: int | None = None
    claimed_done: bool = False
    summary: str = ""
    final: dict = field(default_factory=dict)
    artifacts: list[dict] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    session_ids: list[str] = field(default_factory=list)
    observed_model: str | None = None
    error_detail: str | None = None

    def to_dict(self) -> dict:
        doc = {
            "schema_version": "1.0",
            "run_id": self.run_id,
            "adapter": self.adapter,
            "status": self.status,
            "claimed_done": self.claimed_done,
            "summary": self.summary,
            "final": self.final,
            "artifacts": self.artifacts,
            "metrics": self.metrics,
            "session_ids": self.session_ids,
        }
        for optional in ("failure_code", "exit_code", "observed_model", "error_detail"):
            val = getattr(self, optional)
            if val is not None:
                doc[optional] = val
        return doc
