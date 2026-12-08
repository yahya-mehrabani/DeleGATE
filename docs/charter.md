# DeleGATE — Project Charter

> **Status: PROPOSED (Phase 0 draft, awaiting review).** This charter was drafted during the RC campaign because the repository referenced `docs/charter.md` but did not contain it. It consolidates the published README with the charter-level constraints given in the campaign master prompt (§1.3). It is not represented as previously accepted. When the owner reviews or supplies an original charter, that document supersedes this one.

## 1. Vision

DeleGATE is a capability-driven platform for discovering, evaluating, and orchestrating AI coding agents. Its goal: multi-agent software engineering that is **measurable, reliable, and repeatable** — the right agent, the right task, the best outcome.

## 2. Scope

**In scope:** agent discovery and onboarding; operational diagnostics; capability profiles with evidence and fingerprints; bounded task decomposition with stages and dependencies; deterministic eligibility and transparent selection (manual pins first); isolated, supervised worker execution; artifact and patch capture; objective validation before subjective review; comparison and benchmarking; drift detection; auditable operations.

**Out of scope (for the RC):** unattended execution of real agents without verified isolation; permanent role assignment to specific tools; universal platform support claims; model-based routing as a default.

## 3. Principles

1. **Evidence over assumptions** — distinguish advertised features from capabilities demonstrated in practice.
2. **Task-based selection** — choose agents for the task, not by fixed role or reputation.
3. **Bounded autonomy** — agents get the permissions they need, limited to an explicit scope.
4. **Isolated execution** — concurrent work stays separated; changes are reviewed before integration.
5. **Independent verification** — tests, builds, and review are the quality gates.
6. **Traceability** — configurations, decisions, and outcomes are preserved for reproducible evaluations.

## 4. Binding constraints

The following constraints are binding for all phases (source: campaign master prompt §1.3, treated as authoritative per assumption A-001):

1. The orchestrator is a **role**, not a dependency on one specific agent.
2. Agent adapters and runtime adapters are **distinct** components.
3. Workspace/repository isolation (worktrees, working directories, prompts, panes) is **not** execution sandboxing.
4. Unattended (T0/T1) execution requires **enforced and verified** security boundaries; detection/monitoring is supplementary only.
5. If required isolation is unavailable, unverifiable, silently falls back, or fails a canary, the corresponding unattended dispatch is **refused**.
6. **Deterministic policy enforcement** takes precedence over all LLM proposals, worker claims, benchmark results, and selector output.
7. Missing evidence is **Unknown** — not proof of support, nor of non-support.
8. Evidence is distinguished as declared / observed / corroborated / operationally verified.
9. Selection is task- and stage-dependent; user selection, pinning, and override are preserved.
10. Worker output is **untrusted data**; a "done" message or exit code alone is not proof of success.
11. Requests outside the pre-authorized scope are **never auto-approved**.
12. Secret handling follows the decision register; tombstones must not reveal removed secret values, fragments, hashes, free text, paths, line numbers, or secret-type labels.
13. **No staging, committing, pushing, publishing, releasing, or external deployment without explicit authorization** (campaign authorization record: `docs/execution/assumptions-and-blockers.md` A-002).

## 5. Architecture boundaries

Separation of concerns (roles, not necessarily separate services; a modular monolith is preferred until evidence justifies distribution):

- **Orchestrator** — coordinates task/workflow state.
- **Agent adapter** — invokes a specific agent CLI/API; parses protocol; maps permissions.
- **Model/provider identity** — identifies underlying model/provider separately from the agent wrapper.
- **Runtime adapter / process supervisor** — owns process lifecycle, streams, timeout, cancellation, reaping.
- **Workspace provisioner** — per-worker worktrees/clones/branches and artifact handoff.
- **Isolation envelope** — enforces filesystem/network/process/privilege/credential/resource boundaries; verifies before dispatch.
- **Deterministic policy service** — sole authority for authorization/safety; nothing overrides it.
- **Capability/evidence registry** — records capabilities and evidence against exact configuration fingerprints.
- **Diagnostics/evaluation subsystem** — measures operational behavior and task performance separately.
- **Selection subsystem** — manual choice and transparent deterministic rules; optional decision models subordinate to policy and pins.

## 6. Phase objectives and exit criteria

Phases 0–8 follow the campaign master prompt; per-phase objectives, deliverables, gates, and live status are tracked in `docs/execution/master-roadmap.md` (§4) and `docs/execution/task-ledger.md`.

## 7. Licensing

DeleGATE is released under the Apache License 2.0. Third-party code or dependencies require verified license compatibility; uncertain provenance means no reuse.
