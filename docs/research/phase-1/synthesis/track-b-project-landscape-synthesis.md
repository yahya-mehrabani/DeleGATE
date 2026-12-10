# Track B Synthesis — Multi-Agent Coding Orchestration Landscape (DeleGATE T-102)

Access date 2026-12-09 · subagent-B · Evidence: Verified/Corroborated/Declared/Inferred/Unknown/Contradicted (details + URLs in `../track-b-project-landscape.md`).

## Executive summary

1. All ten obscure brief-list projects were verified to **exist** (claude-delegate-skill, cli-agent-skills, skills-directory/skill-codex, adversarial-peers, openai/codex-plugin-cc, cc-multi-cli-plugin, mco, herdr/herdr-core, T3 Code, Traycer) — the brief is unusually well-grounded. One attribution error found: "BloopAI/GPT Pilot" is **Contradicted** (GPT Pilot = Pythagora-io; Bloop built vibe-kanban).
2. The 2025–2026 field has converged on a recognizable architecture: a **host/orchestrator** (Claude Code, T3 Code, vibe-kanban UI, mco CLI) that **delegates bounded tasks to worker CLIs** (Claude Code `claude -p`, Codex `codex exec --json`, Antigravity `agy --print`, OpenCode) with **git-worktree/branch isolation**, **background job lifecycle** (status/result/cancel/rescue), **adversarial fresh-context review**, and **evidence-gated completion**.
3. Fragility is high: microsoft/autogen archived; vibe-kanban sunsetting; claude-flow renamed to ruflo; OpenHands org renamed; aider slowed; claude-squad relicensed to AGPL-3.0; gpt-pilot under a nonstandard license. Conclusion: **adopt patterns and thin protocol contracts, not heavyweight dependencies**.
4. License sweep vs Apache-2.0: most relevant projects are MIT/Apache-2.0 (compatible); exceptions — claude-squad (AGPL-3.0, incompatible), gpt-pilot (NOASSERTION), cli-agent-skills (no license), microsoft/autogen repo (CC-BY-4.0, archived).

## Input quality

Brief list quality: 10/10 obscure items exist (Verified), 5/5 majors exist (Verified), but the landscape moves fast — 6 of 24 checked projects show rename/archive/sunset/relicense churn within ~6 months of access date. Practically: any Phase-2 design must pin pinned-CLI versions and re-verify dependencies at build time. Two brief items were vague but resolvable ("mco" → mco-org/mco; "T3 Code" → pingdotgg/t3code).

## Pattern catalog

| # | Pattern | Who demonstrates it (evidence) | Caveat |
|---|---|---|---|
| P1 | **Task graph / DAG scheduling** | LangGraph checkpointed stateful graphs (MIT); agent-framework workflows; mco mentions shared task graph via "Hive" (Declared) | LangGraph supports cycles, not just DAGs; frameworks are heavyweight |
| P2 | **Worker lifecycle: spawn→status→result→cancel (+recover)** | openai/codex-plugin-cc (`/codex:status` `/codex:result` `/codex:cancel` `/codex:rescue` `/codex:transfer`) [Verified]; herdr session resume after restart [Verified] | "rescue"/handoff needs session-serialization support per CLI |
| P3 | **Git worktree/branch isolation & patch handoff** | vibe-kanban workspaces = branch + terminal + dev server [Verified]; claude-squad tmux+worktrees [Verified]; Claude-skill "Codex writes code in a sandbox" [Verified]; OpenHands container sandboxes [Corroborated] | Patch handoff is easiest via git commits/branches, not filesystem copies |
| P4 | **Same-agent parallel instances / multi-model fan-out** | mco `run --providers a,b,c` parallel + compare [Verified]; vibe-kanban 10+ agents; ruflo swarms [Declared] | Quota/rate-limit collisions (claude-delegate-skill demo shows Codex out-of-quota path) |
| P5 | **Adversarial / cross review + fresh-context adjudication** | claude-delegate-skill "goldfish reviewers" never see chat [Verified]; adversarial-peers codex/cc/agy peer roles [Verified]; `/codex:adversarial-review` [Verified]; mco "compare perspectives" [Verified] | Needs adjudication policy (who merges verdicts?) — none of these generalizes it fully |
| P6 | **Capability discovery** | mco `doctor --json` probes installed agents [Verified]; herdr combined agent list [Verified]; claude-code-router model routing [Verified] | No cross-project standard; each is bespoke |
| P7 | **State persistence & resume** | LangGraph checkpointers [Corroborated]; OpenHands event stream [Corroborated]; herdr background server + layout restore [Verified]; ruflo memory [Declared] | Process death vs session resume distinction (herdr is explicit) |
| P8 | **Protocol/adapter layer** | Explicit CLI contracts: `codex exec --json`, `claude -p`, `agy --print` stream-json with version pins [Verified]; plugin/skill marketplaces; MCP ecosystem [Corroborated] | Contracts change fast; version pinning mandatory |
| P9 | **Evaluation harness integration** | SWE-agent ↔ SWE-bench, bounded ACI [Corroborated]; aider benchmarked edit formats + leaderboard [Corroborated] | Harness cost; needs reproducible environments |
| P10 | **Evidence-gated completion** | claude-delegate-skill refuses "done" until required checks pass on current code [Verified]; vibe-kanban review-diff loop [Verified] | Strongest single differentiator observed; rarely generalized |

