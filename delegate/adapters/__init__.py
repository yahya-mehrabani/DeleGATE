"""Adapter registry. Import this package to populate all adapters."""

from .base import (  # noqa: F401
    AgentAdapter,
    DispatchDisabled,
    FlagManifest,
    TaskBrief,
    get,
    names,
    register,
)

# Import for side-effect registration. Manifest-only adapters are data;
# they are NOT auto-registered so policy's enabled set stays authoritative.
from . import mock as _mock  # noqa: F401,E402
from . import echo as _echo  # noqa: F401,E402
from . import opencode as _opencode  # noqa: F401,E402

__all__ = [
    "AgentAdapter",
    "DispatchDisabled",
    "FlagManifest",
    "TaskBrief",
    "get",
    "names",
    "register",
]
