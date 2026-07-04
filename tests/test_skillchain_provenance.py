# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 14: provenance and signing."""

from __future__ import annotations

from dataclasses import replace

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.provenance import (
    generate_provenance,
    sign_package,
    verify_package,
)
from tests.skillchain_fixtures import playbook_package


def test_sign_and_verify() -> None:
    package = playbook_package()
    signature = sign_package(package)
    assert verify_package(package, signature)["verified"]
    assert find_forbidden_keys(generate_provenance(package).to_dict()) == []


def test_tampered_package_fails() -> None:
    package = playbook_package()
    signature = sign_package(package)
    tampered = replace(package, content={"playbook.yaml": package.content["playbook.yaml"] + "x"})
    assert not verify_package(tampered, signature)["verified"]


def test_require_provenance() -> None:
    package = playbook_package()
    signature = sign_package(package)
    result = verify_package(package, signature, require_provenance=True)
    assert "SKILLCHAIN_PROVENANCE_MISSING" in list(result["reason_codes"])  # type: ignore[call-overload]
