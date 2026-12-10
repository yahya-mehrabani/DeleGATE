"""`delegate doctor` — environment + component health (reliability §2)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


def doctor_json(state_root: Path) -> dict:
    report: dict = {"python": sys.version.split()[0], "checks": []}

    def check(name: str, passed: bool, detail: str = ""):
        report["checks"].append({"name": name, "passed": passed, "detail": detail})

    git = shutil.which("git")
    check("git_present", git is not None, git or "")
    proc = subprocess.run(["git", "--version"], capture_output=True, text=True) if git else None
    check("git_functional", proc is not None and proc.returncode == 0,
          (proc.stdout.strip() if proc else ""))

    from delegate.adapters import names as adapter_names
    from delegate.adapters.base import get as get_adapter

    for name in adapter_names():
        adapter = get_adapter(name)
        report.setdefault("adapters", []).append(adapter.preflight())

    from delegate.isolation import MockIsolation, UserNsIsolation

    mock = MockIsolation()
    ok, reason = mock.available()
    check("isolation_mock_available", ok, reason)
    userns = UserNsIsolation(state_root / "tmp")
    ok, reason = userns.available()
    check("isolation_userns_available", ok, reason)

    reg_root = state_root / "registry"
    if reg_root.exists():
        from delegate.registry import Registry

        reg = Registry(reg_root)
        stale = []
        for prof_dir in (reg.root / "profiles").glob("*.json"):
            import json as _json

            doc = _json.loads(prof_dir.read_text(encoding="utf-8"))
            if not reg.is_current(doc):
                stale.append(doc["profile_id"])
        check("registry_readable", True, f"stale_profiles={len(stale)}")
    else:
        check("registry_readable", True, "registry empty (no diagnostics run yet)")
    return report


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="delegate doctor")
    parser.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    report = doctor_json(Path(args.state_root))
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"DeleGATE doctor — python {report['python']}")
        for entry in report["checks"]:
            mark = "PASS" if entry["passed"] else "FAIL"
            print(f"  [{mark}] {entry['name']}: {entry['detail']}")
        for adapter in report.get("adapters", []):
            print(f"  adapter {adapter['adapter']}: available={adapter.get('available')}")
            for entry in adapter.get("checks", []):
                mark = "PASS" if entry.get("passed") else "FAIL"
                print(f"    [{mark}] {entry['name']}: {entry.get('detail', '')}")
        failing = [c for c in report["checks"] if not c["passed"]]
        return 1 if failing else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
