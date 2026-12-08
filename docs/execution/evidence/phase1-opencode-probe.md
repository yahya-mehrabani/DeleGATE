# Evidence: OpenCode Operational Probe (Phase 1, T-104)

- Date: 2026-12-08/09 (UTC) · Environment: Linux 5.10.134 container sandbox, user `z` (non-root)
- Claim labels: all items below are **Observed** (operationally reproduced in this environment) unless noted.

## What was done

1. `npm install -g opencode-ai` → OpenCode **1.19.6** installed (`~/.npm-global/bin/opencode`). npm blocked postinstall scripts by default; binary functional regardless.
2. `opencode run --help` inspected → declares: headless `run` subcommand; `--format json` (raw JSON events); `--model provider/model`; `--variant` (provider-specific reasoning effort, e.g. high/max/minimal); `--agent`; `-s/--session` continue + `--fork`; `--attach` to a running server; `--pure` (no external plugins); `--auto` (auto-approve permissions — **flag recorded as policy-blacklisted for unattended use**).
3. Live headless smoke (prompt "Reply with exactly: OK", `--format json`) in disposable dir `/tmp/probe`:

## Observed results

- **No auth required**; free provider resolved: `llm.provider=opencode`, `llm.model=big-pickle` (INFO logs).
- Structured JSONL events emitted: `step_start`, `text` (text: "OK"), `step_finish` with `reason: stop`, token accounting (`input: 386`, `output: 12`, `reasoning: 14`, `cache.read: 6144`), `cost: 0`.
- Session IDs observable (`sessionID: ses_...`); model identity observable in logs (`providerID=opencode modelID=big-pickle`, `agent=build mode=primary`).
- Duration: prompt-to-finish ~3 s for trivial task.

## Adapter-relevant lessons

1. **Child processes hold stdout/stderr open**: foreground invocation kept the tool session hanging even after `timeout` because spawned helpers/server keep fds open. DeleGATE runtime supervisor must run workers detached (own process group, redirected files or poll-able streams) and perform process-group termination + orphan reaping.
2. `--format json` gives parseable per-part events; schema stability across versions must be probed (Phase 4 diagnostic) before reliance.
3. `--auto` (auto-approve) exists and must be denied by deterministic policy for unattended dispatch.
4. Costs/tokens are observable per run → usable for budget accounting (freshness: this is v1.19.6 behavior; v2 repackaging reported in Track A research may change packaging, not necessarily CLI contract).

## Raw artifacts

- `/tmp/probe/run.json` (923 B), `/tmp/probe/run.err` (3,753 B) — ephemeral; key values transcribed above.
