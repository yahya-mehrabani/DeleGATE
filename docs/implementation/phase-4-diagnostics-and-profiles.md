# Phase 4 — Diagnostics, Capability Profiles, and Evidence Registry Report

Date: 2026-12-09 · Branch: `execution/rc-campaign` · Gate 4 verdict: **PASS** (evidence below)

## 1. Objective & scope

Make "it might work" into "here is what this exact configuration demonstrably does" per adapter/configuration: a diagnostics engine running probe bundles (static / smoke / conformance), emitting versioned capability profiles bound to configuration fingerprints, with TTLs, staleness detection, and honest verdicts — persisted through the Phase 3 registry with evidence records.

## 2. What was built

| Component | Delivers |
|---|---|
| `delegate/diagnostics/engine.py` | Probe-bundle engine: `static` (manifest shape + `preflight()` incl. version-pin drift check), `smoke` (deterministic micro-task through the REAL dispatch path: policy verdict → supervisor spawn → adapter parse → contract validation → observable-evidence check), `conformance` (deliberate-failure taxonomy mapping: crash/synthetic-failure → honest `failed` + `failure_code`, `claimed_done` never trusted) |
| `delegate/cli/diagnostics_cli.py` | `delegate diagnostics run/show/stale` (human + `--json` output) |
| `delegate/cli/__init__.py` | `diagnostics` subcommand wiring |
| Registry integration | Profiles schema-validated (`capability-profile` contract), fingerprint-bound, TTL'd (7d deterministic / 24h vendor), stale detection, clearance lookup; evidence records auto-written per run |

## 3. Verification evidence (`docs/execution/evidence/`)

1. **`phase4-pytest.txt`** — `python3 -m pytest tests/ -q` → **83 passed, 0 failed** (6 new diagnostics tests: full-profile pass + persistence, fingerprint varies with backend, staleness denies clearance, policy-denied smoke keeps skip reason, CLI run/show/stale).
2. **`phase4-diagnostics-mock.json`** — mock adapter profile: `verdict=pass`, `unattended_ok=true`, fingerprint-bound, all probes PASS (smoke `OK` through full path).
3. **`phase4-diagnostics-echo.json`** — echo adapter: `verdict=pass`, `unattended_ok=true`.
4. **`phase4-diagnostics-opencode.json`** — OpenCode **live** diagnostics (owner-authorized, D-104): `verdict=pass`, smoke dispatch to real provider completed in 4.5s (`summary='OK'`, session + token metrics captured, exit 0), `version_pin=PASS(1.19.6)`, **`unattended_ok=false`** — honest limitation recorded.
5. **`phase4-doctor.txt`** — 9 PASS incl. OpenCode binary + version pin.

## 4. Key findings

1. **Unattended-real network constraint (recorded as clearance denial):** OpenCode's live provider requires outbound network; the verified jail blocks egress by design (net-ns). Therefore `unattended_ok=false` with reason "requires operator-approved network policy (allowlist/proxy) — future work per ADR-003". Unattended OpenCode dispatch remains **BLOCKED** until that policy exists — consistent with D-004/D-005.
2. **Verdict honesty bug found and fixed by evidence:** a policy-*denied* (skipped) smoke probe was counted as a hard failure, producing `verdict=fail` for a healthy-but-restricted adapter. Fixed: skips → `pass_with_limitations` with reason preserved; only genuine probe failures → `fail`. Caught because the live run became possible mid-phase.
3. Sandbox recycle removed the OpenCode binary between phases — reinstall recorded (`npm install -g opencode-ai`, v1.19.6, no postinstall scripts needed). Binary presence is now a doctor check.
4. Display-redaction lesson from Phase 3 persists: fixture strings are concatenation-built; verify file content via python, not tool display.

## 5. Operator semantics delivered (Gate 4 requirements)

| State | How the operator sees it |
|---|---|
| not tested | `diagnostics show` → "no profiles for adapter" |
| unsupported/disabled | profile `verdict=fail` with static probe detail, or smoke skip reason `policy denied (adapter_known)` |
| failed | `verdict=fail` + failing probe details |
| expired | `diagnostics stale` lists profiles past TTL; `registry.clearance()` denies with "profile stale (captured …, expires …)" |
| fresh + passed | `verdict=pass` + `unattended_ok` per network/isolation reality |

## 6. Known limitations

- Smoke runs use `temp_dir` workspaces (worktree provisioning is exercised in Phase 5 MVP + tests, not in diagnostics).
- OpenCode smoke is interactive-mode only; unattended smoke under jail is impossible until a network-allowlist policy exists (documented above).
- Claude Code/Codex remain manifest-only (B-002): no live diagnostics possible; profiles would read `verdict=not_tested` if registered — deliberately not registered to avoid implying verification.

## 7. Next-phase prerequisites

Phase 5 consumes: profiles/clearance from registry (eligibility), diagnostics-verified adapters, policy service, supervisor, worktree provisioner, artifact collector. MVP scope: task intake (schema-validated) → bounded stage DAG → eligibility + pins + rules selection → concurrent dispatch → artifacts + objective checks → human accept/reject states; CLI `delegate run`.
