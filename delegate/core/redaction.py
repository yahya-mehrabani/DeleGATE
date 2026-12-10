"""Secret redaction — single choke point applied before any write (threat T-10, D-012)."""

from __future__ import annotations

import re

_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.DOTALL),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)bearer\s+[a-z0-9._\-]{8,}"),
    re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[=:]\s*\S+"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"),
]

REDACTED = "[REDACTED]"


def scrub(text: str) -> tuple[str, int]:
    """Return (redacted_text, findings_count). Conservative: over-match is acceptable."""
    findings = 0
    out = text
    for pat in _PATTERNS:
        out, n = pat.subn(REDACTED, out)
        findings += n
    return out, findings
