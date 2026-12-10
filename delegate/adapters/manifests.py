"""Contract-only manifests for Claude Code + Codex CLI (documentary evidence, E-01/E-03).

These adapters are DATA-ONLY until B-002 (credentials + owner authorization) is
resolved: `build_argv` works, `preflight` reports binary absence honestly, and
policy's `enabled_adapters` excludes them, so dispatch is refused (D-104).
"""

from __future__ import annotations

from pathlib import Path

from delegate.adapters.base import FlagManifest
from delegate.core.results import FailureCode, WorkerResult

CLAUDE_CODE_MANIFEST = FlagManifest(
    adapter="claude-code",
    pinned_version="2.1.x (docs v2.1.290/295)",
    headless_subcommand=["-p"],
    output_flags=["--output-format", "stream-json", "--verbose"],
    forbidden_flags=("--dangerously-skip-permissions", "--permission-mode", "bypassPermissions"),
    supports_json_schema_final=True,
    notes="E-01: exit 143 on SIGTERM; --permission-prompts none denies-instead-of-waits; "
          "sandbox=bubblewrap+AppArmor shell-only (second layer only, D-107)",
)

CODEX_MANIFEST = FlagManifest(
    adapter="codex",
    pinned_version="main@2026-12-09 (source)",
    headless_subcommand=["exec"],
    output_flags=["--json"],
    forbidden_flags=("dangerously_bypass_approvals_and_sandbox", "--danger-full-access", "--yolo"),
    supports_json_schema_final=True,
    notes="E-03: SandboxMode read-only default; workspace-write requires explicit policy; "
          "--output-schema for constrained finals",
)


class ManifestOnlyAdapter:
    """Base for adapters without live verification. parse_output works on saved streams."""

    live = False

    def __init__(self, manifest: FlagManifest, binary: str):
        self.manifest = manifest
        self.binary = binary
        self.name = manifest.adapter

    def build_argv(self, brief, workspace: str) -> list[str]:
        result = Path(workspace) / ".delegate_result.json"
        prompt_file = Path(workspace) / ".delegate_prompt.txt"
        prompt_file.write_text(brief.render_prompt(), encoding="utf-8")
        if self.name == "claude-code":
            return [self.binary, "-p", "--output-format", "stream-json", "--verbose",
                    "--permission-prompts", "none", str(prompt_file)]
        return [self.binary, "exec", "--json", "--skip-git-repo-check",
                "--output-last-message", str(result), "$(cat .delegate_prompt.txt)"]

    def parse_output(self, stdout_path, stderr_path, exit_code, run_id, workspace=None):
        # Streams saved by the supervisor parse identically for recorded runs.
        base = dict(run_id=run_id, adapter=self.name, exit_code=exit_code)
        return WorkerResult(status="failed", failure_code=FailureCode.SPAWN_ERROR.value,
                            error_detail="manifest-only adapter: no live dispatch until B-002",
                            **base)

    def preflight(self) -> dict:
        import shutil

        present = shutil.which(self.binary) is not None
        return {"adapter": self.name, "available": False,  # always false: never verified live
                "checks": [{"name": "live_verification", "passed": False,
                            "detail": "documentary evidence only (E-01/E-03); B-002 pending"}]
                + [{"name": "binary_present", "passed": present}]}


class ClaudeCodeAdapter(ManifestOnlyAdapter):
    pass


class CodexAdapter(ManifestOnlyAdapter):
    pass
