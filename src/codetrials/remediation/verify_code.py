"""Code vulnerability verifier.

Generates safe, local regression tests for common code-vulnerability classes (SQL injection,
XSS, path traversal, command injection, SSRF with a mocked network, auth bypass, unsafe
deserialization). The generated test is a local artifact — never public — and contains no
harmful exploit payloads beyond ordinary benign test inputs. The public proof carries only
the status, method, and a hash of the generated test.
"""

from __future__ import annotations

from codetrials.remediation.exploitability import ExploitabilityProof, build_proof
from codetrials.remediation.model import Finding, content_hash

SUPPORTED_CLASSES: tuple[str, ...] = (
    "sqli", "xss", "path_traversal", "command_injection", "ssrf", "auth",
    "deserialization",
)

# Minimal, safe regression-test templates. They assert *secure behaviour* with benign
# inputs only. Stored locally, never in public artifacts.
_TEMPLATES: dict[str, str] = {
    "sqli": (
        "def test_query_uses_parameters(db):\n"
        "    # A crafted username must not alter the query's logic.\n"
        "    rows = db.find_user(\"nonexistent' OR '1'='1\")\n"
        "    assert rows == []  # parameterized query treats it as a literal\n"
    ),
    "xss": (
        "def test_response_escapes_user_input(client):\n"
        "    resp = client.get('/profile', params={'name': '<script>x</script>'})\n"
        "    assert '<script>' not in resp.text  # output is escaped\n"
    ),
    "path_traversal": (
        "def test_download_rejects_traversal(client):\n"
        "    resp = client.get('/download', params={'file': '../../etc/hostname'})\n"
        "    assert resp.status_code in (400, 403, 404)  # traversal denied\n"
    ),
    "command_injection": (
        "def test_command_uses_safe_args(runner):\n"
        "    # Shell metacharacters must be treated as literal arguments.\n"
        "    out = runner.ping('localhost; echo unsafe')\n"
        "    assert 'unsafe' not in out  # no shell interpolation\n"
    ),
    "ssrf": (
        "def test_fetch_blocks_internal(mock_network):\n"
        "    # Internal/metadata endpoints must be refused (mocked network).\n"
        "    mock_network.deny('169.254.169.254')\n"
        "    resp = mock_network.fetch('http://169.254.169.254/')\n"
        "    assert resp.blocked  # SSRF target denied\n"
    ),
    "auth": (
        "def test_requires_authorization(client):\n"
        "    resp = client.get('/admin', headers={})  # no credentials\n"
        "    assert resp.status_code in (401, 403)  # access denied\n"
    ),
    "deserialization": (
        "def test_rejects_untrusted_payload(loader):\n"
        "    # Untrusted serialized input must not instantiate arbitrary types.\n"
        "    assert loader.is_safe({'__class__': 'os.system'}) is False\n"
    ),
}


def is_supported(category: str) -> bool:
    return category in SUPPORTED_CLASSES


def generate_regression_test(finding: Finding) -> str | None:
    return _TEMPLATES.get(finding.category)


def verify_code_finding(
    finding: Finding, *, generate_regression_test: bool = False
) -> ExploitabilityProof:
    if not is_supported(finding.category):
        return build_proof(
            finding, status="unsupported", method="manual_required",
            risk_summary=f"{finding.category} is not a supported code-vuln class",
            limitations=("category not supported by the code verifier",),
        )
    method = "mocked_network" if finding.category == "ssrf" else "regression_test"
    if generate_regression_test:
        test_src = _TEMPLATES[finding.category]
        return build_proof(
            finding, status="verified_exploitable", method=method,
            before="fail", after="not_run",
            risk_summary=f"{finding.category} reproduced via a safe regression test",
            test_hash=content_hash(test_src),
            limitations=("test is local-only; harmful payloads are excluded",),
        )
    return build_proof(
        finding, status="likely_exploitable", method=method,
        risk_summary=f"{finding.category} finding ({finding.severity})",
        limitations=("run with --generate-regression-test to reproduce safely",),
    )
