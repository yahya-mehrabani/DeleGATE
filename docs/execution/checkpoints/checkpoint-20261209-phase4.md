# Checkpoint — 2026-12-09 (Phase 4 complete, Gate 4 PASS)

## Campaign state

- Branch: `execution/rc-campaign`; remote HEAD = Phase 4 tests push (55ef683) + docs push.
- Gates: 0 PASS · 1 CONDITIONAL PASS · 2 PASS · 3 PASS · 4 **PASS**.
- Completed: Phases 0–4. Suite: **83 passed / 0 failed**. Live diagnostics profiles: mock pass (unattended_ok=true), echo pass (true), opencode pass (**unattended_ok=false** — honest network limitation).

## Key evidence paths

- `docs/execution/evidence/phase4-pytest.txt` (83/0)
- `docs/execution/evidence/phase4-diagnostics-{mock,echo,opencode}.json`
- `docs/implementation/phase-4-diagnostics-and-profiles.md` (findings §4, operator semantics §5)

## Critical carry-forward facts

1. **Unattended OpenCode dispatch stays BLOCKED**: live provider needs egress; verified jail blocks network by design. Closure path = operator-approved network policy (allowlist/proxy) in the jail (future work, ADR-003).
2. Engine verdict rule: skipped probes (policy-denied / static-failed dependency) → `pass_with_limitations`; only real probe failures → `fail`. Bug found by evidence mid-phase, fixed.
3. Sandbox recycles: opencode binary must be reinstalled (`npm i -g opencode-ai`; PATH=`~/.npm-global/bin`); cwd resets every bash call — always `cd /home/z/my-project/work/DeleGATE &&` first; tool-display redacts secret-like literals (files are intact).
4. Fixture strings built by concatenation; check file truth via python reads.

## Next actions (Phase 5 → delegation MVP)

1. `delegate/orchestration/`: task intake (validate against `task.schema.json`), stage DAG builder (bounds: depth ≤4, fan-out ≤8), eligibility (registry clearance + manifest), selector (manual pins first, then transparent rules; explainable ranking; no model selector), runner (bounded concurrency 2, per-stage attempts, timeout/cancel), objective checks (deterministic commands from task JSON), accept/reject state machine + journal events.
2. CLI `delegate run --task file.json` + `delegate tasks show`.
3. Tests: intake validation, DAG cycle rejection, pins override ranking, policy denial surfaces, concurrent mock workers (2 same-adapter), artifact collection, accept/reject transitions, I-4 (liar never auto-accepted).
4. Evidence: `evidence/phase5-*`; demo task JSON fixture under `examples/`.

## Blockers / gates unchanged

- B-002: Claude Code/Codex manifest-only.
- B-003: no merge/release; PR at campaign end.
- OpenCode unattended: blocked pending network policy (see §Critical 1).

## Recovery instructions

Re-read: this checkpoint, `phase-4-diagnostics-and-profiles.md` §4/§5, `task-ledger.md`. Verify remote HEAD ≥ Phase 4 docs push. Sync: `git fetch && git reset --hard origin/execution/rc-campaign && git clean -fd`. Continue at Next actions item 1.
