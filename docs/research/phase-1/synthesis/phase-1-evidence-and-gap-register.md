# Phase 1 — Evidence and Gap Register

Date: 2026-12-09 · Access date for all web sources: 2026-12-09 · Labels: V-D=Verified documentary, V-S=Verified source-level, O=Observed (operationally reproduced), C=Corroborated, D=Declared, I=Inferred, U=Unknown, X=Contradicted.

## Key claims inventory (consolidated across tracks)

| # | Claim | Label | Source | Confidence |
|---|---|---|---|---|
| E-01 | Claude Code v2.1.x: headless `-p`, output formats text/json/stream-json, `--json-schema`, cost reporting, exit 143 on SIGTERM | V-D | docs.anthropic.com/claude-code (via Track A) | High |
| E-02 | Claude Code Linux sandbox = bubblewrap+AppArmor, empty-by-default network allowlist, shell-only coverage | V-D | official docs | High |
| E-03 | Codex CLI: `exec --json`, `--output-schema`, sandbox modes read-only/workspace-write/danger-full-access, `--ephemeral` | V-S | github.com/openai/codex source | High |
| E-04 | OpenCode 1.19.6 headless `run --format json` works without auth; JSONL events with tokens/cost; model identity in logs | O | live probe (evidence file) | High |
| E-05 | OpenCode repo moved sst→anomalyco/opencode; v2 packaging reset | V-D | GitHub | Medium (drift-prone) |
| E-06 | Antigravity = real Google agent platform (Desktop/IDE/CLI/SDK); `agy` binary name unproven | V-D + U | Google pages | Medium |
| E-07 | github/copilot-cli = standalone agentic CLI with bundled GitHub MCP | V-D | GitHub | High |
| E-08 | ACP stable v1; MCP schema rev 2026-07-28 | V-D | spec pages | High |
| E-09 | Pi (badlogic/pi-mono): headless/JSON/RPC, declares NO permission system | V-D | repo docs | High |
| E-10 | All 10 brief-listed niche projects exist canonically (incl. herdr/herdr-core, t3code, traycer) | C | Track B GitHub checks | High |
| E-11 | microsoft/autogen ARCHIVED; successor microsoft/agent-framework | V-D | GitHub | High |
| E-12 | claude-squad relicensed AGPL-3.0 (incompatible with Apache-2.0) | V-D | repo LICENSE | High |
| E-13 | vibe-kanban (by Bloop, not BloopAI/GPT-Pilot attribution in brief) sunsetting; GPT Pilot is Pythagora-io | X vs brief | GitHub READMEs | High |
| E-14 | Judge bias (position/verbosity/self-preference; order-flipping; null-model wins) is established | V-D | MT-Bench etc. papers | High |
| E-15 | SWE-bench harness = container replay + unit tests, no model judge; "Bash Only" standardized view | V-D | SWE-bench docs/papers | High |
| E-16 | SWE-bench Verified has insufficient-tests criticisms (ABC); Pro V2 repaired/retired 480/731 tasks | V-D | papers | Medium-High |
| E-17 | Contamination/memorization claims vs SWE-bench Verified are contested; replication status Unknown | V-claims + U | arXiv 2506.12286, 2512.10218 | Low-Medium |
| E-18 | Harness-vs-model attribution: no leaderboard record certifies harness effect; difference-of-differences audit defined | V-D | arXiv 2612.00693 | Medium |
| E-19 | Verifier decay / benchmark maintenance debt → profiles must be TTL'd versioned artifacts | V-D + I | arXiv 2611.08417 | Medium |
| E-20 | METR 50%-time-horizon ≈50 min (Claude 3.7 era), ~7-month doubling | V-D | METR | Medium |
| E-21 | RouteLLM mechanism verified (preference-trained router); agentic-domain transfer unproven; Not Diamond claims vendor-only | V-claim + D | RouteLLM repo/paper | Medium |
| E-22 | Licenses: SWE-bench MIT, Terminal-Bench Apache-2.0, LiveCodeBench MIT | V-D | repos | High |
| E-23 | Herdr capability details | D | herdr/herdr-core README (Track B) | Low |

## Gaps (Unknown / not verifiable in this campaign)

| Gap ID | Item | Why open | What would close it | Blocks |
|---|---|---|---|---|
| G-01 | Subscription automation/quota ToS for Claude Code / Codex | Vendor terms pages unreachable from this network | Operator with normal network reads official terms | Live unattended subscription-auth use (out of RC scope; B-002) |
| G-02 | `agy` CLI binary name for Antigravity | Indirect evidence only | Official CLI install docs | Antigravity adapter (designed, unverified) |
| G-03 | "SubQ decision-model playground" | Only homonym found (subq.ai vendor); no canonical DeleGATE-relevant project | URL/repo from project owner | Nothing (Track C treats as Unknown) |
| G-04 | Licenses: SWE-Lancer, RouteLLM numbers independent eval, Multi-SWE-bench | Rate limits/404s during research | Re-fetch when reachable | Nothing for RC (patterns adopted, not code) |
| G-05 | Live behavior of Claude Code / Codex CLIs on this host | Not installed; no credentials | Owner provides authorized CLIs | Phase 4 live diagnostics for those agents (mock+OpenCode covered) |
| G-06 | WSL2/macOS portability | No such hosts available | Test on target host | Platform matrix rows marked Unverified |
| G-07 | Legacy 33-report research corpus | Never existed in repo | Owner restores originals | Nothing (fresh corpus replaces it) |

## Shared-source audit

- Tracks A/B/C independently cite official vendor docs and canonical GitHub repos; where the same upstream URL is cited by multiple tracks, corroboration is **circular** and labeled accordingly (noted per-row above).
- Track C benchmark claims come from distinct primary papers/repos — independent of Tracks A/B.
- No claim in this campaign relies on search snippets alone; pages were opened (disclosed exceptions: vendor pages that 403'd → labeled Unknown, not filled with community anecdotes).

## Contradictions register

| ID | Contradiction | Resolution |
|---|---|---|
| X-01 | Brief attributes GPT Pilot to BloopAI; GPT Pilot is Pythagora-io (Bloop built vibe-kanban) | Brief corrected in Track B report |
| X-02 | Track A vs Track B on Herdr existence | Resolved: exists (Corroborated), details Declared-only |
| X-03 | SWE-bench Verified contamination claims vs replications | Recorded as contested; replication Unknown; treated as open risk, not settled fact |
