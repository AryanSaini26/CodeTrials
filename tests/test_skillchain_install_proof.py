# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 18: install proof."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.install import plan_install
from codetrials.skillchain.install_proof import (
    build_install_proof,
    install_proof_from_dict,
    verify_install_proof,
)
from tests.skillchain_fixtures import playbook_package


def test_install_proof_verifies(tmp_path: Path) -> None:
    package = playbook_package()
    plan = plan_install(package, tmp_path)
    proof = build_install_proof(package=package.public_metadata(),
                                install_plan=plan.to_dict(), decision="package_installed")
    assert verify_install_proof(proof)
    assert install_proof_from_dict(proof.to_dict()).proof_id == proof.proof_id
    assert find_forbidden_keys(proof.to_dict()) == []


def test_tampered_plan_fails(tmp_path: Path) -> None:
    package = playbook_package()
    plan = plan_install(package, tmp_path)
    proof = build_install_proof(package=package.public_metadata(),
                                install_plan=plan.to_dict())
    tampered = replace(proof, install_plan_hash="deadbeef")
    assert not verify_install_proof(tampered)
