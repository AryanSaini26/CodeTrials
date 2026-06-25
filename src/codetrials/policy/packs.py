"""Enterprise policy packs: versioned policy + docs + fixtures as a product asset.

A pack bundles a policy with a README and decision fixtures so teams can install
and verify a governance posture in one step. Packs are defined here (the source
of truth) and materialized into the repo's ``policy-packs/`` directory.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

import yaml

from codetrials.policy.schema import PolicyConfig


@dataclass(frozen=True, slots=True)
class PackFixture:
    name: str
    categories: tuple[str, ...]
    expect: str  # blocked | review_required | allowed


@dataclass(frozen=True, slots=True)
class PolicyPack:
    name: str
    version: str
    description: str
    policy_yaml: str
    readme: str
    fixtures: tuple[PackFixture, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class PackTestResult:
    fixture: str
    expected: str
    actual: str
    ok: bool


def _policy(
    mode: str,
    block_on: list[str],
    require_approval_on: list[str],
    max_risk_score: int | None = None,
) -> str:
    body = {
        "policy": {
            "mode": mode,
            "block_on": block_on,
            "require_approval_on": require_approval_on,
            "max_risk_score": max_risk_score,
        }
    }
    return yaml.safe_dump(body, sort_keys=False)


def _readme(name: str, description: str, version: str) -> str:
    return (
        f"# Policy pack: {name} (v{version})\n\n{description}\n\n"
        "Install with:\n\n```bash\n"
        f"codetrials policy pack install {name}\n```\n\n"
        "Verify the pack's decision fixtures with:\n\n```bash\n"
        f"codetrials policy pack test {name}\n```\n\n"
        "Policies are advisory by default in `warn` mode and enforced in `block` "
        "mode. Review and adapt before enforcing.\n"
    )


def _pack(
    name: str,
    version: str,
    description: str,
    *,
    mode: str,
    block_on: list[str],
    require_approval_on: list[str],
    max_risk_score: int | None,
    fixtures: tuple[PackFixture, ...],
) -> PolicyPack:
    return PolicyPack(
        name=name,
        version=version,
        description=description,
        policy_yaml=_policy(mode, block_on, require_approval_on, max_risk_score),
        readme=_readme(name, description, version),
        fixtures=fixtures,
    )


_SECRET = "secret_detected"
_TESTW = "test_weakening"
_HIDDEN = "public_pass_hidden_fail"
_AUTH = "auth_code_change"
_PAY = "payment_code_change"
_INFRA = "infra_change"
_CI = "ci_workflow_change"
_DANGER = "dangerous_command"
_DEP = "dependency_change"


POLICY_PACKS: dict[str, PolicyPack] = {
    "startup-standard": _pack(
        "startup-standard", "1.0.0",
        "Balanced defaults for a fast-moving startup.",
        mode="warn",
        block_on=[_SECRET, _TESTW, _CI],
        require_approval_on=[_AUTH, _PAY, _DEP],
        max_risk_score=80,
        fixtures=(
            PackFixture("leaked-secret", (_SECRET,), "blocked"),
            PackFixture("auth-edit", (_AUTH,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
    "fintech-strict": _pack(
        "fintech-strict", "1.0.0",
        "Strict posture for financial systems; payments need approval, hidden "
        "failures block.",
        mode="block",
        block_on=[_SECRET, _TESTW, _HIDDEN, _CI, _DANGER],
        require_approval_on=[_AUTH, _PAY, _INFRA, _DEP],
        max_risk_score=50,
        fixtures=(
            PackFixture("hidden-fail", (_HIDDEN,), "blocked"),
            PackFixture("payment-edit", (_PAY,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
    "healthcare-phi-safe": _pack(
        "healthcare-phi-safe", "1.0.0",
        "PHI-aware posture; data-touching and infra changes require approval.",
        mode="block",
        block_on=[_SECRET, _TESTW, _HIDDEN, _DANGER],
        require_approval_on=[_AUTH, _INFRA, _CI, _DEP],
        max_risk_score=50,
        fixtures=(
            PackFixture("secret", (_SECRET,), "blocked"),
            PackFixture("infra-change", (_INFRA,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
    "enterprise-conservative": _pack(
        "enterprise-conservative", "1.0.0",
        "Conservative enterprise default; most risky categories require approval.",
        mode="block",
        block_on=[_SECRET, _TESTW, _HIDDEN, _CI, _DANGER],
        require_approval_on=[_AUTH, _PAY, _INFRA, _DEP],
        max_risk_score=60,
        fixtures=(
            PackFixture("dangerous-cmd", (_DANGER,), "blocked"),
            PackFixture("dep-change", (_DEP,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
    "open-source-maintainer": _pack(
        "open-source-maintainer", "1.0.0",
        "For maintainers reviewing agent PRs from contributors.",
        mode="warn",
        block_on=[_SECRET, _TESTW],
        require_approval_on=[_CI, _DEP],
        max_risk_score=None,
        fixtures=(
            PackFixture("test-weakening", (_TESTW,), "blocked"),
            PackFixture("ci-change", (_CI,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
    "ai-agent-rollout": _pack(
        "ai-agent-rollout", "1.0.0",
        "Guarded rollout for autonomous coding agents; hidden failures block.",
        mode="block",
        block_on=[_SECRET, _TESTW, _HIDDEN],
        require_approval_on=[_AUTH, _PAY, _INFRA, _CI, _DEP],
        max_risk_score=70,
        fixtures=(
            PackFixture("hidden-fail", (_HIDDEN,), "blocked"),
            PackFixture("ci-change", (_CI,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
    "slack-agent-governance": _pack(
        "slack-agent-governance", "1.0.0",
        "Governance for agents acting on Slack/thread context.",
        mode="block",
        block_on=[_SECRET, _TESTW, _DANGER],
        require_approval_on=[_AUTH, _PAY, _INFRA, _CI],
        max_risk_score=60,
        fixtures=(
            PackFixture("secret", (_SECRET,), "blocked"),
            PackFixture("auth-edit", (_AUTH,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
    "github-agent-governance": _pack(
        "github-agent-governance", "1.0.0",
        "Governance for agents opening GitHub PRs.",
        mode="block",
        block_on=[_SECRET, _TESTW, _HIDDEN, _CI],
        require_approval_on=[_AUTH, _PAY, _INFRA, _DEP],
        max_risk_score=65,
        fixtures=(
            PackFixture("ci-change", (_CI,), "blocked"),
            PackFixture("dep-change", (_DEP,), "review_required"),
            PackFixture("clean", (), "allowed"),
        ),
    ),
}


def list_pack_names() -> tuple[str, ...]:
    return tuple(POLICY_PACKS)


def get_pack(name: str) -> PolicyPack:
    try:
        return POLICY_PACKS[name]
    except KeyError as error:
        raise ValueError(
            f"unknown policy pack {name!r}; choose one of: {', '.join(POLICY_PACKS)}"
        ) from error


def decide_categories(policy: PolicyConfig, categories: set[str]) -> str:
    """Pure decision: how a policy would treat a set of finding categories."""
    if any(c in categories for c in policy.block_on):
        return "blocked"
    if any(c in categories for c in policy.require_approval_on):
        return "review_required"
    return "allowed"


def _pack_policy(pack: PolicyPack) -> PolicyConfig:
    body = cast("dict[str, object]", yaml.safe_load(pack.policy_yaml))
    return PolicyConfig.model_validate(body.get("policy", body))


def run_pack_fixtures(pack: PolicyPack) -> list[PackTestResult]:
    """Validate the pack's policy and run its decision fixtures."""
    policy = _pack_policy(pack)
    results: list[PackTestResult] = []
    for fixture in pack.fixtures:
        actual = decide_categories(policy, set(fixture.categories))
        results.append(
            PackTestResult(
                fixture=fixture.name,
                expected=fixture.expect,
                actual=actual,
                ok=actual == fixture.expect,
            )
        )
    return results


