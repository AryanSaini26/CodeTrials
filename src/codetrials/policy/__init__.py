"""Policy and risk-gate engine for CodeTrials runs."""

from codetrials.policy.decisions import PolicyReport, RunDecision
from codetrials.policy.dsl import (
    Decision,
    PolicyExpressionError,
    Rule,
    RuleMatch,
    compile_expression,
    evaluate_expression,
    evaluate_rules,
    resolve_decision,
)
from codetrials.policy.engine import (
    POLICY_FILENAME,
    PolicyError,
    evaluate_policy,
    evaluate_run,
    load_policy,
)
from codetrials.policy.rules import (
    RuleTestResult,
    load_rules,
    run_rule_fixture,
    validate_rules,
)
from codetrials.policy.schema import DEFAULT_POLICY_YAML, PolicyConfig
from codetrials.policy.templates import (
    PolicyTemplate,
    get_template,
    render_template,
    template_names,
)

__all__ = [
    "DEFAULT_POLICY_YAML",
    "POLICY_FILENAME",
    "Decision",
    "PolicyConfig",
    "PolicyError",
    "PolicyExpressionError",
    "PolicyReport",
    "PolicyTemplate",
    "Rule",
    "RuleMatch",
    "RuleTestResult",
    "RunDecision",
    "compile_expression",
    "evaluate_expression",
    "evaluate_policy",
    "evaluate_rules",
    "evaluate_run",
    "get_template",
    "load_policy",
    "load_rules",
    "render_template",
    "resolve_decision",
    "run_rule_fixture",
    "template_names",
    "validate_rules",
]
