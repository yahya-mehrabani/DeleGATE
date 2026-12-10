# Phase 1 — Final Cross-Track Synthesis

Date: 2026-12-09 · Inputs: `track-a-agent-runtime.md` + synthesis, `track-b-project-landscape.md` + synthesis, `track-c-diagnostics-decision.md` + synthesis, live OpenCode probe (`docs/execution/evidence/phase1-opencode-probe.md`), README, master prompt §1.3/§4.5.

## 1. Executive summary

Phase 1 established, with current dated evidence, that: (a) the major coding-agent CLIs (Claude Code, Codex CLI, OpenCode, Copilot CLI, Gemini CLI) all expose headless modes with varying structured-output quality, and the two most mature (Claude Code, Codex CLI) support JSON-schema-constrained final outputs — the cleanest machine-checkable grading contract for DeleGATE; (b) worker-native sandboxes are partial (Claude Code's Linux sandbox covers shell only; Codex has sandbox modes with an explicit bypass flag; OpenCode has permission modes but an auto-approve flag) so **host-side enforced isolation remains mandatory** — consistent with charter constraints 3–5; (c) all ten previously named niche projects plus the five majors exist canonically, but drift is systemic (renames, archives, license changes: AutoGen archived, claude-squad relicensed AGPL-3.0, vibe-kanban sunsetting) — validating the fingerprint/TTL design for evidence; (d) evaluation research supports container-replay + hidden-test harnesses, blind/shuffled judging with calibration controls, and rule-based selection first, with a model selector only under strict measured conditions.

## 2. Input inventory and quality

- Expected legacy corpus (33 external reports): **absent** from the repository (recorded, not manufactured — A-003).
- Fresh corpus: 3 research reports + 3 syntheses (this campaign, accessed 2026-12-09, ~120 web operations total, primary-source-first), plus one operationally reproduced probe (OpenCode 1.19.6).
- Quality: Track A verified against official docs and source (some vendor pages unreachable → Unknown); Track B verified canonical repos/licenses via GitHub; Track C verified benchmark papers/repos; licenses for a few datasets remain Unknown (listed in gap register).

## 3. Cross-track contradiction resolution

| Topic | Positions | Resolution for DeleGATE |
|---|---|---|
| Worker-native sandbox vs host isolation | Track A: CC sandbox covers shell only; Codex sandbox modes + bypass flag; OpenCode `--auto` danger flag. Track B: worktree isolation is workspace-level only. | **Host-side enforced isolation is mandatory for unattended real-agent dispatch**; worker-native controls treated as second layer only (charter 3/4/5; D-107). |
| Herdr existence | Track A: "no canonical source found — treat as project-internal"; Track B: "herdr/herdr-core verified to exist". | Resolved: existence **Corroborated** (Track B opened the repo); capability details remain Declared-only. Herdr stays a candidate runtime/supervision tool, not a dependency. |
| Agent adapter contract | Track A: pin per-version flag manifests; `--help` is not the contract. Track B: adapter contracts per CLI (`claude -p`, `codex exec --json`), version-pinned. | Agreed: adapters carry **versioned flag manifests + preflight probes**; contract tests per adapter (D-106). |
| Grading contract | Track A+C: JSON-schema-constrained finals (CC `--json-schema`, Codex `--output-schema`) + exit-code≠success. Track B: evidence-gated completion. | Agreed: structured final schema **plus** independent verification gates; self-report never trusted (charter 10; D-108). |
| Selection | Track C: manual + transparent rules first; selector only if regret >~10% with CIs, training data, and audit pass. Track B: routing/decision frameworks rejected as dependencies. | Agreed: rule-based + manual for RC; model selector default-off behind flag (D-105/D-110). |
| Benchmark harness | Track C: container replay + hidden tests (SWE-bench family), Terminal-Bench task bundles, Aider reporting fields; judge-bias controls. Track B: SWE-bench-anchored harness pattern "adapt-concept". | Agreed: harness patterns adopted as **concepts, independently implemented**; no benchmark dependency added for RC. |
| Freshness | Track C: verifier decay + benchmark maintenance debt → TTL'd, versioned profiles. Track A/B: ecosystem drift systemic. | Agreed: every evidence record carries fingerprint + capture date; relevant fingerprint change invalidates affected evidence (D-109). |

## 4. Architecture options (per master prompt §4.5)

**Option 1 — Modular monolith, Python 3.12 stdlib-first, pluggable isolation backends (RECOMMENDED).**
Single deployable process; components as modules: orchestrator, policy service, runtime supervisor, workspace provisioner, isolation provider (backends: `mock` for tests, `userns` via unshare, later `container`), agent adapters (mock, echo, opencode now; claude/codex adapters contract-designed), capability/evidence registry (JSON files), selector (manual + rules), diagnostics engine, benchmark harness.
Pros: matches charter (roles not services), minimal supply chain (A-006), testable, portable. Cons: concurrency bounded by process model (acceptable: bounded fan-out by design). Risk: isolation backend on this host must pass canaries (Q-001).

**Option 2 — Same component model, container-first isolation (Docker/Podman required).**
Pros: strongest portable boundary. Cons: no container runtime on this host; hard external dependency; blocked here (B-001). Kept as documented future backend behind the same isolation-provider interface.

**Option 3 — Distributed services / event bus / agent framework (REJECTED for RC).**
Evidence insufficient; complexity cost high; master prompt §12.4 and Track B both advise against premature distribution and framework dependencies (AutoGen archived; frameworks add lock-in).

Recommendation recorded as PROPOSED D-103 (final ADR in Phase 2): **Option 1**, with the isolation-provider abstraction preserving Options 2+ paths.

## 5. Decision-register mapping

- Q-001 (isolation backend): **partially answered** — user namespaces verified working on this host; `userns` backend candidate for Phase 3 canaries; container backend deferred.
- Q-002 (next adapters after OpenCode): **unresolved** — needs owner credentials/ToS authorization (B-002); adapters for Claude Code/Codex designed contract-first, verified only documentary.
- Q-003 (retention policy): **partially answered** — Phase 2 reliability doc to propose; raw-output retention with redaction, bounded by config.
- All D-001..D-013 constraints reaffirmed by evidence; none weakened. New proposed decisions D-106..D-110 (see `phase-1-decision-register-proposal.md`).

## 6. What Phase 1 establishes vs leaves open

**Established:** feasibility of the adapter/supervisor/isolation split on Linux; concrete adapter contract direction; isolation mandate; benchmark/judge methodology; selection posture; drift/fingerprint requirements; OpenCode operationally verified on this host.

**Open:** subscription-automation ToS terms for Claude/Codex (vendor pages unreachable — Unknown, blocks nothing in RC scope); `agy` CLI name; SubQ playground unverifiable; some dataset licenses; real-agent live diagnostics beyond OpenCode; WSL2/macOS portability. None of these block Phase 2; ToS/licensing questions block only live multi-agent expansion (already B-002).
