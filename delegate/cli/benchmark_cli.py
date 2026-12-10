"""delegate benchmark — suite comparisons with uncertainty + provenance (Phase 6)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from delegate.benchmark import BenchmarkHarness, load_suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delegate benchmark")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="run a suite comparison")
    run.add_argument("--suite", required=True)
    run.add_argument("--candidates", required=True, help="comma-separated adapter names (pinned per trial)")
    run.add_argument("--trials", type=int, default=1)
    run.add_argument("--repo", required=True, help="fixture git repo for worktrees")
    run.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    run.add_argument("--include-held-out", action="store_true")
    run.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    state_root = Path(args.state_root)

    suite = load_suite(args.suite)
    candidates = [c.strip() for c in args.candidates.split(",") if c.strip()]
    harness = BenchmarkHarness(state_root)
    manifest = harness.run_comparison(
        suite, candidates, trials_per_task=args.trials,
        source_repo=Path(args.repo), include_held_out=args.include_held_out)
    if args.as_json:
        print(json.dumps(manifest, indent=2))
    else:
        print(f"suite {manifest['suite_id']} v{manifest['suite_version']} "
              f"fp={manifest['suite_fingerprint'][:20]}... harness={manifest['harness_version']}")
        print(f"candidates={manifest['candidates']} trials/task={manifest['trials_per_task']}")
        for s in manifest["summary"]:
            lo, hi = s["success_ci95"]
            print(f"  {s['candidate']}: {s['passed']}/{s['trials']} passed "
                  f"(rate={s['success_rate']:.2f}, ci95=[{lo:.2f},{hi:.2f}]) "
                  f"p50={s['duration_p50_s']}s failures={s['failures_by_code']}")
        print(f"manifest: {manifest['evidence_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
