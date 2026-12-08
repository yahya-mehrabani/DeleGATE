# Reliability, Observability, Data Lifecycle

Status: ACCEPTED for RC (Gate 2) · Proposes Q-003 retention policy (operator-acceptable defaults).

## 1. Reliability requirements

- Every operation has an explicit lifecycle and terminal outcome (§12.2); no silent in-between states — transitions are journal events.
- Retries: idempotent by attempt identity (I-8); unsafe retries (non-idempotent stages) require explicit operator flag.
- Bounded concurrency: default max 2 concurrent runs (sandbox: 2 vCPU); fan-out cap 8/stage; queue, never unbounded spawn.
- Output buffering: streams → files with size caps (10MB/file default, config); heartbeats keep liveness observable.
- Restart recovery: see component-lifecycle §6; partial results preserved, marked partial, never success.
- Clock: all timestamps UTC ISO-8601; durations from monotonic clock.

## 2. Observability

- Correlation: every event carries task_id, stage_id, run_id, attempt, adapter, fingerprint, isolation_backend, model_observed (if reported), workspace_id.
- Event types (v1): task.created/planned/state_changed; stage.*; run.dispatch_requested/policy_verdict/provisioned/verification/spawned/heartbeat/exit/reaped/result_parsed/checks_completed/artifacts_collected; profile.captured; evidence.recorded; selector.ranked; benchmark.run_started/finished.
- Metrics derived from journal (no separate store): run success rate, duration p50/p95, tokens/cost (where reported), canary pass rates, retry counts.
- Health: `delegate doctor` reports python version, git presence, isolation backends available+verified status, registry staleness summary, workspace leaks (non-terminal runs with live worktrees).

## 3. Redaction (single choke point)

`core.redaction.scrub(text) -> (text, findings_count)` applied at: journal writes, artifact log capture, WorkerResult storage, profile storage, diagnostics output. Patterns: PEM keys, AWS keys, generic `secret/token/password` assignment, bearer headers, plus custom operator patterns. Scrubbing is conservative (over-match acceptable); findings counted, values never stored.

## 4. Data lifecycle & retention (Q-003 proposal)

| Data | Default retention | Deletion |
|---|---|---|
| Event journal | 30 days | `delegate gc --journal --older-than 30d` |
| Artifacts (diffs/logs/files) | 14 days | gc removes files + tombstone event {id, sha256, reason} |
| Workspaces | until task terminal + 24h | worktree remove + dir delete + tombstone |
| Capability profiles | until TTL expiry (never auto-delete; marked stale) | explicit `delegate registry prune --expired` |
| Evidence records | immutable; superseded-not-deleted | only explicit operator purge with audit event |

Tombstones contain: entity id, sha256, deletion reason, timestamp — never content, paths-with-secrets, or secret-derived metadata (D-012). `delegate gc` is idempotent; concurrent-safe via marker files.

## 5. Failure classification & triage (operator runbook seed)

| Symptom | Likely cause | First action |
|---|---|---|
| Runs stuck in `running` past budget+grace | orphan/hold-stdout issue | `delegate doctor`; check run stderr file; manual `delegate run reap <run_id>` |
| `isolation_unavailable` spike | kernel userns disabled or unshare missing | verify `unshare -Ur true`; fall back to interactive mock mode (never unattended real) |
| `canary_failed` | backend regression | rerun `delegate isolation canaries --backend X`; do not disable canaries; file issue |
| Profiles all stale | clock skew or TTL too tight | check captured_at vs system time; adjust TTL config; re-run diagnostics |
| Malformed_output on one adapter | vendor CLI drift | re-run preflight probe; update flag manifest; pin version |

## 6. Configuration (safe defaults)

`delegate.json` (per-repo or global), validated at load: `{max_concurrency: 2, stage_fanout: 8, run_timeout_s: 1800, attempt_limit: 2, isolation: {required_for_unattended: true, backend_order: ["userns","mock"]}, retention: {...above}, redaction: {custom_patterns: []}, selector: {model_based: false}}`. Unknown keys rejected; types checked; no shell evaluation anywhere in config path.
