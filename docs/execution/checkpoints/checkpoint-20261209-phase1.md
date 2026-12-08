# Checkpoint — 2026-12-09 (Phase 1 complete, entering Phase 2)

## Campaign state

- Branch: `execution/rc-campaign` @ `257a688` (remote HEAD, local clone synced).
- Gates: Gate 0 PASS · Gate 1 **CONDITIONAL PASS** (conditions: G-01..G-04 research gaps, non-blocking).
- Completed phases: 0 (bootstrap), 1 (research refresh, 3 tracks, cross-track synthesis, evidence/gap register E-01..E-23 + G-01..G-07 + X-01..X-03, decision proposals D-106..D-110).

## Evidence paths (durable, in-repo)

- Phase 0: `docs/execution/baseline-report.md`, `master-roadmap.md`, `task-ledger.md`, `assumptions-and-blockers.md`, `docs/charter.md`, `docs/decision-register.md`.
- Phase 1: `docs/research/phase-1/track-{a,b,c}-*.md` + `synthesis/*` (7 files), `docs/execution/evidence/phase1-opencode-probe.md`.
- Live probe result: OpenCode 1.19.6 headless `run --format json` verified without auth (JSONL events, token/cost accounting, model identity observable). Lesson recorded: workers must run detached with process-group cleanup (children hold stdout open).

## Key decisions in play

- D-103 (PROPOSED): Python 3.12 modular monolith, stdlib-first — to be finalized as ADR-001 in Phase 2.
- D-106..D-110 (PROPOSED): versioned flag manifests + preflight probes; host-side enforced isolation mandatory for unattended real-agent dispatch; JSON-schema-validated worker outputs; fingerprint+TTL evidence; rules-only selector for RC.
- Q-001: `userns` (unshare) backend is the isolation candidate for Phase 3 canaries; container backend deferred behind same interface.
- Authorization: campaign branch + PR only; no merge/release (A-002/B-003).

## Next actions (Phase 2 → then 3)

1. Author `docs/architecture/` set: architecture-overview.md, domain-model.md, component-lifecycle.md, threat-model.md, reliability-and-observability.md (incl. retention/redaction proposal for Q-003), ADR-001/002/003; `docs/contracts/` versioned JSON schemas (task, worker-result, event, capability-profile, evidence-record, policy-verdict) + README with examples.
2. Gate 2 exit assessment (`docs/architecture/phase-2-exit-assessment.md`).
3. Phase 3: implement `delegate/` package (core types, policy service, isolation providers mock/userns + canaries, workspace provisioner, runtime supervisor, mock+echo workers, opencode adapter contract) with pytest suites green locally; evidence via stored pytest output.

## Blockers / risks unchanged

- B-001: unattended real-agent dispatch BLOCKED until userns backend passes canaries.
- B-002: no Claude Code/Codex credentials (adapters designed contract-first only).
- B-003: no merge/release; PR at campaign end.

## Recovery instructions

Re-read: `master-roadmap.md`, `task-ledger.md`, this checkpoint, `phase-1-exit-assessment.md`. Verify `git log origin/execution/rc-campaign` HEAD ≥ 257a688. Then continue at "Next actions" item 1.
