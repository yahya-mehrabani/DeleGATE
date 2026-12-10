# Phase 1 — Decision Register Proposal

Date: 2026-12-09 · Status: all items PROPOSED unless noted; nothing here silently rewrites an accepted decision. Accepted decisions remain D-101..D-104 (campaign scope) and charter constraints D-001..D-013.

## Proposed new decisions (evidence-derived)

| ID | Proposed decision | Evidence | Impact if accepted |
|---|---|---|---|
| D-106 | Agent adapters carry versioned flag manifests and run preflight probes before dispatch; `--help` output is not treated as the contract. | Track A: flag drift across CC/Codex/OpenCode versions; live probe confirmed flag surface differs from docs. | Adapter schema gains `flag_manifest` + `preflight` steps; contract tests per adapter version. |
| D-107 | Host-side enforced isolation is mandatory for unattended real-agent dispatch; worker-native sandboxes (CC sandbox, Codex sandbox modes) are second-layer only. Policy blacklists bypass/auto-approve flags (`--auto`, `danger-full-access`, `bypassPermissions`). | Track A: CC sandbox covers shell only; Codex bypass flag; OpenCode `--auto`. Charter 3/4/5. | Policy service denies dispatch when isolation backend unverified; canary suite required per backend. |
| D-108 | Worker final outputs use a JSON-schema-constrained structured contract where the CLI supports it (CC `--json-schema`, Codex `--output-schema`, OpenCode JSON events), and are always validated server-side; self-report/exit code never equals success. | Track A+C: schema-constrained finals; Track B: evidence-gated completion; charter 10. | Normalized worker result schema (Phase 2 contract C-7). |
| D-109 | Every capability/evidence record carries a configuration fingerprint + capture date; relevant fingerprint changes invalidate affected evidence (TTL semantics); fresh task-quality evidence never refreshes stale security evidence. | Track C: verifier decay/benchmark maintenance debt; Track A/B: ecosystem drift (renames, archives, license changes). | Fingerprint + invalidation engine (Phase 4). |
| D-110 | Selection is manual + transparent deterministic rules for the RC; a model-based selector is default-off behind a flag and only enabled if it beats rule baselines by a pre-registered margin (e.g., regret reduction >10% with CIs on ≥30 held-out tasks/category) and passes difference-of-differences audit. | Track C: RouteLLM chat-domain evidence; agentic transfer unproven; master prompt Gate 6. | Selector subsystem ships rules-only; extension point documented. |

## Proposed updates to existing register entries

- **D-103 (Python 3.12 modular monolith)**: evidence strengthened by Phase 1 (minimal supply chain; stdlib-first feasible; framework dependencies rejected by Track B). Still PROPOSED — final ADR-001 in Phase 2.
- **Q-001 (isolation backend)**: narrow to `userns` (unshare-based) backend candidate verified available on this host; container backend deferred behind same interface.
- **Q-003 (retention)**: Phase 2 to propose bounded retention with redaction; tombstone rules unchanged (D-012).
- **Q-002 (adapter priority after OpenCode)**: unchanged — requires owner authorization (B-002); design Claude Code + Codex adapters contract-first (documentary evidence only, E-01/E-03).

## Rejected / deferred options (with reasons, per master prompt §13)

| Option | Verdict | Reason |
|---|---|---|
| Adopt LangGraph/CrewAI/AutoGen/agent-framework as orchestration dependency | Reject (AutoGen archived; frameworks add lock-in; patterns trivially reimplementable) | Track B |
| Adopt claude-squad | Reject | AGPL-3.0 incompatible with Apache-2.0 (E-12) |
| Adopt vibe-kanban / ruflo / mco as dependencies | Defer/Reject | Sunsetting / rename churn; concept-adapt only |
| Use SWE-bench as a runtime dependency for RC benchmarks | Defer | Adopt harness pattern (container replay, hidden tests) as independently implemented concept; no dataset dependency for RC |
| Model-based routing service (RouteLLM/NotDiamond style) | Defer default-off | E-21; conditions in D-110 |

## Owner actions requested (non-blocking)

1. Review PROPOSED charter + decision register (D-001..D-013, D-103, D-106..D-110).
2. Confirm Herdr's intended role (candidate runtime tool, not dependency).
3. When ready: authorize credentials/ToS for additional agent CLIs (closes G-01/G-05).
