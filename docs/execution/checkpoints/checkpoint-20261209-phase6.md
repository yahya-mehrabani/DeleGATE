# Checkpoint — 2026-12-09 (Phase 6 complete, Gate 6 PASS)

## Campaign state

- Branch: `execution/rc-campaign`; remote HEAD = Phase 6 docs push (after ca8d01e).
- Gates: 0 PASS · 1 CONDITIONAL PASS · 2 PASS · 3 PASS · 4 PASS · 5 PASS · 6 **PASS**.
- Suite: **108 passed / 0 failed**. Live comparison: 12 trials, Wilson CIs, failure-awareness control preserved.

## Key evidence

- `docs/execution/evidence/phase6-pytest.txt` (108/0)
- `docs/execution/evidence/phase6-benchmark-demo.txt` + `phase6-benchmark-manifest.json`
- `docs/implementation/phase-6-comparison-and-decision-models.md` (methodology table §4, selector verdict §5)

## Carry-forward facts

1. Model-based selector DEFERRED with evidence (D-110 confirmed): deterministic ceiling on rules; chat-domain router evidence doesn't transfer; no held-out preference data; attribution audit needs real-agent suites (B-002). Interface-only extension point; can never override pins/policy.
2. CRITICAL process hazard experienced: `git reset --hard` during context recovery REVERTED local unpushed fixes (policy lifecycle subject, journal lock) — caused a schema-validation failure mid-Phase-6. Rule going forward: after any sync, re-verify fixes with targeted greps before running suites (grep '"mode": "interactive"' delegate/policy/service.py; grep threading delegate/core/events.py).
3. Wilson bounds for x=n give hi=1.0 and for x=0 give lo=0.0 exactly (mathematical property) — uncertainty lives in the opposite bound; documented in tests.
4. runner.py was lost once to `git clean` before being pushed — always verify remote file existence (`git ls-tree`) for critical modules before assuming persistence.

## Next actions (Phase 7 → onboarding)

1. `delegate/onboarding/`: onboard(adapter) workflow = discover (preflight/version) → probes (reuse DiagnosticsEngine) → profile → guidance proposal generation (markdown from manifest+probes; REVIEW-GATED, never auto-activated).
2. Drift: detect adapter_version change vs latest profile fingerprint → invalidate bound evidence (registry.invalidate_fingerprint) + journal event.
3. CLI `delegate onboard --adapter X` + `delegate drift check`; guidance proposals written to state/onboarding/proposals/ with review status.
4. Tests: idempotent re-onboarding, drift invalidation, proposal content, refusal paths. Evidence `evidence/phase7-*`; report + ledger + checkpoint + push.

## Blockers unchanged

B-002, B-003, OpenCode unattended (network policy).

## Recovery

Re-read this checkpoint + `phase-6-comparison-and-decision-models.md`. Sync + verify fixes (see §2). Continue at Next actions 1.
