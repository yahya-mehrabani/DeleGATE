"""Candidate selection: manual pins first, transparent deterministic rules (D-009, D-110).

Eligibility (operational, per charter 9 + D-109):
  1. adapter is known AND enabled (policy's enabled_adapters)
  2. a capability profile exists for the adapter AND is current (not stale)
  3. for unattended tasks: profile clearance.unattended_ok is True
Ranking: pins first (task order), then profile verdict (pass > pass_with_limitations),
then deterministic adapter preference order. Every decision carries an explainable
trace; nothing here can grant permissions or override policy (D-006).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from delegate.registry import Registry


@dataclass
class Candidate:
    adapter: str
    eligible: bool
    reasons: list[str] = field(default_factory=list)
    rank: int | None = None
    verdict: str | None = None
    pinned: bool = False


class Selector:
    def __init__(self, registry: Registry, policy_config: dict | None = None,
                 preference_order: tuple[str, ...] = ("mock", "echo", "opencode")):
        self.registry = registry
        self.policy_config = policy_config or {}
        self.preference_order = preference_order
        self.enabled = set(self.policy_config.get("enabled_adapters",
                                                  ["mock", "echo", "opencode"]))

    def rank(self, task, stage, unattended: bool | None = None) -> dict:
        if unattended is None:
            unattended = bool(task.unattended)
        trace: list[Candidate] = []
        pin_order = [p["adapter"] for p in task.pins]

        for adapter in self.preference_order:
            reasons: list[str] = []
            if adapter not in self.enabled:
                reasons.append("adapter disabled by policy config")
            # registry.clearance requires an exact fingerprint; adapters may have
            # multiple fingerprints. Eligibility uses the LATEST current profile.
            profile = self._latest_current_profile(adapter)
            if profile is None:
                reasons.append("no current capability profile (not tested or expired)")
                verdict = None
            else:
                verdict = profile["verdict"]
                if verdict == "fail":
                    reasons.append(f"profile verdict={verdict}")
                elif unattended and not profile["security_clearance"].get("unattended_ok"):
                    reasons.append("profile not cleared for unattended dispatch: "
                                   + "; ".join(profile["security_clearance"].get("reasons", []))[:160])
            eligible = not reasons
            trace.append(Candidate(adapter=adapter, eligible=eligible, reasons=reasons,
                                   verdict=verdict, pinned=adapter in pin_order))

        # deterministic ranking: pinned+eligible first (task pin order), then
        # eligible by verdict quality, then preference order; ineligible last
        def key(c: Candidate):
            verdict_rank = {"pass": 0, "pass_with_limitations": 1}.get(c.verdict or "", 2)
            if c.pinned and c.eligible:
                return (0, pin_order.index(c.adapter), verdict_rank)
            if c.eligible:
                return (1, verdict_rank, self.preference_order.index(c.adapter))
            return (2, self.preference_order.index(c.adapter), 0)

        ranked = sorted(trace, key=key)
        for i, c in enumerate(ranked):
            c.rank = i
        chosen = ranked[0] if ranked and ranked[0].eligible else None
        return {
            "ranked": [
                {"adapter": c.adapter, "eligible": c.eligible, "rank": c.rank,
                 "pinned": c.pinned, "verdict": c.verdict,
                 "reasons": c.reasons} for c in ranked],
            "chosen": chosen.adapter if chosen else None,
            "pin_used": bool(ranked and ranked[0].pinned and ranked[0].eligible),
            "unattended": unattended,
        }

    def _latest_current_profile(self, adapter: str) -> dict | None:
        profiles = self.registry.profiles_for(adapter)
        if not profiles:
            return None
        latest = max(profiles, key=lambda d: d["captured_at"])
        if not self.registry.is_current(latest):
            return None
        return latest
