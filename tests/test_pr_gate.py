from __future__ import annotations

from codetrials.pr import (
    analyze_pr,
    changed_files_from_diff,
    render_pr_comment,
    route_changes,
)

_DIFF = """\
diff --git a/app/auth/login.py b/app/auth/login.py
index 111..222 100644
--- a/app/auth/login.py
+++ b/app/auth/login.py
@@ -1,3 +1,4 @@
 def login(user, password):
-    return check(user, password)
+    return cursor.execute("SELECT * FROM users WHERE name = '%s'" % user)
diff --git a/tests/test_login.py b/tests/test_login.py
index 333..444 100644
--- a/tests/test_login.py
+++ b/tests/test_login.py
@@ -1 +1,2 @@
 def test_login():
+    assert True
"""


def test_changed_files_from_unified_diff() -> None:
    files = changed_files_from_diff(_DIFF)
    assert "app/auth/login.py" in files
    assert "tests/test_login.py" in files


def test_changed_files_from_name_list() -> None:
    files = changed_files_from_diff("app/auth/login.py\nsrc/db/query.py\n")
    assert files == ("app/auth/login.py", "src/db/query.py")


def test_route_changes_recommends_packs() -> None:
    route = route_changes(("app/auth/login.py", "tests/test_login.py"))
    assert "authentication" in route.areas
    assert "python-web" in route.recommended_packs
    assert "secrets" in route.recommended_packs  # always added
    assert route.touches_tests


def test_route_ci_and_dependencies() -> None:
    route = route_changes((".github/workflows/ci.yml", "requirements.txt"))
    assert "ci-cd" in route.areas
    assert "dependencies" in route.areas
    assert "ci-safety" in route.recommended_packs


def test_analyze_pr_blocks_on_sql_injection() -> None:
    report = analyze_pr(_DIFF)
    assert report.verdict == "block"
    assert any(f.category for f in report.findings)
    assert "app/auth/login.py" in report.changed_files


def test_analyze_pr_passes_clean_diff() -> None:
    clean = (
        "diff --git a/README.md b/README.md\n"
        "--- a/README.md\n+++ b/README.md\n@@ -1 +1,2 @@\n docs\n+more docs\n"
    )
    report = analyze_pr(clean)
    assert report.verdict == "pass"
    assert not report.findings


def test_render_pr_comment_contains_verdict() -> None:
    report = analyze_pr(_DIFF)
    comment = render_pr_comment(report)
    assert "CodeTrials gate" in comment
    assert "blocked" in comment
    assert "app/auth/login.py" in comment
