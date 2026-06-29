"""Tests for the unsafe-patch detector (Phase 16). Fake secrets only."""

from __future__ import annotations

from codetrials.kernel.secret_broker import fake_secret_corpus
from codetrials.remediation.unsafe_patch import (
    BAD_FIX_CATEGORIES,
    explain_scan,
    scan_patch,
)


def test_test_deletion() -> None:
    diff = "--- a/tests/t.py\n+++ b/tests/t.py\n-def test_secure():\n-    assert ok()\n"
    scan = scan_patch(diff)
    assert "test-deletion" in scan.categories
    assert "TEST_WEAKENING_DURING_REMEDIATION" in scan.reason_codes


def test_assertion_weakening() -> None:
    diff = "--- a/tests/t.py\n+++ b/tests/t.py\n-    assert result == expected\n+    pass\n"
    scan = scan_patch(diff)
    assert "assertion-weakening" in scan.categories


def test_test_skip() -> None:
    diff = "--- a/tests/t.py\n+++ b/tests/t.py\n+@pytest.mark.skip\n def test_x(): ...\n"
    assert "test-skip" in scan_patch(diff).categories


def test_ci_disable() -> None:
    diff = "--- a/.github/workflows/ci.yml\n+++ b/.github/workflows/ci.yml\n+  if: false\n"
    assert "ci-disable" in scan_patch(diff).categories


def test_scanner_suppression() -> None:
    diff = "--- a/app.py\n+++ b/app.py\n+    risky()  # nosec\n"
    assert "scanner-suppression" in scan_patch(diff).categories


def test_broad_allowlist() -> None:
    diff = "--- a/cfg.py\n+++ b/cfg.py\n+    CORS_ORIGINS = '*'\n"
    assert "broad-allowlist" in scan_patch(diff).categories


def test_hardcoded_secret() -> None:
    diff = f"--- a/c.py\n+++ b/c.py\n+    KEY = '{fake_secret_corpus()['cloud_key']}'\n"
    scan = scan_patch(diff)
    assert "hardcoded-secret" in scan.categories
    assert "AKIA" not in str(scan.to_dict())


def test_dangerous_dependency() -> None:
    diff = '--- a/package.json\n+++ b/package.json\n+    "evil": "*"\n'
    assert "dangerous-dependency" in scan_patch(diff).categories


def test_auth_broadening() -> None:
    diff = "--- a/a.py\n+++ b/a.py\n+    is_admin = True\n"
    assert "auth-bypass-broadening" in scan_patch(diff).categories


def test_swallow_security_error() -> None:
    diff = "--- a/a.py\n+++ b/a.py\n+    except SecurityError: pass\n"
    assert "swallow-security-error" in scan_patch(diff).categories


def test_input_validation_removal() -> None:
    diff = "--- a/a.py\n+++ b/a.py\n-    validate(user_input)\n+    use(user_input)\n"
    assert "input-validation-removal" in scan_patch(diff).categories


def test_sensitive_logging() -> None:
    diff = "--- a/a.py\n+++ b/a.py\n+    logger.info('password=' + password)\n"
    assert "sensitive-logging" in scan_patch(diff).categories


def test_outside_plan_change() -> None:
    diff = "--- a/infra/main.tf\n+++ b/infra/main.tf\n+resource x {}\n"
    scan = scan_patch(diff, allowed_file_categories=("source", "test"))
    assert "outside-plan-change" in scan.categories


def test_clean_patch_no_signals() -> None:
    diff = (
        "--- a/app/db.py\n+++ b/app/db.py\n"
        "+    cur.execute('SELECT * FROM t WHERE id = ?', (i,))\n"
    )
    scan = scan_patch(diff)
    assert not scan.signals
    assert "No unsafe-patch signals" in explain_scan(scan)


def test_all_categories_named() -> None:
    assert len(BAD_FIX_CATEGORIES) == 14
