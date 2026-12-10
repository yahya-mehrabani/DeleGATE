# Architecture Overview

Status: ACCEPTED for RC (Gate 2, 2026-12-09) · Implements charter §5 boundaries; constraints D-001..D-013 binding.

## 1. System purpose

DeleGATE is a local-first orchestrator that takes bounded coding tasks, plans them into stages, selects eligible workers from capability evidence, runs them in isolated workspaces under enforced host-side isolation, validates outputs objectively, and hands results to a human for acceptance. It never treats worker self-reports as success and never lets any model output override deterministic policy.

## 2. Component map (single process, modular monolith)

```mermaid
flowchart LR
  CLI[delegate CLI] --> ORCH[Orchestrator]
  ORCH --> POL[Policy Service]
  ORCH --> SEL[Selector rules+manual]
  ORCH --> SUP[Runtime Supervisor]
  SUP --> ISO[Isolation Provider]
  SUP --> WS[Workspace Provisioner]
  SUP --> AD[Agent Adapters]
  AD --> W1[mock/echo workers]
  AD --> W2[opencode adapter]
  AD --> W3[claude/codex contract-only]
  SUP --> REG[Capability/Evidence Registry]
  DIAG[Diagnostics Engine] --> REG
  BENCH[Benchmark Harness] --> SUP
  SUP --> J[(Event Journal NDJSON)]
  ORCH --> ART[Artifact Store]
```

| Component | Responsibility | Not responsible for |
|---|---|---|
| Orchestrator | task/stage state machine, scheduling, retries, human gates | running workers itself |
| Policy Service | deterministic allow/deny on every dispatch and lifecycle action; sole authority (D-006) | anything discretionary |
| Selector | ranks operationally-eligible candidates using profiles + explicit rules; manual pins always win (D-009/D-110) | granting permissions, overriding policy |
| Runtime Supervisor | process lifecycle: spawn detached, capture streams, timeout, cancel, reap process groups | deciding whether dispatch is allowed |
| Workspace Provisioner | per-run git worktree + artifact dir; handoff via git (commits/diff) | enforcement boundaries |
| Isolation Provider | build + verify enforced boundary per run (fs/net/proc/creds); canaries; fail-closed | task logic |
| Agent Adapters | translate TaskBrief → vendor CLI argv; parse NDJSON stdout → normalized WorkerResult; own version-pinned flag manifests (D-106) | policy decisions |
| Capability/Evidence Registry | versioned profiles + evidence records with fingerprints, TTL, invalidation (D-109) | live probing (delegates to diagnostics) |
| Diagnostics Engine | probe bundles (static/smoke/conformance) against adapters, producing profiles | dispatching user tasks |
| Benchmark Harness | run task suites under same controls as MVP; metrics + provenance | production task intake |
| Event Journal | append-only NDJSON, correlation ids, redaction | mutable state |
| Artifact Store | per-run artifacts, diffs, logs (redacted) | judging correctness |

## 3. Repository layout (RC)

```
delegate/            Python package (ADR-001)
  core/              ids, events, results, state machines, journal
  policy/            policy service + rules
  isolation/         provider interface + mock/userns backends + canaries
  workspace/         git worktree provisioner + artifact store
  runtime/           process supervisor
  adapters/          base + mock + echo + opencode (claude/codex manifests only)
  registry/          capability profiles + evidence records
  diagnostics/       probe bundles engine
  selection/         rules selector
  orchestration/     task intake, stage DAG, MVP runner
  benchmark/         harness skeleton + suites
  onboarding/        onboarding + drift + guidance proposals
  cli/               argparse entrypoints
  contracts/         schema validation (stdlib)
tests/               pytest suites (unit/integration/security)
docs/                this documentation set
```

## 4. End-to-end flow (happy path)

1. Operator writes task JSON (validated against `docs/contracts/task.schema.json`).
2. Orchestrator validates intake, plans stages (bounded DAG, depth ≤ 4, fan-out ≤ 8).
3. For each stage: registry → eligibility list; selector ranks; pin honored; policy service makes final allow/deny verdict per dispatch.
4. Supervisor provisions workspace (worktree), builds isolation context, runs canaries if backend unverified for this fingerprint, dispatches adapter command detached, streams NDJSON events into journal.
5. On exit: supervisor reaps process group; adapter parses output → WorkerResult (schema-validated); objective checks (deterministic) run in workspace; results + artifacts recorded.
6. Review stage: objective verdicts + artifacts surfaced to operator; accept/reject recorded. Worker claims never auto-accept (D-008/D-010).

## 5. Extension points (deliberately minimal)

- New isolation backend = implement `IsolationProvider` (verify(), canaries(), wrap()).
- New agent = implement `AgentAdapter` with versioned flag manifest + preflight probe; no core changes.
- Model-based selector: interface exists, default OFF (D-110); cannot bypass policy or pins.

## 6. Non-goals for RC

No network service, no database (JSON journal + files), no remote orchestration, no plugin marketplace, no auto-merge of worker patches to any real branch (artifact handoff only), no unattended real-agent dispatch until a verified isolation backend passes canaries (D-004/D-005, B-001).
