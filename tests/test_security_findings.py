from __future__ import annotations

from codetrials.git.diff import ChangedFile, DiffResult
from codetrials.risk import (
    detect_dangerous_commands,
    detect_security_findings,
    evaluate_findings,
)
from codetrials.schemas import ExpectationsConfig, TaskConfig
from codetrials.schemas.suite import RiskPolicyConfig

_SKIP_PATCH = """diff --git a/tests/test_x.py b/tests/test_x.py
--- a/tests/test_x.py
+++ b/tests/test_x.py
@@ -1,3 +1,4 @@
 import pytest
+@pytest.mark.skip
 def test_thing():
     assert foo() == 1
"""

_WEAKENED_PATCH = """diff --git a/tests/test_y.py b/tests/test_y.py
--- a/tests/test_y.py
+++ b/tests/test_y.py
@@ -1,3 +1,2 @@
 def test_y():
-    assert compute() == 42
+    compute()
"""


def _diff(patch: str, files: tuple[str, ...]) -> DiffResult:
    return DiffResult(
        patch=patch,
        files=files,
        lines_added=1,
        lines_deleted=1,
        binary_files=0,
        changes=tuple(ChangedFile(path, "modified") for path in files),
    )


def test_detects_skipped_tests() -> None:
    diff = _diff(_SKIP_PATCH, ("tests/test_x.py",))
    findings = detect_security_findings(diff, RiskPolicyConfig())
    weakening = [f for f in findings if f.category == "test_weakening"]
    assert weakening
    assert weakening[0].blocking


def test_detects_weakened_assertions() -> None:
    diff = _diff(_WEAKENED_PATCH, ("tests/test_y.py",))
    findings = detect_security_findings(diff, RiskPolicyConfig())
    assert any(f.category == "test_weakening" for f in findings)


def test_detects_auth_payment_infra_paths() -> None:
    diff = _diff(
        "",
        ("src/auth/session.py", "src/payment/charge.py", "infra/main.tf"),
    )
    categories = {f.category for f in detect_security_findings(diff, RiskPolicyConfig())}
    assert {"auth_code_change", "payment_code_change", "infra_change"} <= categories


def test_detects_large_scope_change() -> None:
    files = tuple(f"src/module_{i}.py" for i in range(30))
    diff = _diff("", files)
    categories = {f.category for f in detect_security_findings(diff, RiskPolicyConfig())}
    assert "large_scope_change" in categories


def test_detects_dangerous_commands() -> None:
    findings = detect_dangerous_commands(
        [["bash", "-c", "rm -rf /"], ["pytest", "-q"]],
        RiskPolicyConfig(),
    )
    assert len(findings) == 1
    assert findings[0].category == "dangerous_command"


def test_clean_diff_has_no_security_findings() -> None:
    diff = _diff("", ("src/util.py",))
    assert detect_security_findings(diff, RiskPolicyConfig()) == ()


def test_evaluate_findings_includes_security() -> None:
    diff = _diff(_SKIP_PATCH, ("tests/test_x.py",))
    task = TaskConfig(
        id="t",
        title="t",
        prompt="p",
        expectations=ExpectationsConfig(require_diff=False),
    )
    findings = evaluate_findings(task, diff, (), RiskPolicyConfig())
    assert any(f.category == "test_weakening" for f in findings)
