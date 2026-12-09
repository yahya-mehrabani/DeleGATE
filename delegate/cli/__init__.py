"""delegate CLI entrypoints (Phase 3 subset: doctor, contracts validate, canaries)."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in {"-h", "--help"}:
        print("delegate — capability-driven orchestrator (RC)\n\n"
              "subcommands: doctor | contracts | isolation")
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "doctor":
        from .doctor import main as doctor_main

        return doctor_main(rest)
    if cmd == "contracts":
        from delegate.contracts import main as contracts_main

        return contracts_main(rest)
    if cmd == "isolation":
        from .isolation_cli import main as iso_main

        return iso_main(rest)
    print(f"unknown subcommand: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
