"""Phase 6: benchmark harness — metrics, provenance, failure-awareness."""

import json
import math
from pathlib import Path

import pytest

from delegate.benchmark import (BenchmarkHarness, SuiteError, load_suite,
                                percentile, wilson_ci)


# ---- metrics ----------------------------------------------------------------

def test_wilson_ci_known_values():
    lo, mean, hi = wilson_ci(8, 10)
    assert math.isclose(mean, 0.8)
    assert lo < mean < hi
    # zero-trial case must not invent confidence
    assert wilson_ci(0, 0) == (0.0, 0.0, 0.0)
    # all-success: Wilson upper bound is exactly 1.0; uncertainty shows in the
    # LOWER bound (0.72) — never claim certainty from a finite sample
    lo, mean, hi = wilson_ci(10, 10)
    assert mean == 1.0 and hi == 1.0 and lo < 0.75
    # all-failure: lower bound exactly 0.0; uncertainty shows in the upper bound
    lo, mean, hi = wilson_ci(0, 10)
    assert mean == 0.0 and lo == 0.0 and hi > 0.25


def test_percentile_no_invention():
    assert percentile([], 50) is None
    assert percentile([1.0], 50) == 1.0
    assert percentile([1.0, 2.0, 3.0, 4.0], 50) == 2.0
    assert percentile([1.0, 2.0, 3.0, 4.0], 95) == 4.0


# ---- suite ------------------------------------------------------------------

def test_load_demo_suite_and_fingerprint_stability():
    suite = load_suite("examples/suites/demo-suite.json")
    assert suite["suite_id"].startswith("suite_")
    fp1 = __import__("delegate.benchmark.suite", fromlist=["suite_fingerprint"]).suite_fingerprint(suite)
    fp2 = __import__("delegate.benchmark.suite", fromlist=["suite_fingerprint"]).suite_fingerprint(suite)
    assert fp1 == fp2 and fp1.startswith("fp_")
    held = suite.get("held_out_tasks", [])
    assert held == []  # demo suite declares an explicit (empty) holdout


def test_suite_validation_rejects_duplicates_and_missing():
    base = load_suite("examples/suites/demo-suite.json")
    dup = json.loads(json.dumps(base))
    dup["tasks"].append(json.loads(json.dumps(base["tasks"][0])))
    with pytest.raises(SuiteError):
        __import__("delegate.benchmark.suite", fromlist=["validate_suite"]).validate_suite(dup)
    missing = json.loads(json.dumps(base))
    del missing["tasks"][0]["checks"]
    with pytest.raises(SuiteError):
        __import__("delegate.benchmark.suite", fromlist=["validate_suite"]).validate_suite(missing)
    bad_id = json.loads(json.dumps(base))
    bad_id["suite_id"] = "not-a-suite-id"
    import tempfile, pathlib

    p = pathlib.Path(tempfile.mkdtemp()) / "s.json"
    p.write_text(json.dumps(bad_id), encoding="utf-8")
    with pytest.raises(SuiteError):
        load_suite(p)  # load_suite validates on load


# ---- harness ----------------------------------------------------------------

@pytest.fixture()
def diagnosed(state_root):
    from delegate.diagnostics import DiagnosticsEngine

    engine = DiagnosticsEngine(state_root)
    engine.run("mock", backend="mock", mode="unattended_mock")
    engine.run("echo", backend="mock", mode="unattended_mock")
    return state_root


def test_comparison_failure_aware_with_provenance(diagnosed, source_repo):
    """Both candidates run all tasks; the impossible task fails for BOTH and is
    preserved (never hidden) — plus full provenance fields."""
    suite = load_suite("examples/suites/demo-suite.json")
    harness = BenchmarkHarness(diagnosed)
    manifest = harness.run_comparison(
        suite, ["mock", "echo"], trials_per_task=1, source_repo=source_repo)
    # 2 candidates x 3 tasks x 1 trial
    assert len(manifest["results"]) == 6
    # provenance
    assert manifest["suite_fingerprint"].startswith("fp_")
    assert manifest["harness_version"] == "1.0.0"
    assert manifest["started_at"] <= manifest["finished_at"]
    # failure-aware: the impossible task fails for both candidates and is kept
    impossible = [r for r in manifest["results"]
                  if r["task_id"] == "t_11111111000000000000000000000003"]
    assert len(impossible) == 2
    assert all(r["state"] == "failed" for r in impossible)
    assert all(r["failure_code"] == "objective_checks_failed" for r in impossible)
    # success tasks pass for their designed candidate
    by_key = {(r["candidate"], r["task_id"]): r for r in manifest["results"]}
    assert by_key[("mock", "t_11111111000000000000000000000001")]["state"] == "passed"
    assert by_key[("echo", "t_11111111000000000000000000000002")]["state"] == "passed"
    # summary aggregates with CIs; failure counts visible
    summary = {s["candidate"]: s for s in manifest["summary"]}
    assert summary["mock"]["passed"] == 1 and summary["mock"]["failed"] == 2
    assert summary["echo"]["passed"] == 1 and summary["echo"]["failed"] == 2
    assert summary["mock"]["failures_by_code"].get("objective_checks_failed") == 2
    assert len(summary["mock"]["success_ci95"]) == 2
    # manifest persisted as evidence
    assert Path(manifest["evidence_path"]).exists()


def test_repeated_trials_record_sample_counts(diagnosed, source_repo):
    suite = load_suite("examples/suites/demo-suite.json")
    single_task_suite = json.loads(json.dumps(suite))
    single_task_suite["tasks"] = [suite["tasks"][0]]  # mock artifact task only
    harness = BenchmarkHarness(diagnosed)
    manifest = harness.run_comparison(
        single_task_suite, ["mock"], trials_per_task=3, source_repo=source_repo)
    assert len(manifest["results"]) == 3
    s = manifest["summary"][0]
    assert s["trials"] == 3 and s["passed"] == 3
    assert len(s["success_ci95"]) == 2
    lo, hi = s["success_ci95"]
    assert lo < s["success_rate"] <= hi and lo > 0.3  # 3/3: Wilson lower ~0.44, visibly uncertain


def test_pin_used_for_candidate_routing(diagnosed, source_repo):
    """Each trial pins its candidate (manual-selection baseline routing)."""
    suite = load_suite("examples/suites/demo-suite.json")
    harness = BenchmarkHarness(diagnosed)
    manifest = harness.run_comparison(
        suite, ["echo"], trials_per_task=1, source_repo=source_repo)
    mock_task = [r for r in manifest["results"]
                 if r["task_id"] == "t_11111111000000000000000000000001"]
    assert mock_task and mock_task[0]["state"] == "failed"  # echo cannot produce mock_output.txt
    echo_task = [r for r in manifest["results"]
                 if r["task_id"] == "t_11111111000000000000000000000002"]
    assert echo_task[0]["state"] == "passed"


def test_invalid_inputs_refused(diagnosed, source_repo):
    suite = load_suite("examples/suites/demo-suite.json")
    harness = BenchmarkHarness(diagnosed)
    with pytest.raises(ValueError):
        harness.run_comparison(suite, [], trials_per_task=1, source_repo=source_repo)
    with pytest.raises(ValueError):
        harness.run_comparison(suite, ["mock"], trials_per_task=0, source_repo=source_repo)
