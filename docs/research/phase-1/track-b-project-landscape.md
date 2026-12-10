# Track B — Project Landscape (DeleGATE T-102, subagent-B)

Access date: 2026-12-09. Method: GitHub REST API repo metadata (existence, license file detection, `pushed_at`, archived/fork flags) + raw README fetches; ~33 HTTP requests. Stars quoted only as maintenance signal, not quality. No fabrication; unverifiable = Unknown.

**Evidence labels**: Verified (documentary/source read today) · Corroborated (API metadata + prior knowledge, not re-read) · Declared (project self-description) · Inferred · Unknown · Contradicted.

## 1. Verification inventory

| Project | Canonical URL | Exists? | License | Last activity | One-line verdict | Evidence |
|---|---|---|---|---|---|---|
| claude-delegate-skill | github.com/taherfarg/claude-delegate-skill | YES | MIT | pushed 2026-11-27 | Real delegation skill: Claude leads, Codex CLI + Antigravity CLI (`agy`) work/review, engine gates "done" on passing checks | Verified |
| cli-agent-skills | github.com/billythekidz/cli-agent-skills | YES | **none detected** | pushed 2026-07-31 | Portable CLI delegation skills (Claude Code/Codex/Antigravity); no LICENSE file → unusable as dependency | Verified (existence); licensing Unknown |
| skill-codex | github.com/skills-directory/skill-codex | YES | MIT | pushed 2026-10-21 | "A claude code skill to delegate prompts to codex"; small (1.5k★), real | Verified |
| adversarial-peers | github.com/wywwzjj/adversarial-peers | YES | Apache-2.0 | pushed 2026-11-18 | Peer plugins (`codex-peer`, `cc-peer`, `agy-peer`) for adversarial/steerable review, design discussion, delegated implementation | Verified |
| codex-plugin-cc | github.com/openai/codex-plugin-cc | YES | Apache-2.0 | pushed 2026-07-08 | Official OpenAI Codex plugin for Claude Code: review, adversarial-review, rescue/transfer/status/result/cancel | Verified |
| openai/codex (official) | github.com/openai/codex | YES | Apache-2.0 | pushed 2026-12-08 | Official terminal coding agent CLI; very active (137k★) | Verified |
| cc-multi-cli-plugin | github.com/greenpolo/cc-multi-cli-plugin | YES | Apache-2.0 | pushed 2026-12-07 | Claude Code plugin: Codex, Cursor, OpenCode Zen, Antigravity models inside one host | Verified |
| mco | github.com/mco-org/mco | YES | MIT | pushed 2026-11-06 | CLI-first orchestration: one task → selected agents in parallel → compare answers; `doctor --json` capability probe | Verified |
| herdr / herdr-core | github.com/herdrdev/herdr · /herdr-core | YES | Apache-2.0 | pushed 2026-12-05 / 2026-12-08 | "Runtime your coding agents live on": background terminal server, pane state (working/blocked/idle), agent socket API (54.8k★) | Verified |
| T3 Code | github.com/pingdotgg/t3code | YES | MIT | pushed 2026-12-08 | Open-source remote-control IDE for Claude Code/Codex etc. from any computer/phone (93k★) | Verified |
| Traycer | github.com/traycerai/traycer | YES | MIT | pushed 2026-12-08 | "Nerve Center for Agentic Coding" — planning/review layer, now has public repo (1.9k★) | Verified (repo); product posture Corroborated |
| OpenHands | github.com/OpenHands/OpenHands (redirects from All-Hands-AI/OpenHands — org renamed) | YES | MIT | pushed 2026-12-08 | Agent loop + event stream + sandboxed container runtime for AI-driven dev | Verified (rename/metadata); architecture Corroborated |
| SWE-agent | github.com/SWE-agent/SWE-agent | YES | MIT | pushed 2026-12-08 | Issue→patch agent + SWE-bench harness; bounded agent-computer interface | Verified (metadata); harness details Corroborated |
| Aider | github.com/Aider-AI/aider | YES | Apache-2.0 | pushed 2026-05-22 (**slowed**, no push in ~6.5mo) | Terminal pair-programmer; tree-sitter repo-map, git-native commits | Verified (metadata); internals Corroborated |
| LangGraph | github.com/langchain-ai/langgraph | YES | MIT | pushed 2026-12-08 | Stateful graph orchestration, checkpointers/persistence, interrupts | Verified (metadata); design Corroborated |
| CrewAI | github.com/crewAIInc/crewAI | YES | MIT | pushed 2026-12-08 | Role/task/crew abstractions, flows, hierarchical process | Verified (metadata); design Corroborated |
| AutoGen | github.com/microsoft/autogen | YES but **ARCHIVED** | CC-BY-4.0 (repo; code was MIT) | pushed 2026-11-12 | Framework archived; successor = microsoft/agent-framework (MIT, active) | Verified (archived=True via API) |
| Claude Squad | github.com/smtg-ai/claude-squad | YES | **AGPL-3.0** | pushed 2026-11-13 | Manages multiple AI terminal agents in tmux + git worktrees (8.9k★) | Verified |
| claude-flow → ruflo | github.com/ruvnet/ruflo (claude-flow redirects) | YES | MIT | pushed 2026-12-08 | "The original agent harness": multiplayer agent swarms; renamed/rebranded claude-flow (83k★) | Verified (rename via redirect) |
| claude-code-router | github.com/musistudio/claude-code-router | YES | MIT | pushed 2026-11-21 | Local control plane: route agent requests across models/providers (38.5k★) | Verified |
| vibe-kanban | github.com/BloopAI/vibe-kanban | YES | Apache-2.0 | pushed 2026-12-05 | Kanban + per-agent workspaces (branch/terminal/dev server), diff review; README: "**Vibe Kanban is sunsetting**" (28.9k★) | Verified |
| GPT Pilot | github.com/Pythagora-io/gpt-pilot | YES | **NOASSERTION** (nonstandard) | pushed 2026-06-18 (stale) | Spec-driven "AI developer"; brief's attribution "BloopAI/GPT Pilot" is wrong — GPT Pilot is Pythagora's; Bloop built vibe-kanban | Verified; brief attribution Contradicted |
| agent-framework | github.com/microsoft/agent-framework | YES | MIT | pushed 2026-12-08 | AutoGen+Semantic-Kernel successor for multi-agent workflows | Verified |

