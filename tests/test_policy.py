"""Policy service: fail-closed posture, isolation rules, flag blacklist (I-1, I-2, D-107)."""

import pytest

from delegate.policy import DispatchSubject, PolicyService


def make_subject(**overrides) -> DispatchSubject:
    base = dict(
        adapter="mock", mode="unattended_mock", isolation_backend="mock",
        isolation_verified=True, canaries_all_passed=True, verification_age_s=10.0,
        argv=["python3", "-c", "print('hi')"], forbidden_flags=(),
        attempt=1, attempt_limit=2, requested_time_s=100.0, max_time_s=86400.0,
        fingerprint="fp_" + "0" * 64,
    )
    base.update(overrides)
    return DispatchSubject(**base)


def test_allow_unattended_mock_with_verified_backend():
    verdict = PolicyService().evaluate_dispatch(make_subject())
    assert verdict.allowed, verdict.reason_codes


def test_deny_unattended_real_without_isolation():
    svc = PolicyService()
    verdict = svc.evaluate_dispatch(make_subject(mode="unattended_real", isolation_backend="none",
                                                 isolation_verified=False, canaries_all_passed=False,
                                                 verification_age_s=None))
    assert not verdict.allowed
    assert "isolation_backend_permitted" in verdict.reason_codes
    assert "isolation_verified" in verdict.reason_codes


def test_deny_unattended_real_with_mock_backend():
    verdict = PolicyService().evaluate_dispatch(make_subject(mode="unattended_real",
                                                             isolation_backend="mock"))
    assert not verdict.allowed
    assert "isolation_backend_permitted" in verdict.reason_codes


def test_deny_unattended_real_when_canaries_failed():
    verdict = PolicyService().evaluate_dispatch(make_subject(mode="unattended_real",
                                                             isolation_backend="userns",
                                                             isolation_verified=True,
                                                             canaries_all_passed=False,
                                                             verification_age_s=10.0))
    assert not verdict.allowed
    assert "isolation_verified" in verdict.reason_codes


def test_deny_unattended_real_when_verification_stale():
    verdict = PolicyService().evaluate_dispatch(make_subject(mode="unattended_real",
                                                             isolation_backend="userns",
                                                             verification_age_s=48 * 3600.0))
    assert not verdict.allowed
    assert "isolation_verification_fresh" in verdict.reason_codes


def test_blacklisted_flag_refused():
    verdict = PolicyService().evaluate_dispatch(make_subject(
        adapter="opencode", mode="interactive", isolation_backend="none",
        forbidden_flags=("--auto",),
        argv=["opencode", "run", "--format", "json", "--auto"]))
    assert not verdict.allowed
    assert "no_blacklisted_flags" in verdict.reason_codes


def test_unknown_adapter_refused():
    verdict = PolicyService().evaluate_dispatch(make_subject(adapter="superskynet"))
    assert not verdict.allowed
    assert "adapter_known" in verdict.reason_codes


def test_live_unverified_adapter_refused_by_enabled_set():
    verdict = PolicyService().evaluate_dispatch(make_subject(adapter="opencode",
                                                             mode="unattended_real",
                                                             isolation_backend="userns"))
    # opencode not in default enabled_adapters until owner authorization recorded
    assert not verdict.allowed
    assert "adapter_known" in verdict.reason_codes


def test_attempt_limit_enforced():
    verdict = PolicyService().evaluate_dispatch(make_subject(attempt=3, attempt_limit=2))
    assert not verdict.allowed
    assert "attempt_within_limit" in verdict.reason_codes


def test_budget_enforced():
    verdict = PolicyService().evaluate_dispatch(make_subject(requested_time_s=100000.0))
    assert not verdict.allowed
    assert "budget_within_limit" in verdict.reason_codes


def test_verdict_document_validates_against_contract():
    verdict = PolicyService().evaluate_dispatch(make_subject())
    doc = verdict.to_dict()  # validates inside to_dict
    assert doc["decision"] == "allow"


def test_fail_closed_unknown_mode():
    verdict = PolicyService().evaluate_dispatch(make_subject(mode="moonwalk"))
    assert not verdict.allowed
