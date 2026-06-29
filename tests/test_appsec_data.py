"""Tests for the data/object-ownership model (Phase 6). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.data import explain_data_model, infer_data_model
from codetrials.appsec_twin.model import data_model_from_dict

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def test_user_object_detected() -> None:
    model = infer_data_model(_FIX / "fastapi-app")
    model.validate()
    categories = {o.category for o in model.object_types}
    assert "user" in categories
    assert "document" in categories
    assert "payment" in categories


def test_owned_object_has_owner_field() -> None:
    model = infer_data_model(_FIX / "fastapi-app")
    documents = [o for o in model.object_types if o.category == "document"]
    assert documents and documents[0].owner_field_present


def test_ownership_relationship_inferred() -> None:
    model = infer_data_model(_FIX / "fastapi-app")
    assert any(r.relationship == "owns" and r.to_type == "document" for r in model.relationships)


def test_unknown_class_not_categorized() -> None:
    model = infer_data_model(_FIX / "fastapi-app")
    # WidgetThing should not appear (category unknown is skipped).
    assert all(o.category != "unknown" for o in model.object_types)


def test_sensitive_flag() -> None:
    model = infer_data_model(_FIX / "fastapi-app")
    payment = [o for o in model.object_types if o.category == "payment"]
    assert payment and payment[0].sensitive


def test_explain_and_roundtrip() -> None:
    model = infer_data_model(_FIX / "fastapi-app")
    assert "Data model" in explain_data_model(model)
    assert data_model_from_dict(model.to_dict()).to_dict() == model.to_dict()


def test_no_raw_class_names_leak_paths() -> None:
    model = infer_data_model(_FIX / "fastapi-app")
    assert "models.py" not in str(model.to_dict())
