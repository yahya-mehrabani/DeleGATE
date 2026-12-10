# Phase 8 — Release Readiness Assessment (Gate 8)

Date: 2026-12-09 · Branch: `execution/rc-campaign` · Verdict: **READY WITH EXPLICIT LIMITATIONS** (one explicitly supported configuration; details and conditions below)

## 1. Executive verdict

DeleGATE is **ready for use** in exactly one tested configuration — the deterministic-worker configuration on this host — with every gate either PASS or CONDITIONAL and all conditions documented. It is **NOT ready** for: unattended dispatch of live vendor agents (blocked by D-104 owner authorization + network policy, see §4), and no claim is made beyond the tested configuration. No unresolved P0 defect exists; all P0 security verifications pass.

## 2. Gate assessment (per master prompt §11)

| Gate | Verdict | Evidence |
|---|---|---|
| Functional acceptance | **PASS** | Full-journey E2E (`evidence/phase8-pytest.txt` — 126/0 incl. `test_full_journey`): install→doctor→onboard→diagnostics→intake→DAG→pinned selection→concurrent dispatch→journal chain→artifacts→timeout-as-failure→tombstone gc→accept. Packaging: `pip install -e .` + `delegate` entrypoint + doctor (`evidence/phase8-doctor.txt`). |
| Security/isolation | **PASS** | Security suite S-1..S-10 all green (`tests/test_security.py`): deny-unverified-isolation, canary-fail denial, blacklist refusal, env allowlist containment (secrets canary), redaction choke point, tombstone hygiene, orphan teardown, escape/traversal guards, pin-vs-policy, malformed/oversized intake. Isolation backend: userns canaries fs_enforced=true (Phase 3 evidence). |
| Reliability/recovery | **PASS** | Timeout→failure preserved; retries bounded (attempt_limit=2, retryable-only); journal is the audit trail; orphan scan reaps strays; orchestrator-restart semantics defined (component-lifecycle §6). |
| Performance/resource bounds | **PASS (bounded claims)** | Measured on this host only: worker dispatch p50 ≈ 0.05 s (mock); benchmark manifest records distributions; no capacity guarantees claimed beyond 2-vCPU host + max_concurrency=2. |
| Supply chain/licensing | **PASS** | Zero runtime dependencies (stdlib-only, ADR-001); pytest dev-only; Apache-2.0 repo; no third-party code reused (pattern-adoption only, Track B recommendations). |
| Data lifecycle/privacy | **PASS** | Retention defaults proposed (reliability §4); `gc_artifacts`/`gc_workspace` emit content-free tombstones (S-6); redaction at every write (S-5). |
| Packaging/install/upgrade/rollback | **PASS (first install)** | pyproject PEP-621, console script `delegate`; install verified; upgrade/rollback = replace venv checkout (documented); uninstall = `pip uninstall delegatedev`. |
| Observability/operator docs | **PASS** | Journal (NDJSON, schema-validated), doctor, run show, diagnostics show/stale, benchmark manifests, runbooks in reliability §5. |
| Usability/first-run | **PASS** | `delegate doctor` → guided subcommands; example task + suite fixtures; onboarding proposals guide configuration. |

## 3. Explicitly supported configuration (the only one)

| Dimension | Supported value |
|---|---|
| OS | Linux 5.10 x86_64 (this container host; user namespaces verified) |
| Runtime | Python 3.12.16 (stdlib-only package) |
| Workers | `mock` + `echo` deterministic adapters (full pipeline) |
| Isolation | `mock` backend (tests/unattended_mock); `userns` backend **verified** (fs/net/pid canaries pass) but not exercised by live vendor runs |
| Dispatch modes | `unattended_mock`, `interactive` |
| Install | `pip install -e .` from repo checkout (verified); wheel build untested in CI |

## 4. Explicitly unsupported / unverified (no silence)

| Area | Status | Blocker / condition |
|---|---|---|
| Unattended real-agent dispatch (opencode/claude-code/codex) | **BLOCKED** | opencode: `unattended_ok=false` (live provider needs egress; jail denies network by design) + D-104 owner authorization; claude-code/codex: B-002 credentials. Path documented (ADR-003 network policy + D-104). |
| WSL2 / macOS / other kernels | **UNVERIFIED** | No host available (G-06); userns semantics vary by kernel — canary suite must pass before any claim. |
| Real-agent quality benchmarks | **OUT OF RC SCOPE** | Requires B-002; harness + methodology ready (Phase 6). |
| Model-based selector | **DEFERRED** (D-110) | Evidence-based deferral documented (Phase 6 §5); extension point only; cannot override pins/policy. |
| Interactive PTY workers, remote orchestration, plugins/skills distribution | **OUT OF SCOPE** | Non-goals for RC (architecture §6). |

