# Phase 3 — Execution Baseline Report

Date: 2026-12-09 · Branch: `execution/rc-campaign` · Gate 3 verdict: **PASS** (evidence below)

## 1. Objective & scope

Implement the secure execution baseline per Phase 2 architecture: core types + journal + contracts validator, deterministic policy service, isolation providers (mock + rootless userns with real canaries), git-workspace provisioner with artifact capture, runtime supervisor (process groups, timeout/cancel/reap, orphan scan), adapters (mock, echo, OpenCode live manifest; Claude Code/Codex contract-only), capability/evidence registry with fingerprint binding.

## 2. What was built (`delegate/`, ~2,900 lines incl. tests)

| Module | Delivers | Invariants encoded |
|---|---|---|
| `core/ids.py` | prefixed ids; config fingerprints | I-5 |
| `core/redaction.py` | single-choke-point scrubber | T-10/D-012 |
| `core/events.py` | append-only NDJSON journal, schema-validated | I-3 |
| `core/results.py` | WorkerRunState, FailureCode taxonomy, WorkerResult | lifecycle §3 |
| `contracts/` | stdlib JSON-Schema-subset validator + CLI | ADR-001 §4 |
| `policy/service.py` | sole dispatch authority; backend/mode posture; flag blacklist; attempt/budget limits | I-1, I-2, D-107 |
| `isolation/base.py` | provider protocol, VerificationResult | ADR-002/003 |
| `isolation/mock.py` | deterministic backend (tests/unattended_mock only) | honest `fs_enforced=False` |
| `isolation/userns.py` + `userns_jail.sh` | rootless jail: tmpfs+bind+chroot fs boundary, net ns, pid ns, uid map | D-004/D-005 canaries |
| `workspace/provisioner.py` | per-run git worktree, symlink refusal, diff capture | I-10, T-14 |
| `workspace/artifacts.py` | contained copy, sha256, size caps | T-01/T-13 |
| `runtime/supervisor.py` | detached spawn (start_new_session), file streams, SIGTERM→SIGKILL group reap, orphan scan by env marker | I-7 |
| `adapters/` | mock (5 deterministic behaviors), echo, opencode (live manifest v1.19.6), claude/codex manifests (contract-only) | D-106/D-108 |
| `registry/store.py` | profiles+evidence, TTL, clearance, invalidation | D-109 |
| `cli/` | `doctor`, `contracts validate`, `isolation canaries` | ops seed |

## 3. Verification evidence (stored in `docs/execution/evidence/`)

1. **`phase3-pytest.txt`** — `python3 -m pytest tests/ -q` → **75 passed, 0 failed, 0 skipped in 6.27s**. Covers: contracts (valid/invalid per schema), policy denials (unattended_real w/o isolation, mock backend, stale verification, blacklisted flags, unknown/disabled adapters, attempt/budget), isolation (mock pipeline; **real userns canaries incl. end-to-end jail test**), workspace (provision/release, symlink-escape refusal, containment + caps), supervisor (allowlist env, exit, timeout kill, idempotent cancel, process-group, orphan scan, spawn-error surface), adapters (mock behaviors ok/crash/slow/liar, echo e2e, OpenCode JSONL parse + malformed), registry (fingerprint binding, TTL staleness, clearance, invalidation, schema enforcement).
2. **`phase3-isolation-canaries.json`** — live `python3 -m delegate.cli isolation canaries --backend userns`: `passed: true`, `fs_enforced: true`; all five canaries PASS (fs_escape, mount_visibility, net_egress incl. host-listener no-leak, proc_escape orphan-free, env_allowlist).
3. **`phase3-doctor.txt`** — `delegate doctor`: 7 PASS (git, mock isolation, userns availability, adapters preflight, registry readability).

## 4. Isolation backend findings (honest, host-specific)

- Rootless `unshare -Ur --mount --net --pid --fork` works on this host (Kata-container sandbox, kernel 5.10).
- **Blocked on this host:** `pivot_root` (initramfs-style rootfs) and **procfs mounts inside userns** (EPERM — container hardening). Therefore fs containment = tmpfs newroot + RO binds (usr,bin,lib,lib64,var,opt) + RW workspace bind + synthesized /etc + **chroot**; `/proc` absent inside jail (python subprocess-safe; `os.getpid()` is a syscall).
- Canary-verified properties: host marker unreachable; `..` traversal clamped; chroot-escape technique refused (no /proc, no inherited dir fds); fresh net ns with loopback down (host listener leak test negative); pid-ns sleeper dies with ns (host orphan scan negative); env allowlist holds (PWD/OLDPWD/SHLVL are sh-mechanical, allowlisted).
- Consequence per ADR-003: with canaries fresh, **`unattended_real` dispatch is policy-permitted on this host for enabled adapters** — the B-001 blocker is resolved *for this backend*; OpenCode remains gated by D-104 owner authorization in `enabled_adapters`.
- Hygiene: jail trap-cleans all mounts on failure paths (stale mount leak found and fixed during development).

## 5. Security posture implemented (unit-verified; Phase 8 suite will re-verify)

S-1/S-2 deny-without-verified-isolation (policy tests) · S-3 blacklist refusal · S-4 env allowlist (supervisor + canary) · S-7 process-group teardown + orphan scan · S-8 workspace escape refusal (symlink test) · S-10 malformed/unknown intake rejection (contracts tests). S-5/S-6 redaction/tombstones implemented in journal/gc paths and tested for redaction; tombstone deletion paths arrive with Phase 5 artifact lifecycle.

## 6. Known limitations (recorded, non-blocking)

- procfs absent inside jail → tools relying on `/proc` introspection may degrade (mock/echo unaffected; OpenCode smoke under jail = Phase 4 item).
- `container` backend = interface only (ADR-003).
- Claude Code/Codex: manifests + argv builders only; `parse_output` refuses live dispatch (`SPAWN_ERROR` honesty note) until B-002.
- JSON-Schema validator covers the documented subset (ADR-001 §4); dev-time cross-check with `jsonschema` recommended (not yet wired into CI).

## 7. Next-phase prerequisites

Phase 4 (diagnostics engine) consumes: supervisor (detached probe runs), registry (profile/evidence writes), adapters' `preflight()`, fingerprint computation. Probe bundles to implement: static (version/auth/flags), smoke (deterministic micro-tasks), conformance (output-schema assertions).
