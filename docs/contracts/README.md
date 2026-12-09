# DeleGATE Contracts

Versioned JSON Schemas (draft 2020-12, validator subset per ADR-001 §4) — normative for the implementation and all tooling.

## Files

| Contract | File | Version | Governs |
|---|---|---|---|
| Task intake | `task.schema.json` | 1.0 | orchestrator intake validation |
| Worker result | `worker-result.schema.json` | 1.0 | adapter terminal output (I-4) |
| Journal event | `event.schema.json` | 1.0 | append-only NDJSON journal (I-3) |
| Capability profile | `capability-profile.schema.json` | 1.0 | diagnostics output, TTL, clearance |
| Evidence record | `evidence-record.schema.json` | 1.0 | registry evidence (D-007/D-008) |
| Policy verdict | `policy-verdict.schema.json` | 1.0 | every dispatch/lifecycle decision (I-1) |

## Validation

```bash
# runtime (in-package minimal validator, stdlib-only)
python -m delegate.contracts validate task.json --schema task
python -m delegate.contracts validate result.json --schema worker-result

# dev cross-check (CI only, third-party allowed as dev dependency)
python -m jsonschema -i task.json docs/contracts/task.schema.json
```

## Versioning

- Each document carries `schema_version` (const per major). Additive optional fields → minor bump in this table; any removal/semantic change → major bump + migration note here.
- Changelog: `1.0` (2026-12-09) initial RC set.

## Examples (minimal valid)

**task**
```json
{"schema_version":"1.0","task_id":"t_0123456789abcdef0123456789abcdef","title":"Add greeting module","category":"implementation","stages":[{"stage_id":"s_0123456789abcdef0123456789abcdef","index":0,"worker_requirements":{"category":"implementation"},"checks":[{"kind":"test","argv":["python","-m","pytest","-q"],"expect_exit":0}]}]}
```

**worker-result**
```json
{"schema_version":"1.0","run_id":"r_0123456789abcdef0123456789abcdef","adapter":"mock","status":"completed","claimed_done":true,"exit_code":0,"artifacts":[],"metrics":{"duration_s":1.2}}
```

**event**
```json
{"schema_version":"1.0","ts":"2026-12-09T12:00:00Z","type":"run.spawned","task_id":"t_0123456789abcdef0123456789abcdef","run_id":"r_0123456789abcdef0123456789abcdef","payload":{},"correlation":{"adapter":"mock","isolation_backend":"mock"}}
```

**capability-profile**
```json
{"schema_version":"1.0","profile_id":"p_0123456789abcdef0123456789abcdef","adapter":"mock","adapter_version":"1.0.0","fingerprint":"fp_" + "ab".repeat(32).slice(0,64),"captured_at":"2026-12-09T12:00:00Z","ttl_expires_at":"2026-12-16T12:00:00Z","verdict":"pass","security_clearance":{"unattended_ok":true}}
```
*(fingerprint literal in real files is a 64-hex string.)*

**evidence-record**
```json
{"schema_version":"1.0","evidence_id":"e_0123456789abcdef0123456789abcdef","claim":"OpenCode 1.19.6 emits JSONL events headlessly","label":"observed","source":{"type":"local_probe","date_accessed":"2026-12-09"},"confidence":"high"}
```

**policy-verdict**
```json
{"schema_version":"1.0","verdict_id":"v_0123456789abcdef0123456789abcdef","ts":"2026-12-09T12:00:00Z","action":"dispatch","decision":"deny","reason_codes":["isolation_unverified"],"subject":{"mode":"unattended_real","isolation_backend":"none"},"checks":[{"name":"isolation_verified","passed":false,"detail":"backend none not permitted for unattended_real"}]}
```
