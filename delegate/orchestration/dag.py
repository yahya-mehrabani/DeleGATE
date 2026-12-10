"""Stage DAG validation: acyclicity, bounds, deterministic topological order.

Bounds per architecture: depth <= 4 (longest dependency chain), fan-out <= 8
(maximum stages runnable in parallel at any point).
"""

from __future__ import annotations

MAX_DEPTH = 4
MAX_FANOUT = 8


class DagError(Exception):
    pass


def _depth_map(stages) -> dict[str, int]:
    ids = {s.stage_id for s in stages}
    by_id = {s.stage_id: s for s in stages}
    memo: dict[str, int] = {}

    def depth(sid: str, stack: tuple[str, ...]) -> int:
        if sid in memo:
            return memo[sid]
        if sid in stack:
            raise DagError(f"dependency cycle detected: {' -> '.join(stack + (sid,))}")
        stage = by_id[sid]
        d = 0
        for dep in stage.depends_on:
            if dep not in ids:
                raise DagError(f"stage {sid} depends on unknown stage {dep}")
            d = max(d, depth(dep, stack + (sid,)) + 1)
        memo[sid] = d
        return d

    return {s.stage_id: depth(s.stage_id, ()) for s in stages}


def validate_and_order(stages) -> list[str]:
    """Return stage ids in topological order; raise DagError on violation."""
    if not stages:
        raise DagError("task has no stages")
    ids = {s.stage_id for s in stages}
    if len(ids) != len(stages):
        raise DagError("duplicate stage ids")

    depths = _depth_map(stages)
    if max(depths.values()) > MAX_DEPTH:
        raise DagError(f"dependency depth {max(depths.values())} exceeds bound {MAX_DEPTH}")

    # fan-out: max number of stages whose dependencies are simultaneously satisfied
    remaining = {s.stage_id: set(s.depends_on) for s in stages}
    width = 0
    order: list[str] = []
    while remaining:
        ready = [sid for sid, deps in remaining.items() if not deps]
        if not ready:
            raise DagError("dependency cycle detected (no runnable stage)")
        width = max(width, len(ready))
        for sid in ready:
            order.append(sid)
            del remaining[sid]
        for deps in remaining.values():
            deps.difference_update(ready)
    if width > MAX_FANOUT:
        raise DagError(f"parallel width {width} exceeds bound {MAX_FANOUT}")

    # deterministic order: topological wave, then by declared index then id
    return order
