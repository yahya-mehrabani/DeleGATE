# DeleGATE — Master Execution Roadmap (RC Campaign)

- **Campaign branch:** `execution/rc-campaign` (base: `main` @ `6f1cd52`)
- **Executor:** autonomous engineering session (Z.ai agent with GitHub, web research, subagent, and Linux sandbox capabilities), acting as Principal Engineer / Architect / Security Architect / Research & Evaluation Lead / Release Engineer per the master prompt.
- **Started:** 2026-12-09
- **Authorization record:** The repository owner instructed: "use the yahya-mehrabani/DeleGATE branch for following task" and "execute the prompt ... do not stop until the goal of task is reached." This is recorded as explicit authorization to create a campaign branch, push phase commits to it, and open a pull request. **Not authorized:** merging the PR, modifying `main` directly, tagging, publishing, releasing, or deploying. See `assumptions-and-blockers.md` A-002.

## 1. Mission

Take DeleGATE from its current research/documentation state to a tested, secure, documented, operationally usable release candidate for at least one explicitly supported configuration, following the master prompt roadmap (Phases 0–8) with phase gates, evidence discipline, and honest reporting of unsupported/unverified areas.

## 2. Execution environment (detected at bootstrap, Phase 0)

| Dimension | Detected value | Implication |
|---|---|---|
| OS / kernel | Linux 5.10.134 (al8-class kernel), x86_64, containerized sandbox | Not the WSL Ubuntu environment mentioned in the master prompt; detect-and-adapt, document portability |
| User | `z` (uid/gid 1001, non-root) | No routine root; aligns with charter constraint on non-root operation |
| CPU / RAM / disk | 2 vCPU, 4 GB RAM, ~8 GB free | Bound concurrency; measure before capacity claims |
| Git | 2.47.3 | OK |
| Python | 3.12.16 (venv at `/home/z/.venv`, pip 26.3) | Primary implementation language (justification in Phase 2 ADR) |
| Node.js | 24.23.0, npm 11.21.3 | Used to install OpenCode; not the implementation language |
| User namespaces | `unshare -Ur` verified working | Candidate real isolation backend (Phase 3); must pass canaries before any unattended real-agent dispatch |
| bwrap / firejail / docker / podman / tmux | absent | Container/VM isolation unavailable; do not assume |
| Network | Outbound HTTPS works (GitHub clone verified) | Web research possible; per-worker network policy still default-deny |
| Agent CLIs | None preinstalled (Claude Code, Codex, Antigravity absent) | Live-agent verification limited to OpenCode (owner-authorized, no auth) + deterministic mock |
| GitHub credentials | Plugin-scoped OAuth only; no local token | Pushes go through the GitHub tool integration; no credential values are read or stored |

## 3. Repository state at bootstrap

- `main` @ `6f1cd52`: `README.md` (project overview, roadmap, status "Phase 0 (charter), awaiting review"), `LICENSE` (Apache-2.0).
- **Absent:** `docs/charter.md`, `docs/decision-register.md`, the entire expected research corpus (`docs/research/phase-1/external/...`, 33 reports), all architecture/contract/implementation/evaluation/release/execution docs, and all source code.
- Consequence handled in Phase 0: a **proposed** charter and decision register are drafted (clearly marked PROPOSED, derived from README + master prompt §1.3 constraints — not fabricated as pre-accepted), the missing research corpus is recorded as a gap, and fresh research is conducted rather than manufactured.

## 4. Phase map and gates