## Five-lens analysis

**Architecture-first.** Two viable topologies dominate: (a) host-embedded delegation — skills/plugins inside one agent host (claude-delegate-skill, skill-codex, adversarial-peers, cc-multi-cli-plugin, codex-plugin-cc) where the host LLM drives sub-CLIs as tools; and (b) external orchestrator — a process above the agents (mco CLI, vibe-kanban server, herdr runtime, claude-squad, T3 Code) that owns terminals/worktrees and treats agents as addressable workers. DeleGATE should target (b) for testability and isolation, while exposing (a)-style skill entry points so agent hosts can call it — both layers are composable via a thin job protocol (spawn/status/result/cancel/rescue) already de-facto standardized by codex-plugin-cc.

**Implementation-first.** Working implementations are small and boring by design: claude-delegate-skill is stdlib-only Python with timeouts, secret scanning, and 139 tests; mco is a Python 3.10+ CLI with JSON-first output; herdr splits client/server so agents survive disconnects. The reusable engineering moves: JSON-lines/stream-json CLI output parsing (verified on codex ≥0.145, agy 1.5.9/1.5.10), explicit provider config (mco never auto-infers teams), and per-workspace process trees. Avoid inheriting framework stacks (LangGraph/CrewAI/agent-framework) when a bounded scheduler + subprocess supervisor suffices.

**Security-first.** The threat surface is: untrusted task output → prompt injection into the orchestrator; workers with write access; secrets in process args/env; long-lived session servers. Positive patterns: read-only vs write execution modes (mco), secret scanning before done (claude-delegate-skill), sandboxed writes (Codex sandbox, OpenHands containers), fresh-context reviewers that don't inherit poisoned chat history. Negative/risks: t3code exposes dev machines to phone/network; claude-code-router sees all traffic; herdr's socket API needs an auth story; cli-agent-skills has no license (legal risk) and gpt-pilot's nonstandard license blocks reuse; AGPL claude-squad must not be linked into Apache-2.0 distributions.

**Evaluation-first.** Only the majors carry real harnesses: SWE-agent/SWE-bench (issue→patch, trajectory capture) and aider's benchmarked edit formats. Orchestration-layer projects evaluate qualitatively (demo transcripts) rather than with reproducible benchmarks — a gap DeleGATE can own: evidence-based worker selection requires a harness that runs the same bounded task across N worker CLIs (SWE-bench-style) and records cost/latency/diff quality per worker, feeding the selection layer.

