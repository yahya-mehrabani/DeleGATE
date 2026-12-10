# Checkpoint — 2026-12-09 (Phase 3 complete, Gate 3 PASS)

## Campaign state

- Branch: `execution/rc-campaign` @ Phase 3 tests push (6838540) + docs push.
- Gates: Gate 0 PASS · Gate 1 CONDITIONAL PASS · Gate 2 PASS · Gate 3 **PASS**.
- Completed: Phases 0–3. Phase 3 delivered the full execution baseline (33 package files, ~2,900 lines) with **75/75 pytest passing** and **live userns canaries passing (fs_enforced=true)**.

## Key evidence paths

- `docs/execution/evidence/phase3-pytest.txt` — pytest 75/75.
- `docs/execution/evidence/phase3-isolation-canaries.json` — userns backend: passed=true, fs_enforced=true, all 5 canaries PASS.
- `docs/execution/evidence/phase3-doctor.txt` — doctor output (7 PASS).
- `docs/implementation/phase-3-execution-baseline.md` — full report incl. host-specific isolation findings.

## Critical findings (carry into Phase 4+)

1. **B-001 resolved for userns backend**: rootless `unshare -Ur --mount --net --pid --fork` works on this host; chroot+tmpfs+bind jail passes fs/net/proc/env canaries. `unattended_real` is policy-permitted when canaries are fresh — real-agent dispatch still gated by D-104 (owner authorization for OpenCode in enabled_adapters).
2. Host blocks `pivot_root` and procfs-inside-userns (Kata sandbox). Jail uses chroot containment; `/proc` absent inside jail — tools relying on /proc introspection may degrade; OpenCode smoke under jail = Phase 4 item.
3. Environment quirk to remember: tool-output display redacts secret-like literals (AKIA/PEM patterns) — local files are intact; verify file content via python reads, not display. Fixture strings in tests built via concatenation to stay filter-safe.
4. Sandbox cwd resets between bash calls — always `cd /home/z/my-project/work/DeleGATE &&` first.

## Next actions (Phase 4 → diagnostics)

1. Implement `delegate/diagnostics/`: probe bundle engine (static: version/flags/preflight; smoke: deterministic micro-tasks; conformance: output-schema assertions), profile writer (schema `capability-profile`), evidence recorder.
2. Run real diagnostics: mock + echo adapters (full profile), opencode (static + interactive-mode smoke only — live dispatch still gated by D-104; record `verdict: pass_with_limitations` if appropriate).
3. Wire `delegate doctor` to include registry staleness + profiles summary.
4. Tests for the engine + stored evidence (`evidence/phase4-*`).
5. Update ledger T-4xx → PASSED, write checkpoint, push.

## Then (Phase 5 → MVP)

Orchestrator: task intake (schema-validated), bounded stage DAG, eligibility from registry, manual pins + rules selector, concurrent dispatch (bounded), artifacts, objective checks, accept/reject states; CLI `delegate run`.

## Blockers / gates unchanged

- B-002: no Claude Code/Codex credentials (manifest-only adapters).
- B-003: no merge/release; PR at campaign end.
- OpenCode live dispatch: gated by D-104 owner authorization (enabled_adapters), NOT by isolation anymore.

## Recovery instructions

Re-read: `master-roadmap.md`, this checkpoint, `phase-3-execution-baseline.md` §4/§6. Verify remote HEAD ≥ Phase 3 docs push. Sync: `git fetch && git reset --hard origin/execution/rc-campaign`. Then continue at Next actions item 1.
