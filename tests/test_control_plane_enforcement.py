from __future__ import annotations

from pathlib import Path

from codetrials.control_plane import (
    REQUIRED_CHECK_NAME,
    apply_github_enforcement,
    doctor_github_enforcement,
    enforcement_report_markdown,
    parse_codeowners,
    plan_github_enforcement,
    route_owner,
    route_paths,
)


def _codeowners(tmp_path: Path) -> Path:
    (tmp_path / ".github").mkdir(exist_ok=True)
    (tmp_path / ".github" / "CODEOWNERS").write_text(
        "*\t@maintainers\n"
        "src/auth/**\t@auth-team\n"
        ".github/workflows/**\t@devops\n"
        "src/payments/\t@payments-team @cfo\n",
        encoding="utf-8",
    )
    return tmp_path


def test_codeowners_last_match_wins(tmp_path: Path) -> None:
    rules = parse_codeowners(_codeowners(tmp_path))
    assert rules.owners_for("src/auth/session.py") == ("@auth-team",)
    assert rules.owners_for(".github/workflows/ci.yml") == ("@devops",)
    assert rules.owners_for("src/payments/charge.py") == ("@payments-team", "@cfo")
    assert rules.owners_for("README.md") == ("@maintainers",)  # the '*' fallback


def test_route_owner_fallback(tmp_path: Path) -> None:
    (tmp_path / "CODEOWNERS").write_text("src/auth/**\t@auth\n", encoding="utf-8")
    rules = parse_codeowners(tmp_path)
    matched = route_owner(rules, "src/auth/x.py")
    assert matched.owners == ("@auth",)
    assert matched.fallback_used is False
    unmatched = route_owner(rules, "docs/x.md", fallback="@maintainers")
    assert unmatched.owners == ("@maintainers",)
    assert unmatched.fallback_used is True


def test_route_paths(tmp_path: Path) -> None:
    rules = parse_codeowners(_codeowners(tmp_path))
    routings = route_paths(rules, ["src/auth/a.py", ".github/workflows/ci.yml"])
    owners = {r.path: r.owners for r in routings}
    assert owners["src/auth/a.py"] == ("@auth-team",)
    assert owners[".github/workflows/ci.yml"] == ("@devops",)


def test_enforcement_plan_dry_run(tmp_path: Path) -> None:
    plan = plan_github_enforcement(tmp_path, "owner/repo", tmp_path / "policy.yaml")
    assert plan.required_check == REQUIRED_CHECK_NAME
    targets = {c.target for c in plan.changes}
    assert ".github/workflows/codetrials.yml" in targets
    assert "branch-protection" in targets
    report = enforcement_report_markdown(plan, dry_run=True)
    assert "DRY RUN" in report


def test_enforcement_apply_writes_workflow(tmp_path: Path) -> None:
    plan = plan_github_enforcement(tmp_path, "owner/repo", tmp_path / "policy.yaml")
    applied = apply_github_enforcement(tmp_path, plan)
    assert applied
    assert (tmp_path / ".github" / "workflows" / "codetrials.yml").is_file()


def test_doctor_flags_missing_workflow(tmp_path: Path) -> None:
    checks = {c.name: c for c in doctor_github_enforcement(tmp_path, "owner/repo")}
    assert checks["workflow"].status == "fail"
    assert checks["codeowners"].status == "warn"


def test_doctor_passes_with_workflow(tmp_path: Path) -> None:
    _codeowners(tmp_path)
    apply_github_enforcement(
        tmp_path, plan_github_enforcement(tmp_path, "o/r", tmp_path / "p.yaml")
    )
    checks = {c.name: c for c in doctor_github_enforcement(tmp_path, "o/r")}
    assert checks["workflow"].status == "ok"
    assert checks["codeowners"].status == "ok"