**Critical/systems-first.** Failure modes the field has already hit: quota exhaustion mid-task (claude-delegate-skill handles Codex-out-of-quota as a first-class path), stuck agents needing a "genuinely blocked" signal (herdr's working/blocked/idle panes), session loss across disconnects/restarts (herdr resume; codex rescue/transfer), and project abandonment (vibe-kanban sunsetting, autogen archived). Systems conclusion: DeleGATE must treat workers as unreliable processes — supervision, retries, cancellation, and journal-persisted job state are core, not add-ons; and no single upstream can be load-bearing without a fallback.

## Adoption recommendations

| Pattern (P#) | Source projects | Recommendation | License note | Why |
|---|---|---|---|---|
| P8 CLI adapter contracts (`claude -p`, `codex exec --json`, `agy --print`) | adversarial-peers, codex-plugin-cc, openai/codex | **adapt-concept** | Apache-2.0 sources; clean-room our adapter | Contracts are public; we need our own version-pinning + failure taxonomy |
| P10 Evidence-gated completion | claude-delegate-skill | **adapt-concept** | MIT, compatible | Strongest trust primitive; reimplement for our check-graph |
| P5 Fresh-context adversarial review + adjudication | claude-delegate-skill, adversarial-peers, codex-plugin-cc | **adapt-concept** | MIT/Apache-2.0, compatible | Core to DeleGATE's evaluation story; adjudication policy is ours to design |
| P2 Worker lifecycle (status/result/cancel/rescue) | codex-plugin-cc, herdr | **independently-reimplement** | Apache-2.0 (reference only) | Must own the state machine; journal-persisted, host-agnostic |
| P3 Worktree isolation + patch handoff | vibe-kanban, claude-squad | **independently-reimplement** (git worktree is primitive git) | vibe-kanban Apache-2.0 OK; claude-squad AGPL — no code reuse | Small, standard, dependency-free; vibe-kanban is sunsetting |
| P6 Capability discovery (`doctor --json`) | mco | **adapt-concept** | MIT, compatible | Probes installed CLIs/versions/quota; feeds selection |
| P1 Task graph + checkpointing | LangGraph, agent-framework | **independently-reimplement** bounded DAG; **prototype** LangGraph only if Python stack chosen | MIT, compatible | Avoid framework lock-in; keep graph semantics simple & auditable |
| P7 State persistence / resume | herdr, OpenHands, LangGraph | **prototype** herdr-core as dev harness; **adapt-concept** event journal | Apache-2.0 / MIT, compatible | herdr is excellent but product-scale; our core needs its own journal |
| P4 Multi-model fan-out & compare | mco, vibe-kanban | **adapt-concept** | MIT / Apache-2.0, compatible | Straightforward once adapters + lifecycle exist |
| P9 Evaluation harness | SWE-agent, aider | **adapt-concept** (SWE-bench anchor; aider edit-format benchmarking style) | MIT / Apache-2.0, compatible | Grounds evidence-based selection |
| Role/crew conversation frameworks | CrewAI, AutoGen, ruflo | **reject** as dependency; adapt role vocabulary at most | CrewAI MIT; autogen archived + CC-BY-4.0 repo; ruflo churn | Wrong abstraction level for bounded coding tasks |
| tmux/worktree TUI manager | claude-squad | **reject** (dependency); **adapt-concept** UX only | AGPL-3.0 — incompatible with Apache-2.0 distribution | Clean-room only |
| Model routing proxy | claude-code-router | **defer** | MIT, compatible | Out of scope until model-routing is a requirement |
| Host-embedded skill packaging | skill-codex, cc-multi-cli-plugin, cli-agent-skills | **prototype** (ship DeleGATE as a skill/plugin later) | skill-codex MIT; cc-multi-cli-plugin Apache-2.0; cli-agent-skills **no license — no reuse** | Distribution path to agent hosts |

## Implications for DeleGATE

1. **Own a thin job protocol, not a framework**: spawn/status/result/cancel/rescue + structured JSON events; adapters per CLI with explicit version pins (validated: codex `--json`, `claude -p`, `agy --print`).
2. **Isolation = git worktrees + workspace profile** (branch, terminal, env, dev server), with read-only vs write execution modes and secret scanning before any "done".
3. **Two review primitives**: fresh-context reviewer (no chat inheritance) and steerable adversarial review; adjudication merges verdicts with recorded evidence — this is DeleGATE's differentiator; no project generalizes it today.
4. **Evidence-based selection needs its own harness** (SWE-bench-anchored, per-worker cost/latency/quality telemetry) — the orchestration layer has none today.
5. **Assume upstream churn**: pin dates/versions, keep dependencies swappable (MIT/Apache-only), design fallbacks for quota exhaustion and CLI contract drift.

## Validation backlog (Phase-2 actions)

1. Clone & read claude-delegate-skill engine source (gate logic, secret scan, timeout implementation) — 0★ project, code quality unknown.
2. Read herdr-core socket API docs; prototype spawn/prompt/wait-blocked loop; check auth model.
3. Confirm codex-plugin-cc status (last push 2026-07-08): frozen, absorbed into openai/codex, or renamed?
4. Exercise `mco doctor --json` + `mco run --execution-mode write` in sandbox; capture output schemas.
5. Verify Conductor (conductor.build) and Terragon — closed-source status unconfirmed this pass.
6. Check vibe-kanban shutdown announcement scope (repo archived? fork plan?) before any pattern port.
7. License audit: confirm gpt-pilot NOASSERTION text; confirm autogen code packages (vs repo) license history.
8. Design adjudication policy experiments: same task → 2 workers + 2 fresh-context reviewers → measure disagreement rate.

## Open questions

- Does Codex CLI's `exec --json` event schema version-stably cover cancel/resume, or only claude-side plugins? (Unknown)
- Is there an emerging standard for cross-CLI session handoff ("rescue"/"transfer"), or is each bespoke? (Unknown; ACP/MCP coverage insufficient)
- Can fresh-context reviewers receive sanitized diffs without leaking orchestrator context — what's the minimal evidence envelope? (Inferred, needs design)
- What quota/auth model survives unattended parallel runs of subscription-based CLIs? (Declared limits observed; Unknown details)
- Will herdr-style runtimes standardize agent-to-agent prompting, and should DeleGATE target it as a substrate? (Open)
