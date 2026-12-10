# Phase 6 — Comparison, Benchmarks, and Decision Models Report

Date: 2026-12-09 · Branch: `execution/rc-campaign` · Gate 6 verdict: **PASS** (methodology + evidence below)

## 1. Objective & scope

A reproducible, failure-aware benchmark harness with uncertainty + provenance on every number; manual pinning and transparent rule-based selection measurable as baselines; a model-based selector **evaluated and deferred** with documented reasons (D-110). No universal-best claims — performance is reported per suite version, candidate, and window.

## 2. What was built

| Component | Delivers |
|---|---|
| `delegate/benchmark/suite.py` | Suite manifest validation (unique task ids, checks well-formed, explicit held-out tasks never run unless requested); canonical-JSON suite fingerprint recorded in every run manifest |
| `delegate/benchmark/metrics.py` | Wilson 95% score intervals (empty sample ⇒ (0,0,0) — never invented confidence), nearest-rank percentiles (None for empty), per-candidate aggregation preserving failures/timeouts and failure taxonomy counts |
| `delegate/benchmark/harness.py` | Comparison loop over suite × candidates × trials **on the single Phase 5 dispatch path** (no privileged benchmark path); per-trial candidate pinning (manual-selection baseline); run manifest with suite fp/version, harness + python versions, timestamps, per-trial records (state, failure_code, duration, metrics, run_id, task fingerprint); manifest persisted to `<state>/benchmarks/<id>.json` |
| `delegate/cli/benchmark_cli.py` | `delegate benchmark run` (human + `--json` output incl. CI display) |
| `examples/suites/demo-suite.json` | Versioned demo suite incl. a deliberate **failure-awareness control** (impossible task that must fail for every candidate) |

## 3. Verification evidence (`docs/execution/evidence/`)

1. **`phase6-pytest.txt`** — `python3 -m pytest tests/ -q` → **108 passed, 0 failed** (8 new: Wilson math incl. degenerate 0/0 and all-success/all-failure bounds; percentile no-invention; suite validation rejects duplicates/missing/duplicate-holdouts; comparison failure-awareness with provenance; repeated trials record sample counts; pin-routing honesty — echo cannot pass mock's task; invalid inputs refused).
2. **`phase6-benchmark-demo.txt` + `phase6-benchmark-manifest.json`** — live comparison: suite `suite_...cafe001` v1.0.0, fp `fp_e3e1b4c22...`, candidates mock+echo × 3 tasks × 2 trials = 12 trials; both candidates 2/6 (rate 0.33, Wilson CI95 [0.10, 0.70]); 4 failures each — **all preserved with taxonomy** (`objective_checks_failed`); manifest id `b_29382ad732334ca1b90bbd91e64c4883` persisted.

## 4. Methodology (controls implemented vs deferred)

| Control (master prompt §9 / Track C) | Status |
|---|---|
| Failure-awareness (preserve failures/timeouts) | **Implemented** — impossible-task control proves failures recorded + counted |
| Uncertainty (sample counts, CIs; no significance claims) | **Implemented** — Wilson CI95 on every rate; no significance claimed anywhere |
| Provenance (suite fp/version, harness, python, per-trial fingerprints) | **Implemented** in run manifest |
| Contamination control | **Implemented** — explicit `held_out_tasks` never run unless `--include-held-out` |
| Objective vs subjective separation | **Implemented** — pass/fail from deterministic checks only; no LLM judge anywhere in RC |
| Repeated trials | **Implemented** (`--trials N`) |
| Cross-family/blind judging, calibration | **Deferred** — no subjective judging exists in RC to calibrate (documented; needed only when LLM-graded stages arrive) |
| Selection regret measurement | **Partial** — per-candidate rates + CIs measurable; regret vs best-observed computable from summaries; full regret protocol deferred with the selector (D-110) |

## 5. Decision-model verdict: model-based selector DEFERRED (D-110 confirmed)

Evidence-based reasons (from Phase 1 Track C + this phase):
1. Rule-based baselines are now measurable; on deterministic suites the rules achieve the ceiling (selection reduces to eligibility, which policy already enforces).
2. RouteLLM-style preference-trained routers show benefit in **chat** domains (E-21); agentic transfer unproven; Not Diamond claims vendor-only.
3. No held-out preference data exists in this campaign (≥1k labeled outcomes per D-110 condition (ii) — absent).
4. Harness-vs-model attribution risk (E-18): any selector claim would require a difference-of-differences audit protocol that first needs real-agent suites (blocked: B-002).

The selector extension point remains interface-only (`orchestration.selector`), default OFF, and — per policy architecture — **cannot override pins or policy** regardless of future implementation. Revisit trigger: D-110 conditions met on held-out real-agent suites.

## 6. Honest scope statement

The demo suite measures **harness mechanics**, not model quality: both candidates are deterministic workers with by-design pass/fail behavior. The 0.33 rates with wide CIs demonstrate uncertainty reporting, not agent rankings. Real-agent quality comparison requires the B-002 credential path and is explicitly out of RC scope.

## 7. Next-phase prerequisites

Phase 7 consumes diagnostics + profiles + fingerprints for onboarding: onboard CLI workflow (discover → probe → profile → guidance proposal), drift detection (fingerprint change ⇒ invalidate bound evidence), idempotent re-onboarding, proposal artifacts requiring explicit operator review (never auto-activated).
