- **Evidence over assumptions** — distinguish advertised features from capabilities demonstrated in practice.
- **Task-based selection** — choose agents for the task, not by fixed role or reputation.
- **Bounded autonomy** — give agents the permissions they need, limited to an explicit scope.
- **Isolated execution** — keep concurrent work separated and review changes before integration.
- **Independent verification** — use tests, builds, and review as quality gates.
- **Traceability** — preserve configurations, decisions, and outcomes for reproducible evaluations.

## 🧩 Planned capabilities

| Area | Goal |
|---|---|
| 🔎 **Discovery & onboarding** | Detect agent CLIs, versions, models, tools, and constraints; maintain agent-specific Skills. |
| 🧪 **Diagnostics** | Evaluate agents across implementation, debugging, testing, architecture, review, and other tasks. |
| 🧠 **Capability profiles** | Build versioned profiles from repeatable results, not assumptions. |
| 🎯 **Smart delegation** | Match tasks to suitable agents and support parallel or competitive execution. |
| 🛡️ **Execution controls** | Apply scoped permissions, workspace isolation, and explicit quality gates. |
| 📊 **Run history** | Track context, configurations, validation results, and available cost or timing data. |

## 🏗️ Initial direction

The first iteration will focus on:

- **Claude Code** — initial orchestrator and reference baseline.
- **OpenAI Codex CLI** — an independently selectable worker.
- **Google Antigravity CLI** — an independently selectable worker.
- **Herdr** — a candidate execution and session-management backend.

These are initial integration targets, not fixed role assignments or permanent dependencies.

## 🗺️ Roadmap

0. **Charter**: vision, scope, architecture boundaries, and principles.
1. **Research**: agent CLIs, runtimes, decision models, and existing delegation approaches.
2. **Architecture & contracts**: agent profiles, capability evidence, task specifications, policies, and execution records.
3. **Execution baseline**: discovery, bounded and isolated execution, and smoke checks for the initial agents.
4. **Diagnostics & profiles**: repeatable diagnostics and evidence-based capability profiles.
5. **Delegation MVP**: end-to-end delegation with isolated workers and independent verification.
6. **Comparison & decision models**: parallel comparisons, adjudication, and optional model-based routing.
7. **Onboarding & learning**: automated onboarding of new agents and history-informed suggestions.
8. **Public release readiness**.

Phase objectives and exit criteria are defined in the [Project Charter](docs/charter.md). Proposed defaults, assumptions, open questions, and risks are tracked in the [Decision Register](docs/decision-register.md).

## 📌 Project status

**Release candidate 1 — READY WITH EXPLICIT LIMITATIONS (Gate 8 PASS, 2026-12-09).** All eight roadmap phases are executed with stored evidence; the full test suite is green (126 passed, 2 skipped; 0 failures).

- **Supported (verified):** Linux 5.10 x86_64 host · Python 3.12 · `mock`/`echo` deterministic workers · `unattended_mock` + `interactive` dispatch · `mock` isolation backend · rootless `userns` isolation backend with passing fs/net/pid/env canaries.
- **Blocked (owner-gated):** unattended dispatch of live vendor agents — OpenCode needs an approved network policy (its provider requires egress; the isolation jail denies network by design) plus owner authorization (D-104); Claude Code / Codex CLI need credentials and terms authorization (B-002).
- **Deferred:** model-based selector (D-110 — rules-only for the RC; extension point ships but cannot override pins or policy).
- Verdict, gate table, support matrix, risks (R-1..R-6), and quick start: [`docs/release/phase-8-release-readiness.md`](docs/release/phase-8-release-readiness.md). Phase reports: [`docs/implementation/`](docs/implementation). Execution ledger and evidence: [`docs/execution/task-ledger.md`](docs/execution/task-ledger.md), [`docs/execution/evidence/`](docs/execution/evidence).

### Quick start (tested)

```bash
python3 -m pip install -e .            # stdlib-only runtime
delegate doctor                        # environment + component health
python3 -m delegate.cli diagnostics run --adapter mock --backend mock
python3 -m delegate.cli onboard run --adapter mock --backend mock
python3 -m delegate.cli run task --task examples/task-greeting.json \
    --repo <your-git-repo> --state-root ~/.delegate
python3 -m delegate.cli run accept <task_id>   # human gate (review state only)
```

## 📄 License

DeleGATE is released under the [Apache License 2.0](LICENSE).
