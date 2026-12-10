# Domain Model

Status: ACCEPTED for RC (Gate 2) · Normative for implementation; contracts in `docs/contracts/`.

## 1. Entities

| Entity | Identity | Key fields | Lifecycle owner |
|---|---|---|---|
| Task | task_id (ULID) | title, category, inputs, constraints, budgets {time_s, cost cap}, acceptance_checks[], pins[] | Orchestrator |
| Stage | stage_id | task_id, index, depends_on[], worker_requirements {category, min_capabilities}, status | Orchestrator |
| Candidate | — (derived) | adapter_name, profile_id, eligibility {operational: bool, reasons}, quality summary | Selector |
| Selection | sel_id | stage_id, ranked candidates, chosen, rule_trace, pin_override | Selector |
| PolicyVerdict | verdict_id | action {dispatch,cancel,accept,...}, decision {allow,deny}, reason_codes[], evaluated checks | Policy Service |
| WorkerRun | run_id | stage_id, adapter, fingerprint, isolation {backend, verified}, attempt, state, workspace_id, session refs | Supervisor |
| Workspace | workspace_id | worktree path, base ref, branch name, artifact dir | Provisioner |
| WorkerResult | — (per run) | schema-validated final: status, summary, artifacts[], metrics {tokens, cost, duration}, session_ids, claimed_done (never authoritative) | Adapter |
| ObjectiveCheck | check_id | kind {test,build,lint,custom}, command argv, expected, outcome, evidence path | Orchestrator |
| Artifact | artifact_id | run_id, kind {diff,log,file,events}, path, sha256, redacted bool | Artifact Store |
| CapabilityProfile | profile_id | adapter, version, fingerprint, probes {static, smoke, conformance}, captured_at, ttl_expires_at, verdicts | Diagnostics |
| EvidenceRecord | evidence_id | claim, label {verified,observed,corroborated,declared,inferred,unknown,contradicted}, source {url, type, date}, fingerprint_refs[], confidence | Registry |
| Fingerprint | fp (sha256) | adapter+version+flags+isolation backend+workspace mode+model/effort | Registry |
| IsolationContext | iso_id | backend, params, verification {passed_at, canaries[]}, teardown state | Isolation Provider |

## 2. State machines

**TaskState:** `draft → planned → running → review → accepted | rejected` with terminal `cancelled`, `failed`. Transitions: plan (draft→planned, DAG valid), dispatch (planned→running, policy allow), all stages terminal (running→review), human decision (review→accepted/rejected); cancel allowed from planned/running/review; failed on unrecoverable orchestration error.

**StageState:** `blocked → ready → dispatching → running → validating → passed | failed` (+`cancelled`, `skipped`). `validating` requires every declared ObjectiveCheck to have a recorded outcome; absence of checks = `passed` only if stage declared `checks: none` explicitly.

**WorkerRunState:** `pending → provisioning → verifying → running → reaping → completed | failed | timeout | cancelled`. Entry to `running` requires: workspace ready ∧ isolation verified (or explicitly recorded `isolation: none+interactive` for interactive mock runs) ∧ policy allow. `reaping` is mandatory before terminal state; orphan re-kill attempted twice then recorded as `orphan_risk`.

## 3. Invariants (enforced by code + tests)

1. I-1: No WorkerRun enters `running` without a PolicyVerdict(allow) for the exact (adapter, fingerprint, isolation, mode) tuple.
2. I-2: Unattended mode + isolation backend unverified/failed → verdict deny, reason `isolation_unverified` (D-004/D-005/D-107).
3. I-3: Every state transition emits an Event; journal is append-only; correlation chain task_id→stage_id→run_id present on every event.
4. I-4: WorkerResult without schema-valid `final` block is `failed(reason=malformed_output)`; claimed_done alone never sets stage passed (D-108/D-010).
5. I-5: Fingerprints: any change to adapter version, flags, isolation backend/params, model/effort, workspace mode → new fingerprint; profiles/evidence bound to fingerprints go stale (D-109).
6. I-6: Pins: manual pin beats selector ranking; selector cannot grant permissions; policy may still deny a pinned candidate (D-009).
7. I-7: Cancellation/timeout: supervisor SIGTERMs process group, waits grace 5s, SIGKILLs, records exit; partial artifacts preserved and marked partial (never success).
8. I-8: Retries are idempotent: attempt counter in run identity; duplicate dispatch for same (stage, attempt) refused.
9. I-9: Secret hygiene: env passed to workers = explicit allowlist; journal/artifacts pass redaction filter; tombstones record only non-secret metadata (D-012).
10. I-10: Paths: workspace paths canonicalized; provisioning refuses symlink escapes; artifacts copied with path containment checks.

## 4. Relationship diagram

```mermaid
erDiagram
  Task ||--o{ Stage : contains
  Stage ||--o| Selection : "one active"
  Stage ||--o{ WorkerRun : attempts
  WorkerRun ||--|| Workspace : "one per attempt"
  WorkerRun ||--|| IsolationContext : runs inside
  WorkerRun ||--o{ Artifact : produces
  WorkerRun ||--|| WorkerResult : terminal
  Stage ||--o{ ObjectiveCheck : validated by
  Adapter ||--o{ CapabilityProfile : "version-pinned"
  CapabilityProfile ||--|| Fingerprint : bound to
  EvidenceRecord }o--o{ Fingerprint : references
```