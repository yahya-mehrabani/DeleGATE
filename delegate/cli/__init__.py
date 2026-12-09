"""delegate CLI entrypoints (run, benchmark, doctor, contracts, isolation, diagnostics, onboard)."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in {"-h", "--help"}:
        print("delegate — capability-driven orchestrator (RC)\n\n"
              "subcommands: run | benchmark | doctor | contracts | isolation | "
              "diagnostics | onboard")
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "run":
        from .run_cli import main as run_main

        return run_main(rest)
    if cmd == "benchmark":
        from .benchmark_cli import main as bench_main

        return bench_main(rest)
    if cmd == "doctor":
        from .doctor import main as doctor_main

        return doctor_main(rest)
    if cmd == "contracts":
        from delegate.contracts import main as contracts_main

        return contracts_main(rest)
    if cmd == "isolation":
        from .isolation_cli import main as iso_main

        return iso_main(rest)
    if cmd == "diagnostics":
        from .diagnostics_cli import main as diag_main

        return diag_main(rest)
    if cmd == "onboard":
        from .onboarding_cli import main as onboard_main

        return onboard_main(rest)
    print(f"unknown subcommand: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
