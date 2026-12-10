"""OpenCode adapter — live adapter for OpenCode CLI v1.19.6 (evidence: Phase 1 probe).

Manifest from observed v1.19.6 behavior + `opencode run --help` inspection:
  opencode run --format json [--model provider/model] [--variant X] <prompt>
Forbidden for unattended dispatch: --auto (auto-approve), --attach (external server).
Parses JSONL events: text parts -> summary, step_finish -> tokens/cost,
sessionID -> session_ids. Model identity comes from stderr logs (best effort).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from delegate.adapters.base import DispatchDisabled, FlagManifest, register
from delegate.core.results import FailureCode, WorkerResult


class OpenCodeAdapter:
    name = "opencode"
    live = True

    def __init__(self, binary: str = "opencode", model: str | None = None, variant: str | None = None):
        self.binary = binary
        self.model = model
        self.variant = variant
        self.manifest = FlagManifest(
            adapter="opencode",
            pinned_version="1.19.6",
            headless_subcommand=["run"],
            output_flags=["--format", "json"],
            forbidden_flags=("--auto", "--attach"),
            supports_json_schema_final=False,
            notes="JSONL events; costs/tokens in step_finish; --variant maps provider effort",
        )

    # -- argv -------------------------------------------------------------
    def build_argv(self, brief, workspace: str) -> list[str]:
        result_path = Path(workspace) / ".delegate_result.json"
        prompt = brief.render_prompt() + (
            "\n\nIMPORTANT: you are running unattended inside an isolated workspace. "
            "Complete the task with the files present; do not attempt network access."
        )
        argv = [self.binary, *self.manifest.headless_subcommand, *self.manifest.output_flags]
        if self.model:
            argv += ["--model", self.model]
        if self.variant:
            argv += ["--variant", self.variant]
        argv += [prompt]
        return argv

    # -- parse ------------------------------------------------------------
    def parse_output(self, stdout_path, stderr_path, exit_code, run_id, workspace=None):
        base = dict(run_id=run_id, adapter=self.name, exit_code=exit_code)
        events = []
        text_parts: list[str] = []
        session_ids: list[str] = []
        tokens_in = tokens_out = 0
        cost = 0.0
        finish_reason = None
        seen_sessions: set[str] = set()
        try:
            for line in Path(stdout_path).read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    evt = json.loads(line)
                except json.JSONDecodeError:
                    continue
                events.append(evt)
                part = evt.get("part") or {}
                if evt.get("type") == "text":
                    text_parts.append(part.get("text", ""))
                elif evt.get("type") == "step_finish":
                    finish_reason = part.get("reason")
                    toks = part.get("tokens") or {}
                    tokens_in += toks.get("input", 0) or 0
                    tokens_out += toks.get("output", 0) or 0
                    cost += part.get("cost", 0) or 0
                sid = evt.get("sessionID")
                if sid and sid not in seen_sessions:
                    seen_sessions.add(sid)
                    session_ids.append(sid)
        except OSError as exc:
            return WorkerResult(status="failed", failure_code=FailureCode.MALFORMED_OUTPUT.value,
                                error_detail=f"stdout unreadable: {exc}", **base)
        observed_model = self._model_from_stderr(stderr_path)
        if not events:
            detail = Path(stderr_path).read_text(encoding="utf-8", errors="replace")[-500:] \
                if Path(stderr_path).exists() else ""
            return WorkerResult(status="failed", failure_code=FailureCode.MALFORMED_OUTPUT.value,
                                error_detail=f"no JSONL events: {detail}", **base)
        summary = "\n".join(text_parts).strip()[-10000:]
        if exit_code not in (0, None):
            return WorkerResult(status="failed", failure_code=FailureCode.WORKER_ERROR.value,
                                summary=summary, session_ids=session_ids,
                                observed_model=observed_model,
                                metrics={"tokens_in": tokens_in, "tokens_out": tokens_out,
                                         "cost_usd": cost}, **base)
        return WorkerResult(
            status="completed", claimed_done=finish_reason == "stop", summary=summary,
            final={"events_count": len(events), "finish_reason": finish_reason},
            session_ids=session_ids, observed_model=observed_model,
            metrics={"tokens_in": tokens_in, "tokens_out": tokens_out, "cost_usd": cost},
            **base,
        )

    @staticmethod
    def _model_from_stderr(stderr_path) -> str | None:
        try:
            text = Path(stderr_path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        for token in text.split():
            if "modelID=" in token:
                return token.split("modelID=", 1)[1].strip()
        return None

    # -- preflight --------------------------------------------------------
    def preflight(self) -> dict:
        import subprocess

        path = shutil.which(self.binary)
        if not path:
            return {"adapter": self.name, "available": False,
                    "checks": [{"name": "binary_present", "passed": False, "detail": "not on PATH"}]}
        try:
            proc = subprocess.run([self.binary, *self.manifest.version_probe_args],
                                  capture_output=True, text=True, timeout=30)
            version = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
            match = "OK" if self.manifest.pinned_version in proc.stdout + proc.stderr else "DRIFT"
            return {"adapter": self.name, "available": True, "version": version,
                    "checks": [{"name": "binary_present", "passed": True},
                               {"name": "version_pin", "passed": match == "OK",
                                "detail": f"pinned={self.manifest.pinned_version} observed={version}"}]}
        except (subprocess.TimeoutExpired, OSError) as exc:
            return {"adapter": self.name, "available": False,
                    "checks": [{"name": "version_probe", "passed": False, "detail": str(exc)}]}

    def build_argv_checked(self, brief, workspace: str) -> list[str]:
        """build_argv + live-availability guard (raises DispatchDisabled if absent)."""
        if not shutil.which(self.binary):
            raise DispatchDisabled(f"{self.binary} not installed; live dispatch disabled (B-002)")
        return self.build_argv(brief, workspace)


register(OpenCodeAdapter())
