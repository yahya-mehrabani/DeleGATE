"""Task intake: load + schema-validate task documents (Gate 5 entry, I-1)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from delegate.contracts import validate_doc


class IntakeError(Exception):
    pass


@dataclass
class Check:
    kind: str
    argv: list[str]
    cwd: str | None = None
    expect_exit: int = 0


@dataclass
class Stage:
    stage_id: str
    index: int
    depends_on: list[str]
    worker_requirements: dict
    checks: list[Check]
    description: str = ""
    # runtime state (persisted via journal events, not mutated files)
    state: str = "blocked"
    selection: dict | None = None
    attempts: list[dict] = field(default_factory=list)
    check_outcomes: list[dict] = field(default_factory=list)


@dataclass
class Task:
    task_id: str
    title: str
    category: str
    description: str
    inputs: dict
    constraints: dict
    budgets: dict
    unattended: bool
    acceptance_checks: list[Check]
    stages: list[Stage]
    pins: list[dict]
    state: str = "draft"

    def stage(self, stage_id: str) -> Stage:
        for s in self.stages:
            if s.stage_id == stage_id:
                return s
        raise KeyError(stage_id)


def task_from_dict(doc: dict) -> Task:
    try:
        validate_doc(doc, "task")
    except Exception as exc:
        raise IntakeError(f"task document invalid: {exc}") from exc
    stages = [
        Stage(
            stage_id=sd["stage_id"],
            index=sd["index"],
            depends_on=sd.get("depends_on", []),
            worker_requirements=sd["worker_requirements"],
            checks=[Check(kind=c["kind"], argv=c["argv"],
                          cwd=c.get("cwd"), expect_exit=c.get("expect_exit", 0))
                    for c in sd.get("checks", [])],
            description=sd.get("description", ""),
        )
        for sd in doc["stages"]
    ]
    return Task(
        task_id=doc["task_id"],
        title=doc["title"],
        category=doc["category"],
        description=doc.get("description", ""),
        inputs=doc.get("inputs", {}),
        constraints=doc.get("constraints", {}),
        budgets=doc.get("budgets", {}),
        unattended=doc.get("unattended", False),
        acceptance_checks=[Check(kind=c["kind"], argv=c["argv"],
                                 cwd=c.get("cwd"), expect_exit=c.get("expect_exit", 0))
                           for c in doc.get("acceptance_checks", [])],
        stages=stages,
        pins=doc.get("pins", []),
    )


def load_task(path: Path | str) -> Task:
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise IntakeError(f"task file is not valid JSON: {exc}") from exc
    return task_from_dict(doc)
