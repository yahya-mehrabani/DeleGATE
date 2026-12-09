"""Contract validation: valid + invalid docs for all six schemas."""

import pytest

from delegate.contracts import SCHEMA_NAMES, load_schema, validate_doc

VALID = {
    "task": {
        "schema_version": "1.0",
        "task_id": "t_" + "a" * 32,
        "title": "Add greeting module",
        "category": "implementation",
        "stages": [{
            "stage_id": "s_" + "b" * 32, "index": 0,
            "worker_requirements": {"category": "implementation"},
            "checks": [{"kind": "test", "argv": ["python", "-m", "pytest", "-q"], "expect_exit": 0}],
        }],
    },
    "worker-result": {
        "schema_version": "1.0", "run_id": "r_" + "c" * 32, "adapter": "mock",
        "status": "completed", "claimed_done": True, "exit_code": 0,
        "summary": "done", "final": {}, "artifacts": [], "metrics": {"duration_s": 1.5},
    },
    "event": {
        "schema_version": "1.0", "ts": "2026-12-09T12:00:00Z", "type": "run.spawned",
        "task_id": "t_" + "d" * 32, "payload": {}, "correlation": {"adapter": "mock"},
    },
    "capability-profile": {
        "schema_version": "1.0", "profile_id": "p_" + "e" * 32, "adapter": "mock",
        "adapter_version": "1.0.0", "fingerprint": "fp_" + "0" * 64,
        "captured_at": "2026-12-09T12:00:00Z", "ttl_expires_at": "2026-12-16T12:00:00Z",
        "verdict": "pass", "security_clearance": {"unattended_ok": True},
    },
    "evidence-record": {
        "schema_version": "1.0", "evidence_id": "e_" + "f" * 32, "claim": "x works",
        "label": "observed", "source": {"type": "local_probe", "date_accessed": "2026-12-09"},
        "confidence": "high",
    },
    "policy-verdict": {
        "schema_version": "1.0", "verdict_id": "v_" + "1" * 32, "ts": "2026-12-09T12:00:00Z",
        "action": "dispatch", "decision": "deny", "reason_codes": ["isolation_verified"],
        "subject": {"mode": "unattended_real", "isolation_backend": "none"},
    },
}


def test_all_schemas_load():
    assert set(SCHEMA_NAMES) == set(VALID)


@pytest.mark.parametrize("name", sorted(VALID))
def test_valid_docs_pass(name):
    validate_doc(VALID[name], name)


@pytest.mark.parametrize("name", sorted(VALID))
def test_additional_properties_rejected(name):
    doc = {**VALID[name], "evil_extra": 1}
    with pytest.raises(Exception):
        validate_doc(doc, name)


def test_task_rejects_bad_ids_and_categories():
    bad = {**VALID["task"], "task_id": "wrong"}
    with pytest.raises(Exception):
        validate_doc(bad, "task")
    bad2 = {**VALID["task"], "category": "poetry"}
    with pytest.raises(Exception):
        validate_doc(bad2, "task")
    # missing required
    bad3 = {k: v for k, v in VALID["task"].items() if k != "stages"}
    with pytest.raises(Exception):
        validate_doc(bad3, "task")


def test_worker_result_rejects_bad_status_and_enum_failure():
    with pytest.raises(Exception):
        validate_doc({**VALID["worker-result"], "status": "vibes"}, "worker-result")
    with pytest.raises(Exception):
        validate_doc({**VALID["worker-result"], "artifacts": [{"kind": "file", "path": "x"}]},
                     "worker-result")  # missing sha256+bytes


def test_event_requires_iso_ts_and_valid_type():
    with pytest.raises(Exception):
        validate_doc({**VALID["event"], "ts": "yesterday"}, "event")
    with pytest.raises(Exception):
        validate_doc({**VALID["event"], "type": "NOT A TYPE"}, "event")


def test_policy_verdict_records_denials_with_checks():
    doc = {**VALID["policy-verdict"],
           "checks": [{"name": "isolation_verified", "passed": False, "detail": "no backend"}]}
    validate_doc(doc, "policy-verdict")
    with pytest.raises(Exception):
        validate_doc({**doc, "decision": "maybe"}, "policy-verdict")


def test_capability_profile_requires_fingerprint_format():
    with pytest.raises(Exception):
        validate_doc({**VALID["capability-profile"], "fingerprint": "abc"}, "capability-profile")


def test_evidence_labels_constrained():
    for bad in ("fact", "definitely_true", "probably"):
        with pytest.raises(Exception):
            validate_doc({**VALID["evidence-record"], "label": bad}, "evidence-record")
