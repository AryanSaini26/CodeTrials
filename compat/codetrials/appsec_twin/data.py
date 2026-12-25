"""Data model and object-ownership inference.

Models sensitive object types (user/account/order/payment/document/secret) and ownership
relationships from class/model definitions and field names. Categories are inferred
conservatively; anything ambiguous is ``unknown``. No raw source is copied into artifacts.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from codetrials.appsec_twin.model import (
    DataModel,
    ObjectType,
    Relationship,
)

_SKIP_DIRS = {".git", ".codetrials", "node_modules", ".venv", "__pycache__", "dist"}

_CATEGORY_KEYWORDS = (
    ("payment", ("payment", "charge", "invoice", "billing", "card")),
    ("order", ("order", "cart", "checkout")),
    ("account", ("account", "wallet", "subscription")),
    ("document", ("document", "file", "upload", "report")),
    ("secret", ("secret", "credential", "apikey", "token")),
    ("user", ("user", "customer", "member", "profile")),
)

# Python `class Foo(...)`, `class Foo:`; TS `interface Foo`, `class Foo`; Django models.
_CLASS_DEF = re.compile(
    r"(?:class|interface|type)\s+([A-Z][A-Za-z0-9_]*)", re.MULTILINE
)
_OWNER_FIELD = re.compile(
    r"(?im)\b(owner_id|user_id|owner|created_by|account_id)\b\s*[:=]"
)


def _category(name: str) -> str:
    lowered = name.lower()
    for category, keywords in _CATEGORY_KEYWORDS:
        if any(k in lowered for k in keywords):
            return category
    return "unknown"


def _sensitive(category: str) -> bool:
    return category in ("payment", "secret", "account", "document", "user")


def infer_data_model(repo_root: Path) -> DataModel:
    object_types: dict[str, ObjectType] = {}
    owner_categories: set[str] = set()
    for path in repo_root.rglob("*"):
        if any(part in _SKIP_DIRS for part in path.parts) or not path.is_file():
            continue
        if path.suffix.lower() not in (".py", ".ts", ".tsx", ".js", ".jsx"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:  # pragma: no cover - defensive
            continue
        for class_match in _CLASS_DEF.finditer(text):
            name = class_match.group(1)
            category = _category(name)
            if category == "unknown":
                continue
            block = text[class_match.start():class_match.start() + 600]
            owner_present = bool(_OWNER_FIELD.search(block))
            obj_id = f"obj_{hashlib.sha256(name.encode()).hexdigest()[:10]}"
            existing = object_types.get(obj_id)
            object_types[obj_id] = ObjectType(
                obj_id, category,
                owner_present or (existing.owner_field_present if existing else False),
                _sensitive(category),
            )
            if owner_present:
                owner_categories.add(category)

    relationships: list[Relationship] = []
    has_user = any(o.category == "user" for o in object_types.values())
    for obj in object_types.values():
        if obj.category in ("document", "order", "payment", "account") and obj.owner_field_present:
            relationships.append(Relationship("user", obj.category, "owns"))
    if has_user and not relationships:
        relationships.append(Relationship("user", "unknown", "unknown"))

    seed = "".join(sorted(object_types))
    model = DataModel(
        data_model_id=f"ctdata_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        object_types=tuple(object_types.values()),
        relationships=tuple(relationships),
    )
    model.validate()
    return model


def explain_data_model(model: DataModel) -> str:
    lines = [
        f"# Data model {model.data_model_id}",
        "",
        f"Object types: {len(model.object_types)}",
        "",
        "## Objects",
    ]
    for obj in model.object_types:
        lines.append(
            f"- {obj.object_type_id}: {obj.category} "
            f"(owner_field={'yes' if obj.owner_field_present else 'no'}, "
            f"sensitive={'yes' if obj.sensitive else 'no'})"
        )
    lines += ["", "## Relationships"]
    lines += [f"- {r.from_type} {r.relationship} {r.to_type}" for r in model.relationships] \
        or ["- none inferred"]
    lines.append("")
    return "\n".join(lines)
