"""Deterministic mock worker.

Runs via `python3 -c <MOCK_WORKER_SCRIPT> brief.json result.json [behavior]`.
Behaviors (all deterministic):
  ok      write artifact file + result JSON, exit 0, claimed_done=true
  slow    sleep 3600 (timeout path)
  crash   exit 3 with no result JSON (malformed_output path)
  liar    result JSON claims done=true but writes no artifacts (I-4 distrust test)
  writer  write artifact file only (partial, no result JSON)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from delegate.adapters.base import register

MOCK_WORKER_SCRIPT = r'''
import json, os, sys, time
brief_path, result_path = sys.argv[1], sys.argv[2]
behavior = sys.argv[3] if len(sys.argv) > 3 else "ok"
brief = json.load(open(brief_path))
run_id = brief.get("run_id", "unknown")

if behavior == "slow":
    time.sleep(3600)

if behavior in ("ok", "writer"):
    with open("mock_output.txt", "w") as fh:
        fh.write(f"artifact by mock worker for {run_id}\n")

if behavior in ("ok", "liar"):
    result = {
        "summary": f"mock worker finished task {brief.get('title','')}",
        "claimed_done": True,
        "session_ids": ["mock-session-" + run_id[-6:]],
        "observed_model": "mock-deterministic-v1",
        "metrics": {"duration_s": 0.1, "tokens_in": 10, "tokens_out": 5, "cost_usd": 0.0},
    }
    with open(result_path, "w") as fh:
        json.dump(result, fh)

if behavior == "crash":
    sys.stderr.write("simulated mock crash\n")
    sys.exit(3)

sys.exit(0)
'''


class MockWorkerAdapter:
    name = "mock"

    def __init__(self, behavior: str = "ok"):
        if behavior not in {"ok", "slow", "crash", "liar", "writer"}:
            raise ValueError(f"unknown mock behavior {behavior!r}")
        self.behavior = behavior
        from delegate.adapters.base import FlagManifest

        self.manifest = FlagManifest(
            adapter="mock",
            pinned_version="1.0.0",
            headless_subcommand=["-c"],
            output_flags=[],
            forbidden_flags=(),
            supports_json_schema_final=True,
            notes="deterministic in-process mock; behaviors: ok/slow/crash/liar/writer",
        )

    def build_argv(self, brief, workspace: str) -> list[str]:
        import delegate.adapters.mock as _mod

        brief_path = Path(workspace) / ".delegate_brief.json"
        result_path = Path(workspace) / ".delegate_result.json"
        brief_path.write_text(json.dumps({
            "run_id": brief.run_id, "title": brief.title,
            "description": brief.description, "category": brief.category,
        }), encoding="utf-8")
        import delegate.core.ids as _ids  # noqa: F401  (keeps import graph honest)
        return [sys.executable, "-c", _mod.MOCK_WORKER_SCRIPT,
                str(brief_path), str(result_path), self.behavior]

    def parse_output(self, stdout_path, stderr_path, exit_code, run_id, workspace=None):
        from delegate.core.results import FailureCode, WorkerResult

        result_path = Path(workspace or ".") / ".delegate_result.json"
        base = dict(run_id=run_id, adapter=self.name, exit_code=exit_code)
        if result_path.exists():
            try:
                raw = json.loads(result_path.read_text(encoding="utf-8"))
                if exit_code not in (0, None):
                    return WorkerResult(status="failed", failure_code=FailureCode.WORKER_ERROR.value,
                                        **base, summary=str(raw.get("summary", "")), final=raw)
                return WorkerResult(
                    status="completed", claimed_done=bool(raw.get("claimed_done")),
                    summary=str(raw.get("summary", "")), final=raw,
                    session_ids=raw.get("session_ids", []),
                    observed_model=raw.get("observed_model"),
                    metrics=raw.get("metrics", {}),
                    **base,
                )
            except (json.JSONDecodeError, KeyError):
                return WorkerResult(status="failed",
                                    failure_code=FailureCode.MALFORMED_OUTPUT.value,
                                    **base, error_detail="unparseable result JSON")
        if exit_code not in (0, None) and exit_code != 0:
            detail = Path(stderr_path).read_text(encoding="utf-8", errors="replace")[:500] \
                if Path(stderr_path).exists() else ""
            return WorkerResult(status="failed", failure_code=FailureCode.WORKER_ERROR.value,
                                **base, error_detail=detail)
        return WorkerResult(status="failed", failure_code=FailureCode.MALFORMED_OUTPUT.value,
                            **base, error_detail="no result JSON produced")

    def preflight(self) -> dict:
        return {"adapter": self.name, "available": True, "version": self.manifest.pinned_version,
                "checks": [{"name": "deterministic", "passed": True}]}


register(MockWorkerAdapter())
