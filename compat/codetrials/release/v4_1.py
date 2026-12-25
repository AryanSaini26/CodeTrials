"""v4.1 readiness for Continuous Assurance Contracts.

The checklist verifies that the v4.1 contracts layer is wired, source-free, and connected to the
existing v3.x/v4.0 proof/report/API/SDK/frontend surfaces. No background daemon runs; no live
external call runs during readiness; contracts never change a customer system. Checks are
deterministic and suitable for tests and release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.contracts.privacy import (
    assert_contract_public_artifact,
    check_public_artifact_tree,
)
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v4.1-assurance-contracts-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"contract: {name}", "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing")


def _contains_check(
    repo_root: Path, name: str, relative: str, needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    detail = (
        f"{relative} contains required markers" if ok
        else (f"{relative} missing {', '.join(missing)}" if path.is_file()
              else f"{relative} missing"))
    return ReadinessCheck(f"contract: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"contract: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"contract: {name}", "ok", detail)


_MODULES: tuple[str, ...] = (
    "__init__.py", "accountability.py", "adapters.py", "api.py", "benchmark_suite.py", "common.py",
    "compiler.py", "config.py", "conversion.py", "demo_fixture.py", "entitlement.py",
    "evaluator.py", "objectives.py", "privacy.py", "profiles.py", "proof.py", "reasons.py",
    "renewal.py", "reports.py", "run.py", "schema.py", "schedule.py", "store.py", "trend.py",
)

_TESTS: tuple[str, ...] = (
    "test_contracts_accountability.py", "test_contracts_commercial.py", "test_contracts_engine.py",
    "test_contracts_evidence.py", "test_contracts_foundation.py", "test_contracts_privacy.py",
    "test_contracts_productization.py", "test_contracts_proof.py", "test_contracts_run.py",
)

_DOCS: tuple[str, ...] = (
    "docs/engineering/v4.1-assurance-contracts-integration-map.md",
    "docs/architecture/continuous-assurance-contracts.md",
    "docs/architecture/assurance-objective-model.md",
    "docs/security/assurance-contract-privacy-boundaries.md",
    "docs/security/assurance-proof-model.md",
    "docs/sales/continuous-assurance-offer.md",
    "docs/demo/continuous-assurance-demo-script.md",
    "docs/engineering/v4.1-assurance-contracts-readiness.md",
)

_FRONTEND: tuple[str, ...] = (
    "frontend/lib/data/contracts.ts",
    "frontend/components/contracts/hero.tsx",
    "frontend/components/contracts/panels.tsx",
    "frontend/app/contracts/page.tsx",
    "frontend/tests/contracts.test.tsx",
)

_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_contracts/__init__.py",
    "sdk/typescript/src/contracts.ts",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("frontend checks (optional)", "run npm lint/typecheck/test/build + playwright before release"),
)


def v4_1_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v4.1 readiness checklist."""
    checks: list[ReadinessCheck] = []

    for module in _MODULES:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/contracts/{module}"))
    for test in _TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))
    for path in _DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    for path in _FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))
    for path in _SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "release module", "compat/codetrials/release/v4_1.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v4_1_app", "v4.1 readiness")),
        _contains_check(repo_root, "contract CLI groups", "compat/codetrials/cli.py",
                        ("contract_app", "contract_benchmark_app", "entitlement_app")),
        _contains_check(repo_root, "config safety invariants",
                        "compat/codetrials/contracts/config.py",
                        ("allow_background_daemon", "allow_live_delivery")),
        _contains_check(repo_root, "privacy tree scanner", "compat/codetrials/contracts/privacy.py",
                        ("check_public_artifact_tree", "assert_contract_public_artifact")),
        _contains_check(repo_root, "API endpoints", "compat/codetrials/contracts/api.py",
                        ("/api/contracts/v1/contracts", "/api/contracts/v1/proofs/verify")),
        _contains_check(repo_root, "dashboard registration", "compat/codetrials/dashboard/app.py",
                        ("register_contracts_api",)),
        _contains_check(repo_root, "standalone verifier", "compat/codetrials/external_verify.py",
                        ("_verify_contract_proof", "codetrials-assurance-contract-proof")),
        _contains_check(repo_root, "TypeScript SDK export", "sdk/typescript/src/index.ts",
                        ("./contracts.js",)),
        _contains_check(repo_root, "README", "README.md",
                        ("Continuous Assurance", "codetrials contract")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Continuous Assurance", "Assurance Contract")),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("benchmark suite", _benchmark_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
        _call_check("deterministic run and offline proof", _run_and_proof_check),
    ))
    checks.extend(
        ReadinessCheck(f"contract: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS)
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "contract: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("contract: release check", "fail", f"could not run: {error}")


def _benchmark_check() -> str:
    from codetrials.contracts.benchmark_suite import BENCHMARK_SCENARIOS, run_benchmark

    cases = run_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"assurance benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return f"deterministic assurance benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}"


def _demo_pack_privacy_check() -> str:
    from codetrials.contracts.demo_fixture import build_demo_fixture, write_demo_pack

    fixture = build_demo_fixture("continuous-assurance-default")
    if not fixture["proof_valid"]:
        raise ValueError("contract demo fixture did not produce a valid proof")
    with tempfile.TemporaryDirectory(prefix="codetrials-contract-readiness-") as tmp:
        out = Path(tmp) / "contract-demo"
        write_demo_pack(out, scenario="continuous-assurance-default")
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "contract demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {"schema_version": "1.0", "contract_status": "healthy", "artifact_hash": "abc123"}
    assert_contract_public_artifact(safe, source="v4.1-readiness.json")
    try:
        assert_contract_public_artifact(
            {"schema_version": "1.0", "repo_name": "org/private"}, source="private-contract.json")
    except ValueError:
        return "public artifact guard rejects raw source/identifiers"
    raise ValueError("raw identifier was not rejected")


def _run_and_proof_check() -> str:
    import json as _json
    from tempfile import TemporaryDirectory

    from codetrials.contracts.common import sign_canonical
    from codetrials.contracts.profiles import build_contract
    from codetrials.contracts.proof import build_manifest, build_proof, verify_proof
    from codetrials.contracts.run import run_contract

    with TemporaryDirectory(prefix="codetrials-contract-readiness-run-") as tmp:
        root = Path(tmp)
        for area in ("identity", "change", "live", "control-tower"):
            latest = root / ".codetrials" / area / "latest"
            latest.mkdir(parents=True, exist_ok=True)
            body = {"proof_status": "valid", "overall_risk_bucket": "low"}
            signed = {**body, "proof_signature": sign_canonical(body)}
            (latest / f"{area}-proof.json").write_text(_json.dumps(signed), encoding="utf-8")
        contract = build_contract("github-only")
        a = run_contract(root, contract)["result_hash"]
        b = run_contract(root, contract)["result_hash"]
        if a != b:
            raise ValueError("assurance run is not idempotent")
        proof = build_proof(build_manifest(run=run_contract(root, contract)))
        if not verify_proof(proof):
            raise ValueError("assurance proof did not verify")
        proof["proof_signature"] = "0" * 64
        if verify_proof(proof):
            raise ValueError("tampered proof verified")
    return "assurance run is idempotent and the proof verifies (tamper fails)"


def v4_1_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v4_1_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v4_1_readiness_summary(checks)
    lines = [
        "# CodeTrials v4.1 readiness (Continuous Assurance Contracts)",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | {check.detail.replace('|', '/')} |")
    lines.extend((
        "",
        "Readiness reports are source-free: file presence, public-safe categories, hashes, reason "
        "codes, deterministic benchmark status, demo-pack privacy status, and release-check status "
        "only. No background daemon runs; no live external call runs during readiness; contracts "
        "never change a customer system.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v4_1_readiness_summary(checks)
    payload = {
        "milestone": "v4.1",
        "name": "Continuous Assurance Contracts",
        "summary": summary,
        "checks": [
            {"name": check.name, "status": check.status,
             "required": not _is_optional(check), "detail": check.detail}
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no source, identities, repo/branch/org names, URLs, "
            "emails, usernames, secrets, tokens, or raw scanner payloads"
        ),
    }
    assert_contract_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v4_1_readiness_markdown(checks)
    assert_contract_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td><td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td></tr>"
        for check in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.1 Continuous Assurance readiness</title></head><body>"
        "<h1>CodeTrials v4.1 readiness</h1>"
        "<p>Continuous Assurance Contracts</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
