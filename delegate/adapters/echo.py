"""Echo adapter — writes the brief verbatim; simplest deterministic worker."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from delegate.core.results import FailureCode, WorkerResult

ECHO_SCRIPT = r'''
import json, sys
brief = json.load(open(sys.argv[1]))
with open("echo.md", "w") as fh:
    fh.write("# Echo\n\n" + brief.get("description", "") + "\n")
print("echo complete")
'''


class EchoWorkerAdapter:
    name = "echo"

    def __init__(self):
        from delegate.adapters.base import FlagManifest

        self.manifest = FlagManifest(
            adapter="echo", pinned_version="1.0.0", headless_subcommand=["-c"],
            output_flags=[], forbidden_flags=(), supports_json_schema_final=False,
            notes="writes echo.md with the task description",
        )

    def build_argv(self, brief, workspace: str) -> list[str]:
        brief_path = Path(workspace) / ".delegate_brief.json"
        brief_path.write_text(json.dumps({
            "run_id": brief.run_id, "title": brief.title,
            "description": brief.description, "category": brief.category,
        }), encoding="utf-8")
        return [sys.executable, "-c", ECHO_SCRIPT, str(brief_path)]

    def parse_output(self, stdout_path, stderr_path, exit_code, run_id, workspace=None):
        base = dict(run_id=run_id, adapter=self.name, exit_code=exit_code)
        if exit_code == 0:
            return WorkerResult(status="completed", claimed_done=True,
                                summary="echo worker completed", final={"echoed": True}, **base)
        detail = Path(stderr_path).read_text(encoding="utf-8", errors="replace")[:500] \
            if Path(stderr_path).exists() else ""
        return WorkerResult(status="failed", failure_code=FailureCode.WORKER_ERROR.value,
                            error_detail=detail, **base)

    def preflight(self) -> dict:
        return {"adapter": self.name, "available": True, "version": self.manifest.pinned_version,
                "checks": [{"name": "deterministic", "passed": True}]}


from delegate.adapters.base import register  # noqa: E402

register(EchoWorkerAdapter())
