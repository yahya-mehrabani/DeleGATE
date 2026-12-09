# Checkpoint — 2026-12-09 (Phase 8 complete, Gate 8 PASS — READY WITH EXPLICIT LIMITATIONS)

## Campaign state

- Branch: `execution/rc-campaign`; remote HEAD = Phase 8 push + PR.
- Gates: 0 PASS · 1 CONDITIONAL PASS · 2-7 PASS · 8 **PASS**.
- Suite: **126 passed / 2 skipped / 0 failed** (E2E journey + security S-1..S-10 + packaging).
- Verdict: READY WITH EXPLICIT LIMITATIONS (`docs/release/phase-8-release-readiness.md`).

## Final evidence map

- `evidence/phase8-pytest.txt` (126/0), `evidence/phase8-doctor.txt` (installed entrypoint)
- `docs/release/phase-8-release-readiness.md` (gates, matrix, risks R-1..R-6, quickstart)
- Per-phase evidence phase1..phase7 (see ledger)

## Remaining (post-RC, owner-gated)

- B-002 credentials → real-agent diagnostics/benchmarks (harness ready)
- Network policy for opencode unattended (ADR-003)
- D-104 authorization; PR merge (B-003)
- gc CLI wrapper; CI wiring; wheel publish (D-013)

## Recovery

Everything durable lives in the repo; the PR is the handover artifact. Re-read the release readiness doc first.
