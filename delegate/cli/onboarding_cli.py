"""delegate onboard/drift — onboarding workflow CLI (Phase 7)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from delegate.onboarding import OnboardingError, OnboardingWorkflow


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delegate onboard")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="onboard an adapter: discover -> probes -> profile -> guidance proposal")
    run.add_argument("--adapter", required=True, choices=["mock", "echo", "opencode"])
    run.add_argument("--backend", choices=["mock", "userns", "none"], default="mock")
    run.add_argument("--mode", choices=["unattended_mock", "interactive", "unattended_real"],
                     default="unattended_mock")
    run.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    run.add_argument("--json", action="store_true", dest="as_json")
    act = sub.add_parser("activate", help="activate a reviewed proposal (explicit operator gate)")
    act.add_argument("proposal_id")
    act.add_argument("--reviewer", default="")
    act.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    drift = sub.add_parser("drift", help="check configuration drift for an adapter")
    drift.add_argument("--adapter", required=True, choices=["mock", "echo", "opencode"])
    drift.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    args = parser.parse_args(argv)
    state_root = Path(args.state_root)

    wf = OnboardingWorkflow(state_root)
    try:
        if args.cmd == "run":
            report = wf.onboard(args.adapter, backend=args.backend, mode=args.mode)
            if args.as_json:
                print(json.dumps({
                    "adapter": report.adapter, "fingerprint": report.fingerprint,
                    "verdict": report.diagnostics_verdict, "status": report.status,
                    "proposal_id": report.proposal_id, "proposal_path": report.proposal_path,
                    "drift_detected": report.drift_detected,
                    "invalidated_profiles": report.invalidated_profiles,
                    "notes": report.notes}, indent=2))
            else:
                print(f"onboarded {report.adapter}: verdict={report.diagnostics_verdict} "
                      f"fp={report.fingerprint[:20]}... status={report.status}")
                print(f"  proposal: {report.proposal_path}")
                if report.drift_detected:
                    print(f"  drift: {report.invalidated_profiles} profile(s) invalidated")
                for note in report.notes:
                    print(f"  note: {note}")
            return 0
        if args.cmd == "activate":
            print(json.dumps(wf.activate(args.proposal_id, operator_confirmed=True,
                                         reviewer=args.reviewer), indent=2))
            return 0
        # drift
        report = wf.onboard(args.adapter, drift_check=True)
        print(json.dumps({"adapter": report.adapter,
                          "drift_detected": report.drift_detected,
                          "invalidated_profiles": report.invalidated_profiles}, indent=2))
        return 0
    except OnboardingError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
