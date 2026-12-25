"""Execution backends for the Agent Execution Kernel.

Backends are tiered. Only ``local-sim`` is guaranteed everywhere; container and microVM
backends are capability-detected and skip or fall back gracefully. ``BackendAvailability``
carries a status (available / unavailable / experimental), a reason, and setup
instructions so the doctor and CLI can explain what is and is not usable.
"""

from codetrials.kernel.backends.availability import (
    BackendAvailability,
    all_backend_availability,
    backend_availability,
)

__all__ = [
    "BackendAvailability",
    "all_backend_availability",
    "backend_availability",
]
