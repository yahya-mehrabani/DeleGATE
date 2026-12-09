"""Agent adapter base: FlagManifest, protocol, registry (ADR-002 §2.1, D-106)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from delegate.core.results import WorkerResult


@dataclass
class FlagManifest:
    """Version-pinned vendor contract. `--help` is NOT the contract (D-106)."""

    adapter: str
    pinned_version: str            # exact version this manifest was verified against
    headless_subcommand: list[str]
    output_flags: list[str]
    forbidden_flags: tuple[str, ...]
    supports_json_schema_final: bool
    notes: str = ""
    version_probe_args: list[str] = field(default_factory=lambda: ["--version"])
    version_probe_regex: str = r"\d+\.\d+\.\d+"


@dataclass
class TaskBrief:
    """Everything a worker needs; never includes orchestrator internals (T-05)."""

    run_id: str
    title: str
    description: str
    category: str
    workspace_files: dict[str, str] = field(default_factory=dict)

    def render_prompt(self) -> str:
        parts = [f"# Task: {self.title}", f"Category: {self.category}", "", self.description]
        for name, content in self.workspace_files.items():
            parts += ["", f"## File: {name}", "```", content, "```"]
        parts += ["", "Write your result summary as the final assistant message."]
        return "\n".join(parts)


class DispatchDisabled(Exception):
    """Raised when an adapter is manifest-only (no credentials/authorization)."""


class AgentAdapter(Protocol):
    name: str
    manifest: FlagManifest

    def build_argv(self, brief: TaskBrief, workspace: str) -> list[str]: ...

    def parse_output(self, stdout_path, stderr_path, exit_code: int | None,
                     run_id: str) -> WorkerResult: ...

    def preflight(self) -> dict: ...


_REGISTRY: dict[str, AgentAdapter] = {}


def register(adapter: AgentAdapter) -> None:
    _REGISTRY[adapter.name] = adapter


def get(name: str) -> AgentAdapter:
    if name not in _REGISTRY:
        raise KeyError(f"unknown adapter {name!r}; registered: {sorted(_REGISTRY)}")
    return _REGISTRY[name]


def names() -> list[str]:
    return sorted(_REGISTRY)
