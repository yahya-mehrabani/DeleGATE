"""Benchmark suite manifest: versioned fixtures with fingerprint + provenance.

A suite is a JSON document:
  {schema_version, suite_id, name, version, tasks[], held_out_tasks[]}
Each task mirrors the task-intake shape (converted to a single-stage pinned
intake task by the harness — the validated dispatch path). The suite
fingerprint (sha256 of the canonical JSON) is recorded in every run manifest
(Gate 6 provenance). `held_out_tasks` are never run in comparisons unless
explicitly requested — contamination control (Track C methodology).
"""

from __future__ import annotations

import json
from pathlib import Path

from delegate.core.ids import fingerprint


class SuiteError(Exception):
    pass


def load_suite(path: Path | str) -> dict:
    try:
        suite = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SuiteError(f"suite file is not valid JSON: {exc}") from exc
    validate_suite(suite)
    return suite


def suite_fingerprint(suite: dict) -> str:
    return fingerprint({"suite_fingerprint": suite})


def validate_suite(suite: dict) -> None:
    for key, typ in (("schema_version", str), ("suite_id", str),
                     ("name", str), ("version", str), ("tasks", list)):
        if key not in suite or not isinstance(suite.get(key), typ):
            raise SuiteError(f"suite missing/invalid field: {key}")
    if not suite["suite_id"].startswith("suite_"):
        raise SuiteError("suite_id must start with suite_")
    if not suite["tasks"]:
        raise SuiteError("suite has no tasks")
    seen = set()
    for i, task in enumerate(suite["tasks"]):
        for key in ("task_id", "title", "category", "description", "checks"):
            if key not in task:
                raise SuiteError(f"task[{i}] missing field: {key}")
        if task["task_id"] in seen:
            raise SuiteError(f"duplicate task_id in suite: {task['task_id']}")
        seen.add(task["task_id"])
        for check in task["checks"]:
            if "kind" not in check or "argv" not in check:
                raise SuiteError(f"task[{i}] check missing kind/argv")
    for task in suite.get("held_out_tasks", []):
        if task["task_id"] in seen:
            raise SuiteError(f"held_out task duplicates suite task: {task['task_id']}")
        seen.add(task["task_id"])