| Phase | Objective | Key deliverables | Gate (summary) | Status |
|---|---|---|---|---|
| 0 | Bootstrap: know true state, protect user changes, durable controls | master roadmap, task ledger, assumptions/blockers, baseline report, proposed charter + decision register, checkpoints dir | repo/state known; artifacts exist | see ledger |
| 1 | Research refresh + 3 Track syntheses + cross-track synthesis | `docs/research/phase-1/external/*` (fresh, dated), `track-a/b/c-*-synthesis.md`, `phase-1-final-synthesis.md`, `phase-1-evidence-and-gap-register.md`, `phase-1-decision-register-proposal.md`, `phase-1-exit-assessment.md` | evidence audited; no quality ranking from docs alone; CONDITIONAL PASS allowed | see ledger |
| 2 | Implementation-ready architecture | `docs/architecture/*` (overview, component model, domain model, lifecycle, threat model, reliability, deployment, ADRs), `docs/contracts/*` versioned schemas + examples | precise enough to implement without guessing | see ledger |
| 3 | Secure execution baseline | Python package `delegate/` core: runtime supervisor, workspace provisioner, isolation provider(s) with verification, policy service, mock workers; pytest suites | safe path + timeout/cancel/reap + isolation verified by tests; no silent fallback | see ledger |
| 4 | Diagnostics, capability profiles, evidence registry | diagnostic engine, fingerprints, evidence store, operator CLI, tests; real diagnostics for mock + OpenCode if permitted | operator can distinguish not-tested/unsupported/failed/expired; stale security evidence blocks dispatch | see ledger |
| 5 | Delegation MVP | task intake, stages/DAG, eligibility, pinning + rule selection, concurrent workers, artifact capture, deterministic validation, accept/reject states; tests | full MVP workflow works with mock workers; works without any LLM selector | see ledger |
| 6 | Comparison, benchmarks, adversarial review, optional decision models | benchmark harness skeleton + example suite, comparison report on mock workers, methodology doc; model selector evaluated and (expected) deferred | reproducible, failure-aware, uncertainty/provenance reported | see ledger |
| 7 | Onboarding, guidance, drift | onboarding CLI workflow, fingerprint drift invalidation, guidance proposal generation (review-gated), tests | mock agent onboarded end-to-end; drift invalidates correct evidence | see ledger |
| 8 | E2E verification + release readiness | full-journey test run, security verification suite, release readiness assessment, risk register, operator docs, packaging (pyproject) | honest READY FOR USE / READY WITH EXPLICIT LIMITATIONS / NOT READY verdict | see ledger |

## 5. Workstream and subagent strategy

- Subagents are used for bounded, independently verifiable tasks (research tracks, doc drafting, adversarial review of consequential artifacts). Each receives a self-contained brief: objective, context, exact scope, allowed files, prohibited actions, required evidence, output format, acceptance criteria.
- Every research track is analyzed through all five lenses (architecture, implementation, security, evaluation, critical/systems) by the agent that owns the track; lenses are never split across agents.
- The primary session owns integration, verification, policy decisions, and final evidence checks. Subagent claims are treated as untrusted until spot-checked.
- If subagents are unavailable, work proceeds sequentially with the same decomposition (limitation recorded).
- Live agent execution: only OpenCode (owner-authorized, no credentials required) and deterministic mock workers. No bypass flags on the host; no loading of unreviewed hooks/MCP/skills into workers; no real credentials touched.

## 6. Evidence rules

Claim labels: `Verified` (documentary/source-level or operationally reproduced), `Corroborated`, `Declared`, `Observed`, `Inferred`, `Unknown`, `Contradicted`. Every material claim carries source URL, source type, publication/event date, version/commit, and confidence. Missing evidence is Unknown — never proof of support or non-support. Desk-researched features are never claimed as operationally verified in this environment.

## 7. Checkpoint and recovery protocol

- Durable state lives in the repository itself (ledger, phase reports, checkpoints, test outputs) — not in conversation memory.
- Before context pressure (target ~60–70%), write `docs/execution/checkpoints/checkpoint-YYYYMMDD-HHMM.md` with phase/task status, evidence paths, next actions, blockers.
- After any recovery: re-read master roadmap, ledger, latest checkpoint, `git status`/`git log`, then continue. Do not repeat completed work whose evidence is fresh.

## 8. Risk controls

| Risk | Control |
|---|---|
| Secret leakage | No credential reads; synthetic secrets only in tests; redaction + tombstone rules enforced in code and tests |
| Unsafe dispatch | Deterministic policy service is the sole authority for dispatch; fail-closed; no silent isolation fallback |
| Fabricated success | Every gate backed by exact commands + outputs stored under `docs/execution/evidence/` |
| Scope explosion | Modular monolith, minimal dependencies, bounded concurrency; measure before capacity claims |
| License contamination | Apache-2.0 compatible only; no code copied from uncertain-license projects; adoption records required |

## 9. Verification conventions

All test evidence is produced by commands run in this environment and stored under `docs/execution/evidence/` (e.g., pytest terminal output). Exact commands are recorded per phase report. Nothing is marked PASSED without stored evidence.
