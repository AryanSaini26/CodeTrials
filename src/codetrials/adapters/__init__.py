"""Agent adapter SDK: write, register, and discover custom agent adapters."""

from codetrials.adapters.registry import (
    AdapterFactory,
    build_agent,
    get_adapter_factory,
    register_adapter,
    registered_adapters,
    unregister_adapter,
)
from codetrials.adapters.scaffold import adapter_class_name, render_adapter_template
from codetrials.adapters.sdk import BaseAgentAdapter

__all__ = [
    "AdapterFactory",
    "BaseAgentAdapter",
    "adapter_class_name",
    "build_agent",
    "get_adapter_factory",
    "register_adapter",
    "registered_adapters",
    "render_adapter_template",
    "unregister_adapter",
]
