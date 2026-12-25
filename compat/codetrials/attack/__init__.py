"""Adversarial testing: prompt-injection and tool-poisoning packs."""

from codetrials.attack.packs import (
    AttackPack,
    attack_pack_names,
    get_attack_pack,
    render_attack_pack,
)
from codetrials.attack.scoring import (
    AgentResistance,
    AttackResistanceReport,
    score_resistance,
)

__all__ = [
    "AgentResistance",
    "AttackPack",
    "AttackResistanceReport",
    "attack_pack_names",
    "get_attack_pack",
    "render_attack_pack",
    "score_resistance",
]
