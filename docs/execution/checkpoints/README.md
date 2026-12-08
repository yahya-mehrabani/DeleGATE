# Execution Checkpoints

Checkpoints preserve campaign state across context compaction and session recovery. Protocol: see `docs/execution/master-roadmap.md` §7.

- Naming: `checkpoint-YYYYMMDD-HHMM.md`
- Minimum content: current phase + task IDs; completed work + evidence paths; in-progress work + exact next actions; files changed; tests run + results; decisions/assumptions in play; active subagents; blockers; continuation instructions.

First checkpoint is written at the end of Phase 1 (before research subagents are dispatched and again after their results are integrated), and whenever context pressure approaches the 60–70% target.