Not verified (budget): Conductor (conductor.build — closed-source Mac app per common knowledge, Declared/Unknown), Terragon Labs (Unknown).

## 2. Brief-list details (items 1–10)

1. **claude-delegate-skill** (MIT, 0★, pushed 2026-11-27). Claude Code is the "lead": keeps context, plans, writes briefs; Codex CLI writes code in a sandbox; Gemini via `agy` researches/reviews. Codex/Gemini double as "**goldfish reviewers**" — fresh-context reviewers that never see the chat. Ships a stdlib-only Python `delegate` engine: runs workers/reviewers with **timeouts**, **scans for secrets**, and "**refuses to mark a task done until every required check has passed on the current code**". 139 tests, CI, zero runtime deps. Security posture: good defaults for a tiny project, but 0★ = no community scrutiny. Adopt: verification-gated completion + fresh-context review patterns (MIT-compatible). Avoid: treating it as production infrastructure — it is a skill + small CLI, not a scheduler. [Verified — README read 2026-12-09]
2. **cli-agent-skills** (no license detected, pushed 2026-07-31). Self-described "portable direct CLI delegation skills for Claude Code, Codex CLI, and Antigravity CLI". No LICENSE detected by GitHub API → cannot copy code; patterns only. [Verified existence; contents not fetched]
3. **skills-directory/skill-codex** (MIT, 1.5k★, pushed 2026-10-21). A Claude Code skill that delegates prompts to Codex. Real; minimal scope: single-direction delegation, no lifecycle/eval. [Verified — API metadata]
4. **adversarial-peers** (Apache-2.0, 15★, pushed 2026-11-18). Three interchangeable peer plugins calling CLIs explicitly: `codex exec --json` (pinned ≥v0.145.0), `claude -p`, `agy --print` stream-json (v1.5.9/1.5.10). Workflows: adversarial/steerable review, design discussion, debugging, delegated implementation. Installed via Codex/Claude plugin marketplaces or Agent Skills CLI. README notes migration from predecessor repos `cc-skill-codex` / `cc-skill-codex-marketplace` (renamed/consolidated). Security: explicit version pins, user overrides explicit. Adopt: peer-role interface + explicit CLI flags contract. [Verified — README read]
5. **codex-plugin-cc** (Apache-2.0, pushed 2026-07-08) vs **openai/codex** (Apache-2.0, very active). Both exist and are distinct: the plugin embeds Codex into Claude Code with a full background-job lifecycle (`/codex:rescue`, `/codex:transfer`, `/codex:status`, `/codex:result`, `/codex:cancel`) plus `/codex:adversarial-review` (steerable challenge review) and read-only `/codex:review --base <ref>`. Push stalled July 2026 — possibly feature-frozen/absorbed; Unknown reason. Adopt: the delegate→status→result→cancel state machine and "rescue" (session handoff) vocabulary. [Verified — README read]
6. **cc-multi-cli-plugin** (Apache-2.0, 199★, pushed 2026-12-07, active). Community plugin exposing multiple external CLIs inside one Claude Code host. Same pattern family as adversarial-peers/skill-codex; thinner docs. [Verified — API metadata]
7. **mco** (MIT, 566★, pushed 2026-11-06). CLI-first orchestration: `mco doctor --json` discovers installed agents; `mco review` = read-only parallel multi-agent review; `mco run --providers codex,pi --execution-mode write` = task fan-out with write gate. Explicit provider list required — "**never infers a provider/model team from detected binaries**". Companion "Hive" (hivehq.dev) advertises persistent agent identity + shared task graph (Declared, unverified). Adopt: capability-probe contract + explicit-team configuration + read-only vs write execution modes. [Verified — README read]
8. **herdr / herdr-core** (Apache-2.0; 54.8k★ / 1.1k★; very active). Client/server runtime: terminals persist in a background server across client disconnect/SSH loss and machine restart (layout restored, supported agent sessions resumed — original processes do not survive); panes labeled working/blocked/idle; **agent-native CLI + socket API: agents spawn panes, prompt each other, wait until a peer is genuinely blocked**; multi-machine aggregation; runs Claude Code, Codex, OpenCode etc. Ecosystem: herdr-app, herdrm, third-party review pane tool. Adopt: blocked/working/idle state telemetry + agent-to-agent prompting over a socket; consider herdr-core as optional dev harness. [Verified — README read]
9. **T3 Code** (pingdotgg/t3code, MIT, 93k★, active). Open-source control surface for coding agents from any computer or phone; ecosystem of forks/plugins (Docker runner, JetBrains plugin, telemetry-stripping enhancers — a security-relevant fork culture). [Verified — API metadata + search results]
10. **Traycer** (traycerai/traycer, MIT, 1.9k★, active). Self-described "Nerve Center for Agentic Coding"; historically a PR-planning/review product; now has a public repo. Exact current scope not re-read → planning-layer relevance is Corroborated/Declared. [Verified existence]

