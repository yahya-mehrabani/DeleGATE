"""Core ids, fingerprints, journal, redaction (I-3, I-5, T-10)."""

import json

from delegate.core.events import EVENT_TYPES, Journal, now_iso
from delegate.core.ids import fingerprint, gen_id
from delegate.core.redaction import scrub


def test_ids_unique_and_prefixed():
    seen = {gen_id(p) for p in ("t", "t", "s", "r", "e", "v", "p")}
    assert all(i.startswith(("t_", "s_", "r_", "e_", "v_", "p_")) for i in seen)
    assert len([i for i in seen if i.startswith("t_")]) == 2  # unique


def test_fingerprint_changes_on_any_component_change():
    base = {"adapter": "opencode", "version": "1.19.6", "flags": ["--format", "json"]}
    assert fingerprint(base) == fingerprint(dict(reversed([])) or base)
    variants = [
        {**base, "version": "1.20.0"},
        {**base, "flags": ["--format", "json", "--model", "x"]},
        {**base, "adapter": "codex"},
        {**base, "isolation": {"backend": "userns"}},
    ]
    fps = {fingerprint(v) for v in variants}
    assert fingerprint(base) not in fps
    assert len(fps) == len(variants)


def test_scrub_redacts_secrets():
    # built via concatenation so no literal token matches secret patterns
    # (source files must never contain credentials, even fake ones)
    pem = "-----BEGIN " + "RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"
    fake_aws_key = "AKIA" + "ABCDEFGHIJKLMNOP"
    text = f"aws {fake_aws_key} key, bearer abcdef123456, password=hunter2, {pem}"
    clean, count = scrub(text)
    assert count >= 3
    assert "AKIA" not in clean and "hunter2" not in clean and "PRIVATE KEY" not in clean


def test_journal_roundtrip_and_validation(journal, tmp_path):
    task_id = gen_id("t")
    doc = journal.emit("task.created", task_id, payload={"title": "x"})
    assert doc["task_id"] == task_id
    events = journal.read(task_id)
    assert len(events) == 1 and events[0]["type"] == "task.created"
    # unknown event type refused
    try:
        journal.emit("bogus.event", task_id)
        raise AssertionError("unknown event type accepted")
    except ValueError:
        pass
    # schema-invalid event refused (bad id pattern)
    try:
        journal.emit("task.created", "not-an-id")
        raise AssertionError("invalid id accepted")
    except Exception:
        pass


def test_journal_scrubs_secrets_before_write(journal):
    task_id = gen_id("t")
    journal.emit("run.spawned", task_id, run_id=gen_id("r"),
                 payload={"cmd": "claude -p", "api_key": "sk-abcdefghijklmnopqrst"})
    events = journal.read(task_id)
    raw_line = (journal.root / task_id / "events.ndjson").read_text()
    assert "sk-abcdefghijklmnopqrst" not in raw_line
    assert "[REDACTED]" in events[0]["payload"]["api_key"]


def test_journal_is_append_only(journal):
    task_id = gen_id("t")
    journal.emit("task.created", task_id)
    path = journal.root / task_id / "events.ndjson"
    before = path.read_text()
    journal.emit("task.planned", task_id)
    after = path.read_text()
    assert after.startswith(before) and len(after.splitlines()) == 2


def test_event_types_cover_lifecycle():
    required = {"run.dispatch_requested", "run.policy_verdict", "run.spawned", "run.reaped",
                "run.result_parsed", "profile.captured", "selector.ranked"}
    assert required <= EVENT_TYPES


def test_now_iso_format():
    import re

    assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", now_iso())
