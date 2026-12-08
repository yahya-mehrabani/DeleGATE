# DeleGATE — Decision Register

> **Status: PROPOSED (Phase 0 draft, awaiting review).** Created because the README references this document but it did not exist. Records binding and proposed decisions with rationale, evidence, and revisit triggers. Accepted status is granted only by the repository owner (or explicitly by campaign instructions with evidence). Statuses: `PROPOSED`, `ACCEPTED`, `DEFERRED`, `SUPERSEDED`.

## Binding constraints (from charter §4; recorded here for traceability)

| ID | Decision | Status | Evidence / source | Revisit trigger |
|---|---|---|---|---|
| D-001 | Orchestrator is a role, not a vendor dependency | PROPOSED | Master prompt §1.3.1; README | Architecture review Phase 2 |
| D-002 | Agent adapters and runtime adapters are distinct | PROPOSED | Master prompt §1.3.2 | Phase 2 ADR-002 refines |
| D-003 | Worktree/workspace isolation ≠ execution sandboxing | PROPOSED | Master prompt §1.3.3 | Never (security invariant) |
| D-004 | Unattended execution requires enforced+verified boundaries | PROPOSED | Master prompt §1.3.4 | Never (security invariant) |
| D-005 | Refuse unattended dispatch when isolation unverifiable/fallback/canary-fail | PROPOSED | Master prompt §1.3.5 | Never (security invariant) |
| D-006 | Deterministic policy overrides all LLM/worker/benchmark/selector output | PROPOSED | Master prompt §1.3.6 | Never (security invariant) |
| D-007 | Missing evidence = Unknown | PROPOSED | Master prompt §1.3.7 | Never (evidence invariant) |
| D-008 | Evidence levels: declared/observed/corroborated/operationally verified | PROPOSED | Master prompt §1.3.8 | Evidence schema in Phase 4 refines |
| D-009 | Task/stage-dependent selection; pins and overrides preserved | PROPOSED | Master prompt §1.3.9 | Phase 5 implementation |
| D-010 | Worker output is untrusted; self-report/exit code ≠ success | PROPOSED | Master prompt §1.3.10 | Never (security invariant) |
| D-011 | No auto-approval outside pre-authorized scope | PROPOSED | Master prompt §1.3.11 | Never (security invariant) |
| D-012 | Secret handling per this register; tombstones reveal no secret-derived metadata | PROPOSED | Master prompt §1.3.12 | Phase 2 threat model details |
| D-013 | No commit/push/publish/deploy without explicit authorization | PROPOSED | Master prompt §1.3.13, §2.5 | Campaign A-002 records current authorization scope |

## Campaign decisions

| ID | Decision | Status | Rationale and evidence | Revisit trigger |
|---|---|---|---|---|
| D-101 | Campaign work happens on branch `execution/rc-campaign`; PR to `main`; no merge/release without owner action | ACCEPTED (campaign scope) | User instruction "use the yahya-mehrabani/DeleGATE branch for following task"; branch created 2026-12-09 | Owner instructs otherwise |
| D-102 | Missing charter/decision-register are drafted as PROPOSED documents, not represented as pre-accepted | ACCEPTED (campaign scope) | Phase 0 repo inspection; honest-gap policy of master prompt §1 | Owner review |
| D-103 | Implementation language Python 3.12, stdlib-first, pytest; modular monolith | PROPOSED | Phase 2 ADR-001 to justify; env inventory in baseline report | Phase 2 architecture review |
| D-104 | Live-agent verification limited to OpenCode (no-auth, owner-authorized) + deterministic mock workers | ACCEPTED (campaign scope) | Assumptions A-005, B-002 | Credentials/approved CLIs become available |
| D-105 | Model-based selector: default OFF; rule-based + manual selection only for RC | PROPOSED | Master prompt §9 Gate 6 default posture | Phase 6 evidence shows reliable benefit |

## Open questions carried forward

- Q-001: Which isolation backend becomes the first Verified one on this host (user-namespace backend vs. operator-installed tool)? → resolved experimentally in Phase 3.
- Q-002: Which additional agent CLIs get adapters first once credentials exist? → Track A/B research informs priority; requires owner input on ToS/authorization.
- Q-003: Retention policy for raw worker output and diagnostics → Phase 2 reliability doc proposes; needs owner acceptance.
