"""Benchmark harness: reproducible, failure-aware comparisons (Gate 6).

Single dispatch path (the Phase 5 runner) is reused for every trial — no
privileged benchmark path (Track C security lesson). Each trial pins its
candidate (manual-selection baseline); the orchestrator's policy/selection
still runs, so benchmarks can never bypass controls.

Run manifest provenance: suite fingerprint + version, candidates, trial
counts, per-trial records (state, failure_code, duration, metrics, run_id,
fingerprints), python/harness versions, timestamps. Failures/timeouts are
preserved, never dropped or scored as successes.
"""

from __future__ import annotations

import datetime as _dt
import json
import sys
from pathlib import Path

from delegate.benchmark.metrics import aggregate
from delegate.benchmark.suite import suite_fingerprint, validate_suite
from delegate.core.ids import gen_id
from delegate.orchestration.intake import task_from_dict
from delegate.orchestration.runner import Orchestrator

HARNESS_VERSION = "1.0.0"


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class BenchmarkHarness:
    def __init__(self, state_root: Path, policy_config: dict | None = None,
                 max_concurrency: int = 2):
        self.orchestrator = Orchestrator(state_root, policy_config=policy_config,
                                         max_concurrency=max_concurrency)
        self.state_root = Path(state_root)

    def run_comparison(self, suite: dict, candidates: list[str], *,
                       trials_per_task: int = 1, source_repo: Path,
                       base_ref: str = "main", include_held_out: bool = False,
                       seed: int | None = None) -> dict:
        validate_suite(suite)
        if trials_per_task < 1:
            raise ValueError("trials_per_task must be >= 1")
        tasks = list(suite["tasks"])
        if include_held_out:
            tasks += suite.get("held_out_tasks", [])
        if not candidates:
            raise ValueError("no candidates requested")

        manifest_id = gen_id("b")
        results: list[dict] = []
        suite_fp = suite_fingerprint(suite)
        started = _now()
        for candidate in candidates:
            for task_spec in tasks:
                task_doc = self._task_doc_from_spec(suite, task_spec, candidate)
                for trial in range(1, trials_per_task + 1):
                    task = task_from_dict(task_doc)
                    run = self.orchestrator.run_task(task, source_repo, base_ref=base_ref)
                    stage = task.stages[0]
                    attempts = stage.attempts or []
                    last = attempts[-1] if attempts else {}
                    results.append({
                        "suite_id": suite["suite_id"],
                        "candidate": candidate,
                        "task_id": task_spec["task_id"],
                        "trial": trial,
                        "state": run["stages"][stage.stage_id],
                        "failure_code": last.get("failure_code"),
                        "duration_s": last.get("duration_s"),
                        "metrics": last.get("metrics", {}),
                        "run_id": last.get("run_id"),
                        "task_fingerprint": self.orchestrator.registry.compute_fingerprint(
                            candidate, "", [], "mock", {}, "worktree"),
                    })
                    self.orchestrator.journal.emit(
                        "benchmark.run_finished" if run["state"] == "passed"
                        else "benchmark.run_started", task_doc["task_id"],
                        payload={"trial": trial, "candidate": candidate,
                                 "state": run["state"], "manifest": manifest_id})
        summary = aggregate(results)
        manifest = {
            "schema_version": "1.0",
            "manifest_id": manifest_id,
            "harness_version": HARNESS_VERSION,
            "python": sys.version.split()[0],
            "suite_id": suite["suite_id"],
            "suite_name": suite["name"],
            "suite_version": suite["version"],
            "suite_fingerprint": suite_fp,
            "candidates": list(candidates),
            "trials_per_task": trials_per_task,
            "held_out_included": include_held_out,
            "seed": seed,
            "started_at": started,
            "finished_at": _now(),
            "results": results,
            "summary": summary,
        }
        out_dir = self.state_root / "benchmarks"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{manifest_id}.json"
        out_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        manifest["evidence_path"] = str(out_path)
        return manifest

    @staticmethod
    def _task_doc_from_spec(suite: dict, spec: dict, candidate: str) -> dict:
        """Convert a suite task spec into a single-stage pinned intake task."""
        return {
            "schema_version": "1.0",
            "task_id": spec["task_id"],
            "title": spec["title"],
            "category": spec["category"],
            "description": spec.get("description", ""),
            "inputs": spec.get("inputs", {}),
            "budgets": spec.get("budgets", {"time_s": 600}),
            "unattended": True,
            "stages": [{
                "stage_id": "s_" + spec["task_id"][2:],
                "index": 0,
                "depends_on": [],
                "worker_requirements": {"category": spec["category"]},
                "checks": spec["checks"],
                "description": spec.get("description", ""),
            }],
            "pins": [{"adapter": candidate}],
        }
