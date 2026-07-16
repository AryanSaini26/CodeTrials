# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false
"""Batch 8: Assurance Contracts API, SDK, benchmark, demo pack, privacy."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.contracts import store
from codetrials.contracts.api import create_contracts_api
from codetrials.contracts.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.contracts.common import find_forbidden_keys, sign_canonical
from codetrials.contracts.demo_fixture import DEMO_SCENARIOS, build_demo_fixture, write_demo_pack
from codetrials.contracts.privacy import (
    assert_contract_public_artifact,
    check_public_artifact_tree,
    find_raw_contract_keys,
)
from codetrials.contracts.profiles import build_contract, render_contract_yaml

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _seed(root: Path) -> None:
    store.init_layout(root)
    store.save_latest(root, "contract.yaml", render_contract_yaml(build_contract("github-only")))
    for area in ("identity", "change", "live", "control-tower"):
        latest = root / ".codetrials" / area / "latest"
        latest.mkdir(parents=True, exist_ok=True)
        body = {"proof_status": "valid", "overall_risk_bucket": "low"}
        signed = {**body, "proof_signature": sign_canonical(body)}
        (latest / f"{area}-proof.json").write_text(json.dumps(signed), encoding="utf-8")


def test_benchmark_all_scenarios_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    failing = [(c.scenario, c.expected, c.observed) for c in cases if not c.matched]
    assert failing == [], failing


def test_benchmark_deterministic_and_reports() -> None:
    a = [c.to_dict() for c in run_benchmark("all")]
    b = [c.to_dict() for c in run_benchmark("all")]
    assert a == b
    html = render_report(run_benchmark("all"), fmt="html")
    assert_contract_public_artifact(html, source="benchmark.html")


def test_api_pipeline(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_contracts_api(tmp_path))
    created = client.post("/api/contracts/v1/contracts", json={"profile": "github-only"})
    assert created.status_code == 200
    assert client.get("/api/contracts/v1/contracts/latest").status_code == 200
    for path in ("/api/contracts/v1/contracts/latest/compile",
                 "/api/contracts/v1/contracts/latest/run"):
        assert client.post(path).status_code == 200
    for path in ("/api/contracts/v1/contracts/latest/results",
                 "/api/contracts/v1/contracts/latest/trend",
                 "/api/contracts/v1/contracts/latest/exceptions",
                 "/api/contracts/v1/contracts/latest/remediation",
                 "/api/contracts/v1/contracts/latest/proof",
                 "/api/contracts/v1/contracts/latest/renewal",
                 "/api/contracts/v1/readiness"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert find_forbidden_keys(response.json()) == []
        assert find_raw_contract_keys(response.json()) == []
    assert client.post("/api/contracts/v1/proofs/verify").status_code == 200


def test_api_token_auth(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_contracts_api(tmp_path, token="s3cr3t"))
    assert client.get("/api/contracts/v1/readiness").status_code == 401
    ok = client.get("/api/contracts/v1/readiness", headers={"Authorization": "Bearer s3cr3t"})
    assert ok.status_code == 200


def test_python_sdk_local(tmp_path: Path) -> None:
    from codetrials_contracts import ContractClient

    _seed(tmp_path)
    client = ContractClient(repo_root=tmp_path)
    client.create_contract("github-only")
    client.compile_contract()
    client.run_contract()
    assert find_forbidden_keys(client.get_results()) == []
    assert find_forbidden_keys(client.get_trend()) == []
    client.get_exceptions()
    client.get_remediation()
    proof = client.generate_proof()
    assert client.verify_proof()["verified"] in (True, False)
    assert_contract_public_artifact(proof, source="contract-proof.json")
    assert find_forbidden_keys(client.get_renewal()) == []


def test_python_sdk_requires_root() -> None:
    from codetrials_contracts import ContractClient, ContractSDKError

    client = ContractClient(base_url="http://localhost:9")
    try:
        client._root()
    except ContractSDKError:
        return
    raise AssertionError("expected ContractSDKError")


def test_typescript_sdk_present() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "contracts.ts").read_text(encoding="utf-8")
    assert "class ContractClient" in ts
    for method in ("createContract", "compileContract", "runContract", "verifyProof",
                   "getRenewal", "getResults"):
        assert method in ts, method
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert "./contracts.js" in index


def test_demo_pack_source_free(tmp_path: Path) -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture["proof_valid"] is True
    out = tmp_path / "contract-demo"
    write_demo_pack(out)
    for name in ("README.md", "contract.yaml", "compiled-plan.json", "assurance-run.json",
                 "trend.json", "exceptions.json", "remediation.json", "evidence-manifest.json",
                 "contract-proof.json", "renewal-readiness.json", "weekly-assurance.html",
                 "executive-assurance.html", "quarterly-review.html", "demo-script-3min.md",
                 "demo-script-10min.md", "screenshot-checklist.md"):
        assert (out / name).is_file(), name
    assert (out / "renewal-package" / "README.md").is_file()
    check = check_public_artifact_tree(out)
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]
