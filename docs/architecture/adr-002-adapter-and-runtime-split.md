# ADR-002 — Agent Adapter vs Runtime Adapter (Isolation/Supervisor) Split

Status: ACCEPTED (Gate 2) · Implements charter D-002; operationalizes D-106.

## Context

Charter constraint D-002 requires agent adapters and runtime adapters to be distinct components. Track A evidence: vendor CLIs churn rapidly (flags, output schemas, org moves), while runtime concerns (process groups, worktrees, isolation) are vendor-independent. OpenCode probe: children hold stdout open; supervisor must own detached spawning and process-group reaping.

## Decision

Three distinct seams; no component crosses two:

**1. `AgentAdapter`** (per vendor CLI) — owns vendor semantics only:
```python
class AgentAdapter(Protocol):
    name: str
    manifest: FlagManifest        # version-pinned flags, output format, forbidden flags
    def build_argv(self, brief: TaskBrief, workspace: WorkspacePaths) -> list[str]: ...
    def parse_output(self, stdout_path: Path, stderr_path: Path, exit_code: int) -> WorkerResult: ...
    def preflight(self) -> PreflightReport: ...   # version probe + trivial headless call
```
Implementations RC: `MockWorkerAdapter` (deterministic), `EchoWorkerAdapter` (deterministic), `OpenCodeAdapter` (live, v1.19.6 manifest), `ClaudeCodeManifest`/`CodexManifest` (contract-only: manifests + argv builders present, dispatch disabled pending B-002).

**2. `RuntimeSupervisor`** — owns process lifecycle only (spawn detached, stream capture, timeout/cancel, killpg, reap, orphan scan). Vendor-agnostic; never interprets output beyond byte accounting.

**3. `IsolationProvider`** — owns enforced boundaries only (see ADR-003). Wraps argv (e.g. `unshare … -- cmd`), verifies, runs canaries.

Dispatch composition (single code path): `argv = adapter.build_argv(...)`; `argv = provider.wrap(argv, ctx)`; `supervisor.spawn(argv, env=allowlist, cwd=workspace, budgets)`.

## Rationale

- Vendor churn is isolated to adapters; manifests are version-pinned data, updated without touching runtime (Track A drift log).
- Isolation/supervision evolve with kernel/host capabilities, independent of any vendor (Q-001).
- Tests: mock adapter + mock isolation exercise the full path without any vendor binary; contract tests pin adapter↔supervisor↔provider interfaces (Phase 3).

## Consequences

+ Adapter onboarding = data (manifest) + two functions; no core changes.
+ Single dispatch path for tasks AND benchmarks (no privileged benchmark path — Track C security lesson).
− Adapter parsers duplicated per vendor — accepted; volume is small (5 adapters RC).

## Revisit trigger

If a vendor exposes a durable protocol surface (ACP adoption across majors), an `AcpTransport` may implement the same `AgentAdapter` protocol without core changes.
