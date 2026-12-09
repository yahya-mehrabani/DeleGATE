# Phase 5 — Delegation MVP Report

Date: 2026-12-09 · Branch: `execution/rc-campaign` · Gate 5 verdict: **PASS** (evidence below)

## 1. Objective & scope

Ship the delegation MVP on a single dispatch path: schema-validated task intake, bounded stage DAG, eligibility from the capability registry, manual pins first + explainable rule-based selection, concurrent isolated dispatch, artifact capture, deterministic objective checks, and human accept/reject gates — fully journal-recorded, with no model-based selector (D-110).

## 2. What was built

| Component | Delivers |
|---|---|
| `delegate/orchestration/intake.py` | Task/Stage/Check dataclasses; schema validation via `task.schema.json` (unknown fields rejected); honest `IntakeError` |
| `delegate/orchestration/dag.py` | Acyclicity (DFS), unknown-dependency rejection, bounds (depth ≤ 4, parallel width ≤ 8), deterministic topological order |
| `delegate/orchestration/selector.py` | Eligibility = enabled ∧ current profile ∧ unattended clearance; ranking = pins first, then verdict quality, then preference order; full explainable trace per candidate (D-009/D-110) |
| `delegate/orchestration/runner.py` | Wave-based stage execution with `ThreadPoolExecutor` (bounded by max_concurrency=2); per attempt: manifest-based policy probe → policy verdict → worktree provision → detached spawn → wait/timeout → reap → contract-validated parse → artifact collection (contained, capped, diff saved) → objective checks; retries bounded by attempt_limit and only for retryable failures (timeout/worker_error); dependency-failure propagation (`failed_by_dependency`) |
| `delegate/core/events.py` | Journal made thread-safe (lock) for concurrent stage writes |
| `delegate/policy/service.py` | Lifecycle verdicts now schema-valid (`subject.mode=interactive`; task_id recorded in check detail) |
| `delegate/cli/run_cli.py` | `delegate run task/show/accept/reject` with human-gate enforcement |
| `examples/task-greeting.json` | Demo task fixture (mock pin + objective check) |

## 3. Verification evidence (`docs/execution/evidence/`)

1. **`phase5-pytest.txt`** — `python3 -m pytest tests/ -q` → **100 passed, 0 failed** (17 new: intake schema rejection incl. unknown fields; DAG cycles/unknown deps/depth/width/order; pin-wins with trace; unregistered adapter ineligible; unattended network-limited adapter ineligible; happy path → review; **liar worker (claimed_done=true, no artifact) fails objective checks — I-4**; crash worker retries twice then fails; concurrent independent stages pass; dependency failure skips dependents; artifacts collected; accept/reject state gates).
2. **`phase5-demo-run.txt`** — live demo: diagnostics → clearance; `delegate run task` → stage passed → task `review`; `delegate run accept` → `accepted` (verdict recorded); negative control: accepting a task in `draft` state **refused** ("failed tasks are never auto-accepted — charter 10 / I-4"); journal excerpt shows the full event chain (dispatch_requested → policy_verdict allow → provisioned → spawned → exit → reaped → checks → review).

## 4. Key findings / fixes made by evidence

1. **Human-gate hole found and closed by demo evidence:** `accept` initially recorded acceptance regardless of task state — the demo's negative control caught it. `accept` now requires `review`; `reject` requires `review|failed`; anything else is refused with the honest reason (tested).
2. Policy probe argv built from the version-pinned manifest (side-effect-free) after the first demo showed `build_argv` touching a fake workspace.
3. `run.result_parsed` events omit `model_observed` when the adapter reports none (schema honesty — no nulls in correlation).
4. Journal writes are now lock-protected for concurrent waves; artifact diffs are saved as real `diff.patch` artifacts.

## 5. Honest scope statement

- MVP executes **deterministic workers end-to-end** (mock/echo). OpenCode dispatch through the full path is implemented but remains blocked by two honest gates: policy `enabled_adapters` (owner authorization, D-104) and clearance `unattended_ok=false` (live provider needs egress; verified jail denies network, ADR-003). The path is proven by unit + demo evidence with mock; live unattended dispatch is explicitly NOT claimed.
- Objective checks are the sole pass authority; worker `claimed_done` is recorded and never trusted (verified by the liar test).
- Retry semantics: bounded (default 2 attempts), only for timeout/worker_error; policy/malformed failures fail fast.

## 6. Next-phase prerequisites

Phase 6 consumes the runner as the single benchmark dispatch path: task-suite fixtures (versioned), run manifests (fingerprints, seeds, window), metrics aggregation with Wilson CIs, echo-vs-mock comparison, methodology doc; selector stays rules-only (defer decision behind D-110 criteria).