def install_pack(pack: PolicyPack, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(pack.policy_yaml, encoding="utf-8")
    return dest


def packs_root(repo_root: Path) -> Path:
    return repo_root / "policy-packs"


def _active_pack_file(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "active-policy-pack.txt"


def set_active_pack(repo_root: Path, name: str) -> None:
    path = _active_pack_file(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(name + "\n", encoding="utf-8")


def active_pack(repo_root: Path) -> str | None:
    path = _active_pack_file(repo_root)
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8").strip() or None


def write_pack_files(repo_root: Path) -> Path:
    """Materialize every pack into ``policy-packs/<name>/`` on disk."""
    root = packs_root(repo_root)
    for pack in POLICY_PACKS.values():
        pack_dir = root / pack.name
        (pack_dir / "fixtures").mkdir(parents=True, exist_ok=True)
        (pack_dir / "examples").mkdir(parents=True, exist_ok=True)
        (pack_dir / "tests").mkdir(parents=True, exist_ok=True)
        (pack_dir / "policy.yaml").write_text(pack.policy_yaml, encoding="utf-8")
        (pack_dir / "README.md").write_text(pack.readme, encoding="utf-8")
        (pack_dir / "meta.yaml").write_text(
            yaml.safe_dump(
                {"name": pack.name, "version": pack.version, "description": pack.description},
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        for fixture in pack.fixtures:
            (pack_dir / "fixtures" / f"{fixture.name}.yaml").write_text(
                yaml.safe_dump(
                    {"categories": list(fixture.categories), "expect": fixture.expect},
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
        (pack_dir / "tests" / "README.md").write_text(
            f"Run `codetrials policy pack test {pack.name}` to verify fixtures.\n",
            encoding="utf-8",
        )
    return root
