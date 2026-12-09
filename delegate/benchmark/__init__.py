"""DeleGATE benchmark harness (Phase 6): suites, metrics, comparisons."""

from delegate.benchmark.harness import HARNESS_VERSION, BenchmarkHarness
from delegate.benchmark.metrics import aggregate, percentile, wilson_ci
from delegate.benchmark.suite import SuiteError, load_suite, suite_fingerprint, validate_suite

__all__ = [
    "BenchmarkHarness",
    "HARNESS_VERSION",
    "SuiteError",
    "aggregate",
    "load_suite",
    "percentile",
    "suite_fingerprint",
    "validate_suite",
    "wilson_ci",
]
