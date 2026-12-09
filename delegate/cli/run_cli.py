"""delegate run/tasks — delegation MVP entrypoints (Phase 5)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from delegate.orchestration import IntakeError, Orchestrator, load_task
from delegate.registry import Registry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delegate run")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("task", help="run a task document through the MVP pipeline")
    run.add_argument("--task", required=True, help="path to task JSON")
    run.add_argument("--repo", required=True, help="path to source git repository")
    run.add_argument("--base-ref", default="main")
    run.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    run.add_argument("--max-concurrency", type=int, default=2)
    show = sub.add_parser("show", help="show journal for a task")
    show.add_argument("task_id")
    show.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    accept = sub.add_parser("accept", help="accept a task in review state (human gate)")
    accept.add_argument("task_id")
    accept.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    reject = sub.add_parser("reject", help="reject a task in review state (human gate)")
    reject.add_argument("task_id")
    reject.add_argument("--reason", default="")
    reject.add_argument("--state-root", default=str(Path.home() / ".delegate"))
    args = parser.parse_args(argv)
    state_root = Path(args.state_root)

    if args.cmd == "task":
        try:
            task = load_task(args.task)
        except IntakeError as exc:
            print(f"intake rejected: {exc}", file=sys.stderr)
            return 2
        orch = Orchestrator(state_root, max_concurrency=args.max_concurrency)
        result = orch.run_task(task, Path(args.repo), base_ref=args.base_ref)
        print(json.dumps(result, indent=2))
        return 0 if result["state"] == "review" else 1

    journal_dir = state_root / "events" / args.task_id / "events.ndjson"
    if args.cmd == "show":
        if not journal_dir.exists():
            print(f"no journal for task {args.task_id}")
            return 1
        for line in journal_dir.read_text(encoding="utf-8").splitlines():
            if line.strip():
                doc = json.loads(line)
                print(f"{doc['ts']} {doc['type']}: {json.dumps(doc.get('payload', {}))[:200]}")
        return 0

    from delegate.orchestration.runner import OrchestrationError

    orch = Orchestrator(state_root)
    try:
        if args.cmd == "accept":
            print(json.dumps(orch.accept(args.task_id), indent=2))
            return 0
        print(json.dumps(orch.reject(args.task_id, args.reason), indent=2))
        return 0
    except OrchestrationError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
