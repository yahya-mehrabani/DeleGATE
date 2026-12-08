# ADR-003 — Isolation Providers and Unattended-Dispatch Posture

Status: ACCEPTED (Gate 2) · Operationalizes charter D-003/D-004/D-005 and phase-1 D-107; answers Q-001 direction (evidence in Phase 3).

## Context

Worktree/workspace isolation is NOT execution sandboxing (D-003). Unattended (T0/T1) execution of real agents requires enforced AND verified boundaries (D-004). If required isolation is unavailable, unverifiable, silently falls back, or fails a canary, dispatch is refused (D-005). Host inventory: user namespaces verified available (`unshare -Ur` OK); no bwrap/docker/firejail/gVisor.

## Decision

**Posture (binding):**
1. Dispatch classes: `interactive` (operator present, mock/echo only for RC), `unattended_mock` (mock adapters, any backend), `unattended_real` (**requires verified enforced isolation**).
2. Backend registry, priority order: `userns` (unshare: user+mount+net+pid namespaces, rootless) → `container` (deferred; interface only) → `none` (**refuse unattended_real**).
3. `IsolationProvider` protocol (see ADR-002 §2.3): `available() -> (bool, reason)`; `build(params) -> IsolationContext`; `verify(ctx) -> VerificationResult`; `canaries(ctx) -> list[CanaryResult]`; `wrap(argv, ctx) -> argv`.
4. **Canaries (per backend, before first use per fingerprint, then TTL 24h):**
   - `fs_escape`: child attempts write via symlink + `..` traversal outside workspace root → must fail.
   - `net_egress`: child attempts TCP connect to a local test listener → must fail under net-ns.
   - `proc_escape`: child spawns detached sleeper → supervisor must reap it via pid-ns/killpg.
   - `env_allowlist`: child dumps environment → must contain allowlist keys only, no injected canary secret.
   - `mount_visibility`: child reads a marker file placed outside workspace → must fail.
5. Verification result is bound to (backend, params, kernel) fingerprint and cached with TTL; any cache miss → re-run canaries.
6. **No silent fallback:** config lists backend order; if selected backend unavailable → dispatch refused with `isolation_unavailable`; never auto-demote to `none`.
7. Worker-native sandboxes (CC/Codex) are second-layer only; manifests may enable them when present, policy still enforces host posture (D-107).

## Rationale

Rootless user namespaces are the only enforcement primitive actually present on this host; they compose user/mount/net/pid boundaries without root. Fail-closed + canary-verified satisfies D-004/D-005 verifiably. Container backend remains the strongest portable boundary once a runtime exists; interface parity preserves that path (Phase 1 Option 2).

## Consequences

+ Unattended mock work can proceed immediately; unattended_real becomes possible the moment canaries pass (Phase 3 evidence gate).
+ Honest platform matrix: rows qualified by backend availability.
− Kernel-dependent: some kernels restrict userns (documented in `available()` reason); operators on restricted kernels must install an approved tool or stay interactive.

## Revisit trigger

bwrap/container runtime becomes available · kernel userns restrictions change · canary suite finds an enforcement gap.
