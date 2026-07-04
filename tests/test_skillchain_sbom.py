# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 9: Skill-BOM."""

from __future__ import annotations

from dataclasses import replace

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.sbom import generate_sbom, sbom_from_dict, verify_sbom
from tests.skillchain_fixtures import playbook_package


def test_sbom_verifies() -> None:
    package = playbook_package()
    bom = generate_sbom(package)
    assert verify_sbom(bom, package)["verified"]
    assert sbom_from_dict(bom.to_dict()).bom_id == bom.bom_id
    assert find_forbidden_keys(bom.to_dict()) == []


def test_tampered_content_fails() -> None:
    package = playbook_package()
    bom = generate_sbom(package)
    tampered = replace(package, content={"playbook.yaml": package.content["playbook.yaml"] + "x"})
    assert not verify_sbom(bom, tampered)["verified"]
