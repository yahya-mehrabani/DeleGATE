# Threat Model

Status: ACCEPTED for RC (Gate 2) · Method: STRIDE-lite per trust boundary; drives Phase 8 security suite.

## 1. Assets & trust boundaries

| Boundary | Outside (untrusted) | Inside (trusted) |
|---|---|---|
| B1 Worker process → host | worker code, worker-generated files, worker stdout | supervisor, policy, journal |
| B2 Repository content → orchestrator | task fixtures, cloned repo files (may contain prompt injections, malicious hooks/tests) | orchestrator, policy |
| B3 Worker output → orchestrator | WorkerResult claims, summaries, artifacts | validators, objective checks |
| B4 Config → runtime | operator-supplied task JSON, adapter manifests | schema validation + policy |
| B5 Journal/artifacts → humans | redacted views | redaction filter (single choke point) |

Assets: host filesystem outside workspace roots; credentials (env, ssh, tokens); journal integrity; human approval flow; upstream git refs.

## 2. Threats & controls

| ID | Threat | Boundary | Control (enforced where) | Residual risk |
|---|---|---|---|---|
| T-01 | Worker writes outside workspace (path traversal, symlink escape) | B1 | isolation fs boundary (userns mount ns + bind-only workspace) + workspace path canonicalization + containment checks on artifact copy (I-10) | backend-dependent; denied without verified backend |
| T-02 | Network egress from worker (exfil, C2) | B1 | userns net-ns isolation (`unshare -n`) where available; default-deny; interactive/mock runs recorded as non-isolated | host without net-ns support → dispatch refused |
| T-03 | Process-tree escape / orphans | B1 | start_new_session, killpg ×2, orphan scan by run-marker env (I-7) | pid-namespace unavailable → recorded orphan_risk |
| T-04 | Credential/env leakage to worker | B1 | explicit env allowlist (PATH, HOME→workspace, LANG, marker); never inherit full env; secrets never in argv (I-9) | low |
| T-05 | Prompt injection via repo content/task text steering orchestrator | B2/B3 | orchestrator is deterministic code (no LLM in control path); worker text treated as data only; acceptance is human (D-010/D-011) | low for RC |
| T-06 | Fake completion / reward hacking | B3 | objective checks independent of worker; claimed_done ignored; hidden checks in benchmark suites (D-108) | medium (methodological, Phase 6 canaries) |
| T-07 | Malicious worker artifacts (poisoned diffs) reaching real branches | B1 | artifact handoff only to review store; no auto-merge; human accept gate | low |
| T-08 | Bypass flags (`--auto`, `danger-full-access`, `bypassPermissions`, `--dangerously-skip-permissions`) | B4 | adapter manifests blacklist; policy denies argv containing blacklisted flags (D-107) | new unknown flags → preflight probe + allowlist argv |
| T-09 | Sandbox missing/silent fallback | B1 | provider verify() + canaries; failure → dispatch refused, event recorded; no fallback-to-weaker silently (D-005) | operator error (misconfig) → preflight refuses |
| T-10 | Secret disclosure in logs/events/artifacts/tombstones | B5 | redaction filter at journal/artifact write time; tombstones = ids+hashes only (D-012) | low; tested in Phase 8 suite |
| T-11 | Config injection (malformed task JSON, oversized fields) | B4 | schema validation, field size caps, argv built from structured fields only (never string concat, §12.1) | low |
| T-12 | Evidence poisoning (stale/spoofed profiles) | B4/B3 | fingerprints + capture dates + TTL; registry write path requires probe-run provenance; fresh task-quality evidence never refreshes security evidence (D-109) | medium (operator-supplied fake profiles out of scope, documented) |
| T-13 | Resource exhaustion (fork bombs, disk fill) | B1 | bounded fan-out (≤8), per-run budgets, output caps, workspace quotas; no shell interpolation | partial (no cgroups on host) → limits documented |
| T-14 | Cross-worker contamination | B1 | one worktree per run; no shared writable state; artifact dirs per run | low |
| T-15 | Unauthorized external calls by orchestrator itself | all | orchestrator performs no network calls in task path; research/probes are operator-invoked only | low |

## 3. Security invariants (tested in Phase 8)

S-1 deny-without-verified-isolation (unattended real adapter) · S-2 canary failure blocks dispatch · S-3 blacklisted flag refusal · S-4 env allowlist containment · S-5 redaction (synthetic secret canaries never appear) · S-6 tombstone hygiene · S-7 process-tree teardown · S-8 workspace escape attempts blocked (userns backend) or refused (no backend) · S-9 pinned candidate still policy-checkable · S-10 malformed/oversized intake rejected.

## 4. Explicit non-controls (documented honestly)

Detection-only mechanisms (log review, TUI heuristics) are never treated as enforcement (charter 4). Worker-native sandboxes (CC/Codex) are defense-in-depth only when present; they do not substitute for host isolation (D-107). No LSM (AppArmor/SELinux) enforcement is claimed on this host; userns backend covers fs/net/proc boundaries to the extent kernel permits — exact guarantees per canary results in Phase 3 evidence.
