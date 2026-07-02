"""AgentOps task classifier.

Deterministic, signal-first classification of tasks into a task category, risk domain, complexity
bucket, and guardrail profile. Signals come from changed-file categories, title keywords, and PR
labels — reduced to public-safe buckets before they ever reach a public artifact.
"""

from __future__ import annotations

from dataclasses import replace

from codetrials.agentops.task import Task, TaskSignals, build_task

# File category buckets derived from a path (the raw path is never retained).
FILE_CATEGORIES: tuple[str, ...] = (
    "test",
    "docs",
    "ci",
    "auth",
    "payment",
    "infra",
    "database",
    "dependency",
    "security",
    "frontend",
    "backend",
    "config",
    "other",
)

_TITLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "bugfix": ("fix", "bug", "hotfix", "patch", "regression", "crash", "error"),
    "feature": ("add", "feature", "implement", "introduce", "support", "new"),
    "refactor": ("refactor", "cleanup", "rename", "reorganize", "simplify", "restructure"),
    "docs": ("docs", "documentation", "readme", "changelog", "comment"),
    "test_generation": ("test", "tests", "coverage", "spec", "fixture"),
    "dependency_update": ("bump", "upgrade", "dependency", "deps", "update dependencies"),
    "security_fix": ("security", "cve", "vulnerability", "sanitize", "escape", "injection"),
    "performance": ("perf", "performance", "optimize", "latency", "speed", "cache"),
}


def categorize_path(path: str) -> str:
    """Return a public-safe category bucket for a single changed path."""
    lower = path.lower()
    name = lower.rsplit("/", 1)[-1]
    if name in {"requirements.txt", "pyproject.toml", "package.json", "poetry.lock",
                "package-lock.json", "go.mod", "cargo.toml", "gemfile"}:
        return "dependency"
    if (
        lower.startswith("tests/")
        or "/tests/" in lower
        or name.startswith("test_")
        or name.endswith(("_test.py", ".test.ts", ".test.js", ".spec.ts", ".spec.js"))
    ):
        return "test"
    if name.endswith((".md", ".rst", ".txt")) or lower.startswith("docs/") or "/docs/" in lower:
        return "docs"
    if ".github/workflows" in lower or (
        lower.endswith((".yml", ".yaml"))
        and ("ci" in name or "workflow" in name or "pipeline" in name)
    ):
        return "ci"
    if any(token in lower for token in ("auth", "login", "session", "oauth", "jwt", "password")):
        return "auth"
    if any(token in lower for token in ("payment", "billing", "checkout", "invoice", "stripe")):
        return "payment"
    if any(token in lower for token in ("terraform", "helm", "k8s", "kubernetes", "dockerfile",
                                        "infra", "ansible")):
        return "infra"
    if any(token in lower for token in ("migration", "schema.sql", "/db/", "database",
                                        "models.py")):
        return "database"
    if any(token in lower for token in ("crypto", "secret", "sanitiz", "escape", "security")):
        return "security"
    if name.endswith((".tsx", ".jsx", ".vue", ".css", ".scss", ".html")):
        return "frontend"
    if any(token in lower for token in ("api", "handler", "controller", "route", "endpoint",
                                        "service")):
        return "backend"
    if name.endswith((".cfg", ".ini", ".toml", ".env")) or "config" in name:
        return "config"
    return "other"


def _lines_bucket(total_lines: int) -> str:
    if total_lines <= 0:
        return "unknown"
    if total_lines < 40:
        return "low"
    if total_lines < 250:
        return "medium"
    return "high"


def extract_signals(
    paths: tuple[str, ...],
    *,
    title: str = "",
    labels: tuple[str, ...] = (),
    total_lines: int = 0,
) -> TaskSignals:
    """Reduce raw (private) inputs to a public-safe :class:`TaskSignals`."""
    counts: dict[str, int] = {}
    for path in paths:
        category = categorize_path(path)
        counts[category] = counts.get(category, 0) + 1
    title_lower = title.lower()
    keyword_buckets = tuple(
        bucket
        for bucket, keywords in _TITLE_KEYWORDS.items()
        if any(word in title_lower for word in keywords)
    )
    label_buckets = tuple(sorted({_label_bucket(label) for label in labels if label}))
    return TaskSignals(
        file_category_counts=counts,
        total_files=len(paths),
        total_lines_bucket=_lines_bucket(total_lines),
        touches_tests=counts.get("test", 0) > 0,
        touches_docs=counts.get("docs", 0) > 0,
        touches_ci=counts.get("ci", 0) > 0,
        touches_auth=counts.get("auth", 0) > 0,
        touches_payment=counts.get("payment", 0) > 0,
        touches_infra=counts.get("infra", 0) > 0,
        touches_database=counts.get("database", 0) > 0,
        touches_dependencies=counts.get("dependency", 0) > 0,
        touches_security=counts.get("security", 0) > 0,
        title_keyword_buckets=keyword_buckets,
        label_buckets=label_buckets,
    )


