"""Benchmark metrics: Wilson CIs, percentiles, aggregation (Gate 6 uncertainty)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float, float]:
    """Wilson score interval (95% by default) for a binomial proportion.

    Returns (lower, mean, upper). Defined (0,0,0) for empty samples — never
    invents confidence without data (Gate 6 uncertainty rule).
    NOTE: for x=n the upper bound is exactly 1.0 and for x=0 the lower bound is
    exactly 0.0 (mathematical property) — uncertainty lives in the opposite bound.
    """
    if total <= 0:
        return (0.0, 0.0, 0.0)
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (round(max(0.0, center - half), 6), round(p, 6), round(min(1.0, center + half), 6))


def percentile(values: list[float], q: float) -> float | None:
    """Nearest-rank percentile; None for empty input (no invented numbers)."""
    if not values:
        return None
    data = sorted(values)
    if len(data) == 1:
        return round(data[0], 4)
    rank = max(1, min(len(data), math.ceil(q / 100 * len(data))))
    return round(data[rank - 1], 4)


@dataclass
class CandidateSummary:
    candidate: str
    trials: int = 0
    passed: int = 0
    failed: int = 0
    timeouts: int = 0
    failures_by_code: dict = field(default_factory=dict)
    durations: list[float] = field(default_factory=list)
    cost_total: float = 0.0

    @property
    def success_ci(self) -> tuple[float, float, float]:
        return wilson_ci(self.passed, self.trials)

    def to_dict(self) -> dict:
        lo, mean, hi = self.success_ci
        return {
            "candidate": self.candidate,
            "trials": self.trials,
            "passed": self.passed,
            "failed": self.failed,
            "timeouts": self.timeouts,
            "failures_by_code": self.failures_by_code,
            "success_rate": mean,
            "success_ci95": [lo, hi],
            "duration_p50_s": percentile(self.durations, 50),
            "duration_p95_s": percentile(self.durations, 95),
            "cost_total_usd": round(self.cost_total, 6) if self.cost_total else 0.0,
        }


def aggregate(results: list[dict]) -> list[dict]:
    """Aggregate trial records per candidate; preserves failures (never drops)."""
    by_candidate: dict[str, CandidateSummary] = {}
    for r in results:
        cand = by_candidate.setdefault(r["candidate"], CandidateSummary(candidate=r["candidate"]))
        cand.trials += 1
        cand.durations.append(r.get("duration_s") or 0.0)
        if r["state"] == "passed":
            cand.passed += 1
        else:
            cand.failed += 1
            if r.get("failure_code") == "timeout":
                cand.timeouts += 1
            code = r.get("failure_code") or "unknown"
            cand.failures_by_code[code] = cand.failures_by_code.get(code, 0) + 1
        metrics = r.get("metrics") or {}
        cand.cost_total += float(metrics.get("cost_usd") or 0.0)
    return [by_candidate[k].to_dict() for k in sorted(by_candidate)]
