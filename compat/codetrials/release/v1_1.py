"""v1.1 readiness: package the Intelligence Network as CodeTrials v1.1.

Extends the v1 readiness checks with Intelligence Network gates — contribution
privacy, signed update feed verification, advisories, packs, dry-run apply,
local tenant, dashboard, API, SDK, and docs.
"""

from __future__ import annotations

from pathlib import Path

from codetrials import __version__
from codetrials.release.v1 import ReadinessCheck, v1_readiness


def _check(name: str, ok: bool, ok_detail: str, fail_detail: str) -> ReadinessCheck:
    return ReadinessCheck(name, "ok" if ok else "fail", ok_detail if ok else fail_detail)


def v1_1_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = list(v1_readiness(repo_root))

    # Contribution privacy + schema.
    try:
        from codetrials.intelligence.schema import validate_contribution

        bad = validate_contribution({"file_path": "/etc/passwd"})
        privacy_ok = any("forbidden" in p for p in bad)
        checks.append(_check("contribution-privacy", privacy_ok,
                             "privacy guard rejects forbidden fields",
                             "privacy guard not rejecting forbidden fields"))
    except Exception as error:  # pragma: no cover - defensive
        checks.append(ReadinessCheck("contribution-privacy", "fail", str(error)))

    # Signed feed verification + advisories + packs + dry-run apply.
    try:
        from codetrials.intelligence import build_feed, get_pack, plan_apply, verify_feed

        feed = build_feed(repo_root)
        feed_ok = not verify_feed(feed)
        checks.append(_check("update-feed-signatures", feed_ok,
                             "all feed signatures verify", "feed signatures invalid"))
        checks.append(_check("advisories", bool(feed.advisories),
                             f"{len(feed.advisories)} advisory(ies)", "no advisories"))
        checks.append(_check("packs", bool(feed.packs),
                             f"{len(feed.packs)} pack(s)", "no packs"))
        pack = get_pack(feed, "agent-ci-weakening-2026-07")
        if pack is not None:
            result = plan_apply(repo_root, pack)
            checks.append(_check("dry-run-apply", result.dry_run,
                                 "dry-run apply works", "dry-run apply failed"))
    except Exception as error:  # pragma: no cover - defensive
        checks.append(ReadinessCheck("update-feed", "fail", str(error)))

    # Local tenant intelligence.
    try:
        from codetrials.intelligence import build_tenant

        tenant = build_tenant(repo_root)
        checks.append(_check("local-tenant", tenant.local_only,
                             "local-only tenant builds", "tenant not local-only"))
    except Exception as error:  # pragma: no cover - defensive
        checks.append(ReadinessCheck("local-tenant", "fail", str(error)))

    # Dashboard, API, SDK presence.
    sdk_path = repo_root / "sdk" / "python" / "codetrials_intelligence" / "__init__.py"
    ts_sdk = repo_root / "sdk" / "typescript" / "src" / "intelligence.ts"
    checks.append(_check("python-sdk", sdk_path.is_file(),
                         "intelligence Python SDK present", "Python SDK missing"))
    checks.append(_check("typescript-sdk", ts_sdk.is_file(),
                         "intelligence TS SDK present", "TS SDK missing"))

    for label, name in (
        ("intelligence docs", "docs/intelligence-network.md"),
        ("migration guide", "docs/migration-v1.0-to-v1.1.md"),
    ):
        present = (repo_root / name).is_file()
        checks.append(_check(label, present, f"{name} present", f"{name} missing"))

    return checks


def v1_1_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    summary = {"ok": 0, "warn": 0, "fail": 0}
    for check in checks:
        summary[check.status] = summary.get(check.status, 0) + 1
    return summary


def v1_1_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_1_readiness_summary(checks)
    lines = [
        f"# CodeTrials v1.1 readiness — {__version__}",
        "",
        f"ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}",
        "",
    ]
    lines += [f"- [{c.status}] {c.name}: {c.detail}" for c in checks]
    return "\n".join(lines) + "\n"
