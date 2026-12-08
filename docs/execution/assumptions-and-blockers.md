# DeleGATE — Assumption and Blocker Register (living document)

Assumptions are conservative, reversible, and carry a revisit trigger. Blockers state the exact unmet precondition and the minimum external action needed. This register is updated at every phase.

## Assumptions

| ID | Assumption | Rationale / evidence | Impact | Alternatives | Revisit trigger |
|---|---|---|---|---|---|
| A-001 | The 13 constraints in master prompt §1.3 are treated as the authoritative charter-level constraint set. `docs/charter.md` and `docs/decision-register.md` were absent from the repository; PROPOSED versions were drafted from README + master prompt, clearly marked as awaiting review. They are not represented as pre-accepted. | Repository inspection at Phase 0 (only README + LICENSE existed) | All phases treat §1.3 constraints as binding; charter/decision docs are proposals until reviewed | Ask owner to supply original charter (would supersede) | Owner reviews/corrects the proposed documents |
| A-002 | User's message "use the yahya-mehrabani/DeleGATE branch for following task" authorizes: campaign branch creation, phase commits to `execution/rc-campaign`, and a PR to `main`. Merging, tagging, releasing, deploying remain unauthorized. | Explicit user instruction; master prompt §2.5 allows commits/pushes when separately authorized | All Git operations limited to campaign branch + PR | Direct commits to main (rejected: less reviewable) | Owner instructs otherwise |
| A-003 | The expected 33-report external research corpus never existed in this repository. It is **not** manufactured. Fresh research is conducted, dated, and source-linked; the gap is recorded in the evidence/gap register. | Phase 0 repo inspection | Track syntheses reference fresh research only | Owner restores original corpus | Corpus appears in repo |
| A-004 | Execution environment is a Linux 5.10 container sandbox (non-root), not WSL Ubuntu. Portability claims are scoped to what is tested here; WSL2/macOS remain unverified. | Detected at bootstrap | Platform matrix reports this host only as Verified | Broader host testing when available | New environment provided |
| A-005 | OpenCode is the only real coding-agent CLI available for live testing (owner-authorized, no auth required). Claude Code, Codex CLI, Antigravity CLI are not installed and no credentials exist; their operational behavior is Unknown/Unverified here. | Owner instruction + PATH inspection | Live verification = mock workers + OpenCode bounded smoke; others stay unverified | Install/authorize other CLIs when owner permits | Credentials or preinstalled CLIs appear |
| A-006 | Python 3.12 + pytest, zero runtime dependencies beyond the standard library (PyYAML optional for config), is an acceptable implementation baseline for the RC. Justification ADR in Phase 2. | Simplicity, security posture, availability in sandbox | Implementation language fixed unless evidence contradicts | TypeScript/Go variants | Phase 2 architecture review shows a blocking mismatch |

## Blockers

| ID | Blocker | Exact unmet precondition | Safe work that continues | Minimum external action |
|---|---|---|---|---|
| B-001 | Unattended real-agent dispatch cannot be enabled on this host unless a verified isolation backend passes canaries. | No bwrap/docker/gVisor preinstalled; user-namespace backend must be implemented and pass filesystem/network/process/credential canaries (Phase 3). Until then, unattended dispatch of real agents = BLOCKED per charter constraint 5. | All mock-worker work; OpenCode interactive/bounded smoke with operator present; isolation backend development | None if userns backend passes canaries; otherwise install an approved isolation tool |
| B-002 | No credentials for Claude Code / Codex / Antigravity → live multi-agent diagnostics and cross-agent benchmarking cannot run. | Missing authenticated CLIs and permitted accounts | Mock + OpenCode paths; adapters designed and contract-tested | Owner provides credentials + explicit authorization under provider ToS |
| B-003 | PR merge to `main` and any release/publish action remain unauthorized. | Owner approval of the PR | All campaign work on `execution/rc-campaign` | Owner merges PR / authorizes release |

## Decision log (campaign-level, cross-referenced into `docs/decision-register.md`)

- 2026-12-09: Campaign branch `execution/rc-campaign` created from `main` @ `6f1cd52` (A-002).
- 2026-12-09: Missing charter/decision-register handled via PROPOSED drafts, not silent invention (A-001).
