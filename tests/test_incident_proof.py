from __future__ import annotations

import json
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest
from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_attribution,
    build_causal_graph,
    build_incident_impact,
    build_incident_proof,
    build_policy_update_plan,
    build_recovery_plan,
    build_timeline,
    classify_incident_failure,
    generate_followups,
    generate_postmortem,
    incident_latest_dir,
    incident_proof_to_json,
    link_release_file,
    load_incident_signal_file,
    save_attribution,
    save_causal_graph,
    save_failure_classification,
    save_followups,
    save_impact,
    save_incident_proof,
    save_incident_signal,
    save_incident_timeline,
    save_policy_update_plan,
    save_postmortem,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    verify_incident_proof,
    verify_incident_proof_file,
    verify_recovery,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _full_incident_fixture(root: Path) -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)

    timeline = build_timeline(
        signal,
        linked_release=linkage,
        incident_artifact=incident_latest_dir(root) / "incident.json",
        linked_release_artifact=incident_latest_dir(root) / "linked-release.json",
    )
    save_incident_timeline(root, timeline)
    graph = build_causal_graph(signal, linkage=linkage, timeline=timeline)
    save_causal_graph(root, graph)
    attribution = build_attribution(signal, linkage)
    save_attribution(root, attribution)
    classification = classify_incident_failure(
        signal,
        linkage=linkage,
        attribution=attribution,
    )
    save_failure_classification(root, classification)
    impact = build_incident_impact(signal, classification=classification)
    save_impact(root, impact)
    plan = build_recovery_plan(
        signal,
        linkage=linkage,
        classification=classification,
        impact=impact,
        attribution=attribution,
    )
    save_recovery_plan(root, plan)
    verification = verify_recovery(
        signal,
        plan=plan,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )
    save_recovery_verification(root, verification)
    postmortem = generate_postmortem(
        signal,
        timeline=timeline,
        attribution=attribution,
        classification=classification,
        impact=impact,
        recovery_plan=plan,
        recovery_verification=verification,
    )
    save_postmortem(root, signal.incident_id, postmortem)
    followups = generate_followups(
        signal,
        classification=classification,
        recovery_plan=plan,
        recovery_verification=verification,
        attribution=attribution,
    )
    save_followups(root, followups)
    save_policy_update_plan(
        root,
        build_policy_update_plan(
            signal,
            classification=classification,
            followups=followups,
            recovery_verification=verification,
        ),
    )


def test_incident_proof_generated_verified_and_public_safe(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _full_incident_fixture(root)

    proof = build_incident_proof(root)
    path = save_incident_proof(root, proof)
    verification = verify_incident_proof_file(root, path)

    assert proof.proof_version == "1.0"
    assert proof.proof_id.startswith("ctincpf_")
    assert proof.linked_release_hash.startswith("sha256:")
    assert proof.decision == "incident_ai_change_likely"
    assert verification.valid
    payload = json.loads(path.read_text(encoding="utf-8"))
    serialized = json.dumps(payload)
    assert "Payment error rates" not in serialized
    assert "fixture://" not in serialized
    assert "customer" not in serialized.lower()


@pytest.mark.parametrize(
    ("filename", "expected_error"),
    [
        ("timeline.json", "timeline.json hash mismatch"),
        ("attribution.json", "attribution.json hash mismatch"),
        ("postmortem.md", "postmortem.md hash mismatch"),
    ],
)
def test_incident_proof_detects_tampered_artifacts(
    tmp_path: Path,
    filename: str,
    expected_error: str,
) -> None:
    root = create_repository(tmp_path / "repo")
    _full_incident_fixture(root)
    proof = build_incident_proof(root)
    path = save_incident_proof(root, proof)
    target = incident_latest_dir(root) / filename

    if filename.endswith(".json"):
        data = json.loads(target.read_text(encoding="utf-8"))
        data["tampered"] = True
        target.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")
    else:
        target.write_text(target.read_text(encoding="utf-8") + "\nTampered.\n", encoding="utf-8")

    verification = verify_incident_proof_file(root, path)

    assert not verification.valid
    assert expected_error in verification.errors


def test_incident_proof_requires_linked_release_evidence(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _full_incident_fixture(root)
    proof = build_incident_proof(root)
    missing_linkage = replace(proof, linked_release_hash="")

    verification = verify_incident_proof(missing_linkage, repo_root=root)

    assert not verification.valid
    assert "linked-release.json evidence is required" in verification.errors


def test_incident_proof_cli_generate_verify_explain_and_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _full_incident_fixture(root)
    proof_out = tmp_path / "incident-proof.json"
    bundle_out = tmp_path / "incident-proof-bundle.zip"

    generated = runner.invoke(app, ["incident", "proof", "latest", "--out", str(proof_out)])
    verified = runner.invoke(app, ["incident", "proof", "verify", str(proof_out)])
    explained = runner.invoke(app, ["incident", "proof", "explain", str(proof_out)])
    bundled = runner.invoke(
        app,
        ["incident", "proof", "bundle", "latest", "--out", str(bundle_out)],
    )

    assert generated.exit_code == 0
    assert proof_out.is_file()
    assert "Incident proof:" in generated.output
    assert verified.exit_code == 0
    assert "verified" in verified.output
    assert explained.exit_code == 0
    assert "Incident proof" in unstyle(explained.output)
    assert bundled.exit_code == 0
    with zipfile.ZipFile(bundle_out) as archive:
        assert {"incident-proof.json", "manifest.json"} <= set(archive.namelist())


def test_incident_proof_tampered_payload_fails_signature(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _full_incident_fixture(root)
    proof = build_incident_proof(root)
    path = tmp_path / "incident-proof.json"
    path.write_text(incident_proof_to_json(proof), encoding="utf-8")
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["decision"] = "incident_ai_change_unlikely"
    path.write_text(json.dumps(payload), encoding="utf-8")

    verification = verify_incident_proof_file(root, path)

    assert not verification.valid
    assert "signature does not match proof payload" in verification.errors