## 5. Residual risks & risk register

| ID | Risk | Severity | Mitigation / trigger |
|---|---|---|---|
| R-1 | Live vendor CLIs drift (flags/output schemas) | Medium | Version-pinned manifests + preflight probes (D-106); drift detection (Phase 7) invalidates evidence |
| R-2 | userns jail is chroot-based (no LSM; pivot_root/procfs blocked on host) | Medium | Canaries verify actual boundaries (fs/net/proc/env); unattended_real for live agents additionally blocked by network clearance — defense in depth |
| R-3 | Single-host scope (no remote orchestration) | Low | Explicit non-goal; ADR-001 revisit trigger |
| R-4 | Sandbox environment recycles drop state (binaries) | Low (campaign-only) | Doctor checks; reinstall path documented; tests skip honestly |
| R-5 | Journal growth unbounded without `delegate gc` CLI | Low | `gc_artifacts`/`gc_workspace` implemented + tested; CLI wrapper deferred to post-RC (retention defaults documented) |
| R-6 | Human gate bypass via direct API use | Low | accept/reject enforce state transitions + policy verdicts (tested); documented as API-level guarantee |

## 6. Installation & quick start (exact tested commands)

```bash
git clone https://github.com/yahya-mehrabani/DeleGATE.git
cd DeleGATE && git checkout execution/rc-campaign
python3 -m pip install -e .            # stdlib-only; pytest for dev
delegate doctor                        # environment + component health
python3 -m delegate.cli diagnostics run --adapter mock --backend mock
python3 -m delegate.cli onboard run --adapter mock --backend mock
python3 -m delegate.cli run task --task examples/task-greeting.json \
    --repo <your-git-repo> --state-root ~/.delegate
python3 -m delegate.cli run accept <task_id>   # human gate (review state only)
python3 -m delegate.cli benchmark run --suite examples/suites/demo-suite.json \
    --candidates mock,echo --trials 2 --repo <your-git-repo>
```

Upgrade: replace the checkout, re-run `pip install -e .`, re-run `delegate doctor` + diagnostics (fingerprints may change → profiles refresh). Rollback: `pip uninstall delegatedev` (state under `~/.delegate` is plain JSON/NDJSON). Uninstall removes no state.

## 7. Test evidence summary

| Suite | Result | File |
|---|---|---|
| Full suite (all phases) | **126 passed, 2 skipped, 0 failed** | `evidence/phase8-pytest.txt` |
| Security S-1..S-10 | all pass | `tests/test_security.py` |
| E2E journey | pass | `tests/test_e2e.py::test_full_journey` |
| Isolation canaries (userns) | pass, fs_enforced=true | `evidence/phase3-isolation-canaries.json` |
| Benchmark comparison | 12 trials, CIs + failure control | `evidence/phase6-benchmark-manifest.json` |
| Packaging | editable install + entrypoint + doctor | `evidence/phase8-doctor.txt` |

The 2 skips are live-opencode vendor tests (binary availability in this environment) — honestly skipped, never claimed.

## 8. Operator handover & support matrix

- **Supported:** mock/echo workers, unattended_mock + interactive modes, userns/mock isolation, Linux 5.10 x86_64 (this host class).
- **Conditional (needs owner action):** opencode live (network policy + D-104), claude-code/codex (B-002), WSL2/macOS (G-06 verification).
- **Runbooks:** reliability-and-observability §5 (stuck runs, canary failures, stale profiles, malformed output).
- **Escalation:** all gates' evidence paths listed in `docs/execution/task-ledger.md`; decisions in `docs/decision-register.md`; threat model in `docs/architecture/threat-model.md`.

## 9. Remaining work (post-RC backlog, none blocking)

1. `delegate gc` CLI wrapper over the tested gc functions + retention scheduler.
2. Live-agent onboarding re-run when vendor binaries stabilize (G-05).
3. Real-agent benchmark suites under B-002 (harness ready).
4. CI wiring (pytest + jsonschema cross-check) for external contributors.
5. Wheel/sdist build + PyPI-style distribution (dry-run verified; publish is owner-gated per D-013).
