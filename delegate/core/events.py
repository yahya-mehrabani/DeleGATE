"""Append-only NDJSON event journal (invariant I-3) with redaction (T-10).

Every event validates against docs/contracts/event.schema.json before write.
Thread-safe: concurrent stage execution in the MVP runner shares one journal.
"""

from __future__ import annotations

import datetime as _dt
import json
import threading
from pathlib import Path

from delegate.contracts import validate_doc
from delegate.core.redaction import scrub


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


EVENT_TYPES = {
    "task.created", "task.planned", "task.state_changed", "task.cancelled",
    "stage.created", "stage.state_changed", "stage.checks_completed",
    "run.dispatch_requested", "run.policy_verdict", "run.provisioned",
    "run.verification", "run.spawned", "run.heartbeat", "run.exit",
    "run.reaped", "run.result_parsed", "run.checks_completed",
    "run.artifacts_collected", "run.state_changed",
    "profile.captured", "profile.invalidated", "evidence.recorded",
    "selector.ranked", "benchmark.run_started", "benchmark.run_finished",
    "workspace.released", "artifact.deleted", "orchestrator.restart",
}


class Journal:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _path(self, task_id: str) -> Path:
        return self.root / task_id / "events.ndjson"

    def emit(self, etype: str, task_id: str, **fields) -> dict:
        if etype not in EVENT_TYPES:
            raise ValueError(f"unknown event type: {etype}")
        correlation = fields.pop("correlation", None)
        doc = {
            "schema_version": "1.0",
            "ts": now_iso(),
            "type": etype,
            "task_id": task_id,
            "payload": fields.pop("payload", {}),
            "correlation": correlation or {},
        }
        for key in ("stage_id", "run_id", "attempt"):
            if fields.get(key) is not None:
                doc[key] = fields[key]
        doc["payload"] = _scrub_json(doc["payload"])
        validate_doc(doc, "event")
        path = self._path(task_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(doc, separators=(",", ":")) + "\n")
        return doc

    def read(self, task_id: str) -> list[dict]:
        path = self._path(task_id)
        if not path.exists():
            return []
        events = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                events.append(json.loads(line))
        return events


def _scrub_json(value):
    """Recursively scrub strings inside a JSON-able structure; return new structure."""
    if isinstance(value, str):
        clean, _count = scrub(value)
        return clean
    if isinstance(value, dict):
        return {k: _scrub_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub_json(v) for v in value]
    return value
