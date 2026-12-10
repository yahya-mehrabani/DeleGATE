# ADR-001 — Implementation Language, Architecture Style, Packaging

Status: ACCEPTED (Gate 2, 2026-12-09) · Finalizes D-103 · Supersedes no prior decision.

## Context

Phase 1 established: worker CLIs are Unix processes with NDJSON stdout contracts; the stable seam is process+stream control; ecosystem frameworks were rejected as dependencies (Track B); host has Python 3.12.16, Node 24, git 2.47; supply-chain minimality is a stated charter goal; the sandbox provides pytest.

## Decision

1. **Language: Python 3.12** (stdlib-first). Runtime dependencies: none. Dev/test dependencies: pytest only.
2. **Architecture style: modular monolith** — one process, components as modules with explicit interfaces (charter §5 roles, not services).
3. **Packaging:** single package `delegate` via `pyproject.toml` (PEP 621); console entrypoints `delegate` and `python -m delegate`; pure-Python wheel; no compiled extensions.
4. **Schema validation:** in-package minimal JSON-Schema-subset validator (`delegate.contracts`) supporting: type, required, properties, additionalProperties, items, enum, const, minimum/maximum, minLength/maxLength, pattern. Schemas in `docs/contracts/` are authored within this subset (documented per schema). `jsonschema` (third-party) is permitted as a dev-only cross-check in CI, not a runtime dependency.
5. **JSON policy:** stdlib `json`; NDJSON for journals/events; UTF-8 everywhere; ULID-style ids via `secrets.token_hex`-based generator (sortable time prefix) — no uuid dependency needed (stdlib `uuid` acceptable; we use uuid4 for ids where sortability is not required).

## Alternatives considered

| Alternative | Verdict | Reason |
|---|---|---|
| TypeScript/Node monolith | Rejected | Process-control ergonomics (process groups, signals, /proc scans) cleaner in Python; heavier supply chain for equal function |
| Go monolith | Rejected for RC | Slower iteration in campaign; stdlib testing less expressive for table-driven security tests; no functional gain for local-first tool |
| LangGraph/CrewAI/agent-framework | Rejected | Track B: wrong abstraction level, framework lock-in, AutoGen archived |
| Microservices/event bus | Rejected | Master prompt §12.4; no evidence of need; single-host scope |
| Third-party JSON-Schema validator at runtime | Deferred | Validator subset is small, auditable, and keeps runtime supply chain at zero; cross-check with `jsonschema` in dev |

## Consequences

+ Zero runtime deps → minimal SBOM, trivial license compliance, fast cold start.
+ Modular monolith matches charter roles; interfaces allow later extraction if evidence ever justifies it.
− Python GIL bounds CPU concurrency — irrelevant: workers are subprocesses; orchestrator is I/O-bound.
− Minimal validator subset must be kept in sync with schemas (contract tests in Phase 3 pin this).

## Revisit trigger

If a hard requirement emerges for (a) remote/multi-host orchestration, (b) a worker SDK in another language, or (c) features beyond the validator subset — reopen with a new ADR.
