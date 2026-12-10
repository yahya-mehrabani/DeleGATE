"""Capability/evidence registry with fingerprints, TTL, invalidation (D-109, I-5)."""

from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

from delegate.contracts import validate_doc
from delegate.core.ids import fingerprint, gen_id

DEFAULT_SECURITY_TTL_S = 24 * 3600
DEFAULT_SMOKE_TTL_S = 7 * 24 * 3600


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(ts: str) -> _dt.datetime:
    return _dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)


class Registry:
    def __init__(self, root: Path):
        self.root = Path(root)
        (self.root / "profiles").mkdir(parents=True, exist_ok=True)
        (self.root / "evidence").mkdir(parents=True, exist_ok=True)

    # ---- fingerprints ---------------------------------------------------
    @staticmethod
    def compute_fingerprint(adapter: str, adapter_version: str, flags: list[str],
                            isolation_backend: str, isolation_params: dict,
                            workspace_mode: str, model: str | None = None,
                            effort: str | None = None) -> str:
        return fingerprint({
            "adapter": adapter, "version": adapter_version, "flags": sorted(flags),
            "isolation": {"backend": isolation_backend, "params": isolation_params},
            "workspace_mode": workspace_mode, "model": model, "effort": effort,
        })

    # ---- profiles -------------------------------------------------------
    def add_profile(self, profile: dict) -> dict:
        validate_doc(profile, "capability-profile")
        path = self.root / "profiles" / f"{profile['profile_id']}.json"
        path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
        return profile

    def profiles_for(self, adapter: str, fingerprint: str | None = None) -> list[dict]:
        out = []
        for path in sorted((self.root / "profiles").glob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            if doc.get("adapter") != adapter:
                continue
            if fingerprint is not None and doc.get("fingerprint") != fingerprint:
                continue
            out.append(doc)
        return out

    def latest_profile(self, adapter: str, fingerprint: str) -> dict | None:
        docs = self.profiles_for(adapter, fingerprint)
        if not docs:
            return None
        return max(docs, key=lambda d: d["captured_at"])

    def is_current(self, profile: dict, ttl_s: int = DEFAULT_SECURITY_TTL_S) -> bool:
        captured = _parse(profile["captured_at"])
        expires = profile.get("ttl_expires_at")
        if expires:
            return _parse(expires) > _dt.datetime.now(_dt.timezone.utc)
        return (_dt.datetime.now(_dt.timezone.utc) - captured).total_seconds() < ttl_s

    def clearance(self, adapter: str, fingerprint: str) -> dict:
        """Unattended-real clearance verdict for an exact fingerprint."""
        profile = self.latest_profile(adapter, fingerprint)
        if profile is None:
            return {"unattended_ok": False, "reasons": ["no profile for fingerprint"]}
        if not self.is_current(profile):
            return {"unattended_ok": False,
                    "reasons": [f"profile stale (captured {profile['captured_at']}, "
                                f"expires {profile.get('ttl_expires_at')})"]}
        clearance = profile.get("security_clearance", {"unattended_ok": False})
        return {
            "unattended_ok": bool(clearance.get("unattended_ok")),
            "reasons": clearance.get("reasons", []),
            "profile_id": profile["profile_id"],
        }

    def invalidate_fingerprint(self, fingerprint: str, reason: str, journal=None) -> int:
        """Mark every profile bound to this fingerprint stale (never delete)."""
        count = 0
        for path in sorted((self.root / "profiles").glob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            if doc.get("fingerprint") == fingerprint:
                doc["verdict"] = "not_tested"
                doc["ttl_expires_at"] = "1970-01-01T00:00:00Z"
                doc["notes"] = (doc.get("notes", "") + f" | invalidated: {reason}")[:5000]
                path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
                count += 1
        return count

    # ---- evidence -------------------------------------------------------
    def add_evidence(self, claim: str, label: str, source: dict,
                     confidence: str = "medium", fingerprint_refs: list[str] | None = None,
                     version_or_commit: str = "", notes: str = "") -> dict:
        doc = {
            "schema_version": "1.0",
            "evidence_id": gen_id("e"),
            "claim": claim,
            "label": label,
            "source": source,
            "confidence": confidence,
            "fingerprint_refs": fingerprint_refs or [],
            "version_or_commit": version_or_commit,
            "notes": notes,
        }
        validate_doc(doc, "evidence-record")
        path = self.root / "evidence" / f"{doc['evidence_id']}.json"
        path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
        return doc

    def evidence(self) -> list[dict]:
        return [json.loads(p.read_text(encoding="utf-8"))
                for p in sorted((self.root / "evidence").glob("*.json"))]
