# Checkpoint — 2026-12-09 (Phase 7 complete, Gate 7 PASS)

## Campaign state

- Branch: `execution/rc-campaign`; remote HEAD = Phase 7 docs push (after 13ed65a).
- Gates: 0 PASS · 1 CONDITIONAL PASS · 2-6 PASS · 7 **PASS** (one CONDITIONAL row: live real-agent re-onboarding deferred — binary availability, non-blocking).
- Suite: **114 passed / 2 skipped / 0 failed**.

## Key evidence

- `docs/execution/evidence/phase7-pytest.txt` (114/0)
- `docs/execution/evidence/phase7-onboarding-demo.txt` (onboard → proposal → gated activation → drift → honesty)
- `docs/implementation/phase-7-onboarding-and-learning.md` (findings §4, Gate-7 table §5)

## Carry-forward facts

1. Proposals are documentation-only; activation = separate explicit operator action with policy verdict recorded in the artifact.
2. Drift invalidates old fingerprints (stale-marked, never deleted) and journals with a deterministic hex audit task id (event contract enforced this — good catch by design).
3. Sandbox recycles drop the opencode binary — tests that need live vendor calls must skip honestly; selector test now uses synthetic profiles (binary-independent).
4. opencode reinstall when needed: `npm i -g opencode-ai` (PATH ~/.npm-global/bin).

## Next actions (Phase 8 → release)

1. `tests/test_e2e.py`: full journey (config → diagnostics → task run → artifacts → accept/reject) with mock workers + journal assertions.
2. `tests/test_security.py`: S-1..S-10 from threat model (deny-unverified-isolation, blacklist flags, env allowlist, redaction incl. tombstones, teardown, workspace escape, malformed intake, pin-vs-policy).
3. `pyproject.toml` packaging + `docs/release/phase-8-release-readiness.md` (per-gate verdicts, matrix, install/quickstart, known limitations) + risk register.
4. Evidence `evidence/phase8-*`; final ledger + checkpoint; PR to main (NO merge, B-003).

## Blockers unchanged

B-002, B-003 (PR only), OpenCode unattended (network policy).

## Recovery

Re-read this checkpoint + phase-7 report. Sync + verify fixes (greps: '"mode": "interactive"' in policy/service.py; threading in core/events.py). Continue at Next actions 1.
