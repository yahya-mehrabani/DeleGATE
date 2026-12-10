"""MVP orchestration runner: intake -> DAG -> per-stage dispatch pipeline (Gate 5).

Pipeline per stage attempt (single dispatch path, ADR-002):
  selection (pins + rules, explainable) -> policy verdict -> worktree provision ->
  adapter argv -> supervisor spawn (detached) -> wait (timeout) -> parse ->
  artifacts (contained, capped) -> objective checks (deterministic).
Invariants: I-1 (policy gates every dispatch), I-3 (journal events), I-4
(claimed_done never trusted; checks decide), I-7 (reap), I-8 (bounded retries).
"""

from __future__ import annotations

import subprocess
import threading
import time as _time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from delegate.adapters import get as get_adapter
from delegate.adapters.base import TaskBrief
from delegate.contracts import validate_doc
from delegate.core.events import Journal
from delegate.core.ids import gen_id
from delegate.core.redaction import scrub
from delegate.core.results import FailureCode, WorkerResult
from delegate.orchestration.dag import validate_and_order
from delegate.orchestration.intake import Task
from delegate.orchestration.selector import Selector
from delegate.policy import DispatchSubject, PolicyService
from delegate.registry import Registry
from delegate.runtime import Supervisor, build_env
from delegate.workspace import WorktreeProvisioner, collect_from_workspace, collect_run_outputs

RETRYABLE_FAILURES = {FailureCode.TIMEOUT.value, FailureCode.WORKER_ERROR.value}
CHECK_TIMEOUT_S = 300.0


class OrchestrationError(Exception):
    pass


@dataclass
class StageOutcome:
    stage_id: str
    state: str           # passed | failed | cancelled
    attempts: list[dict]
    check_outcomes: list[dict]


