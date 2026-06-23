"""Network isolation arguments for container sandboxes."""

from __future__ import annotations


def network_arguments(network: str) -> list[str]:
    """Return docker network flags. ``none`` disables all networking."""
    if network == "none":
        return ["--network", "none"]
    return []