def _label_bucket(label: str) -> str:
    lower = label.lower()
    for bucket in ("bug", "security", "docs", "test", "dependencies", "ci", "auth", "payment",
                   "infra", "database", "performance", "feature", "enhancement", "refactor"):
        if bucket in lower:
            return bucket
    return "other"


_GUARDRAIL_BY_CATEGORY: dict[str, str] = {
    "docs": "standard",
    "test_generation": "pr_firewall",
    "bugfix": "pr_firewall",
    "feature": "pr_firewall",
    "refactor": "pr_firewall",
    "performance": "pr_firewall",
    "frontend_ui": "pr_firewall",
    "backend_api": "pr_firewall",
    "dependency_update": "appsec_validation_required",
    "security_fix": "appsec_validation_required",
    "auth_change": "human_required",
    "payment_change": "human_required",
    "ci_change": "release_assurance_required",
    "infra_change": "human_required",
    "database_change": "release_assurance_required",
    "unknown": "shadow_only",
}

_RISK_BY_CATEGORY: dict[str, str] = {
    "auth_change": "auth",
    "payment_change": "payment",
    "ci_change": "ci",
    "infra_change": "infra",
    "database_change": "infra",
    "security_fix": "security",
    "unknown": "unknown",
}


def _category_from_signals(signals: TaskSignals) -> str:
    # Sensitive domains win first (conservative).
    if signals.touches_payment:
        return "payment_change"
    if signals.touches_auth:
        return "auth_change"
    if signals.touches_ci:
        return "ci_change"
    if signals.touches_infra:
        return "infra_change"
    if signals.touches_database:
        return "database_change"
    if signals.touches_security or "security_fix" in signals.title_keyword_buckets:
        return "security_fix"
    counts = signals.file_category_counts
    non_test = signals.total_files - counts.get("test", 0)
    non_docs = signals.total_files - counts.get("docs", 0)
    if signals.total_files > 0 and non_docs == 0:
        return "docs"
    if signals.total_files > 0 and non_test == 0:
        return "test_generation"
    if signals.touches_dependencies:
        return "dependency_update"
    keywords = signals.title_keyword_buckets
    if "bugfix" in keywords:
        return "bugfix"
    if "refactor" in keywords:
        return "refactor"
    if "performance" in keywords:
        return "performance"
    if "docs" in keywords:
        return "docs"
    if "test_generation" in keywords:
        return "test_generation"
    if "feature" in keywords:
        return "feature"
    if counts.get("frontend", 0) > 0 and counts.get("frontend", 0) >= counts.get("backend", 0):
        return "frontend_ui"
    if counts.get("backend", 0) > 0:
        return "backend_api"
    return "unknown"


def _complexity(signals: TaskSignals) -> str:
    if signals.total_files == 0:
        return "unknown"
    lines = signals.total_lines_bucket
    if signals.total_files >= 8 or lines == "high":
        return "high"
    if signals.total_files >= 3 or lines == "medium":
        return "medium"
    return "low"


def classify_task(task: Task) -> Task:
    """Return a copy of ``task`` with category, risk domain, complexity, and guardrail assigned."""
    category = _category_from_signals(task.signals)
    risk_domain = _RISK_BY_CATEGORY.get(category, "standard")
    complexity = _complexity(task.signals)
    guardrail = _GUARDRAIL_BY_CATEGORY.get(category, "shadow_only")
    summary = f"{category} task in {risk_domain} domain, {complexity} complexity"
    return replace(
        task,
        task_category=category,
        risk_domain=risk_domain,
        complexity_bucket=complexity,
        guardrail_profile=guardrail,
        public_safe_summary=summary,
    )


def classify_signals(
    source: str,
    repo_ref_hash: str,
    intent_material: str,
    signals: TaskSignals,
    *,
    raw_private_ref: str | None = None,
) -> Task:
    """Build a task from signals and classify it in one step."""
    base = build_task(
        source=source,
        intent_material=intent_material,
        repo_ref_hash=repo_ref_hash,
        signals=signals,
        raw_private_ref=raw_private_ref,
    )
    return classify_task(base)


def classification_explanation(task: Task) -> str:
    signals = task.signals
    touched = [
        name
        for name, flag in (
            ("tests", signals.touches_tests),
            ("docs", signals.touches_docs),
            ("ci", signals.touches_ci),
            ("auth", signals.touches_auth),
            ("payment", signals.touches_payment),
            ("infra", signals.touches_infra),
            ("database", signals.touches_database),
            ("dependencies", signals.touches_dependencies),
            ("security", signals.touches_security),
        )
        if flag
    ]
    touched_text = ", ".join(touched) if touched else "no sensitive domains"
    keyword_text = ", ".join(signals.title_keyword_buckets) or "none"
    return (
        f"Task classified as {task.task_category} (risk domain {task.risk_domain}, "
        f"{task.complexity_bucket} complexity). Guardrail profile: {task.guardrail_profile}. "
        f"Signals: {signals.total_files} files across "
        f"{len(signals.file_category_counts)} categories; touches {touched_text}; "
        f"title keyword buckets: {keyword_text}."
    )
