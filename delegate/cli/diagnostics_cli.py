"""delegate diagnostics — run/show capability probe bundles (Phase 4)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from delegate.diagnostics import DiagnosticsEngine
from delegate.registry import Registry


def _fmt_report(report) -> str:
    lines = [f"adapter {report.adapter}: verdict={report.verdict} "
             f"fingerprint={report.fingerprint[:20]}... "
             f"unattended_ok={report.unattended_ok}"]
    for p in report.probes:
        mark = "PASS" if p.passed else "FAIL"
        dur = f" ({p.duration_s:.2f}s)" if p.duration_s else ""
        lines.append(f"  [{mark}] {p.category}/{p.name}{dur}: {p.detail[:160]}")
    for reason in report.clearance_reasons:
        lines.append(f"  clearance: {reason}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delegate diagnostics")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="run probe bundle for an adapter")
    run.add_argument("--adapter", required=True, choices=["mock", "echo", "opencode"])
    run.add_argument("--backend", choices=["mock", "userns", "none"], default="mock")
    run.add_argument("--mode", choices=["unattended_mock", "interactive", "unattended_real"],
                     default="unattended_mock")
    run.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    run.add_argument("--json", action="store_true", dest="as_json")
    show = sub.add_parser("show", help="show latest profile for an adapter")
    show.add_argument("--adapter", required=True)
    show.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    stale = sub.add_parser("stale", help="list stale profiles")
    stale.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    args = parser.parse_args(argv)
    state_root = Path(args.state_root)

    if args.cmd == "run":
        engine = DiagnosticsEngine(state_root)
        backend = args.backend if args.backend != "none" else "none"
        report = engine.run(args.adapter, backend=backend, mode=args.mode)
        if args.as_json:
            print(json.dumps(report.profile, indent=2))
        else:
            print(_fmt_report(report))
        return 0 if report.passed else 1

    reg = Registry(state_root / "registry")
    if args.cmd == "show":
        profiles = reg.profiles_for(args.adapter)
        if not profiles:
            print(f"no profiles for adapter {args.adapter}")
            return 1
        latest = max(profiles, key=lambda d: d["captured_at"])
        current = reg.is_current(latest)
        print(json.dumps({**latest, "current": current}, indent=2))
        return 0
    # stale
    stale_list = []
    for path in sorted((reg.root / "profiles").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        if not reg.is_current(doc):
            stale_list.append({"profile_id": doc["profile_id"], "adapter": doc["adapter"],
                               "captured_at": doc["captured_at"]})
    print(json.dumps(stale_list, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
