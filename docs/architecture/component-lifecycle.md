# Component Lifecycle & Operational Semantics

Status: ACCEPTED for RC (Gate 2).

## 1. Worker run lifecycle (normative sequence)

```
pending
  → provisioning   worktree created from base ref (git worktree add), artifact dir created
  → verifying      isolation context built; canaries run if backend not verified for fingerprint
  → (deny path)    policy verdict deny → terminal failed(reason=policy_denied) — no process spawned
  → running        adapter argv spawned DETACHED (own process group, start_new_session=True),
                   stdout/stderr → files (avoid fd-holding; OpenCode probe lesson), stdin=/dev/null
  → reaping        on terminal trigger: SIGTERM group → grace 5s → SIGKILL group → wait() →
                   orphan scan (pgrep on cmdline marker) → second kill → record
  → completed      WorkerResult parsed+validated; artifacts collected+hashed; objective checks run
```

Triggers to `reaping`: normal exit · timeout (wall clock budget) · cancel request · orchestrator shutdown · OOM/kill detected (returncode <0).

## 2. Timeout & cancellation semantics

- Wall-clock timeout from spawn; soft notice at 80% (event emitted); hard kill at 100%.
- Cancel: idempotent command; state → `reaping`; result marked `cancelled`; partial artifacts kept with `partial: true`; stage → validating with failed checks (never passed).
- Retry: new attempt (attempt=N+1), fresh workspace, fresh isolation; previous run artifacts retained. Max attempts default 2, configurable, policy-checked.

## 3. Failure taxonomy (normalized across adapters)

| Code | Meaning | Typical source |
|---|---|---|
| `policy_denied` | deterministic refusal (reason codes attached) | policy |
| `isolation_unavailable` | backend missing/unverified/fallback attempt | isolation |
| `canary_failed` | enforced boundary failed verification | isolation canaries |
| `spawn_error` | argv/flags rejected, binary missing | supervisor/adapter |
| `timeout` | wall-clock exceeded | supervisor |
| `cancelled` | user/orchestrator cancel | orchestrator |
| `malformed_output` | final block missing/schema-invalid | adapter parser |
| `objective_checks_failed` | deterministic checks did not pass | orchestrator |
| `worker_error` | nonzero exit after valid parse | adapter |
| `orphan_risk` | process group survived two kill attempts | supervisor (recorded, escalated) |

## 4. Supervisor implementation contract (Phase 3)

- Spawn via `subprocess.Popen(argv, start_new_session=True, stdout=file, stderr=file, stdin=DEVNULL, env=allowlist_env, cwd=workspace)`.
- Poll with bounded interval; emit heartbeat events (status: running) — never trust CLI TUI state.
- Reap: `os.killpg(pgid, SIGTERM)`; sleep grace; `os.killpg(pgid, SIGKILL)`; `popen.wait(timeout=10)`; orphan scan by unique marker env var `DELEGATE_RUN_ID` via /proc scan (stdlib).
- All supervisor operations emit journal events with run_id correlation.

## 5. Workspace lifecycle

- Provision: `git worktree add --detach <path> <base_ref>` under `workspaces/` root; refuse if path exists or is symlink; record workspace_id, base ref, branch.
- Artifact handoff: worker may commit to its worktree branch; diff = `git diff base_ref` captured post-run; uncommitted changes captured via `git diff` + untracked file copy (bounded size 10MB/file, 200MB/run).
- Teardown: keep workspace until task reaches terminal state + retention window; then `git worktree remove --force` + dir deletion; tombstone event records id + hashes, never contents.

## 6. Journal & recovery

- NDJSON events per run under `state/events/<task_id>/<run_id>.ndjson`; one index file per task.
- Recovery: orchestrator restart scans for runs in non-terminal states → supervisor performs orphan scan/reap → runs marked `failed(reason=orchestrator_restart)`; tasks resume from last terminal stage (bounded, no auto-retry beyond policy).

## 7. Diagnostics lifecycle

Probe bundle = ordered list of checks with exit-code contracts; every probe writes a record (schema: capability-profile/evidence-record) bound to fingerprint; profiles carry `ttl_expires_at` (default 7d for security probes, 30d for smoke); stale profile → ineligible for unattended dispatch (I-2).

## 8. Benchmark harness lifecycle

Same dispatch path as MVP (single code path — no special benchmark privileges); suite = task fixtures + golden solutions + hidden checks; run manifest records harness_version, fingerprints, seeds, window (Track C methodology); results aggregated with Wilson CIs; failures/timeouts preserved and counted.