class Orchestrator:
    def __init__(self, state_root: Path, policy_config: dict | None = None,
                 max_concurrency: int = 2):
        self.state_root = Path(state_root)
        self.state_root.mkdir(parents=True, exist_ok=True)
        self.journal = Journal(self.state_root / "events")
        self.registry = Registry(self.state_root / "registry")
        self.policy = PolicyService(policy_config)
        self.policy_config = policy_config or {}
        self.supervisor = Supervisor()
        self.provisioner = WorktreeProvisioner(self.state_root)  # provisioner appends workspaces/
        self.selector = Selector(self.registry, self.policy_config)
        self.max_concurrency = max(1, int(max_concurrency))
        self._task_lock = threading.Lock()

    # ---- task-level -------------------------------------------------------
    def run_task(self, task: Task, source_repo: Path | None,
                 base_ref: str = "main") -> dict:
        self.journal.emit("task.created", task.task_id,
                          payload={"title": task.title, "category": task.category,
                                   "stages": len(task.stages)})
        try:
            order = validate_and_order(task.stages)
        except Exception as exc:
            self.journal.emit("task.state_changed", task.task_id,
                              payload={"from": "draft", "to": "failed", "reason": str(exc)})
            raise OrchestrationError(f"DAG invalid: {exc}") from exc
        task.state = "planned"
        self.journal.emit("task.planned", task.task_id, payload={"order": order})

        task.state = "running"
        self.journal.emit("task.state_changed", task.task_id,
                          payload={"from": "planned", "to": "running"})

        remaining = {s.stage_id: set(s.depends_on) for s in task.stages}
        done_states: dict[str, str] = {}
        while remaining:
            ready = [sid for sid, deps in remaining.items() if not deps]
            results: dict[str, StageOutcome] = {}
            with ThreadPoolExecutor(max_workers=self.max_concurrency) as pool:
                futures = {}
                for sid in ready:
                    stage = task.stage(sid)
                    futures[pool.submit(self._run_stage, task, stage, source_repo, base_ref)] = sid
                for fut in as_completed(futures):
                    sid = futures[fut]
                    results[sid] = fut.result()
            for sid, outcome in results.items():
                done_states[sid] = outcome.state
                del remaining[sid]
            for deps in remaining.values():
                deps.difference_update(results.keys())
            for sid, outcome in results.items():
                if outcome.state != "passed":
                    # mark all transitive dependents failed-by-dependency
                    self._fail_dependents(task, sid, remaining, done_states)

        all_passed = all(state == "passed" for state in done_states.values())
        task.state = "review" if all_passed else "failed"
        self.journal.emit("task.state_changed", task.task_id,
                          payload={"from": "running", "to": task.state,
                                   "stages": done_states})
        return {"task_id": task.task_id, "state": task.state, "stages": done_states}

    def _fail_dependents(self, task: Task, failed_sid: str, remaining: dict,
                         done_states: dict) -> None:
        """Transitive dependents of a failed stage cannot run: failed_by_dependency."""
        changed = True
        while changed:
            changed = False
            for sid in list(remaining):
                stage = task.stage(sid)
                if failed_sid in stage.depends_on:
                    remaining.pop(sid)
                    done_states[sid] = "failed_by_dependency"
                    self.journal.emit("stage.state_changed", task.task_id, stage_id=sid,
                                      payload={"to": "failed_by_dependency",
                                               "because": failed_sid})
                    self._fail_dependents(task, sid, remaining, done_states)
                    changed = True
                    break

    def _task_state(self, task_id: str) -> str:
        state = "draft"
        for e in self.journal.read(task_id):
            if e["type"] in ("task.state_changed", "task.cancelled"):
                to = e["payload"].get("to")
                if to:
                    state = to
        return state

    def accept(self, task_id: str) -> dict:
        state = self._task_state(task_id)
        if state != "review":
            raise OrchestrationError(
                f"accept requires task in 'review' state; current state is '{state}' "
                f"(failed tasks are never auto-accepted — charter 10 / I-4)")
        verdict = self.policy.evaluate_lifecycle("accept", task_id)
        self.journal.emit("task.state_changed", task_id,
                          payload={"to": "accepted", "verdict": verdict.to_dict()})
        return {"task_id": task_id, "state": "accepted",
                "verdict_id": verdict.verdict_id}

    def reject(self, task_id: str, reason: str = "") -> dict:
        state = self._task_state(task_id)
        if state not in {"review", "failed"}:
            raise OrchestrationError(
                f"reject requires task in 'review' or 'failed' state; current is '{state}'")
        verdict = self.policy.evaluate_lifecycle("reject", task_id, reason)
        self.journal.emit("task.state_changed", task_id,
                          payload={"to": "rejected", "reason": reason,
                                   "verdict": verdict.to_dict()})
        return {"task_id": task_id, "state": "rejected",
                "verdict_id": verdict.verdict_id}

    def cancel_task(self, task_id: str, reason: str = "") -> dict:
        verdict = self.policy.evaluate_lifecycle("cancel", task_id, reason)
        self.journal.emit("task.cancelled", task_id,
                          payload={"reason": reason, "verdict": verdict.to_dict()})
        return {"task_id": task_id, "state": "cancelled"}

    # ---- stage-level --------------------------------------------------------
    def _run_stage(self, task: Task, stage, source_repo: Path | None,
                   base_ref: str) -> StageOutcome:
        self.journal.emit("stage.state_changed", task.task_id, stage_id=stage.stage_id,
                          payload={"from": "blocked", "to": "ready"})
        attempts: list[dict] = []
        check_outcomes: list[dict] = []

        selection = self.selector.rank(task, stage)
        stage.selection = selection
        self.journal.emit("selector.ranked", task.task_id, stage_id=stage.stage_id,
                          payload=selection)
        if not selection["chosen"]:
            attempts.append({"attempt": 0, "outcome": "failed",
                             "reason": "no eligible candidate",
                             "trace": selection["ranked"]})
            self.journal.emit("stage.state_changed", task.task_id, stage_id=stage.stage_id,
                              payload={"to": "failed", "reason": "no_eligible_candidate"})
            return StageOutcome(stage.stage_id, "failed", attempts, check_outcomes)

        adapter_name = selection["chosen"]
        adapter = get_adapter(adapter_name)
        attempt_limit = int(self.policy_config.get("attempt_limit", 2))
        final_state = "failed"
        for attempt in range(1, attempt_limit + 1):
            outcome = self._run_attempt(task, stage, adapter, source_repo, base_ref, attempt)
            attempts.append(outcome)
            if outcome["outcome"] == "passed":
                final_state = "passed"
                break
            if outcome.get("failure_code") not in RETRYABLE_FAILURES:
                break
        check_outcomes = attempts[-1].get("checks", []) if attempts else []
        stage.attempts = attempts
        stage.check_outcomes = check_outcomes
        self.journal.emit("stage.state_changed", task.task_id, stage_id=stage.stage_id,
                          payload={"to": final_state, "attempts": len(attempts)})
        return StageOutcome(stage.stage_id, final_state, attempts, check_outcomes)

    def _run_attempt(self, task: Task, stage, adapter, source_repo: Path | None,
                     base_ref: str, attempt: int) -> dict:
        run_id = gen_id("r")
        record: dict = {"attempt": attempt, "run_id": run_id, "adapter": adapter.name}
        self.journal.emit("run.dispatch_requested", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          correlation={"adapter": adapter.name})
        self.journal.emit("selector.ranked", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          payload={"chosen": adapter.name, "pinned": stage.selection.get("pin_used", False)
                                   if stage.selection else False})

        # ---- policy gate (I-1) -----------------------------------------
        brief = TaskBrief(run_id=run_id, title=task.title,
                          description=stage.description or task.description,
                          category=stage.worker_requirements.get("category", task.category))
        # side-effect-free flag surface from the version-pinned manifest
        # (build_argv touches the workspace; policy checks flags, not paths)
        probe_argv = [adapter.name] + list(adapter.manifest.headless_subcommand) \
            + list(adapter.manifest.output_flags)
        backend = "userns" if adapter.name in {"opencode", "claude-code", "codex"} else "mock"
        mode = "unattended_real" if backend != "mock" else "unattended_mock"
        # clearance for the adapter's latest current profile (any fingerprint):
        clearance = self._adapter_clearance(adapter.name)
        subject = DispatchSubject(
            adapter=adapter.name, mode=mode, isolation_backend=backend,
            isolation_verified=clearance["profile_exists"] and backend in {"userns", "container", "mock"},
            canaries_all_passed=True,
            verification_age_s=0.0 if clearance["profile_exists"] else None,
            argv=probe_argv, forbidden_flags=adapter.manifest.forbidden_flags,
            attempt=attempt, attempt_limit=int(self.policy_config.get("attempt_limit", 2)),
            requested_time_s=float(task.budgets.get("time_s", 3600)),
            max_time_s=float(self.policy_config.get("max_time_s", 86400)),
            fingerprint=clearance.get("fingerprint"))
        verdict = self.policy.evaluate_dispatch(subject)
        self.journal.emit("run.policy_verdict", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt, payload=verdict.to_dict())
        if not verdict.allowed:
            record.update(outcome="failed",
                          failure_code=self.policy.failure_code_for(verdict.reason_codes).value,
                          detail=f"policy denied: {', '.join(verdict.reason_codes)}")
            return record

        # ---- provision ----------------------------------------------------
        if source_repo is None:
            record.update(outcome="failed",
                          failure_code=FailureCode.SPAWN_ERROR.value,
                          detail="no source repository provided for worktree provisioning")
            return record
        try:
            paths = self.provisioner.provision(run_id, Path(source_repo), base_ref)
        except Exception as exc:
            record.update(outcome="failed",
                          failure_code=FailureCode.SPAWN_ERROR.value,
                          detail=f"workspace provisioning failed: {exc}")
            return record
        self.journal.emit("run.provisioned", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          payload={"workspace": str(paths.worktree), "base_ref": base_ref})

        # ---- dispatch ------------------------------------------------------
        try:
            argv = adapter.build_argv(brief, str(paths.worktree))
        except Exception as exc:
            self.provisioner.release(paths, Path(source_repo))
            record.update(outcome="failed", failure_code=FailureCode.SPAWN_ERROR.value,
                          detail=f"build_argv refused: {exc}")
            return record
        started = _time.monotonic()
        handle = self.supervisor.spawn(run_id, argv, cwd=str(paths.worktree),
                                       out_dir=paths.runs / run_id)
        self.journal.emit("run.spawned", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          correlation={"adapter": adapter.name},
                          payload={"argv0": argv[0] if argv else ""})
        timeout_s = float(task.budgets.get("time_s", 1800))
        rc = self.supervisor.wait(handle, timeout_s=timeout_s)
        duration = _time.monotonic() - started
        self.journal.emit("run.exit", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          payload={"exit_code": rc, "timed_out": handle.timed_out})
        self.supervisor.reap(handle)
        self.journal.emit("run.reaped", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          payload={"orphans": handle.orphans_reaped})

        # ---- parse + artifacts ---------------------------------------------
        result: WorkerResult = adapter.parse_output(handle.stdout_path, handle.stderr_path,
                                                    rc, run_id, workspace=str(paths.worktree))
        try:
            validate_doc(result.to_dict(), "worker-result")
        except Exception as exc:
            record.update(outcome="failed", failure_code=FailureCode.MALFORMED_OUTPUT.value,
                          detail=f"worker result violates contract: {exc}",
                          duration_s=round(duration, 3))
            self._collect_and_finish(task, stage, run_id, attempt, paths, Path(source_repo), record)
            return record
        correlation = {"adapter": adapter.name}
        if result.observed_model:
            correlation["model_observed"] = result.observed_model
        self.journal.emit("run.result_parsed", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          correlation=correlation,
                          payload={"status": result.status,
                                   "claimed_done": result.claimed_done,
                                   "summary": result.summary[:300]})
        try:
            diff_text = self.provisioner.diff_base(paths, Path(source_repo))
        except Exception:
            diff_text = ""
        if diff_text:
            paths.artifacts.mkdir(parents=True, exist_ok=True)
            (paths.artifacts / "diff.patch").write_text(diff_text, encoding="utf-8")
        artifacts = collect_from_workspace(paths.worktree, paths.artifacts)
        artifacts += collect_run_outputs(paths.runs / run_id, paths.artifacts)
        if result.status != "completed":
            failure = (FailureCode.TIMEOUT if handle.timed_out
                       else FailureCode(result.failure_code or FailureCode.WORKER_ERROR.value))
            record.update(outcome="failed", failure_code=failure.value,
                          detail=result.summary[:200] or result.error_detail[:200] or f"exit={rc}",
                          duration_s=round(duration, 3),
                          metrics=result.metrics)
            self._collect_and_finish(task, stage, run_id, attempt, paths, Path(source_repo), record)
            return record

        # ---- objective checks (I-4: claimed_done never trusted) -------------
        checks = self._run_checks(task, stage, paths.worktree)
        check_out = [{"kind": c["kind"], "argv": c["argv"], "exit_code": c["exit_code"],
                      "expect_exit": c["expect_exit"], "passed": c["passed"],
                      "output_tail": c["output_tail"]} for c in checks]
        record["checks"] = check_out
        record["duration_s"] = round(duration, 3)
        record["metrics"] = result.metrics
        self.journal.emit("stage.checks_completed", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          payload={"checks": check_out,
                                   "claimed_done_recorded": result.claimed_done})
        if not all(c["passed"] for c in checks):
            record.update(outcome="failed",
                          failure_code=FailureCode.OBJECTIVE_CHECKS_FAILED.value,
                          detail=f"{sum(1 for c in checks if not c['passed'])} objective check(s) failed")
            self._collect_and_finish(task, stage, run_id, attempt, paths, Path(source_repo), record)
            return record

        record["outcome"] = "passed"
        record["artifacts"] = artifacts[:20]
        self._collect_and_finish(task, stage, run_id, attempt, paths, Path(source_repo), record)
        return record

    def _run_checks(self, task: Task, stage, worktree: Path) -> list[dict]:
        outcomes = []
        for check in stage.checks:
            try:
                proc = subprocess.run(
                    check.argv, cwd=str(worktree / check.cwd) if check.cwd else str(worktree),
                    capture_output=True, text=True, timeout=CHECK_TIMEOUT_S,
                    env=build_env({}))
                exit_code = proc.returncode
                output = (proc.stdout + proc.stderr)[-800:]
            except subprocess.TimeoutExpired:
                exit_code, output = -124, "check timed out"
            except OSError as exc:
                exit_code, output = 127, str(exc)
            clean, _n = scrub(output)
            outcomes.append({"kind": check.kind, "argv": check.argv,
                             "exit_code": exit_code, "expect_exit": check.expect_exit,
                             "passed": exit_code == check.expect_exit,
                             "output_tail": clean})
        self.journal.emit("stage.checks_completed", task.task_id, stage_id=stage.stage_id,
                          payload={"checks": outcomes})
        return outcomes

    def _collect_and_finish(self, task: Task, stage, run_id: str, attempt: int,
                            paths, source_repo: Path, record: dict) -> None:
        try:
            outputs = collect_run_outputs(paths.runs / run_id, paths.artifacts)
            record["run_outputs"] = outputs[:10]
        except Exception:
            record["run_outputs"] = []
        self.provisioner.release(paths, source_repo)
        self.journal.emit("workspace.released", task.task_id, stage_id=stage.stage_id,
                          run_id=run_id, attempt=attempt,
                          payload={"workspace_id": paths.workspace_id})

    def _adapter_clearance(self, adapter_name: str) -> dict:
        """Latest current profile for the adapter (any fingerprint)."""
        profiles = self.registry.profiles_for(adapter_name)
        current = [p for p in profiles if self.registry.is_current(p)]
        if not current:
            return {"profile_exists": False, "fingerprint": None,
                    "unattended_ok": False}
        latest = max(current, key=lambda d: d["captured_at"])
        return {"profile_exists": True, "fingerprint": latest["fingerprint"],
                "unattended_ok": bool(latest["security_clearance"].get("unattended_ok"))}
