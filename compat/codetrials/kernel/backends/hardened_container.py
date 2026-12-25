"""Tier 2 hardened container backend.

Extends the local-container backend with the full hardening profile: drop all
capabilities, no-new-privileges, a read-only rootfs, a tmpfs workspace, a PID limit, and
an optional generated seccomp profile. Reuses the same container-config generator so there
is a single source of truth for hardening flags.
"""

from __future__ import annotations

from codetrials.kernel.backends.local_container import LocalContainerBackend


class HardenedContainerBackend(LocalContainerBackend):
    backend_id = "hardened-container"
    hardened = True
