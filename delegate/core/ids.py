"""Identity generation and configuration fingerprints (domain-model I-5, D-109)."""

from __future__ import annotations

import hashlib
import json
import uuid


def gen_id(prefix: str) -> str:
    """Generate `<prefix>_<32hex>` id (task/stage/run/evidence/profile/verdict)."""
    return f"{prefix}_{uuid.uuid4().hex}"


def fingerprint(components: dict) -> str:
    """Deterministic configuration fingerprint.

    Any change to adapter version, flags, isolation backend/params, workspace
    mode, model or effort yields a different fingerprint (domain-model I-5).
    """
    canonical = json.dumps(components, sort_keys=True, separators=(",", ":"), default=str)
    return "fp_" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()
