# DeleGATE — Decision Register

> **Status: LIVE campaign register.** Created in Phase 0 (PROPOSED draft); updated through Phase 2. Charter-level constraints D-001..D-013 originate from the campaign master prompt §1.3 and are treated as authoritative (assumption A-001); owner review can still amend any entry. Statuses: `PROPOSED`, `ACCEPTED`, `DEFERRED`, `SUPERSEDED`.

## Binding constraints (charter §4)

| ID | Decision | Status | Evidence / source | Revisit trigger |
|---|---|---|---|---|
| D-001 | Orchestrator is a role, not a vendor dependency | ACCEPTED (campaign) | Master prompt §1.3.1; architecture-overview §2 | Owner review |
| D-002 | Agent adapters and runtime adapters are distinct | ACCEPTED (campaign) | Master prompt §1.3.2; **ADR-002** (interfaces, single dispatch path) | ACP adoption across majors |
| D-003 | Worktree/workspace isolation ≠ execution sandboxing | ACCEPTED (campaign) | Master prompt §1.3.3; threat-model T-01/T-14 | Never (security invariant) |
| D-004 | Unattended execution requires enforced+verified boundaries | ACCEPTED (campaign) | Master prompt §1.3.4; ADR-003 §1 posture | Never (security invariant) |
| D-005 | Refuse unattended dispatch when isolation unverifiable/fallback/canary-fail | ACCEPTED (campaign) | Master prompt §1.3.5; ADR-003 §1.1/§6; invariant I-2 | Never (security invariant) |
| D-006 | Deterministic policy overrides all LLM/worker/benchmark/selector output | ACCEPTED (campaign) | Master prompt §1.3.6; architecture-overview §2; invariant I-1 | Never (security invariant) |
| D-007 | Missing evidence = Unknown | ACCEPTED (campaign) | Master prompt §1.3.7; evidence-record schema label enum | Never (evidence invariant) |
| D-008 | Evidence levels: declared/observed/corroborated/operationally verified (+verified/unknown/contradicted) | ACCEPTED (campaign) | Master prompt §1.3.8; `evidence-record.schema.json` | Evidence practice review |
| D-009 | Task/stage-dependent selection; pins and overrides preserved | ACCEPTED (campaign) | Master prompt §1.3.9; invariant I-6; Phase 5 implements | Phase 5 review |
| D-010 | Worker output is untrusted; self-report/exit code ≠ success | ACCEPTED (campaign) | Master prompt §1.3.10; invariant I-4; worker-result contract | Never (security invariant) |
| D-011 | No auto-approval outside pre-authorized scope | ACCEPTED (campaign) | Master prompt §1.3.11; policy service fail-closed | Never (security invariant) |
| D-012 | Secret handling: redaction choke point; tombstones reveal no secret-derived metadata | ACCEPTED (campaign) | Master prompt §1.3.12; threat-model T-10; reliability §3–4 | Never (security invariant) |
| D-013 | No commit/push/publish/deploy without explicit authorization | ACCEPTED (campaign) | Master prompt §1.3.13, §2.5; A-002 records scope | Owner instructs otherwise |

## Campaign decisions

| ID | Decision | Status | Rationale and evidence | Revisit trigger |
|---|---|---|---|---|
| D-101 | Campaign work on branch `execution/rc-campaign`; PR to `main`; no merge/release without owner action | ACCEPTED (campaign scope) | User instruction "use the yahya-mehrabani/DeleGATE branch for following task"; branch created 2026-12-09 | Owner instructs otherwise |
| D-102 | Missing charter/decision-register drafted as PROPOSED documents, not represented as pre-accepted | ACCEPTED (campaign scope) | Phase 0 repo inspection; master prompt §1 honest-gap policy | Owner review |
| D-103 | Implementation language Python 3.12, stdlib-first (zero runtime deps), pytest dev-only; modular monolith | ACCEPTED (campaign) | **ADR-001** (alternatives rejected with reasons); env inventory | New ADR per revisit trigger |
| D-104 | Live-agent verification limited to OpenCode (no-auth, owner-authorized) + deterministic mock workers | ACCEPTED (campaign scope) | Assumptions A-005, B-002; opencode probe evidence | Credentials/approved CLIs become available |
| D-105 | Model-based selector: default OFF; rule-based + manual selection only for RC | PROPOSED | Master prompt Gate 6 default posture; Track C evidence (chat-domain routing unproven for agentic work) | Phase 6 measured benefit per D-110 conditions |
| D-106 | Adapters carry versioned flag manifests + preflight probes; `--help` is not the contract | ACCEPTED (campaign) | Phase 1 E-01..E-05 (flag drift, live probe); **ADR-002** | Vendor contract-stability evidence |
| D-107 | Host-side enforced isolation mandatory for unattended real-agent dispatch; worker sandboxes second-layer; bypass/auto-approve flags policy-blacklisted | ACCEPTED (campaign) | Phase 1 E-01/E-02/E-03/E-09; **ADR-003**; threat-model T-08 | Never (security invariant) |
| D-108 | Worker finals JSON-schema-validated server-side; self-report never equals success | ACCEPTED (campaign) | Phase 1 E-01/E-03 (schema-constrained finals); `worker-result.schema.json`; invariant I-4 | Never (security invariant) |
| D-109 | Every capability/evidence record carries fingerprint + capture date; relevant changes invalidate; fresh quality evidence never refreshes stale security evidence | ACCEPTED (campaign) | Phase 1 E-19 (verifier decay); drift log E-05/E-11/E-12/E-13; invariant I-5; Phase 4 registry | Evidence-practice review |
| D-110 | Selection rules-only for RC; model selector default-off behind flag; enable only on pre-registered margin (>10% regret reduction, CIs, ≥30 held-out tasks/category) + difference-of-differences audit | ACCEPTED (campaign) | Track C methodology (E-18/E-21); overview §5 extension point | Phase 6 benchmark evidence |

## ADR index

| ADR | Title | Status |
|---|---|---|
| ADR-001 | Language, architecture style, packaging | ACCEPTED |
| ADR-002 | Agent adapter vs runtime adapter split | ACCEPTED |
| ADR-003 | Isolation providers and unattended-dispatch posture | ACCEPTED |

## Open questions carried forward

- Q-001: Isolation backend — design fixed (ADR-003: userns candidate, fail-closed, canaries); **evidence pending Phase 3 canary runs**.
- Q-002: Next adapters after OpenCode — requires owner credentials/ToS authorization (B-002); Claude Code + Codex manifests delivered contract-only.
- Q-003: Retention policy — **proposed** in reliability-and-observability §4 (journal 30d, artifacts 14d, workspaces terminal+24h, profiles TTL-stale-not-deleted); owner acceptance pending.
- Q-004 (new): Owner review of PROPOSED charter + this register (status column flips on review).