## 3. Majors 11–15 (patterns relevant to DeleGATE)

- **OpenHands** (MIT, active): event-sourced agent loop; each agent runs in a sandboxed container runtime; runtime abstraction isolates tools. Adopt-concept: per-worker sandbox + event-log persistence. [Corroborated; org-rename Verified]
- **SWE-agent** (MIT, active): issue→patch harness integrated with SWE-bench; bounded agent-computer interface; batch/trajectory capture. Adopt-concept: benchmark harness integration + trajectory evidence. [Corroborated]
- **Aider** (Apache-2.0, **slowed** since 2026-05): tree-sitter repo-map, git-native per-change commits, benchmarked edit formats. Adopt-concept: repo-map + patch-handoff-via-git. Don't adopt-as-dependency given slowing maintenance. [Corroborated; activity Verified]
- **LangGraph** (MIT, active): stateful graphs (cycles allowed, not pure DAG), durable checkpointers, human-in-the-loop interrupts. Adopt-concept: checkpointed task graph. [Corroborated]
- **CrewAI** (MIT, active): role/task/crew + hierarchical process with manager delegation; flows for event-driven control. AutoGen (archived): conversational group-chat/actor patterns; successor **agent-framework** (MIT) = workflows + checkpointing. Adopt-concept only. [Corroborated + Verified archive]

## 4. Discovered projects (2025–2026)

- **Claude Squad** (AGPL-3.0, 8.9k★, active 2026-11): tmux sessions + git worktrees per agent, TUI supervision. **AGPL-3.0 incompatible as dependency for Apache-2.0 DeleGATE** — clean-room adapt-concept only. [Verified]
- **ruflo** (ex-claude-flow; MIT, 83k★, active): swarm orchestration, shared memory; heavy/rebranded — churn risk. Adapt-concept at most. [Verified rename]
- **claude-code-router** (MIT, 38.5k★, active): local proxy routing one agent across model providers; sees all traffic. Relevant only if model-routing enters scope; defer. [Verified]
- **vibe-kanban** (Apache-2.0, 28.9k★, **sunsetting per README**): kanban issues → workspaces (branch + terminal + dev server per agent), inline diff comments back to agent, 10+ agent adapters, PR flow. Best-in-class UX pattern for worktree isolation — but no new dependency on a sunsetting project. [Verified]
- **GPT Pilot** (NOASSERTION license, stale since 2026-06): spec→app decomposition; historically influential; not reusable under unclear license. [Verified metadata]
- **microsoft/agent-framework** (MIT, active): AutoGen successor; watch list for durable multi-agent workflows. [Verified]
- **Conductor / Terragon**: not verified this pass (Unknown).

## 5. Renames / archives / license changes detected

- All-Hands-AI/OpenHands → **OpenHands/OpenHands** (org rename; API redirect followed). [Verified]
- ruvnet/claude-flow → **ruvnet/ruflo** (rebrand; redirect). [Verified]
- wywwzjj: adversarial-peers consolidates earlier `cc-skill-codex(-marketplace)` repos. [Declared in README]
- microsoft/autogen **archived** (2026-11-12 push, archived=True). [Verified]
- BloopAI/vibe-kanban **sunsetting** (README banner). [Verified]
- smtg-ai/claude-squad licensed **AGPL-3.0** (license-file detection). [Verified]
- Pythagora-io/gpt-pilot: license NOASSERTION (nonstandard). [Verified]
- Brief attribution "BloopAI/GPT Pilot" **Contradicted**: GPT Pilot = Pythagora-io; Bloop = vibe-kanban.
