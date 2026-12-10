"""delegate isolation canaries — run canaries for a backend and print verdicts."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from delegate.isolation import MockIsolation, UserNsIsolation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delegate isolation")
    sub = parser.add_subparsers(dest="cmd", required=True)
    can = sub.add_parser("canaries", help="run canaries for a backend")
    can.add_argument("--backend", choices=["userns", "mock"], required=True)
    can.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    if args.backend == "mock":
        provider = MockIsolation()
    else:
        provider = UserNsIsolation(Path(tempfile.gettempdir()) / "delegate-userns")
    ctx = provider.build(iso_id="cli-canary", workspace=str(Path.cwd()))
    result = provider.verify(ctx)
    doc = {
        "backend": result.backend,
        "passed": result.passed,
        "fs_enforced": result.fs_enforced,
        "reasons": result.reasons,
        "canaries": [{"name": c.name, "passed": c.passed, "detail": c.detail}
                     for c in result.canaries],
    }
    if args.as_json:
        print(json.dumps(doc, indent=2))
    else:
        mark = "PASS" if result.passed else "FAIL"
        print(f"isolation backend {result.backend}: {mark} (fs_enforced={result.fs_enforced})")
        for c in doc["canaries"]:
            cm = "PASS" if c["passed"] else "FAIL"
            print(f"  [{cm}] {c['name']}: {c['detail']}")
        for reason in result.reasons:
            print(f"  reason: {reason}")
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
