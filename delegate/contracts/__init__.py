"""Contract loading + CLI: `python -m delegate.contracts validate FILE --schema NAME`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .validate import ValidationError, validate_doc

SCHEMA_NAMES = ("task", "worker-result", "event", "capability-profile", "evidence-record", "policy-verdict")

_CONTRACTS_DIR_CANDIDATES = (
    Path(__file__).resolve().parents[2] / "docs" / "contracts",  # repo checkout
    Path(__file__).resolve().parents[1] / "contracts",           # packaged copy
)


def contracts_dir() -> Path:
    for cand in _CONTRACTS_DIR_CANDIDATES:
        if (cand / "task.schema.json").exists():
            return cand
    raise FileNotFoundError("docs/contracts directory not found")


def load_schema(name: str) -> dict:
    if name not in SCHEMA_NAMES:
        raise ValueError(f"unknown schema {name!r}; known: {SCHEMA_NAMES}")
    path = contracts_dir() / f"{name}.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delegate.contracts")
    sub = parser.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="validate a JSON document against a contract")
    v.add_argument("file")
    v.add_argument("--schema", required=True, choices=SCHEMA_NAMES)
    args = parser.parse_args(argv)
    try:
        doc = json.loads(Path(args.file).read_text(encoding="utf-8"))
        validate_doc(doc, args.schema)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON: {exc}", file=sys.stderr)
        return 2
    except ValidationError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    print(f"OK: {args.file} satisfies {args.schema}.schema.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
