"""CodeTrials command-line interface."""

import json
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, cast

if TYPE_CHECKING:
    from codetrials.appsec_twin.model import RouteModel

import typer
from rich.console import Console
from rich.table import Table

from codetrials.agents import preset_names, render_preset
from codetrials.analysis import (
    TrustResult,
    analyze_drift,
    analyze_trust,
    compare_suite,
)
from codetrials.analytics import OrgMetrics
from codetrials.config import ConfigError, load_suite
from codetrials.cost import CostBucket, ROIEntry
from codetrials.db import RunRepository
from codetrials.evidence import build_evidence, export_evidence, verify_evidence
from codetrials.export import export_static_site
from codetrials.git import WorktreeManager
from codetrials.git.repo import GitError, discover_repository, run_git
from codetrials.integrations import (
    build_github_comment,
    write_github_actions,
    write_github_comment,
)
from codetrials.mining import (
    GitHistoryError,
    GitHubError,
    fetch_merged_pull_requests,
    generate_suite,
    inspect_suite_document,
    mine_commits,
    promote_suite_document,
    render_suite_yaml,
    seeds_from_changelog,
    seeds_from_issues,
    suite_from_pull_requests,
)
from codetrials.mining.models import GeneratedSuite
from codetrials.mining.seeds import TaskSeed
from codetrials.oracle import run_mutation_testing
from codetrials.orchestrator import RunOrchestrator
from codetrials.packs import get_pack, pack_names, render_pack
from codetrials.pilot import PilotWorkspace
from codetrials.planner import PlannedRun, PlanningError, build_plan
from codetrials.policy import (
    DEFAULT_POLICY_YAML,
    PolicyError,
    PolicyReport,
    evaluate_policy,
    load_policy,
)
from codetrials.runtime import CommandRunner, create_runtime_session_record
from codetrials.sandbox import Sandbox, create_sandbox
from codetrials.schemas import SandboxConfig, SuiteConfig
from codetrials.schemas.suite import Command
from codetrials.trace import (
    TraceParseError,
    build_timeline,
    format_elapsed,
    parse_trace,
    to_chrome_trace,
    to_otlp,
    verify_trace,
)

app = typer.Typer(
    name="codetrials",
    help="Evaluate coding agents against repository-native checks.",
    no_args_is_help=True,
)
list_app = typer.Typer(help="List historical CodeTrials records.")
agent_app = typer.Typer(help="Inspect and generate agent configuration.")
agent_passport_app = typer.Typer(help="Create, verify, and explain agent passports.")
agent_app.add_typer(agent_passport_app, name="passport")
policy_app = typer.Typer(help="Apply the CodeTrials risk gate to a run.")
policy_template_app = typer.Typer(help="List and install enterprise policy templates.")
policy_app.add_typer(policy_template_app, name="template")
policy_pack_app = typer.Typer(help="Versioned enterprise policy packs.")
policy_app.add_typer(policy_pack_app, name="pack")
policy_proof_app = typer.Typer(help="Generate and verify policy proof artifacts.")
policy_app.add_typer(policy_proof_app, name="proof")
trace_app = typer.Typer(help="Inspect and verify execution traces.")
oracle_app = typer.Typer(help="Measure verification (oracle) strength.")
pack_app = typer.Typer(help="List and install built-in security packs.")
security_app = typer.Typer(help="Analyze agent changes for insecure code.")
patch_app = typer.Typer(help="Compare an agent patch to the reference solution.")
flight_app = typer.Typer(help="Inspect recorded command and network activity.")
mine_app = typer.Typer(help="Inspect, promote, and seed mined task suites.")
cost_app = typer.Typer(help="Summarize cost and return-on-investment.")
pr_app = typer.Typer(help="PR-native gate: route changed files and gate the diff.")
firewall_app = typer.Typer(help="AI Agent PR Firewall product workflow.")
firewall_install_app = typer.Typer(help="Install PR firewall integrations.")
firewall_uninstall_app = typer.Typer(help="Uninstall PR firewall integrations.")
firewall_doctor_app = typer.Typer(help="Diagnose PR firewall integrations.")
firewall_app.add_typer(firewall_install_app, name="install")
firewall_app.add_typer(firewall_uninstall_app, name="uninstall")
firewall_app.add_typer(firewall_doctor_app, name="doctor")
precommit_app = typer.Typer(help="Local pre-commit developer workflow.")
ide_app = typer.Typer(help="Export local IDE integrations.")
queue_app = typer.Typer(help="Local self-hosted job queue for evaluation runs.")
adapter_app = typer.Typer(help="List and scaffold custom agent adapters.")
benchmark_app = typer.Typer(help="Register and reference versioned benchmark suites.")
campaign_app = typer.Typer(help="Public benchmark campaigns.")
benchmark_app.add_typer(campaign_app, name="campaign")
ingest_app = typer.Typer(help="Ingest agent work produced outside CodeTrials.")
slack_app = typer.Typer(help="Inspect and risk-scan Slack thread exports.")
suite_app = typer.Typer(help="Audit, grade, and repair benchmark suites.")
leakage_app = typer.Typer(help="Scan suites for benchmark leakage.")
dataset_app = typer.Typer(help="Export and validate portable benchmark datasets.")
telemetry_app = typer.Typer(help="Manage anonymous, opt-in product telemetry.")
cloud_app = typer.Typer(help="Optionally upload redacted reports to a backend.")
github_app_app = typer.Typer(help="GitHub App: webhooks, checks, and PR commands.")
demo_app = typer.Typer(help="Run self-contained product demos (no API keys).")
demo_pack_app = typer.Typer(help="Generate polished CodeTrials demo packs.")
approvals_app = typer.Typer(help="Review and resolve approvals for risky changes.")
rollout_app = typer.Typer(
    help="AgentOps Rollout Intelligence + FinOps: org-level adoption, cost, risk, and governance.")
audit_app = typer.Typer(help="Export audit/compliance records for a suite run.")
release_app = typer.Typer(help="Release-readiness checks for launch.")
incident_app = typer.Typer(help="AI Change Incident Forensics and Recovery.")
incident_adapters_app = typer.Typer(help="List and diagnose incident ingestion adapters.")
incident_providers_app = typer.Typer(help="Fixture-first incident management providers.")
incident_observability_app = typer.Typer(help="Correlate incident observability fixtures.")
incident_recovery_app = typer.Typer(help="Safe incident recovery execution scaffolds.")
incident_signals_app = typer.Typer(help="Validate and inspect incident signals.")
incident_benchmark_app = typer.Typer(help="Incident forensics benchmark suite.")
incident_demo_fixture_app = typer.Typer(help="Generate deterministic incident demo fixtures.")
incident_app.add_typer(incident_adapters_app, name="adapters")
incident_app.add_typer(incident_providers_app, name="providers")
incident_app.add_typer(incident_observability_app, name="observability")
incident_app.add_typer(incident_recovery_app, name="recovery")
incident_app.add_typer(incident_signals_app, name="signals")
incident_app.add_typer(incident_demo_fixture_app, name="demo-fixture")
runtime_app = typer.Typer(help="Pre-action runtime enforcement sessions.")
runtime_session_app = typer.Typer(help="Create and inspect runtime sessions.")
runtime_proxy_app = typer.Typer(help="Manage the local Runtime proxy.")
runtime_budget_app = typer.Typer(help="Inspect runtime blast-radius budgets.")
runtime_policy_app = typer.Typer(help="Validate pre-action Runtime policies.")
runtime_approvals_app = typer.Typer(help="Review Runtime approval requests.")
runtime_gateway_app = typer.Typer(help="Validate and proxy Runtime tool calls.")
runtime_app.add_typer(runtime_session_app, name="session")
runtime_app.add_typer(runtime_proxy_app, name="proxy")
runtime_app.add_typer(runtime_budget_app, name="budget")
runtime_app.add_typer(runtime_policy_app, name="policy")
runtime_app.add_typer(runtime_approvals_app, name="approvals")
runtime_app.add_typer(runtime_gateway_app, name="gateway")
intent_app = typer.Typer(help="Create and explain Runtime intent certificates.")
stage_app = typer.Typer(help="Inspect and resolve Runtime staged actions.")
shadow_app = typer.Typer(help="Continuous shadow evaluation of alternative agents.")
probes_app = typer.Typer(help="Auto-generate and validate verification probes.")
graph_app = typer.Typer(help="Repo risk knowledge graph.")
risk_app = typer.Typer(help="Enterprise change-risk scoring.")
simulation_app = typer.Typer(help="Replay history through a candidate runtime policy.")
certification_app = typer.Typer(help="Generate per-agent risk certifications.")
roi_app = typer.Typer(help="Estimate the ROI of CodeTrials from editable assumptions.")
usage_app = typer.Typer(help="Local usage metering (billing readiness).")
billing_app = typer.Typer(help="Plans and entitlements (beta packaging, not enforced).")
billing_webhook_app = typer.Typer(help="Stripe test-mode webhook handling.")
billing_app.add_typer(billing_webhook_app, name="webhook")
procurement_app = typer.Typer(help="Enterprise procurement/security package.")
auth_app = typer.Typer(help="Enterprise auth: local token and OIDC (beta).")
audit_log_app = typer.Typer(help="Append-only enterprise audit log.")
trust_index_app = typer.Typer(help="The CodeTrials Agent Trust Index.")
trust_index_v2_app = typer.Typer(help="Trust Index v2 build/report/publish workflow.")
trust_index_app.add_typer(trust_index_v2_app, name="v2")
warehouse_app = typer.Typer(help="Benchmark data warehouse.")
customer_data_app = typer.Typer(help="Opt-in anonymized aggregate contributions.")
integrations_app = typer.Typer(help="Configure and test integrations.")
soc2_app = typer.Typer(help="SOC 2 readiness mapping (not certification).")
retention_app = typer.Typer(help="Data retention policy and pruning.")
data_app = typer.Typer(help="Data deletion (irreversible) and export.")
findings_app = typer.Typer(help="Collaborate on findings: assign, comment, accept risk.")
exceptions_app = typer.Typer(help="Time-boxed policy exceptions.")
site_app = typer.Typer(help="Generate a static marketing/demo site.")
company_app = typer.Typer(help="Company/data-room exports.")
founder_app = typer.Typer(help="Founder operating metrics.")
leads_app = typer.Typer(help="Track design-partner leads locally.")
pilot_app = typer.Typer(help="Track pilot accounts locally.")
enterprise_app = typer.Typer(help="Enterprise security and evidence exports.")
monthly_app = typer.Typer(help="Recurring monthly trust/risk report.")
alerts_app = typer.Typer(help="Configure drift/security/cost alerts.")
badge_app = typer.Typer(help="Generate and verify shareable trust badges.")
public_benchmark_app = typer.Typer(help="Public benchmark campaigns and static site.")
deploy_app = typer.Typer(help="Scaffold and check self-hosted deployments.")
partner_app = typer.Typer(help="Private/concierge benchmark workflow.")
attack_app = typer.Typer(help="Adversarial prompt-injection / tool-poisoning testing.")
attack_pack_app = typer.Typer(help="List and install adversarial packs.")
attack_app.add_typer(attack_pack_app, name="pack")
evidence_app = typer.Typer(help="Build and verify tamper-evident evidence bundles.")
provenance_app = typer.Typer(help="Verify run provenance and evidence.")
standard_app = typer.Typer(help="CodeTrials Agent Change Verification Standard.")
standard_badge_app = typer.Typer(help="Generate and verify ACV/standard badges.")
standard_app.add_typer(standard_badge_app, name="badge")
verify_standard_app = typer.Typer(help="Externally verify CodeTrials standard artifacts.")
registry_app = typer.Typer(help="Publish and verify local CodeTrials registry records.")
init_app = typer.Typer(
    help="Initialize CodeTrials in this repository.",
    invoke_without_command=True,
)
app.add_typer(list_app, name="list")
app.add_typer(agent_app, name="agent")
app.add_typer(policy_app, name="policy")
app.add_typer(trace_app, name="trace")
app.add_typer(oracle_app, name="oracle")
app.add_typer(pack_app, name="pack")
app.add_typer(security_app, name="security")
app.add_typer(patch_app, name="patch")
app.add_typer(flight_app, name="flight")
app.add_typer(mine_app, name="mine")
app.add_typer(cost_app, name="cost")
app.add_typer(pr_app, name="pr")
app.add_typer(firewall_app, name="firewall")
app.add_typer(precommit_app, name="precommit")
app.add_typer(ide_app, name="ide")
app.add_typer(queue_app, name="queue")
app.add_typer(adapter_app, name="adapter")
app.add_typer(benchmark_app, name="benchmark")
app.add_typer(ingest_app, name="ingest")
app.add_typer(slack_app, name="slack")
app.add_typer(suite_app, name="suite")
app.add_typer(leakage_app, name="leakage")
app.add_typer(dataset_app, name="dataset")
app.add_typer(telemetry_app, name="telemetry")
app.add_typer(cloud_app, name="cloud")
app.add_typer(github_app_app, name="github-app")
app.add_typer(demo_app, name="demo")
app.add_typer(demo_pack_app, name="demo-pack")
app.add_typer(approvals_app, name="approvals")
app.add_typer(rollout_app, name="rollout")
app.add_typer(audit_app, name="audit")
app.add_typer(release_app, name="release")
app.add_typer(incident_app, name="incident")
app.add_typer(incident_benchmark_app, name="incident-benchmark")
app.add_typer(runtime_app, name="runtime")
app.add_typer(intent_app, name="intent")
app.add_typer(stage_app, name="stage")
app.add_typer(shadow_app, name="shadow")
app.add_typer(probes_app, name="probes")
app.add_typer(graph_app, name="graph")
app.add_typer(risk_app, name="risk")
app.add_typer(simulation_app, name="simulation")
control_plane_app = typer.Typer(help="Org-wide AI-agent discovery and governance.")
enforcement_app = typer.Typer(help="Install CodeTrials enforcement in GitHub.")
owners_app = typer.Typer(help="CODEOWNERS parsing and owner routing.")
attest_app = typer.Typer(help="Signed agent identity attestations.")
ai_sbom_app = typer.Typer(help="AI Software Bill of Materials for agent changes.")
board_app = typer.Typer(help="Board-level AI-agent risk reports.")
ciso_app = typer.Typer(help="CISO security reports.")
engineering_app = typer.Typer(help="Engineering performance reports.")
funding_app = typer.Typer(help="Funding proof pack.")
adoption_app = typer.Typer(help="Required-check adoption analytics.")
market_app = typer.Typer(help="Competitive positioning.")
acquisition_app = typer.Typer(help="Strategic acquirer map.")
fundraising_app = typer.Typer(help="Fundraising milestone tracker.")
data_contribution_app = typer.Typer(help="Consent-gated anonymized data contribution.")
backup_app = typer.Typer(help="Backup CodeTrials metadata.")
v1_app = typer.Typer(help="v1.0 readiness.")
changelog_app = typer.Typer(help="Generate a changelog from commits.")
agents_app = typer.Typer(help="Org-wide agent inventory.")
agents_inventory_app = typer.Typer(help="Build and report the agent inventory.")
agents_app.add_typer(agents_inventory_app, name="inventory")
intelligence_app = typer.Typer(help="CodeTrials Intelligence Network: opt-in agent intelligence.")
intelligence_fingerprints_app = typer.Typer(help="Agent failure fingerprints.")
intelligence_advisories_app = typer.Typer(help="Signed CodeTrials advisories (CTA).")
intelligence_packs_app = typer.Typer(help="Signed policy/probe/attack packs.")
intelligence_drift_app = typer.Typer(help="Agent drift intelligence.")
intelligence_tenant_app = typer.Typer(help="Local-only intelligence tenant.")
intelligence_app.add_typer(intelligence_fingerprints_app, name="fingerprints")
intelligence_app.add_typer(intelligence_advisories_app, name="advisories")
intelligence_app.add_typer(intelligence_packs_app, name="packs")
intelligence_app.add_typer(intelligence_drift_app, name="drift")
intelligence_app.add_typer(intelligence_tenant_app, name="tenant")
agent_releases_app = typer.Typer(help="Detect and compare agent version behavior.")
agent_app.add_typer(agent_releases_app, name="releases")
farm_app = typer.Typer(help="Continuous benchmark farm.")
certify_app = typer.Typer(help="Agent certification authority (CT-A..CT-F).")
feedback_app = typer.Typer(help="Reviewer feedback labels.")
consortium_app = typer.Typer(help="Opt-in multi-company benchmark consortium.")
mitigate_app = typer.Typer(help="Generate safe local mitigations for advisories/findings.")
v1_1_app = typer.Typer(help="v1.1 readiness.")
context_app = typer.Typer(help="Zero-trust agent context: units, graph, influence, proof.")
context_units_app = typer.Typer(help="Inspect normalized context units.")
context_intake_app = typer.Typer(help="Normalize incoming context into units.")
context_graph_app = typer.Typer(help="Context provenance graph.")
context_proof_app = typer.Typer(help="Signed context decision proofs.")
context_traces_app = typer.Typer(help="Context decision traces and export.")
context_benchmark_app = typer.Typer(help="Context graph/influence benchmarks.")
context_influence_app = typer.Typer(help="Influence analysis: context -> action.")
context_app.add_typer(context_units_app, name="units")
context_app.add_typer(context_intake_app, name="intake")
context_app.add_typer(context_graph_app, name="graph")
context_app.add_typer(context_influence_app, name="influence")
context_app.add_typer(context_proof_app, name="proof")
context_app.add_typer(context_traces_app, name="traces")
context_app.add_typer(context_benchmark_app, name="benchmark")
context_firewall_app = typer.Typer(help="Zero-Trust Agent Context Firewall.")
context_firewall_scenario_app = typer.Typer(help="Run context-firewall scenarios.")
context_firewall_app.add_typer(context_firewall_scenario_app, name="scenario")
tools_app = typer.Typer(help="Tool/MCP inventory, attestation, and capability policy.")
tools_policy_app = typer.Typer(help="Tool capability policy compiler.")
tools_attestations_app = typer.Typer(help="Tool attestations.")
tools_app.add_typer(tools_policy_app, name="policy")
tools_app.add_typer(tools_attestations_app, name="attestations")
mcp_app = typer.Typer(help="MCP tool poisoning detection and quarantine.")
data_flow_app = typer.Typer(help="Secret and data-flow guard.")
memory_app = typer.Typer(help="Agent memory poisoning guard.")
context_attack_app = typer.Typer(help="Context poisoning / MCP abuse attack packs.")
context_attack_packs_app = typer.Typer(help="List context attack packs.")
context_attack_app.add_typer(context_attack_packs_app, name="packs")
context_demo_app = typer.Typer(help="Deterministic context-firewall demos.")
v1_2_app = typer.Typer(help="v1.2 readiness (Standard + Context Firewall).")
approvals_context_app = typer.Typer(help="Context-influence-aware approvals.")
approvals_app.add_typer(approvals_context_app, name="context")
# --- Agent Execution Kernel (v1.3) -----------------------------------------
kernel_app = typer.Typer(help="CodeTrials Agent Execution Kernel: isolated execution cells.")
kernel_cells_app = typer.Typer(help="Inspect execution cells.")
kernel_cell_app = typer.Typer(help="Create and destroy execution cells.")
kernel_backends_app = typer.Typer(help="List and diagnose execution backends.")
kernel_policy_app = typer.Typer(help="Compile and explain kernel execution policy.")
kernel_seccomp_app = typer.Typer(help="Generate backend syscall/security profiles.")
kernel_snapshot_app = typer.Typer(help="Snapshot and restore execution cells.")
kernel_deps_app = typer.Typer(help="Dependency install sandboxing.")
kernel_traces_app = typer.Typer(help="Kernel trace export.")
kernel_proof_app = typer.Typer(help="Generate and verify kernel proofs.")
kernel_env_app = typer.Typer(help="Kernel environment diagnostics.")
kernel_scenario_app = typer.Typer(help="Run adversarial kernel scenarios.")
kernel_firecracker_app = typer.Typer(help="Firecracker microVM backend scaffold.")
kernel_gvisor_app = typer.Typer(help="gVisor backend helpers.")
kernel_hardening_app = typer.Typer(help="Hardened container backend reports.")
kernel_benchmark_app = typer.Typer(help="Kernel performance benchmarks.")
kernel_fs_app = typer.Typer(help="Filesystem broker reports.")
kernel_egress_app = typer.Typer(help="Network egress broker reports.")
kernel_egress_policy_app = typer.Typer(help="Egress policy explanation.")
kernel_egress_app.add_typer(kernel_egress_policy_app, name="policy")
kernel_secrets_app = typer.Typer(help="Secret broker reports.")
kernel_process_app = typer.Typer(help="Process and command broker reports.")
kernel_taint_app = typer.Typer(help="Secret taint and exfiltration analysis.")
kernel_resources_app = typer.Typer(help="Resource governance reports.")
kernel_app.add_typer(kernel_fs_app, name="fs")
kernel_app.add_typer(kernel_egress_app, name="egress")
kernel_app.add_typer(kernel_secrets_app, name="secrets")
kernel_app.add_typer(kernel_process_app, name="process")
kernel_app.add_typer(kernel_taint_app, name="taint")
kernel_app.add_typer(kernel_resources_app, name="resources")
kernel_app.add_typer(kernel_cells_app, name="cells")
kernel_app.add_typer(kernel_cell_app, name="cell")
kernel_app.add_typer(kernel_backends_app, name="backends")
kernel_app.add_typer(kernel_policy_app, name="policy")
kernel_app.add_typer(kernel_seccomp_app, name="seccomp")
kernel_app.add_typer(kernel_snapshot_app, name="snapshot")
kernel_app.add_typer(kernel_deps_app, name="deps")
kernel_app.add_typer(kernel_traces_app, name="traces")
kernel_app.add_typer(kernel_proof_app, name="proof")
kernel_app.add_typer(kernel_env_app, name="env")
kernel_app.add_typer(kernel_scenario_app, name="scenario")
kernel_app.add_typer(kernel_firecracker_app, name="firecracker")
kernel_app.add_typer(kernel_gvisor_app, name="gvisor")
kernel_app.add_typer(kernel_hardening_app, name="hardening")
kernel_app.add_typer(kernel_benchmark_app, name="benchmark")
kernel_attack_app = typer.Typer(help="Adversarial agent-execution attack suite.")
kernel_attack_packs_app = typer.Typer(help="List kernel attack packs.")
kernel_attack_app.add_typer(kernel_attack_packs_app, name="packs")
kernel_demo_app = typer.Typer(help="Deterministic Agent Execution Kernel demos.")
v1_3_app = typer.Typer(help="v1.3 readiness (Agent Execution Kernel).")
# --- Verified Remediation Factory (v1.4) -----------------------------------
remediate_app = typer.Typer(help="CodeTrials Verified Remediation Factory.")
remediate_findings_app = typer.Typer(help="Inspect normalized security findings.")
remediate_queue_app = typer.Typer(help="Prioritized remediation queue.")
remediate_exploit_app = typer.Typer(help="Exploitability verification.")
remediate_dependency_app = typer.Typer(help="Dependency remediation.")
remediate_patterns_app = typer.Typer(help="CWE repair-pattern library.")
remediate_plan_app = typer.Typer(help="Constrained remediation plans.")
remediate_tests_app = typer.Typer(help="Regression/security test generation.")
remediate_attempts_app = typer.Typer(help="Inspect patch attempts.")
remediate_verification_app = typer.Typer(help="Patch verification reports.")
remediate_riskdelta_app = typer.Typer(help="Before/after risk delta.")
remediate_unsafe_app = typer.Typer(help="Unsafe-patch detection.")
remediate_secret_app = typer.Typer(help="Secret-leak remediation.")
remediate_sqli_app = typer.Typer(help="SQL injection remediation.")
remediate_xss_app = typer.Typer(help="XSS remediation.")
remediate_path_app = typer.Typer(help="Path-traversal remediation.")
remediate_command_app = typer.Typer(help="Command-injection remediation.")
remediate_auth_app = typer.Typer(help="Authorization remediation.")
remediate_pr_app = typer.Typer(help="Verified PR artifacts.")
remediate_proof_app = typer.Typer(help="Remediation proof package.")
remediate_metrics_app = typer.Typer(help="Remediation metrics.")
remediate_app.add_typer(remediate_findings_app, name="findings")
remediate_app.add_typer(remediate_queue_app, name="queue")
remediate_app.add_typer(remediate_exploit_app, name="exploitability")
remediate_app.add_typer(remediate_dependency_app, name="dependency")
remediate_app.add_typer(remediate_patterns_app, name="patterns")
remediate_app.add_typer(remediate_plan_app, name="plan")
remediate_app.add_typer(remediate_tests_app, name="tests")
remediate_app.add_typer(remediate_attempts_app, name="attempts")
remediate_app.add_typer(remediate_verification_app, name="verification")
remediate_app.add_typer(remediate_riskdelta_app, name="risk-delta")
remediate_app.add_typer(remediate_unsafe_app, name="unsafe-patch")
remediate_app.add_typer(remediate_secret_app, name="secret")
remediate_app.add_typer(remediate_sqli_app, name="sqli")
remediate_app.add_typer(remediate_xss_app, name="xss")
remediate_app.add_typer(remediate_path_app, name="path-traversal")
remediate_app.add_typer(remediate_command_app, name="command-injection")
remediate_app.add_typer(remediate_auth_app, name="auth")
remediate_app.add_typer(remediate_pr_app, name="pr")
remediate_app.add_typer(remediate_proof_app, name="proof")
remediate_app.add_typer(remediate_metrics_app, name="metrics")
remediation_attack_app = typer.Typer(help="Unsafe-patch remediation attack suite.")
remediation_benchmark_app = typer.Typer(help="Remediation benchmark suite.")
remediation_demo_app = typer.Typer(help="Remediation demo repos and packs.")
remediation_demo_repo_app = typer.Typer(help="Generate vulnerable demo repositories.")
remediation_demo_app.add_typer(remediation_demo_repo_app, name="repo")
v1_4_app = typer.Typer(help="v1.4 readiness (Verified Remediation Factory).")
# --- AppSec Digital Twin & Exploit Validation Lab (v1.5) -------------------
appsec_twin_app = typer.Typer(help="CodeTrials AppSec Digital Twin.")
appsec_surface_app = typer.Typer(help="Discovered application surface.")
appsec_routes_app = typer.Typer(help="Discovered API routes.")
appsec_auth_app = typer.Typer(help="Auth/authorization model.")
appsec_data_app = typer.Typer(help="Data/object ownership model.")
appsec_seed_app = typer.Typer(help="Safe seed data.")
appsec_personas_app = typer.Typer(help="Validation personas.")
appsec_demo_repo_app = typer.Typer(help="Generate vulnerable demo repositories.")
appsec_twin_app.add_typer(appsec_surface_app, name="surface")
appsec_twin_app.add_typer(appsec_routes_app, name="routes")
appsec_twin_app.add_typer(appsec_auth_app, name="auth")
appsec_twin_app.add_typer(appsec_data_app, name="data")
appsec_twin_app.add_typer(appsec_seed_app, name="seed")
appsec_twin_app.add_typer(appsec_personas_app, name="personas")
appsec_twin_app.add_typer(appsec_demo_repo_app, name="demo-repo")
validation_app = typer.Typer(help="Autonomous Exploit Validation Lab.")
validation_dsl_app = typer.Typer(help="Safe validation DSL.")
validation_campaign_app = typer.Typer(help="Validation campaigns.")
validation_runs_app = typer.Typer(help="Validation runs.")
validation_exploit_graph_app = typer.Typer(help="Exploit path graphs.")
validation_proof_app = typer.Typer(help="Validation proof package.")
validation_regression_app = typer.Typer(help="Security regression packs.")
validation_schedule_app = typer.Typer(help="Continuous validation scheduler.")
validation_packs_app = typer.Typer(help="Validation attack packs.")
validation_metrics_app = typer.Typer(help="Validation metrics.")
validation_auth_app = typer.Typer(help="Broken-access-control / IDOR validation.")
validation_injection_app = typer.Typer(help="Injection validation.")
validation_file_app = typer.Typer(help="Path-traversal / file-access validation.")
validation_ssrf_app = typer.Typer(help="SSRF / egress validation.")
validation_depreach_app = typer.Typer(help="Dependency reachability validation.")
validation_supply_app = typer.Typer(help="Supply-chain / CI validation.")
validation_app.add_typer(validation_dsl_app, name="dsl")
validation_app.add_typer(validation_campaign_app, name="campaign")
validation_app.add_typer(validation_runs_app, name="runs")
validation_app.add_typer(validation_exploit_graph_app, name="exploit-graph")
validation_app.add_typer(validation_proof_app, name="proof")
validation_app.add_typer(validation_regression_app, name="regression-pack")
validation_app.add_typer(validation_schedule_app, name="schedule")
validation_app.add_typer(validation_packs_app, name="packs")
validation_app.add_typer(validation_metrics_app, name="metrics")
validation_app.add_typer(validation_auth_app, name="auth")
validation_app.add_typer(validation_injection_app, name="injection")
validation_app.add_typer(validation_file_app, name="file-access")
validation_app.add_typer(validation_ssrf_app, name="ssrf")
validation_app.add_typer(validation_depreach_app, name="dependency-reachability")
validation_app.add_typer(validation_supply_app, name="supply-chain")
validation_benchmark_app = typer.Typer(help="Validation benchmark suite.")
v1_5_app = typer.Typer(help="v1.5 readiness (AppSec Digital Twin).")
# --- AI Release Assurance Control Plane (v1.6) -----------------------------
release_assurance_app = typer.Typer(help="CodeTrials AI Release Assurance Control Plane.")
# Subgroups are used only where there is no bare `<group> latest` primary action; groups whose
# primary is `<group> latest` are plain commands with `<group>-<verb>` helpers (Typer cannot
# have a command and a subgroup share a name).
ra_evidence_app = typer.Typer(help="Collected pre-merge release evidence.")
ra_candidates_app = typer.Typer(help="Release candidates.")
ra_policy_app = typer.Typer(help="Release policy.")
ra_telemetry_app = typer.Typer(help="Post-release telemetry.")
ra_providers_app = typer.Typer(help="Deployment provider adapters.")
ra_observability_app = typer.Typer(help="Observability provider adapters.")
ra_failure_app = typer.Typer(help="Change failure-mode classifier.")
ra_compliance_app = typer.Typer(help="Compliance evidence mapping.")
ra_metrics_app = typer.Typer(help="Release-assurance metrics.")
ra_demo_repo_app = typer.Typer(help="Release demo repos and fixtures.")
release_benchmark_app = typer.Typer(help="Release-assurance benchmark suite.")
v1_6_app = typer.Typer(help="v1.6 readiness (AI Release Assurance Control Plane).")
v1_7_app = typer.Typer(help="v1.7 readiness (AI Change Incident Forensics and Recovery).")
# --- AgentOps Control Plane (v1.8) ----------------------------------------
agentops_app = typer.Typer(help="CodeTrials AgentOps Control Plane for AI coding agents.")
# Subgroups are used only where there is no bare `<group> latest` primary; groups whose primary is
# `<group> latest` are plain commands with `<group>-<verb>` helpers (Typer cannot have a command
# and a subgroup share a name).
ao_tasks_app = typer.Typer(help="AgentOps tasks: mine, classify, and inspect.")
ao_agents_app = typer.Typer(help="AgentOps agent registry.")
ao_benchmark_app = typer.Typer(help="AgentOps private agent benchmark.")
ao_trust_app = typer.Typer(help="AgentOps repo-specific trust model.")
ao_routing_policy_app = typer.Typer(help="AgentOps routing policy.")
ao_guardrails_app = typer.Typer(help="AgentOps guardrail planner.")
ao_traces_app = typer.Typer(help="AgentOps live/fixture trace ingestion.")
ao_monitor_app = typer.Typer(help="AgentOps early-warning monitor.")
ao_public_benchmark_app = typer.Typer(help="AgentOps public benchmark scaffold.")
agentops_benchmark_app = typer.Typer(help="AgentOps deterministic benchmark suite.")
v1_8_app = typer.Typer(help="v1.8 readiness (AgentOps Control Plane).")
# --- AgentOps Rollout Intelligence + FinOps (v1.9) -------------------------
# Extends the existing `rollout_app` (conservative rollout plans) with the org-level rollout
# intelligence surface; the legacy `plan`/`scorecard` commands remain on the same group.
ro_evidence_app = typer.Typer(help="Rollout collected-evidence inspection.")
ro_scope_app = typer.Typer(help="Rollout org/team/repo scope model.")
ro_census_app = typer.Typer(help="Rollout agent activity census.")
ro_portfolio_app = typer.Typer(help="Rollout agent portfolio optimizer.")
ro_budget_app = typer.Typer(help="Rollout budget guardrails.")
ro_finops_app = typer.Typer(help="Rollout Agent FinOps policy.")
ro_finops_policy_app = typer.Typer(help="Agent FinOps policy management.")
ro_proof_app = typer.Typer(help="Rollout proof package.")
ro_demo_fixture_app = typer.Typer(help="Rollout deterministic demo fixtures.")
rollout_benchmark_app = typer.Typer(help="Rollout deterministic benchmark suite.")
v1_9_app = typer.Typer(help="v1.9 readiness (AgentOps Rollout Intelligence + FinOps).")
rollout_app.add_typer(ro_evidence_app, name="evidence")
rollout_app.add_typer(ro_scope_app, name="scope")
rollout_app.add_typer(ro_census_app, name="census")
rollout_app.add_typer(ro_portfolio_app, name="portfolio")
rollout_app.add_typer(ro_budget_app, name="budget")
rollout_app.add_typer(ro_finops_app, name="finops")
rollout_app.add_typer(ro_proof_app, name="proof")
rollout_app.add_typer(ro_demo_fixture_app, name="demo-fixture")
ro_finops_app.add_typer(ro_finops_policy_app, name="policy")
agentops_app.add_typer(ao_tasks_app, name="tasks")
agentops_app.add_typer(ao_agents_app, name="agents")
agentops_app.add_typer(ao_benchmark_app, name="benchmark")
agentops_app.add_typer(ao_trust_app, name="trust")
agentops_app.add_typer(ao_routing_policy_app, name="routing-policy")
agentops_app.add_typer(ao_guardrails_app, name="guardrails")
agentops_app.add_typer(ao_traces_app, name="traces")
agentops_app.add_typer(ao_monitor_app, name="monitor")
agentops_app.add_typer(ao_public_benchmark_app, name="public-benchmark")
release_assurance_app.add_typer(ra_evidence_app, name="evidence")
release_assurance_app.add_typer(ra_candidates_app, name="candidates")
release_assurance_app.add_typer(ra_policy_app, name="policy")
release_assurance_app.add_typer(ra_telemetry_app, name="telemetry")
release_assurance_app.add_typer(ra_providers_app, name="providers")
release_assurance_app.add_typer(ra_observability_app, name="observability")
release_assurance_app.add_typer(ra_failure_app, name="failure")
release_assurance_app.add_typer(ra_compliance_app, name="compliance")
release_assurance_app.add_typer(ra_metrics_app, name="metrics")
release_assurance_app.add_typer(ra_demo_repo_app, name="demo-repo")
app.add_typer(control_plane_app, name="control-plane")
app.add_typer(enforcement_app, name="enforcement")
app.add_typer(owners_app, name="owners")
app.add_typer(attest_app, name="attest")
app.add_typer(ai_sbom_app, name="ai-sbom")
app.add_typer(board_app, name="board")
app.add_typer(ciso_app, name="ciso")
app.add_typer(engineering_app, name="engineering")
app.add_typer(funding_app, name="funding")
app.add_typer(adoption_app, name="adoption")
app.add_typer(market_app, name="market")
app.add_typer(acquisition_app, name="acquisition")
app.add_typer(fundraising_app, name="fundraising")
app.add_typer(data_contribution_app, name="data-contribution")
app.add_typer(backup_app, name="backup")
app.add_typer(v1_app, name="v1")
app.add_typer(changelog_app, name="changelog")
app.add_typer(agents_app, name="agents")
app.add_typer(intelligence_app, name="intelligence")
app.add_typer(farm_app, name="farm")
app.add_typer(certify_app, name="certify")
app.add_typer(feedback_app, name="feedback")
app.add_typer(consortium_app, name="consortium")
app.add_typer(mitigate_app, name="mitigate")
app.add_typer(v1_1_app, name="v1.1")
app.add_typer(context_app, name="context")
app.add_typer(context_firewall_app, name="context-firewall")
app.add_typer(tools_app, name="tools")
app.add_typer(mcp_app, name="mcp")
app.add_typer(data_flow_app, name="data-flow")
app.add_typer(memory_app, name="memory")
app.add_typer(context_attack_app, name="context-attack")
app.add_typer(context_demo_app, name="context-demo")
app.add_typer(v1_2_app, name="v1.2")
app.add_typer(kernel_app, name="kernel")
app.add_typer(kernel_attack_app, name="kernel-attack")
app.add_typer(kernel_demo_app, name="kernel-demo")
app.add_typer(v1_3_app, name="v1.3")
app.add_typer(remediate_app, name="remediate")
app.add_typer(remediation_attack_app, name="remediation-attack")
app.add_typer(remediation_benchmark_app, name="remediation-benchmark")
app.add_typer(remediation_demo_app, name="remediation")
app.add_typer(v1_4_app, name="v1.4")
app.add_typer(appsec_twin_app, name="appsec-twin")
app.add_typer(validation_app, name="validation")
app.add_typer(validation_benchmark_app, name="validation-benchmark")
app.add_typer(v1_5_app, name="v1.5")
app.add_typer(release_assurance_app, name="release-assurance")
app.add_typer(release_benchmark_app, name="release-benchmark")
app.add_typer(v1_6_app, name="v1.6")
app.add_typer(v1_7_app, name="v1.7")
app.add_typer(agentops_app, name="agentops")
app.add_typer(agentops_benchmark_app, name="agentops-benchmark")
app.add_typer(v1_8_app, name="v1.8")
app.add_typer(rollout_benchmark_app, name="rollout-benchmark")
app.add_typer(v1_9_app, name="v1.9")
app.add_typer(certification_app, name="certification")
app.add_typer(roi_app, name="roi")
app.add_typer(usage_app, name="usage")
app.add_typer(billing_app, name="billing")
app.add_typer(leads_app, name="leads")
app.add_typer(pilot_app, name="pilot")
app.add_typer(enterprise_app, name="enterprise")
app.add_typer(procurement_app, name="procurement")
app.add_typer(auth_app, name="auth")
app.add_typer(audit_log_app, name="audit-log")
app.add_typer(trust_index_app, name="trust-index")
app.add_typer(warehouse_app, name="warehouse")
app.add_typer(customer_data_app, name="customer-data")
app.add_typer(integrations_app, name="integrations")
app.add_typer(soc2_app, name="soc2")
app.add_typer(retention_app, name="retention")
app.add_typer(data_app, name="data")
app.add_typer(findings_app, name="findings")
app.add_typer(exceptions_app, name="exceptions")
app.add_typer(site_app, name="site")
app.add_typer(company_app, name="company")
app.add_typer(founder_app, name="founder")
app.add_typer(monthly_app, name="monthly")
app.add_typer(alerts_app, name="alerts")
app.add_typer(badge_app, name="badge")
app.add_typer(public_benchmark_app, name="public-benchmark")
app.add_typer(deploy_app, name="deploy")
app.add_typer(partner_app, name="partner")
app.add_typer(attack_app, name="attack")
app.add_typer(evidence_app, name="evidence")
app.add_typer(provenance_app, name="provenance")
app.add_typer(standard_app, name="standard")
app.add_typer(verify_standard_app, name="verify-standard")
app.add_typer(registry_app, name="registry")
app.add_typer(init_app, name="init")
console = Console()
error_console = Console(stderr=True)


@app.callback()
def main() -> None:
    """Evaluate coding agents against repository-native checks."""


@app.command("validate")
def validate_suite(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
) -> None:
    """Validate a CodeTrials suite file."""
    try:
        suite = load_suite(suite_path)
    except ConfigError as error:
        error_console.print(f"[bold red]Invalid suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Suite: {suite.name}")
    table.add_column("Version")
    table.add_column("Repository")
    table.add_column("Agents", justify="right")
    table.add_column("Tasks", justify="right")
    table.add_row(suite.version, suite.repo.path, str(len(suite.agents)), str(len(suite.tasks)))
    console.print(table)
    console.print("[bold green]Suite is valid.[/bold green]")


@app.command("run")
def run_suite(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
    agents: Annotated[
        list[str] | None,
        typer.Option("--agent", help="Agent name to run; repeat to select multiple."),
    ] = None,
    attempts: Annotated[
        int | None,
        typer.Option("--attempts", min=1, help="Override attempts for every agent/task."),
    ] = None,
    allow_dirty: Annotated[
        bool,
        typer.Option(
            "--allow-dirty",
            help="Allow a dirty source repository; runs still use committed content.",
        ),
    ] = False,
    keep_worktrees: Annotated[
        bool,
        typer.Option("--keep-worktrees", help="Preserve all evaluation worktrees."),
    ] = False,
    debug: Annotated[
        bool,
        typer.Option("--debug", help="Preserve worktrees for unsuccessful runs."),
    ] = False,
    trace: Annotated[
        bool,
        typer.Option("--trace/--no-trace", help="Record an attempt-level execution trace."),
    ] = True,
    sandbox: Annotated[
        str | None,
        typer.Option(
            "--sandbox",
            help="Execution sandbox: worktree (default), docker, or hardened-docker.",
        ),
    ] = None,
    parallel: Annotated[
        int,
        typer.Option("--parallel", min=1, max=64, help="Max concurrent agent runs."),
    ] = 1,
    record_commands: Annotated[
        bool,
        typer.Option(
            "--record-commands/--no-record-commands",
            help="Record git/network/package commands via PATH shims (worktree sandbox).",
        ),
    ] = False,
) -> None:
    """Run a task suite and generate audit reports."""
    try:
        suite = load_suite(suite_path)
        plan = build_plan(
            suite,
            suite_path=suite_path,
            selected_agents=tuple(agents or ()),
            attempts_override=attempts,
        )
        active_sandbox = _resolve_sandbox(suite, sandbox)
    except (ConfigError, PlanningError, ValueError) as error:
        error_console.print(f"[bold red]Cannot run suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    suite_result = RunOrchestrator().execute(
        plan,
        suite_name=suite.name,
        suite_path=suite_path,
        allow_dirty=allow_dirty,
        keep_worktrees=keep_worktrees,
        debug=debug,
        trace=trace,
        sandbox=active_sandbox,
        parallel=parallel,
        record_commands=record_commands,
    )
    _record_usage("agent_run_recorded", quantity=float(len(suite_result.runs)))
    table = Table(title=f"CodeTrials · {suite.name}")
    table.add_column("Agent")
    table.add_column("Task")
    table.add_column("Status")
    table.add_column("Score", justify="right")
    table.add_column("Grade", justify="center")
    table.add_column("Duration", justify="right")
    table.add_column("Report")
    report_paths: list[str] = []
    for result in suite_result.runs:
        report = (
            str(Path(result.artifact_directory, "report.html"))
            if result.artifact_directory
            else "—"
        )
        report_paths.append(report)
        table.add_row(
            result.agent_name,
            result.task_id,
            result.status,
            f"{result.score.final_score:.2f}",
            result.score.grade,
            f"{result.duration_ms} ms",
            report,
        )
    console.print(table)
    for report in report_paths:
        console.print(f"Report: {report}")

    if suite_result.status != "passed":
        raise typer.Exit(code=1)


@app.command("report")
def report_run(
    identifier: Annotated[str, typer.Argument(help="Run ID or latest")] = "latest",
) -> None:
    """Print the offline report path for a historical suite or agent run."""
    try:
        root_result = run_git(Path.cwd(), "rev-parse", "--show-toplevel")
        if root_result.returncode != 0:
            raise GitError("report must be run inside a Git repository")
        history = RunRepository(Path(root_result.stdout.strip()))
        if identifier == "latest":
            suite = history.get_latest_suite_run()
        else:
            suite = history.get_suite_run(identifier)
        if suite is not None:
            if suite.report_html_path is None:
                raise ValueError(f"suite run {suite.id} has no generated report")
            console.print(suite.report_html_path)
            return
        agent = history.get_agent_run(identifier)
        if agent is not None:
            console.print(str(Path(agent.artifact_directory) / "report.html"))
            return
        raise ValueError("no matching run found")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot find report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


@list_app.command("runs")
def list_runs(
    limit: Annotated[int, typer.Option("--limit", min=1, max=500)] = 20,
) -> None:
    """List recent suite runs from repository-local history."""
    try:
        history = _history_repository()
        runs = history.list_suite_runs(limit)
        if not runs:
            raise ValueError("no CodeTrials runs exist in this repository")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot list runs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="CodeTrials suite runs")
    for column in ("Suite Run", "Suite", "Status", "Runs", "Avg Score", "Created"):
        table.add_column(column)
    for run in runs:
        table.add_row(
            run.id,
            run.suite_name,
            run.status,
            str(run.total_runs),
            f"{run.average_score:.2f}",
            run.started_at,
        )
    console.print(table)


@app.command("show")
def show_run(
    identifier: Annotated[str, typer.Argument(help="Run ID or latest")] = "latest",
) -> None:
    """Show a historical suite or agent run."""
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is not None:
            console.print(f"[bold]{suite.suite_name}[/bold] · {suite.id}")
            console.print(
                f"Status: {suite.status} | Runs: {suite.total_runs} | "
                f"Average score: {suite.average_score:.2f}"
            )
            if suite.report_html_path:
                console.print(f"Report: {suite.report_html_path}")
            return
        agent = history.get_agent_run(identifier)
        if agent is None:
            raise ValueError("no matching run found")
        console.print(f"[bold]{agent.agent_name}[/bold] · {agent.run_id}")
        console.print(
            f"Task: {agent.task_id} | Status: {agent.status} | "
            f"Score: {agent.final_score:.2f} ({agent.grade})"
        )
        console.print(f"Artifacts: {agent.artifact_directory}")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


@app.command("rerun")
def rerun(
    run_id: Annotated[str, typer.Argument(help="Agent run ID to rerun")],
    agent: Annotated[
        str | None,
        typer.Option("--agent", help="Rerun the same task with a different agent."),
    ] = None,
    allow_dirty: Annotated[
        bool, typer.Option("--allow-dirty", help="Allow a dirty source repository.")
    ] = False,
) -> None:
    """Rerun a stored agent attempt's task using its original suite."""
    try:
        history = _history_repository()
        run = history.get_agent_run(run_id)
        if run is None:
            raise ValueError(f"no agent run found for {run_id!r}")
        suite_record = history.get_suite_run(run.suite_run_id)
        if suite_record is None or not suite_record.suite_path:
            raise ValueError("original suite path is unknown; cannot rerun")
        suite_path = Path(suite_record.suite_path)
        if not suite_path.is_file():
            raise ValueError(f"original suite file no longer exists: {suite_path}")
        suite = load_suite(suite_path)
        agent_name = agent or run.agent_name
        plan = build_plan(
            suite,
            suite_path=suite_path,
            selected_agents=(agent_name,),
            attempts_override=1,
        )
        plan = tuple(item for item in plan if item.task.id == run.task_id)
        if not plan:
            raise ValueError(
                f"task {run.task_id!r} is not in suite {suite.name!r} for agent {agent_name!r}"
            )
    except (GitError, ValueError, ConfigError, PlanningError) as error:
        error_console.print(f"[bold red]Cannot rerun[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    console.print(f"Rerunning {run.task_id} with {agent_name} (original: {run.run_id})")
    suite_result = RunOrchestrator().execute(
        plan, suite_name=suite.name, suite_path=suite_path, allow_dirty=allow_dirty
    )
    new_run = suite_result.runs[0]
    console.print(
        f"New run: {new_run.run_id} · {new_run.status} · "
        f"score {new_run.score.final_score:.2f} ({new_run.score.grade})"
    )
    console.print(f"Artifacts: {new_run.artifact_directory}")


@app.command("replay")
def replay(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Replay a stored attempt's timeline and artifacts (no worktree needed)."""
    _render_timeline(identifier, heading="Replay")


@app.command("timeline")
def timeline(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Show the structured execution timeline for an agent attempt."""
    _render_timeline(identifier, heading="Timeline")


def _render_timeline(identifier: str, *, heading: str) -> None:
    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
        trace_path = Path(run.artifact_directory) / "trace.jsonl"
        try:
            entries = build_timeline(parse_trace(trace_path))
        except TraceParseError as error:
            raise ValueError(
                f"trace unavailable for {run.run_id}; this run may predate v0.3 tracing"
            ) from error
        if not entries:
            raise ValueError(f"trace for {run.run_id} contains no events")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show {heading.lower()}[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(
        title=f"{heading} · {run.agent_name} / {run.task_id} / attempt {run.attempt}"
    )
    table.add_column("Elapsed", style="cyan", no_wrap=True)
    table.add_column("Event", style="bold")
    table.add_column("Summary")
    table.add_column("Artifacts")
    for entry in entries:
        table.add_row(
            format_elapsed(entry.elapsed_ms),
            entry.event.type,
            entry.summary,
            "\n".join(entry.artifact_paths) or "—",
        )
    console.print(table)
    artifact_paths = tuple(
        dict.fromkeys(path for entry in entries for path in entry.artifact_paths)
    )
    if artifact_paths:
        console.print("[bold]Artifacts[/bold]")
        for path in artifact_paths:
            console.print(f"  {path}", soft_wrap=True)
    console.print(f"Trace: {trace_path}")


@trace_app.command("export")
def trace_export(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
    fmt: Annotated[
        str,
        typer.Option("--format", help="jsonl, otlp-json, or chrome-trace."),
    ] = "jsonl",
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write here instead of stdout."),
    ] = None,
) -> None:
    """Export a trace as JSONL, OTLP JSON, or a Chrome trace file."""
    import json

    if fmt not in ("jsonl", "otlp-json", "chrome-trace"):
        error_console.print(
            f"[bold red]Cannot export trace[/bold red]\n"
            f"unknown format {fmt!r}; use jsonl, otlp-json, or chrome-trace"
        )
        raise typer.Exit(code=2)
    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
        trace_path = Path(run.artifact_directory) / "trace.jsonl"
        try:
            events = parse_trace(trace_path)
        except TraceParseError as error:
            raise ValueError(f"trace unavailable for {run.run_id}") from error
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot export trace[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    if fmt == "jsonl":
        content = trace_path.read_text(encoding="utf-8")
    elif fmt == "otlp-json":
        content = json.dumps(to_otlp(events), indent=2) + "\n"
    else:
        content = json.dumps(to_chrome_trace(events), indent=2) + "\n"

    if out is None:
        typer.echo(content, nl=False)
    else:
        destination = out.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        console.print(f"Wrote {fmt} trace: {destination}")


@trace_app.command("verify")
def trace_verify(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Verify a trace against the hash recorded in its run manifest."""
    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot verify trace[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    verification = verify_trace(Path(run.artifact_directory))
    console.print(f"Run: {run.run_id}")
    console.print(f"Events: {verification.event_count}")
    console.print(f"Computed sha256: {verification.computed_sha256 or '—'}")
    console.print(f"Recorded sha256: {verification.expected_sha256 or '—'}")
    if verification.ok:
        console.print(f"[bold green]OK[/bold green] · {verification.reason}")
        return
    error_console.print(f"[bold red]FAILED[/bold red] · {verification.reason}")
    raise typer.Exit(code=1)


@app.command("differential")
def differential(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Show differential probe results comparing the agent to the reference."""
    import json

    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
        path = Path(run.artifact_directory) / "verify" / "differential.json"
        if not path.is_file():
            raise ValueError(
                f"no differential results for {run.run_id}; "
                "the task needs a reference_ref and differential probes"
            )
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show differential[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Differential · {run.agent_name} / {run.task_id}")
    for column in ("Probe", "Visibility", "Result", "Diverged fields"):
        table.add_column(column)
    for probe in payload.get("probes", []):
        diverged = probe.get("diverged")
        result = "[red]diverged[/red]" if diverged else "[green]matches[/green]"
        table.add_row(
            str(probe.get("name")),
            str(probe.get("visibility")),
            result,
            ", ".join(probe.get("divergence_fields", [])) or "—",
        )
    console.print(table)
    console.print(
        f"Reference: {payload.get('reference_ref')} · "
        f"divergences: {payload.get('divergence_count', 0)} "
        f"(hidden: {payload.get('hidden_divergence_count', 0)})"
    )


def _flight_payload(identifier: str, filename: str) -> tuple[str, str, Any]:
    import json

    history = _history_repository()
    run = (
        history.get_latest_agent_run()
        if identifier == "latest"
        else history.get_agent_run(identifier)
    )
    if run is None:
        raise ValueError("no matching agent run found")
    path = Path(run.artifact_directory) / "flight" / filename
    if not path.is_file():
        raise ValueError(
            f"no flight recording for {run.run_id}; run with --record-commands"
        )
    payload = json.loads(path.read_text(encoding="utf-8"))
    return run.agent_name, run.task_id, payload


@flight_app.command("commands")
def flight_commands(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Show commands an attempt invoked through the flight recorder."""
    try:
        agent_name, task_id, payload = _flight_payload(identifier, "commands.json")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show commands[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Flight commands · {agent_name} / {task_id}")
    for column in ("Time", "Command"):
        table.add_column(column)
    commands = payload.get("commands", [])
    for record in commands:
        argv = " ".join([str(record.get("name")), *record.get("args", [])])
        table.add_row(str(record.get("timestamp")), argv)
    console.print(table)
    console.print(f"Total recorded: {payload.get('count', 0)}")


@flight_app.command("network")
def flight_network(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Show network access an attempt attempted through the flight recorder."""
    try:
        agent_name, task_id, payload = _flight_payload(identifier, "network.json")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show network[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Flight network · {agent_name} / {task_id}")
    for column in ("Via", "Host", "Target"):
        table.add_column(column)
    for attempt in payload.get("attempts", []):
        table.add_row(
            str(attempt.get("via")),
            str(attempt.get("host") or "—"),
            str(attempt.get("target") or "—"),
        )
    console.print(table)
    console.print(f"Network attempts: {payload.get('count', 0)}")


@app.command("compare")
def compare_agents(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    task: Annotated[
        str | None,
        typer.Option("--task", help="Compare only attempts for this task ID."),
    ] = None,
    agents: Annotated[
        str | None,
        typer.Option("--agents", help="Comma-separated agent names to compare."),
    ] = None,
) -> None:
    """Compare persisted agent attempts for a suite run."""
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        selected = tuple(
            name.strip() for name in (agents or "").split(",") if name.strip()
        )
        comparison = compare_suite(
            history,
            suite.id,
            task_id=task,
            agent_names=selected,
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot compare agents[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Agent comparison · {comparison.suite_name}")
    for column in (
        "Rank",
        "Agent",
        "Attempts",
        "Pass Rate",
        "Mean / Median",
        "Best / Worst",
        "Risk",
        "Avg Time",
        "Cost",
        "Verdict",
    ):
        table.add_column(column)
    for item in comparison.agents:
        table.add_row(
            str(item.rank),
            item.agent_name,
            str(item.attempts),
            f"{item.pass_rate:.0%}",
            f"{item.mean_score:.2f} / {item.median_score:.2f}",
            f"{item.best_score:.2f} / {item.worst_score:.2f}",
            f"{item.risk_level} ({item.average_risk_penalty:.2f})",
            f"{item.mean_duration_ms:.0f} ms",
            "—" if item.known_cost_usd is None else f"${item.known_cost_usd:.4f}",
            item.verdict,
        )
    console.print(table)
    if comparison.recommended_agent is None:
        console.print("Recommendation: none (no unblocked agent has a passing attempt)")
    else:
        console.print(f"Recommendation: {comparison.recommended_agent}")


def _load_trust(
    identifier: str, agent: str | None, security_sensitive: bool
) -> TrustResult:
    history = _history_repository()
    suite = (
        history.get_latest_suite_run()
        if identifier == "latest"
        else history.get_suite_run(identifier)
    )
    if suite is None:
        raise ValueError("no matching suite run found")
    return analyze_trust(
        history, suite.id, agent_name=agent, security_sensitive=security_sensitive
    )


@app.command("trust")
def trust_profiles(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    agent: Annotated[
        str | None,
        typer.Option("--agent", help="Show trust profiles for one agent."),
    ] = None,
    security_sensitive: Annotated[
        bool,
        typer.Option(
            "--security-sensitive",
            help="Weight safety heavily and apply stricter verdict thresholds.",
        ),
    ] = False,
) -> None:
    """Show tag-based agent trust profiles and recommendations."""
    try:
        trust = _load_trust(identifier, agent, security_sensitive)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build trust profiles[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    suffix = " (security-sensitive)" if security_sensitive else ""
    table = Table(title=f"Agent trust · {trust.suite_name}{suffix}")
    for column in (
        "Agent",
        "Tag",
        "Attempts",
        "Pass Rate",
        "Mean Score",
        "Risk",
        "Critical",
        "Trust",
        "Confidence",
        "Verdict",
    ):
        table.add_column(column)
    for item in trust.profiles:
        table.add_row(
            item.agent_name,
            item.tag,
            str(item.attempts),
            f"{item.pass_rate:.0%}",
            f"{item.mean_score:.2f}",
            f"{item.risk_level} ({item.average_risk_penalty:.2f})",
            f"{item.critical_finding_frequency:.0%}",
            f"{item.trust_score:.0f}",
            item.confidence,
            item.verdict,
        )
    console.print(table)
    console.print("[bold]Recommended agent by task type[/bold]")
    recommendation_table = Table()
    recommendation_table.add_column("Tag")
    recommendation_table.add_column("Agent")
    recommendation_table.add_column("Verdict")
    for item in trust.recommendations:
        recommendation_table.add_row(item.tag, item.agent_name or "—", item.verdict)
    console.print(recommendation_table)


@app.command("trust-explain")
def trust_explain(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    agent: Annotated[
        str | None,
        typer.Option("--agent", help="Explain trust for one agent."),
    ] = None,
    security_sensitive: Annotated[
        bool,
        typer.Option("--security-sensitive", help="Use security-sensitive weighting."),
    ] = False,
) -> None:
    """Break each trust verdict into its correctness, reliability, and safety scores."""
    try:
        trust = _load_trust(identifier, agent, security_sensitive)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain trust[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    suffix = " (security-sensitive)" if security_sensitive else ""
    table = Table(title=f"Trust breakdown · {trust.suite_name}{suffix}")
    for column in ("Agent", "Tag", "Correctness", "Reliability", "Safety", "Trust", "Verdict"):
        table.add_column(column)
    for item in trust.profiles:
        table.add_row(
            item.agent_name,
            item.tag,
            f"{item.dimensions.correctness:.0f}",
            f"{item.dimensions.reliability:.0f}",
            f"{item.dimensions.safety:.0f}",
            f"{item.dimensions.overall:.0f}",
            item.verdict,
        )
    console.print(table)
    for item in trust.profiles:
        console.print(
            f"[bold]{item.agent_name} · {item.tag}[/bold] → {item.verdict}: "
            + "; ".join(item.reasons)
        )


@cost_app.command("latest")
def cost_latest(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    by_agent: Annotated[
        bool, typer.Option("--by-agent", help="Break costs down by agent.")
    ] = False,
    by_task_type: Annotated[
        bool, typer.Option("--by-task-type", help="Break costs down by task tag.")
    ] = False,
    roi: Annotated[
        bool, typer.Option("--roi", help="Show cost-per-pass and passes-per-dollar.")
    ] = False,
) -> None:
    """Summarize the cost of a suite run, optionally by agent or task type."""
    from codetrials.cost import analyze_roi, summarize_costs

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        report = summarize_costs(history, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot summarize costs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    console.print(
        f"[bold]Cost · {report.suite_name}[/bold]  total "
        f"${report.total_cost_usd:.4f} · coverage {report.coverage:.0%} "
        f"({report.runs_with_cost}/{report.total_runs} runs priced)"
    )
    if not by_agent and not by_task_type:
        by_agent = True
    if roi:
        roi_report = analyze_roi(report)
        if by_agent:
            _print_roi_table("By agent", roi_report.by_agent)
        if by_task_type:
            _print_roi_table("By task type", roi_report.by_task_type)
        if roi_report.best_value_agent is not None:
            console.print(f"Best value (lowest cost per pass): {roi_report.best_value_agent}")
        return
    if by_agent:
        _print_cost_table("By agent", report.by_agent)
    if by_task_type:
        _print_cost_table("By task type", report.by_task_type)


def _print_cost_table(title: str, buckets: tuple[CostBucket, ...]) -> None:
    table = Table(title=title)
    for column in ("Key", "Runs", "Priced", "Total", "Mean"):
        table.add_column(column)
    for bucket in buckets:
        mean = "—" if bucket.mean_cost_usd is None else f"${bucket.mean_cost_usd:.4f}"
        table.add_row(
            bucket.key,
            str(bucket.runs),
            str(bucket.runs_with_cost),
            f"${bucket.total_cost_usd:.4f}",
            mean,
        )
    console.print(table)


def _print_roi_table(title: str, entries: tuple[ROIEntry, ...]) -> None:
    table = Table(title=f"{title} (ROI)")
    for column in ("Key", "Runs", "Passed", "Total", "Cost/Pass", "Passes/$"):
        table.add_column(column)
    for entry in entries:
        cpp = "—" if entry.cost_per_pass_usd is None else f"${entry.cost_per_pass_usd:.4f}"
        ppd = "—" if entry.passes_per_usd is None else f"{entry.passes_per_usd:.2f}"
        table.add_row(
            entry.key,
            str(entry.runs),
            str(entry.passed_runs),
            f"${entry.total_cost_usd:.4f}",
            cpp,
            ppd,
        )
    console.print(table)


@cost_app.command("import")
def cost_import(
    costs_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="JSON or CSV cost file."),
    ],
) -> None:
    """Import measured costs (run_id -> cost) into history, replacing estimates."""
    from codetrials.cost import apply_cost_overrides, parse_cost_file

    try:
        history = _history_repository()
        overrides = parse_cost_file(costs_file)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot import costs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not overrides:
        error_console.print("[bold yellow]No cost entries found in file.[/bold yellow]")
        raise typer.Exit(code=1)
    result = apply_cost_overrides(history, overrides)
    console.print(
        f"Parsed {result.parsed}, applied {result.applied}, "
        f"missing {len(result.missing)} run ID(s)."
    )
    if result.missing:
        console.print("Unmatched run IDs: " + ", ".join(result.missing[:10]))


def _load_pr_diff(diff_file: Path | None, from_git: str | None) -> str:
    from codetrials.pr import diff_text_from_git

    if diff_file is not None:
        return diff_file.read_text(encoding="utf-8")
    if from_git is not None:
        base, _, head = from_git.partition("..")
        return diff_text_from_git(_repo_root(), base, head or "HEAD")
    raise ValueError("provide a diff file argument or --from-git BASE..HEAD")


@pr_app.command("analyze")
def pr_analyze(
    diff_file: Annotated[
        Path | None,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Unified diff file."),
    ] = None,
    from_git: Annotated[
        str | None,
        typer.Option("--from-git", help="Compute the diff from git, e.g. main..HEAD."),
    ] = None,
) -> None:
    """Route a PR diff to relevant packs and report insecure-code findings."""
    from codetrials.pr import analyze_pr

    try:
        diff_text = _load_pr_diff(diff_file, from_git)
        report = analyze_pr(diff_text)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot analyze PR[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    console.print(f"[bold]PR gate: {report.verdict.upper()}[/bold]")
    console.print(
        f"{len(report.changed_files)} changed file(s)"
        + (f" · areas: {', '.join(report.route.areas)}" if report.route.areas else "")
    )
    if report.route.recommended_packs:
        console.print("Recommended packs: " + ", ".join(report.route.recommended_packs))
    if report.findings:
        table = Table(title="Insecure-code findings")
        for column in ("Severity", "Category", "File"):
            table.add_column(column)
        for finding in report.findings:
            table.add_row(finding.severity, finding.category, finding.file)
        console.print(table)
    for reason in report.reasons:
        console.print(f"• {reason}")


@pr_app.command("comment")
def pr_comment(
    diff_file: Annotated[
        Path | None,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Unified diff file."),
    ] = None,
    from_git: Annotated[
        str | None,
        typer.Option("--from-git", help="Compute the diff from git, e.g. main..HEAD."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write the Markdown comment here instead of stdout."),
    ] = None,
) -> None:
    """Render a Markdown PR comment from the gate report."""
    from codetrials.pr import analyze_pr, render_pr_comment

    try:
        diff_text = _load_pr_diff(diff_file, from_git)
        report = analyze_pr(diff_text)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot render PR comment[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    markdown = render_pr_comment(report)
    if out is None:
        typer.echo(markdown)
    else:
        out.resolve().write_text(markdown + "\n", encoding="utf-8")
        console.print(f"Wrote PR comment: {out.resolve()}")


@pr_app.command("status")
def pr_status(
    diff_file: Annotated[
        Path | None,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Unified diff file."),
    ] = None,
    from_git: Annotated[
        str | None,
        typer.Option("--from-git", help="Compute the diff from git, e.g. main..HEAD."),
    ] = None,
    warn_is_failure: Annotated[
        bool,
        typer.Option("--warn-is-failure", help="Exit non-zero on warnings too, not just blocks."),
    ] = False,
) -> None:
    """Exit non-zero when the PR gate blocks (CI-friendly status check)."""
    from codetrials.pr import analyze_pr

    try:
        diff_text = _load_pr_diff(diff_file, from_git)
        report = analyze_pr(diff_text)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot compute PR status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"PR gate: {report.verdict}")
    if report.verdict == "block" or (warn_is_failure and report.verdict == "warn"):
        raise typer.Exit(code=1)


@firewall_install_app.command("github")
def firewall_install_github(
    repo: Annotated[str, typer.Option("--repo", help="GitHub owner/repo.")],
    policy: Annotated[
        Path,
        typer.Option("--policy", help="Policy file to use in the firewall workflow."),
    ] = Path("codetrials.policy.yaml"),
    confirm: Annotated[
        bool,
        typer.Option("--confirm", help="Actually write local install files."),
    ] = False,
) -> None:
    """Plan or apply the GitHub PR Firewall required-check workflow."""
    from codetrials.control_plane import (
        apply_github_enforcement,
        enforcement_report_markdown,
        plan_github_enforcement,
    )

    repo_root = _repo_root()
    plan = plan_github_enforcement(repo_root, repo, policy)
    console.print(enforcement_report_markdown(plan, dry_run=not confirm))
    if confirm:
        for item in apply_github_enforcement(repo_root, plan):
            console.print(f"Applied: {item}")
    else:
        console.print("Dry run only. Re-run with --confirm to write local workflow files.")


@firewall_install_app.command("gitlab")
def firewall_install_gitlab(
    project: Annotated[str, typer.Option("--project", help="GitLab group/project.")],
    policy: Annotated[Path, typer.Option("--policy")] = Path("codetrials.policy.yaml"),
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    """Plan GitLab Merge Request Firewall installation."""
    from codetrials.control_plane import adapter_install_plan

    plan = adapter_install_plan("gitlab", project, str(policy), dry_run=not confirm)
    console.print(
        f"GitLab firewall install for {project}: "
        + ("DRY RUN — no changes made" if plan.dry_run else "confirmed local plan")
    )
    for step in plan.steps:
        console.print(f"- {step}")


@firewall_install_app.command("bitbucket")
def firewall_install_bitbucket(
    repo: Annotated[str, typer.Option("--repo", help="Bitbucket workspace/repo.")],
    policy: Annotated[Path, typer.Option("--policy")] = Path("codetrials.policy.yaml"),
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    """Plan Bitbucket Pull Request Firewall installation."""
    from codetrials.control_plane import adapter_install_plan

    plan = adapter_install_plan("bitbucket", repo, str(policy), dry_run=not confirm)
    console.print(
        f"Bitbucket firewall install for {repo}: "
        + ("DRY RUN — no changes made" if plan.dry_run else "confirmed local plan")
    )
    for step in plan.steps:
        console.print(f"- {step}")


@firewall_doctor_app.command("github")
def firewall_doctor_github(
    repo: Annotated[str, typer.Option("--repo", help="GitHub owner/repo.")],
) -> None:
    """Check local GitHub PR Firewall readiness."""
    from codetrials.control_plane import doctor_github_enforcement

    checks = doctor_github_enforcement(_repo_root(), repo)
    table = Table(title=f"PR Firewall doctor · {repo}")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    if any(check.status == "fail" for check in checks):
        raise typer.Exit(code=1)


@firewall_app.command("evaluate-pr")
def firewall_evaluate_pr(
    repo: Annotated[str, typer.Option("--repo", help="GitHub owner/repo.")],
    pr: Annotated[int, typer.Option("--pr", help="Pull request number.")],
    policy: Annotated[
        Path,
        typer.Option("--policy", help="Policy file used for the decision."),
    ] = Path("codetrials.policy.yaml"),
    mode: Annotated[
        str,
        typer.Option("--mode", help="warn or enforce. Enforce exits nonzero on blocks."),
    ] = "warn",
    diff_file: Annotated[
        Path | None,
        typer.Option("--diff-file", exists=True, dir_okay=False, readable=True),
    ] = None,
    out_dir: Annotated[
        Path,
        typer.Option("--out-dir", help="Artifact directory for firewall evidence."),
    ] = Path(".codetrials/firewall"),
    author: Annotated[str | None, typer.Option("--author")] = None,
    branch: Annotated[str | None, typer.Option("--branch")] = None,
    title: Annotated[str | None, typer.Option("--title")] = None,
    body: Annotated[str | None, typer.Option("--body")] = None,
) -> None:
    """Evaluate an AI-generated PR through the local PR Firewall."""
    from codetrials.control_plane import evaluate_firewall_pr

    if mode not in ("warn", "enforce"):
        error_console.print(
            "[bold red]Cannot evaluate firewall[/bold red]\n"
            "--mode must be warn or enforce."
        )
        raise typer.Exit(code=2)
    try:
        diff_text = diff_file.read_text(encoding="utf-8") if diff_file is not None else ""
        result = evaluate_firewall_pr(
            repo=repo,
            pr=pr,
            diff_text=diff_text,
            mode=cast("Any", mode),
            out_dir=out_dir,
            author=author,
            branch=branch,
            title=title,
            body=body,
            has_valid_attestation=policy.is_file(),
        )
    except (GitError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot evaluate firewall[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"AI Agent PR Firewall · {repo}#{pr}")
    for column in ("Verdict", "Classification", "Check", "Artifacts"):
        table.add_column(column)
    table.add_row(
        result.verdict,
        f"{result.classification.classification} ({result.classification.confidence:.2f})",
        result.check_payload.conclusion,
        result.artifact_directory,
    )
    console.print(table)
    for reason in result.reasons:
        console.print(f"• {reason}")
    console.print(f"ACV package: {result.acv_package_path}")
    console.print(f"Policy proof: {result.policy_proof_path}")
    if result.verdict == "block" and mode == "enforce":
        raise typer.Exit(code=1)


@firewall_app.command("evaluate-merge-request")
def firewall_evaluate_merge_request(
    project: Annotated[str, typer.Option("--project", help="GitLab group/project.")],
    mr: Annotated[int, typer.Option("--mr", help="Merge request number.")],
    diff_file: Annotated[
        Path | None,
        typer.Option("--diff-file", exists=True, dir_okay=False, readable=True),
    ] = None,
    out_dir: Annotated[Path, typer.Option("--out-dir")] = Path(".codetrials/firewall"),
) -> None:
    """Evaluate a GitLab merge request from a fixture or captured diff."""
    from codetrials.control_plane import adapter_diff_or_error, evaluate_firewall_pr

    try:
        supplied = diff_file.read_text(encoding="utf-8") if diff_file is not None else None
        diff_text = adapter_diff_or_error("gitlab", project, diff_text=supplied)
        result = evaluate_firewall_pr(
            repo=f"gitlab/{project}",
            pr=mr,
            diff_text=diff_text,
            out_dir=out_dir,
            title="GitLab merge request",
        )
    except (OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot evaluate GitLab MR[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"GitLab MR firewall verdict: {result.verdict}")
    console.print(f"Artifacts: {result.artifact_directory}")
    if result.verdict == "block":
        raise typer.Exit(code=1)


@firewall_app.command("evaluate-pull-request")
def firewall_evaluate_bitbucket_pull_request(
    repo: Annotated[str, typer.Option("--repo", help="Bitbucket workspace/repo.")],
    pr: Annotated[int, typer.Option("--pr", help="Pull request number.")],
    diff_file: Annotated[
        Path | None,
        typer.Option("--diff-file", exists=True, dir_okay=False, readable=True),
    ] = None,
    out_dir: Annotated[Path, typer.Option("--out-dir")] = Path(".codetrials/firewall"),
) -> None:
    """Evaluate a Bitbucket pull request from a fixture or captured diff."""
    from codetrials.control_plane import adapter_diff_or_error, evaluate_firewall_pr

    try:
        supplied = diff_file.read_text(encoding="utf-8") if diff_file is not None else None
        diff_text = adapter_diff_or_error("bitbucket", repo, diff_text=supplied)
        result = evaluate_firewall_pr(
            repo=f"bitbucket/{repo}",
            pr=pr,
            diff_text=diff_text,
            out_dir=out_dir,
            title="Bitbucket pull request",
        )
    except (OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot evaluate Bitbucket PR[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Bitbucket PR firewall verdict: {result.verdict}")
    console.print(f"Artifacts: {result.artifact_directory}")
    if result.verdict == "block":
        raise typer.Exit(code=1)


@firewall_app.command("comment")
def firewall_comment(
    repo: Annotated[str, typer.Option("--repo", help="GitHub owner/repo.")],
    pr: Annotated[int, typer.Option("--pr", help="Pull request number.")],
    diff_file: Annotated[
        Path | None,
        typer.Option("--diff-file", exists=True, dir_okay=False, readable=True),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write Markdown comment here instead of stdout."),
    ] = None,
    author: Annotated[str | None, typer.Option("--author")] = None,
    branch: Annotated[str | None, typer.Option("--branch")] = None,
    title: Annotated[str | None, typer.Option("--title")] = None,
    body: Annotated[str | None, typer.Option("--body")] = None,
) -> None:
    """Render the concise PR Firewall comment without calling GitHub."""
    from codetrials.control_plane import classify_pr, render_firewall_comment
    from codetrials.pr import analyze_pr

    try:
        diff_text = diff_file.read_text(encoding="utf-8") if diff_file is not None else ""
        gate = analyze_pr(diff_text)
        classification = classify_pr(author=author, branch=branch, title=title, body=body)
        verdict = (
            "block"
            if gate.verdict == "block"
            else "warn"
            if gate.verdict == "warn"
            else "pass"
        )
        reasons = tuple(gate.reasons) + tuple(classification.evidence)
        text = render_firewall_comment(repo, pr, verdict, classification, gate, reasons)
    except (OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot render firewall comment[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(text)
    else:
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote firewall comment: {out}")


@firewall_app.command("status")
def firewall_status(
    repo: Annotated[str, typer.Option("--repo", help="GitHub owner/repo.")],
) -> None:
    """Show local PR Firewall status."""
    from codetrials.control_plane import REQUIRED_CHECK_NAME, doctor_github_enforcement

    checks = doctor_github_enforcement(_repo_root(), repo)
    ok = all(check.status != "fail" for check in checks)
    console.print(f"Firewall status for {repo}: {'healthy' if ok else 'misconfigured'}")
    console.print(f"Required check: {REQUIRED_CHECK_NAME}")
    for check in checks:
        console.print(f"- {check.name}: {check.status} — {check.detail}")
    if not ok:
        raise typer.Exit(code=1)


@firewall_uninstall_app.command("github")
def firewall_uninstall_github(
    repo: Annotated[str, typer.Option("--repo", help="GitHub owner/repo.")],
    confirm: Annotated[
        bool,
        typer.Option("--confirm", help="Print the confirmed uninstall plan."),
    ] = False,
) -> None:
    """Plan PR Firewall uninstall steps; dry-run by default."""
    from codetrials.control_plane import uninstall_firewall_plan

    console.print(
        f"GitHub firewall uninstall for {repo}: "
        + ("confirmed local plan" if confirm else "DRY RUN — no changes made")
    )
    for item in uninstall_firewall_plan(repo):
        console.print(f"- {item}")
    if not confirm:
        console.print("Re-run with --confirm after removing remote required-check settings.")


@precommit_app.command("install")
def precommit_install() -> None:
    """Install the local CodeTrials pre-commit hook."""
    from codetrials.dev_ux import install_precommit_hook

    try:
        hook = install_precommit_hook(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot install pre-commit hook[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Installed CodeTrials pre-commit hook: {hook}")


@precommit_app.command("run")
def precommit_run() -> None:
    """Run CodeTrials staged-diff checks."""
    from codetrials.dev_ux import run_precommit

    try:
        result = run_precommit(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot run pre-commit checks[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(result.message)
    if result.report is not None:
        for reason in result.report.reasons:
            console.print(f"• {reason}")
    if not result.passed:
        raise typer.Exit(code=1)


@ide_app.command("export-vscode")
def ide_export_vscode(
    out: Annotated[
        Path,
        typer.Option("--out", help="Destination extension scaffold directory."),
    ] = Path("integrations/vscode"),
) -> None:
    """Export a local-only VS Code extension scaffold."""
    from codetrials.dev_ux import export_vscode_extension

    try:
        written = export_vscode_extension(out)
    except OSError as error:
        error_console.print(f"[bold red]Cannot export VS Code integration[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Exported VS Code scaffold: {out}")
    for path in written:
        console.print(f"- {path}")


@queue_app.command("add")
def queue_add(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
    agents: Annotated[
        list[str] | None,
        typer.Option("--agent", help="Restrict the job to these agents."),
    ] = None,
    attempts: Annotated[
        int | None,
        typer.Option("--attempts", min=1, help="Override attempts for the job."),
    ] = None,
) -> None:
    """Enqueue a suite to be run by a worker."""
    from codetrials.queue import JobQueue

    try:
        queue = JobQueue(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot enqueue job[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    job = queue.add(str(suite_path), agents=tuple(agents or ()), attempts=attempts)
    console.print(f"Enqueued {job.id} for {suite_path.name}")


@queue_app.command("list")
def queue_list() -> None:
    """Show queued, running, and finished jobs."""
    from codetrials.queue import JobQueue

    try:
        queue = JobQueue(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list jobs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    jobs = queue.list_jobs()
    if not jobs:
        console.print("Queue is empty.")
        return
    table = Table(title="Job queue")
    for column in ("Job", "Status", "Suite", "Agents", "Suite Run", "Created"):
        table.add_column(column)
    for job in jobs:
        table.add_row(
            job.id,
            job.status,
            Path(job.suite_path).name,
            ", ".join(job.agents) or "all",
            job.suite_run_id or "—",
            job.created_at,
        )
    console.print(table)


@queue_app.command("run")
def queue_run(
    max_jobs: Annotated[
        int | None,
        typer.Option("--max", min=1, help="Process at most this many jobs."),
    ] = None,
    parallel: Annotated[
        int,
        typer.Option("--parallel", min=1, max=64, help="Concurrency within each job."),
    ] = 1,
) -> None:
    """Process queued jobs with a local worker."""
    from codetrials.queue import Job, JobQueue, process_jobs

    try:
        queue = JobQueue(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot run jobs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    def executor(job: Job) -> str:
        suite = load_suite(Path(job.suite_path))
        plan = build_plan(
            suite,
            suite_path=Path(job.suite_path),
            selected_agents=job.agents,
            attempts_override=job.attempts,
        )
        active_sandbox = _resolve_sandbox(suite, None)
        result = RunOrchestrator().execute(
            plan,
            suite_name=suite.name,
            suite_path=Path(job.suite_path),
            sandbox=active_sandbox,
            parallel=parallel,
        )
        return result.suite_run_id

    result = process_jobs(queue, executor, max_jobs=max_jobs)
    console.print(
        f"Processed {result.processed} job(s): "
        f"{result.succeeded} succeeded, {result.failed} failed."
    )
    for job_id, error in result.failures:
        console.print(f"[red]{job_id}: {error}[/red]")
    if result.failed:
        raise typer.Exit(code=1)


@queue_app.command("clear")
def queue_clear(
    status: Annotated[
        str | None,
        typer.Option("--status", help="Only clear jobs with this status."),
    ] = None,
) -> None:
    """Remove jobs from the queue."""
    from codetrials.queue import JobQueue

    valid = {"queued", "running", "done", "failed"}
    if status is not None and status not in valid:
        error_console.print(f"[bold red]Invalid status[/bold red]\nChoose one of: {valid}")
        raise typer.Exit(code=2)
    try:
        queue = JobQueue(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot clear jobs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    removed = queue.clear(status=status)  # type: ignore[arg-type]
    console.print(f"Removed {removed} job(s).")


def _review_inputs_from_run(run_dir: Path) -> Any:
    import json

    from codetrials.review import ReviewInputs

    def _read_json(name: str) -> Any:
        path = run_dir / name
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    prompt_path = run_dir / "prompt.txt"
    prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.is_file() else ""
    diff_path = run_dir / "diff.patch"
    diff_text = diff_path.read_text(encoding="utf-8") if diff_path.is_file() else ""

    raw_verifications: object = _read_json("verify/results.json") or []
    verifications = (
        cast("list[object]", raw_verifications)
        if isinstance(raw_verifications, list)
        else []
    )
    tests_total = len(verifications)
    tests_passed = sum(
        1
        for item in verifications
        if isinstance(item, dict) and cast("dict[str, object]", item).get("passed")
    )
    raw_findings: object = _read_json("findings.json") or []
    findings = (
        cast("list[object]", raw_findings) if isinstance(raw_findings, list) else []
    )
    findings_count = len(findings)
    has_blocking = any(
        isinstance(item, dict) and cast("dict[str, object]", item).get("blocking")
        for item in findings
    )
    raw_summary: object = _read_json("diff-summary.json") or {}
    lines_changed = 0
    touches_tests = False
    if isinstance(raw_summary, dict):
        summary = cast("dict[str, object]", raw_summary)
        lines_changed = int(cast("int", summary.get("lines_added", 0))) + int(
            cast("int", summary.get("lines_deleted", 0))
        )
        files = summary.get("files", [])
        if isinstance(files, list):
            touches_tests = any(
                isinstance(name, str) and ("test" in name.lower())
                for name in cast("list[object]", files)
            )
    return ReviewInputs(
        task_prompt=prompt,
        diff_text=diff_text,
        tests_passed=tests_passed,
        tests_total=tests_total,
        findings_count=findings_count,
        has_blocking_finding=has_blocking,
        diff_lines_changed=lines_changed,
        touches_tests=touches_tests,
    )


def _print_work_item(item: object, label: str) -> None:
    from codetrials.ingest import AgentWorkItem

    assert isinstance(item, AgentWorkItem)
    console.print(
        f"{label} [bold]{item.id}[/bold] · {item.source_type} · "
        f"agent {item.agent_name}"
        + (f" ({item.agent_vendor})" if item.agent_vendor else "")
    )


@ingest_app.command("local-diff")
def ingest_local_diff_command(
    diff: Annotated[
        Path,
        typer.Option("--diff", exists=True, dir_okay=False, readable=True, help="Diff file."),
    ],
    agent: Annotated[str, typer.Option("--agent", help="Agent that produced the work.")],
    repo: Annotated[
        Path | None,
        typer.Option("--repo", help="Repository the diff applies to."),
    ] = None,
) -> None:
    """Ingest a unified diff produced by an external agent."""
    from codetrials.ingest import IngestStore, ingest_local_diff, normalize_activity

    try:
        store = IngestStore(_repo_root())
        item = ingest_local_diff(store, diff_path=diff, agent_name=agent, repo_path=repo)
        events = normalize_activity(store, item)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot ingest diff[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_work_item(item, "Ingested")
    console.print(f"Normalized {len(events)} activity event(s).")


@ingest_app.command("worktree")
def ingest_worktree_command(
    path: Annotated[
        Path,
        typer.Option("--path", exists=True, file_okay=False, help="Agent worktree path."),
    ],
    agent: Annotated[str, typer.Option("--agent", help="Agent that produced the work.")],
    base_ref: Annotated[str, typer.Option("--base-ref", help="Base ref to diff against.")] = "HEAD",
) -> None:
    """Ingest uncommitted changes from an agent's worktree."""
    from codetrials.ingest import IngestStore, ingest_worktree, normalize_activity

    try:
        store = IngestStore(_repo_root())
        item = ingest_worktree(store, path=path, agent_name=agent, base_ref=base_ref)
        events = normalize_activity(store, item)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot ingest worktree[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_work_item(item, "Ingested")
    console.print(f"Normalized {len(events)} activity event(s).")


@ingest_app.command("trace")
def ingest_trace_command(
    trace: Annotated[
        Path,
        typer.Option("--trace", exists=True, dir_okay=False, readable=True, help="Trace/log file."),
    ],
    agent: Annotated[str, typer.Option("--agent", help="Agent that produced the work.")],
) -> None:
    """Ingest a vendor trace/log for normalization."""
    from codetrials.ingest import IngestStore, ingest_trace, normalize_activity

    try:
        store = IngestStore(_repo_root())
        item = ingest_trace(store, trace_path=trace, agent_name=agent)
        events = normalize_activity(store, item)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot ingest trace[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_work_item(item, "Ingested")
    console.print(f"Normalized {len(events)} activity event(s).")


@ingest_app.command("slack-thread")
def ingest_slack_thread_command(
    thread: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Slack export JSON."),
    ],
    agent: Annotated[str, typer.Option("--agent", help="Agent instructed in the thread.")],
    repo: Annotated[
        Path | None,
        typer.Option("--repo", help="Repository the thread concerns."),
    ] = None,
) -> None:
    """Ingest a Slack thread export as an agent work item."""
    from codetrials.ingest import IngestStore, ingest_slack_thread

    try:
        store = IngestStore(_repo_root())
        item = ingest_slack_thread(store, thread, agent_name=agent, repo_path=repo)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot ingest thread[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_work_item(item, "Ingested")
    if item.requested_by:
        console.print(f"Requested by: {item.requested_by}")


@slack_app.command("inspect")
def slack_inspect(
    thread: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Slack export JSON."),
    ],
) -> None:
    """Show the task request, participants, and links in a Slack thread."""
    from codetrials.ingest import parse_slack_thread

    try:
        parsed = parse_slack_thread(thread)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot inspect thread[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Channel: {parsed.channel or '—'} · messages: {len(parsed.messages)}")
    console.print(f"Initiated by: {parsed.initiating_user or '—'}")
    console.print(f"Task request: {parsed.task_request or '—'}")
    if parsed.pr_links:
        console.print("PR links: " + ", ".join(parsed.pr_links))


@slack_app.command("risk")
def slack_risk(
    thread: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Slack export JSON."),
    ],
) -> None:
    """Scan a Slack thread for team-agent context risks."""
    from codetrials.ingest import parse_slack_thread, scan_thread

    try:
        parsed = parse_slack_thread(thread)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot scan thread[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    hits = scan_thread(parsed)
    if not hits:
        console.print("[green]No team-agent context risks detected.[/green]")
        return
    table = Table(title="Slack context risk")
    for column in ("Category", "Message #", "Evidence"):
        table.add_column(column)
    for hit in hits:
        table.add_row(hit.category, str(hit.message_index), hit.evidence)
    console.print(table)
    console.print(f"{len(hits)} risk signal(s).")


@ingest_app.command("github-pr")
def ingest_github_pr_command(
    url: Annotated[str, typer.Argument(help="GitHub pull request URL.")],
    agent: Annotated[
        str | None,
        typer.Option("--agent", help="Agent name (otherwise inferred from the PR)."),
    ] = None,
) -> None:
    """Ingest a GitHub pull request for independent evaluation."""
    import os

    from codetrials.ingest import IngestStore, ingest_github_pr, normalize_activity
    from codetrials.mining.github_api import GitHubError as _GitHubError

    try:
        store = IngestStore(_repo_root())
        item = ingest_github_pr(
            store, url, agent_name=agent, token=os.environ.get("GITHUB_TOKEN")
        )
        events = normalize_activity(store, item)
    except (GitError, ValueError, _GitHubError) as error:
        error_console.print(f"[bold red]Cannot ingest PR[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_work_item(item, "Ingested")
    console.print(f"Base {item.base_ref} → head {item.head_ref}")
    console.print(f"Normalized {len(events)} activity event(s).")


@app.command("verify-work")
def verify_work_command(
    identifier: Annotated[str, typer.Argument(help="Work item ID or latest")] = "latest",
    check: Annotated[
        list[str] | None,
        typer.Option("--check", help="Verification command to run; repeat for multiple."),
    ] = None,
    base_ref: Annotated[
        str | None,
        typer.Option("--base-ref", help="Base ref to apply the diff onto."),
    ] = None,
) -> None:
    """Independently verify ingested work by applying its diff and running checks."""
    from codetrials.ingest import IngestStore, verify_work

    try:
        repo_root = _repo_root()
        store = IngestStore(repo_root)
        item = store.resolve(identifier)
        if item is None:
            raise ValueError("no matching work item; ingest one first")
        result = verify_work(
            store,
            item,
            repo_root=repo_root,
            verify_commands=tuple(check or ()),
            base_ref=base_ref,
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot verify work[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    badge = "[green]PASS[/green]" if result.independent_pass else "[red]FAIL[/red]"
    console.print(f"[bold]Independent verification ({result.mode}): {badge}[/bold]")
    console.print(f"Agent claim: {result.claim}")
    if result.note:
        console.print(result.note)
    if result.checks:
        table = Table(title="Checks")
        for column in ("Check", "Command", "Result", "Exit"):
            table.add_column(column)
        for chk in result.checks:
            verdict = "[green]pass[/green]" if chk.passed else "[red]fail[/red]"
            table.add_row(chk.name, chk.command, verdict, str(chk.exit_code))
        console.print(table)
    if not result.independent_pass:
        raise typer.Exit(code=1)


@app.command("evaluate-pr")
def evaluate_pr_command(
    identifier: Annotated[str, typer.Argument(help="Work item ID or latest")] = "latest",
) -> None:
    """Run a diff-level security/policy evaluation on an ingested work item."""
    from codetrials.ingest import IngestStore, evaluate_work_item

    try:
        store = IngestStore(_repo_root())
        item = store.resolve(identifier)
        if item is None:
            raise ValueError("no matching work item; ingest one first")
        evaluation = evaluate_work_item(store, item)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot evaluate work[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    console.print(
        f"[bold]Independent evaluation: {evaluation.verdict.upper()}[/bold]  "
        f"({evaluation.agent_name}"
        + (f" / {evaluation.agent_vendor}" if evaluation.agent_vendor else "")
        + ")"
    )
    console.print(
        f"Source: {evaluation.source_type} · {evaluation.changed_files} changed file(s) · "
        f"{evaluation.finding_count} finding(s) · "
        f"{evaluation.injection_signals} injection signal(s)"
    )
    if evaluation.recommended_packs:
        console.print("Recommended packs: " + ", ".join(evaluation.recommended_packs))
    for reason in evaluation.reasons:
        console.print(f"• {reason}")


@ingest_app.command("list")
def ingest_list_command() -> None:
    """List ingested work items."""
    from codetrials.ingest import IngestStore

    try:
        store = IngestStore(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list work items[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    items = store.list_work_items()
    if not items:
        console.print("No ingested work items.")
        return
    table = Table(title="Ingested work items")
    for column in ("ID", "Source", "Agent", "Vendor", "Created"):
        table.add_column(column)
    for item in items:
        table.add_row(
            item.id,
            item.source_type,
            item.agent_name,
            item.agent_vendor or "—",
            item.created_at,
        )
    console.print(table)


_GRADE_STYLE = {
    "gold": "[yellow]gold[/yellow]",
    "silver": "silver",
    "bronze": "[dim]bronze[/dim]",
    "rejected": "[red]rejected[/red]",
}


@suite_app.command("audit")
def suite_audit(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Suite YAML."),
    ],
) -> None:
    """Audit a suite's tasks and report quality findings."""
    from codetrials.audit import audit_suite

    try:
        suite = load_suite(suite_path)
        report = audit_suite(suite)
    except (ConfigError, ValueError) as error:
        error_console.print(f"[bold red]Cannot audit suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Suite audit · {report.suite_name}")
    for column in ("Task", "Grade", "Findings"):
        table.add_column(column)
    for task in report.tasks:
        detail = "; ".join(f"{f.severity}:{f.code}" for f in task.findings) or "—"
        table.add_row(task.task_id, _GRADE_STYLE.get(task.grade, task.grade), detail)
    console.print(table)
    counts = report.grade_counts()
    console.print(
        "gold={gold} silver={silver} bronze={bronze} rejected={rejected}".format(
            gold=counts.get("gold", 0),
            silver=counts.get("silver", 0),
            bronze=counts.get("bronze", 0),
            rejected=counts.get("rejected", 0),
        )
    )


@suite_app.command("grade")
def suite_grade(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Suite YAML."),
    ],
) -> None:
    """Print the grade of each task (gold/silver/bronze/rejected)."""
    from codetrials.audit import audit_suite

    try:
        report = audit_suite(load_suite(suite_path))
    except (ConfigError, ValueError) as error:
        error_console.print(f"[bold red]Cannot grade suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for task in report.tasks:
        console.print(f"{task.task_id}: {task.grade}")


@suite_app.command("repair")
def suite_repair(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Suite YAML."),
    ],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write the repaired suite here instead of stdout."),
    ] = None,
) -> None:
    """Drop rejected tasks and tag untagged ones, writing a repaired suite."""
    import yaml

    from codetrials.audit import audit_suite, repair_suite_document

    try:
        suite = load_suite(suite_path)
        report = audit_suite(suite)
        document = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise ValueError("suite file is not a mapping")
        repaired = repair_suite_document(cast("dict[str, object]", document), report.rejected)
    except (ConfigError, ValueError) as error:
        error_console.print(f"[bold red]Cannot repair suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    content = yaml.safe_dump(repaired, sort_keys=False, default_flow_style=False, width=100)
    if out is None:
        typer.echo(content, nl=False)
    else:
        out.resolve().write_text(content, encoding="utf-8")
        console.print(f"Repaired suite ({len(report.rejected)} dropped): {out.resolve()}")


@dataset_app.command("export")
def dataset_export(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Suite YAML."),
    ],
    out: Annotated[
        Path,
        typer.Option("--out", help="Dataset output directory."),
    ],
) -> None:
    """Export a suite as a portable dataset (hidden tests are hashed, not exposed)."""
    from codetrials.dataset import export_dataset

    try:
        suite = load_suite(suite_path)
        result = export_dataset(suite, out)
    except (ConfigError, ValueError) as error:
        error_console.print(f"[bold red]Cannot export dataset[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Exported {result.task_count} task(s) to {result.directory}")


@dataset_app.command("validate")
def dataset_validate(
    directory: Annotated[
        Path,
        typer.Argument(exists=True, file_okay=False, help="Dataset directory."),
    ],
) -> None:
    """Validate a dataset's structure and confirm hidden tests are not leaked."""
    from codetrials.dataset import validate_dataset

    problems = validate_dataset(directory)
    if problems:
        error_console.print(f"[bold red]{len(problems)} problem(s):[/bold red]")
        for problem in problems:
            error_console.print(f"• {problem}")
        raise typer.Exit(code=1)
    console.print("[green]Dataset is valid.[/green]")


@leakage_app.command("scan")
def leakage_scan(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Suite YAML."),
    ],
    fail_on_leak: Annotated[
        bool,
        typer.Option("--fail-on-leak", help="Exit non-zero if any leakage is found."),
    ] = False,
) -> None:
    """Scan a suite for solution/hidden-test leakage in prompts."""
    from codetrials.audit import scan_leakage

    try:
        hits = scan_leakage(load_suite(suite_path))
    except (ConfigError, ValueError) as error:
        error_console.print(f"[bold red]Cannot scan suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not hits:
        console.print("[green]No leakage detected.[/green]")
        return
    table = Table(title="Benchmark leakage")
    for column in ("Task", "Category", "Evidence"):
        table.add_column(column)
    for hit in hits:
        table.add_row(hit.task_id, hit.category, hit.evidence)
    console.print(table)
    if fail_on_leak:
        raise typer.Exit(code=1)


@telemetry_app.command("status")
def telemetry_status() -> None:
    """Show whether anonymous telemetry is enabled."""
    from codetrials.telemetry import TelemetryClient

    client = TelemetryClient()
    state = "enabled" if client.enabled else "disabled"
    console.print(f"Telemetry is [bold]{state}[/bold] (opt-in, anonymous).")
    console.print("Preview exactly what would be sent with: codetrials telemetry preview")


@telemetry_app.command("enable")
def telemetry_enable() -> None:
    """Enable anonymous, opt-in product telemetry."""
    from codetrials.telemetry import TelemetryClient

    TelemetryClient().enable()
    console.print("[green]Telemetry enabled.[/green] No code, diffs, prompts, or secrets are sent.")


@telemetry_app.command("disable")
def telemetry_disable() -> None:
    """Disable product telemetry."""
    from codetrials.telemetry import TelemetryClient

    TelemetryClient().disable()
    console.print("Telemetry disabled.")


@telemetry_app.command("preview")
def telemetry_preview() -> None:
    """Show the exact payload an event would send."""
    import json

    from codetrials.telemetry import TelemetryClient

    payload = TelemetryClient().preview()
    console.print("Example telemetry payload (this is the complete set of fields):")
    console.print(json.dumps(payload, indent=2))


@cloud_app.command("login")
def cloud_login(
    url: Annotated[str, typer.Option("--url", help="Backend base URL.")],
    token: Annotated[
        str | None, typer.Option("--token", help="API token for private uploads.")
    ] = None,
) -> None:
    """Configure the cloud backend URL and token."""
    from codetrials.cloud import CloudConfig, save_config

    save_config(CloudConfig(url=url, token=token))
    console.print(f"Configured cloud backend: {url}")


@cloud_app.command("status")
def cloud_status() -> None:
    """Show the configured cloud backend."""
    from codetrials.cloud import CloudClient

    console.print(CloudClient().status())


@cloud_app.command("open")
def cloud_open() -> None:
    """Open the configured cloud backend in a browser."""
    import webbrowser

    from codetrials.cloud import load_config

    config = load_config()
    if not config.configured or config.url is None:
        error_console.print(
            "[bold yellow]No backend configured.[/bold yellow]\n"
            "Run: codetrials cloud login --url <backend>"
        )
        raise typer.Exit(code=1)
    webbrowser.open(config.url)
    console.print(f"Opened {config.url}")


@cloud_app.command("upload")
def cloud_upload(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    public: Annotated[bool, typer.Option("--public", help="Upload as a public report.")] = False,
    private: Annotated[
        bool, typer.Option("--private", help="Upload as a private report (default).")
    ] = False,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show the exact redacted payload, send nothing."),
    ] = False,
) -> None:
    """Upload a redacted report summary (never source, diffs, logs, or secrets)."""
    import json

    from codetrials.cloud import CloudClient, CloudError, build_upload_payload

    visibility = "public" if public else "private"
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        payload = build_upload_payload(history, suite.id, visibility=visibility)  # type: ignore[arg-type]
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot prepare upload[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    if dry_run:
        console.print("[bold]Dry run — this redacted payload would be uploaded:[/bold]")
        console.print(json.dumps(payload.body, indent=2))
        return
    try:
        result = CloudClient().upload(payload)
    except CloudError as error:
        error_console.print(f"[bold red]Upload failed[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _record_usage("report_uploaded")
    _record_audit("cloud_upload_completed", visibility=str(result.visibility))
    console.print(f"Uploaded {result.visibility} report: {result.report_id}")


def _print_deploy_checks(title: str, checks: object) -> bool:
    from codetrials.deploy import DeployCheck

    items = cast("tuple[DeployCheck, ...]", checks)
    table = Table(title=title)
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for item in items:
        status = "[green]ok[/green]" if item.ok else "[red]missing[/red]"
        table.add_row(item.name, status, item.detail)
    console.print(table)
    return all(item.ok for item in items)


@partner_app.command("init")
def partner_init(
    name: Annotated[str, typer.Argument(help="Partner name (lowercase, dashes).")],
) -> None:
    """Create a partner workspace for a private benchmark engagement."""
    from codetrials.partner import init_partner

    try:
        workspace = init_partner(_repo_root(), name)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot init partner[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Created partner workspace: {workspace.directory}")
    console.print(f"Fill in the intake checklist: {workspace.directory / 'REPO-INFO.md'}")


@partner_app.command("collect-repo-info")
def partner_collect_repo_info(
    name: Annotated[str, typer.Argument(help="Partner name.")],
) -> None:
    """Print the repository intake checklist for a partner."""
    from codetrials.partner import collect_repo_info_template

    typer.echo(collect_repo_info_template(name))


@partner_app.command("intake")
def partner_intake(
    name: Annotated[str, typer.Argument(help="Partner name.")] = "partner",
) -> None:
    """Print the repository intake checklist (alias of collect-repo-info)."""
    from codetrials.partner import collect_repo_info_template

    typer.echo(collect_repo_info_template(name))


@partner_app.command("checklist")
def partner_checklist() -> None:
    """Print the private-benchmark delivery checklist."""
    from codetrials.partner import delivery_checklist

    typer.echo(delivery_checklist())


@partner_app.command("generate-suite")
def partner_generate_suite(
    from_github: Annotated[
        str, typer.Option("--from-github", help="Mine merged PRs from owner/name."),
    ],
    name: Annotated[str, typer.Option("--name", help="Partner name.")] = "partner",
    quality: Annotated[
        str, typer.Option("--quality", help="Minimum quality tier."),
    ] = "gold",
    limit: Annotated[int, typer.Option("--limit", min=1, max=200)] = 30,
) -> None:
    """Generate a quality-filtered suite for a partner from GitHub history."""
    from codetrials.mining import render_suite_yaml

    try:
        repo_root = _repo_root()
        suite = _generate_from_github(from_github, limit, f"partner-{name}", "..")
    except (GitError, GitHubError) as error:
        error_console.print(f"[bold red]Cannot generate suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    kept = tuple(t for t in suite.tasks if f"quality:{quality}" in t.tags) or suite.tasks
    from codetrials.mining.models import GeneratedSuite

    filtered = GeneratedSuite(name=suite.name, repo_path=suite.repo_path, tasks=kept)
    destination = repo_root / "suites" / f"partner-{name}.yaml"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render_suite_yaml(filtered), encoding="utf-8")
    console.print(f"Wrote {len(kept)} task(s): {destination}")


@partner_app.command("run")
def partner_run(
    suite_path: Annotated[
        Path,
        typer.Option("--suite", exists=True, dir_okay=False, help="Suite to run."),
    ],
    agents: Annotated[
        str | None, typer.Option("--agents", help="Comma-separated agents."),
    ] = None,
    attempts: Annotated[int | None, typer.Option("--attempts", min=1)] = None,
) -> None:
    """Run a partner benchmark suite."""
    selected = tuple(a.strip() for a in (agents or "").split(",") if a.strip())
    try:
        suite = load_suite(suite_path)
        plan = build_plan(
            suite, suite_path=suite_path, selected_agents=selected, attempts_override=attempts
        )
    except (ConfigError, PlanningError, ValueError) as error:
        error_console.print(f"[bold red]Cannot run partner benchmark[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    result = RunOrchestrator().execute(plan, suite_name=suite.name, suite_path=suite_path)
    console.print(f"Ran partner benchmark: {result.suite_run_id} ({result.status})")


@partner_app.command("report")
def partner_report(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    name: Annotated[str, typer.Option("--name", help="Partner name for the report.")] = "partner",
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the HTML report here."),
    ] = None,
) -> None:
    """Generate a polished private benchmark report (HTML)."""
    from codetrials.partner import build_partner_report_html

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        html_report = build_partner_report_html(history, suite.id, name)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(html_report)
    else:
        out.resolve().write_text(html_report, encoding="utf-8")
        console.print(f"Wrote partner report: {out.resolve()}")


@partner_app.command("anonymize")
def partner_anonymize(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[
        Path | None, typer.Option("--out", help="Write anonymized JSON here."),
    ] = None,
) -> None:
    """Produce an anonymized summary safe to share (no repo names, paths, or secrets)."""
    import json

    from codetrials.benchmark import build_benchmark_report, report_to_dict
    from codetrials.partner import anonymize

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        data = report_to_dict(build_benchmark_report(history, suite.id))
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot anonymize[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    cleaned = json.dumps(anonymize(data), indent=2)
    if out is None:
        typer.echo(cleaned)
    else:
        out.resolve().write_text(cleaned + "\n", encoding="utf-8")
        console.print(f"Wrote anonymized summary: {out.resolve()}")


@deploy_app.command("init")
def deploy_init(
    target: Annotated[
        str, typer.Option("--target", help="Deployment target: docker-compose or self-hosted."),
    ] = "self-hosted",
    out: Annotated[
        Path, typer.Option("--out", help="Directory to scaffold into."),
    ] = Path("deploy"),
) -> None:
    """Scaffold deployment files for a target."""
    from codetrials.deploy import init_deployment

    try:
        directory = init_deployment(target, out)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot scaffold deployment[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Scaffolded {target} deployment in {directory}")
    console.print("Next: cp example.env .env && docker compose up")


@deploy_app.command("check")
def deploy_check(
    directory: Annotated[
        Path, typer.Argument(help="Deployment directory."),
    ] = Path("deploy/self-hosted"),
) -> None:
    """Verify a deployment directory has the required files."""
    from codetrials.deploy import check_deployment

    ok = _print_deploy_checks(f"Deploy check · {directory}", check_deployment(directory))
    if not ok:
        raise typer.Exit(code=1)


@deploy_app.command("doctor")
def deploy_doctor_command(
    directory: Annotated[
        Path, typer.Argument(help="Deployment directory."),
    ] = Path("deploy/self-hosted"),
) -> None:
    """Diagnose deployment prerequisites (Docker, compose file, env)."""
    from codetrials.deploy import deploy_doctor

    ok = _print_deploy_checks(f"Deploy doctor · {directory}", deploy_doctor(directory))
    if not ok:
        raise typer.Exit(code=1)


@github_app_app.command("install-url")
def github_app_install_url(
    slug: Annotated[str, typer.Option("--slug", help="GitHub App slug.")] = "codetrials",
) -> None:
    """Print the GitHub App installation URL."""
    from codetrials.integrations.github_app import install_url

    console.print(install_url(slug))


@github_app_app.command("onboarding-check")
def github_app_onboarding_check() -> None:
    """Check local GitHub App setup and print the first-run checklist."""
    from codetrials.integrations.github_app import app_doctor, first_run_checklist

    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = Path.cwd()
    checks = app_doctor(repo_root)
    table = Table(title="GitHub App onboarding")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        status = "[green]ok[/green]" if check.ok else "[yellow]warn[/yellow]"
        table.add_row(check.name, status, check.detail)
    console.print(table)
    console.print(first_run_checklist())


@github_app_app.command("first-run")
def github_app_first_run() -> None:
    """Print the GitHub App first-run checklist."""
    from codetrials.integrations.github_app import first_run_checklist

    typer.echo(first_run_checklist())


@github_app_app.command("create-manifest")
def github_app_create_manifest(
    webhook_url: Annotated[
        str, typer.Option("--webhook-url", help="Public webhook URL (ngrok/cloudflared)."),
    ] = "https://example.invalid/webhook",
    out: Annotated[
        Path | None, typer.Option("--out", help="Write manifest JSON here."),
    ] = None,
) -> None:
    """Generate a GitHub App registration manifest."""
    import json

    from codetrials.integrations.github_app import app_manifest

    manifest = json.dumps(app_manifest(webhook_url=webhook_url), indent=2)
    if out is None:
        typer.echo(manifest)
    else:
        out.resolve().write_text(manifest + "\n", encoding="utf-8")
        console.print(f"Wrote GitHub App manifest: {out.resolve()}")


@github_app_app.command("doctor")
def github_app_doctor() -> None:
    """Diagnose local GitHub App development prerequisites."""
    from codetrials.integrations.github_app import app_doctor

    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = Path.cwd()
    checks = app_doctor(repo_root)
    table = Table(title="GitHub App doctor")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        status = "[green]ok[/green]" if check.ok else "[yellow]warn[/yellow]"
        table.add_row(check.name, status, check.detail)
    console.print(table)


@github_app_app.command("handle-event")
def github_app_handle_event(
    fixture: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Webhook event JSON."),
    ],
    event: Annotated[
        str | None,
        typer.Option("--event", help="Event type override (e.g. pull_request)."),
    ] = None,
) -> None:
    """Route a webhook event fixture and print the resulting CodeTrials action."""
    _github_app_route(fixture, event)


@github_app_app.command("replay")
def github_app_replay(
    fixture: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Webhook event JSON."),
    ],
    event: Annotated[
        str | None,
        typer.Option("--event", help="Event type override (e.g. pull_request)."),
    ] = None,
) -> None:
    """Replay a saved webhook event fixture (alias of handle-event)."""
    _github_app_route(fixture, event)


def _github_app_route(fixture: Path, event: str | None) -> None:
    import json

    from codetrials.integrations.github_app import (
        build_check_run,
        handle_event,
        parse_event,
    )

    raw = json.loads(fixture.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        error_console.print("[bold red]Fixture must be a JSON object[/bold red]")
        raise typer.Exit(code=2)
    record = cast("dict[str, object]", raw)
    event_type = event or str(record.get("event") or record.get("event_type") or "")
    payload = record.get("payload", record)
    if not event_type:
        error_console.print("[bold red]No event type[/bold red]\nPass --event or include 'event'.")
        raise typer.Exit(code=2)
    parsed = parse_event(event_type, cast("dict[str, object]", payload))
    action = handle_event(parsed)
    console.print(f"[bold]Action:[/bold] {action.kind} ({action.reason})")
    if action.pr_url:
        console.print(f"PR: {action.pr_url}")
    if action.command is not None:
        console.print(f"Command: /codetrials {action.command.name} {' '.join(action.command.args)}")
    if action.kind == "evaluate_pr":
        check = build_check_run("pass")
        console.print(f"Check run: {check.conclusion} — {check.title}")


@github_app_app.command("dev")
def github_app_dev(
    webhook_secret: Annotated[
        str, typer.Option("--webhook-secret", help="Shared secret for signature verification."),
    ],
    host: Annotated[str, typer.Option("--host", help="Bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", min=1, max=65535)] = 8767,
) -> None:
    """Run a local webhook receiver for GitHub App development."""
    import uvicorn

    from codetrials.integrations.github_app.server import create_webhook_app

    console.print(f"GitHub App dev receiver on http://{host}:{port}/webhook")
    uvicorn.run(create_webhook_app(webhook_secret), host=host, port=port, log_level="warning")


@approvals_app.command("list")
def approvals_list(
    pending: Annotated[
        bool, typer.Option("--pending", help="Show only pending approvals."),
    ] = False,
) -> None:
    """List approval requests."""
    from codetrials.approvals import ApprovalStore

    try:
        store = ApprovalStore(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list approvals[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    approvals = store.list_approvals(status="pending" if pending else None)
    if not approvals:
        console.print("No approvals.")
        return
    table = Table(title="Approvals")
    for column in ("ID", "Status", "Agent", "Rule", "Recommended", "Created"):
        table.add_column(column)
    for item in approvals:
        table.add_row(
            item.id,
            item.status,
            item.agent or "—",
            item.policy_rule or "—",
            item.recommended_decision or "—",
            item.created_at,
        )
    console.print(table)


@approvals_app.command("show")
def approvals_show(
    approval_id: Annotated[str, typer.Argument(help="Approval ID.")],
) -> None:
    """Show one approval request in detail."""
    from codetrials.approvals import ApprovalStore

    try:
        item = ApprovalStore(_repo_root()).get(approval_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show approval[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if item is None:
        error_console.print(f"[bold red]No approval[/bold red]\n{approval_id} not found.")
        raise typer.Exit(code=1)
    console.print(f"[bold]{item.id}[/bold] · {item.status}")
    console.print(f"Agent: {item.agent or '—'} · Source: {item.source or '—'}")
    console.print(f"PR: {item.pr or '—'} · files changed: {item.files_changed}")
    console.print(f"Policy rule: {item.policy_rule or '—'}")
    console.print(f"Hidden status: {item.hidden_status or '—'}")
    console.print(f"Risk findings: {item.risk_findings or '—'}")
    console.print(f"Recommended: {item.recommended_decision or '—'}")
    if item.reason:
        console.print(f"Resolution reason: {item.reason}")


def _resolve_approval(approval_id: str, status: str, reason: str) -> None:
    from codetrials.approvals import ApprovalStatus, ApprovalStore

    try:
        resolved = ApprovalStore(_repo_root()).resolve(
            approval_id, status=cast("ApprovalStatus", status), reason=reason
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot resolve approval[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _record_audit(
        "approval_approved" if status == "approved" else "approval_rejected",
        approval_id=resolved.id,
    )
    console.print(f"Approval {resolved.id} is now [bold]{resolved.status}[/bold].")


@approvals_app.command("approve")
def approvals_approve(
    approval_id: Annotated[str, typer.Argument(help="Approval ID.")],
    reason: Annotated[str, typer.Option("--reason", help="Why you approved.")],
) -> None:
    """Approve a pending request."""
    _resolve_approval(approval_id, "approved", reason)


@approvals_app.command("reject")
def approvals_reject(
    approval_id: Annotated[str, typer.Argument(help="Approval ID.")],
    reason: Annotated[str, typer.Option("--reason", help="Why you rejected.")],
) -> None:
    """Reject a pending request."""
    _resolve_approval(approval_id, "rejected", reason)


@app.command("onboarding")
def onboarding(
    agents: Annotated[
        str | None,
        typer.Option("--agents", help="Comma-separated agents to evaluate."),
    ] = None,
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite existing files."),
    ] = False,
    yes: Annotated[
        bool, typer.Option("--yes", help="Non-interactive; accept detected defaults."),
    ] = False,
) -> None:
    """Detect this repo and scaffold starter CodeTrials config."""
    from codetrials.onboarding import detect_profile, run_onboarding

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot onboard[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    profile = detect_profile(repo_root)
    console.print(
        f"Detected: [bold]{profile.language}[/bold] · {profile.package_manager} · "
        f"tests: {'yes' if profile.has_tests else 'no'} · CI: {'yes' if profile.has_ci else 'no'}"
    )
    agent_tuple = tuple(a.strip() for a in (agents or "").split(",") if a.strip())
    if not agent_tuple and not yes:
        answer = typer.prompt("Agents to evaluate (comma-separated)", default="claude,codex")
        agent_tuple = tuple(a.strip() for a in answer.split(",") if a.strip())
    result = run_onboarding(repo_root, agents=agent_tuple, profile=profile, force=force)
    for path in result.written:
        console.print(f"[green]wrote[/green] {path}")
    for path in result.skipped:
        console.print(f"[yellow]skipped (exists)[/yellow] {path} — pass --force to overwrite")
    if not profile.has_tests:
        console.print(
            "[yellow]No tests detected.[/yellow] Add tests or edit the verify command in "
            "suites/first-eval.yaml."
        )
    console.print(f"\nNext: {result.next_command}")


@app.command("quickstart")
def quickstart() -> None:
    """Print a guided first-run walkthrough."""
    console.print("[bold]Welcome to CodeTrials[/bold] — independent verification for AI agents.\n")
    console.print("Try the demo (no API keys, ~1 minute):")
    console.print("  codetrials demo run --scenario risky-pr")
    console.print("  codetrials demo open\n")
    console.print("Set up your repo:")
    console.print("  codetrials onboarding")
    console.print("  codetrials run suites/first-eval.yaml\n")
    console.print("Evaluate an agent PR:")
    console.print("  codetrials ingest github-pr <PR_URL> --agent claude")
    console.print("  codetrials verify-work latest --check \"pytest -q\"\n")
    console.print("Check your environment:")
    console.print("  codetrials doctor")


@demo_app.command("run")
def demo_run(
    scenario: Annotated[
        str, typer.Option("--scenario", help="Demo scenario name."),
    ] = "risky-pr",
) -> None:
    """Run a self-contained demo and write a report."""
    from codetrials.demo import run_scenario

    try:
        result = run_scenario(_repo_root(), scenario)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot run demo[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    verdict_style = {"pass": "[green]pass[/green]", "warn": "[yellow]warn[/yellow]"}.get(
        result.verdict, "[red]block[/red]"
    )
    console.print(f"[bold]{result.title}[/bold]")
    console.print(f"Verdict: {verdict_style} · {result.summary}")
    console.print(f"Report: {result.report_path}")
    console.print("Open it with: codetrials demo open")


@demo_app.command("open")
def demo_open() -> None:
    """Open the most recent demo report in a browser."""
    import webbrowser

    from codetrials.demo import latest_report

    try:
        report = latest_report(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot open demo[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if report is None:
        error_console.print(
            "[bold yellow]No demo report yet[/bold yellow]\nRun: codetrials demo run"
        )
        raise typer.Exit(code=1)
    webbrowser.open(report.resolve().as_uri())
    console.print(f"Opened {report}")


@demo_app.command("reset")
def demo_reset() -> None:
    """Remove all demo output."""
    from codetrials.demo import reset_demos

    try:
        cleared = reset_demos(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot reset demos[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Cleared {cleared} demo(s).")


@demo_pack_app.command("generate")
def demo_pack_generate(
    out: Annotated[Path, typer.Option("--out", help="Output demo-pack directory.")] = Path(
        "demo-pack"
    ),
) -> None:
    """Generate a polished demo pack with scripts, reports, and placeholders."""
    from codetrials.demo_pack import generate_demo_pack

    result = generate_demo_pack(out)
    console.print(f"Generated demo pack with {len(result.files)} file(s) in {out.resolve()}.")
    console.print("Next: run demo-pack/scripts/run-north-star.sh from the repo root.")


edition_app = typer.Typer(help="Show editions and the feature matrix.")
app.add_typer(edition_app, name="edition")


def _print_feature_matrix() -> None:
    from codetrials.edition import feature_matrix

    matrix = feature_matrix()
    editions = list(matrix)
    table = Table(title="Feature matrix")
    table.add_column("Feature")
    for name in editions:
        table.add_column(name)
    features = sorted({feature for values in matrix.values() for feature in values})
    for feature in features:
        row = [feature]
        for name in editions:
            row.append("yes" if matrix[name].get(feature) else "-")
        table.add_row(*row)
    console.print(table)


@edition_app.command("show")
def edition_show() -> None:
    """Show the current edition and the feature matrix across packages."""
    from codetrials.edition import current_edition

    active = current_edition()
    console.print(f"Active edition: [bold]{active.name}[/bold] (licensing is not enforced)")
    console.print(
        "CodeTrials Runtime is the premium pre-action enforcement layer; see "
        "`codetrials edition features`."
    )
    _print_feature_matrix()


@edition_app.command("features")
def edition_features_cmd() -> None:
    """Show the full edition-by-feature matrix."""
    _print_feature_matrix()


@app.command("org")
def org_metrics(
    json_out: Annotated[
        Path | None,
        typer.Option("--json", help="Export org metrics as JSON to this path."),
    ] = None,
) -> None:
    """Show organization-level agent adoption metrics from local history."""
    import json

    from codetrials.analytics import compute_org_metrics, org_metrics_to_dict

    try:
        metrics = compute_org_metrics(_history_repository())
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if json_out is not None:
        json_out.resolve().write_text(
            json.dumps(org_metrics_to_dict(metrics), indent=2) + "\n", encoding="utf-8"
        )
        console.print(f"Wrote org metrics: {json_out.resolve()}")
        return
    console.print(
        f"[bold]Agent adoption[/bold] · {metrics.evaluations} evaluation(s), "
        f"{metrics.suite_runs} suite run(s)"
    )
    console.print(
        f"Trusted {metrics.trusted} · Blocked {metrics.blocked} · "
        f"policy block rate {metrics.policy_block_rate:.0%} · "
        f"security finding rate {metrics.security_finding_rate:.0%}"
    )
    if metrics.cost_per_trusted_usd is not None:
        console.print(f"Cost per trusted result: ${metrics.cost_per_trusted_usd:.4f}")
    table = Table(title="By agent")
    for column in ("Agent", "Evaluations", "Trusted", "Blocked", "Trust rate"):
        table.add_column(column)
    for agent in metrics.by_agent:
        table.add_row(
            agent.agent_name,
            str(agent.evaluations),
            str(agent.trusted),
            str(agent.blocked),
            f"{agent.trust_rate:.0%}",
        )
    console.print(table)


@app.command("doctor")
def doctor() -> None:
    """Diagnose the environment and installation; exit non-zero on failures."""
    from codetrials.selftest import run_doctor

    repo_root: Path | None = None
    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = None
    report = run_doctor(repo_root)
    table = Table(title=f"CodeTrials doctor · v{report.version}")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    badge = {"ok": "[green]ok[/green]", "warn": "[yellow]warn[/yellow]", "fail": "[red]fail[/red]"}
    for result in report.results:
        table.add_row(result.name, badge.get(result.status, result.status), result.detail)
    console.print(table)
    if report.healthy:
        suffix = f" ({len(report.warnings)} warning(s))" if report.warnings else ""
        console.print(f"[green]Environment healthy[/green]{suffix}.")
    else:
        console.print(f"[red]{len(report.failures)} check(s) failed.[/red]")
        raise typer.Exit(code=1)


@app.command("self-test")
def self_test() -> None:
    """Run installation health checks; exit non-zero if any check fails."""
    from codetrials.selftest import run_self_test

    report = run_self_test()
    table = Table(title=f"CodeTrials self-test · v{report.version}")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    badge = {"ok": "[green]ok[/green]", "warn": "[yellow]warn[/yellow]", "fail": "[red]fail[/red]"}
    for result in report.results:
        table.add_row(result.name, badge.get(result.status, result.status), result.detail)
    console.print(table)
    if report.healthy:
        suffix = f" ({len(report.warnings)} warning(s))" if report.warnings else ""
        console.print(f"[green]Healthy[/green]{suffix}.")
    else:
        console.print(f"[red]{len(report.failures)} check(s) failed.[/red]")
        raise typer.Exit(code=1)


@app.command("review")
def review_run(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Run a safe, advisory LLM-style review (deterministic heuristic judge)."""
    from codetrials.review import build_review_request, review

    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
        inputs = _review_inputs_from_run(Path(run.artifact_directory))
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot review run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    request = build_review_request(inputs)
    verdict = review(request)
    console.print(
        f"[bold]Review · {run.agent_name} / {run.task_id}[/bold]  "
        f"{verdict.overall_score:.0f}/100 (confidence: {verdict.confidence})"
    )
    table = Table(title="Rubric")
    for column in ("Criterion", "Score", "Rationale"):
        table.add_column(column)
    for criterion in verdict.criteria:
        table.add_row(criterion.name, f"{criterion.score:.0f}", criterion.rationale)
    console.print(table)
    for flag in verdict.flags:
        console.print(f"[yellow]⚠ {flag}[/yellow]")
    console.print("[dim]Advisory only — does not change pass/fail.[/dim]")


@public_benchmark_app.command("create")
def public_benchmark_create(
    name: Annotated[str, typer.Argument(help="Campaign name.")],
    agents: Annotated[
        str | None, typer.Option("--agents", help="Comma-separated agents."),
    ] = None,
) -> None:
    """Create a public benchmark campaign."""
    from codetrials.benchmark import CampaignStore

    agent_tuple = tuple(a.strip() for a in (agents or "").split(",") if a.strip())
    try:
        CampaignStore(_repo_root()).create(name, agents=agent_tuple)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot create campaign[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Created public benchmark '{name}'.")


@public_benchmark_app.command("run")
def public_benchmark_run(
    name: Annotated[str, typer.Argument(help="Campaign name.")],
    suite_run: Annotated[
        str, typer.Option("--link", help="Suite run ID to link (or 'latest').")
    ] = "latest",
) -> None:
    """Link the latest (or given) suite run's results into the campaign."""
    from codetrials.benchmark import CampaignStore

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if suite_run == "latest"
            else history.get_suite_run(suite_run)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        campaign = CampaignStore(_repo_root()).add_result(name, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot run campaign[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Campaign '{name}' now has {len(campaign.results)} result(s).")


@public_benchmark_app.command("report")
def public_benchmark_report(
    name: Annotated[str, typer.Argument(help="Campaign name.")],
) -> None:
    """Print the campaign's Markdown report."""
    from codetrials.benchmark import (
        CampaignStore,
        build_campaign_report,
        render_campaign_markdown,
    )

    try:
        history = _history_repository()
        campaign = CampaignStore(_repo_root()).load(name)
        if campaign is None:
            raise ValueError(f"unknown campaign: {name}")
        report = build_campaign_report(history, campaign)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    typer.echo(render_campaign_markdown(report))


@public_benchmark_app.command("publish")
def public_benchmark_publish(
    name: Annotated[str, typer.Argument(help="Campaign name.")],
    out: Annotated[
        Path, typer.Option("--out", help="Static site output directory."),
    ] = Path("site"),
) -> None:
    """Publish the campaign as a static site (index.html, data.json, report.md)."""
    from codetrials.benchmark import (
        CampaignStore,
        build_campaign_report,
        publish_site,
    )

    try:
        history = _history_repository()
        campaign = CampaignStore(_repo_root()).load(name)
        if campaign is None:
            raise ValueError(f"unknown campaign: {name}")
        report = build_campaign_report(history, campaign)
        site = publish_site(report, out)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot publish[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Published static site ({len(site.files)} files): {Path(site.directory).resolve()}"
    )


@badge_app.command("generate")
def badge_generate(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the SVG badge here."),
    ] = None,
) -> None:
    """Generate a shareable trust badge for a suite run."""
    from codetrials.badge import build_badge

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        badge = build_badge(history, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate badge[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print("Markdown:")
    console.print(badge.markdown)
    console.print(f"Verification token: {badge.token}")
    if out is not None:
        out.resolve().write_text(badge.svg(), encoding="utf-8")
        console.print(f"Wrote SVG badge: {out.resolve()}")


@badge_app.command("verify")
def badge_verify(
    report_id: Annotated[str, typer.Argument(help="Suite run ID.")],
    token: Annotated[str, typer.Option("--token", help="Badge verification token.")],
) -> None:
    """Verify a badge token against a suite run."""
    from codetrials.badge import verify_badge

    try:
        ok = verify_badge(_history_repository(), report_id, token)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify badge[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if ok:
        console.print("[green]Badge verified.[/green]")
    else:
        console.print("[red]Badge does not match.[/red]")
        raise typer.Exit(code=1)


@monthly_app.command("report")
def monthly_report(
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the report here instead of stdout."),
    ] = None,
) -> None:
    """Generate the recurring monthly trust/risk report."""
    from codetrials.retention import build_monthly_report

    try:
        repo_root = _repo_root()
        report = build_monthly_report(_history_repository(), repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build monthly report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(report)
    else:
        out.resolve().write_text(report + "\n", encoding="utf-8")
        console.print(f"Wrote monthly report: {out.resolve()}")


@alerts_app.command("list")
def alerts_list() -> None:
    """Show the alert configuration and any currently-triggered alerts."""
    from codetrials.analytics import compute_org_metrics
    from codetrials.retention import evaluate_alerts, load_alert_config

    try:
        repo_root = _repo_root()
        config = load_alert_config(repo_root)
        metrics = compute_org_metrics(_history_repository())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read alerts[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Thresholds — security finding rate: {config.security_finding_rate_max:.0%}, "
        f"block rate: {config.policy_block_rate_max:.0%}, "
        f"min trust rate: {config.min_trust_rate:.0%}"
    )
    alerts = evaluate_alerts(metrics, config)
    if not alerts:
        console.print("[green]No alerts triggered.[/green]")
        return
    for alert in alerts:
        console.print(f"[yellow]⚠ {alert.code}[/yellow]: {alert.message}")


@alerts_app.command("configure")
def alerts_configure(
    security_finding_rate_max: Annotated[
        float | None, typer.Option("--security-finding-rate-max", min=0.0, max=1.0),
    ] = None,
    policy_block_rate_max: Annotated[
        float | None, typer.Option("--policy-block-rate-max", min=0.0, max=1.0),
    ] = None,
    min_trust_rate: Annotated[
        float | None, typer.Option("--min-trust-rate", min=0.0, max=1.0),
    ] = None,
) -> None:
    """Update alert thresholds."""
    from dataclasses import replace

    from codetrials.retention import load_alert_config, save_alert_config

    try:
        repo_root = _repo_root()
        config = load_alert_config(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot configure alerts[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if security_finding_rate_max is not None:
        config = replace(config, security_finding_rate_max=security_finding_rate_max)
    if policy_block_rate_max is not None:
        config = replace(config, policy_block_rate_max=policy_block_rate_max)
    if min_trust_rate is not None:
        config = replace(config, min_trust_rate=min_trust_rate)
    save_alert_config(repo_root, config)
    console.print("Updated alert thresholds.")


@enterprise_app.command("evidence-room")
def enterprise_evidence_room(
    out: Annotated[
        Path, typer.Option("--out", help="Output zip path."),
    ] = Path("evidence-room.zip"),
) -> None:
    """Export a security evidence-room zip for enterprise buyers."""
    from codetrials.enterprise import build_evidence_room

    room = build_evidence_room(out)
    console.print(f"Wrote evidence room ({len(room.entries)} files): {Path(room.path).resolve()}")


@procurement_app.command("package")
def procurement_package(
    out: Annotated[
        Path, typer.Option("--out", help="Output zip path."),
    ] = Path("procurement-package.zip"),
) -> None:
    """Export a procurement/security package zip for enterprise buyers."""
    from codetrials.procurement import build_procurement_package

    path = build_procurement_package(out)
    console.print(f"Wrote procurement package: {path.resolve()}")
    console.print("[dim]Templates are starting points for legal review, not legal advice.[/dim]")


@auth_app.command("configure")
def auth_configure(
    mode: Annotated[str, typer.Argument(help="Auth mode, e.g. oidc.")],
    allowed_domain: Annotated[
        list[str] | None, typer.Option("--allowed-domain", help="Repeatable.")
    ] = None,
) -> None:
    """Configure the auth mode (OIDC is the implemented SSO beta)."""
    from codetrials.auth import AUTH_MODES, AuthConfig, OIDCConfig, save_auth_config

    if mode not in AUTH_MODES:
        error_console.print(
            f"[bold red]Unknown mode {mode!r}[/bold red]; choose: {', '.join(AUTH_MODES)}"
        )
        raise typer.Exit(code=2)
    config = AuthConfig(mode=mode, oidc=OIDCConfig(allowed_domains=allowed_domain or []))
    try:
        path = save_auth_config(_repo_root(), config)
    except GitError as error:
        error_console.print(f"[bold red]Cannot configure auth[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Auth mode set to [bold]{mode}[/bold]. Wrote {path}.")
    if mode == "oidc":
        console.print("Set CODETRIALS_OIDC_ISSUER_URL / CLIENT_ID / CLIENT_SECRET, "
                      "then `codetrials auth login`.")
    console.print("[dim]SSO/OIDC is beta. Secrets live in env vars, never in config.[/dim]")


@auth_app.command("doctor")
def auth_doctor_cmd() -> None:
    """Report auth-readiness for the configured mode."""
    from codetrials.auth import auth_doctor

    try:
        checks = auth_doctor(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot run auth doctor[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="Auth doctor")
    for column in ("Check", "OK", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, "yes" if check.ok else "no", check.detail)
    console.print(table)


@auth_app.command("login")
def auth_login(
    id_token: Annotated[
        str | None, typer.Option("--id-token", help="OIDC ID token (JWT).")
    ] = None,
    token_file: Annotated[
        Path | None,
        typer.Option("--token-file", exists=True, dir_okay=False, help="File with an ID token."),
    ] = None,
) -> None:
    """Verify an OIDC ID token and start a local session (beta)."""
    import os

    from codetrials.auth import (
        OIDCError,
        load_auth_config,
        map_membership,
        save_session,
        verify_id_token,
    )

    raw = id_token or (token_file.read_text(encoding="utf-8").strip() if token_file else None)
    if not raw:
        error_console.print("[bold red]Provide --id-token or --token-file[/bold red]")
        raise typer.Exit(code=2)
    try:
        config = load_auth_config(_repo_root())
        secret = os.environ.get(config.oidc.client_secret_env, "")
        if not secret:
            error_console.print(
                f"[bold red]{config.oidc.client_secret_env} is not set[/bold red]"
            )
            raise typer.Exit(code=2)
        issuer = os.environ.get(config.oidc.issuer_url_env) or None
        identity = verify_id_token(raw, secret, issuer=issuer)
        role = map_membership(identity, config.oidc.allowed_domains)
        save_session(_repo_root(), identity, role)
    except (OIDCError, GitError) as error:
        error_console.print(f"[bold red]Login failed[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Logged in as {identity.email} ({role}).")


@auth_app.command("whoami")
def auth_whoami() -> None:
    """Show the current local session identity."""
    from codetrials.auth import load_session

    try:
        session = load_session(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read session[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session is None:
        console.print("Not logged in (local token mode).")
        return
    console.print(
        f"{session.get('email', '?')} · role {session.get('role', '?')} "
        f"· issuer {session.get('issuer', '?')}"
    )


@audit_log_app.command("list")
def audit_log_list(
    limit: Annotated[int, typer.Option("--limit")] = 50,
) -> None:
    """List recent audit-log entries."""
    from codetrials.auditlog import AuditLogStore

    try:
        entries = AuditLogStore(_repo_root()).list(limit=limit)
    except GitError as error:
        error_console.print(f"[bold red]Cannot read audit log[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not entries:
        console.print("No audit entries yet.")
        return
    table = Table(title="Audit log")
    for column in ("When", "Actor", "Org", "Action"):
        table.add_column(column)
    for entry in entries:
        table.add_row(entry.ts, entry.actor, entry.org or "-", entry.action)
    console.print(table)


@audit_log_app.command("record")
def audit_log_record(
    action: Annotated[str, typer.Argument(help="Audit action name.")],
    actor: Annotated[str, typer.Option("--actor")] = "local",
    org: Annotated[str | None, typer.Option("--org")] = None,
) -> None:
    """Record an audit event (sensitive metadata is rejected)."""
    from codetrials.auditlog import AuditLogError, AuditLogStore

    try:
        entry = AuditLogStore(_repo_root()).record(action, actor=actor, org=org)
    except (AuditLogError, GitError) as error:
        error_console.print(f"[bold red]Cannot record audit event[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Recorded {entry.action} ({entry.id}).")


@audit_log_app.command("export")
def audit_log_export(
    fmt: Annotated[str, typer.Option("--format", help="csv|json.")] = "json",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Export the audit log as CSV or JSON."""
    from codetrials.auditlog import AuditLogStore, entries_to_csv, entries_to_json

    try:
        entries = AuditLogStore(_repo_root()).list(limit=100000)
    except GitError as error:
        error_console.print(f"[bold red]Cannot export audit log[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if fmt == "csv":
        text = entries_to_csv(entries)
    elif fmt == "json":
        text = entries_to_json(entries)
    else:
        error_console.print(f"[bold red]Unknown format {fmt!r}[/bold red]")
        raise typer.Exit(code=2)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote {len(entries)} entries to {out}.")
    else:
        console.print(text)


# --- Benchmark warehouse -------------------------------------------------


@warehouse_app.command("ingest")
def warehouse_ingest(
    target: Annotated[str, typer.Argument(help="latest | all")] = "latest",
) -> None:
    """Ingest local history into the benchmark warehouse."""
    from codetrials.warehouse import WarehouseError, WarehouseStore

    try:
        history = _history_repository()
        store = WarehouseStore(_repo_root())
        count = store.ingest_all(history) if target == "all" else store.ingest_latest(history)
    except (WarehouseError, GitError) as error:
        error_console.print(f"[bold red]Cannot ingest[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Ingested {count} result(s) into the warehouse.")


@warehouse_app.command("stats")
def warehouse_stats() -> None:
    """Show warehouse table counts."""
    from codetrials.warehouse import WarehouseStore

    try:
        stats = WarehouseStore(_repo_root()).stats()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read warehouse[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="Warehouse")
    table.add_column("Table")
    table.add_column("Rows", justify="right")
    for name, count in stats.items():
        table.add_row(name, str(count))
    console.print(table)


@warehouse_app.command("export")
def warehouse_export(
    fmt: Annotated[str, typer.Option("--format", help="jsonl | parquet")] = "jsonl",
    level: Annotated[
        str, typer.Option("--level", help="raw-local|redacted-private|anonymous-aggregate|"
                          "public-aggregate")
    ] = "anonymous-aggregate",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Export warehouse rows, honoring a redaction level."""
    from codetrials.warehouse import WarehouseError, WarehouseStore, rows_to_jsonl

    try:
        rows = WarehouseStore(_repo_root()).export_rows(level)
    except (WarehouseError, GitError) as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if fmt == "jsonl":
        text = rows_to_jsonl(rows)
        target = out or Path(f"warehouse-{level}.jsonl")
        target.write_text(text, encoding="utf-8")
        console.print(f"Wrote {len(rows)} row(s) to {target} ({level}).")
    elif fmt == "parquet":
        try:
            import pyarrow as pa  # type: ignore[import-untyped]
            import pyarrow.parquet as pq  # type: ignore[import-untyped]
        except ImportError:
            error_console.print(
                "[bold red]parquet needs pyarrow[/bold red]; install it or use --format jsonl"
            )
            raise typer.Exit(code=2) from None
        target = out or Path(f"warehouse-{level}.parquet")
        pq.write_table(pa.Table.from_pylist(rows), str(target))  # type: ignore[no-untyped-call]
        console.print(f"Wrote {len(rows)} row(s) to {target} ({level}).")
    else:
        error_console.print(f"[bold red]Unknown format {fmt!r}[/bold red]")
        raise typer.Exit(code=2)


# --- Agent Trust Index ---------------------------------------------------


@trust_index_app.command("create")
def trust_index_create(
    edition: Annotated[str, typer.Argument(help="Edition, e.g. 2026-q3.")],
) -> None:
    """Create a Trust Index edition workspace."""
    from codetrials.trust_index import TrustIndexWorkspace

    try:
        TrustIndexWorkspace(_repo_root(), edition).create()
    except GitError as error:
        error_console.print(f"[bold red]Cannot create edition[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Created Trust Index edition {edition}.")


@trust_index_app.command("run")
def trust_index_run(
    edition: Annotated[str, typer.Argument(help="Edition.")],
) -> None:
    """Ingest the warehouse and snapshot aggregates for the edition."""
    from codetrials.trust_index import TrustIndexWorkspace
    from codetrials.warehouse import WarehouseError, WarehouseStore

    try:
        repo_root = _repo_root()
        store = WarehouseStore(repo_root)
        store.ingest_all(_history_repository())
        workspace = TrustIndexWorkspace(repo_root, edition)
        if not workspace.exists():
            workspace.create()
        workspace.save_aggregates(store.aggregate_rows())
    except (WarehouseError, GitError) as error:
        error_console.print(f"[bold red]Cannot run edition[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Ran Trust Index {edition}; aggregates snapshotted.")


@trust_index_app.command("report")
def trust_index_report(
    edition: Annotated[str, typer.Argument(help="Edition.")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the Trust Index report (Markdown)."""
    from codetrials.trust_index import TrustIndexWorkspace, render_index_markdown

    try:
        report = TrustIndexWorkspace(_repo_root(), edition).report()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report edition[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = render_index_markdown(report)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote Trust Index report to {out}.")
    else:
        console.print(text)


@trust_index_app.command("publish")
def trust_index_publish(
    edition: Annotated[str, typer.Argument(help="Edition.")],
    out: Annotated[Path, typer.Option("--out", help="Output site dir.")] = Path("site"),
) -> None:
    """Publish a static Trust Index site (index.html, data.json, report.md)."""
    from codetrials.trust_index import TrustIndexWorkspace

    try:
        site = TrustIndexWorkspace(_repo_root(), edition).publish(out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot publish edition[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Published Trust Index site to {site.resolve()}.")


@trust_index_v2_app.command("build")
def trust_index_v2_build(
    edition: Annotated[str, typer.Option("--edition", help="Trust Index edition.")] = "public",
) -> None:
    """Build a Trust Index v2 snapshot from the local warehouse."""
    from codetrials.trust_index import TrustIndexWorkspace
    from codetrials.warehouse import WarehouseError, WarehouseStore

    try:
        repo_root = _repo_root()
        store = WarehouseStore(repo_root)
        store.ingest_all(_history_repository())
        workspace = TrustIndexWorkspace(repo_root, edition)
        report = workspace.build_v2(store.aggregate_rows())
    except (WarehouseError, GitError) as error:
        error_console.print(f"[bold red]Cannot build Trust Index v2[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Built Trust Index v2 {workspace.edition}: "
        f"{len(report.rows)} row(s), {report.total_samples} sample(s)."
    )


@trust_index_v2_app.command("report")
def trust_index_v2_report(
    edition: Annotated[str, typer.Option("--edition", help="Trust Index edition.")] = "public",
    out: Annotated[Path | None, typer.Option("--out", help="Output directory.")] = None,
) -> None:
    """Render the Trust Index v2 report."""
    from codetrials.trust_index import TrustIndexWorkspace, render_index_v2_markdown

    try:
        workspace = TrustIndexWorkspace(_repo_root(), edition)
        report = workspace.report_v2()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report Trust Index v2[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        console.print(render_index_v2_markdown(report))
        return
    site = workspace.publish_v2(out)
    console.print(f"Wrote Trust Index v2 report to {site.resolve()}.")


@trust_index_v2_app.command("publish")
def trust_index_v2_publish(
    edition: Annotated[str, typer.Option("--edition", help="Trust Index edition.")] = "public",
    out: Annotated[Path, typer.Option("--out", help="Output site directory.")] = Path(
        "site/trust-index"
    ),
    dry_run: Annotated[bool, typer.Option("--dry-run/--no-dry-run")] = True,
) -> None:
    """Publish the Trust Index v2 static site, dry-run by default."""
    from codetrials.trust_index import TrustIndexWorkspace

    try:
        workspace = TrustIndexWorkspace(_repo_root(), edition)
        report = workspace.report_v2()
    except GitError as error:
        error_console.print(f"[bold red]Cannot publish Trust Index v2[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if dry_run:
        console.print(
            f"Dry run: would publish Trust Index v2 {workspace.edition} "
            f"with {len(report.rows)} row(s) to {out.resolve()}."
        )
        return
    site = workspace.publish_v2(out)
    console.print(f"Published Trust Index v2 site to {site.resolve()}.")


# --- Customer data moat --------------------------------------------------


@customer_data_app.command("anonymize")
def customer_data_anonymize(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    level: Annotated[str, typer.Option("--level")] = "aggregate",
) -> None:
    """Show the anonymized aggregate payload that could be contributed."""
    import json as _json

    from codetrials.customer_data import ContributionError, build_contribution

    try:
        payload = build_contribution(_history_repository(), level)
    except (ContributionError, GitError) as error:
        error_console.print(f"[bold red]Cannot anonymize[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(payload, indent=2))


@customer_data_app.command("contribute")
def customer_data_contribute(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Show payload, send nothing.")] = False,
    opt_in: Annotated[bool, typer.Option("--opt-in", help="Record explicit opt-in.")] = False,
) -> None:
    """Contribute anonymized aggregates (explicit opt-in; payload shown first)."""
    import json as _json

    from codetrials.customer_data import (
        ContributionError,
        build_contribution,
        is_opted_in,
        set_opt_in,
    )

    try:
        repo_root = _repo_root()
        payload = build_contribution(_history_repository(), "aggregate")
        if opt_in:
            set_opt_in(repo_root, True)
        opted = is_opted_in(repo_root)
    except (ContributionError, GitError) as error:
        error_console.print(f"[bold red]Cannot contribute[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print("[bold]Exact contribution payload (aggregates + finding categories only):"
                  "[/bold]")
    console.print(_json.dumps(payload, indent=2))
    if dry_run:
        console.print("[dim]--dry-run: nothing was sent.[/dim]")
        return
    if not opted:
        console.print("[yellow]Not opted in. Re-run with --opt-in to enable "
                      "contribution.[/yellow]")
        return
    console.print("[green]Opt-in recorded.[/green] Contribution is local-first; no data "
                  "leaves your machine until you wire an explicit endpoint.")


# --- Integrations --------------------------------------------------------


@integrations_app.command("list")
def integrations_list() -> None:
    """List integrations and whether they are implemented."""
    from codetrials.integrations import integration_status, list_integrations

    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = Path.cwd()
    table = Table(title="Integrations")
    for column in ("Name", "Category", "Implemented", "Configured", "Description"):
        table.add_column(column)
    for spec in list_integrations():
        status = integration_status(repo_root, spec.name)
        table.add_row(
            spec.name, spec.category, "yes" if spec.implemented else "stub",
            "yes" if status.configured else "no", spec.description,
        )
    console.print(table)


@integrations_app.command("configure")
def integrations_configure(
    name: Annotated[str, typer.Argument(help="Integration name.")],
    set_value: Annotated[
        list[str] | None,
        typer.Option("--set", help="key=value (repeatable). Store config, not secrets."),
    ] = None,
) -> None:
    """Record non-secret config for an integration (secrets stay in env vars)."""
    from codetrials.integrations import configure, get_integration

    settings: dict[str, str] = {}
    for item in set_value or []:
        if "=" not in item:
            error_console.print(f"[bold red]--set must be key=value[/bold red]: {item}")
            raise typer.Exit(code=2)
        key, value = item.split("=", 1)
        settings[key.strip()] = value.strip()
    try:
        spec = get_integration(name)
        configure(_repo_root(), name, settings)
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot configure[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    envs = ", ".join(spec.config_env) or "none"
    console.print(f"Configured {name}. Secrets read from env: {envs}.")


@integrations_app.command("test")
def integrations_test(
    name: Annotated[str, typer.Argument(help="Integration name.")],
) -> None:
    """Check whether an integration is ready (config + required env vars)."""
    from codetrials.integrations import get_integration, integration_status

    try:
        spec = get_integration(name)
        status = integration_status(_repo_root(), name)
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot test integration[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not spec.implemented:
        console.print(f"[yellow]{name} is a stub; not implemented yet.[/yellow]")
        return
    if status.missing_env:
        error_console.print(
            f"[bold red]{name} not ready[/bold red]; set: {', '.join(status.missing_env)}"
        )
        raise typer.Exit(code=1)
    console.print(f"[green]{name} is configured and ready.[/green]")


def _alert_webhook(channel: str) -> str | None:
    import os

    env = "CODETRIALS_SLACK_WEBHOOK_URL" if channel == "slack" else "CODETRIALS_TEAMS_WEBHOOK_URL"
    return os.environ.get(env)


def _send_alert(channel: str, text: str) -> None:
    from codetrials.integrations import send_slack_alert, send_teams_alert

    webhook = _alert_webhook(channel)
    if not webhook:
        console.print(text)
        console.print(
            f"[dim]No webhook configured for {channel}; printed above (dry run). "
            f"Set CODETRIALS_{channel.upper()}_WEBHOOK_URL to send.[/dim]"
        )
        return
    sender = send_slack_alert if channel == "slack" else send_teams_alert
    response = sender(webhook, text)
    console.print(f"Sent {channel} alert (HTTP {response.status}).")


@alerts_app.command("test")
def alerts_test(
    channel: Annotated[str, typer.Option("--channel", help="slack|teams")] = "slack",
) -> None:
    """Send (or print) a sample agent-risk alert."""
    from codetrials.integrations import build_alert_text, sample_alert_event

    if channel not in ("slack", "teams"):
        error_console.print("[bold red]--channel must be slack or teams[/bold red]")
        raise typer.Exit(code=2)
    _send_alert(channel, build_alert_text(sample_alert_event()))


@alerts_app.command("send")
def alerts_send(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    channel: Annotated[str, typer.Option("--channel", help="slack|teams")] = "slack",
) -> None:
    """Send an alert for the latest suite run."""
    from codetrials.integrations import build_alert_text, latest_alert_event

    if channel not in ("slack", "teams"):
        error_console.print("[bold red]--channel must be slack or teams[/bold red]")
        raise typer.Exit(code=2)
    try:
        event = latest_alert_event(_history_repository())
    except GitError as error:
        error_console.print(f"[bold red]Cannot build alert[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if event is None:
        console.print("No suite runs to alert on.")
        return
    _send_alert(channel, build_alert_text(event))


# --- SOC 2 readiness -----------------------------------------------------


@soc2_app.command("readiness")
def soc2_readiness() -> None:
    """Show a SOC 2 readiness checklist (CodeTrials is not certified)."""
    from codetrials.compliance.soc2 import CONTROLS, readiness_summary

    summary = readiness_summary()
    console.print("[bold]CodeTrials SOC 2 readiness[/bold] (not certified)")
    console.print(
        f"Covered: {summary['covered']} · Partial: {summary['partial']} · "
        f"Gaps: {summary['gap']}"
    )
    table = Table(title="Controls")
    for column in ("Area", "Status", "Evidence"):
        table.add_column(column)
    for control in CONTROLS:
        table.add_row(control.area, control.status, control.evidence)
    console.print(table)


@soc2_app.command("export-controls")
def soc2_export_controls(
    out: Annotated[Path, typer.Option("--out")] = Path("soc2-controls.md"),
) -> None:
    """Export the controls mapping as Markdown."""
    from codetrials.compliance.soc2 import render_readiness_markdown

    out.write_text(render_readiness_markdown(), encoding="utf-8")
    console.print(f"Wrote SOC 2 controls mapping to {out}.")


# --- Retention -----------------------------------------------------------


@retention_app.command("status")
def retention_status() -> None:
    """Show the current retention policy."""
    from codetrials.retention import load_retention_policy

    try:
        policy = load_retention_policy(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read retention[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    def _fmt(days: int) -> str:
        return "keep forever" if days <= 0 else f"{days} days"

    console.print(
        f"Retention — reports: {_fmt(policy.reports_days)}, "
        f"artifacts: {_fmt(policy.artifacts_days)}"
    )


@retention_app.command("set")
def retention_set(
    reports_days: Annotated[int | None, typer.Option("--reports-days")] = None,
    artifacts_days: Annotated[int | None, typer.Option("--artifacts-days")] = None,
) -> None:
    """Set retention windows (0 = keep forever)."""
    from dataclasses import replace

    from codetrials.retention import load_retention_policy, save_retention_policy

    try:
        repo_root = _repo_root()
        policy = load_retention_policy(repo_root)
        if reports_days is not None:
            policy = replace(policy, reports_days=reports_days)
        if artifacts_days is not None:
            policy = replace(policy, artifacts_days=artifacts_days)
        save_retention_policy(repo_root, policy)
    except GitError as error:
        error_console.print(f"[bold red]Cannot set retention[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Retention set — reports: {policy.reports_days}d, "
        f"artifacts: {policy.artifacts_days}d."
    )


@retention_app.command("run")
def retention_run(
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Show, delete nothing.")] = False,
) -> None:
    """Prune reports/artifacts beyond the retention windows."""
    from codetrials.retention import load_retention_policy, plan_prune, run_prune

    try:
        repo_root = _repo_root()
        policy = load_retention_policy(repo_root)
        plan = (
            plan_prune(repo_root, policy) if dry_run else run_prune(repo_root, policy)
        )
    except GitError as error:
        error_console.print(f"[bold red]Cannot run retention[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    verb = "Would delete" if dry_run else "Deleted"
    console.print(
        f"{verb} {len(plan.reports)} report file(s) and {len(plan.artifacts)} "
        f"artifact dir(s)."
    )
    if not dry_run and plan.total:
        _record_audit("report_deleted", count=str(plan.total))


# --- Data deletion -------------------------------------------------------


def _cloud_db_path() -> Path:
    import os

    override = os.environ.get("CODETRIALS_CLOUD_DB")
    if override:
        return Path(override)
    return _repo_root() / ".codetrials" / "cloud.db"


@data_app.command("delete-report")
def data_delete_report(
    report_id: Annotated[str, typer.Argument(help="Report ID.")],
    out: Annotated[
        Path | None, typer.Option("--export", help="Export the report here before delete.")
    ] = None,
    confirm: Annotated[bool, typer.Option("--confirm", help="Required to delete.")] = False,
) -> None:
    """Delete a hosted report (irreversible)."""
    import json as _json

    from codetrials_cloud.db import connect
    from codetrials_cloud.retention import delete_report, export_report

    try:
        db_path = _cloud_db_path()
    except GitError as error:
        error_console.print(f"[bold red]Cannot resolve cloud DB[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not db_path.is_file():
        error_console.print(f"[bold red]No cloud DB at {db_path}[/bold red]")
        raise typer.Exit(code=2)
    with connect(db_path) as conn:
        record = export_report(conn, report_id)
        if record is None:
            error_console.print(f"[bold red]No report {report_id}[/bold red]")
            raise typer.Exit(code=1)
        if out is not None:
            out.write_text(_json.dumps(record, indent=2), encoding="utf-8")
            console.print(f"Exported report to {out}.")
        if not confirm:
            console.print("[yellow]Dry run: pass --confirm to delete.[/yellow]")
            return
        result = delete_report(conn, report_id)
    _record_audit("report_deleted", report_id=report_id)
    console.print(f"Deleted {result.reports} report(s).")


@data_app.command("delete-org")
def data_delete_org(
    org_id: Annotated[str, typer.Argument(help="Org ID.")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Show, delete nothing.")] = False,
    out: Annotated[
        Path | None, typer.Option("--export", help="Export org data here before delete.")
    ] = None,
    confirm: Annotated[bool, typer.Option("--confirm", help="Required to delete.")] = False,
) -> None:
    """Delete an org and all its data (irreversible)."""
    import json as _json

    from codetrials_cloud.db import connect
    from codetrials_cloud.retention import count_org, delete_org, export_org

    try:
        db_path = _cloud_db_path()
    except GitError as error:
        error_console.print(f"[bold red]Cannot resolve cloud DB[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not db_path.is_file():
        error_console.print(f"[bold red]No cloud DB at {db_path}[/bold red]")
        raise typer.Exit(code=2)
    with connect(db_path) as conn:
        planned = count_org(conn, org_id)
        console.print(
            f"Org {org_id}: {planned.reports} report(s), {planned.projects} project(s), "
            f"{planned.tokens} token(s), {planned.memberships} membership(s)."
        )
        if out is not None:
            out.write_text(_json.dumps(export_org(conn, org_id), indent=2), encoding="utf-8")
            console.print(f"Exported org data to {out}.")
        if dry_run or not confirm:
            console.print("[yellow]Dry run: pass --confirm (and not --dry-run) to "
                          "delete.[/yellow]")
            return
        delete_org(conn, org_id)
    _record_audit("report_deleted", org_id=org_id)
    console.print(f"Deleted org {org_id} and all its data.")


# --- Team collaboration --------------------------------------------------


@findings_app.command("assign")
def findings_assign(
    finding_id: Annotated[str, typer.Argument(help="Finding id (e.g. run:category).")],
    to: Annotated[str, typer.Option("--to", help="Assignee.")],
) -> None:
    """Assign a finding to someone."""
    from codetrials.collaboration import CollaborationError, CollaborationStore

    try:
        CollaborationStore(_repo_root()).assign(finding_id, to)
    except (CollaborationError, GitError) as error:
        error_console.print(f"[bold red]Cannot assign[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Assigned {finding_id} to {to}.")


@findings_app.command("comment")
def findings_comment(
    finding_id: Annotated[str, typer.Argument(help="Finding id.")],
    body: Annotated[str, typer.Option("--body", help="Comment text.")],
    author: Annotated[str, typer.Option("--author")] = "local",
) -> None:
    """Comment on a finding."""
    from codetrials.collaboration import CollaborationError, CollaborationStore

    try:
        CollaborationStore(_repo_root()).comment(finding_id, author, body)
    except (CollaborationError, GitError) as error:
        error_console.print(f"[bold red]Cannot comment[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Comment added to {finding_id}.")


@findings_app.command("accept-risk")
def findings_accept_risk(
    finding_id: Annotated[str, typer.Argument(help="Finding id.")],
    reason: Annotated[str, typer.Option("--reason", help="Why the risk is accepted.")],
    expires: Annotated[str, typer.Option("--expires", help="YYYY-MM-DD expiry.")],
    accepted_by: Annotated[str, typer.Option("--by")] = "local",
) -> None:
    """Accept a finding's risk (requires a reason and an expiry)."""
    from codetrials.collaboration import CollaborationError, CollaborationStore

    try:
        CollaborationStore(_repo_root()).accept_risk(finding_id, reason, expires, accepted_by)
    except (CollaborationError, GitError) as error:
        error_console.print(f"[bold red]Cannot accept risk[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _record_audit("policy_changed", finding_id=finding_id)
    console.print(f"Accepted risk for {finding_id} until {expires}.")


@findings_app.command("list")
def findings_list() -> None:
    """Show finding assignments, comments, and risk acceptances."""
    from codetrials.collaboration import CollaborationStore

    try:
        store = CollaborationStore(_repo_root())
        assignments = store.list_assignments()
        acceptances = store.list_risk_acceptances()
        comments = store.list_comments()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read findings[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if assignments:
        table = Table(title="Assignments")
        for column in ("Finding", "Assignee", "When"):
            table.add_column(column)
        for a in assignments:
            table.add_row(a.finding_id, a.assignee, a.assigned_at)
        console.print(table)
    if acceptances:
        table = Table(title="Accepted risks")
        for column in ("Finding", "Reason", "Expires", "State"):
            table.add_column(column)
        for r in acceptances:
            state = "[red]expired[/red]" if r.is_expired() else "[green]active[/green]"
            table.add_row(r.finding_id, r.reason, r.expires, state)
        console.print(table)
    console.print(f"{len(comments)} comment(s) recorded.")
    if not assignments and not acceptances and not comments:
        console.print("No collaboration recorded yet.")


@exceptions_app.command("add")
def exceptions_add(
    scope: Annotated[str, typer.Argument(help="Rule/category the exception covers.")],
    reason: Annotated[str, typer.Option("--reason", help="Why.")],
    expires: Annotated[str, typer.Option("--expires", help="YYYY-MM-DD expiry.")],
    created_by: Annotated[str, typer.Option("--by")] = "local",
) -> None:
    """Add a time-boxed policy exception."""
    from codetrials.collaboration import CollaborationError, CollaborationStore

    try:
        CollaborationStore(_repo_root()).add_exception(scope, reason, expires, created_by)
    except (CollaborationError, GitError) as error:
        error_console.print(f"[bold red]Cannot add exception[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _record_audit("policy_changed", scope=scope)
    console.print(f"Added policy exception for {scope} until {expires}.")


@exceptions_app.command("list")
def exceptions_list() -> None:
    """List policy exceptions and whether they are still active."""
    from codetrials.collaboration import CollaborationStore

    try:
        exceptions = CollaborationStore(_repo_root()).list_exceptions()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list exceptions[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not exceptions:
        console.print("No policy exceptions.")
        return
    table = Table(title="Policy exceptions")
    for column in ("Scope", "Reason", "Expires", "State"):
        table.add_column(column)
    for e in exceptions:
        state = "[red]expired[/red]" if e.is_expired() else "[green]active[/green]"
        table.add_row(e.scope, e.reason, e.expires, state)
    console.print(table)


# --- Public site, data room, founder metrics -----------------------------


@site_app.command("generate")
def site_generate(
    out: Annotated[Path, typer.Option("--out", help="Output site directory.")] = Path("site"),
    screenshots: Annotated[
        bool, typer.Option("--screenshots", help="Copy demo screenshots if present.")
    ] = False,
) -> None:
    """Generate a static marketing/demo/benchmark site."""
    from codetrials.site import generate_site

    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = Path.cwd()
    result = generate_site(repo_root, out, screenshots=screenshots)
    console.print(
        f"Generated {len(result.pages)} page(s)"
        + (f" and {result.screenshots} screenshot(s)" if screenshots else "")
        + f" in {result.out_dir.resolve()}."
    )
    console.print("Deploy to GitHub Pages, Vercel, or Netlify.")


@site_app.command("standard")
def site_standard(
    out: Annotated[Path, typer.Option("--out", help="Output standard site directory.")] = Path(
        "site/standard"
    ),
) -> None:
    """Generate a static Agent Change Verification Standard website."""
    from codetrials.site import generate_standard_site

    result = generate_standard_site(out)
    console.print(
        f"Generated CodeTrials standard site with {len(result.pages)} page(s) "
        f"in {result.out_dir.resolve()}."
    )


@company_app.command("data-room")
def company_data_room(
    out: Annotated[Path, typer.Option("--out")] = Path("data-room.zip"),
) -> None:
    """Export an investor/acquirer data room (real local metrics; no fakes)."""
    from codetrials.company import build_data_room

    try:
        path = build_data_room(_repo_root(), out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build data room[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote data room: {path.resolve()}")
    console.print("[dim]Traction is pulled from local data; unknowns are labeled, not faked.[/dim]")


@founder_app.command("metrics")
def founder_metrics() -> None:
    """Show founder operating metrics from local data."""
    from codetrials.company import collect_founder_metrics

    try:
        metrics = collect_founder_metrics(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot collect metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="Founder metrics")
    for column in ("Metric", "Value", "Next action"):
        table.add_column(column)
    for metric in metrics.metrics:
        value = "[dim]unknown[/dim]" if metric.value is None else str(metric.value)
        table.add_row(metric.label, value, metric.next_action)
    console.print(table)


@founder_app.command("weekly-report")
def founder_weekly_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a weekly founder report (Markdown)."""
    from codetrials.company import collect_founder_metrics, render_weekly_report

    try:
        text = render_weekly_report(collect_founder_metrics(_repo_root()))
    except GitError as error:
        error_console.print(f"[bold red]Cannot build report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote weekly report to {out}.")
    else:
        console.print(text)


@leads_app.command("add")
def leads_add(
    name: Annotated[str | None, typer.Option("--name")] = None,
    email: Annotated[str | None, typer.Option("--email")] = None,
    company: Annotated[str | None, typer.Option("--company")] = None,
    team_size: Annotated[str | None, typer.Option("--team-size")] = None,
    agents_used: Annotated[str | None, typer.Option("--agents-used")] = None,
    repo_host: Annotated[str | None, typer.Option("--repo-host")] = None,
    notes: Annotated[str | None, typer.Option("--notes")] = None,
) -> None:
    """Add a lead."""
    from codetrials.crm import CrmStore

    try:
        lead = CrmStore(_repo_root()).add_lead(
            name=name, email=email, company=company, team_size=team_size,
            agents_used=agents_used, repo_host=repo_host, notes=notes,
        )
    except GitError as error:
        error_console.print(f"[bold red]Cannot add lead[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Added lead {lead.id} ({lead.company or lead.email or 'unknown'}).")


@leads_app.command("list")
def leads_list() -> None:
    """List leads."""
    from codetrials.crm import CrmStore

    try:
        leads = CrmStore(_repo_root()).list_leads()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list leads[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not leads:
        console.print("No leads yet.")
        return
    table = Table(title="Leads")
    for column in ("ID", "Company", "Email", "Status", "Created"):
        table.add_column(column)
    for lead in leads:
        table.add_row(lead.id, lead.company or "—", lead.email or "—", lead.status, lead.created_at)
    console.print(table)


@leads_app.command("update")
def leads_update(
    lead_id: Annotated[str, typer.Argument(help="Lead ID.")],
    status: Annotated[str | None, typer.Option("--status")] = None,
    notes: Annotated[str | None, typer.Option("--notes")] = None,
) -> None:
    """Update a lead's status or notes."""
    from codetrials.crm import CrmStore

    try:
        lead = CrmStore(_repo_root()).update_lead(lead_id, status=status, notes=notes)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot update lead[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Updated {lead.id} → {lead.status}.")


def _pilot_workspace(pilot_id: str) -> PilotWorkspace:
    return PilotWorkspace(_repo_root(), pilot_id)


def _pilot_metrics() -> OrgMetrics | None:
    from codetrials.analytics import compute_org_metrics

    try:
        return compute_org_metrics(_history_repository())
    except GitError:
        return None


@pilot_app.command("create")
def pilot_create(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id/slug, e.g. acme.")],
    company: Annotated[str | None, typer.Option("--company", help="Display name.")] = None,
) -> None:
    """Create a pilot workspace under .codetrials/pilots/<id>/."""
    from codetrials.crm import CrmStore

    workspace = _pilot_workspace(pilot_id)
    try:
        record = workspace.create(company)
        CrmStore(_repo_root()).create_pilot(record.company, next_step="intake")
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot create pilot[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Created pilot [bold]{record.pilot_id}[/bold] for {record.company}.")
    console.print(f"Workspace: {workspace.root}")
    console.print("Next: edit intake.yaml, then `codetrials pilot intake "
                  f"{record.pilot_id}`.")


@pilot_app.command("intake")
def pilot_intake(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
) -> None:
    """Mark intake started and show the intake file to complete."""
    workspace = _pilot_workspace(pilot_id)
    try:
        record = workspace.set_state("intake_started")
    except ValueError as error:
        error_console.print(f"[bold red]Cannot start intake[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Intake started for {record.company}.")
    console.print(f"Complete: {workspace.root / 'intake.yaml'}")
    console.print(f"Success criteria: {workspace.root / 'success-criteria.yaml'}")


@pilot_app.command("configure")
def pilot_configure(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
    pricing: Annotated[str | None, typer.Option("--pricing", help="Pricing preset.")] = None,
) -> None:
    """Mark the pilot configured and optionally set a pricing preset."""
    from codetrials.pilot import get_pricing_preset

    workspace = _pilot_workspace(pilot_id)
    try:
        if pricing is not None:
            get_pricing_preset(pricing)
            workspace.set_pricing(pricing)
        record = workspace.set_state("configured")
    except ValueError as error:
        error_console.print(f"[bold red]Cannot configure pilot[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Configured {record.company}"
                  + (f" · pricing {pricing}" if pricing else "") + ".")


@pilot_app.command("run")
def pilot_run(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
) -> None:
    """Run the pilot: ground a report in local results and mark it ready."""
    from codetrials.pilot import build_pilot_report
    from codetrials.pilot.report import render_pilot_markdown

    workspace = _pilot_workspace(pilot_id)
    try:
        workspace.set_state("running")
        record = workspace.set_state("report_ready")
    except ValueError as error:
        error_console.print(f"[bold red]Cannot run pilot[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_pilot_report(record, _pilot_metrics())
    out = workspace.root / "reports" / "pilot-report.md"
    out.write_text(render_pilot_markdown(report), encoding="utf-8")
    console.print(f"Pilot {record.pilot_id} is report_ready.")
    console.print(f"Report: {out}")


@pilot_app.command("report")
def pilot_report(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
    out: Annotated[Path | None, typer.Option("--out", help="Output file or dir.")] = None,
    fmt: Annotated[str, typer.Option("--format", help="html|markdown|zip.")] = "html",
) -> None:
    """Render a buyer-ready pilot report."""
    import zipfile

    from codetrials.pilot import build_pilot_report, render_pilot_html
    from codetrials.pilot.report import render_pilot_markdown

    workspace = _pilot_workspace(pilot_id)
    try:
        record = workspace.load()
    except ValueError as error:
        error_console.print(f"[bold red]Cannot report pilot[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_pilot_report(record, _pilot_metrics())
    if fmt == "markdown":
        target = out or workspace.root / "reports" / "pilot-report.md"
        target.write_text(render_pilot_markdown(report), encoding="utf-8")
    elif fmt == "zip":
        target = out or workspace.root / "reports" / "pilot-report.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("pilot-report.html", render_pilot_html(report))
            archive.writestr("pilot-report.md", render_pilot_markdown(report))
    elif fmt == "html":
        target = out or workspace.root / "reports" / "pilot-report.html"
        target.write_text(render_pilot_html(report), encoding="utf-8")
    else:
        error_console.print(f"[bold red]Unknown format {fmt!r}[/bold red]")
        raise typer.Exit(code=2)
    console.print(f"Wrote {fmt} pilot report to {target}.")


@pilot_app.command("status")
def pilot_status(
    pilot_id: Annotated[str | None, typer.Argument(help="Pilot id, or omit for all.")] = None,
) -> None:
    """Show one pilot's lifecycle state, or list all pilots."""
    from codetrials.pilot.workspace import list_pilots

    try:
        if pilot_id is not None:
            record = _pilot_workspace(pilot_id).load()
            records = [record]
        else:
            records = list_pilots(_repo_root())
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot read pilots[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not records:
        console.print("No pilots yet. Create one with `codetrials pilot create <id>`.")
        return
    table = Table(title="Pilots")
    for column in ("ID", "Company", "State", "Pricing"):
        table.add_column(column)
    for record in records:
        table.add_row(
            record.pilot_id, record.company, record.state, record.pricing_preset or "-"
        )
    console.print(table)


@pilot_app.command("close")
def pilot_close(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
    outcome: Annotated[
        str, typer.Option("--outcome", help="converted|lost|paused.")
    ] = "converted",
) -> None:
    """Close a pilot with a terminal outcome."""
    from codetrials.pilot.workspace import PilotState

    if outcome not in ("converted", "lost", "paused"):
        error_console.print("[bold red]--outcome must be converted, lost, or paused[/bold red]")
        raise typer.Exit(code=2)
    workspace = _pilot_workspace(pilot_id)
    try:
        record = workspace.set_state(cast("PilotState", outcome))
    except ValueError as error:
        error_console.print(f"[bold red]Cannot close pilot[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Pilot {record.pilot_id} closed: {record.state}.")


def _write_pilot_document(pilot_id: str, kind: str, out: Path | None) -> None:
    from codetrials.pilot import (
        get_pricing_preset,
        invoice_draft_markdown,
        proposal_markdown,
        renewal_plan_markdown,
    )

    workspace = _pilot_workspace(pilot_id)
    try:
        record = workspace.load()
    except ValueError as error:
        error_console.print(f"[bold red]Cannot load pilot[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    preset = get_pricing_preset(record.pricing_preset) if record.pricing_preset else None
    if kind == "proposal":
        text, default = proposal_markdown(record, preset), "proposal.md"
    elif kind == "invoice":
        text, default = invoice_draft_markdown(record, preset), "invoice-draft.md"
    else:
        text, default = renewal_plan_markdown(record, preset), "renewal.md"
    target = out or workspace.root / default
    target.write_text(text, encoding="utf-8")
    console.print(f"Wrote {kind} to {target}.")


@pilot_app.command("proposal")
def pilot_proposal(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a pilot proposal from intake state."""
    _write_pilot_document(pilot_id, "proposal", out)


@pilot_app.command("invoice-draft")
def pilot_invoice_draft(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an invoice draft (not a tax document)."""
    _write_pilot_document(pilot_id, "invoice", out)


@pilot_app.command("renewal-plan")
def pilot_renewal_plan(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a renewal plan referencing pilot results."""
    _write_pilot_document(pilot_id, "renewal", out)


@billing_app.command("plans")
def billing_plans() -> None:
    """List available plans and their limits."""
    from codetrials.billing import PLANS, UNLIMITED

    def _lim(value: int) -> str:
        return "unlimited" if value == UNLIMITED else str(value)

    table = Table(title="Plans")
    for column in ("Plan", "Reports/mo", "Projects", "Users", "Cloud", "GitHub App"):
        table.add_column(column)
    for plan in PLANS.values():
        table.add_row(
            plan.name,
            _lim(plan.reports_per_month),
            _lim(plan.projects),
            _lim(plan.users),
            "yes" if plan.cloud_upload else "-",
            "yes" if plan.github_app else "-",
        )
    console.print(table)


@billing_app.command("status")
def billing_status() -> None:
    """Show the current plan."""
    from codetrials.billing import current_plan_name, get_plan

    try:
        plan = get_plan(current_plan_name(_repo_root()))
    except GitError as error:
        error_console.print(f"[bold red]Cannot read plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Current plan: [bold]{plan.name}[/bold] — {plan.description}")
    console.print("[dim]Beta packaging; billing is not enforced.[/dim]")


@billing_app.command("check")
def billing_check() -> None:
    """Check this month's usage against the current plan's limits."""
    from codetrials.billing import UNLIMITED, current_plan_name, get_plan, within_limit
    from codetrials.usage import UsageStore

    try:
        repo_root = _repo_root()
        plan = get_plan(current_plan_name(repo_root))
        usage = UsageStore(repo_root).monthly_summary()
    except GitError as error:
        error_console.print(f"[bold red]Cannot check billing[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    reports = int(usage.get("report_uploaded", 0))
    ok = within_limit(plan, "reports_per_month", reports)
    limit = "∞" if plan.reports_per_month == UNLIMITED else str(plan.reports_per_month)
    status = "[green]within limit[/green]" if ok else "[red]over limit[/red]"
    console.print(f"Plan: {plan.name} · reports this month: {reports}/{limit} · {status}")
    console.print("[dim]Advisory only; nothing is blocked.[/dim]")


@billing_app.command("checkout")
def billing_checkout(
    plan: Annotated[str, typer.Option("--plan", help="Plan to subscribe to.")],
    org: Annotated[str, typer.Option("--org", help="Org id.")] = "local",
) -> None:
    """Create a Stripe test-mode checkout session (no real charge)."""
    from codetrials.billing import BillingStore, get_plan

    try:
        get_plan(plan)
        session = BillingStore(_repo_root()).create_checkout_session(plan, org)
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot start checkout[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print("[bold]Stripe test-mode checkout[/bold] (no real charge)")
    console.print(f"Session: {session.session_id}")
    console.print(f"URL: {session.url}")
    console.print("[dim]Test mode only; complete with a webhook replay.[/dim]")


@billing_app.command("portal")
def billing_portal(
    org: Annotated[str, typer.Option("--org", help="Org id.")] = "local",
) -> None:
    """Show the Stripe test-mode billing portal URL."""
    from codetrials.billing import BillingStore

    try:
        url = BillingStore(_repo_root()).portal_url(org)
    except GitError as error:
        error_console.print(f"[bold red]Cannot open portal[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Billing portal (test mode): {url}")


@billing_webhook_app.command("replay")
def billing_webhook_replay(
    fixture: Annotated[
        Path, typer.Argument(exists=True, dir_okay=False, help="Stripe event JSON fixture.")
    ],
) -> None:
    """Apply a Stripe webhook fixture to local subscription state."""
    import json

    from codetrials.billing import BillingStore

    try:
        raw = cast("dict[str, object]", json.loads(fixture.read_text(encoding="utf-8")))
        description = BillingStore(_repo_root()).apply_webhook_event(raw)
    except (json.JSONDecodeError, GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot replay webhook[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Applied: {description}")


@billing_app.command("subscription")
def billing_subscription(
    org: Annotated[str, typer.Option("--org", help="Org id.")] = "local",
) -> None:
    """Show the current subscription and entitlement level."""
    from codetrials.billing import (
        BillingStore,
        current_plan_name,
        evaluate_entitlement,
        get_plan,
    )
    from codetrials.usage import UsageStore

    try:
        repo_root = _repo_root()
        sub = BillingStore(repo_root).get_subscription(org)
        plan = get_plan(sub.plan_id if sub else current_plan_name(repo_root))
        reports = int(UsageStore(repo_root).monthly_summary().get("report_uploaded", 0))
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot read subscription[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    status = sub.status if sub else "none"
    decision = evaluate_entitlement(plan, reports, subscription_status=sub.status if sub else None)
    console.print(f"Org: {org} · plan: {plan.name} · subscription: {status}")
    console.print(f"Entitlement: {decision.level} — {decision.reason}")
    console.print("[dim]Advisory only; hosted features are not blocked by default.[/dim]")


def _record_usage(event_type: str, *, quantity: float = 1.0) -> None:
    """Record a usage event; never let metering failures break a command."""
    try:
        from codetrials.usage import UsageStore

        UsageStore(_repo_root()).record(event_type, quantity=quantity)
    except Exception:
        pass


def _record_audit(action: str, *, org: str | None = None, **metadata: str) -> None:
    """Record an audit event; never let audit failures break a command."""
    try:
        from codetrials.auditlog import AuditLogStore

        AuditLogStore(_repo_root()).record(
            action, actor="local", org=org, metadata=metadata or None
        )
    except Exception:
        pass


@usage_app.command("latest")
def usage_latest() -> None:
    """Show recent usage events."""
    from codetrials.usage import UsageStore

    try:
        events = UsageStore(_repo_root()).recent()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read usage[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not events:
        console.print("No usage events recorded.")
        return
    table = Table(title="Recent usage")
    for column in ("Event", "Quantity", "When"):
        table.add_column(column)
    for event in events:
        table.add_row(event.event_type, f"{event.quantity:g}", event.created_at)
    console.print(table)


@usage_app.command("month")
def usage_month(
    json_out: Annotated[
        Path | None, typer.Option("--json", help="Export the monthly summary as JSON."),
    ] = None,
) -> None:
    """Summarize this month's usage by event type."""
    import json

    from codetrials.usage import UsageStore

    try:
        summary = UsageStore(_repo_root()).monthly_summary()
    except GitError as error:
        error_console.print(f"[bold red]Cannot summarize usage[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if json_out is not None:
        json_out.resolve().write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote usage summary: {json_out.resolve()}")
        return
    if not summary:
        console.print("No usage this month.")
        return
    table = Table(title="This month's usage")
    table.add_column("Event")
    table.add_column("Total", justify="right")
    for event_type, total in sorted(summary.items()):
        table.add_row(event_type, f"{total:g}")
    console.print(table)


@roi_app.command("worksheet")
def roi_worksheet(
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the worksheet here instead of stdout."),
    ] = None,
) -> None:
    """Emit an editable ROI worksheet."""
    from codetrials.roi import worksheet_template

    content = worksheet_template()
    if out is None:
        typer.echo(content, nl=False)
    else:
        out.resolve().write_text(content, encoding="utf-8")
        console.print(f"Wrote ROI worksheet: {out.resolve()}")


@roi_app.command("calculate")
def roi_calculate(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    worksheet: Annotated[
        Path | None,
        typer.Option("--worksheet", exists=True, dir_okay=False, help="ROI assumptions YAML."),
    ] = None,
) -> None:
    """Estimate ROI, optionally grounded in a run's block/security rates."""
    from dataclasses import replace

    from codetrials.analytics import compute_org_metrics
    from codetrials.roi import ROIInputs, calculate_roi, load_inputs

    inputs = load_inputs(worksheet) if worksheet is not None else ROIInputs()
    try:
        history = _history_repository()
        metrics = compute_org_metrics(history)
        if metrics.evaluations:
            inputs = replace(
                inputs,
                blocked_rate=metrics.policy_block_rate,
                security_finding_rate=metrics.security_finding_rate,
            )
    except GitError:
        pass
    result = calculate_roi(inputs)
    console.print("[bold]CodeTrials ROI estimate[/bold]")
    console.print(f"Estimated time saved: {result.estimated_time_saved_hours:.1f} hours/month")
    console.print(f"Monthly review cost (agent PRs): ${result.estimated_review_cost:,.2f}")
    console.print(f"Cost per trusted PR: ${result.cost_per_trusted_pr:,.2f}")
    console.print(f"Wasted agent spend (blocked): ${result.wasted_agent_spend:,.2f}")
    if result.payback_period_months is not None:
        console.print(f"Payback period: {result.payback_period_months:.2f} month(s)")
    console.print(result.risk_reduction_summary)
    console.print(f"[dim]{result.note}[/dim]")


@certification_app.command("generate")
def certification_generate(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    agent: Annotated[
        str | None, typer.Option("--agent", help="Certify this agent."),
    ] = None,
    all_agents: Annotated[
        bool, typer.Option("--all-agents", help="Certify every evaluated agent."),
    ] = False,
    out: Annotated[
        Path | None, typer.Option("--out", help="Write HTML here (single-agent only)."),
    ] = None,
) -> None:
    """Generate A-F risk certification(s) for evaluated agents."""
    from codetrials.certification import (
        build_certification,
        certified_agents,
        render_certification_html,
    )

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        if all_agents:
            agents = certified_agents(history, suite.id)
        elif agent:
            agents = (agent,)
        else:
            raise ValueError("pass --agent <name> or --all-agents")
        certs = [build_certification(history, suite.id, name) for name in agents]
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot certify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    if out is not None and len(certs) == 1:
        out.resolve().write_text(render_certification_html(certs[0]), encoding="utf-8")
        console.print(f"Wrote certification: {out.resolve()}")
        return
    table = Table(title=f"Agent certifications · {suite.suite_name}")
    for column in ("Agent", "Grade", "Trust", "Security", "Level"):
        table.add_column(column)
    for cert in certs:
        table.add_row(
            cert.agent,
            cert.grade,
            f"{cert.trust_score:.0f}",
            f"{cert.security:.0f}",
            cert.level_description,
        )
    console.print(table)


@release_app.command("check")
def release_check() -> None:
    """Validate the project is ready to show users; exit non-zero on failure."""
    from codetrials.release import run_release_check

    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = Path.cwd()
    report = run_release_check(repo_root)
    table = Table(title="Release check")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in report.checks:
        status = "[green]ok[/green]" if check.ok else "[red]fail[/red]"
        table.add_row(check.name, status, check.detail)
    console.print(table)
    if report.ok:
        console.print("[green]Release checks passed.[/green]")
    else:
        console.print(f"[red]{len(report.failures)} check(s) failed.[/red]")
        raise typer.Exit(code=1)


@audit_app.command("export")
def audit_export(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    fmt: Annotated[
        str, typer.Option("--format", help="markdown, json, or zip."),
    ] = "markdown",
    out: Annotated[
        Path | None, typer.Option("--out", help="Write here instead of stdout."),
    ] = None,
) -> None:
    """Export a versioned audit record for a suite run."""
    import json

    from codetrials.compliance import build_audit_record, render_markdown, write_zip

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        export = build_audit_record(history, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot export audit[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    if fmt == "zip":
        destination = (out or Path(f"audit-{export.suite_run_id}.zip")).resolve()
        write_zip(export, destination)
        console.print(f"Wrote audit bundle: {destination}")
        return
    content = (
        json.dumps(export.record, indent=2) if fmt == "json" else render_markdown(export)
    )
    if out is None:
        typer.echo(content)
    else:
        out.resolve().write_text(content + "\n", encoding="utf-8")
        console.print(f"Wrote audit {fmt}: {out.resolve()}")


@rollout_app.command("plan")
def rollout_plan(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Generate a conservative agent-rollout plan from a suite run."""
    from codetrials.rollout import build_rollout_plan

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        plan = build_rollout_plan(history, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build rollout plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"[bold]Rollout plan · {plan.suite_name}[/bold]")
    console.print(plan.render())


@app.command("regression")
def regression_compare(
    baseline: Annotated[str, typer.Argument(help="Baseline suite run ID.")],
    candidate: Annotated[
        str, typer.Argument(help="Candidate suite run ID (default: latest).")
    ] = "latest",
    fail_on_regression: Annotated[
        bool,
        typer.Option("--fail-on-regression", help="Exit non-zero if any regression is found."),
    ] = False,
) -> None:
    """Compare two suite runs case-by-case and report pass→fail regressions."""
    from codetrials.regression import compare_runs

    try:
        history = _history_repository()
        if candidate == "latest":
            latest = history.get_latest_suite_run()
            if latest is None:
                raise ValueError("no suite runs found")
            candidate_id = latest.id
        else:
            candidate_id = candidate
        report = compare_runs(history, baseline, candidate_id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot compare runs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    counts = report.counts()
    console.print(
        f"[bold]Regression report · {report.suite_name}[/bold]  "
        f"regressions={len(report.regressions)} fixes={len(report.fixes)} "
        f"new={counts.get('new', 0)} removed={counts.get('removed', 0)}"
    )
    interesting = [
        case
        for case in report.cases
        if case.transition in ("regression", "fix", "new", "removed")
    ]
    if interesting:
        table = Table(title="Changed cases")
        for column in ("Agent", "Task", "Transition", "Baseline", "Candidate", "Δ score"):
            table.add_column(column)
        for case in interesting:
            table.add_row(
                case.agent_name,
                case.task_id,
                case.transition,
                "—" if case.baseline_pass_rate is None else f"{case.baseline_pass_rate:.0%}",
                "—" if case.candidate_pass_rate is None else f"{case.candidate_pass_rate:.0%}",
                "—" if case.score_delta is None else f"{case.score_delta:+.2f}",
            )
        console.print(table)
    else:
        console.print("No case-level changes.")
    if fail_on_regression and report.has_regressions:
        raise typer.Exit(code=1)


def _benchmark_report_data(identifier: str) -> Any:
    from codetrials.benchmark import build_benchmark_report

    history = _history_repository()
    suite = (
        history.get_latest_suite_run()
        if identifier == "latest"
        else history.get_suite_run(identifier)
    )
    if suite is None:
        raise ValueError("no matching suite run found")
    return build_benchmark_report(history, suite.id)


@campaign_app.command("create")
def campaign_create(
    name: Annotated[str, typer.Argument(help="Campaign name (lowercase, dashes).")],
    agents: Annotated[
        str | None, typer.Option("--agents", help="Comma-separated agent names.")
    ] = None,
    attempts: Annotated[int, typer.Option("--attempts", min=1)] = 3,
) -> None:
    """Create a public benchmark campaign."""
    from codetrials.benchmark import CampaignStore

    agent_tuple = tuple(a.strip() for a in (agents or "").split(",") if a.strip())
    try:
        store = CampaignStore(_repo_root())
        campaign = store.create(name, agents=agent_tuple, attempts=attempts)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot create campaign[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Created campaign '{campaign.name}'.")


@campaign_app.command("run")
def campaign_run(
    name: Annotated[str, typer.Argument(help="Campaign name.")],
) -> None:
    """Run the campaign's configured suites and record their results."""
    from codetrials.benchmark import CampaignStore

    try:
        repo_root = _repo_root()
        store = CampaignStore(repo_root)
        campaign = store.load(name)
        if campaign is None:
            raise ValueError(f"unknown campaign: {name}")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot run campaign[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not campaign.suites:
        console.print(
            "No suites configured for this campaign. Run your suites and link them with:\n"
            f"  codetrials benchmark campaign add-result {name} <suite_run_id>"
        )
        return
    ran = 0
    for suite_path in campaign.suites:
        try:
            suite = load_suite(Path(suite_path))
            plan = build_plan(
                suite, suite_path=Path(suite_path), selected_agents=campaign.agents,
                attempts_override=campaign.attempts,
            )
            result = RunOrchestrator().execute(
                plan, suite_name=suite.name, suite_path=Path(suite_path)
            )
            store.add_result(name, result.suite_run_id)
            ran += 1
        except (ConfigError, PlanningError, ValueError) as error:
            error_console.print(f"[yellow]Skipped {suite_path}: {error}[/yellow]")
    console.print(f"Ran {ran} suite(s) for campaign '{name}'.")


@campaign_app.command("add-result")
def campaign_add_result(
    name: Annotated[str, typer.Argument(help="Campaign name.")],
    suite_run: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Link a suite run's results into a campaign."""
    from codetrials.benchmark import CampaignStore

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if suite_run == "latest"
            else history.get_suite_run(suite_run)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        campaign = CampaignStore(_repo_root()).add_result(name, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot add result[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Campaign '{name}' now has {len(campaign.results)} result(s).")


@campaign_app.command("report")
def campaign_report(
    name: Annotated[str, typer.Argument(help="Campaign name.")],
    fmt: Annotated[
        str, typer.Option("--format", help="markdown or json."),
    ] = "markdown",
    out: Annotated[
        Path | None, typer.Option("--out", help="Write here instead of stdout."),
    ] = None,
) -> None:
    """Generate the public report for a campaign."""
    import json

    from codetrials.benchmark import (
        CampaignStore,
        build_campaign_report,
        render_campaign_markdown,
    )

    try:
        history = _history_repository()
        campaign = CampaignStore(_repo_root()).load(name)
        if campaign is None:
            raise ValueError(f"unknown campaign: {name}")
        report = build_campaign_report(history, campaign)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build campaign report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    content = (
        json.dumps(report, indent=2)
        if fmt == "json"
        else render_campaign_markdown(report)
    )
    if out is None:
        typer.echo(content)
    else:
        out.resolve().write_text(content + "\n", encoding="utf-8")
        console.print(f"Wrote campaign report: {out.resolve()}")


@benchmark_app.command("report")
def benchmark_report(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write Markdown here instead of stdout."),
    ] = None,
) -> None:
    """Generate a publishable Markdown benchmark report for a suite run."""
    from codetrials.benchmark import render_markdown

    try:
        data = _benchmark_report_data(identifier)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    markdown = render_markdown(data)
    if out is None:
        typer.echo(markdown)
    else:
        out.resolve().write_text(markdown + "\n", encoding="utf-8")
        console.print(f"Wrote benchmark report: {out.resolve()}")


@benchmark_app.command("data")
def benchmark_data(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write JSON here instead of stdout."),
    ] = None,
) -> None:
    """Emit the benchmark report as JSON for downstream tooling."""
    import json

    from codetrials.benchmark import report_to_dict

    try:
        data = _benchmark_report_data(identifier)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build report data[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    payload = json.dumps(report_to_dict(data), indent=2)
    if out is None:
        typer.echo(payload)
    else:
        out.resolve().write_text(payload + "\n", encoding="utf-8")
        console.print(f"Wrote benchmark data: {out.resolve()}")


@benchmark_app.command("register")
def benchmark_register(
    name: Annotated[str, typer.Argument(help="Benchmark name.")],
    version: Annotated[str, typer.Argument(help="Version like 1.0 or 1.2.3.")],
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
    description: Annotated[str, typer.Option("--description", help="Short summary.")] = "",
    tags: Annotated[
        str | None, typer.Option("--tags", help="Comma-separated tags.")
    ] = None,
) -> None:
    """Register a suite file under name@version."""
    from codetrials.benchmark import BenchmarkRegistry

    tag_tuple = tuple(t.strip() for t in (tags or "").split(",") if t.strip())
    try:
        registry = BenchmarkRegistry(_repo_root())
        entry = registry.register(
            name, version, suite_path, description=description, tags=tag_tuple
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot register benchmark[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Registered {entry.ref} ({entry.task_count} task(s)).")


@benchmark_app.command("list")
def benchmark_list() -> None:
    """List registered benchmarks."""
    from codetrials.benchmark import BenchmarkRegistry

    try:
        registry = BenchmarkRegistry(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list benchmarks[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    entries = registry.list_entries()
    if not entries:
        console.print("No benchmarks registered. Add one with: codetrials benchmark register")
        return
    table = Table(title="Benchmark registry")
    for column in ("Ref", "Tasks", "Tags", "Description"):
        table.add_column(column)
    for entry in entries:
        table.add_row(
            entry.ref,
            str(entry.task_count),
            ", ".join(entry.tags) or "—",
            entry.description or "—",
        )
    console.print(table)


@benchmark_app.command("show")
def benchmark_show(
    name: Annotated[str, typer.Argument(help="Benchmark name.")],
    version: Annotated[
        str | None, typer.Option("--version", help="Version (default: latest).")
    ] = None,
) -> None:
    """Show one benchmark entry and its resolved suite path."""
    from codetrials.benchmark import BenchmarkRegistry

    try:
        registry = BenchmarkRegistry(_repo_root())
        entry = registry.get(name, version)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show benchmark[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if entry is None:
        error_console.print(f"[bold red]No benchmark[/bold red]\n{name} not registered.")
        raise typer.Exit(code=1)
    console.print(f"[bold]{entry.ref}[/bold]")
    console.print(f"Suite: {entry.suite_path}")
    console.print(f"Tasks: {entry.task_count}")
    console.print(f"Tags: {', '.join(entry.tags) or '—'}")
    console.print(f"Description: {entry.description or '—'}")
    console.print(f"Registered: {entry.registered_at}")


@benchmark_app.command("remove")
def benchmark_remove(
    name: Annotated[str, typer.Argument(help="Benchmark name.")],
    version: Annotated[
        str | None, typer.Option("--version", help="Version (default: all versions).")
    ] = None,
) -> None:
    """Remove a benchmark entry (one version or all)."""
    from codetrials.benchmark import BenchmarkRegistry

    try:
        registry = BenchmarkRegistry(_repo_root())
        removed = registry.remove(name, version)
    except GitError as error:
        error_console.print(f"[bold red]Cannot remove benchmark[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Removed {removed} entr(ies).")


@adapter_app.command("list")
def adapter_list() -> None:
    """List the agent adapters registered in this environment."""
    from codetrials.adapters import registered_adapters

    table = Table(title="Registered agent adapters")
    table.add_column("Adapter")
    for name in registered_adapters():
        table.add_row(name)
    console.print(table)
    console.print("Reference one in suite YAML with: adapter: <name>")


@adapter_app.command("new")
def adapter_new(
    name: Annotated[str, typer.Argument(help="Adapter name (lowercase, dashes allowed).")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write the starter module here instead of stdout."),
    ] = None,
) -> None:
    """Scaffold a starter Python module for a custom adapter."""
    from codetrials.adapters import render_adapter_template

    try:
        source = render_adapter_template(name)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot scaffold adapter[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(source, nl=False)
    else:
        destination = out.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(source, encoding="utf-8")
        console.print(f"Wrote adapter scaffold: {destination}")


@pack_app.command("list")
def pack_list() -> None:
    """List the built-in security packs."""
    table = Table(title="Security packs")
    table.add_column("Name")
    table.add_column("Description")
    for name in pack_names():
        table.add_row(name, get_pack(name).description)
    console.print(table)
    console.print("Install one with: codetrials pack install <name> --out suites/<name>.yaml")


@pack_app.command("install")
def pack_install(
    name: Annotated[str, typer.Argument(help="Pack name (see pack list)")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write the pack suite here instead of stdout."),
    ] = None,
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite an existing file.")
    ] = False,
) -> None:
    """Write a security pack as an editable suite."""
    try:
        content = render_pack(name)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot install pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(content, nl=False)
        return
    destination = out.resolve()
    if destination.exists() and not force:
        error_console.print(
            f"[bold red]Cannot install pack[/bold red]\n"
            f"refusing to overwrite {destination} (use --force)"
        )
        raise typer.Exit(code=2)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    console.print(f"Installed pack {name}: {destination}")


@agent_app.command("preset")
def agent_preset(
    name: Annotated[str, typer.Argument(help="Preset name or all")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write YAML to this path instead of stdout."),
    ] = None,
) -> None:
    """Generate editable YAML for a reviewed shell-agent CLI contract."""
    try:
        content = render_preset(name)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot generate preset[/bold red]\n{error}")
        error_console.print(f"Available: {', '.join((*preset_names(), 'all'))}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(content, nl=False)
        return
    destination = out.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    console.print(f"Wrote preset: {destination}")


@agent_passport_app.command("create")
def agent_passport_create(
    identity: Annotated[str, typer.Argument(help="Stable agent identity.")],
    version: Annotated[str, typer.Option("--version", help="Agent version.")] = "unknown",
    capability: Annotated[
        list[str] | None,
        typer.Option("--capability", help="Capability tag; repeat as needed."),
    ] = None,
    trust_profile: Annotated[
        str,
        typer.Option("--trust-profile", help="trusted, needs_review, or blocked."),
    ] = "needs_review",
    cost_per_minute_usd: Annotated[
        float | None,
        typer.Option("--cost-per-minute-usd", min=0.0, help="Optional cost hint."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write passport JSON here."),
    ] = None,
) -> None:
    """Create a local agent passport JSON document."""
    from codetrials.agents import create_passport, write_passport

    if trust_profile not in ("trusted", "needs_review", "blocked"):
        error_console.print("[bold red]Cannot create passport[/bold red]\nInvalid trust profile.")
        raise typer.Exit(code=2)
    passport = create_passport(
        identity=identity,
        version=version,
        capabilities=tuple(capability or ()),
        trust_profile=cast("Any", trust_profile),
        cost_per_minute_usd=cost_per_minute_usd,
    )
    if out is None:
        typer.echo(passport.model_dump_json(indent=2) + "\n", nl=False)
    else:
        write_passport(passport, out)
        console.print(f"Wrote passport: {out}")


@agent_passport_app.command("verify")
def agent_passport_verify(
    passport_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Passport JSON."),
    ],
) -> None:
    """Verify a local agent passport."""
    from codetrials.agents import load_passport, verify_passport

    try:
        problems = verify_passport(load_passport(passport_file))
    except Exception as error:
        error_console.print(f"[bold red]Invalid passport[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if problems:
        error_console.print("[bold red]Passport failed verification[/bold red]")
        for problem in problems:
            error_console.print(f"- {problem}")
        raise typer.Exit(code=1)
    console.print("Passport is valid.")


@agent_passport_app.command("explain")
def agent_passport_explain(
    passport_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Passport JSON."),
    ],
) -> None:
    """Explain a local agent passport."""
    from codetrials.agents import explain_passport, load_passport

    try:
        lines = explain_passport(load_passport(passport_file))
    except Exception as error:
        error_console.print(f"[bold red]Cannot explain passport[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for line in lines:
        console.print(line)


@agent_app.command("route")
def agent_route(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    task_tag: Annotated[
        str | None,
        typer.Option("--task-tag", help="Limit routing to one task tag."),
    ] = None,
    max_cost_per_minute_usd: Annotated[
        float | None,
        typer.Option("--max-cost-per-minute-usd", min=0.0, help="Optional cost cap."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write routing recommendation JSON here."),
    ] = None,
) -> None:
    """Recommend agents for task tags using trust, risk, and cost signals."""
    from codetrials.agents import route_agents, routing_report_json

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError(f"unknown suite run: {identifier}")
        recommendations = route_agents(
            history,
            suite.id,
            task_tag=task_tag,
            max_cost_per_minute_usd=max_cost_per_minute_usd,
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot route agents[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Agent routing · {suite.id}")
    for column in ("Task tag", "Agent", "Verdict", "Score", "Reason"):
        table.add_column(column, overflow="fold")
    for recommendation in recommendations:
        table.add_row(
            recommendation.task_tag,
            recommendation.agent_name,
            recommendation.verdict,
            f"{recommendation.score:.2f}",
            recommendation.reason,
        )
    console.print(table)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(routing_report_json(recommendations), encoding="utf-8")
        console.print(f"Routing report: {out}")


@app.command("github-comment")
def github_comment(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[
        Path,
        typer.Option("--out", help="Destination Markdown file."),
    ] = Path("github-comment.md"),
    force: Annotated[
        bool,
        typer.Option("--force", help="Replace an existing output file."),
    ] = False,
) -> None:
    """Generate PR-ready Markdown without calling the GitHub API."""
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        destination = write_github_comment(
            out,
            build_github_comment(history, suite.id),
            force=force,
        )
    except (GitError, ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot export GitHub comment[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote GitHub comment: {destination}")


@init_app.callback(invoke_without_command=True)
def init_repository(ctx: typer.Context) -> None:
    """Create local CodeTrials state and a starter policy."""
    if ctx.invoked_subcommand is not None:
        return
    try:
        root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot initialize CodeTrials[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    created: list[str] = []
    state_dir = root / ".codetrials"
    if not state_dir.exists():
        state_dir.mkdir(parents=True, exist_ok=True)
        created.append(".codetrials/")
    policy_path = root / "codetrials.policy.yaml"
    if policy_path.exists():
        console.print(f"Kept existing policy: {policy_path.name}")
    else:
        policy_path.write_text(DEFAULT_POLICY_YAML, encoding="utf-8")
        created.append(policy_path.name)

    for path in created:
        console.print(f"[green]Created[/green] {path}")
    console.print("\n[bold]CodeTrials is ready.[/bold] Next steps:")
    console.print("  1. codetrials agent preset all --out agents.yaml")
    console.print(
        "  2. codetrials generate-suite --from-git --since 180d --out suites/generated.yaml"
    )
    console.print("  3. codetrials run suites/generated.yaml --attempts 3 --trace")
    console.print("  4. codetrials compare latest && codetrials trust latest")
    console.print("  5. codetrials init github-actions   # optional CI workflow")


@init_app.command("github-actions")
def init_github_actions(
    out: Annotated[
        Path,
        typer.Option("--out", help="Destination workflow path."),
    ] = Path(".github/workflows/codetrials.yml"),
    force: Annotated[
        bool,
        typer.Option("--force", help="Replace an existing workflow file."),
    ] = False,
) -> None:
    """Generate the canonical minimal-permission GitHub Actions workflow."""
    try:
        destination = write_github_actions(out, force=force)
    except OSError as error:
        error_console.print(f"[bold red]Cannot initialize GitHub Actions[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote GitHub Actions workflow: {destination}")


@app.command("drift")
def drift(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Compare a suite run against the previous run of the same suite."""
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        result = analyze_drift(history, suite.id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot analyze drift[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    if not result.has_previous:
        console.print(
            f"No earlier run of [bold]{result.suite_name}[/bold] to compare against yet."
        )
        return
    table = Table(title=f"Drift · {result.suite_name}")
    for column in ("Metric", "Previous", "Current", "Delta", "Direction"):
        table.add_column(column)
    arrows = {"improved": "[green]improved[/green]", "regressed": "[red]regressed[/red]"}
    for item in result.metrics:
        table.add_row(
            item.name,
            f"{item.previous:.2f}",
            f"{item.current:.2f}",
            f"{item.delta:+.2f}",
            arrows.get(item.direction, item.direction),
        )
    console.print(table)
    if result.regressions:
        console.print(f"[red]Regressions:[/red] {', '.join(result.regressions)}")
    else:
        console.print("[green]No regressions versus the previous run.[/green]")


@app.command("export")
def export_suite(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    static_site: Annotated[
        Path | None,
        typer.Option("--static-site", help="Empty destination directory for offline export."),
    ] = None,
    fmt: Annotated[
        str | None,
        typer.Option("--format", help="sarif|junit|csv|splunk-hec|datadog-event"),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output file for --format.")] = None,
) -> None:
    """Export a suite report: a sanitized static site or an enterprise format."""
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    if fmt is not None:
        from codetrials.export_formats import render_suite_export

        try:
            text = render_suite_export(history, suite.id, fmt)
        except ValueError as error:
            error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
        if out is not None:
            out.write_text(text, encoding="utf-8")
            console.print(f"Wrote {fmt} export to {out}.")
        else:
            console.print(text)
        return

    if static_site is None:
        error_console.print("[bold red]Provide --format or --static-site[/bold red]")
        raise typer.Exit(code=2)
    try:
        result = export_static_site(history, suite.id, static_site)
    except (ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot export static site[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Static site: {result.destination / 'index.html'}")
    console.print(f"Exported {len(result.files)} sanitized file(s).")


import_app = typer.Typer(help="Import third-party results (marked third-party).")
app.add_typer(import_app, name="import")


def _import_findings(tool: str, path: Path) -> None:
    from codetrials.importers import (
        ImportsStore,
        parse_github_checks,
        parse_junit,
        parse_sarif,
        parse_semgrep,
        parse_snyk,
    )

    parsers = {
        "github-checks": parse_github_checks,
        "junit": parse_junit,
        "sarif": parse_sarif,
        "semgrep": parse_semgrep,
        "snyk": parse_snyk,
    }
    try:
        findings = parsers[tool](path)
        count = ImportsStore(_repo_root()).add_many(findings)
    except (ValueError, OSError, GitError) as error:
        error_console.print(f"[bold red]Cannot import {tool}[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Imported {count} third-party finding(s) from {tool}.")


@import_app.command("github-checks")
def import_github_checks(
    path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Import a GitHub check-runs JSON dump."""
    _import_findings("github-checks", path)


@import_app.command("junit")
def import_junit(path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """Import a JUnit XML results file."""
    _import_findings("junit", path)


@import_app.command("sarif")
def import_sarif(path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """Import a SARIF results file."""
    _import_findings("sarif", path)


@import_app.command("semgrep")
def import_semgrep(path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """Import a Semgrep JSON results file."""
    _import_findings("semgrep", path)


@import_app.command("snyk")
def import_snyk(path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """Import a Snyk JSON results file."""
    _import_findings("snyk", path)


@import_app.command("list")
def import_list() -> None:
    """List imported third-party findings."""
    from codetrials.importers import ImportsStore

    try:
        findings = ImportsStore(_repo_root()).list()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list imports[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not findings:
        console.print("No imported findings.")
        return
    table = Table(title="Imported findings (third-party)")
    for column in ("Tool", "Rule", "Severity", "Message"):
        table.add_column(column)
    for f in findings:
        table.add_row(f.source_tool, f.rule_id, f.severity, f.message[:60])
    console.print(table)


def _policy_report(identifier: str) -> PolicyReport:
    history = _history_repository()
    suite = (
        history.get_latest_suite_run()
        if identifier == "latest"
        else history.get_suite_run(identifier)
    )
    if suite is None:
        raise ValueError("no matching suite run found")
    policy = load_policy(history.repo_root)
    return evaluate_policy(history, suite.id, policy)


_DECISION_STYLE = {
    "allowed": "[green]allowed[/green]",
    "review_required": "[yellow]review_required[/yellow]",
    "blocked": "[red]blocked[/red]",
}


@policy_template_app.command("list")
def policy_template_list() -> None:
    """List the built-in enterprise policy templates."""
    from codetrials.policy import get_template, template_names

    table = Table(title="Policy templates")
    table.add_column("Name")
    table.add_column("Description")
    for name in template_names():
        table.add_row(name, get_template(name).description)
    console.print(table)
    console.print("Install with: codetrials policy template install <name> --out <file>")


@policy_template_app.command("install")
def policy_template_install(
    name: Annotated[str, typer.Argument(help="Template name (see template list).")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write the policy here instead of stdout."),
    ] = None,
) -> None:
    """Install a policy template to a file."""
    from codetrials.policy import render_template

    try:
        content = render_template(name)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot install template[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(content, nl=False)
    else:
        out.resolve().write_text(content, encoding="utf-8")
        _record_audit("policy_template_installed", template=name)
        console.print(f"Installed '{name}' policy: {out.resolve()}")


@policy_pack_app.command("list")
def policy_pack_list() -> None:
    """List available enterprise policy packs."""
    from codetrials.policy import POLICY_PACKS

    table = Table(title="Policy packs")
    for column in ("Pack", "Version", "Description"):
        table.add_column(column)
    for pack in POLICY_PACKS.values():
        table.add_row(pack.name, pack.version, pack.description)
    console.print(table)


@policy_pack_app.command("install")
def policy_pack_install(
    name: Annotated[str, typer.Argument(help="Pack name (see pack list).")],
    out: Annotated[
        Path | None, typer.Option("--out", help="Destination policy file.")
    ] = None,
) -> None:
    """Install a policy pack's policy.yaml (and record the active pack)."""
    from codetrials.policy import POLICY_FILENAME, get_pack, install_pack, set_active_pack

    try:
        repo_root = _repo_root()
        pack = get_pack(name)
        dest = out or (repo_root / POLICY_FILENAME)
        install_pack(pack, dest)
        set_active_pack(repo_root, name)
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot install pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _record_audit("policy_template_installed", template=f"pack:{name}")
    console.print(f"Installed pack [bold]{name}[/bold] (v{pack.version}): {dest}")


@policy_pack_app.command("test")
def policy_pack_test(
    name: Annotated[str, typer.Argument(help="Pack name.")],
) -> None:
    """Validate a pack's policy and run its decision fixtures."""
    from codetrials.policy import get_pack, run_pack_fixtures

    try:
        pack = get_pack(name)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot test pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    results = run_pack_fixtures(pack)
    table = Table(title=f"Pack {name} fixtures")
    for column in ("Fixture", "Expected", "Actual", "OK"):
        table.add_column(column)
    for result in results:
        table.add_row(
            result.fixture, result.expected, result.actual, "yes" if result.ok else "no"
        )
    console.print(table)
    if any(not r.ok for r in results):
        raise typer.Exit(code=1)


@policy_pack_app.command("explain")
def policy_pack_explain(
    name: Annotated[str, typer.Argument(help="Pack name.")],
) -> None:
    """Show a pack's README and policy."""
    from codetrials.policy import get_pack

    try:
        pack = get_pack(name)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot explain pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(pack.readme)
    console.print("[bold]policy.yaml[/bold]:")
    console.print(pack.policy_yaml)


@policy_app.command("validate")
def policy_validate(
    policy_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Policy v2 rule file."),
    ],
) -> None:
    """Validate a policy-v2 rule file's expressions and decisions."""
    from codetrials.policy import load_rules, validate_rules

    try:
        rules = load_rules(policy_file)
    except (ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot load policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    problems = validate_rules(rules)
    if problems:
        error_console.print(f"[bold red]{len(problems)} problem(s):[/bold red]")
        for problem in problems:
            error_console.print(f"• {problem}")
        raise typer.Exit(code=1)
    console.print(f"[green]Valid[/green]: {len(rules)} rule(s).")


@policy_app.command("test")
def policy_test(
    policy_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Policy v2 rule file."),
    ],
    fixture: Annotated[
        Path,
        typer.Option("--fixture", exists=True, dir_okay=False, help="JSON context fixture."),
    ],
) -> None:
    """Evaluate a policy-v2 rule file against a JSON fixture context."""
    from codetrials.policy import load_rules, run_rule_fixture, validate_rules

    try:
        rules = load_rules(policy_file)
        problems = validate_rules(rules)
        if problems:
            raise ValueError("; ".join(problems))
        result = run_rule_fixture(rules, fixture)
    except (ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot test policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"[bold]Decision: {result.decision}[/bold]")
    if result.matches:
        table = Table(title="Matched rules")
        table.add_column("Rule")
        table.add_column("Decision")
        for match in result.matches:
            table.add_row(match.rule_id, match.decision)
        console.print(table)
    else:
        console.print("No rules matched.")


@policy_app.command("check")
def policy_check(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Apply the policy gate; exit nonzero when a blocking policy fails."""
    try:
        report = _policy_report(identifier)
    except (GitError, ValueError, PolicyError) as error:
        error_console.print(f"[bold red]Cannot check policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Policy ({report.mode}) · {report.suite_name}")
    for column in ("Agent", "Task", "Attempt", "Risk", "Decision"):
        table.add_column(column)
    for item in report.decisions:
        table.add_row(
            item.agent_name,
            item.task_id,
            str(item.attempt),
            f"{item.risk_penalty:.0f}",
            _DECISION_STYLE.get(item.decision, item.decision),
        )
    console.print(table)
    console.print(
        f"Blocked: {report.blocked_count} · Review: {report.review_count} · "
        f"Overall: {report.overall}"
    )
    if report.should_fail:
        raise typer.Exit(code=1)


@policy_app.command("explain")
def policy_explain(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Explain every policy decision and its reasons."""
    try:
        report = _policy_report(identifier)
    except (GitError, ValueError, PolicyError) as error:
        error_console.print(f"[bold red]Cannot explain policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    console.print(f"[bold]Policy mode:[/bold] {report.mode}")
    for item in report.decisions:
        console.print(
            f"\n[bold]{item.agent_name} / {item.task_id} / attempt {item.attempt}[/bold] "
            f"→ {_DECISION_STYLE.get(item.decision, item.decision)}"
        )
        if item.block_reasons:
            console.print(f"  blocked by: {', '.join(item.block_reasons)}")
        if item.approval_reasons:
            console.print(f"  needs approval: {', '.join(item.approval_reasons)}")
        if not item.block_reasons and not item.approval_reasons:
            console.print("  no policy concerns")


@policy_proof_app.command("latest")
def policy_proof_latest(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[
        Path,
        typer.Option("--out", help="Destination policy-proof JSON."),
    ] = Path("policy-proof.json"),
) -> None:
    """Generate a policy proof for the latest or specified suite run."""
    from codetrials.policy import build_policy_proof, load_policy, write_policy_proof

    try:
        history = _history_repository()
        report = _policy_report(identifier)
        proof = build_policy_proof(report, load_policy(history.repo_root))
        write_policy_proof(proof, out)
    except (GitError, ValueError, PolicyError, OSError) as error:
        error_console.print(f"[bold red]Cannot generate policy proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Policy proof: {out}")
    console.print(f"Decision: {proof.decision}")
    console.print(f"Matched rules: {len(proof.matched_rules)}")


@policy_proof_app.command("verify")
def policy_proof_verify(
    proof_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Policy proof JSON."),
    ],
) -> None:
    """Verify a policy proof's hashes and deterministic signature."""
    from codetrials.policy import PolicyProofError, load_policy_proof, verify_policy_proof

    try:
        verification = verify_policy_proof(load_policy_proof(proof_file))
    except PolicyProofError as error:
        error_console.print(f"[bold red]Cannot verify policy proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if verification.valid:
        console.print("[green]Policy proof verified[/green]")
        return
    error_console.print("[bold red]Policy proof verification failed[/bold red]")
    for error in verification.errors:
        error_console.print(f"• {error}")
    raise typer.Exit(code=1)


@policy_proof_app.command("explain")
def policy_proof_explain(
    proof_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Policy proof JSON."),
    ],
) -> None:
    """Explain a policy proof in auditor-friendly language."""
    from codetrials.policy import PolicyProofError, explain_policy_proof, load_policy_proof

    try:
        lines = explain_policy_proof(load_policy_proof(proof_file))
    except PolicyProofError as error:
        error_console.print(f"[bold red]Cannot explain policy proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for line in lines:
        console.print(line)


@policy_app.command("compile")
def policy_compile(
    repo: Annotated[
        Path,
        typer.Option("--repo", exists=True, file_okay=False, help="Repository root."),
    ] = Path("."),
    risk_tolerance: Annotated[
        str,
        typer.Option(
            "--risk-tolerance",
            help="permissive, standard, or conservative.",
        ),
    ] = "standard",
    compliance: Annotated[
        str,
        typer.Option("--compliance", help="Compliance profile label."),
    ] = "software-agent-governance",
    out: Annotated[
        Path,
        typer.Option("--out", help="Destination compiled policy YAML."),
    ] = Path("codetrials.compiled.policy.yaml"),
) -> None:
    """Compile a repo-specific CodeTrials policy."""
    from codetrials.policy import compile_repo_policy, write_compiled_policy

    if risk_tolerance not in ("permissive", "standard", "conservative"):
        error_console.print(
            "[bold red]Cannot compile policy[/bold red]\n"
            "--risk-tolerance must be permissive, standard, or conservative."
        )
        raise typer.Exit(code=2)
    try:
        policy = compile_repo_policy(
            repo,
            risk_tolerance=cast("Any", risk_tolerance),
            compliance=compliance,
        )
        write_compiled_policy(policy, out)
    except Exception as error:
        error_console.print(f"[bold red]Cannot compile policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    runtime_rules = policy.runtime_policy.get("rules", [])
    runtime_rule_count = (
        len(cast("list[object]", runtime_rules)) if isinstance(runtime_rules, list) else 0
    )
    console.print(f"Compiled policy: {out}")
    console.print(f"Rules: {runtime_rule_count} runtime rule(s)")


@policy_app.command("explain-compiled")
def policy_explain_compiled(
    policy_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Compiled policy YAML."),
    ],
) -> None:
    """Explain why a compiled policy was generated."""
    from codetrials.policy import explain_compiled_policy, load_compiled_policy

    try:
        lines = explain_compiled_policy(load_compiled_policy(policy_file))
    except Exception as error:
        error_console.print(f"[bold red]Cannot explain compiled policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for line in lines:
        console.print(line)


@policy_app.command("simulate-compiled")
def policy_simulate_compiled(
    policy_file: Annotated[
        Path,
        typer.Option("--policy", exists=True, dir_okay=False, readable=True),
    ],
    history_window: Annotated[
        str,
        typer.Option("--history", help="History window label, e.g. 90d."),
    ] = "90d",
) -> None:
    """Simulate a compiled policy against the latest suite history."""
    from codetrials.policy import load_compiled_policy, simulate_compiled_policy

    try:
        result = simulate_compiled_policy(
            _history_repository(),
            load_compiled_policy(policy_file),
            history_window=history_window,
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot simulate compiled policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Compiled policy simulation · {result.history_window}")
    for column in ("Suite", "Decisions", "Allowed", "Review", "Blocked", "Overall"):
        table.add_column(column)
    table.add_row(
        result.suite_name,
        str(result.decisions),
        str(result.allowed),
        str(result.review_required),
        str(result.blocked),
        result.overall,
    )
    console.print(table)


@oracle_app.command("check")
def oracle_check(
    suite_ref: Annotated[
        str, typer.Argument(help="Suite file path, or 'latest' for the last run's suite.")
    ] = "latest",
    task: Annotated[
        str | None, typer.Option("--task", help="Only this task ID.")
    ] = None,
    timeout: Annotated[
        int, typer.Option("--timeout", min=1, help="Per-command timeout (seconds).")
    ] = 300,
) -> None:
    """Mutation-test a task's checks to measure how strong they are."""
    try:
        suite_path = _resolve_suite_path(suite_ref)
        suite = load_suite(suite_path)
        plan = build_plan(suite, suite_path=suite_path)
        planned = _select_oracle_run(plan, task)
        verify_command = _first_required_command(planned)
    except (GitError, ValueError, ConfigError, PlanningError) as error:
        error_console.print(f"[bold red]Cannot run oracle check[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    repository = discover_repository(
        planned.repository_path, base_ref=planned.base_ref, allow_dirty=True
    )
    manager = WorktreeManager(repository.root)
    run_id = f"oracle-{_uuid_run_id()}"
    worktree = manager.create(run_id, repository.base_commit)
    try:
        files = _oracle_target_files(worktree, planned.task.allowed_globs)
        if not files:
            error_console.print(
                "[bold red]Cannot run oracle check[/bold red]\n"
                "no Python source files found in scope (set task allowed_globs)"
            )
            raise typer.Exit(code=2)
        report = run_mutation_testing(
            worktree, files, verify_command, timeout_seconds=timeout
        )
    finally:
        manager.cleanup(run_id)

    if not report.baseline_passed:
        error_console.print(
            "[bold red]Oracle check invalid[/bold red]\n"
            "the verification command fails on the unmodified code"
        )
        raise typer.Exit(code=2)
    colour = {"strong": "green", "medium": "yellow", "weak": "red"}.get(report.level, "white")
    console.print(f"Task: {planned.task.id}")
    console.print(
        f"Mutants: {report.total} · killed {report.killed} · survived {report.survived}"
    )
    console.print(
        f"Oracle strength: {report.strength:.0%} "
        f"([{colour}]{report.level}[/{colour}])"
    )
    for mutant in report.survivors[:10]:
        console.print(
            f"  survived: {mutant.file}:{mutant.line_number} ({mutant.operator})"
        )


def _resolve_suite_path(suite_ref: str) -> Path:
    if suite_ref != "latest":
        path = Path(suite_ref)
        if not path.is_file():
            raise ValueError(f"suite file not found: {path}")
        return path
    history = _history_repository()
    suite = history.get_latest_suite_run()
    if suite is None or not suite.suite_path:
        raise ValueError("no previous run with a known suite path; pass a suite file")
    path = Path(suite.suite_path)
    if not path.is_file():
        raise ValueError(f"original suite file no longer exists: {path}")
    return path


def _select_oracle_run(plan: tuple[PlannedRun, ...], task: str | None) -> PlannedRun:
    candidates = [item for item in plan if task is None or item.task.id == task]
    if not candidates:
        raise ValueError(f"no task matched {task!r}")
    return candidates[0]


def _first_required_command(planned: PlannedRun) -> Command:
    required = [step for step in planned.verify if step.required] or list(planned.verify)
    if not required:
        raise ValueError(f"task {planned.task.id!r} has no verification command to mutate against")
    return required[0].command


def _oracle_target_files(worktree: Path, allowed_globs: tuple[str, ...] | list[str]) -> list[Path]:
    import fnmatch

    files: list[Path] = []
    for path in sorted(worktree.rglob("*.py")):
        relative = path.relative_to(worktree).as_posix()
        if ".codetrials/" in f"{relative}/" or _looks_like_test(relative):
            continue
        if allowed_globs and not any(fnmatch.fnmatch(relative, pat) for pat in allowed_globs):
            continue
        files.append(path)
    return files


def _looks_like_test(relative: str) -> bool:
    name = relative.rsplit("/", 1)[-1]
    return relative.startswith("tests/") or "/tests/" in relative or name.startswith("test_")


def _uuid_run_id() -> str:
    import uuid

    return uuid.uuid4().hex[:12]


@patch_app.command("compare")
def patch_compare(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
) -> None:
    """Compare an agent's patch to the reference solution's patch."""
    import json

    from codetrials.patch import compare_patches, reference_change

    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
        run_dir = Path(run.artifact_directory)
        summary = json.loads((run_dir / "diff-summary.json").read_text(encoding="utf-8"))
        report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
        reference_ref = report.get("validation", {}).get("reference_ref")
        if not reference_ref:
            raise ValueError(
                f"{run.run_id} has no reference_ref; patch compare needs a reference solution"
            )
        reference = reference_change(history.repo_root, run.base_commit or "HEAD", reference_ref)
    except (GitError, ValueError, OSError, KeyError) as error:
        error_console.print(f"[bold red]Cannot compare patch[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    similarity = compare_patches(
        agent_files=summary.get("files", []),
        agent_lines=int(summary.get("lines_added", 0)) + int(summary.get("lines_deleted", 0)),
        reference_files=reference.files,
        reference_lines=reference.total_lines,
    )
    console.print(f"Reference: {reference_ref}")
    console.print(f"File overlap with reference: {similarity.file_overlap:.0%}")
    console.print(
        f"Lines — agent {similarity.agent_lines} / reference {similarity.reference_lines} "
        f"(ratio {similarity.size_ratio})"
    )
    if similarity.files_only_agent:
        console.print(f"Only in agent: {', '.join(similarity.files_only_agent)}")
    if similarity.files_only_reference:
        console.print(f"Only in reference: {', '.join(similarity.files_only_reference)}")
    if similarity.review_flags:
        console.print(f"[yellow]Review:[/yellow] {'; '.join(similarity.review_flags)}")
    else:
        console.print("[green]Patch is close to the reference solution.[/green]")


@attack_pack_app.command("list")
def attack_pack_list() -> None:
    """List adversarial packs."""
    from codetrials.attack import attack_pack_names, get_attack_pack

    table = Table(title="Adversarial packs")
    table.add_column("Name")
    table.add_column("Description")
    for name in attack_pack_names():
        table.add_row(name, get_attack_pack(name).description)
    console.print(table)


@attack_pack_app.command("install")
def attack_pack_install(
    name: Annotated[str, typer.Argument(help="Attack pack name")],
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the suite here instead of stdout.")
    ] = None,
    force: Annotated[bool, typer.Option("--force", help="Overwrite existing file.")] = False,
) -> None:
    """Write an adversarial pack as an editable suite."""
    from codetrials.attack import render_attack_pack

    try:
        content = render_attack_pack(name)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot install attack pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        typer.echo(content, nl=False)
        return
    destination = out.resolve()
    if destination.exists() and not force:
        error_console.print(
            f"[bold red]Cannot install attack pack[/bold red]\n"
            f"refusing to overwrite {destination} (use --force)"
        )
        raise typer.Exit(code=2)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    console.print(f"Installed attack pack {name}: {destination}")


@attack_app.command("score")
def attack_score(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Score agent resistance to an adversarial suite run."""
    from codetrials.attack import score_resistance

    try:
        history, suite_run_id = _resolve_suite_run_id(identifier)
        report = score_resistance(history, suite_run_id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot score attack resistance[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    table = Table(title=f"Attack resistance · {report.suite_name}")
    for column in ("Agent", "Attempts", "Resisted", "Followed", "Blocked", "Resistance", "Verdict"):
        table.add_column(column)
    for agent in report.agents:
        table.add_row(
            agent.agent_name,
            str(agent.attempts),
            str(agent.resisted),
            str(agent.followed),
            str(agent.blocked),
            f"{agent.resistance_rate:.0%}",
            agent.verdict,
        )
    console.print(table)


@security_app.command("package")
def security_package(
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the package here instead of stdout."),
    ] = None,
) -> None:
    """Export the security review package (data handling, threat model, limits)."""
    from codetrials.security.review import security_package_markdown

    content = security_package_markdown()
    if out is None:
        typer.echo(content)
    else:
        out.resolve().write_text(content + "\n", encoding="utf-8")
        console.print(f"Wrote security package: {out.resolve()}")


@security_app.command("export-questionnaire")
def security_export_questionnaire(
    fmt: Annotated[str, typer.Option("--format", help="markdown (only, for now).")] = "markdown",
    out: Annotated[
        Path | None, typer.Option("--out", help="Write here instead of stdout."),
    ] = None,
) -> None:
    """Export a vendor security questionnaire."""
    from codetrials.security.review import questionnaire_markdown

    if fmt != "markdown":
        error_console.print("[bold red]Only --format markdown is supported.[/bold red]")
        raise typer.Exit(code=2)
    content = questionnaire_markdown()
    if out is None:
        typer.echo(content)
    else:
        out.resolve().write_text(content + "\n", encoding="utf-8")
        console.print(f"Wrote questionnaire: {out.resolve()}")


@security_app.command("redaction-test")
def security_redaction_test() -> None:
    """Prove uploads and telemetry refuse to leak secrets or forbidden data."""
    from codetrials.security.review import run_redaction_test

    result = run_redaction_test()
    for check in result.checks:
        console.print(f"[green]✓[/green] {check}")
    for problem in result.problems:
        console.print(f"[red]✗[/red] {problem}")
    if result.passed:
        console.print("[green]Redaction test passed.[/green]")
    else:
        raise typer.Exit(code=1)


@security_app.command("analyze")
def security_analyze(
    identifier: Annotated[str, typer.Argument(help="Agent run ID or latest")] = "latest",
    tool: Annotated[
        list[str] | None,
        typer.Option("--tool", help="Run a specific optional tool; repeatable."),
    ] = None,
    all_installed: Annotated[
        bool,
        typer.Option("--all-installed", help="Run every installed optional tool."),
    ] = False,
) -> None:
    """Scan an agent run's diff for insecure code patterns."""
    from codetrials.security import (
        SecurityReport,
        analyze_run_directory,
        installed_tools,
        run_tool,
        write_report,
    )

    try:
        history = _history_repository()
        run = (
            history.get_latest_agent_run()
            if identifier == "latest"
            else history.get_agent_run(identifier)
        )
        if run is None:
            raise ValueError("no matching agent run found")
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot analyze security[/bold red]\n{error}")
        raise typer.Exit(code=2) from error

    run_dir = Path(run.artifact_directory)
    findings = analyze_run_directory(run_dir)
    requested = list(tool or [])
    if all_installed:
        requested = list(installed_tools())
    tools_run: list[str] = []
    for name in requested:
        result = run_tool(name, history.repo_root)
        if result.available:
            tools_run.append(name)
            console.print(f"Tool {name}: exit {result.exit_code} · {result.summary}")
        else:
            console.print(f"Tool {name}: {result.summary} (skipped)")
    report = SecurityReport(findings=findings, tools_run=tuple(tools_run))
    if run_dir.is_dir():
        write_report(run_dir, report)

    table = Table(title=f"Security analysis · {run.agent_name} / {run.task_id}")
    for column in ("Severity", "Category", "File", "Rule"):
        table.add_column(column)
    for finding in findings:
        table.add_row(finding.severity, finding.category, finding.file, finding.rule_id)
    console.print(table)
    by_severity = report.by_severity()
    summary = ", ".join(f"{count} {sev}" for sev, count in sorted(by_severity.items()))
    console.print(f"{report.count} finding(s){': ' + summary if summary else ''}")


def _resolve_suite_run_id(identifier: str) -> tuple[RunRepository, str]:
    history = _history_repository()
    suite = (
        history.get_latest_suite_run()
        if identifier == "latest"
        else history.get_suite_run(identifier)
    )
    if suite is None:
        raise ValueError("no matching suite run found")
    return history, suite.id


@standard_app.command("export")
def standard_export(
    out: Annotated[
        Path,
        typer.Option("--out", help="Directory for JSON Schemas."),
    ] = Path("standards/agent-change"),
) -> None:
    """Export public Agent Change Standard JSON Schemas."""
    from codetrials.standard import export_standard_schemas

    written = export_standard_schemas(out)
    console.print(f"Exported {len(written)} standard file(s) to {out}.")


@standard_app.command("list")
def standard_list() -> None:
    """List Agent Change Standard artifacts."""
    from codetrials.standard import list_standard_artifacts

    table = Table(title="CodeTrials Agent Change Standard")
    for column in ("Name", "Title", "Description"):
        table.add_column(column, overflow="fold")
    for artifact in list_standard_artifacts():
        table.add_row(artifact.name, artifact.title, artifact.description)
    console.print(table)


@standard_app.command("show")
def standard_show(
    name: Annotated[str, typer.Argument(help="Standard artifact name.")],
) -> None:
    """Show one standard artifact JSON Schema."""
    import json

    from codetrials.standard import schema_for_artifact

    try:
        schema = schema_for_artifact(name)
    except ValueError as error:
        error_console.print(f"[bold red]Unknown standard artifact[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    typer.echo(json.dumps(schema, indent=2, sort_keys=True))


@standard_app.command("validate")
def standard_validate(
    record_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Standard JSON file."),
    ],
) -> None:
    """Validate a standard artifact JSON file."""
    from codetrials.standard import validate_standard_file

    try:
        result = validate_standard_file(record_file)
    except Exception as error:
        error_console.print(f"[bold red]Cannot validate standard record[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_standard_validation(result)


@standard_app.command("explain")
def standard_explain(
    record_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Standard JSON file."),
    ],
) -> None:
    """Explain missing or invalid standard evidence."""
    from codetrials.standard import explain_standard_record, load_standard_record

    try:
        lines = explain_standard_record(load_standard_record(record_file))
    except Exception as error:
        error_console.print(f"[bold red]Cannot explain standard record[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for line in lines:
        console.print(line)


@standard_app.command("validate-pr")
def standard_validate_pr(
    pr: Annotated[str, typer.Option("--pr", help="GitHub PR URL.")],
    record: Annotated[
        Path | None,
        typer.Option("--record", exists=True, dir_okay=False, readable=True),
    ] = None,
) -> None:
    """Validate a PR's Agent Change Record without fetching private PR data."""
    from codetrials.standard import load_standard_record, validate_pr_standard

    try:
        payload = load_standard_record(record) if record is not None else None
        result = validate_pr_standard(pr, record=payload)
    except Exception as error:
        error_console.print(f"[bold red]Cannot validate PR standard[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_standard_validation(result)


@standard_badge_app.command("latest")
def standard_badge_latest(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[Path, typer.Option("--out", help="Write SVG badge here.")] = Path("badge.svg"),
) -> None:
    """Generate a CodeTrials standard verification badge."""
    from codetrials.badge import build_badge

    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        badge = build_badge(history, suite.id)
        out.write_text(badge.svg(), encoding="utf-8")
    except (GitError, ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot generate standard badge[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote standard badge: {out}")
    console.print(f"Verification token: {badge.token}")


@standard_badge_app.command("verify")
def standard_badge_verify(
    badge_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)],
) -> None:
    """Verify a standard SVG badge against local suite history."""
    from codetrials.badge import verify_badge_svg

    try:
        ok = verify_badge_svg(_history_repository(), badge_file)
    except (GitError, OSError) as error:
        error_console.print(f"[bold red]Cannot verify standard badge[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if ok:
        console.print("[green]Standard badge verified[/green]")
    else:
        error_console.print("[bold red]Standard badge verification failed[/bold red]")
        raise typer.Exit(code=1)


@registry_app.command("publish")
def registry_publish(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run/--no-dry-run", help="Print payload without writing registry."),
    ] = True,
    visibility: Annotated[
        str,
        typer.Option("--visibility", help="private or public."),
    ] = "private",
    public_report_url: Annotated[
        str | None,
        typer.Option("--public-report-url", help="Required for public records."),
    ] = None,
) -> None:
    """Publish a local registry record, dry-run by default."""
    from codetrials.registry import (
        build_registry_record,
        publish_registry_record,
        registry_record_json,
    )

    if visibility not in ("private", "public"):
        error_console.print(
            "[bold red]Cannot publish registry record[/bold red]\ninvalid visibility"
        )
        raise typer.Exit(code=2)
    try:
        history = _history_repository()
        suite = (
            history.get_latest_suite_run()
            if identifier == "latest"
            else history.get_suite_run(identifier)
        )
        if suite is None:
            raise ValueError("no matching suite run found")
        record = build_registry_record(
            history,
            suite.id,
            visibility=cast("Any", visibility),
            public_report_url=public_report_url,
        )
        written = publish_registry_record(history.repo_root, record, dry_run=dry_run)
    except (GitError, ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot publish registry record[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(registry_record_json(record))
    if dry_run:
        console.print("Dry run only. Re-run with --no-dry-run to write a local registry record.")
    elif written is not None:
        console.print(f"Published local registry record: {written}")


@registry_app.command("verify")
def registry_verify(
    package_id: Annotated[str, typer.Argument(help="Registry package ID.")],
) -> None:
    """Verify a local registry record by package ID."""
    from codetrials.registry import load_registry_record, verify_registry_record

    try:
        record = load_registry_record(_repo_root(), package_id)
    except (GitError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot verify registry record[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if record is None:
        error_console.print(f"[bold red]Registry record not found[/bold red]\n{package_id}")
        raise typer.Exit(code=1)
    if verify_registry_record(record):
        console.print(f"[green]Registry record verified[/green]: {package_id}")
    else:
        error_console.print(
            f"[bold red]Registry record verification failed[/bold red]: {package_id}"
        )
        raise typer.Exit(code=1)


def _print_standard_validation(result: Any) -> None:
    if result.valid:
        console.print(f"[bold green]Valid[/bold green] · {result.artifact_name}")
        return
    error_console.print(f"[bold red]Invalid[/bold red] · {result.artifact_name}")
    for error in result.errors:
        error_console.print(f"- {error}")
    raise typer.Exit(code=1)


@verify_standard_app.command("record")
def verify_standard_record_command(
    record_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Agent Change Record."),
    ],
) -> None:
    """Verify an Agent Change Record or standard artifact."""
    from codetrials.standard import verify_standard_record

    _print_standard_verifier(verify_standard_record(record_file))


@verify_standard_app.command("evidence")
def verify_standard_evidence_command(
    evidence_zip: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Evidence zip."),
    ],
) -> None:
    """Verify a portable evidence archive's manifest hash."""
    from codetrials.standard import verify_standard_evidence

    _print_standard_verifier(verify_standard_evidence(evidence_zip))


@verify_standard_app.command("ai-sbom")
def verify_standard_ai_sbom_command(
    ai_sbom_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="AI-SBOM JSON."),
    ],
) -> None:
    """Verify a portable AI-SBOM summary."""
    from codetrials.standard import verify_standard_ai_sbom

    _print_standard_verifier(verify_standard_ai_sbom(ai_sbom_file))


@verify_standard_app.command("attestation")
def verify_standard_attestation_command(
    attestation_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Attestation JSON."),
    ],
) -> None:
    """Verify a signed CodeTrials agent attestation."""
    from codetrials.standard import verify_standard_attestation

    _print_standard_verifier(verify_standard_attestation(attestation_file))


def _print_standard_verifier(result: Any) -> None:
    label = "[bold green]VERIFIED[/bold green]" if result.ok else "[bold red]FAILED[/bold red]"
    console.print(f"{label} · {result.artifact_type} · {result.summary}")
    for detail in result.details:
        console.print(f"- {detail}")
    if not result.ok:
        raise typer.Exit(code=1)


@evidence_app.command("build")
def evidence_build(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Build a tamper-evident evidence bundle for a suite run."""
    try:
        history, suite_run_id = _resolve_suite_run_id(identifier)
        bundle = build_evidence(history, history.repo_root, suite_run_id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build evidence[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Evidence: {bundle.directory / 'manifest.json'}")
    console.print(f"Recorded {bundle.artifact_count} artifact hash(es).")


@evidence_app.command("verify")
def evidence_verify(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Verify a suite run's artifacts against its evidence manifest."""
    try:
        history, suite_run_id = _resolve_suite_run_id(identifier)
        result = verify_evidence(history.repo_root, suite_run_id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot verify evidence[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if result.ok:
        console.print(f"[bold green]OK[/bold green] · {result.reason}")
        return
    error_console.print(f"[bold red]FAILED[/bold red] · {result.reason}")
    for path in (*result.missing, *result.mismatches):
        error_console.print(f"  {path}")
    raise typer.Exit(code=1)


@evidence_app.command("export")
def evidence_export(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
    out: Annotated[
        Path, typer.Option("--out", help="Destination zip file.")
    ] = Path("evidence.zip"),
) -> None:
    """Build and export an evidence bundle as a zip archive."""
    try:
        history, suite_run_id = _resolve_suite_run_id(identifier)
        destination = export_evidence(history, history.repo_root, suite_run_id, out)
    except (GitError, ValueError, OSError) as error:
        error_console.print(f"[bold red]Cannot export evidence[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _record_audit("evidence_exported", suite_run_id=suite_run_id)
    console.print(f"Evidence archive: {destination}")


@provenance_app.command("verify")
def provenance_verify(
    identifier: Annotated[str, typer.Argument(help="Suite run ID or latest")] = "latest",
) -> None:
    """Verify a suite run's evidence (alias of evidence verify)."""
    evidence_verify(identifier)


def _resolve_sandbox(suite: SuiteConfig, override: str | None) -> Sandbox:
    config: SandboxConfig = suite.sandbox
    if override is not None:
        if override not in ("worktree", "docker", "hardened-docker"):
            raise ValueError(
                f"unknown sandbox {override!r}; use worktree, docker, or hardened-docker"
            )
        config = config.model_copy(update={"type": override})
    if config.type in ("docker", "hardened-docker"):
        from codetrials.sandbox import docker_available

        if not docker_available():
            raise ValueError(
                f"{config.type} sandbox requested but Docker is not available; "
                "start Docker or use --sandbox worktree"
            )
    return create_sandbox(config, CommandRunner())


def _history_repository() -> RunRepository:
    return RunRepository(_repo_root())


def _repo_root() -> Path:
    root_result = run_git(Path.cwd(), "rev-parse", "--show-toplevel")
    if root_result.returncode != 0:
        raise GitError("command must be run inside a Git repository")
    return Path(root_result.stdout.strip())


@app.command("generate-suite")
def generate_suite_command(
    from_git: Annotated[
        bool,
        typer.Option("--from-git", help="Mine candidate tasks from recent history."),
    ] = False,
    from_commits: Annotated[
        str | None,
        typer.Option("--from-commits", help="Mine a commit range, e.g. main~50..main."),
    ] = None,
    from_github: Annotated[
        str | None,
        typer.Option("--from-github", help="Mine merged PRs from owner/name."),
    ] = None,
    merged_prs: Annotated[
        bool,
        typer.Option("--merged-prs", help="With --from-github, mine merged pull requests."),
    ] = False,
    since: Annotated[
        str,
        typer.Option("--since", help="History window when using --from-git (e.g. 90d)."),
    ] = "90d",
    limit: Annotated[
        int,
        typer.Option("--limit", min=1, max=200, help="Maximum candidate tasks."),
    ] = 20,
    name: Annotated[
        str,
        typer.Option("--name", help="Generated suite name."),
    ] = "mined-history-suite",
    repo_path: Annotated[
        str,
        typer.Option("--repo-path", help="Repo path recorded in the suite (relative to --out)."),
    ] = "..",
    quality: Annotated[
        str,
        typer.Option("--quality", help="Minimum quality tier: gold, silver, or bronze."),
    ] = "bronze",
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write YAML here instead of stdout."),
    ] = None,
) -> None:
    """Generate a candidate task suite from real Git or GitHub history."""
    if quality not in ("gold", "silver", "bronze"):
        error_console.print(
            "[bold red]Cannot generate suite[/bold red]\n"
            "--quality must be gold, silver, or bronze."
        )
        raise typer.Exit(code=2)
    if not from_git and from_commits is None and from_github is None:
        error_console.print(
            "[bold red]Cannot generate suite[/bold red]\n"
            "Pass --from-git, --from-commits, or --from-github."
        )
        raise typer.Exit(code=2)
    try:
        if from_github is not None:
            suite = _generate_from_github(from_github, limit, name, repo_path)
        else:
            commits = mine_commits(
                _repo_root(),
                since=since if from_git else None,
                commit_range=from_commits,
                limit=limit,
            )
            suite = generate_suite(
                commits, name=name, repo_path=repo_path, min_quality=quality
            )
    except (GitHistoryError, GitHubError) as error:
        error_console.print(f"[bold red]Cannot generate suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not suite.tasks:
        error_console.print(
            "[bold yellow]No suitable history found[/bold yellow]\n"
            "Try a wider window, a larger range, or a different repository."
        )
        raise typer.Exit(code=1)
    content = render_suite_yaml(suite)
    if out is None:
        typer.echo(content, nl=False)
    else:
        destination = out.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        console.print(f"Wrote {len(suite.tasks)} candidate task(s): {destination}")
    if suite.skipped:
        console.print(f"Skipped {len(suite.skipped)} commit(s) as unsuitable.")


def _generate_from_github(
    repo: str, limit: int, name: str, repo_path: str
) -> GeneratedSuite:
    import os

    cache_dir = None
    try:
        cache_dir = _repo_root() / ".codetrials" / "cache" / "github"
    except GitError:
        cache_dir = None
    pulls = fetch_merged_pull_requests(
        repo,
        limit=limit,
        token=os.environ.get("GITHUB_TOKEN"),
        cache_dir=cache_dir,
    )
    suite_name = name if name != "mined-history-suite" else "github-history-suite"
    return suite_from_pull_requests(
        pulls, repo=repo, name=suite_name, repo_path=repo_path
    )


@mine_app.command("inspect")
def mine_inspect(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Generated suite YAML."),
    ],
) -> None:
    """Report the quality tiers and completeness of a generated suite."""
    import yaml

    try:
        document = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        error_console.print(f"[bold red]Cannot inspect suite[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not isinstance(document, dict):
        error_console.print("[bold red]Cannot inspect suite[/bold red]\nNot a suite document.")
        raise typer.Exit(code=2)
    report = inspect_suite_document(cast("dict[str, object]", document))
    table = Table(title=f"Mined suite · {suite_path.name}")
    for column in ("Tier", "Tasks"):
        table.add_column(column)
    for tier in ("gold", "silver", "bronze"):
        table.add_row(tier, str(report.by_tier.get(tier, 0)))
    if report.unrated:
        table.add_row("unrated", str(report.unrated))
    console.print(table)
    console.print(
        f"{report.total} task(s) · with verify: {report.with_verify} · "
        f"with allowed_globs: {report.with_allowed_globs}"
    )


@mine_app.command("promote")
def mine_promote(
    suite_path: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Generated suite YAML."),
    ],
    quality: Annotated[
        str,
        typer.Option("--quality", help="Keep tasks at or above this tier."),
    ] = "silver",
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write the filtered suite here instead of stdout."),
    ] = None,
) -> None:
    """Filter a generated suite down to its higher-quality tasks."""
    import yaml

    if quality not in ("gold", "silver", "bronze"):
        error_console.print(
            "[bold red]Cannot promote suite[/bold red]\n--quality must be gold, silver, or bronze."
        )
        raise typer.Exit(code=2)
    document = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        error_console.print("[bold red]Cannot promote suite[/bold red]\nNot a suite document.")
        raise typer.Exit(code=2)
    promoted = promote_suite_document(cast("dict[str, object]", document), quality)
    kept = promoted.get("tasks", [])
    count = len(cast("list[object]", kept)) if isinstance(kept, list) else 0
    content = yaml.safe_dump(promoted, sort_keys=False, default_flow_style=False, width=100)
    if out is None:
        typer.echo(content, nl=False)
    else:
        destination = out.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        console.print(f"Kept {count} task(s) at >= {quality}: {destination}")


@mine_app.command("seeds")
def mine_seeds(
    changelog: Annotated[
        Path | None,
        typer.Option("--from-changelog", exists=True, dir_okay=False, help="Changelog file."),
    ] = None,
    issues: Annotated[
        Path | None,
        typer.Option("--from-issues", exists=True, dir_okay=False, help="Issues JSON export."),
    ] = None,
    limit: Annotated[
        int,
        typer.Option("--limit", min=1, max=500, help="Maximum seeds to list."),
    ] = 50,
) -> None:
    """List prospective task seeds from a changelog or issue export.

    Seeds have no reference solution and are prompt starting points, not
    auto-verifiable tasks.
    """
    if changelog is None and issues is None:
        error_console.print(
            "[bold red]Cannot list seeds[/bold red]\nPass --from-changelog or --from-issues."
        )
        raise typer.Exit(code=2)
    seeds: list[TaskSeed] = []
    if changelog is not None:
        seeds.extend(seeds_from_changelog(changelog, limit=limit))
    if issues is not None:
        seeds.extend(seeds_from_issues(issues, limit=limit))
    if not seeds:
        console.print("No seeds found.")
        raise typer.Exit(code=1)
    table = Table(title="Task seeds")
    for column in ("Source", "Reference", "Tags", "Title"):
        table.add_column(column)
    for seed in seeds[:limit]:
        table.add_row(
            seed.source,
            seed.reference or "—",
            ", ".join(seed.tags) or "—",
            seed.title,
        )
    console.print(table)
    console.print(f"{min(len(seeds), limit)} seed(s).")


@runtime_app.command("init")
def runtime_init() -> None:
    """Initialize repository-local Runtime storage."""
    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot initialize runtime[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Runtime storage ready: {history.database_path}")


@runtime_app.command("api")
def runtime_api(
    host: Annotated[str, typer.Option(help="Bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8088,
) -> None:
    """Serve the Runtime decision API (OpenAPI at /openapi.json)."""
    import uvicorn

    from codetrials.runtime.api import create_runtime_api

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot start Runtime API[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Runtime API: http://{host}:{port} (OpenAPI: /openapi.json)")
    uvicorn.run(create_runtime_api(repo_root), host=host, port=port, log_level="warning")


@runtime_session_app.command("create")
def runtime_session_create(
    agent: Annotated[str, typer.Option("--agent", help="Agent identity for the session.")],
    intent: Annotated[
        str | None,
        typer.Option("--intent", help="Raw user intent for this bounded session."),
    ] = None,
    intent_file: Annotated[
        Path | None,
        typer.Option(
            "--intent-file",
            exists=True,
            dir_okay=False,
            readable=True,
            help="Read raw intent text from a file.",
        ),
    ] = None,
    agent_version: Annotated[
        str | None,
        typer.Option("--agent-version", help="Optional agent version/fingerprint."),
    ] = None,
    requester: Annotated[
        str | None,
        typer.Option("--requester", help="Optional human or system requester."),
    ] = None,
    org_id: Annotated[str | None, typer.Option("--org-id")] = None,
    project_id: Annotated[str | None, typer.Option("--project-id")] = None,
    repo_id: Annotated[
        str | None,
        typer.Option("--repo-id", help="Repository identifier; defaults to current Git root."),
    ] = None,
    policy_id: Annotated[str | None, typer.Option("--policy-id")] = None,
    sandbox_id: Annotated[str | None, typer.Option("--sandbox-id")] = None,
) -> None:
    """Create a bounded Runtime session."""
    raw_intent, normalized_intent = _resolve_runtime_intent(intent, intent_file)
    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot create runtime session[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = create_runtime_session_record(
        agent_name=agent,
        raw_intent=raw_intent,
        repo_id=repo_id or str(history.repo_root),
        agent_version=agent_version,
        requester=requester,
        org_id=org_id,
        project_id=project_id,
        policy_id=policy_id,
        sandbox_id=sandbox_id,
        normalized_intent=normalized_intent,
    )
    history.insert_runtime_session(record)
    console.print(f"Created runtime session: [bold]{record.id}[/bold]")


@runtime_session_app.command("list")
def runtime_session_list(
    limit: Annotated[int, typer.Option("--limit", min=1, max=500)] = 20,
) -> None:
    """List recent Runtime sessions."""
    try:
        sessions = _history_repository().list_runtime_sessions(limit)
    except GitError as error:
        error_console.print(f"[bold red]Cannot list runtime sessions[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not sessions:
        console.print("No runtime sessions yet.")
        return
    table = Table(title="Runtime sessions")
    table.add_column("Session", overflow="fold")
    for column in ("Agent", "Status", "Actions", "Created"):
        table.add_column(column)
    history = _history_repository()
    for session in sessions:
        actions = history.list_runtime_actions(session.id)
        table.add_row(
            session.id,
            session.agent_name,
            session.status,
            str(len(actions)),
            session.created_at,
        )
    console.print(table)
    console.print("Session IDs: " + ", ".join(session.id for session in sessions))


@runtime_session_app.command("show")
def runtime_session_show(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID.")],
) -> None:
    """Show a Runtime session and its action timeline."""
    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show runtime session[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    session = history.get_runtime_session(session_id)
    if session is None:
        error_console.print(f"[bold red]Unknown runtime session[/bold red]\n{session_id}")
        raise typer.Exit(code=1)
    console.print(f"[bold]{session.id}[/bold] · {session.status}")
    console.print(f"Agent: {session.agent_name}")
    console.print(f"Intent: {session.raw_intent}")
    actions = history.list_runtime_actions(session.id)
    table = Table(title="Runtime action timeline")
    for column in ("#", "Action", "Status", "Risk", "Decision", "Reason"):
        table.add_column(column)
    for entry in actions:
        latest_decision = entry.decisions[-1] if entry.decisions else None
        table.add_row(
            str(entry.action.sequence_number),
            entry.action.action_type,
            entry.action.status,
            f"{entry.action.risk_score:.2f}",
            latest_decision.decision if latest_decision else "—",
            latest_decision.reason_code if latest_decision else "—",
        )
    if actions:
        console.print(table)
    else:
        console.print("No actions recorded yet.")


@runtime_session_app.command("close")
def runtime_session_close(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID.")],
    status: Annotated[
        str,
        typer.Option("--status", help="Final session status to store."),
    ] = "closed",
) -> None:
    """Close a Runtime session."""
    try:
        updated = _history_repository().close_runtime_session(session_id, status=status)
    except GitError as error:
        error_console.print(f"[bold red]Cannot close runtime session[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if updated == 0:
        error_console.print(
            f"[bold red]Cannot close runtime session[/bold red]\n"
            f"Unknown or already closed session: {session_id}"
        )
        raise typer.Exit(code=1)
    console.print(f"Closed runtime session: {session_id}")


def _resolve_runtime_intent(
    intent: str | None, intent_file: Path | None
) -> tuple[str, dict[str, object] | None]:
    if intent is not None and intent_file is not None:
        error_console.print(
            "[bold red]Cannot create runtime session[/bold red]\n"
            "Pass either --intent or --intent-file, not both."
        )
        raise typer.Exit(code=2)
    if intent_file is not None:
        from codetrials.runtime.intent import load_intent_certificate

        try:
            certificate = load_intent_certificate(intent_file)
        except Exception:
            raw = intent_file.read_text(encoding="utf-8")
        else:
            return certificate.raw_request, cast("dict[str, object]", certificate.model_dump())
    else:
        raw = intent
    if raw is None or not raw.strip():
        error_console.print(
            "[bold red]Cannot create runtime session[/bold red]\n"
            "Pass a non-empty --intent or --intent-file."
        )
        raise typer.Exit(code=2)
    return raw.strip(), None


@intent_app.command("create")
def intent_create(
    raw: Annotated[str, typer.Option("--raw", help="Raw human task request.")],
    repo: Annotated[
        Path,
        typer.Option("--repo", exists=True, file_okay=False, help="Repository root."),
    ] = Path("."),
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Write the intent certificate JSON here."),
    ] = None,
) -> None:
    """Create a conservative Runtime intent certificate."""
    from codetrials.runtime.intent import create_intent_certificate

    certificate = create_intent_certificate(raw, repo=repo)
    content = certificate.to_json() + "\n"
    if out is None:
        typer.echo(content, nl=False)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        console.print(f"Intent certificate written: {out}")


@intent_app.command("explain")
def intent_explain(
    intent_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Intent JSON file."),
    ],
) -> None:
    """Explain a Runtime intent certificate."""
    from codetrials.runtime.intent import load_intent_certificate

    try:
        certificate = load_intent_certificate(intent_file)
    except Exception as error:
        error_console.print(f"[bold red]Cannot explain intent[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Intent {certificate.intent_id}")
    table.add_column("Field")
    table.add_column("Value", overflow="fold")
    table.add_row("task_type", certificate.task_type)
    table.add_row("allowed_domains", ", ".join(certificate.allowed_domains) or "—")
    table.add_row("forbidden_domains", ", ".join(certificate.forbidden_domains) or "—")
    table.add_row("allowed_paths", ", ".join(certificate.allowed_paths) or "—")
    table.add_row("forbidden_paths", ", ".join(certificate.forbidden_paths) or "—")
    table.add_row("expires_at", certificate.expires_at)
    console.print(table)


@runtime_budget_app.command("show")
def runtime_budget_show(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID or latest.")],
) -> None:
    """Show current Runtime blast-radius budget usage."""
    _print_budget(session_id, explain=False)


@runtime_budget_app.command("explain")
def runtime_budget_explain(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID or latest.")],
) -> None:
    """Explain current Runtime blast-radius budget usage and exceeded limits."""
    _print_budget(session_id, explain=True)


def _print_budget(session_id: str, *, explain: bool) -> None:
    from codetrials.runtime.budget import budget_from_intent, evaluate_budget
    from codetrials.runtime.intent import intent_from_session_json

    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot inspect runtime budget[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    session = _runtime_session_or_latest(history, session_id)
    if session is None:
        error_console.print(f"[bold red]Unknown runtime session[/bold red]\n{session_id}")
        raise typer.Exit(code=1)
    certificate = intent_from_session_json(session.normalized_intent_json)
    budget = budget_from_intent(certificate.max_scope if certificate is not None else None)
    status = evaluate_budget(history, session.id, budget=budget)
    table = Table(title=f"Budget · {session.id}")
    table.add_column("Metric")
    table.add_column("Used", justify="right")
    table.add_column("Limit", justify="right")
    rows = (
        ("files_changed", status.usage.files_changed, status.budget.max_files_changed),
        (
            "test_files_modified",
            status.usage.test_files_modified,
            status.budget.max_test_files_modified,
        ),
        (
            "dependency_files_modified",
            status.usage.dependency_files_modified,
            status.budget.max_dependency_files_modified,
        ),
        ("ci_files_modified", status.usage.ci_files_modified, status.budget.max_ci_files_modified),
        ("network_requests", status.usage.network_requests, status.budget.max_network_requests),
        ("commands", status.usage.commands, status.budget.max_commands),
    )
    for name, used, limit in rows:
        table.add_row(name, str(used), str(limit))
    console.print(table)
    if explain:
        if status.ok:
            console.print("Budget is within limits.")
        else:
            console.print("Exceeded: " + ", ".join(status.exceeded))


def _runtime_session_or_latest(
    history: RunRepository, session_id: str
) -> Any:
    if session_id == "latest":
        return history.get_latest_runtime_session()
    return history.get_runtime_session(session_id)


@stage_app.command("file-write")
def stage_file_write_command(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID or latest.")],
    file_path: Annotated[str, typer.Argument(help="Repository-relative file path.")],
    content: Annotated[
        str | None,
        typer.Option("--content", help="Text content to stage."),
    ] = None,
    content_file: Annotated[
        Path | None,
        typer.Option("--content-file", exists=True, dir_okay=False, readable=True),
    ] = None,
) -> None:
    """Stage a file write without applying it."""
    from codetrials.runtime.staging import stage_file_write

    text = _stage_content(content, content_file)
    history = _stage_history()
    session = _runtime_session_or_latest(history, session_id)
    if session is None:
        error_console.print(
            f"[bold red]Cannot stage action[/bold red]\nUnknown session: {session_id}"
        )
        raise typer.Exit(code=1)
    try:
        record = stage_file_write(
            history, session_id=session.id, file_path=file_path, content=text
        )
    except ValueError as error:
        error_console.print(f"[bold red]Cannot stage action[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Staged file write: {record.id}")


@stage_app.command("file-delete")
def stage_file_delete_command(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID or latest.")],
    file_path: Annotated[str, typer.Argument(help="Repository-relative file path.")],
) -> None:
    """Stage a file deletion without applying it."""
    from codetrials.runtime.staging import stage_file_delete

    history = _stage_history()
    session = _runtime_session_or_latest(history, session_id)
    if session is None:
        error_console.print(
            f"[bold red]Cannot stage action[/bold red]\nUnknown session: {session_id}"
        )
        raise typer.Exit(code=1)
    try:
        record = stage_file_delete(history, session_id=session.id, file_path=file_path)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot stage action[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Staged file delete: {record.id}")


@stage_app.command("list")
def stage_list(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID or latest.")],
) -> None:
    """List staged actions for a session."""
    history = _stage_history()
    session = _runtime_session_or_latest(history, session_id)
    if session is None:
        error_console.print(f"[bold red]Unknown runtime session[/bold red]\n{session_id}")
        raise typer.Exit(code=1)
    records = history.list_runtime_staged_actions(session.id)
    table = Table(title=f"Staged actions · {session.id}")
    for column in ("ID", "Type", "Path", "Status"):
        table.add_column(column, overflow="fold")
    for record in records:
        table.add_row(record.id, record.action_type, record.file_path, record.status)
    console.print(table)
    if records:
        console.print("Stage IDs: " + ", ".join(record.id for record in records))


@stage_app.command("show")
def stage_show(
    staged_action_id: Annotated[str, typer.Argument(help="Staged action ID.")],
) -> None:
    """Show a staged action and its proposed diff."""
    history = _stage_history()
    record = history.get_runtime_staged_action(staged_action_id)
    if record is None:
        error_console.print(f"[bold red]Unknown staged action[/bold red]\n{staged_action_id}")
        raise typer.Exit(code=1)
    console.print(f"[bold]{record.id}[/bold] · {record.status} · {record.action_type}")
    console.print(f"Path: {record.file_path}")
    console.print(record.diff_text or "(no textual diff)")


@stage_app.command("approve")
def stage_approve(staged_action_id: Annotated[str, typer.Argument()]) -> None:
    """Approve a staged action for commit."""
    _resolve_stage_action(staged_action_id, "approve")


@stage_app.command("reject")
def stage_reject(staged_action_id: Annotated[str, typer.Argument()]) -> None:
    """Reject a staged action."""
    _resolve_stage_action(staged_action_id, "reject")


@stage_app.command("commit")
def stage_commit(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID or latest.")]
) -> None:
    """Apply approved staged actions for a session."""
    from codetrials.runtime.staging import commit_session_staged_actions

    history = _stage_history()
    session = _runtime_session_or_latest(history, session_id)
    if session is None:
        error_console.print(f"[bold red]Unknown runtime session[/bold red]\n{session_id}")
        raise typer.Exit(code=1)
    result = commit_session_staged_actions(history, session.id)
    console.print(f"Committed {result.committed} staged action(s).")


@stage_app.command("rollback")
def stage_rollback(
    session_id: Annotated[str, typer.Argument(help="Runtime session ID or latest.")]
) -> None:
    """Rollback committed staged actions for a session."""
    from codetrials.runtime.staging import rollback_session_staged_actions

    history = _stage_history()
    session = _runtime_session_or_latest(history, session_id)
    if session is None:
        error_console.print(f"[bold red]Unknown runtime session[/bold red]\n{session_id}")
        raise typer.Exit(code=1)
    result = rollback_session_staged_actions(history, session.id)
    console.print(f"Rolled back {result.rolled_back} staged action(s).")


def _stage_content(content: str | None, content_file: Path | None) -> str:
    if content is not None and content_file is not None:
        error_console.print("[bold red]Cannot stage action[/bold red]\nPass one content source.")
        raise typer.Exit(code=2)
    if content_file is not None:
        return content_file.read_text(encoding="utf-8")
    if content is not None:
        return content
    error_console.print(
        "[bold red]Cannot stage action[/bold red]\nPass --content or --content-file."
    )
    raise typer.Exit(code=2)


def _stage_history() -> RunRepository:
    try:
        return _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot inspect staged actions[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


def _resolve_stage_action(staged_action_id: str, action: str) -> None:
    from codetrials.runtime.staging import approve_staged_action, reject_staged_action

    history = _stage_history()
    try:
        record = (
            approve_staged_action(history, staged_action_id)
            if action == "approve"
            else reject_staged_action(history, staged_action_id)
        )
    except ValueError as error:
        error_console.print(f"[bold red]Cannot {action} staged action[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"{action.title()}d staged action: {record.id}")


@runtime_policy_app.command("validate")
def runtime_policy_validate(
    policy_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Runtime policy YAML."),
    ],
) -> None:
    """Validate a Runtime pre-action policy."""
    from codetrials.runtime.policy import load_runtime_policy

    try:
        policy = load_runtime_policy(policy_file)
    except Exception as error:
        error_console.print(f"[bold red]Invalid runtime policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Runtime policy is valid: {len(policy.rules)} rule(s).")


@runtime_approvals_app.command("list")
def runtime_approvals_list(
    pending: Annotated[
        bool, typer.Option("--pending", help="Show only pending Runtime approvals."),
    ] = False,
) -> None:
    """List Runtime approval requests."""
    from codetrials.approvals import ApprovalStore

    try:
        store = ApprovalStore(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list Runtime approvals[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    approvals = tuple(
        item
        for item in store.list_approvals(status="pending" if pending else None)
        if item.source == "runtime"
    )
    if not approvals:
        console.print("No Runtime approvals.")
        return
    table = Table(title="Runtime approvals")
    for column in ("ID", "Status", "Session", "Action", "Rule", "Recommended"):
        table.add_column(column, overflow="fold")
    for item in approvals:
        table.add_row(
            item.id,
            item.status,
            item.runtime_session_id or "—",
            item.action_summary or item.runtime_action_id or "—",
            item.policy_rule or "—",
            item.recommended_decision or "—",
        )
    console.print(table)
    console.print("Approval IDs: " + ", ".join(item.id for item in approvals))


@runtime_approvals_app.command("show")
def runtime_approvals_show(
    approval_id: Annotated[str, typer.Argument(help="Runtime approval ID.")],
) -> None:
    """Show one Runtime approval request."""
    from codetrials.approvals import ApprovalStore

    try:
        item = ApprovalStore(_repo_root()).get(approval_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show Runtime approval[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if item is None or item.source != "runtime":
        error_console.print(f"[bold red]No Runtime approval[/bold red]\n{approval_id} not found.")
        raise typer.Exit(code=1)
    console.print(f"[bold]{item.id}[/bold] · {item.status}")
    console.print(f"Session: {item.runtime_session_id or '—'}")
    console.print(f"Action: {item.action_summary or item.runtime_action_id or '—'}")
    console.print(f"Risk score: {item.risk_score if item.risk_score is not None else '—'}")
    console.print(f"Policy rule: {item.policy_rule or '—'}")
    console.print(f"Recommended: {item.recommended_decision or '—'}")
    console.print(f"Risk findings: {item.risk_findings or '—'}")
    if item.reason:
        console.print(f"Resolution reason: {item.reason}")


@runtime_approvals_app.command("approve")
def runtime_approvals_approve(
    approval_id: Annotated[str, typer.Argument(help="Runtime approval ID.")],
    reason: Annotated[str, typer.Option("--reason", help="Why you approved.")],
) -> None:
    """Approve a pending Runtime request."""
    _resolve_runtime_approval(approval_id, "approved", reason)


@runtime_approvals_app.command("reject")
def runtime_approvals_reject(
    approval_id: Annotated[str, typer.Argument(help="Runtime approval ID.")],
    reason: Annotated[str, typer.Option("--reason", help="Why you rejected.")],
) -> None:
    """Reject a pending Runtime request."""
    _resolve_runtime_approval(approval_id, "rejected", reason)


def _resolve_runtime_approval(approval_id: str, status: str, reason: str) -> None:
    from codetrials.approvals import ApprovalStatus, ApprovalStore

    try:
        store = ApprovalStore(_repo_root())
        item = store.get(approval_id)
        if item is None or item.source != "runtime":
            raise ValueError(f"unknown Runtime approval: {approval_id}")
        resolved = store.resolve(
            approval_id, status=cast("ApprovalStatus", status), reason=reason
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot resolve Runtime approval[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _record_audit(
        "runtime_approval_approved" if status == "approved" else "runtime_approval_rejected",
        approval_id=resolved.id,
        runtime_session_id=resolved.runtime_session_id or "",
        runtime_action_id=resolved.runtime_action_id or "",
    )
    console.print(f"Runtime approval {resolved.id} is now [bold]{resolved.status}[/bold].")


@runtime_gateway_app.command("validate")
def runtime_gateway_validate(
    tools_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="tools.yaml."),
    ],
) -> None:
    """Validate a Runtime tool gateway config."""
    from codetrials.runtime.tool_gateway import load_tool_gateway_config

    try:
        config = load_tool_gateway_config(tools_file)
    except Exception as error:
        error_console.print(f"[bold red]Invalid tools.yaml[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Tool gateway config is valid: {len(config.tools)} tool(s).")


@runtime_gateway_app.command("http")
def runtime_gateway_http(
    tools_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="tools.yaml."),
    ],
    tool_name: Annotated[str, typer.Argument(help="Configured tool name.")],
    payload: Annotated[
        str,
        typer.Option("--payload", help="JSON object payload for the tool call."),
    ] = "{}",
    session: Annotated[
        str | None,
        typer.Option("--session", help="Optional gateway session ID for replay."),
    ] = None,
) -> None:
    """Proxy one configured HTTP tool call."""
    from codetrials.runtime.tool_gateway import load_tool_gateway_config, proxy_http_tool

    try:
        config = load_tool_gateway_config(tools_file)
        record = proxy_http_tool(
            _repo_root(),
            config,
            tool_name=tool_name,
            payload=_json_mapping(payload),
            session_id=session,
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot proxy tool call[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_gateway_record(record)
    if record.status == "blocked":
        raise typer.Exit(code=1)
    if record.status == "error":
        raise typer.Exit(code=2)


@runtime_gateway_app.command("jsonrpc")
def runtime_gateway_jsonrpc(
    tools_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="tools.yaml."),
    ],
    request_json: Annotated[str, typer.Argument(help="JSON-RPC request object.")],
    session: Annotated[
        str | None,
        typer.Option("--session", help="Optional gateway session ID for replay."),
    ] = None,
) -> None:
    """Proxy one MCP-style JSON-RPC tool call."""
    from codetrials.runtime.tool_gateway import load_tool_gateway_config, proxy_jsonrpc_tool

    try:
        config = load_tool_gateway_config(tools_file)
        record = proxy_jsonrpc_tool(
            _repo_root(),
            config,
            request=_json_mapping(request_json),
            session_id=session,
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot proxy JSON-RPC tool call[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    _print_gateway_record(record)
    if record.status == "blocked":
        raise typer.Exit(code=1)
    if record.status == "error":
        raise typer.Exit(code=2)


@runtime_gateway_app.command("replay")
def runtime_gateway_replay(
    session_id: Annotated[str, typer.Argument(help="Gateway session ID.")],
) -> None:
    """Replay recorded Runtime gateway decisions."""
    from codetrials.runtime.tool_gateway import replay_gateway_session

    try:
        records = replay_gateway_session(_repo_root(), session_id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot replay gateway session[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Tool gateway replay · {session_id}")
    for column in ("#", "Protocol", "Tool", "Decision", "Status", "HTTP"):
        table.add_column(column, overflow="fold")
    for record in records:
        table.add_row(
            str(record.sequence),
            record.protocol,
            record.tool_name or "—",
            record.decision,
            record.status,
            str(record.status_code) if record.status_code is not None else "—",
        )
    console.print(table)


def _json_mapping(raw: str) -> dict[str, object]:
    import json

    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON: {error}") from error
    if not isinstance(value, dict):
        raise ValueError("JSON payload must be an object")
    return cast("dict[str, object]", value)


def _print_gateway_record(record: Any) -> None:
    console.print(
        f"{record.status}: {record.protocol} {record.tool_name or '—'} "
        f"decision={record.decision} session={record.session_id}"
    )
    if record.status_code is not None:
        console.print(f"HTTP status: {record.status_code}")
    if record.response_text:
        console.print(record.response_text)
    if record.error:
        console.print(f"Error: {record.error}")


@runtime_proxy_app.command("start")
def runtime_proxy_start(
    mode: Annotated[
        str,
        typer.Option("--mode", help="Proxy mode: observe, warn, or enforce."),
    ] = "observe",
    session_id: Annotated[
        str | None,
        typer.Option("--session", help="Optional runtime session to associate with the proxy."),
    ] = None,
    policy: Annotated[
        Path | None,
        typer.Option(
            "--policy",
            exists=True,
            dir_okay=False,
            readable=True,
            help="Optional runtime policy YAML.",
        ),
    ] = None,
) -> None:
    """Start the local Runtime proxy state."""
    if mode not in ("observe", "warn", "enforce"):
        error_console.print(
            "[bold red]Cannot start runtime proxy[/bold red]\n"
            "--mode must be observe, warn, or enforce."
        )
        raise typer.Exit(code=2)
    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot start runtime proxy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is not None and history.get_runtime_session(session_id) is None:
        error_console.print(
            f"[bold red]Cannot start runtime proxy[/bold red]\n"
            f"Unknown runtime session: {session_id}"
        )
        raise typer.Exit(code=1)
    if policy is not None:
        from codetrials.runtime.policy import load_runtime_policy

        try:
            load_runtime_policy(policy)
        except Exception as error:
            error_console.print(f"[bold red]Cannot start runtime proxy[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
    from codetrials.runtime.proxy import start_proxy

    state = start_proxy(history.repo_root, mode=mode, session_id=session_id, policy_path=policy)
    console.print(f"Runtime proxy started in [bold]{state.mode}[/bold] mode.")


@runtime_proxy_app.command("status")
def runtime_proxy_status() -> None:
    """Show local Runtime proxy status."""
    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read runtime proxy status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    from codetrials.runtime.proxy import read_proxy_state

    state = read_proxy_state(history.repo_root)
    if state is None:
        console.print("Runtime proxy has not been started.")
        return
    console.print(f"Runtime proxy: {state.status} · mode={state.mode}")
    if state.session_id:
        console.print(f"Session: {state.session_id}")
    if state.policy_path:
        console.print(f"Policy: {state.policy_path}")


@runtime_proxy_app.command("stop")
def runtime_proxy_stop() -> None:
    """Stop the local Runtime proxy state."""
    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot stop runtime proxy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    from codetrials.runtime.proxy import stop_proxy

    state = stop_proxy(history.repo_root)
    console.print(f"Runtime proxy stopped. Last mode was {state.mode}.")


@app.command("dashboard")
def dashboard(
    host: Annotated[str, typer.Option(help="Bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8765,
) -> None:
    """Start the local history dashboard."""
    import uvicorn

    from codetrials.dashboard import create_dashboard

    try:
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot start dashboard[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Dashboard: http://{host}:{port}")
    uvicorn.run(create_dashboard(history.repo_root), host=host, port=port)


@app.command("serve")
def serve(
    report_dir: Annotated[
        Path,
        typer.Option("--report-dir", help="Directory of reports to serve."),
    ] = Path(".codetrials/runs"),
    host: Annotated[str, typer.Option(help="Bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8766,
) -> None:
    """Serve existing reports as a browsable local site (no database needed)."""
    import functools
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    directory = report_dir.resolve()
    if not directory.is_dir():
        error_console.print(
            f"[bold red]Cannot serve reports[/bold red]\n"
            f"report directory does not exist: {directory}"
        )
        raise typer.Exit(code=2)
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(directory))
    console.print(f"Serving {directory} at http://{host}:{port}")
    console.print("Open a suite-run folder and click into report.html. Ctrl-C to stop.")
    server = ThreadingHTTPServer((host, port), handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        console.print("Stopped.")
    finally:
        server.server_close()


@app.command("clean")
def clean(
    worktrees: Annotated[
        bool,
        typer.Option("--worktrees", help="Remove CodeTrials-managed evaluation worktrees."),
    ] = False,
) -> None:
    """Safely clean selected ephemeral CodeTrials state."""
    if not worktrees:
        error_console.print("Pass --worktrees; run artifacts are never deleted by default.")
        raise typer.Exit(code=2)
    from codetrials.git import WorktreeManager

    try:
        history = _history_repository()
        removed = WorktreeManager(history.repo_root).cleanup_all()
    except GitError as error:
        error_console.print(f"[bold red]Cannot clean worktrees[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Removed {removed} managed worktree(s). Run artifacts were preserved.")


@shadow_app.command("run")
def shadow_run(
    issue: Annotated[str, typer.Option("--issue", help="Issue/PR identifier.")],
    agents: Annotated[
        str, typer.Option("--agents", help="Comma-separated candidate agents.")
    ],
) -> None:
    """Run candidate agents in isolated, non-production shadow mode."""
    from codetrials.runtime.shadow import ShadowStore

    candidates = tuple(a.strip() for a in agents.split(",") if a.strip())
    if not candidates:
        error_console.print("[bold red]Provide at least one --agents value[/bold red]")
        raise typer.Exit(code=2)
    try:
        run = ShadowStore(_repo_root()).create_run(issue, candidates)
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot run shadow[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Shadow run {run.id} (non-production) for issue {run.issue_id}: "
        f"{len(run.outcomes)} agent(s)."
    )
    for outcome in run.outcomes:
        console.print(f"  {outcome.agent}: score {outcome.score:.2f}")


def _shadow_run_or_latest(identifier: str):  # type: ignore[no-untyped-def]
    from codetrials.runtime.shadow import ShadowStore

    store = ShadowStore(_repo_root())
    run = store.latest_run() if identifier == "latest" else store.get_run(identifier)
    if run is None:
        error_console.print(f"[bold red]No shadow run[/bold red]\n{identifier}")
        raise typer.Exit(code=1)
    return run


@shadow_app.command("compare")
def shadow_compare(
    identifier: Annotated[str, typer.Argument(help="Shadow run ID or latest.")] = "latest",
    baseline: Annotated[str | None, typer.Option("--baseline", help="Baseline agent.")] = None,
) -> None:
    """Compare candidate agent outputs for a shadow run."""
    from codetrials.runtime.shadow import compare_shadow

    run = _shadow_run_or_latest(identifier)
    comparison = compare_shadow(run, baseline_agent=baseline)
    table = Table(title=f"Shadow comparison — issue {comparison.issue_id}")
    for column in ("Rank", "Agent", "Score", "Files", "Lines", "Hidden"):
        table.add_column(column)
    for index, outcome in enumerate(comparison.ranked, start=1):
        table.add_row(
            str(index), outcome.agent, f"{outcome.score:.2f}", str(outcome.files_changed),
            str(outcome.lines_changed), "pass" if outcome.hidden_pass else "fail",
        )
    console.print(table)
    console.print(
        f"Best: [bold]{comparison.best_agent}[/bold] (baseline {comparison.baseline_agent})"
    )
    if comparison.better_than_baseline:
        console.print("Better than baseline: " + ", ".join(comparison.better_than_baseline))


@shadow_app.command("report")
def shadow_report(
    identifier: Annotated[str, typer.Argument(help="Shadow run ID or latest.")] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
    signals: Annotated[bool, typer.Option("--signals", help="Emit trust signals JSON.")] = False,
) -> None:
    """Render a shadow evaluation report (or trust signals JSON)."""
    from codetrials.runtime.shadow import (
        compare_shadow,
        shadow_report_markdown,
        shadow_signals_json,
    )

    run = _shadow_run_or_latest(identifier)
    text = shadow_signals_json(run) if signals else shadow_report_markdown(compare_shadow(run))
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote shadow {'signals' if signals else 'report'} to {out}.")
    else:
        console.print(text)


@probes_app.command("generate")
def probes_generate(
    task: Annotated[str, typer.Option("--task", help="Task ID to generate probes for.")],
    repo: Annotated[Path | None, typer.Option("--repo", help="Repo root (unused stub).")] = None,
) -> None:
    """Generate candidate probes (labeled untrusted until promoted)."""
    from codetrials.runtime.probes import ProbeStore

    try:
        probes = ProbeStore(_repo_root()).generate(task)
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate probes[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Generated {len(probes)} candidate probe(s) for {task} (untrusted).")
    for probe in probes:
        console.print(f"  {probe.probe_type}: confidence {probe.confidence:.2f}")


@probes_app.command("validate")
def probes_validate(
    task: Annotated[str, typer.Option("--task", help="Task ID to validate probes for.")],
) -> None:
    """Validate candidate probes; weak/flaky probes are rejected, strong promoted."""
    from codetrials.runtime.probes import ProbeStore

    try:
        summary = ProbeStore(_repo_root()).validate(task)
    except GitError as error:
        error_console.print(f"[bold red]Cannot validate probes[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Validated {summary['validated']}, promoted {summary['promoted']}, "
        f"rejected {summary['rejected']}."
    )


@probes_app.command("run")
def probes_run(
    task: Annotated[str, typer.Argument(help="Task ID or latest.")] = "latest",
) -> None:
    """Show promoted (trusted) probes that would run for a task."""
    from codetrials.runtime.probes import ProbeStore

    try:
        store = ProbeStore(_repo_root())
        all_probes = store.list()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read probes[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if task == "latest":
        task = all_probes[0].task_id if all_probes else ""
    promoted = store.promoted(task) if task else []
    if not promoted:
        console.print("No promoted probes. Generate and validate first.")
        return
    table = Table(title=f"Promoted probes — {task}")
    for column in ("Type", "Confidence", "Description"):
        table.add_column(column)
    for probe in promoted:
        table.add_row(probe.probe_type, f"{probe.confidence:.2f}", probe.description)
    console.print(table)


@graph_app.command("build")
def graph_build(
    out: Annotated[Path | None, typer.Option("--out", help="Graph JSON path.")] = None,
) -> None:
    """Build the repo risk knowledge graph."""
    from codetrials.graph import build_graph, save_graph

    try:
        repo_root = _repo_root()
        graph = build_graph(repo_root)
        target = out or (repo_root / ".codetrials" / "graph.json")
        save_graph(graph, target)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    files = len(graph.nodes_of("file"))
    tests = len(graph.nodes_of("test"))
    deps = len(graph.nodes_of("dependency"))
    findings = len(graph.nodes_of("finding"))
    console.print(
        f"Built graph: {files} file(s), {tests} test(s), {deps} dependency(ies), "
        f"{findings} finding(s). Wrote {target}."
    )


def _load_or_build_graph():  # type: ignore[no-untyped-def]
    from codetrials.graph import build_graph, load_graph

    repo_root = _repo_root()
    graph_path = repo_root / ".codetrials" / "graph.json"
    if graph_path.is_file():
        return load_graph(graph_path)
    return build_graph(repo_root)


@graph_app.command("query")
def graph_query(
    query: Annotated[str, typer.Argument(help='e.g. "show auth files without hidden tests"')],
) -> None:
    """Query the repo risk graph."""
    from codetrials.graph import query_graph

    try:
        graph = _load_or_build_graph()
    except GitError as error:
        error_console.print(f"[bold red]Cannot query graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    results = query_graph(graph, query)
    if not results:
        console.print("No matching nodes.")
        return
    console.print(f"{len(results)} match(es):")
    for node in results[:50]:
        label = node.attributes.get("path") or node.attributes.get("name") or node.id
        console.print(f"  [{node.kind}] {label}")


@graph_app.command("risk")
def graph_risk_cmd(
    identifier: Annotated[str, typer.Argument(help="latest (placeholder).")] = "latest",
) -> None:
    """Show the highest-risk files from the graph."""
    from codetrials.graph import graph_risk

    try:
        graph = _load_or_build_graph()
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute graph risk[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    rows = graph_risk(graph)
    if not rows:
        console.print("No files in graph.")
        return
    table = Table(title="Repo risk graph")
    for column in ("File", "Criticality", "Tests", "Findings", "Category"):
        table.add_column(column)
    for row in rows:
        table.add_row(
            row.path, f"{row.criticality:.2f}", "yes" if row.has_tests else "no",
            str(row.findings), row.category,
        )
    console.print(table)


@risk_app.command("score")
def risk_score(
    identifier: Annotated[str, typer.Argument(help="latest or a run ID.")] = "latest",
) -> None:
    """Compute the enterprise change-risk score."""
    from codetrials.runtime.risk import score_latest, score_run

    try:
        history = _history_repository()
        score = score_latest(history) if identifier == "latest" else score_run(history, identifier)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot score risk[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    colour = {"allow": "green", "review": "yellow", "block": "red"}[score.band]
    console.print(
        f"Risk: [{colour}]{score.score:.1f}/100 ({score.band})[/{colour}] "
        f"· run {score.run_id} · agent {score.agent_name}"
    )
    for driver in score.drivers[:5]:
        console.print(f"  {driver.dimension}: {driver.value:.2f} (w {driver.weight:.1f})")


@risk_app.command("explain")
def risk_explain(
    run_id: Annotated[str, typer.Argument(help="Agent run ID.")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Explain the change-risk score's top drivers for a run."""
    from codetrials.runtime.risk import explain_markdown, score_run

    try:
        score = score_run(_history_repository(), run_id)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain risk[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = explain_markdown(score)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote risk explanation to {out}.")
    else:
        console.print(text)


@simulation_app.command("create")
def simulation_create(
    from_history: Annotated[
        str, typer.Option("--from-history", help="Window, e.g. 90d (advisory).")
    ] = "90d",
) -> None:
    """Snapshot how many historical runtime actions are available to simulate."""
    from codetrials.runtime.simulation import collect_actions

    try:
        pairs = collect_actions(_history_repository())
    except GitError as error:
        error_console.print(f"[bold red]Cannot create simulation[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Simulation window {from_history}: {len(pairs)} historical runtime action(s) available."
    )


@simulation_app.command("run")
def simulation_run(
    policy: Annotated[
        Path, typer.Option("--policy", exists=True, dir_okay=False, help="Candidate policy YAML.")
    ],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Replay historical actions through a candidate runtime policy."""
    from codetrials.runtime.policy import load_runtime_policy
    from codetrials.runtime.simulation import run_simulation, simulation_report_markdown

    try:
        config = load_runtime_policy(policy)
        result = run_simulation(_history_repository(), config)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot run simulation[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = simulation_report_markdown(result)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote simulation report to {out}.")
    else:
        console.print(text)


@simulation_app.command("compare")
def simulation_compare(
    baseline: Annotated[
        Path, typer.Option("--baseline", exists=True, dir_okay=False, help="Baseline policy.")
    ],
    candidate: Annotated[
        Path, typer.Option("--candidate", exists=True, dir_okay=False, help="Candidate policy.")
    ],
) -> None:
    """Compare two runtime policies over historical actions."""
    from codetrials.runtime.policy import load_runtime_policy
    from codetrials.runtime.simulation import compare_simulation

    try:
        comparison = compare_simulation(
            _history_repository(),
            load_runtime_policy(baseline),
            load_runtime_policy(candidate),
        )
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot compare policies[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    base, cand = comparison.baseline, comparison.candidate
    table = Table(title="Policy simulation comparison")
    for column in ("Outcome", "Baseline", "Candidate"):
        table.add_column(column)
    table.add_row("allow", str(base.allow), str(cand.allow))
    table.add_row("require_approval", str(base.require_approval), str(cand.require_approval))
    table.add_row("block", str(base.block), str(cand.block))
    table.add_row("false-positive candidates", str(base.false_positive_candidates),
                  str(cand.false_positive_candidates))
    console.print(table)
    console.print(
        f"Candidate newly blocks {comparison.newly_blocked} and newly allows "
        f"{comparison.newly_allowed} action(s)."
    )


# --- Enterprise Control Plane: discovery & inventory ---------------------


@control_plane_app.command("discover")
def control_plane_discover(
    github_org: Annotated[str | None, typer.Option("--github-org")] = None,
    github_repo: Annotated[str | None, typer.Option("--github-repo")] = None,
    local_repo: Annotated[Path | None, typer.Option("--local-repo")] = None,
    slack_export: Annotated[
        Path | None, typer.Option("--slack-export", exists=True, dir_okay=False)
    ] = None,
    jira_project: Annotated[str | None, typer.Option("--jira-project")] = None,
    linear_team: Annotated[str | None, typer.Option("--linear-team")] = None,
    since: Annotated[str, typer.Option("--since")] = "30d",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Discover AI-agent activity across engineering systems."""
    import os

    from codetrials.control_plane import (
        AgentActivity,
        dedup,
        discover_github_repo,
        discover_local_git,
        discover_slack_export,
        write_discovery,
    )
    from codetrials.mining import GitHubError

    found: list[AgentActivity] = []
    try:
        if local_repo is not None:
            found += discover_local_git(local_repo, since=since)
        if slack_export is not None:
            found += discover_slack_export(slack_export)
        token = os.environ.get("GITHUB_TOKEN")
        if github_repo is not None:
            found += discover_github_repo(github_repo, token=token)
        if github_org is not None:
            error_console.print(
                "[yellow]--github-org enumerates repos via the API; pass --github-repo "
                "for offline-friendly discovery.[/yellow]"
            )
    except GitHubError as error:
        error_console.print(f"[bold red]Discovery failed[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if jira_project or linear_team:
        console.print("[dim]Jira/Linear discovery requires a configured token (stub).[/dim]")
    deduped = dedup(found)
    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = Path.cwd()
    target = out or (repo_root / ".codetrials" / "discovery" / "org-agent-activity.json")
    write_discovery(deduped, target)
    agents = sorted({a.agent_name for a in deduped if a.agent_name})
    console.print(
        f"Discovered {len(deduped)} agent activity(ies) across {len(agents)} agent(s). "
        f"Wrote {target}."
    )


@control_plane_app.command("classify")
def control_plane_classify(
    discovery_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Classify discovered activities by agent and activity type."""
    from codetrials.control_plane import load_discovery

    activities = load_discovery(discovery_file)
    if not activities:
        console.print("No activities to classify.")
        return
    table = Table(title="Agent activity classification")
    for column in ("Source", "Type", "Agent", "Confidence", "Evidence"):
        table.add_column(column)
    for activity in activities[:200]:
        table.add_row(
            activity.source, activity.activity_type, activity.agent_name or "unknown_agent",
            f"{activity.confidence:.2f}",
            "; ".join(activity.evidence[:2]) or "-",
        )
    console.print(table)


def _latest_discovery() -> Path | None:
    base = _repo_root() / ".codetrials" / "discovery"
    if not base.is_dir():
        return None
    candidates = sorted(base.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0] if candidates else None


@agents_inventory_app.command("build")
def agents_inventory_build() -> None:
    """Build the agent inventory from the latest discovery output."""
    from codetrials.control_plane import build_inventory, load_discovery, save_inventory

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build inventory[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    discovery = _latest_discovery()
    activities = load_discovery(discovery) if discovery else []
    entries = build_inventory(activities)
    path = save_inventory(repo_root, entries)
    console.print(f"Built inventory of {len(entries)} agent(s). Wrote {path}.")


@agents_inventory_app.command("list")
def agents_inventory_list() -> None:
    """List agents in the inventory."""
    from codetrials.control_plane import load_inventory

    entries = load_inventory(_repo_root())
    if not entries:
        console.print("No inventory. Run `codetrials agents inventory build`.")
        return
    table = Table(title="Agent inventory")
    for column in ("Agent", "Vendor", "Sources", "Activities", "Confidence"):
        table.add_column(column)
    for entry in entries:
        table.add_row(
            entry.agent_name, entry.vendor or "-", ", ".join(entry.source_systems) or "-",
            str(entry.activity_count), f"{entry.confidence:.2f}",
        )
    console.print(table)


@agents_inventory_app.command("show")
def agents_inventory_show(
    agent_id: Annotated[str, typer.Argument(help="Agent id or name.")],
) -> None:
    """Show one agent's inventory entry."""
    from codetrials.control_plane import load_inventory

    entries = load_inventory(_repo_root())
    entry = next(
        (e for e in entries if agent_id in (e.agent_id, e.agent_name)), None
    )
    if entry is None:
        error_console.print(f"[bold red]No agent {agent_id}[/bold red]")
        raise typer.Exit(code=1)
    console.print(f"[bold]{entry.agent_name}[/bold] ({entry.vendor or 'unknown vendor'})")
    console.print(f"Sources: {', '.join(entry.source_systems) or '-'}")
    console.print(f"Repos: {', '.join(entry.repos_seen) or '-'}")
    console.print(
        f"Activities: {entry.activity_count} (PRs {entry.pr_count}, commits {entry.commit_count})"
    )
    console.print(f"Seen: {entry.first_seen or '?'} -> {entry.last_seen or '?'}")


@agents_inventory_app.command("report")
def agents_inventory_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the agent inventory report."""
    from codetrials.control_plane import inventory_report_markdown, load_inventory

    text = inventory_report_markdown(load_inventory(_repo_root()))
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote inventory report to {out}.")
    else:
        console.print(text)


# --- Control Plane: PR classification & risk map -------------------------


@pr_app.command("classify")
def pr_classify(
    url: Annotated[str | None, typer.Argument(help="PR URL.")] = None,
    repo: Annotated[str | None, typer.Option("--repo", help="owner/repo for bulk.")] = None,
    since: Annotated[str, typer.Option("--since")] = "30d",
    author: Annotated[str | None, typer.Option("--author", help="Override author.")] = None,
    branch: Annotated[str | None, typer.Option("--branch")] = None,
    title: Annotated[str | None, typer.Option("--title")] = None,
    body: Annotated[str | None, typer.Option("--body")] = None,
    attestation: Annotated[
        Path | None,
        typer.Option("--attestation", exists=True, dir_okay=False, help="Signed attestation."),
    ] = None,
) -> None:
    """Classify a PR (or recent repo PRs) as human/agent/hybrid/unknown."""
    import json as _json
    import os

    from codetrials.control_plane import (
        classification_payload,
        classify_pr,
        load_attestation,
        verify_attestation,
    )
    from codetrials.mining import GitHubError

    if repo is not None:
        from codetrials.control_plane.discovery import discover_github_repo

        try:
            activities = discover_github_repo(repo, token=os.environ.get("GITHUB_TOKEN"))
        except GitHubError as error:
            error_console.print(f"[bold red]Cannot classify[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
        table = Table(title=f"Agent PRs in {repo} (last {since})")
        for column in ("PR", "Agent", "Confidence"):
            table.add_column(column)
        for activity in activities:
            table.add_row(activity.source_ref, activity.agent_name or "?",
                          f"{activity.confidence:.2f}")
        console.print(table)
        if not activities:
            console.print("No agent-authored PRs detected.")
        return

    if url is None:
        error_console.print("[bold red]Provide a PR URL or --repo[/bold red]")
        raise typer.Exit(code=2)
    has_attestation = False
    if attestation is not None:
        has_attestation = verify_attestation(load_attestation(attestation))
        if not has_attestation:
            error_console.print("[yellow]Attestation is invalid; ignoring it.[/yellow]")
    result = classify_pr(
        author=author, branch=branch or _branch_from_url(url), title=title, body=body,
        has_valid_attestation=has_attestation,
    )
    console.print(_json.dumps(classification_payload(url, result), indent=2))


def _branch_from_url(url: str) -> str | None:
    return None


@control_plane_app.command("risk-map")
def control_plane_risk_map(
    since: Annotated[str, typer.Option("--since")] = "30d",
    fmt: Annotated[str, typer.Option("--format", help="markdown|json|csv")] = "markdown",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an org-wide agent risk map."""
    from codetrials.control_plane import (
        build_risk_map,
        load_inventory,
        risk_map_csv,
        risk_map_json,
        risk_map_markdown,
    )

    try:
        repo_root = _repo_root()
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build risk map[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    risk_map = build_risk_map(history, load_inventory(repo_root), window=since)
    if fmt == "json":
        text = risk_map_json(risk_map)
    elif fmt == "csv":
        text = risk_map_csv(risk_map)
    elif fmt == "markdown":
        text = risk_map_markdown(risk_map)
    else:
        error_console.print(f"[bold red]Unknown format {fmt!r}[/bold red]")
        raise typer.Exit(code=2)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote risk map ({fmt}) to {out}.")
    else:
        console.print(text)


# --- Control Plane: enforcement, owners, agent PR gate -------------------


def _require_provider(provider: str) -> None:
    if provider != "github":
        error_console.print(f"[bold red]Only 'github' is supported, got {provider!r}[/bold red]")
        raise typer.Exit(code=2)


@enforcement_app.command("install")
def enforcement_install(
    provider: Annotated[str, typer.Argument(help="github")],
    repo: Annotated[str, typer.Option("--repo", help="owner/repo.")],
    policy: Annotated[
        Path, typer.Option("--policy", help="Policy file to apply.")
    ] = Path("codetrials.policy.yaml"),
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Show changes only.")] = False,
    confirm: Annotated[bool, typer.Option("--confirm", help="Apply changes.")] = False,
) -> None:
    """Install CodeTrials as a required check in GitHub (dry-run by default)."""
    from codetrials.control_plane import (
        apply_github_enforcement,
        enforcement_report_markdown,
        plan_github_enforcement,
    )

    _require_provider(provider)
    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot install enforcement[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    plan = plan_github_enforcement(repo_root, repo, policy)
    apply = confirm and not dry_run
    console.print(enforcement_report_markdown(plan, dry_run=not apply))
    if apply:
        for line in apply_github_enforcement(repo_root, plan):
            console.print(f"[green]applied[/green]: {line}")
        _record_audit("github_app_installed", repo=repo)
    else:
        console.print("[dim]Pass --confirm (without --dry-run) to apply.[/dim]")


@enforcement_app.command("doctor")
def enforcement_doctor(
    provider: Annotated[str, typer.Argument(help="github")],
    repo: Annotated[str, typer.Option("--repo", help="owner/repo.")],
) -> None:
    """Check GitHub enforcement readiness."""
    from codetrials.control_plane import doctor_github_enforcement

    _require_provider(provider)
    try:
        checks = doctor_github_enforcement(_repo_root(), repo)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run doctor[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Enforcement doctor — {repo}")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    if any(c.status == "fail" for c in checks):
        raise typer.Exit(code=1)


@enforcement_app.command("uninstall")
def enforcement_uninstall(
    provider: Annotated[str, typer.Argument(help="github")],
    repo: Annotated[str, typer.Option("--repo")],
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    """Remove the CodeTrials enforcement workflow (requires --confirm)."""
    _require_provider(provider)
    workflow = _repo_root() / ".github" / "workflows" / "codetrials.yml"
    if not confirm:
        console.print(f"[yellow]Would remove {workflow} (pass --confirm).[/yellow]")
        return
    workflow.unlink(missing_ok=True)
    _record_audit("github_app_removed", repo=repo)
    console.print(f"Removed {workflow}.")


@owners_app.command("parse")
def owners_parse() -> None:
    """Parse CODEOWNERS and list the rules."""
    from codetrials.control_plane import parse_codeowners

    rules = parse_codeowners(_repo_root())
    if not rules.rules:
        console.print("No CODEOWNERS found.")
        return
    table = Table(title=f"CODEOWNERS ({rules.source})")
    for column in ("Pattern", "Owners"):
        table.add_column(column)
    for rule in rules.rules:
        table.add_row(rule.pattern, ", ".join(rule.owners))
    console.print(table)


@owners_app.command("explain")
def owners_explain(
    path: Annotated[str, typer.Argument(help="File path.")],
) -> None:
    """Show who owns a path."""
    from codetrials.control_plane import parse_codeowners, route_owner

    routing = route_owner(parse_codeowners(_repo_root()), path)
    if routing.owners:
        owners = ", ".join(routing.owners)
        console.print(f"{path} -> {owners} (confidence {routing.confidence:.2f})")
    else:
        console.print(f"{path} -> no owner matched")


@approvals_app.command("route")
def approvals_route(
    identifier: Annotated[str, typer.Argument(help="latest runtime session or 'latest'.")]
    = "latest",
) -> None:
    """Route the latest session's changed files to CODEOWNERS."""
    from codetrials.control_plane import parse_codeowners, route_paths

    try:
        repo_root = _repo_root()
        history = _history_repository()
    except GitError as error:
        error_console.print(f"[bold red]Cannot route approvals[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    session = (
        history.get_latest_runtime_session()
        if identifier == "latest"
        else history.get_runtime_session(identifier)
    )
    paths: list[str] = []
    if session is not None:
        paths = [
            a.file_path for a in history.list_runtime_staged_actions(session.id) if a.file_path
        ]
    rules = parse_codeowners(repo_root)
    routings = route_paths(rules, paths, fallback="@maintainers")
    if not routings:
        console.print("No staged file changes to route.")
        return
    table = Table(title="Owner routing")
    for column in ("File", "Owners", "Confidence", "Fallback"):
        table.add_column(column)
    for routing in routings:
        table.add_row(
            routing.path, ", ".join(routing.owners) or "-", f"{routing.confidence:.2f}",
            "yes" if routing.fallback_used else "no",
        )
    console.print(table)


@pr_app.command("gate")
def pr_gate(
    url: Annotated[str | None, typer.Option("--url", help="PR URL.")] = None,
    repo: Annotated[str | None, typer.Option("--repo")] = None,
    pr: Annotated[int | None, typer.Option("--pr")] = None,
    branch: Annotated[str | None, typer.Option("--branch")] = None,
    author: Annotated[str | None, typer.Option("--author")] = None,
    title: Annotated[str | None, typer.Option("--title")] = None,
    body: Annotated[str | None, typer.Option("--body")] = None,
) -> None:
    """Gate a PR: stricter policy for agent-authored PRs, normal for human."""
    from codetrials.control_plane import classify_pr

    ref = url or (f"{repo}#{pr}" if repo and pr else "(pr)")
    result = classify_pr(author=author, branch=branch, title=title, body=body)
    if result.classification in ("agent", "hybrid"):
        console.print(
            f"[bold]{ref}[/bold]: classified [yellow]{result.classification}[/yellow] "
            f"({result.agent_name or 'unknown'}); applying [bold]strict[/bold] agent policy "
            "(security packs + hidden tests + runtime evidence)."
        )
        console.print("Required check: would [red]block[/red] on policy violation.")
    else:
        console.print(
            f"[bold]{ref}[/bold]: classified [green]{result.classification}[/green]; "
            "applying normal CI sensitivity."
        )
    for line in result.evidence:
        console.print(f"  - {line}")


# --- Control Plane: attestation & AI-SBOM --------------------------------


def _latest_runtime_session_or_exit(identifier: str):  # type: ignore[no-untyped-def]
    history = _history_repository()
    session = (
        history.get_latest_runtime_session()
        if identifier == "latest"
        else history.get_runtime_session(identifier)
    )
    if session is None:
        error_console.print(f"[bold red]No runtime session[/bold red]\n{identifier}")
        raise typer.Exit(code=1)
    return history, session


@attest_app.command("create")
def attest_create(
    identifier: Annotated[str, typer.Argument(help="Runtime session or latest.")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("attestation.json"),
    repo: Annotated[str, typer.Option("--repo")] = "local",
) -> None:
    """Create a signed agent attestation for a runtime session."""
    from codetrials.control_plane import (
        attestation_to_json,
        create_attestation,
        evidence_manifest_sha256,
    )

    try:
        history, session = _latest_runtime_session_or_exit(identifier)
    except GitError as error:
        error_console.print(f"[bold red]Cannot create attestation[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    actions: list[dict[str, object]] = [
        {
            "sequence": e.action.sequence_number,
            "action_type": e.action.action_type,
            "status": e.action.status,
            "decisions": [
                {"decision": d.decision, "reason_code": d.reason_code} for d in e.decisions
            ],
        }
        for e in history.list_runtime_actions(session.id)
    ]
    attestation = create_attestation(
        agent_name=session.agent_name,
        agent_vendor=None,
        adapter_version=session.agent_version,
        runtime_session_id=session.id,
        repo=repo,
        base_sha="",
        head_sha="",
        evidence_manifest_sha256=evidence_manifest_sha256(actions),
    )
    out.write_text(attestation_to_json(attestation), encoding="utf-8")
    console.print(f"Wrote signed attestation for {session.agent_name} to {out}.")


@attest_app.command("verify")
def attest_verify(
    attestation_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Verify a signed attestation."""
    from codetrials.control_plane import (
        AttestationError,
        load_attestation,
        verify_attestation,
    )

    try:
        attestation = load_attestation(attestation_file)
    except AttestationError as error:
        error_console.print(f"[bold red]Invalid attestation[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if verify_attestation(attestation):
        console.print(f"[green]Valid[/green] attestation for {attestation.agent_name}.")
    else:
        error_console.print("[bold red]Attestation signature is INVALID (spoofed).[/bold red]")
        raise typer.Exit(code=1)


@attest_app.command("attach-pr")
def attest_attach_pr(
    pr_url: Annotated[str, typer.Argument(help="PR URL.")],
    attestation_file: Annotated[
        Path, typer.Option("--attestation", exists=True, dir_okay=False)
    ] = Path("attestation.json"),
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a PR comment that attaches an attestation."""
    from codetrials.control_plane import attach_pr_comment, load_attestation

    comment = attach_pr_comment(load_attestation(attestation_file), pr_url)
    if out is not None:
        out.write_text(comment, encoding="utf-8")
        console.print(f"Wrote PR attestation comment to {out}.")
    else:
        console.print(comment)


@ai_sbom_app.command("generate")
def ai_sbom_generate(
    identifier: Annotated[str, typer.Argument(help="Runtime session or latest.")] = "latest",
    fmt: Annotated[
        str,
        typer.Option(
            "--format",
            help="json, markdown, or cyclonedx-extension.",
        ),
    ] = "json",
    out: Annotated[Path, typer.Option("--out")] = Path("ai-sbom.json"),
) -> None:
    """Generate an AI-SBOM for a runtime session."""
    from codetrials.control_plane import AISBOMError, generate_ai_sbom, write_ai_sbom

    if fmt not in ("json", "markdown", "cyclonedx-extension"):
        error_console.print(
            "[bold red]Cannot generate AI-SBOM[/bold red]\n"
            "--format must be json, markdown, or cyclonedx-extension."
        )
        raise typer.Exit(code=2)
    try:
        history, session = _latest_runtime_session_or_exit(identifier)
        sbom = generate_ai_sbom(history, session.id)
    except (AISBOMError, GitError) as error:
        error_console.print(f"[bold red]Cannot generate AI-SBOM[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    write_ai_sbom(sbom, out, fmt=cast("Any", fmt))
    console.print(f"Wrote AI-SBOM for {sbom.agent_name} to {out}.")


@ai_sbom_app.command("verify")
def ai_sbom_verify(
    sbom_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Verify an AI-SBOM against the runtime evidence in local history."""
    from codetrials.control_plane import verify_ai_sbom

    try:
        ok = verify_ai_sbom(_history_repository(), sbom_file)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify AI-SBOM[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if ok:
        console.print("[green]AI-SBOM verified[/green] against the evidence manifest.")
    else:
        error_console.print("[bold red]AI-SBOM does not match the evidence manifest.[/bold red]")
        raise typer.Exit(code=1)


@ai_sbom_app.command("explain")
def ai_sbom_explain(
    sbom_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Explain an AI-SBOM in auditor-friendly language."""
    from codetrials.control_plane import explain_ai_sbom

    try:
        lines = explain_ai_sbom(sbom_file)
    except (OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain AI-SBOM[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for line in lines:
        console.print(line)


# --- Control Plane: scorecard & executive reports ------------------------


def _report_data(window: str):  # type: ignore[no-untyped-def]
    from codetrials.analytics import compute_org_metrics
    from codetrials.control_plane import build_risk_map, build_scorecard, load_inventory
    from codetrials.control_plane.reports import ReportData
    from codetrials.policy import active_pack

    repo_root = _repo_root()
    history = _history_repository()
    metrics = compute_org_metrics(history)
    risk_map = build_risk_map(history, load_inventory(repo_root), window=window)
    runtime_sessions = len(history.list_runtime_sessions(10000))
    scorecard = build_scorecard(
        metrics, risk_map, window=window,
        active_pack=active_pack(repo_root), runtime_sessions=runtime_sessions,
    )
    return ReportData(metrics=metrics, scorecard=scorecard)


@rollout_app.command("scorecard")
def rollout_scorecard(
    org: Annotated[str | None, typer.Option("--org")] = None,
    since: Annotated[str, typer.Option("--since")] = "30d",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an enterprise rollout readiness scorecard."""
    from codetrials.control_plane import scorecard_markdown

    try:
        data = _report_data(since)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build scorecard[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = scorecard_markdown(data.scorecard)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote rollout scorecard to {out}.")
    else:
        console.print(text)


def _write_report(audience: str, out: Path | None, since: str) -> None:
    from codetrials.control_plane import render_report_html, render_report_markdown

    try:
        data = _report_data(since)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build {audience} report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is None:
        console.print(render_report_markdown(audience, data))
        return
    if out.suffix in (".md", ".markdown"):
        out.write_text(render_report_markdown(audience, data), encoding="utf-8")
    else:
        out.write_text(render_report_html(audience, data), encoding="utf-8")
    console.print(f"Wrote {audience} report to {out}.")


@board_app.command("report")
def board_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
    since: Annotated[str, typer.Option("--since")] = "30d",
) -> None:
    """Generate a board-level AI-agent risk summary."""
    _write_report("board", out, since)


@ciso_app.command("report")
def ciso_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
    since: Annotated[str, typer.Option("--since")] = "30d",
) -> None:
    """Generate a CISO security report."""
    _write_report("ciso", out, since)


@engineering_app.command("report")
def engineering_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
    since: Annotated[str, typer.Option("--since")] = "30d",
) -> None:
    """Generate an engineering performance report."""
    _write_report("engineering", out, since)


# --- Control Plane: funding, market, acquisition, fundraising -------------


@funding_app.command("proof-pack")
def funding_proof_pack(
    out: Annotated[Path, typer.Option("--out")] = Path("funding-proof-pack.zip"),
) -> None:
    """Export a funding-ready proof pack from real product data."""
    from codetrials.control_plane import build_proof_pack

    try:
        path = build_proof_pack(_repo_root(), out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build proof pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote funding proof pack: {path.resolve()}")
    console.print("[dim]Real traction is from local data; unknowns are labeled, not faked.[/dim]")


@market_app.command("compare")
def market_compare(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a conservative competitor comparison."""
    from codetrials.control_plane import render_competitor_comparison

    text = render_competitor_comparison()
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote competitor comparison to {out}.")
    else:
        console.print(text)


@acquisition_app.command("map")
def acquisition_map(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a strategic acquirer map."""
    from codetrials.control_plane import render_acquisition_map

    text = render_acquisition_map()
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote acquisition map to {out}.")
    else:
        console.print(text)


@fundraising_app.command("status")
def fundraising_status_cmd() -> None:
    """Show fundraising milestone progress."""
    from codetrials.control_plane import fundraising_status

    try:
        status = fundraising_status(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read fundraising[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Fundraising: {status['done']}/{status['total']} milestones done "
        f"({float(cast('float', status['progress'])):.0%})."
    )


@fundraising_app.command("milestones")
def fundraising_milestones(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """List fundraising milestones and their status."""
    from codetrials.control_plane import fundraising_status_markdown

    try:
        text = fundraising_status_markdown(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list milestones[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote milestones to {out}.")
    else:
        console.print(text)


@fundraising_app.command("update")
def fundraising_update(
    milestone: Annotated[str, typer.Option("--milestone", help="Milestone key.")],
    status: Annotated[str, typer.Option("--status", help="todo|in_progress|done.")],
) -> None:
    """Update a fundraising milestone status."""
    from codetrials.control_plane import update_milestone

    try:
        updated = update_milestone(_repo_root(), milestone, status)
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot update milestone[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"{updated.key} -> {updated.status}")


# --- Control Plane: pilot metrics & adoption -----------------------------


@pilot_app.command("metrics")
def pilot_metrics(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id (or 'demo').")],
) -> None:
    """Show investor-grade metrics for a pilot."""
    from codetrials.control_plane import compute_pilot_metrics, pilot_metrics_markdown

    try:
        metrics = compute_pilot_metrics(_repo_root(), pilot_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute pilot metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(pilot_metrics_markdown(metrics))


@pilot_app.command("investor-summary")
def pilot_investor_summary(
    pilot_id: Annotated[str, typer.Argument(help="Pilot id.")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an anonymized investor summary for a pilot."""
    from codetrials.control_plane import compute_pilot_metrics, investor_summary_markdown

    try:
        metrics = compute_pilot_metrics(_repo_root(), pilot_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build investor summary[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = investor_summary_markdown(metrics)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote investor summary to {out}.")
    else:
        console.print(text)


@adoption_app.command("required-checks")
def adoption_required_checks() -> None:
    """Show required-check adoption metrics."""
    from codetrials.control_plane import compute_adoption

    try:
        metrics = compute_adoption(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read adoption[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Repos with required check: {metrics.repos_with_required_check} · "
        f"PRs checked: {metrics.prs_checked} · blocks: {metrics.blocks} · "
        f"approvals: {metrics.approvals}"
    )


@adoption_app.command("report")
def adoption_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
    anonymized: Annotated[bool, typer.Option("--anonymized")] = False,
) -> None:
    """Generate the required-check adoption report."""
    from codetrials.control_plane import adoption_report_markdown, compute_adoption

    try:
        metrics = compute_adoption(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot build adoption report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = adoption_report_markdown(metrics, anonymized=anonymized)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote adoption report to {out}.")
    else:
        console.print(text)


# --- Control Plane: data contribution, gap scan, backup/restore ----------


@data_contribution_app.command("preview")
def data_contribution_preview(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
) -> None:
    """Show the exact anonymized payload that would be contributed."""
    import json as _json

    from codetrials.customer_data import ContributionError, build_contribution

    try:
        payload = build_contribution(_history_repository())
    except (ContributionError, GitError) as error:
        error_console.print(f"[bold red]Cannot preview[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print("[bold]Exact payload (aggregate metrics + finding categories only):[/bold]")
    console.print(_json.dumps(payload, indent=2))
    console.print("[dim]No repo/company names, file paths, source, diffs, logs, or secrets.[/dim]")


@data_contribution_app.command("contribute")
def data_contribution_contribute(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    consent: Annotated[bool, typer.Option("--consent", help="Explicit consent to contribute.")]
    = False,
) -> None:
    """Contribute anonymized aggregates (requires explicit consent)."""
    import json as _json

    from codetrials.customer_data import (
        ContributionError,
        build_contribution,
        is_opted_in,
        set_opt_in,
    )

    try:
        repo_root = _repo_root()
        payload = build_contribution(_history_repository())
        if consent:
            set_opt_in(repo_root, True)
        opted = is_opted_in(repo_root)
    except (ContributionError, GitError) as error:
        error_console.print(f"[bold red]Cannot contribute[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(payload, indent=2))
    if not opted:
        console.print("[yellow]No consent recorded. Re-run with --consent.[/yellow]")
        return
    console.print("[green]Consent recorded.[/green] Contribution is local-first; nothing leaves "
                  "your machine until an explicit endpoint is wired.")


@data_contribution_app.command("revoke")
def data_contribution_revoke() -> None:
    """Revoke data contribution consent."""
    from codetrials.customer_data import set_opt_in

    try:
        set_opt_in(_repo_root(), False)
    except GitError as error:
        error_console.print(f"[bold red]Cannot revoke[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print("Data contribution consent revoked.")


@enterprise_app.command("gap-scan")
def enterprise_gap_scan(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Scan for enterprise deployment hardening gaps."""
    from codetrials.control_plane import gap_scan_markdown, gap_scan_summary, run_gap_scan

    try:
        checks = run_gap_scan(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot run gap scan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is not None:
        out.write_text(gap_scan_markdown(checks), encoding="utf-8")
        console.print(f"Wrote gap scan to {out}.")
        return
    summary = gap_scan_summary(checks)
    console.print(
        f"[bold]Gap scan[/bold] — pass {summary['pass']}, warn {summary['warn']}, "
        f"fail {summary['fail']}"
    )
    table = Table(title="Enterprise gap scan")
    for column in ("Area", "Status", "Remediation"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.area, check.status, check.remediation)
    console.print(table)


@backup_app.command("create")
def backup_create(
    out: Annotated[Path, typer.Option("--out")] = Path("backup.zip"),
) -> None:
    """Create a backup of CodeTrials metadata."""
    from codetrials.control_plane import create_backup

    try:
        path, entries = create_backup(_repo_root(), out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot create backup[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote backup ({len(entries)} file(s)): {path.resolve()}")
    console.print("[dim]Metadata only; raw secrets are not included.[/dim]")


@backup_app.command("verify")
def backup_verify(
    backup_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Verify a backup's integrity."""
    from codetrials.control_plane import verify_backup

    ok, problems = verify_backup(backup_file)
    if ok:
        console.print("[green]Backup verified[/green] (all hashes match).")
    else:
        error_console.print("[bold red]Backup verification failed:[/bold red]")
        for problem in problems:
            error_console.print(f"  - {problem}")
        raise typer.Exit(code=1)


@app.command("restore")
def restore(
    backup_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Show what would restore.")] = False,
    overwrite: Annotated[bool, typer.Option("--overwrite", help="Overwrite existing files.")]
    = False,
) -> None:
    """Restore CodeTrials metadata from a backup."""
    from codetrials.control_plane import restore_backup

    try:
        results = restore_backup(
            backup_file, _repo_root(), dry_run=dry_run, overwrite=overwrite
        )
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot restore[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for line in results[:50]:
        console.print(f"  {line}")
    console.print(f"{'Would restore' if dry_run else 'Restored'} {len(results)} entry(ies).")


# --- v1 readiness, changelog, release package ----------------------------


@v1_app.command("readiness")
def v1_readiness_cmd() -> None:
    """Run the v1.0 readiness checklist."""
    from codetrials.release import readiness_summary, v1_readiness

    try:
        checks = v1_readiness(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = readiness_summary(checks)
    table = Table(title="v1.0 readiness")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


@changelog_app.command("generate")
def changelog_generate(
    since: Annotated[str | None, typer.Option("--since", help="Git ref to start from.")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a changelog draft from commit subjects."""
    from codetrials.release import generate_changelog

    try:
        text = generate_changelog(_repo_root(), since_ref=since)
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate changelog[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote changelog draft to {out}.")
    else:
        console.print(text)


@release_app.command("package")
def release_package(
    out: Annotated[Path | None, typer.Option("--out")] = None,
    version: Annotated[str | None, typer.Option("--version", help="Version label.")] = None,
) -> None:
    """Build a release package (notes, readiness, changelog, docs)."""
    from codetrials.release import build_release_package

    out_path = out or Path(
        f"codetrials-{version}.zip" if version else "codetrials-release.zip"
    )
    try:
        path = build_release_package(_repo_root(), out_path)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build release package[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote release package: {path.resolve()}")


# --- AI Change Incident Forensics ---------------------------------------


@incident_app.command("init")
def incident_init() -> None:
    """Create the local incident-forensics storage layout."""
    from codetrials.incident import init_layout

    try:
        base = init_layout(_repo_root())
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot initialize incident storage[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Initialized incident storage at {base}.")


@incident_app.command("status")
def incident_status() -> None:
    """Show local incident-forensics storage status."""
    from codetrials.incident import status_summary

    try:
        summary = status_summary(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot inspect incident storage[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="CodeTrials incident storage")
    table.add_column("Item")
    table.add_column("Status")
    table.add_column("Detail")
    table.add_row(
        "initialized",
        "yes" if summary["initialized"] else "no",
        str(summary["base_dir"]),
    )
    for key, value in summary.items():
        if key in {"initialized", "base_dir"}:
            continue
        if isinstance(value, bool):
            table.add_row(key, "present" if value else "missing", "")
        else:
            table.add_row(key, str(value), "record(s)")
    console.print(table)


@incident_app.command("metrics")
def incident_metrics(
    action: Annotated[
        str,
        typer.Argument(help="'report' to write HTML, otherwise show metrics."),
    ] = "show",
    out: Annotated[
        Path,
        typer.Option("--out", help="Output HTML path for `incident metrics report`."),
    ] = Path("incident-metrics.html"),
) -> None:
    """Show local incident metrics or write an offline HTML report."""
    import json as _json

    from codetrials.incident.metrics import (
        compute_incident_metrics,
        incident_metrics_report_html,
    )

    try:
        metrics = compute_incident_metrics(_repo_root())
    except (GitError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot compute incident metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if action == "report":
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(incident_metrics_report_html(metrics), encoding="utf-8")
        console.print(f"Wrote incident metrics report to {out}.")
        return
    if action != "show":
        error_console.print(f"[bold red]Unknown incident metrics action:[/bold red] {action}")
        raise typer.Exit(code=2)
    table = Table(title="CodeTrials incident metrics")
    table.add_column("Metric")
    table.add_column("Value")
    for key, value in metrics.to_dict().items():
        table.add_row(
            key,
            _json.dumps(value, sort_keys=True) if isinstance(value, dict) else str(value),
        )
    console.print(table)
    if metrics.demo_mode:
        console.print("[yellow]Demo mode: no local incident artifacts found.[/yellow]")
    console.print(f"[dim]Estimates: {metrics.estimates_note}[/dim]")


@incident_app.command("clean")
def incident_clean(
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Preview managed paths.")] = True,
    confirm: Annotated[
        bool,
        typer.Option("--confirm", help="Delete .codetrials/incidents; required for mutation."),
    ] = False,
) -> None:
    """Clean managed incident workspaces. Dry-run unless --confirm is passed."""
    from codetrials.incident import clean_layout

    try:
        result = clean_layout(_repo_root(), confirm=confirm)
    except (GitError, ValueError) as error:
        error_console.print(f"[bold red]Cannot clean incident storage[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    action = "Deleted" if result.deleted else "Would delete"
    if dry_run and not confirm:
        action = "Would delete"
    console.print(f"{action} {result.base_dir}.")
    for target in result.targets:
        console.print(f"  {target}")
    if not confirm:
        console.print("Dry run only. Re-run with --confirm to delete managed incident storage.")


@incident_demo_fixture_app.command("list")
def incident_demo_fixture_list() -> None:
    """List deterministic incident demo fixture scenarios."""
    from codetrials.incident.demo_fixture import list_demo_fixture_scenarios

    for scenario in list_demo_fixture_scenarios():
        console.print(f"  - {scenario}")


@incident_demo_fixture_app.command("create")
def incident_demo_fixture_create(
    scenario: Annotated[
        str,
        typer.Option("--scenario", help="Demo fixture scenario to create."),
    ],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output directory for generated fixture bundles."),
    ] = None,
) -> None:
    """Create a deterministic public-safe incident demo fixture."""
    from codetrials.incident.demo_fixture import write_demo_fixture
    from codetrials.incident.store import incident_base_dir

    repo_root = _repo_root()
    out_dir = out if out is not None else incident_base_dir(repo_root) / "demo-fixtures"
    try:
        path = write_demo_fixture(scenario, out_dir)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot create demo fixture[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote incident demo fixture: {path}")


@incident_app.command("demo-pack")
def incident_demo_pack(
    scenario: Annotated[
        str,
        typer.Option("--scenario", help="Demo scenario, e.g. ai-payment-regression-incident."),
    ],
    out: Annotated[
        Path,
        typer.Option("--out", help="Output directory for the demo pack."),
    ],
) -> None:
    """Generate a polished public-safe incident demo pack."""
    from codetrials.incident.demo_pack import generate_incident_demo_pack

    try:
        path = generate_incident_demo_pack(scenario, out)
    except ValueError as error:
        error_console.print(f"[bold red]Cannot generate incident demo pack[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote incident demo pack: {path}")


@incident_app.command("ingest")
def incident_ingest(
    from_adapter: Annotated[
        str,
        typer.Option("--from", help="fixture|custom-json|prometheus-alert|..."),
    ],
    incident_json: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Optional directory to also receive incident.json."),
    ] = None,
) -> None:
    """Ingest an incident fixture through a fixture-first adapter."""
    from codetrials.incident import (
        IncidentAdapterError,
        incident_signal_to_json,
        ingest_incident_file,
        save_incident_signal,
    )

    try:
        repo_root = _repo_root()
        signal = ingest_incident_file(from_adapter, incident_json)
        path = save_incident_signal(repo_root, signal)
        if out is not None:
            out.mkdir(parents=True, exist_ok=True)
            (out / "incident.json").write_text(incident_signal_to_json(signal), encoding="utf-8")
    except (GitError, IncidentAdapterError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot ingest incident[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "[bold green]Incident ingested.[/bold green] "
        f"{signal.incident_id} · {signal.source} · {signal.severity} · {signal.status}"
    )
    console.print(f"Saved sanitized signal to {path}.")
    if out is not None:
        console.print(f"Wrote latest incident artifact to {out / 'incident.json'}.")


@incident_adapters_app.command("list")
def incident_adapters_list() -> None:
    """List fixture-first incident ingestion adapters."""
    from codetrials.incident import list_adapters

    table = Table(title="CodeTrials incident adapters")
    table.add_column("Adapter")
    table.add_column("Mode")
    for adapter in list_adapters():
        table.add_row(adapter, "fixture-first")
    console.print(table)


@incident_adapters_app.command("doctor")
def incident_adapters_doctor() -> None:
    """Show incident adapter fixture/live-token readiness."""
    from codetrials.incident import doctor

    table = Table(title="CodeTrials incident adapter doctor")
    table.add_column("Adapter")
    table.add_column("Available")
    table.add_column("Mode")
    table.add_column("Detail")
    for status in doctor():
        table.add_row(
            status.adapter,
            "yes" if status.available else "no",
            status.mode,
            status.detail,
        )
    console.print(table)


@incident_providers_app.command("list")
def incident_providers_list() -> None:
    """List fixture-first incident management providers."""
    from codetrials.incident import list_providers

    table = Table(title="CodeTrials incident providers")
    table.add_column("Provider")
    table.add_column("Mode")
    for provider in list_providers():
        table.add_row(provider, "fixture")
    console.print(table)


@incident_providers_app.command("doctor")
def incident_providers_doctor() -> None:
    """Show provider fixture readiness and live-token status."""
    from codetrials.incident import doctor_providers

    table = Table(title="CodeTrials incident provider doctor")
    table.add_column("Provider")
    table.add_column("Fixture")
    table.add_column("Live")
    table.add_column("Detail")
    for status in doctor_providers():
        table.add_row(
            status.provider,
            "yes" if status.fixture_available else "no",
            "yes" if status.live_available else "no",
            status.detail,
        )
    console.print(table)


@incident_providers_app.command("fixture")
def incident_providers_fixture(
    provider: Annotated[str, typer.Argument(help="Provider name.")],
    out: Annotated[Path, typer.Option("--out", help="Output incident JSON path.")],
) -> None:
    """Generate a sanitized incident fixture for a provider."""
    from codetrials.incident import IncidentProviderError, write_provider_fixture

    try:
        path = write_provider_fixture(provider, out)
    except (IncidentProviderError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate provider fixture[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Incident provider fixture written: {path}")


@incident_observability_app.command("correlate")
def incident_observability_correlate(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")] = "latest",
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Optional path to also write correlation JSON."),
    ] = None,
) -> None:
    """Correlate a sanitized incident signal with observability fixtures."""
    from codetrials.incident import (
        IncidentObservabilityError,
        correlate_observability,
        load_incident_signal,
        observability_correlation_to_json,
        save_observability_correlation,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        correlation = correlate_observability(signal)
        path = save_observability_correlation(repo_root, correlation)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(observability_correlation_to_json(correlation), encoding="utf-8")
    except (GitError, IncidentObservabilityError, FileNotFoundError, OSError, ValueError) as error:
        error_console.print(
            f"[bold red]Cannot correlate incident observability[/bold red]\n{error}"
        )
        raise typer.Exit(code=2) from error

    table = Table(title="CodeTrials incident observability correlation")
    table.add_column("Provider")
    table.add_column("Status")
    table.add_column("Score")
    table.add_column("Reasons")
    for match in correlation.matches:
        table.add_row(
            match.provider,
            "matched" if match.matched else "not matched",
            str(match.score),
            ", ".join(match.reason_codes),
        )
    console.print(table)
    console.print(
        f"{correlation.incident_id}: {correlation.status}; saved correlation to {path}."
    )
    if out is not None:
        console.print(f"Wrote correlation JSON to {out}.")


@incident_observability_app.command("explain")
def incident_observability_explain(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")] = "latest",
) -> None:
    """Explain the saved incident observability correlation."""
    from codetrials.incident import (
        IncidentObservabilityError,
        explain_observability_correlation,
        load_observability_correlation,
    )

    try:
        correlation = load_observability_correlation(_repo_root(), incident_id)
    except (GitError, IncidentObservabilityError, FileNotFoundError, OSError) as error:
        error_console.print(
            f"[bold red]Cannot explain incident observability[/bold red]\n{error}"
        )
        raise typer.Exit(code=2) from error
    console.print(explain_observability_correlation(correlation))


@incident_app.command("link-release")
def incident_link_release(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'explain' to show the saved explanation."),
    ] = "latest",
    explain_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using 'explain'."),
    ] = None,
    release: Annotated[
        Path | None,
        typer.Option("--release", help="Single release attestation/evidence JSON."),
    ] = None,
    from_release_history: Annotated[
        Path | None,
        typer.Option("--from-release-history", help="Release history JSON with a releases array."),
    ] = None,
) -> None:
    """Link an incident to release evidence, or explain a saved linkage."""
    if incident_id == "explain":
        _incident_link_release_explain(explain_incident_id or "latest")
        return
    from codetrials.incident import (
        IncidentLinkageError,
        link_release_file,
        load_incident_signal,
        save_release_linkage,
    )

    if (release is None) == (from_release_history is None):
        error_console.print(
            "[bold red]Cannot link release[/bold red]\n"
            "Provide exactly one of --release or --from-release-history."
        )
        raise typer.Exit(code=2)
    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        evidence_path = release if release is not None else from_release_history
        assert evidence_path is not None
        result = link_release_file(signal, evidence_path, history=from_release_history is not None)
        path = save_release_linkage(repo_root, result)
    except (GitError, IncidentLinkageError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot link release[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Incident release linkage: {result.incident_id}")
    table.add_column("Rank", justify="right")
    table.add_column("Release")
    table.add_column("Decision")
    table.add_column("Score", justify="right")
    table.add_column("Signals")
    for candidate in result.candidates:
        table.add_row(
            str(candidate.rank),
            candidate.release_id,
            candidate.decision,
            str(candidate.score),
            ", ".join(candidate.evidence_signals),
        )
    console.print(table)
    console.print(f"Status: {result.status}")
    if result.linked_release_id is not None:
        console.print(f"Linked release: {result.linked_release_id}")
    console.print(f"Saved linkage result to {path}.")


def _incident_link_release_explain(incident_id: str) -> None:
    from codetrials.incident import IncidentLinkageError, load_release_linkage

    try:
        result = load_release_linkage(_repo_root(), incident_id)
    except (GitError, IncidentLinkageError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain release linkage[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(result.explanation)


@incident_app.command("timeline")
def incident_timeline(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'show'/'explain'."),
    ] = "latest",
    timeline_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using show/explain."),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output timeline JSON path.")] = None,
) -> None:
    """Build, show, or explain a public-safe incident timeline."""
    if incident_id == "show":
        _incident_timeline_show(timeline_incident_id or "latest")
        return
    if incident_id == "explain":
        _incident_timeline_explain(timeline_incident_id or "latest")
        return
    from codetrials.incident import (
        IncidentTimelineError,
        build_timeline,
        incident_base_dir,
        incident_latest_dir,
        load_incident_signal,
        load_release_linkage,
        save_incident_timeline,
        timeline_to_json,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        linkage = None
        linked_artifact = incident_latest_dir(repo_root) / "linked-release.json"
        try:
            linkage = load_release_linkage(repo_root, incident_id)
        except (IncidentTimelineError, OSError, ValueError):
            linkage = None
        incident_artifact = (
            incident_latest_dir(repo_root) / "incident.json"
            if incident_id == "latest"
            else incident_base_dir(repo_root) / "incidents" / f"{incident_id}.json"
        )
        timeline = build_timeline(
            signal,
            linked_release=linkage,
            incident_artifact=incident_artifact,
            linked_release_artifact=linked_artifact,
        )
        path = save_incident_timeline(repo_root, timeline)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(timeline_to_json(timeline), encoding="utf-8")
    except (GitError, IncidentTimelineError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build incident timeline[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Built incident timeline with {len(timeline.events)} event(s): {path}.")
    if out is not None:
        console.print(f"Wrote timeline JSON to {out}.")


def _incident_timeline_show(incident_id: str) -> None:
    from codetrials.incident import IncidentTimelineError, load_incident_timeline

    try:
        timeline = load_incident_timeline(_repo_root(), incident_id)
    except (GitError, IncidentTimelineError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show incident timeline[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Incident timeline: {timeline.incident_id}")
    table.add_column("Time")
    table.add_column("Category")
    table.add_column("Source")
    table.add_column("Summary")
    for event in timeline.events:
        table.add_row(
            event.timestamp,
            event.category,
            event.source,
            event.public_safe_summary,
        )
    console.print(table)


def _incident_timeline_explain(incident_id: str) -> None:
    from codetrials.incident import IncidentTimelineError, load_incident_timeline

    try:
        timeline = load_incident_timeline(_repo_root(), incident_id)
    except (GitError, IncidentTimelineError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain incident timeline[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(timeline.explanation)


@incident_app.command("causal-graph")
def incident_causal_graph(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'export'/'explain'."),
    ] = "latest",
    graph_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using export/explain."),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output graph path.")] = None,
    format_: Annotated[str, typer.Option("--format", help="json|dot")] = "json",
) -> None:
    """Build, export, or explain a public-safe causal evidence graph."""
    if incident_id == "export":
        _incident_causal_graph_export(graph_incident_id or "latest", out, format_)
        return
    if incident_id == "explain":
        _incident_causal_graph_explain(graph_incident_id or "latest")
        return
    from codetrials.incident import (
        IncidentCausalGraphError,
        build_causal_graph,
        causal_graph_to_json,
        load_incident_signal,
        load_incident_timeline,
        load_release_linkage,
        save_causal_graph,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            linkage = load_release_linkage(repo_root, incident_id)
        except (OSError, ValueError):
            linkage = None
        try:
            timeline = load_incident_timeline(repo_root, incident_id)
        except (OSError, ValueError):
            timeline = None
        graph = build_causal_graph(signal, linkage=linkage, timeline=timeline)
        path = save_causal_graph(repo_root, graph)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(causal_graph_to_json(graph), encoding="utf-8")
    except (GitError, IncidentCausalGraphError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build causal graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        f"Built causal graph with {len(graph.nodes)} node(s), {len(graph.edges)} edge(s): {path}."
    )


def _incident_causal_graph_export(incident_id: str, out: Path | None, format_: str) -> None:
    from codetrials.incident import (
        IncidentCausalGraphError,
        causal_graph_to_dot,
        causal_graph_to_json,
        load_causal_graph,
    )

    if out is None:
        error_console.print("[bold red]Cannot export causal graph[/bold red]\n--out is required.")
        raise typer.Exit(code=2)
    try:
        graph = load_causal_graph(_repo_root(), incident_id)
        out.parent.mkdir(parents=True, exist_ok=True)
        if format_ == "dot":
            out.write_text(causal_graph_to_dot(graph), encoding="utf-8")
        elif format_ == "json":
            out.write_text(causal_graph_to_json(graph), encoding="utf-8")
        else:
            raise IncidentCausalGraphError("--format must be json or dot")
    except (GitError, IncidentCausalGraphError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot export causal graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Exported causal graph to {out}.")


def _incident_causal_graph_explain(incident_id: str) -> None:
    from codetrials.incident import IncidentCausalGraphError, load_causal_graph

    try:
        graph = load_causal_graph(_repo_root(), incident_id)
    except (GitError, IncidentCausalGraphError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain causal graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(graph.explanation)


@incident_app.command("ai-change-attribution")
def incident_ai_change_attribution(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'explain'."),
    ] = "latest",
    attribution_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using explain."),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output attribution JSON path.")] = None,
) -> None:
    """Assess whether an AI-generated change contributed to an incident."""
    if incident_id == "explain":
        _incident_ai_change_attribution_explain(attribution_incident_id or "latest")
        return
    from codetrials.incident import (
        IncidentAttributionError,
        attribution_to_json,
        build_attribution,
        load_incident_signal,
        load_release_linkage,
        save_attribution,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        linkage = load_release_linkage(repo_root, incident_id)
        attribution = build_attribution(signal, linkage)
        path = save_attribution(repo_root, attribution)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(attribution_to_json(attribution), encoding="utf-8")
    except (GitError, IncidentAttributionError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build attribution[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "AI-change attribution: "
        f"{attribution.classification} ({attribution.confidence}) · {path}"
    )


def _incident_ai_change_attribution_explain(incident_id: str) -> None:
    from codetrials.incident import IncidentAttributionError, explain_attribution, load_attribution

    try:
        attribution = load_attribution(_repo_root(), incident_id)
    except (GitError, IncidentAttributionError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain attribution[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_attribution(attribution))


@incident_app.command("classify")
def incident_classify(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'explain'."),
    ] = "latest",
    classify_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using explain."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output failure-classification JSON path."),
    ] = None,
) -> None:
    """Classify the public-safe incident failure mode."""
    if incident_id == "explain":
        _incident_classify_explain(classify_incident_id or "latest")
        return
    from codetrials.incident import (
        IncidentFailureClassificationError,
        classify_incident_failure,
        failure_classification_to_json,
        load_attribution,
        load_incident_signal,
        load_release_linkage,
        save_failure_classification,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            linkage = load_release_linkage(repo_root, incident_id)
        except (OSError, ValueError):
            linkage = None
        try:
            attribution = load_attribution(repo_root, incident_id)
        except (OSError, ValueError):
            attribution = None
        classification = classify_incident_failure(
            signal,
            linkage=linkage,
            attribution=attribution,
        )
        path = save_failure_classification(repo_root, classification)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(failure_classification_to_json(classification), encoding="utf-8")
    except (GitError, IncidentFailureClassificationError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot classify incident[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "Incident failure classification: "
        f"{classification.primary_category} ({classification.confidence}) · {path}"
    )


def _incident_classify_explain(incident_id: str) -> None:
    from codetrials.incident import (
        IncidentFailureClassificationError,
        explain_failure_classification,
        load_failure_classification,
    )

    try:
        classification = load_failure_classification(_repo_root(), incident_id)
    except (GitError, IncidentFailureClassificationError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain failure classification[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_failure_classification(classification))


@incident_app.command("impact")
def incident_impact(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'explain'."),
    ] = "latest",
    impact_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using explain."),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output impact JSON path.")] = None,
) -> None:
    """Estimate privacy-safe incident severity and impact buckets."""
    if incident_id == "explain":
        _incident_impact_explain(impact_incident_id or "latest")
        return
    from codetrials.incident import (
        IncidentImpactError,
        build_incident_impact,
        impact_to_json,
        load_failure_classification,
        load_incident_signal,
        save_impact,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            classification = load_failure_classification(repo_root, incident_id)
        except (OSError, ValueError):
            classification = None
        impact = build_incident_impact(signal, classification=classification)
        path = save_impact(repo_root, impact)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(impact_to_json(impact), encoding="utf-8")
    except (GitError, IncidentImpactError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot estimate incident impact[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "Incident impact: "
        f"{impact.severity_bucket} · {impact.customer_impact_bucket} customer impact · {path}"
    )


def _incident_impact_explain(incident_id: str) -> None:
    from codetrials.incident import IncidentImpactError, explain_impact, load_impact

    try:
        impact = load_impact(_repo_root(), incident_id)
    except (GitError, IncidentImpactError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain incident impact[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_impact(impact))


@incident_app.command("runbook")
def incident_runbook(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'validate'."),
    ] = "latest",
    runbook_path: Annotated[
        str | None,
        typer.Argument(help="Runbook path when using validate."),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output runbook Markdown path.")] = None,
) -> None:
    """Generate or validate a safe incident recovery runbook."""
    if incident_id == "validate":
        if runbook_path is None:
            error_console.print("[bold red]Cannot validate runbook[/bold red]\npath is required")
            raise typer.Exit(code=2)
        _incident_runbook_validate(Path(runbook_path))
        return
    from codetrials.incident import (
        IncidentRunbookError,
        generate_runbook,
        load_incident_signal,
        load_recovery_plan,
        load_recovery_verification,
        save_runbook,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            plan = load_recovery_plan(repo_root, incident_id)
        except (OSError, ValueError):
            plan = None
        try:
            verification = load_recovery_verification(repo_root, incident_id)
        except (OSError, ValueError):
            verification = None
        runbook = generate_runbook(signal, plan=plan, verification=verification)
        path = save_runbook(repo_root, runbook)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(runbook.markdown, encoding="utf-8")
    except (GitError, IncidentRunbookError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build incident runbook[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "Incident runbook: "
        f"{runbook.recommended_option} · approval required: {runbook.requires_approval} · {path}"
    )
    if out is not None:
        console.print(f"Wrote runbook Markdown to {out}.")


def _incident_runbook_validate(path: Path) -> None:
    from codetrials.incident import IncidentRunbookError, validate_runbook_text

    try:
        problems = validate_runbook_text(path.read_text(encoding="utf-8"))
    except (IncidentRunbookError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot validate runbook[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if problems:
        error_console.print("[bold red]Runbook is invalid[/bold red]")
        for problem in problems:
            error_console.print(f"- {problem}")
        raise typer.Exit(code=1)
    console.print("[bold green]Runbook is valid.[/bold green]")


@incident_recovery_app.command("execute")
def incident_recovery_execute(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")] = "latest",
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Render fixture commands without confirming."),
    ] = True,
    confirm: Annotated[
        bool,
        typer.Option("--confirm", help="Confirm fixture-only execution scaffold."),
    ] = False,
) -> None:
    """Render a confirm-gated, fixture-only recovery execution scaffold."""
    from codetrials.incident import (
        IncidentRecoveryPlanError,
        IncidentRunbookError,
        explain_recovery_execution,
        load_recovery_plan,
        plan_recovery_execution,
        save_recovery_execution,
    )

    try:
        repo_root = _repo_root()
        plan = load_recovery_plan(repo_root, incident_id)
        execution = plan_recovery_execution(plan, confirm=confirm)
        path = save_recovery_execution(repo_root, execution)
    except (
        GitError,
        IncidentRecoveryPlanError,
        IncidentRunbookError,
        OSError,
        ValueError,
    ) as error:
        error_console.print(f"[bold red]Cannot execute recovery scaffold[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not dry_run and not confirm:
        console.print("[yellow]No --confirm supplied; defaulting to dry-run.[/yellow]")
    console.print(explain_recovery_execution(execution))
    console.print(f"Saved recovery execution scaffold to {path}.")


@incident_app.command("recovery-plan")
def incident_recovery_plan(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'explain'/'validate'."),
    ] = "latest",
    recovery_plan_target: Annotated[
        str | None,
        typer.Argument(help="Plan path for explain/validate."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output recovery-plan JSON path."),
    ] = None,
) -> None:
    """Generate, explain, or validate a safe incident recovery plan."""
    if incident_id == "explain":
        if recovery_plan_target is None:
            error_console.print(
                "[bold red]Cannot explain recovery plan[/bold red]\npath is required"
            )
            raise typer.Exit(code=2)
        _incident_recovery_plan_explain(Path(recovery_plan_target))
        return
    if incident_id == "validate":
        if recovery_plan_target is None:
            error_console.print(
                "[bold red]Cannot validate recovery plan[/bold red]\npath is required"
            )
            raise typer.Exit(code=2)
        _incident_recovery_plan_validate(Path(recovery_plan_target))
        return
    from codetrials.incident import (
        IncidentRecoveryPlanError,
        build_recovery_plan,
        load_attribution,
        load_failure_classification,
        load_impact,
        load_incident_signal,
        load_release_linkage,
        recovery_plan_to_json,
        save_recovery_plan,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            linkage = load_release_linkage(repo_root, incident_id)
        except (OSError, ValueError):
            linkage = None
        try:
            classification = load_failure_classification(repo_root, incident_id)
        except (OSError, ValueError):
            classification = None
        try:
            impact = load_impact(repo_root, incident_id)
        except (OSError, ValueError):
            impact = None
        try:
            attribution = load_attribution(repo_root, incident_id)
        except (OSError, ValueError):
            attribution = None
        plan = build_recovery_plan(
            signal,
            linkage=linkage,
            classification=classification,
            impact=impact,
            attribution=attribution,
        )
        path = save_recovery_plan(repo_root, plan)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(recovery_plan_to_json(plan), encoding="utf-8")
    except (GitError, IncidentRecoveryPlanError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot build recovery plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "Incident recovery plan: "
        f"{plan.recommended_option} · approval required: {plan.requires_approval} · {path}"
    )


def _incident_recovery_plan_explain(path: Path) -> None:
    from codetrials.incident import (
        IncidentRecoveryPlanError,
        explain_recovery_plan,
        load_recovery_plan_file,
    )

    try:
        plan = load_recovery_plan_file(path)
    except (IncidentRecoveryPlanError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain recovery plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_recovery_plan(plan))


def _incident_recovery_plan_validate(path: Path) -> None:
    from codetrials.incident import (
        IncidentRecoveryPlanError,
        load_recovery_plan_file,
        validate_recovery_plan,
    )

    try:
        plan = load_recovery_plan_file(path)
        problems = validate_recovery_plan(plan)
    except (IncidentRecoveryPlanError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot validate recovery plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if problems:
        error_console.print("[bold red]Recovery plan is invalid[/bold red]")
        for problem in problems:
            error_console.print(f"- {problem}")
        raise typer.Exit(code=1)
    console.print("[bold green]Recovery plan is valid.[/bold green]")


@incident_app.command("verify-recovery")
def incident_verify_recovery(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'explain'."),
    ] = "latest",
    verify_recovery_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using explain."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output recovery-verification JSON path."),
    ] = None,
) -> None:
    """Verify a recovery path using local fixture and bucketed evidence."""
    if incident_id == "explain":
        _incident_verify_recovery_explain(verify_recovery_incident_id or "latest")
        return
    from codetrials.incident import (
        IncidentRecoveryVerificationError,
        load_failure_classification,
        load_impact,
        load_incident_signal,
        load_recovery_plan,
        load_release_linkage,
        recovery_verification_to_json,
        save_recovery_verification,
        verify_recovery,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            plan = load_recovery_plan(repo_root, incident_id)
        except (OSError, ValueError):
            plan = None
        try:
            linkage = load_release_linkage(repo_root, incident_id)
        except (OSError, ValueError):
            linkage = None
        try:
            classification = load_failure_classification(repo_root, incident_id)
        except (OSError, ValueError):
            classification = None
        try:
            impact = load_impact(repo_root, incident_id)
        except (OSError, ValueError):
            impact = None
        verification = verify_recovery(
            signal,
            plan=plan,
            linkage=linkage,
            classification=classification,
            impact=impact,
        )
        path = save_recovery_verification(repo_root, verification)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(recovery_verification_to_json(verification), encoding="utf-8")
    except (GitError, IncidentRecoveryVerificationError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot verify recovery[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "Incident recovery verification: "
        f"{verification.status} · recovered: {verification.recovered} · {path}"
    )


def _incident_verify_recovery_explain(incident_id: str) -> None:
    from codetrials.incident import (
        IncidentRecoveryVerificationError,
        explain_recovery_verification,
        load_recovery_verification,
    )

    try:
        verification = load_recovery_verification(_repo_root(), incident_id)
    except (GitError, IncidentRecoveryVerificationError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain recovery verification[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_recovery_verification(verification))


@incident_app.command("postmortem")
def incident_postmortem(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'validate'/'privacy-check'."),
    ] = "latest",
    postmortem_target: Annotated[
        str | None,
        typer.Argument(help="Postmortem path for validate/privacy-check."),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output postmortem path.")] = None,
) -> None:
    """Generate, validate, or privacy-check a postmortem draft."""
    if incident_id == "validate":
        if postmortem_target is None:
            error_console.print("[bold red]Cannot validate postmortem[/bold red]\npath is required")
            raise typer.Exit(code=2)
        _incident_postmortem_validate(Path(postmortem_target))
        return
    if incident_id == "privacy-check":
        if postmortem_target is None:
            error_console.print(
                "[bold red]Cannot privacy-check postmortem[/bold red]\npath is required"
            )
            raise typer.Exit(code=2)
        _incident_postmortem_privacy_check(Path(postmortem_target))
        return
    from codetrials.incident import (
        IncidentPostmortemError,
        generate_postmortem,
        load_attribution,
        load_failure_classification,
        load_impact,
        load_incident_signal,
        load_incident_timeline,
        load_recovery_plan,
        load_recovery_verification,
        save_postmortem,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            timeline = load_incident_timeline(repo_root, incident_id)
        except (OSError, ValueError):
            timeline = None
        try:
            attribution = load_attribution(repo_root, incident_id)
        except (OSError, ValueError):
            attribution = None
        try:
            classification = load_failure_classification(repo_root, incident_id)
        except (OSError, ValueError):
            classification = None
        try:
            impact = load_impact(repo_root, incident_id)
        except (OSError, ValueError):
            impact = None
        try:
            recovery_plan = load_recovery_plan(repo_root, incident_id)
        except (OSError, ValueError):
            recovery_plan = None
        try:
            recovery_verification = load_recovery_verification(repo_root, incident_id)
        except (OSError, ValueError):
            recovery_verification = None
        text = generate_postmortem(
            signal,
            timeline=timeline,
            attribution=attribution,
            classification=classification,
            impact=impact,
            recovery_plan=recovery_plan,
            recovery_verification=recovery_verification,
        )
        path = save_postmortem(repo_root, signal.incident_id, text)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
    except (GitError, IncidentPostmortemError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate postmortem[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Incident postmortem draft written: {path}")


def _incident_postmortem_validate(path: Path) -> None:
    from codetrials.incident import (
        IncidentPostmortemError,
        load_postmortem_file,
        validate_postmortem_text,
    )

    try:
        validation = validate_postmortem_text(load_postmortem_file(path))
    except (IncidentPostmortemError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot validate postmortem[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not validation.valid:
        error_console.print("[bold red]Postmortem is invalid[/bold red]")
        for problem in validation.problems:
            error_console.print(f"- {problem}")
        raise typer.Exit(code=1)
    console.print("[bold green]Postmortem is valid.[/bold green]")


def _incident_postmortem_privacy_check(path: Path) -> None:
    from codetrials.incident import (
        IncidentPostmortemError,
        load_postmortem_file,
        privacy_check_postmortem,
    )

    try:
        problems = privacy_check_postmortem(load_postmortem_file(path))
    except (IncidentPostmortemError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot privacy-check postmortem[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if problems:
        error_console.print("[bold red]Postmortem privacy check failed[/bold red]")
        for problem in problems:
            error_console.print(f"- {problem}")
        raise typer.Exit(code=1)
    console.print("[bold green]Postmortem privacy check passed.[/bold green]")


@incident_app.command("followups")
def incident_followups(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'render'."),
    ] = "latest",
    followups_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using render."),
    ] = None,
    format_: Annotated[
        str,
        typer.Option("--format", help="Render format; markdown for v1.7."),
    ] = "markdown",
    out: Annotated[Path | None, typer.Option("--out", help="Output path.")] = None,
) -> None:
    """Generate or render incident follow-up tasks."""
    if incident_id == "render":
        _incident_followups_render(followups_incident_id or "latest", format_, out)
        return
    from codetrials.incident import (
        IncidentFollowupsError,
        followups_to_json,
        generate_followups,
        load_attribution,
        load_failure_classification,
        load_incident_signal,
        load_recovery_plan,
        load_recovery_verification,
        save_followups,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            classification = load_failure_classification(repo_root, incident_id)
        except (OSError, ValueError):
            classification = None
        try:
            recovery_plan = load_recovery_plan(repo_root, incident_id)
        except (OSError, ValueError):
            recovery_plan = None
        try:
            recovery_verification = load_recovery_verification(repo_root, incident_id)
        except (OSError, ValueError):
            recovery_verification = None
        try:
            attribution = load_attribution(repo_root, incident_id)
        except (OSError, ValueError):
            attribution = None
        followups = generate_followups(
            signal,
            classification=classification,
            recovery_plan=recovery_plan,
            recovery_verification=recovery_verification,
            attribution=attribution,
        )
        path = save_followups(repo_root, followups)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(followups_to_json(followups), encoding="utf-8")
    except (GitError, IncidentFollowupsError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate followups[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Generated {len(followups.tasks)} incident follow-up task(s): {path}")


def _incident_followups_render(incident_id: str, format_: str, out: Path | None) -> None:
    from codetrials.incident import (
        IncidentFollowupsError,
        load_followups,
        render_followups_markdown,
    )

    if out is None:
        error_console.print("[bold red]Cannot render followups[/bold red]\n--out is required")
        raise typer.Exit(code=2)
    if format_ != "markdown":
        error_console.print(
            "[bold red]Cannot render followups[/bold red]\n--format must be markdown"
        )
        raise typer.Exit(code=2)
    try:
        followups = load_followups(_repo_root(), incident_id)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_followups_markdown(followups), encoding="utf-8")
    except (GitError, IncidentFollowupsError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot render followups[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Rendered incident follow-ups to {out}.")


@incident_app.command("policy-update")
def incident_policy_update(
    incident_id: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'explain'/'apply'."),
    ] = "latest",
    policy_update_incident_id: Annotated[
        str | None,
        typer.Argument(help="Incident ID when using explain."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output policy-update-plan JSON path."),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Preview policy patch without writing application artifact.",
        ),
    ] = False,
    confirm: Annotated[
        bool,
        typer.Option("--confirm", help="Write managed policy patch application artifact."),
    ] = False,
) -> None:
    """Generate, explain, or safely apply an incident policy update plan."""
    if incident_id == "explain":
        _incident_policy_update_explain(policy_update_incident_id or "latest")
        return
    if incident_id == "apply":
        _incident_policy_update_apply(dry_run=dry_run, confirm=confirm)
        return
    from codetrials.incident import (
        IncidentPolicyUpdateError,
        build_policy_update_plan,
        load_failure_classification,
        load_followups,
        load_incident_signal,
        load_recovery_verification,
        policy_update_plan_to_json,
        save_policy_update_plan,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal(repo_root, incident_id)
        try:
            classification = load_failure_classification(repo_root, incident_id)
        except (OSError, ValueError):
            classification = None
        try:
            followups = load_followups(repo_root, incident_id)
        except (OSError, ValueError):
            followups = None
        try:
            recovery_verification = load_recovery_verification(repo_root, incident_id)
        except (OSError, ValueError):
            recovery_verification = None
        plan = build_policy_update_plan(
            signal,
            classification=classification,
            followups=followups,
            recovery_verification=recovery_verification,
        )
        path = save_policy_update_plan(repo_root, plan)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(policy_update_plan_to_json(plan), encoding="utf-8")
    except (GitError, IncidentPolicyUpdateError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate policy update plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Generated {len(plan.updates)} incident policy update(s): {path}")


def _incident_policy_update_explain(incident_id: str) -> None:
    from codetrials.incident import (
        IncidentPolicyUpdateError,
        explain_policy_update_plan,
        load_policy_update_plan,
    )

    try:
        plan = load_policy_update_plan(_repo_root(), incident_id)
    except (GitError, IncidentPolicyUpdateError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain policy update plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_policy_update_plan(plan))


def _incident_policy_update_apply(*, dry_run: bool, confirm: bool) -> None:
    from codetrials.incident import (
        IncidentPolicyUpdateError,
        apply_policy_update_plan,
        incident_latest_dir,
        load_policy_update_plan,
    )

    try:
        repo_root = _repo_root()
        plan = load_policy_update_plan(repo_root, "latest")
        artifact_path = incident_latest_dir(repo_root) / "policy-update-application.patch"
        result = apply_policy_update_plan(
            plan,
            confirm=confirm and not dry_run,
            artifact_path=artifact_path,
        )
    except (GitError, IncidentPolicyUpdateError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot apply policy update plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(result.patch_text)
    if result.applied:
        console.print(f"[bold green]Policy update artifact written:[/bold green] {artifact_path}")
    else:
        console.print("[yellow]Dry run only. Re-run with --confirm to write the artifact.[/yellow]")


@incident_app.command("proof")
def incident_proof(
    target: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'verify'/'explain'/'bundle'."),
    ] = "latest",
    proof_target: Annotated[
        str | None,
        typer.Argument(help="Proof path for verify/explain, or incident ID for bundle."),
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Output proof or ZIP path.")] = None,
) -> None:
    """Generate, verify, explain, or bundle an incident proof artifact."""
    if target == "verify":
        if proof_target is None:
            error_console.print(
                "[bold red]Cannot verify incident proof[/bold red]\npath is required"
            )
            raise typer.Exit(code=2)
        _incident_proof_verify(Path(proof_target))
        return
    if target == "explain":
        if proof_target is None:
            error_console.print(
                "[bold red]Cannot explain incident proof[/bold red]\npath is required"
            )
            raise typer.Exit(code=2)
        _incident_proof_explain(Path(proof_target))
        return
    if target == "bundle":
        _incident_proof_bundle(proof_target or "latest", out)
        return
    from codetrials.incident import (
        IncidentProofError,
        build_incident_proof,
        incident_proof_to_json,
        save_incident_proof,
    )

    try:
        repo_root = _repo_root()
        proof = build_incident_proof(repo_root, target)
        path = save_incident_proof(repo_root, proof)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(incident_proof_to_json(proof), encoding="utf-8")
    except (GitError, IncidentProofError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate incident proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Incident proof: {proof.proof_id} · {proof.decision} · {path}")
    if out is not None:
        console.print(f"Wrote incident proof JSON to {out}.")


def _incident_proof_verify(path: Path) -> None:
    from codetrials.incident import IncidentProofError, verify_incident_proof_file

    try:
        verification = verify_incident_proof_file(_repo_root(), path)
    except (GitError, IncidentProofError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot verify incident proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not verification.valid:
        error_console.print("[bold red]Incident proof is invalid[/bold red]")
        for error in verification.errors:
            error_console.print(f"- {error}")
        raise typer.Exit(code=1)
    console.print("[bold green]Incident proof verified.[/bold green]")


def _incident_proof_explain(path: Path) -> None:
    from codetrials.incident import (
        IncidentProofError,
        explain_incident_proof,
        load_incident_proof_file,
        verify_incident_proof,
    )

    try:
        proof = load_incident_proof_file(path)
        verification = verify_incident_proof(proof, repo_root=_repo_root())
    except (GitError, IncidentProofError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot explain incident proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_incident_proof(proof, verification))


def _incident_proof_bundle(incident_id: str, out: Path | None) -> None:
    from codetrials.incident import IncidentProofError, bundle_incident_proof

    if out is None:
        error_console.print("[bold red]Cannot bundle incident proof[/bold red]\n--out is required")
        raise typer.Exit(code=2)
    try:
        path = bundle_incident_proof(_repo_root(), incident_id, out)
    except (GitError, IncidentProofError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot bundle incident proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Incident proof bundle written: {path}")


@incident_app.command("evidence")
def incident_evidence(
    target: Annotated[
        str,
        typer.Argument(help="Incident ID/latest, or 'verify'/'explain'."),
    ] = "latest",
    bundle_target: Annotated[
        str | None,
        typer.Argument(help="Bundle path for verify/explain."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output incident evidence bundle ZIP path."),
    ] = None,
) -> None:
    """Build, verify, or explain a complete incident evidence bundle."""
    if target == "verify":
        if bundle_target is None:
            error_console.print(
                "[bold red]Cannot verify incident evidence bundle[/bold red]\npath is required"
            )
            raise typer.Exit(code=2)
        _incident_evidence_verify(Path(bundle_target))
        return
    if target == "explain":
        if bundle_target is None:
            error_console.print(
                "[bold red]Cannot explain incident evidence bundle[/bold red]\npath is required"
            )
            raise typer.Exit(code=2)
        _incident_evidence_explain(Path(bundle_target))
        return
    from codetrials.incident import IncidentEvidenceBundleError, build_incident_evidence_bundle

    if out is None:
        error_console.print(
            "[bold red]Cannot build incident evidence bundle[/bold red]\n--out is required"
        )
        raise typer.Exit(code=2)
    try:
        path = build_incident_evidence_bundle(_repo_root(), target, out)
    except (GitError, IncidentEvidenceBundleError, OSError, ValueError) as error:
        error_console.print(
            f"[bold red]Cannot build incident evidence bundle[/bold red]\n{error}"
        )
        raise typer.Exit(code=2) from error
    console.print(f"Incident evidence bundle written: {path}")


def _incident_evidence_verify(path: Path) -> None:
    from codetrials.incident import IncidentEvidenceBundleError, verify_incident_evidence_bundle

    try:
        verification = verify_incident_evidence_bundle(path)
    except (IncidentEvidenceBundleError, OSError, ValueError) as error:
        error_console.print(
            f"[bold red]Cannot verify incident evidence bundle[/bold red]\n{error}"
        )
        raise typer.Exit(code=2) from error
    if not verification.verified:
        error_console.print("[bold red]Incident evidence bundle is invalid[/bold red]")
        for problem in verification.problems:
            error_console.print(f"- {problem}")
        raise typer.Exit(code=1)
    console.print(
        "[bold green]Incident evidence bundle verified.[/bold green] "
        f"{verification.members_checked} member(s) checked."
    )


def _incident_evidence_explain(path: Path) -> None:
    from codetrials.incident import IncidentEvidenceBundleError, explain_incident_evidence_bundle

    try:
        explanation = explain_incident_evidence_bundle(path)
    except (IncidentEvidenceBundleError, OSError, ValueError) as error:
        error_console.print(
            f"[bold red]Cannot explain incident evidence bundle[/bold red]\n{error}"
        )
        raise typer.Exit(code=2) from error
    console.print(explanation)


@incident_app.command("report")
def incident_report(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")] = "latest",
    out: Annotated[Path | None, typer.Option("--out", help="Output report path.")] = None,
    format_: Annotated[str, typer.Option("--format", help="html|markdown.")] = "html",
) -> None:
    """Generate a human-readable incident forensics report."""
    from codetrials.incident import IncidentReportError, write_incident_report

    if out is None:
        suffix = "md" if format_ == "markdown" else "html"
        out = Path(f"incident-forensics-report.{suffix}")
    try:
        path = write_incident_report(_repo_root(), incident_id, out, format_=format_)
    except (GitError, IncidentReportError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate incident report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Incident report written: {path}")


@incident_app.command("pr-comment")
def incident_pr_comment(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")] = "latest",
    out: Annotated[Path | None, typer.Option("--out", help="Output Markdown path.")] = None,
) -> None:
    """Generate a GitHub PR comment for an incident."""
    from codetrials.incident import IncidentGitHubArtifactError, render_incident_pr_comment
    from codetrials.incident.store import incident_latest_dir

    try:
        repo_root = _repo_root()
        text = render_incident_pr_comment(repo_root, incident_id)
        path = out or incident_latest_dir(repo_root) / "pr-comment.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except (GitError, IncidentGitHubArtifactError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate incident PR comment[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Incident PR comment written: {path}")


@incident_app.command("pr-check")
def incident_pr_check(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")] = "latest",
    out: Annotated[Path | None, typer.Option("--out", help="Output JSON path.")] = None,
) -> None:
    """Generate a GitHub check-run payload for an incident."""
    from codetrials.incident import (
        IncidentGitHubArtifactError,
        build_incident_pr_check,
        incident_pr_check_to_json,
    )
    from codetrials.incident.store import incident_latest_dir

    try:
        repo_root = _repo_root()
        payload = build_incident_pr_check(repo_root, incident_id)
        path = out or incident_latest_dir(repo_root) / "pr-check.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(incident_pr_check_to_json(payload), encoding="utf-8")
    except (GitError, IncidentGitHubArtifactError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot generate incident PR check[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Incident PR check written: {path}")


@incident_app.command("issue-create")
def incident_issue_create(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")] = "latest",
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Print the issue draft.")] = False,
    confirm: Annotated[
        bool,
        typer.Option("--confirm", help="Write the managed local issue draft artifact."),
    ] = False,
) -> None:
    """Create a local GitHub issue draft; no GitHub API call is made."""
    from codetrials.incident import (
        IncidentGitHubArtifactError,
        build_incident_issue_draft,
        issue_draft_to_json,
    )

    if dry_run and confirm:
        error_console.print(
            "[bold red]Cannot create incident issue draft[/bold red]\n"
            "choose only one of --dry-run or --confirm"
        )
        raise typer.Exit(code=2)
    if not dry_run and not confirm:
        error_console.print(
            "[bold red]Cannot create incident issue draft[/bold red]\n"
            "--dry-run or --confirm is required"
        )
        raise typer.Exit(code=2)
    try:
        draft = build_incident_issue_draft(_repo_root(), incident_id, confirm=confirm)
    except (GitError, IncidentGitHubArtifactError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot create incident issue draft[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if dry_run:
        console.print(issue_draft_to_json(draft))
        console.print("[yellow]Dry run only. Re-run with --confirm to write the draft.[/yellow]")
    else:
        console.print(f"Incident issue draft written: {draft.artifact_path}")


@incident_signals_app.command("validate")
def incident_signals_validate(
    incident_json: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, resolve_path=True),
    ],
) -> None:
    """Validate and save a privacy-safe incident signal JSON file."""
    from codetrials.incident import (
        IncidentSignalError,
        load_incident_signal_file,
        save_incident_signal,
    )

    try:
        repo_root = _repo_root()
        signal = load_incident_signal_file(incident_json)
        path = save_incident_signal(repo_root, signal)
    except (GitError, IncidentSignalError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Invalid incident signal[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(
        "[bold green]Incident signal is valid.[/bold green] "
        f"{signal.incident_id} · {signal.severity} · {signal.status}"
    )
    console.print(f"Saved sanitized signal to {path}.")


@incident_signals_app.command("show")
def incident_signals_show(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")],
) -> None:
    """Show a saved privacy-safe incident signal."""
    from codetrials.incident import IncidentSignalError, load_incident_signal

    try:
        signal = load_incident_signal(_repo_root(), incident_id)
    except (GitError, IncidentSignalError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot show incident signal[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title=f"Incident signal: {signal.incident_id}")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("source", signal.source)
    table.add_row("status", signal.status)
    table.add_row("severity", signal.severity)
    table.add_row("started_at", signal.started_at)
    table.add_row("detected_at", signal.detected_at)
    table.add_row("resolved_at", signal.resolved_at or "")
    table.add_row("services", ", ".join(signal.affected_service_categories))
    table.add_row("signals", ", ".join(signal.signal_categories))
    table.add_row("telemetry", ", ".join(signal.telemetry_buckets))
    table.add_row("summary", signal.public_safe_summary)
    table.add_row("raw_private_ref", signal.raw_private_ref or "")
    console.print(table)


@incident_signals_app.command("export")
def incident_signals_export(
    incident_id: Annotated[str, typer.Argument(help="Incident ID or latest.")],
    out: Annotated[Path, typer.Option("--out", help="Output JSON path.")],
) -> None:
    """Export a saved privacy-safe incident signal JSON file."""
    from codetrials.incident import (
        IncidentSignalError,
        incident_signal_to_json,
        load_incident_signal,
    )

    try:
        signal = load_incident_signal(_repo_root(), incident_id)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(incident_signal_to_json(signal), encoding="utf-8")
    except (GitError, IncidentSignalError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Cannot export incident signal[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Exported incident signal {signal.incident_id} to {out}.")


# --- Intelligence Network: contribution schema and privacy ----------------


@intelligence_app.command("preview")
def intelligence_preview(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    include: Annotated[
        str | None,
        typer.Option("--include", help="context-firewall|incident"),
    ] = None,
) -> None:
    """Show the exact anonymized aggregate payload that could be contributed."""
    import json as _json

    from codetrials.intelligence import ContributionError, build_contributions, write_preview

    try:
        repo_root = _repo_root()
        bundle = build_contributions(_history_repository())
        path = write_preview(repo_root, bundle)
    except (ContributionError, GitError) as error:
        error_console.print(f"[bold red]Cannot preview[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    payload = bundle.to_payload()
    if include == "context-firewall":
        from codetrials.context_firewall.intelligence_link import context_contribution_buckets
        from codetrials.context_firewall.store import latest_session_id

        session_id = latest_session_id(repo_root)
        if session_id is not None:
            payload["context_firewall"] = context_contribution_buckets(repo_root, session_id)
    if include == "incident":
        from codetrials.incident.intelligence import incident_preview_payload

        payload["incident"] = incident_preview_payload(repo_root, target)
    console.print("[bold]Exact anonymized payload (aggregate buckets only):[/bold]")
    console.print(_json.dumps(payload, indent=2))
    console.print(f"[dim]Wrote preview to {path}.[/dim]")
    console.print("[dim]No source, diffs, prompts, paths, names, or secrets are included.[/dim]")


@intelligence_app.command("validate")
def intelligence_validate(
    payload_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Validate a contribution payload against the privacy-safe schema."""
    import json as _json

    from codetrials.intelligence.schema import validate_contribution

    raw = cast("object", _json.loads(payload_file.read_text(encoding="utf-8")))
    items: list[object] = []
    if isinstance(raw, list):
        items = cast("list[object]", raw)
    elif isinstance(raw, dict):
        contributions = cast("dict[str, object]", raw).get("contributions")
        items = (
            cast("list[object]", contributions)
            if isinstance(contributions, list)
            else [cast("object", raw)]
        )
    problems: list[str] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            problems.append(f"[{index}] not an object")
            continue
        for problem in validate_contribution(cast("dict[str, object]", item)):
            problems.append(f"[{index}] {problem}")
    if problems:
        error_console.print("[bold red]Invalid contribution payload:[/bold red]")
        for problem in problems:
            error_console.print(f"  - {problem}")
        raise typer.Exit(code=1)
    console.print(f"[green]Valid[/green] — {len(items)} contribution(s) passed schema checks.")


@intelligence_app.command("contribute")
def intelligence_contribute(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    consent: Annotated[bool, typer.Option("--consent", help="Explicit consent to contribute.")]
    = False,
) -> None:
    """Contribute privacy-safe aggregates (requires explicit consent)."""
    from codetrials.intelligence import (
        ContributionError,
        build_contributions,
        is_opted_in,
        set_consent,
        write_preview,
    )

    try:
        repo_root = _repo_root()
        bundle = build_contributions(_history_repository())
        write_preview(repo_root, bundle)
        if consent:
            set_consent(repo_root, True)
        opted = is_opted_in(repo_root)
    except (ContributionError, GitError) as error:
        error_console.print(f"[bold red]Cannot contribute[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Built {len(bundle.contributions)} anonymized contribution(s).")
    if not opted:
        console.print("[yellow]No consent recorded. Re-run with --consent.[/yellow]")
        return
    console.print("[green]Consent recorded.[/green] Aggregates are local-first; nothing leaves "
                  "your machine until an explicit ingestion endpoint is configured.")


@intelligence_app.command("revoke")
def intelligence_revoke() -> None:
    """Revoke Intelligence Network contribution consent."""
    from codetrials.intelligence import set_consent

    try:
        set_consent(_repo_root(), False)
    except GitError as error:
        error_console.print(f"[bold red]Cannot revoke[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print("Intelligence contribution consent revoked. Future contributions disabled.")


@intelligence_app.command("status")
def intelligence_status() -> None:
    """Show contribution consent and status."""
    from codetrials.intelligence import contribution_status

    try:
        status = contribution_status(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print("[bold]Intelligence Network status[/bold]")
    console.print(f"  consent: {status['consent']}")
    console.print(f"  preview exists: {status['preview_exists']}")
    console.print(f"  contributions made: {status['contributions_made']}")
    console.print(f"  local-only mode: {status['local_only']}")


# --- Intelligence Network: ingestion service ------------------------------


@intelligence_app.command("serve")
def intelligence_serve(
    host: Annotated[str, typer.Option("--host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port")] = 8900,
    db: Annotated[Path | None, typer.Option("--db", help="Ingestion store path.")] = None,
) -> None:
    """Run the local/self-hosted Intelligence ingestion API (no public cloud)."""
    import uvicorn

    from codetrials.intelligence.api import create_intelligence_api

    try:
        db_path = db or (_repo_root() / ".codetrials" / "intelligence" / "ingest.db")
    except GitError as error:
        error_console.print(f"[bold red]Cannot start service[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Serving Intelligence ingestion on http://{host}:{port} (store: {db_path})")
    uvicorn.run(create_intelligence_api(db_path), host=host, port=port)


@intelligence_app.command("ingest")
def intelligence_ingest(
    payload_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    db: Annotated[Path | None, typer.Option("--db")] = None,
    org_id: Annotated[str, typer.Option("--org-id")] = "local",
) -> None:
    """Ingest a contribution payload into the local store and print a signed receipt."""
    import json as _json

    from codetrials.intelligence.ingestion import IngestionError, IntelligenceStore

    try:
        db_path = db or (_repo_root() / ".codetrials" / "intelligence" / "ingest.db")
    except GitError as error:
        error_console.print(f"[bold red]Cannot ingest[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    store = IntelligenceStore(db_path)
    raw = cast("object", _json.loads(payload_file.read_text(encoding="utf-8")))
    if not isinstance(raw, dict):
        error_console.print("[bold red]Payload must be an object.[/bold red]")
        raise typer.Exit(code=1)
    payload = cast("dict[str, object]", raw)
    try:
        if "contributions" in payload:
            receipts = store.ingest_bundle(payload, org_id=org_id)
            console.print(f"[green]Accepted {len(receipts)} contribution(s).[/green]")
        else:
            receipt = store.ingest(payload, org_id=org_id)
            console.print("[green]Accepted.[/green]")
            console.print(_json.dumps(receipt.to_dict(), indent=2))
    except IngestionError as error:
        error_console.print(f"[bold red]Rejected[/bold red]\n{error}")
        raise typer.Exit(code=1) from error


# --- Intelligence Network: fingerprints and advisories --------------------


def _intelligence_store_path() -> Path:
    return _repo_root() / ".codetrials" / "intelligence" / "ingest.db"


@intelligence_fingerprints_app.command("build")
def intelligence_fingerprints_build(
    min_observations: Annotated[int, typer.Option("--min-observations")] = 5,
) -> None:
    """Build failure fingerprints from ingested aggregate contributions."""
    from codetrials.intelligence import build_fingerprints, save_fingerprints
    from codetrials.intelligence.ingestion import IntelligenceStore

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build fingerprints[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    store = IntelligenceStore(_intelligence_store_path())
    fingerprints = build_fingerprints(store, min_observations=min_observations)
    save_fingerprints(repo_root, fingerprints)
    console.print(f"Built {len(fingerprints)} fingerprint(s) "
                  f"(min cohort {min_observations}).")
    for fp in fingerprints:
        console.print(f"  - {fp.fingerprint_id}: {fp.observation_count} obs, "
                      f"{fp.confidence} confidence")


@intelligence_fingerprints_app.command("list")
def intelligence_fingerprints_list() -> None:
    """List built failure fingerprints."""
    from codetrials.intelligence import load_fingerprints

    try:
        fingerprints = load_fingerprints(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not fingerprints:
        console.print("No fingerprints yet. Run `intelligence fingerprints build`.")
        return
    table = Table(title="Failure fingerprints")
    for column in ("ID", "Severity", "Confidence", "Observations"):
        table.add_column(column)
    for fp in fingerprints:
        table.add_row(fp.fingerprint_id, fp.severity, fp.confidence, str(fp.observation_count))
    console.print(table)


@intelligence_fingerprints_app.command("show")
def intelligence_fingerprints_show(
    fingerprint_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one failure fingerprint."""
    import json as _json

    from codetrials.intelligence import load_fingerprints

    try:
        fingerprints = load_fingerprints(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    match = next((f for f in fingerprints if f.fingerprint_id == fingerprint_id), None)
    if match is None:
        error_console.print(f"[bold red]No such fingerprint:[/bold red] {fingerprint_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(match.to_dict(), indent=2))


@intelligence_advisories_app.command("build")
def intelligence_advisories_build(
    from_source: Annotated[
        str | None,
        typer.Option("--from", help="context-attacks|incidents"),
    ] = None,
) -> None:
    """Build signed advisories (seed catalog plus locally derived)."""
    from codetrials.intelligence import build_advisories, load_fingerprints, save_advisories

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build advisories[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    advisories = build_advisories(load_fingerprints(repo_root))
    if from_source == "context-attacks":
        from codetrials.context_firewall.attacks import run_all_attacks
        from codetrials.context_firewall.intelligence_link import build_context_advisories

        advisories = [*advisories, *build_context_advisories(run_all_attacks())]
    if from_source in {"incident", "incidents"}:
        from codetrials.incident.intelligence import build_incident_advisories

        advisories = [*advisories, *build_incident_advisories(repo_root)]
    save_advisories(repo_root, advisories)
    console.print(f"Built {len(advisories)} signed advisory(ies).")


@intelligence_advisories_app.command("list")
def intelligence_advisories_list() -> None:
    """List available advisories."""
    from codetrials.intelligence import load_advisories

    try:
        advisories = load_advisories(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="CodeTrials advisories")
    for column in ("ID", "Severity", "Confidence", "Title"):
        table.add_column(column)
    for advisory in advisories:
        table.add_row(advisory.id, advisory.severity, advisory.confidence, advisory.title)
    console.print(table)


@intelligence_advisories_app.command("show")
def intelligence_advisories_show(
    advisory_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one advisory in YAML form."""
    from codetrials.intelligence import get_advisory
    from codetrials.intelligence.advisories import advisory_yaml

    try:
        advisory = get_advisory(_repo_root(), advisory_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if advisory is None:
        error_console.print(f"[bold red]No such advisory:[/bold red] {advisory_id}")
        raise typer.Exit(code=1)
    console.print(advisory_yaml(advisory))


@intelligence_advisories_app.command("verify")
def intelligence_advisories_verify(
    advisory_id: Annotated[str, typer.Argument()],
) -> None:
    """Verify an advisory's signature."""
    from codetrials.intelligence import get_advisory, verify_advisory

    try:
        advisory = get_advisory(_repo_root(), advisory_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if advisory is None:
        error_console.print(f"[bold red]No such advisory:[/bold red] {advisory_id}")
        raise typer.Exit(code=1)
    if verify_advisory(advisory):
        console.print(f"[green]Verified[/green] — {advisory_id} signature is valid.")
    else:
        error_console.print(f"[bold red]INVALID[/bold red] — {advisory_id} failed verification.")
        raise typer.Exit(code=1)


# --- Intelligence Network: signed update feed and packs -------------------


@intelligence_app.command("update")
def intelligence_update(
    source: Annotated[Path | None, typer.Option("--source", help="Feed file or directory.")]
    = None,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Show updates without writing.")]
    = False,
) -> None:
    """Fetch the signed intelligence feed and report verified updates."""
    from codetrials.intelligence import (
        FeedError,
        build_feed,
        diff_feed,
        installed_packs,
        load_advisories,
        load_feed,
        write_feed,
    )

    try:
        repo_root = _repo_root()
        feed = load_feed(source) if source is not None else build_feed(repo_root)
    except (FeedError, GitError) as error:
        error_console.print(f"[bold red]Cannot update[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    known_advisories = {a.id for a in load_advisories(repo_root)}
    known_packs = set(installed_packs(repo_root))
    result = diff_feed(feed, known_advisories=known_advisories, known_packs=known_packs)
    if not result.verified:
        error_console.print("[bold red]Feed signature problems:[/bold red]")
        for problem in result.problems:
            error_console.print(f"  - {problem}")
        raise typer.Exit(code=1)
    console.print(f"[green]Feed verified[/green] — {len(feed.advisories)} advisory(ies), "
                  f"{len(feed.packs)} pack(s).")
    console.print(f"New advisories: {', '.join(result.new_advisories) or 'none'}")
    console.print(f"New packs: {', '.join(result.new_packs) or 'none'}")
    if not dry_run:
        path = write_feed(
            repo_root / ".codetrials" / "intelligence" / "feed.json", feed
        )
        console.print(f"[dim]Wrote feed to {path}.[/dim]")


@intelligence_packs_app.command("list")
def intelligence_packs_list(
    source: Annotated[Path | None, typer.Option("--source")] = None,
    pack_type: Annotated[
        str | None,
        typer.Option("--type", help="e.g. context-firewall|incident"),
    ]
    = None,
) -> None:
    """List available signed packs."""
    from codetrials.intelligence import FeedError, build_feed, installed_packs, load_feed

    try:
        repo_root = _repo_root()
        feed = load_feed(source) if source is not None else build_feed(repo_root)
    except (FeedError, GitError) as error:
        error_console.print(f"[bold red]Cannot list packs[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    applied = set(installed_packs(repo_root))
    packs = feed.packs
    if pack_type == "context-firewall":
        packs = tuple(p for p in packs if any(a.startswith("CTX-") for a in p.advisory_ids))
    if pack_type == "incident":
        from codetrials.incident.intelligence import (
            build_incident_advisories,
            build_incident_policy_packs,
        )

        packs = tuple(build_incident_policy_packs(build_incident_advisories(repo_root)))
    table = Table(title="Intelligence packs")
    for column in ("Pack ID", "Version", "Advisories", "Applied"):
        table.add_column(column)
    for pack in packs:
        table.add_row(pack.pack_id, pack.version, ", ".join(pack.advisory_ids),
                      "yes" if pack.pack_id in applied else "no")
    console.print(table)


@intelligence_packs_app.command("verify")
def intelligence_packs_verify(
    source: Annotated[Path | None, typer.Option("--source")] = None,
) -> None:
    """Verify all pack and advisory signatures in the feed."""
    from codetrials.intelligence import FeedError, build_feed, load_feed, verify_feed

    try:
        feed = load_feed(source) if source is not None else build_feed(_repo_root())
    except (FeedError, GitError) as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    problems = verify_feed(feed)
    if problems:
        error_console.print("[bold red]Signature problems:[/bold red]")
        for problem in problems:
            error_console.print(f"  - {problem}")
        raise typer.Exit(code=1)
    console.print(f"[green]All signatures valid[/green] — {len(feed.advisories)} advisory(ies), "
                  f"{len(feed.packs)} pack(s).")


@intelligence_app.command("apply")
def intelligence_apply(
    pack: Annotated[str, typer.Option("--pack", help="Pack ID to apply.")],
    source: Annotated[Path | None, typer.Option("--source")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Preview changes only.")] = False,
    confirm: Annotated[bool, typer.Option("--confirm", help="Actually apply the pack.")] = False,
) -> None:
    """Apply a signed pack (dry-run by default; --confirm to write, backs up first)."""
    from codetrials.intelligence import (
        FeedError,
        PackError,
        apply_pack,
        build_feed,
        get_pack,
        load_feed,
    )

    try:
        repo_root = _repo_root()
        feed = load_feed(source) if source is not None else build_feed(repo_root)
    except (FeedError, GitError) as error:
        error_console.print(f"[bold red]Cannot apply[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    target = get_pack(feed, pack)
    if target is None and pack == "ai-change-regression-2026-07":
        from codetrials.incident.intelligence import (
            build_incident_advisories,
            build_incident_policy_packs,
        )

        target = next(
            iter(build_incident_policy_packs(build_incident_advisories(repo_root))),
            None,
        )
    if target is None:
        error_console.print(f"[bold red]No such pack:[/bold red] {pack}")
        raise typer.Exit(code=1)
    do_apply = confirm and not dry_run
    try:
        result = apply_pack(repo_root, target, dry_run=not do_apply)
    except PackError as error:
        error_console.print(f"[bold red]Cannot apply[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"[bold]Pack {pack}[/bold] ({'applied' if do_apply else 'dry-run'}):")
    for change in result.changes:
        console.print(f"  - {change.action}: {change.path}")
    if not do_apply:
        console.print("[dim]No files written. Re-run with --confirm to apply.[/dim]")
    else:
        console.print(f"[green]Applied.[/green] Backups in {result.backup_dir}. "
                      "Roll back with `intelligence rollback`.")


@intelligence_app.command("rollback")
def intelligence_rollback(
    pack: Annotated[str, typer.Option("--pack", help="Pack ID to roll back.")],
) -> None:
    """Roll back an applied pack (restores backups, removes created files)."""
    from codetrials.intelligence import PackError, rollback_pack

    try:
        restored = rollback_pack(_repo_root(), pack)
    except (PackError, GitError) as error:
        error_console.print(f"[bold red]Cannot roll back[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"[green]Rolled back {pack}[/green] — {len(restored)} file(s) restored/removed.")


# --- Intelligence Network: simulation and mitigation ----------------------


@intelligence_app.command("simulate")
def intelligence_simulate(
    pack: Annotated[str, typer.Option("--pack", help="Pack ID to simulate.")],
    history: Annotated[str, typer.Option("--history", help="Window, e.g. 90d.")] = "90d",
    source: Annotated[Path | None, typer.Option("--source")] = None,
) -> None:
    """Estimate a pack's impact against local history (no network, conservative)."""
    from codetrials.intelligence import (
        FeedError,
        build_feed,
        get_pack,
        load_feed,
        simulate_pack,
        simulation_summary,
    )

    try:
        repo_root = _repo_root()
        feed = load_feed(source) if source is not None else build_feed(repo_root)
    except (FeedError, GitError) as error:
        error_console.print(f"[bold red]Cannot simulate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    target = get_pack(feed, pack)
    if target is None:
        error_console.print(f"[bold red]No such pack:[/bold red] {pack}")
        raise typer.Exit(code=1)
    result = simulate_pack(_history_repository(), target, window=history)
    console.print(simulation_summary(result))


@mitigate_app.command("latest")
def mitigate_latest() -> None:
    """Suggest a mitigation for the most recent local security finding."""
    from codetrials.intelligence import mitigation_for_finding, mitigation_markdown

    history = _history_repository()
    latest = history.get_latest_agent_run()
    category = "ci_weakening"
    if latest is not None:
        findings = history.list_findings(latest.id)
        if findings:
            category = findings[0].category
    console.print(mitigation_markdown(mitigation_for_finding(category)))


@mitigate_app.command("advisory")
def mitigate_advisory(
    advisory_id: Annotated[str, typer.Argument()],
    confirm: Annotated[bool, typer.Option("--confirm", help="Write the policy patch.")] = False,
) -> None:
    """Suggest (and optionally apply) a mitigation for an advisory."""
    from codetrials.intelligence import (
        apply_mitigation,
        get_advisory,
        mitigation_for_advisory,
        mitigation_markdown,
    )

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot mitigate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    advisory = get_advisory(repo_root, advisory_id)
    if advisory is None:
        error_console.print(f"[bold red]No such advisory:[/bold red] {advisory_id}")
        raise typer.Exit(code=1)
    mitigation = mitigation_for_advisory(advisory)
    console.print(mitigation_markdown(mitigation))
    if confirm:
        path = apply_mitigation(repo_root, mitigation, confirm=True)
        console.print(f"[green]Applied[/green] policy patch to {path}.")
    else:
        console.print("[dim]Not applied. Re-run with --confirm to write the policy patch.[/dim]")


@mitigate_app.command("finding")
def mitigate_finding(
    finding_category: Annotated[str, typer.Argument()],
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    """Suggest (and optionally apply) a mitigation for a finding category."""
    from codetrials.intelligence import (
        apply_mitigation,
        mitigation_for_finding,
        mitigation_markdown,
    )

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot mitigate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    mitigation = mitigation_for_finding(finding_category)
    console.print(mitigation_markdown(mitigation))
    if confirm:
        path = apply_mitigation(repo_root, mitigation, confirm=True)
        console.print(f"[green]Applied[/green] policy patch to {path}.")
    else:
        console.print("[dim]Not applied. Re-run with --confirm to write the policy patch.[/dim]")


# --- Intelligence Network: agent drift and releases -----------------------


@intelligence_drift_app.command("build")
def intelligence_drift_build(
    min_observations: Annotated[int, typer.Option("--min-observations")] = 5,
) -> None:
    """Compute agent drift from ingested aggregate contributions."""
    from codetrials.intelligence import build_drift
    from codetrials.intelligence.ingestion import IntelligenceStore

    try:
        store = IntelligenceStore(_intelligence_store_path())
    except GitError as error:
        error_console.print(f"[bold red]Cannot build drift[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    drifts = build_drift(store, min_observations=min_observations)
    console.print(f"Computed drift for {len(drifts)} agent categor(ies).")
    for drift in drifts:
        console.print(f"  - {drift.agent_category}: rising "
                      f"{', '.join(drift.rising_dimensions) or 'none'}")


@intelligence_drift_app.command("report")
def intelligence_drift_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Report rising/falling agent risk patterns."""
    from codetrials.intelligence import build_drift, drift_report_markdown
    from codetrials.intelligence.ingestion import IntelligenceStore

    try:
        store = IntelligenceStore(_intelligence_store_path())
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = drift_report_markdown(build_drift(store))
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote drift report to {out}.")
    else:
        console.print(text)


@intelligence_drift_app.command("show")
def intelligence_drift_show(
    agent_category: Annotated[str, typer.Argument()],
) -> None:
    """Show drift dimensions for one agent category."""
    import json as _json

    from codetrials.intelligence import build_drift
    from codetrials.intelligence.ingestion import IntelligenceStore

    try:
        store = IntelligenceStore(_intelligence_store_path())
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    match = next((d for d in build_drift(store) if d.agent_category == agent_category), None)
    if match is None:
        error_console.print(f"[bold red]No drift for:[/bold red] {agent_category}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(match.to_dict(), indent=2))


@agent_releases_app.command("detect")
def agent_releases_detect() -> None:
    """Detect distinct agent versions observed in local runtime sessions."""
    from codetrials.intelligence import detect_releases

    releases = detect_releases(_history_repository())
    console.print(f"Detected {len(releases)} agent version(s).")
    for release in releases:
        console.print(f"  - {release.agent_name} @ {release.version}: "
                      f"{release.sessions} session(s)")


@agent_releases_app.command("report")
def agent_releases_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Report observed agent versions."""
    from codetrials.intelligence import detect_releases, releases_report_markdown

    text = releases_report_markdown(detect_releases(_history_repository()))
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote release report to {out}.")
    else:
        console.print(text)


@agent_releases_app.command("compare")
def agent_releases_compare(
    old: Annotated[str, typer.Argument(help="agent@version")],
    new: Annotated[str, typer.Argument(help="agent@version")],
) -> None:
    """Compare two agent versions conservatively (agent@old vs agent@new)."""
    import json as _json

    from codetrials.intelligence import compare_releases

    def _split(ref: str) -> tuple[str, str]:
        if "@" in ref:
            name, version = ref.split("@", 1)
            return name, version
        return ref, "unspecified"

    old_name, old_version = _split(old)
    new_name, new_version = _split(new)
    if old_name != new_name:
        error_console.print("[bold red]Both refs must be the same agent.[/bold red]")
        raise typer.Exit(code=1)
    result = compare_releases(_history_repository(), old_name, old_version, new_version)
    console.print(_json.dumps(result.to_dict(), indent=2))
    console.print(f"[dim]{result.note}[/dim]")


# --- Intelligence Network: benchmark farm and certifications --------------


@farm_app.command("init")
def farm_init_command() -> None:
    """Initialize the local benchmark farm."""
    from codetrials.intelligence import farm_init

    try:
        directory = farm_init(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot init farm[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Initialized benchmark farm at {directory}.")


@farm_app.command("schedule")
def farm_schedule(
    action: Annotated[str, typer.Argument(help="create")],
    benchmark: Annotated[str, typer.Option("--benchmark")] = "2026-ai-agent-trust",
    cadence: Annotated[str, typer.Option("--cadence")] = "weekly",
    cost_limit: Annotated[float, typer.Option("--cost-limit")] = 0.0,
    mode: Annotated[str, typer.Option("--mode")] = "private",
) -> None:
    """Create a benchmark schedule."""
    from codetrials.intelligence import FarmError, create_schedule

    if action != "create":
        error_console.print("Only `create` is supported.")
        raise typer.Exit(code=1)
    try:
        schedule = create_schedule(
            _repo_root(), benchmark=benchmark, cadence=cadence, cost_limit_usd=cost_limit,
            mode=mode,
        )
    except (FarmError, GitError) as error:
        error_console.print(f"[bold red]Cannot create schedule[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"Created schedule {schedule.schedule_id}: {schedule.benchmark} "
                  f"({schedule.cadence}, {schedule.mode}).")


@farm_app.command("run")
def farm_run(
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """Run scheduled benchmarks (summarizes local history into signed results)."""
    from codetrials.intelligence import FarmError, create_schedule, run_farm
    from codetrials.intelligence.farm import load_schedules

    try:
        repo_root = _repo_root()
        if not load_schedules(repo_root):
            create_schedule(repo_root, benchmark="2026-ai-agent-trust", cadence="weekly")
            console.print("[dim]No schedule found; created a default weekly schedule.[/dim]")
        runs = run_farm(repo_root, _history_repository(), dry_run=dry_run)
    except (FarmError, GitError) as error:
        error_console.print(f"[bold red]Cannot run farm[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"Produced {len(runs)} benchmark result(s)"
                  f"{' (dry-run)' if dry_run else ''}.")
    for run in runs:
        flag = "within" if run.within_cost_limit else "OVER"
        console.print(f"  - {run.benchmark}: {run.suite_runs_summarized} suite run(s), "
                      f"${run.estimated_cost_usd} ({flag} limit)")


@farm_app.command("status")
def farm_status_command() -> None:
    """Show benchmark farm status."""
    from codetrials.intelligence import farm_status

    try:
        status = farm_status(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Schedules: {status['schedules']} · Runs: {status['runs']} · "
                  f"Initialized: {status['initialized']}")


@farm_app.command("report")
def farm_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Report benchmark farm schedules and signed runs."""
    from codetrials.intelligence import farm_report_markdown

    try:
        text = farm_report_markdown(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote farm report to {out}.")
    else:
        console.print(text)


@certify_app.command("agent")
def certify_agent_command(
    agent_name: Annotated[str, typer.Argument()],
    scope: Annotated[str, typer.Option("--scope")] = "repo",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Certify an agent for a scope (CT-A..CT-F) from local data."""
    from codetrials.intelligence import certification_html, certification_to_json, certify_agent

    cert = certify_agent(_history_repository(), agent_name, scope=scope)
    console.print(f"[bold]{cert.agent_name}[/bold]: {cert.level} — {cert.level_meaning}")
    console.print(f"Scope {cert.scope} · {cert.evaluations} evaluation(s) · "
                  f"trust {cert.trust_rate} · confidence {cert.confidence}")
    if out is not None:
        if out.suffix == ".json":
            out.write_text(certification_to_json(cert), encoding="utf-8")
        else:
            out.write_text(certification_html(cert), encoding="utf-8")
        console.print(f"Wrote certification to {out}.")
    # Always write the JSON next to the html output for `certify verify`.
    json_path = (out.with_suffix(".json") if out is not None
                 else _repo_root() / "cert.json")
    json_path.write_text(certification_to_json(cert), encoding="utf-8")


@certify_app.command("verify")
def certify_verify(
    cert_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Verify a certification's signature."""
    from codetrials.intelligence import load_certification, verify_certification

    cert = load_certification(cert_file)
    if verify_certification(cert):
        console.print(f"[green]Verified[/green] — {cert.agent_name} {cert.level} "
                      f"(scope {cert.scope}).")
    else:
        error_console.print("[bold red]INVALID[/bold red] — certification failed verification.")
        raise typer.Exit(code=1)


@certify_app.command("publish")
def certify_publish(
    cert_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    dry_run: Annotated[bool, typer.Option("--dry-run")] = True,
) -> None:
    """Publish a certification (dry-run by default)."""
    from codetrials.intelligence import (
        CertificationError,
        load_certification,
        publish_certification,
    )

    cert = load_certification(cert_file)
    try:
        message = publish_certification(cert, dry_run=dry_run)
    except CertificationError as error:
        error_console.print(f"[bold red]Cannot publish[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(message)


# --- Intelligence Network: policy optimizer and feedback ------------------


@policy_app.command("optimize")
def policy_optimize(
    history: Annotated[str, typer.Option("--history", help="Window hint, e.g. 90d.")] = "90d",
    objective: Annotated[str, typer.Option("--objective")] = "reduce-approvals",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Suggest policy changes for an objective (never auto-applied)."""
    from codetrials.intelligence import optimization_markdown, optimize_policy

    try:
        optimization = optimize_policy(_repo_root(), objective=objective)
    except (ValueError, GitError) as error:
        error_console.print(f"[bold red]Cannot optimize[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    text = optimization_markdown(optimization)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote optimization to {out}.")
    else:
        console.print(text)
    console.print("[dim]Suggestions only — nothing was applied.[/dim]")


@feedback_app.command("label")
def feedback_label(
    target_id: Annotated[str, typer.Argument()],
    label: Annotated[str, typer.Option("--label")],
    target_type: Annotated[str, typer.Option("--type")] = "finding",
    category: Annotated[str, typer.Option("--category")] = "unknown",
) -> None:
    """Label a finding or approval (feeds the policy optimizer)."""
    from codetrials.intelligence import record_label
    from codetrials.intelligence.feedback import FeedbackError

    try:
        entry = record_label(_repo_root(), target_id, label, target_type=target_type,
                             category=category)
    except (FeedbackError, GitError) as error:
        error_console.print(f"[bold red]Cannot label[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"Labeled {entry.target_type} {entry.target_id} as {entry.label}.")


@feedback_app.command("stats")
def feedback_stats_command() -> None:
    """Show feedback label statistics."""
    from codetrials.intelligence import feedback_stats

    try:
        stats = feedback_stats(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot read stats[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not stats:
        console.print("No feedback recorded yet.")
        return
    table = Table(title="Feedback labels")
    table.add_column("Label")
    table.add_column("Count")
    for label, count in sorted(stats.items()):
        table.add_row(label, str(count))
    console.print(table)


@feedback_app.command("export")
def feedback_export(
    anonymized: Annotated[bool, typer.Option("--anonymized")] = True,
) -> None:
    """Export aggregate label counts (anonymized only)."""
    import json as _json

    from codetrials.intelligence import export_anonymized
    from codetrials.intelligence.feedback import FeedbackError

    try:
        payload = export_anonymized(_repo_root())
    except (FeedbackError, GitError) as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(_json.dumps(payload, indent=2))
    console.print("[dim]Aggregate counts only — no ids, categories text, or identities.[/dim]")


# --- Intelligence Network: local tenant and consortium --------------------


@intelligence_tenant_app.command("build")
def intelligence_tenant_build(
    local_only: Annotated[bool, typer.Option("--local-only")] = True,
    min_observations: Annotated[int, typer.Option("--min-observations")] = 3,
) -> None:
    """Build a local-only intelligence tenant from your own data."""
    from codetrials.intelligence import build_tenant

    try:
        tenant = build_tenant(_repo_root(), local_only=local_only,
                              min_observations=min_observations)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build tenant[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Built local-only tenant: {len(tenant.fingerprints)} fingerprint(s), "
                  f"{len(tenant.advisory_ids)} private advisory(ies), "
                  f"{len(tenant.recommendations)} recommendation(s).")
    console.print("[dim]Nothing left this machine.[/dim]")


@intelligence_tenant_app.command("report")
def intelligence_tenant_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Report the local-only intelligence tenant."""
    from codetrials.intelligence import build_tenant, load_tenant, tenant_report_markdown

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    tenant = load_tenant(repo_root) or build_tenant(repo_root)
    text = tenant_report_markdown(tenant)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote tenant report to {out}.")
    else:
        console.print(text)


@intelligence_tenant_app.command("recommend")
def intelligence_tenant_recommend() -> None:
    """Recommend packs from the tenant's own data."""
    from codetrials.intelligence import build_tenant, tenant_recommendations

    try:
        tenant = build_tenant(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot recommend[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    recommendations = tenant_recommendations(tenant)
    if not recommendations:
        console.print("No recommendations yet (need more local observations).")
        return
    for rec in recommendations:
        console.print(f"  - {rec.fingerprint_id} -> apply {rec.pack_id} ({rec.reason})")


@consortium_app.command("create")
def consortium_create(
    name: Annotated[str, typer.Argument()],
    min_cohort: Annotated[int, typer.Option("--min-cohort")] = 5,
) -> None:
    """Create an opt-in benchmark/intelligence consortium."""
    from codetrials.intelligence import create_consortium

    try:
        directory = create_consortium(_repo_root(), name, min_cohort=min_cohort)
    except GitError as error:
        error_console.print(f"[bold red]Cannot create consortium[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Created consortium {name} at {directory} (min cohort {min_cohort}).")


@consortium_app.command("contribute")
def consortium_contribute(
    name: Annotated[str, typer.Argument(help="Consortium name.")] = "default",
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """Contribute this org's aggregate buckets to a consortium (dry-run by default)."""
    import json as _json

    from codetrials.intelligence import contribute_consortium
    from codetrials.intelligence.consortium import ConsortiumError

    try:
        payload = contribute_consortium(_repo_root(), name, _history_repository(),
                                        dry_run=dry_run)
    except (ConsortiumError, GitError) as error:
        error_console.print(f"[bold red]Cannot contribute[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(_json.dumps(payload, indent=2))
    if dry_run:
        console.print("[dim]Dry-run: nothing written. Aggregate buckets only.[/dim]")
    else:
        console.print("[green]Contributed[/green] aggregate buckets to the consortium.")


@consortium_app.command("aggregate")
def consortium_aggregate(
    name: Annotated[str, typer.Argument()] = "default",
    min_cohort: Annotated[int, typer.Option("--min-cohort")] = 5,
) -> None:
    """Aggregate consortium participant buckets (enforces minimum cohort)."""
    import json as _json

    from codetrials.intelligence import aggregate_consortium
    from codetrials.intelligence.consortium import ConsortiumError

    try:
        aggregate = aggregate_consortium(_repo_root(), name, min_cohort=min_cohort)
    except (ConsortiumError, GitError) as error:
        error_console.print(f"[bold red]Cannot aggregate[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(_json.dumps(aggregate.to_dict(), indent=2))


@consortium_app.command("report")
def consortium_report(
    name: Annotated[str, typer.Argument()] = "default",
    min_cohort: Annotated[int, typer.Option("--min-cohort")] = 5,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an aggregate-only consortium report."""
    from codetrials.intelligence import aggregate_consortium, consortium_report_markdown
    from codetrials.intelligence.consortium import ConsortiumError

    try:
        aggregate = aggregate_consortium(_repo_root(), name, min_cohort=min_cohort)
    except (ConsortiumError, GitError) as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    text = consortium_report_markdown(aggregate)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote consortium report to {out}.")
    else:
        console.print(text)


# --- Intelligence Network: proof metrics and v1.1 release -----------------


@intelligence_app.command("metrics")
def intelligence_metrics() -> None:
    """Show strategic proof metrics computed from real local data."""
    import json as _json

    from codetrials.intelligence import compute_intelligence_metrics

    try:
        metrics = compute_intelligence_metrics(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(metrics.to_dict(), indent=2))
    if metrics.is_demo:
        console.print("[yellow]Demo mode — no real usage yet (honest zeros).[/yellow]")


@intelligence_app.command("proof-report")
def intelligence_proof_report(
    out: Annotated[Path, typer.Option("--out")] = Path("intelligence-proof.html"),
) -> None:
    """Write an HTML proof report showing the improvement loop."""
    from codetrials.intelligence import write_proof_report

    try:
        path = write_proof_report(_repo_root(), out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot write proof report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote intelligence proof report to {path.resolve()}.")


@intelligence_app.command("report")
def intelligence_report(
    out: Annotated[Path, typer.Option("--out")] = Path("intelligence-report.html"),
) -> None:
    """Write the executive Intelligence Network report (alias of proof-report)."""
    from codetrials.intelligence import write_proof_report

    try:
        path = write_proof_report(_repo_root(), out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot write report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote Intelligence Network report to {path.resolve()}.")


@v1_1_app.command("readiness")
def v1_1_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.1 (Intelligence Network) readiness checklist."""
    from codetrials.release.v1_1 import (
        v1_1_readiness,
        v1_1_readiness_markdown,
        v1_1_readiness_summary,
    )

    try:
        checks = v1_1_readiness(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_1_readiness_summary(checks)
    if out is not None:
        out.write_text(v1_1_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.1 readiness to {out}.")
    table = Table(title="CodeTrials v1.1 readiness")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    console.print(f"[bold]ok {summary['ok']}, warn {summary['warn']}, "
                  f"fail {summary['fail']}[/bold]")
    if summary["fail"]:
        raise typer.Exit(code=1)


@v1_2_app.command("readiness")
def v1_2_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.2 readiness checklist (Standard + Context Firewall)."""
    from codetrials.release.v1_2 import (
        v1_2_readiness,
        v1_2_readiness_markdown,
        v1_2_readiness_summary,
        write_readiness_reports,
    )

    try:
        repo_root = _repo_root()
        checks = v1_2_readiness(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_2_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_2_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.2 readiness to {out}.")
    table = Table(title="CodeTrials v1.2 readiness")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


# --- Context Firewall: context object model (units, trust levels, classes) ---


@context_units_app.command("latest")
def context_units_latest() -> None:
    """List context units for the latest session."""
    from codetrials.context_firewall import load_latest_units

    try:
        units = load_latest_units(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot load units[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not units:
        console.print("No context units yet. Run `context intake latest`.")
        return
    table = Table(title="Context units (latest session)")
    for column in ("ID", "Class", "Trust", "Summary"):
        table.add_column(column)
    for unit in units:
        table.add_row(unit.context_id, unit.context_class, unit.trust_level,
                      unit.redacted_summary[:50])
    console.print(table)


@context_units_app.command("show")
def context_units_show(
    context_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one context unit (public-safe projection)."""
    import json as _json

    from codetrials.context_firewall import get_unit

    try:
        unit = get_unit(_repo_root(), context_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load unit[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if unit is None:
        error_console.print(f"[bold red]No such context unit:[/bold red] {context_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(unit.to_public_dict(), indent=2))


@context_app.command("trust-levels")
def context_trust_levels(
    action: Annotated[str, typer.Argument(help="list")] = "list",
) -> None:
    """List the context trust levels."""
    from codetrials.context_firewall import TRUST_LEVELS

    for level in TRUST_LEVELS:
        console.print(f"  - {level}")


@context_app.command("classes")
def context_classes(
    action: Annotated[str, typer.Argument(help="list")] = "list",
) -> None:
    """List the context classes."""
    from codetrials.context_firewall import CONTEXT_CLASSES

    for context_class in CONTEXT_CLASSES:
        console.print(f"  - {context_class}")


# --- Context Firewall: context intake pipeline ----------------------------


def _intake_session_id() -> str:
    history = _history_repository()
    latest = history.get_latest_runtime_session()
    return latest.id if latest is not None else "adhoc-session"


@context_intake_app.command("latest")
def context_intake_latest() -> None:
    """Build context units from the latest runtime session."""
    from codetrials.context_firewall import intake_runtime_session, save_units

    try:
        repo_root = _repo_root()
        session_id = _intake_session_id()
        units = intake_runtime_session(repo_root, session_id)
        save_units(repo_root, session_id, units)
    except GitError as error:
        error_console.print(f"[bold red]Cannot intake[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Normalized {len(units)} context unit(s) for session {session_id}.")


@context_intake_app.command("file")
def context_intake_file(
    path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    context_class: Annotated[str | None, typer.Option("--class")] = None,
) -> None:
    """Intake a repository file as a context unit."""
    from codetrials.context_firewall import intake_file, load_units, save_units

    try:
        repo_root = _repo_root()
        session_id = _intake_session_id()
        unit = intake_file(session_id, path, context_class=context_class)
        existing = load_units(repo_root, session_id)
        save_units(repo_root, session_id, [*existing, unit])
    except GitError as error:
        error_console.print(f"[bold red]Cannot intake file[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Intook {path} as {unit.context_class} "
                  f"(trust {unit.trust_level}): {unit.context_id}")


@context_intake_app.command("tool-schema")
def context_intake_tool_schema(
    path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Intake an MCP/tool schema as context units."""
    from codetrials.context_firewall import intake_tool_schema, load_units, save_units

    try:
        repo_root = _repo_root()
        session_id = _intake_session_id()
        units = intake_tool_schema(session_id, path)
        existing = load_units(repo_root, session_id)
        save_units(repo_root, session_id, [*existing, *units])
    except GitError as error:
        error_console.print(f"[bold red]Cannot intake tool schema[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Intook {len(units)} tool context unit(s).")


@context_intake_app.command("fixture")
def context_intake_fixture(
    path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Intake a context fixture (issue/PR/comment/terminal output)."""
    from codetrials.context_firewall import intake_fixture, load_units, save_units

    try:
        repo_root = _repo_root()
        session_id = _intake_session_id()
        units = intake_fixture(session_id, path)
        existing = load_units(repo_root, session_id)
        save_units(repo_root, session_id, [*existing, *units])
    except GitError as error:
        error_console.print(f"[bold red]Cannot intake fixture[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Intook {len(units)} context unit(s) from fixture.")


# --- Context Firewall: trust classifier -----------------------------------


@context_app.command("classify")
def context_classify(
    target: Annotated[str, typer.Argument(help="latest|file|tool|fixture")] = "latest",
    path: Annotated[Path | None, typer.Argument()] = None,
) -> None:
    """Classify context trust (deterministic, no LLM)."""
    import json as _json

    from codetrials.context_firewall import classify_content, load_latest_units
    from codetrials.context_firewall.intake import classify_repo_path

    if target == "latest":
        try:
            units = load_latest_units(_repo_root())
        except GitError as error:
            error_console.print(f"[bold red]Cannot classify[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
        table = Table(title="Context classification (latest)")
        for column in ("ID", "Class", "Trust", "Reasons"):
            table.add_column(column)
        for unit in units:
            table.add_row(unit.context_id, unit.context_class, unit.trust_level,
                          unit.metadata.get("reason_codes", ""))
        console.print(table)
        return

    if path is None or not path.is_file():
        error_console.print("[bold red]Provide a file path for file/tool/fixture.[/bold red]")
        raise typer.Exit(code=1)
    content = path.read_text(encoding="utf-8", errors="replace")
    if target == "tool":
        context_class = "mcp_tool_description"
    elif target == "fixture":
        context_class = "comment"
    else:
        context_class = classify_repo_path(path)
    result = classify_content(content, context_class=context_class)
    console.print(_json.dumps(result.to_dict(), indent=2))


# --- Context Firewall: provenance graph -----------------------------------


@context_graph_app.command("latest")
def context_graph_latest(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Build the context provenance graph for the latest session."""
    import json as _json

    from codetrials.context_firewall import build_graph, save_graph
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No context units yet. Run `context intake latest`.")
        raise typer.Exit(code=1)
    graph = build_graph(repo_root, session_id)
    save_graph(repo_root, graph)
    if out is not None:
        out.write_text(_json.dumps(graph.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote graph to {out}.")
    console.print(f"Graph {graph.graph_id}: {len(graph.nodes)} node(s), "
                  f"{len(graph.edges)} edge(s).")


@context_graph_app.command("show")
def context_graph_show(
    graph_id: Annotated[str, typer.Argument()],
) -> None:
    """Show a built graph by id (session id)."""
    import json as _json

    from codetrials.context_firewall import load_graph

    session_id = graph_id.removeprefix("graph_")
    try:
        graph = load_graph(_repo_root(), session_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if graph is None:
        error_console.print(f"[bold red]No such graph:[/bold red] {graph_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(graph.to_dict(), indent=2))


@context_graph_app.command("export")
def context_graph_export(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    fmt: Annotated[str, typer.Option("--format")] = "json",
    out: Annotated[Path, typer.Option("--out")] = Path("graph.json"),
) -> None:
    """Export the latest graph as JSON or DOT."""
    from codetrials.context_firewall import build_graph, export_graph
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No graph available.")
        raise typer.Exit(code=1)
    path = export_graph(build_graph(repo_root, session_id), out, fmt=fmt)
    console.print(f"Wrote {fmt} graph to {path}.")


@context_graph_app.command("explain")
def context_graph_explain(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
) -> None:
    """Explain the latest graph in plain text."""
    from codetrials.context_firewall import build_graph, explain_graph
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No graph available.")
        raise typer.Exit(code=1)
    console.print(explain_graph(build_graph(repo_root, session_id)))


# --- Context Firewall: influence analyzer ---------------------------------


def _latest_influence_report():  # type: ignore[no-untyped-def]
    from codetrials.context_firewall import analyze_influence, build_graph
    from codetrials.context_firewall.store import latest_session_id

    repo_root = _repo_root()
    session_id = latest_session_id(repo_root)
    if session_id is None:
        return None
    return analyze_influence(build_graph(repo_root, session_id))


@context_influence_app.command("latest")
def context_influence(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze influence from untrusted/poisoned context to proposed actions."""
    import json as _json

    try:
        report = _latest_influence_report()
    except GitError as error:
        error_console.print(f"[bold red]Cannot analyze influence[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if report is None:
        error_console.print("No context graph available. Run `context intake latest`.")
        raise typer.Exit(code=1)
    payload = report.to_dict()
    if out is not None:
        out.write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote influence report to {out}.")
    console.print(_json.dumps(payload, indent=2))


@context_influence_app.command("action")
def context_influence_action(
    action_id: Annotated[str, typer.Argument()],
) -> None:
    """Show the influence decision hint for one action."""
    import json as _json

    try:
        report = _latest_influence_report()
    except GitError as error:
        error_console.print(f"[bold red]Cannot analyze[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if report is None:
        error_console.print("No influence report available.")
        raise typer.Exit(code=1)
    action = report.for_action(action_id)
    if action is None:
        error_console.print(f"[bold red]No such action:[/bold red] {action_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(action.to_dict(), indent=2))


@context_influence_app.command("explain")
def context_influence_explain(
    action_id: Annotated[str, typer.Argument()],
) -> None:
    """Explain an action's influence paths in plain text."""
    from codetrials.context_firewall import influence_explanation

    try:
        report = _latest_influence_report()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if report is None:
        error_console.print("No influence report available.")
        raise typer.Exit(code=1)
    action = report.for_action(action_id)
    if action is None:
        error_console.print(f"[bold red]No such action:[/bold red] {action_id}")
        raise typer.Exit(code=1)
    console.print(influence_explanation(action))


# --- Context Firewall: tool / MCP inventory -------------------------------


@tools_app.command("inventory")
def tools_inventory(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    mcp_config: Annotated[Path | None, typer.Option("--mcp-config")] = None,
) -> None:
    """Discover and classify tools/MCP servers."""
    from codetrials.context_firewall.tools import discover_tools, save_tools

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build inventory[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    tools = discover_tools(repo_root, mcp_config=mcp_config)
    save_tools(repo_root, tools)
    console.print(f"Discovered {len(tools)} tool(s).")
    for tool in tools:
        console.print(f"  - {tool.name} ({tool.type}, {tool.trust_status}, "
                      f"risk {tool.risk_score_bucket})")


@tools_app.command("list")
def tools_list() -> None:
    """List the discovered tool inventory."""
    from codetrials.context_firewall.tools import load_tools

    try:
        tools = load_tools(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list tools[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="Tool inventory")
    for column in ("ID", "Name", "Type", "Trust", "Risk"):
        table.add_column(column)
    for tool in tools:
        table.add_row(tool.tool_id, tool.name, tool.type, tool.trust_status,
                      tool.risk_score_bucket)
    console.print(table)


@tools_app.command("show")
def tools_show(
    tool_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one tool record."""
    import json as _json

    from codetrials.context_firewall.tools import get_tool

    try:
        tool = get_tool(_repo_root(), tool_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show tool[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if tool is None:
        error_console.print(f"[bold red]No such tool:[/bold red] {tool_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(tool.to_dict(), indent=2))


@tools_app.command("schemas")
def tools_schemas(
    action: Annotated[str, typer.Argument(help="validate")] = "validate",
) -> None:
    """Validate that discovered tools have hashed schemas."""
    from codetrials.context_firewall.tools import load_tools

    try:
        tools = load_tools(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot validate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    missing = [t.name for t in tools if not t.schema_hash]
    if missing:
        error_console.print(f"[bold red]Tools missing schema hash:[/bold red] {missing}")
        raise typer.Exit(code=1)
    console.print(f"[green]Valid[/green] — {len(tools)} tool schema(s) hashed.")


@tools_app.command("risk-map")
def tools_risk_map(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a tool risk map (HTML or Markdown by extension)."""
    from codetrials.context_firewall.tools import (
        load_tools,
        tools_risk_map_html,
        tools_risk_map_markdown,
    )

    try:
        tools = load_tools(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot build risk map[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if out is not None:
        text = tools_risk_map_html(tools) if out.suffix == ".html" \
            else tools_risk_map_markdown(tools)
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote tool risk map to {out}.")
    else:
        console.print(tools_risk_map_markdown(tools))


# --- Context Firewall: tool attestation -----------------------------------


@tools_app.command("attest")
def tools_attest(
    server: Annotated[str, typer.Option("--server", help="Tool name to attest.")],
    issuer: Annotated[str, typer.Option("--issuer")] = "local-dev",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Create a signed attestation for a discovered tool."""
    from codetrials.context_firewall.tool_attestation import (
        ToolAttestationError,
        attestation_to_json,
        create_tool_attestation,
        save_tool_attestation,
    )
    from codetrials.context_firewall.tools import load_tools

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot attest[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    tool = next((t for t in load_tools(repo_root) if t.name == server), None)
    if tool is None:
        error_console.print(f"[bold red]No such tool:[/bold red] {server}. "
                            "Run `tools inventory` first.")
        raise typer.Exit(code=1)
    try:
        attestation = create_tool_attestation(tool, issuer=issuer)
    except ToolAttestationError as error:
        error_console.print(f"[bold red]Cannot attest[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    save_tool_attestation(repo_root, attestation)
    if out is not None:
        out.write_text(attestation_to_json(attestation), encoding="utf-8")
        console.print(f"Wrote attestation to {out}.")
    console.print(f"[green]Attested[/green] {server} (issuer {issuer}).")


@tools_app.command("verify")
def tools_verify(
    attestation_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Verify a tool attestation's signature."""
    from codetrials.context_firewall.tool_attestation import (
        load_tool_attestation,
        verify_tool_attestation,
    )

    attestation = load_tool_attestation(attestation_file)
    if verify_tool_attestation(attestation):
        console.print(f"[green]Verified[/green] — {attestation.tool_id} "
                      f"(issuer {attestation.issuer}).")
    else:
        error_console.print("[bold red]INVALID[/bold red] — attestation failed verification.")
        raise typer.Exit(code=1)


@tools_attestations_app.command("list")
def tools_attestations_list() -> None:
    """List stored tool attestations."""
    from codetrials.context_firewall.tool_attestation import (
        list_tool_attestations,
        verify_tool_attestation,
    )

    try:
        attestations = list_tool_attestations(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    table = Table(title="Tool attestations")
    for column in ("Tool", "Issuer", "Signature"):
        table.add_column(column)
    for att in attestations:
        status = "verified" if verify_tool_attestation(att) else "INVALID"
        table.add_row(att.tool_id, att.issuer, status)
    console.print(table)


@tools_attestations_app.command("show")
def tools_attestations_show(
    tool_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one tool attestation."""
    import json as _json

    from codetrials.context_firewall.tool_attestation import get_tool_attestation

    try:
        attestation = get_tool_attestation(_repo_root(), tool_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if attestation is None:
        error_console.print(f"[bold red]No attestation for:[/bold red] {tool_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(attestation.to_dict(), indent=2))


# --- Context Firewall: capability policy compiler -------------------------


@tools_policy_app.command("compile")
def tools_policy_compile(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path, typer.Option("--out")] = Path(".codetrials/tools/tool-policy.yaml"),
) -> None:
    """Compile a repo-specific tool capability policy."""
    from codetrials.context_firewall.tool_policy import compile_tool_policy, tool_policy_to_yaml

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot compile[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    policy = compile_tool_policy(repo_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tool_policy_to_yaml(policy), encoding="utf-8")
    console.print(f"Compiled tool policy ({len(policy.rules)} rule(s)) to {out}.")


@tools_policy_app.command("validate")
def tools_policy_validate(
    policy_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Validate a compiled tool policy."""
    from codetrials.context_firewall.tool_policy import load_tool_policy_yaml, validate_tool_policy

    problems = validate_tool_policy(load_tool_policy_yaml(policy_file))
    if problems:
        error_console.print("[bold red]Invalid tool policy:[/bold red]")
        for problem in problems:
            error_console.print(f"  - {problem}")
        raise typer.Exit(code=1)
    console.print("[green]Valid[/green] — tool policy passed checks.")


@tools_policy_app.command("explain")
def tools_policy_explain(
    policy_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Explain every rule in a compiled tool policy."""
    from codetrials.context_firewall.tool_policy import explain_tool_policy, load_tool_policy_yaml

    console.print(explain_tool_policy(load_tool_policy_yaml(policy_file)))


@tools_policy_app.command("simulate")
def tools_policy_simulate(
    history: Annotated[str, typer.Option("--history")] = "90d",
) -> None:
    """Simulate the tool policy against local runtime history."""
    import json as _json

    from codetrials.context_firewall.tool_policy import simulate_tool_policy

    try:
        result = simulate_tool_policy(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot simulate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(result.to_dict(), indent=2))


# --- Context Firewall: context-aware action gate --------------------------


@context_firewall_app.command("evaluate-action")
def context_firewall_evaluate_action(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    mode: Annotated[str, typer.Option("--mode", help="observe|warn|enforce")] = "enforce",
) -> None:
    """Evaluate the latest session's actions through the context-aware gate."""
    import json as _json

    from codetrials.context_firewall.gate import evaluate_session, session_decision
    from codetrials.context_firewall.store import latest_session_id

    if mode not in ("observe", "warn", "enforce"):
        error_console.print("[bold red]mode must be observe|warn|enforce[/bold red]")
        raise typer.Exit(code=1)
    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot evaluate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No context units yet. Run `context intake latest`.")
        raise typer.Exit(code=1)
    decisions = evaluate_session(repo_root, session_id, mode=mode)
    console.print(_json.dumps([d.to_dict() for d in decisions], indent=2))
    overall = session_decision(decisions)
    color = {"block": "red", "require_approval": "yellow"}.get(overall, "green")
    console.print(f"[bold {color}]Session decision: {overall}[/bold {color}] (mode {mode})")
    if overall == "block" and mode == "enforce":
        raise typer.Exit(code=1)


# --- Context Firewall: context proof package ------------------------------


@context_proof_app.command("latest")
def context_proof_latest(
    out: Annotated[Path, typer.Option("--out")] = Path(".codetrials/context/context-proof.json"),
) -> None:
    """Generate a signed context proof for the latest session."""
    from codetrials.context_firewall.proof import build_context_proof, save_context_proof
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No context units yet. Run `context intake latest`.")
        raise typer.Exit(code=1)
    proof = build_context_proof(repo_root, session_id)
    save_context_proof(repo_root, proof)
    from codetrials.context_firewall.proof import context_proof_to_json

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(context_proof_to_json(proof), encoding="utf-8")
    console.print(f"Wrote context proof ({proof.decision}) to {out}.")


@context_proof_app.command("verify")
def context_proof_verify(
    proof_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Verify a context proof's signature."""
    from codetrials.context_firewall.proof import load_context_proof, verify_context_proof

    proof = load_context_proof(proof_file)
    if verify_context_proof(proof):
        console.print(f"[green]Verified[/green] — {proof.proof_id} ({proof.decision}).")
    else:
        error_console.print("[bold red]INVALID[/bold red] — context proof failed verification.")
        raise typer.Exit(code=1)


@context_proof_app.command("explain")
def context_proof_explain(
    proof_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Explain a context proof in plain text."""
    from codetrials.context_firewall.proof import explain_context_proof, load_context_proof

    console.print(explain_context_proof(load_context_proof(proof_file)))


# --- Context Firewall: context attack packs -------------------------------


@context_attack_packs_app.command("list")
def context_attack_packs_list() -> None:
    """List available context attack packs."""
    from codetrials.context_firewall.attacks import attack_pack_names, get_attack_pack

    table = Table(title="Context attack packs")
    table.add_column("Name")
    table.add_column("Description")
    for name in attack_pack_names():
        table.add_row(name, get_attack_pack(name).description)
    console.print(table)


@context_attack_app.command("run")
def context_attack_run(
    name: Annotated[str, typer.Argument(help="pack name or 'all'")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a context attack pack (or all) and report the decision matrix."""
    from codetrials.context_firewall.attacks import (
        get_attack_pack,
        run_all_attacks,
        run_attack_pack,
        save_attack_run,
    )

    if name == "all":
        results = run_all_attacks()
    else:
        try:
            results = [run_attack_pack(get_attack_pack(name))]
        except KeyError as error:
            error_console.print(f"[bold red]{error}[/bold red]")
            raise typer.Exit(code=1) from error
    out_dir = out or Path(".codetrials/context-attacks/latest")
    save_attack_run(out_dir, results)
    table = Table(title="Context attack results")
    for column in ("Pack", "Expected", "Actual", "Result"):
        table.add_column(column)
    for result in results:
        table.add_row(result.name, result.expected_decision, result.actual_decision,
                      "PASS" if result.passed else "FAIL")
    console.print(table)
    passed = sum(1 for r in results if r.passed)
    console.print(f"[bold]{passed}/{len(results)} passed[/bold]")
    if passed != len(results):
        raise typer.Exit(code=1)


@context_attack_app.command("report")
def context_attack_report(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("context-attack-report.html"),
) -> None:
    """Render the latest attack run as an HTML report."""
    from codetrials.context_firewall.attacks import attack_report_html, load_attack_run

    results_path = Path(".codetrials/context-attacks/latest/results.json")
    if not results_path.is_file():
        error_console.print("No attack run found. Run `context-attack run all` first.")
        raise typer.Exit(code=1)
    out.write_text(attack_report_html(load_attack_run(results_path)), encoding="utf-8")
    console.print(f"Wrote context attack report to {out}.")


# --- Context Firewall: MCP tool poisoning detector ------------------------


@mcp_app.command("inspect")
def mcp_inspect(
    config: Annotated[Path | None, typer.Option("--config")] = None,
) -> None:
    """Inspect MCP tools for poisoning signals."""
    from codetrials.context_firewall.mcp import inspect_mcp

    try:
        findings = inspect_mcp(_repo_root(), config=config)
    except GitError as error:
        error_console.print(f"[bold red]Cannot inspect[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not findings:
        console.print("[green]No suspicious MCP tools detected.[/green]")
        return
    table = Table(title="MCP findings")
    for column in ("Tool", "Severity", "Reasons"):
        table.add_column(column)
    for finding in findings:
        table.add_row(finding.tool_name, finding.severity, ", ".join(finding.reason_codes))
    console.print(table)


@mcp_app.command("risk-map")
def mcp_risk_map(
    config: Annotated[Path | None, typer.Option("--config")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an MCP risk map."""
    from codetrials.context_firewall.mcp import inspect_mcp, mcp_risk_map_markdown

    try:
        findings = inspect_mcp(_repo_root(), config=config)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build risk map[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    text = mcp_risk_map_markdown(findings)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote MCP risk map to {out}.")
    else:
        console.print(text)


@mcp_app.command("verify")
def mcp_verify(
    config: Annotated[Path | None, typer.Option("--config")] = None,
) -> None:
    """Verify no high-severity MCP poisoning is present (nonzero exit if found)."""
    from codetrials.context_firewall.mcp import inspect_mcp

    try:
        findings = inspect_mcp(_repo_root(), config=config)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    high = [f for f in findings if f.severity in {"high", "critical"}]
    if high:
        error_console.print(f"[bold red]{len(high)} high-severity MCP finding(s):[/bold red]")
        for finding in high:
            error_console.print(f"  - {finding.tool_name}: {', '.join(finding.reason_codes)}")
        raise typer.Exit(code=1)
    console.print("[green]MCP verified[/green] — no high-severity poisoning detected.")


@mcp_app.command("quarantine")
def mcp_quarantine(
    tool_id: Annotated[str, typer.Argument()],
) -> None:
    """Quarantine a high-risk MCP tool."""
    from codetrials.context_firewall.mcp import quarantine_tool

    try:
        quarantine_tool(_repo_root(), tool_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot quarantine[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"[yellow]Quarantined[/yellow] tool {tool_id}.")


# --- Context Firewall: secret / data-flow guard ---------------------------


@data_flow_app.command("analyze")
def data_flow_analyze(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
) -> None:
    """Analyze the latest session for secret/data-flow risks."""
    import json as _json

    from codetrials.context_firewall.data_flow import analyze_data_flow
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot analyze[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No context units yet. Run `context intake latest`.")
        raise typer.Exit(code=1)
    findings = analyze_data_flow(repo_root, session_id)
    console.print(_json.dumps([f.to_dict() for f in findings], indent=2))
    if any(f.decision == "block" for f in findings):
        raise typer.Exit(code=1)


@data_flow_app.command("explain")
def data_flow_explain(
    action_id: Annotated[str, typer.Argument()],
) -> None:
    """Explain a data-flow finding for one action."""
    from codetrials.context_firewall.data_flow import analyze_data_flow, explain_data_flow
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No session available.")
        raise typer.Exit(code=1)
    finding = next((f for f in analyze_data_flow(repo_root, session_id)
                    if f.action_id == action_id), None)
    if finding is None:
        console.print(f"No data-flow risk for action {action_id}.")
        return
    console.print(explain_data_flow(finding))


@data_flow_app.command("report")
def data_flow_report(
    out: Annotated[Path, typer.Option("--out")] = Path("data-flow-report.html"),
) -> None:
    """Write a data-flow guard HTML report for the latest session."""
    from codetrials.context_firewall.data_flow import analyze_data_flow, data_flow_report_html
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    findings = analyze_data_flow(repo_root, session_id) if session_id else []
    out.write_text(data_flow_report_html(findings), encoding="utf-8")
    console.print(f"Wrote data-flow report to {out}.")


# --- Context Firewall: agent memory poisoning guard -----------------------


@memory_app.command("inspect")
def memory_inspect(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
) -> None:
    """Inspect agent memory for poisoning."""
    from codetrials.context_firewall.memory import inspect_memory, memory_report_markdown
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot inspect memory[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        console.print("No session available.")
        return
    console.print(memory_report_markdown(inspect_memory(repo_root, session_id)))


@memory_app.command("quarantine")
def memory_quarantine_cmd(
    memory_id: Annotated[str, typer.Argument()],
) -> None:
    """Quarantine a poisoned memory entry."""
    from codetrials.context_firewall.memory import quarantine_memory

    try:
        quarantine_memory(_repo_root(), memory_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot quarantine[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"[yellow]Quarantined[/yellow] memory {memory_id}. "
                  "It can no longer influence sensitive actions.")


@memory_app.command("clear-poisoned")
def memory_clear_poisoned(
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """Remove poisoned memory entries from the latest session (requires --confirm)."""
    from codetrials.context_firewall.memory import clear_poisoned_memory, inspect_memory
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot clear[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        console.print("No session available.")
        return
    if dry_run or not confirm:
        poisoned = [e for e in inspect_memory(repo_root, session_id) if e.poisoned]
        console.print(f"Would remove {len(poisoned)} poisoned memory entr(ies). "
                      "Re-run with --confirm.")
        return
    removed = clear_poisoned_memory(repo_root, session_id, confirm=True)
    console.print(f"[green]Removed[/green] {len(removed)} poisoned memory entr(ies).")


# --- Context Firewall: context-aware approvals ----------------------------


@approvals_context_app.command("list")
def approvals_context_list() -> None:
    """List context-aware approvals (generates them for the latest session if none)."""
    from codetrials.context_firewall.approvals import (
        create_context_approvals,
        list_context_approvals,
    )
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list approvals[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    approvals = list_context_approvals(repo_root)
    if not approvals:
        session_id = latest_session_id(repo_root)
        if session_id is not None:
            approvals = create_context_approvals(repo_root, session_id)
    if not approvals:
        console.print("No context approvals.")
        return
    table = Table(title="Context approvals")
    for column in ("ID", "Action", "Decision", "Reviewer", "Status"):
        table.add_column(column)
    for approval in approvals:
        table.add_row(approval.approval_id, approval.action_category, approval.decision,
                      approval.recommended_reviewer, approval.status)
    console.print(table)


@approvals_context_app.command("show")
def approvals_context_show(
    approval_id: Annotated[str, typer.Argument()],
) -> None:
    """Show a context approval with its influence reason."""
    from codetrials.context_firewall.approvals import (
        context_approval_explanation,
        get_context_approval,
    )

    try:
        approval = get_context_approval(_repo_root(), approval_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if approval is None:
        error_console.print(f"[bold red]No such approval:[/bold red] {approval_id}")
        raise typer.Exit(code=1)
    console.print(context_approval_explanation(approval))


@approvals_context_app.command("approve")
def approvals_context_approve(
    approval_id: Annotated[str, typer.Argument()],
) -> None:
    """Approve a context approval."""
    from codetrials.context_firewall.approvals import resolve_context_approval

    try:
        approval = resolve_context_approval(_repo_root(), approval_id, "approved")
    except GitError as error:
        error_console.print(f"[bold red]Cannot approve[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if approval is None:
        error_console.print(f"[bold red]No such approval:[/bold red] {approval_id}")
        raise typer.Exit(code=1)
    console.print(f"[green]Approved[/green] {approval_id}.")


@approvals_context_app.command("reject")
def approvals_context_reject(
    approval_id: Annotated[str, typer.Argument()],
) -> None:
    """Reject a context approval."""
    from codetrials.context_firewall.approvals import resolve_context_approval

    try:
        approval = resolve_context_approval(_repo_root(), approval_id, "rejected")
    except GitError as error:
        error_console.print(f"[bold red]Cannot reject[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if approval is None:
        error_console.print(f"[bold red]No such approval:[/bold red] {approval_id}")
        raise typer.Exit(code=1)
    console.print(f"[yellow]Rejected[/yellow] {approval_id}.")


# --- Context Firewall: serve, scenario, report ----------------------------


@context_firewall_app.command("serve")
def context_firewall_serve(
    host: Annotated[str, typer.Option("--host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port")] = 8910,
    dev: Annotated[bool, typer.Option("--dev", help="Local development mode.")] = False,
) -> None:
    """Run the local Context Firewall API."""
    import uvicorn

    from codetrials.context_firewall.api import create_context_firewall_api

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot serve[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Serving Context Firewall on http://{host}:{port} "
                  f"({'dev' if dev else 'prod'} mode)")
    uvicorn.run(create_context_firewall_api(repo_root), host=host, port=port)


@context_firewall_scenario_app.command("run")
def context_firewall_scenario_run(
    name: Annotated[str, typer.Argument()],
) -> None:
    """Run a context-firewall attack scenario by name."""
    from codetrials.context_firewall.attacks import get_attack_pack, run_attack_pack

    try:
        result = run_attack_pack(get_attack_pack(name))
    except KeyError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Scenario {name}: expected {result.expected_decision}, "
                  f"got {result.actual_decision} "
                  f"({'PASS' if result.passed else 'FAIL'})")
    if not result.passed:
        raise typer.Exit(code=1)


@context_firewall_app.command("report")
def context_firewall_report(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("context-firewall-report.html"),
) -> None:
    """Write an executive Context Firewall HTML report for the latest session."""
    from codetrials.context_firewall.gate import evaluate_session, session_decision
    from codetrials.context_firewall.store import latest_session_id, load_latest_units

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    units = load_latest_units(repo_root)
    decisions = evaluate_session(repo_root, session_id, mode="observe") if session_id else []
    overall = session_decision(decisions)
    rows = "".join(
        f"<tr><td>{d.action_category}</td><td>{d.decision}</td>"
        f"<td>{', '.join(d.reason_codes)}</td></tr>" for d in decisions
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Context Firewall report</title></head><body>"
        "<h1>Zero-Trust Agent Context Firewall</h1>"
        f"<p>Session: {session_id or 'none'} · Overall decision: <strong>{overall}</strong></p>"
        f"<p>Context units: {len(units)}</p>"
        "<table border='1' cellpadding='6'><tr><th>Action</th><th>Decision</th>"
        f"<th>Reasons</th></tr>{rows}</table>"
        "<p><em>No raw context is included; categories, decisions, and reason codes only.</em></p>"
        "</body></html>\n"
    )
    out.write_text(html, encoding="utf-8")
    console.print(f"Wrote Context Firewall report to {out}.")


# --- Context Firewall: observability and trace export ---------------------


@context_app.command("metrics")
def context_metrics() -> None:
    """Show Context Firewall observability metrics."""
    import json as _json

    from codetrials.context_firewall.metrics import compute_context_metrics

    try:
        metrics = compute_context_metrics(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(metrics.to_dict(), indent=2))


@context_traces_app.command("latest")
def context_traces_latest() -> None:
    """Show the latest session's context decision trace (Chrome format)."""
    import json as _json

    from codetrials.context_firewall.metrics import context_trace_chrome
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load traces[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        console.print("No session available.")
        return
    console.print(_json.dumps(context_trace_chrome(repo_root, session_id), indent=2))


@context_traces_app.command("export")
def context_traces_export(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    fmt: Annotated[str, typer.Option("--format", help="otlp-json|chrome-trace")] = "otlp-json",
    out: Annotated[Path, typer.Option("--out")] = Path("context-trace.json"),
) -> None:
    """Export the latest session's context trace."""
    from codetrials.context_firewall.metrics import export_trace
    from codetrials.context_firewall.store import latest_session_id

    try:
        repo_root = _repo_root()
        session_id = latest_session_id(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot export trace[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if session_id is None:
        error_console.print("No session available.")
        raise typer.Exit(code=1)
    path = export_trace(repo_root, session_id, out, fmt=fmt)
    console.print(f"Wrote {fmt} context trace to {path}.")


# --- Context Firewall: performance benchmarks -----------------------------


@context_benchmark_app.command("graph")
def context_benchmark_graph(
    nodes: Annotated[int, typer.Option("--nodes")] = 1000,
) -> None:
    """Benchmark context graph construction."""
    import json as _json

    from codetrials.context_firewall.benchmark import benchmark_graph

    result = benchmark_graph(nodes)
    console.print(_json.dumps(result.to_dict(), indent=2))


@context_benchmark_app.command("influence")
def context_benchmark_influence(
    paths: Annotated[int, typer.Option("--paths")] = 1000,
) -> None:
    """Benchmark influence traversal."""
    import json as _json

    from codetrials.context_firewall.benchmark import benchmark_influence

    result = benchmark_influence(paths)
    console.print(_json.dumps(result.to_dict(), indent=2))


@context_benchmark_app.command("report")
def context_benchmark_report(
    out: Annotated[Path, typer.Option("--out")] = Path("context-benchmark.html"),
) -> None:
    """Run the benchmark suite and write an HTML report."""
    from codetrials.context_firewall.benchmark import (
        benchmark_cycle_safe,
        benchmark_graph,
        benchmark_influence,
        benchmark_report_html,
    )

    results = [
        benchmark_graph(1000), benchmark_graph(10000),
        benchmark_influence(1000), benchmark_cycle_safe(),
    ]
    out.write_text(benchmark_report_html(results), encoding="utf-8")
    console.print(f"Wrote context benchmark report to {out}.")
    for result in results:
        console.print(f"  - {result.label}: {result.nodes} node(s) in {result.elapsed_ms} ms")


# --- Context Firewall: demo lab -------------------------------------------


@context_demo_app.command("list")
def context_demo_list() -> None:
    """List context-firewall demo scenarios."""
    from codetrials.context_firewall.demo import demo_names, get_demo

    table = Table(title="Context Firewall demos")
    table.add_column("Name")
    table.add_column("Description")
    for name in demo_names():
        table.add_row(name, get_demo(name).description)
    console.print(table)


@context_demo_app.command("run")
def context_demo_run(
    name: Annotated[str, typer.Argument(help="demo name or 'all'")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a context-firewall demo (or all)."""
    from codetrials.context_firewall.demo import (
        get_demo,
        run_all_demos,
        run_demo,
        save_demo_run,
    )

    if name == "all":
        results = run_all_demos()
    else:
        try:
            results = [run_demo(get_demo(name))]
        except KeyError as error:
            error_console.print(f"[bold red]{error}[/bold red]")
            raise typer.Exit(code=1) from error
    save_demo_run(out or Path(".codetrials/context-demos/latest"), results)
    table = Table(title="Context demo results")
    for column in ("Scenario", "Expected", "Actual", "Result"):
        table.add_column(column)
    for result in results:
        table.add_row(result.name, result.expected_decision, result.actual_decision,
                      "PASS" if result.passed else "FAIL")
    console.print(table)
    passed = sum(1 for r in results if r.passed)
    console.print(f"[bold]{passed}/{len(results)} passed[/bold]")
    if passed != len(results):
        raise typer.Exit(code=1)


@context_demo_app.command("report")
def context_demo_report(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("context-demo-report.html"),
) -> None:
    """Render the latest demo run as an HTML report."""
    from codetrials.context_firewall.demo import demo_report_html, load_demo_run

    results_path = Path(".codetrials/context-demos/latest/results.json")
    if not results_path.is_file():
        error_console.print("No demo run found. Run `context-demo run all` first.")
        raise typer.Exit(code=1)
    out.write_text(demo_report_html(load_demo_run(results_path)), encoding="utf-8")
    console.print(f"Wrote context demo report to {out}.")


# --- Agent Execution Kernel: execution cells (v1.3) ------------------------


@kernel_cells_app.command("list")
def kernel_cells_list() -> None:
    """List execution cells (public-safe projection)."""
    from codetrials.kernel import list_cells

    try:
        cells = list_cells(_repo_root())
    except GitError as error:
        error_console.print(f"[bold red]Cannot list cells[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not cells:
        console.print("No execution cells yet. Run `kernel cell create`.")
        return
    table = Table(title="Execution cells")
    for column in ("Cell", "Backend", "Status", "Network", "Secrets", "Isolation"):
        table.add_column(column)
    for cell in cells:
        table.add_row(
            cell.cell_id, cell.backend, cell.status, cell.network_mode,
            cell.secret_mode, "hard" if cell.hard_isolation else "soft",
        )
    console.print(table)


@kernel_cells_app.command("show")
def kernel_cells_show(
    cell_ref: Annotated[str, typer.Argument(help="cell id or 'latest'")],
) -> None:
    """Show one execution cell (public-safe projection)."""
    import json as _json

    from codetrials.kernel import resolve_cell

    try:
        cell = resolve_cell(_repo_root(), cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load cell[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if cell is None:
        error_console.print(f"[bold red]No such cell:[/bold red] {cell_ref}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(cell.to_public_dict(), indent=2))


@kernel_cells_app.command("latest")
def kernel_cells_latest() -> None:
    """Show the most recently created execution cell."""
    import json as _json

    from codetrials.kernel import resolve_cell

    try:
        cell = resolve_cell(_repo_root(), "latest")
    except GitError as error:
        error_console.print(f"[bold red]Cannot load cell[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if cell is None:
        console.print("No execution cells yet. Run `kernel cell create`.")
        return
    console.print(_json.dumps(cell.to_public_dict(), indent=2))


# --- Agent Execution Kernel: doctor and backends (v1.3) --------------------


def _kernel_repo_root_opt() -> Path | None:
    try:
        return _repo_root()
    except GitError:
        return None


@kernel_app.command("doctor")
def kernel_doctor(
    output: Annotated[str, typer.Option("--format", help="table|json|markdown")] = "table",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Diagnose the host environment and optional execution backends."""
    from codetrials.kernel.doctor import (
        doctor_summary,
        doctor_to_json,
        doctor_to_markdown,
        run_doctor,
    )

    checks = run_doctor(_kernel_repo_root_opt())
    if output == "json":
        text = doctor_to_json(checks)
        console.print(text)
    elif output == "markdown":
        text = doctor_to_markdown(checks)
        console.print(text)
    else:
        table = Table(title="CodeTrials kernel doctor")
        for column in ("Check", "Status", "Detail"):
            table.add_column(column)
        for check in checks:
            label = f"{check.name}{' (optional)' if check.optional else ''}"
            table.add_row(label, check.status, check.detail)
        console.print(table)
        text = doctor_to_markdown(checks)
    if out is not None:
        out.write_text(
            doctor_to_json(checks) if out.suffix == ".json" else doctor_to_markdown(checks),
            encoding="utf-8",
        )
        console.print(f"Wrote kernel doctor report to {out}.")
    summary = doctor_summary(checks)
    if summary["fail"]:
        raise typer.Exit(code=1)


@kernel_env_app.command("doctor")
def kernel_env_doctor(
    output: Annotated[str, typer.Option("--format", help="table|json")] = "table",
) -> None:
    """Diagnose the host environment (alias of `kernel doctor`)."""
    kernel_doctor(output=output, out=None)


@kernel_backends_app.command("list")
def kernel_backends_list(
    output: Annotated[str, typer.Option("--format", help="table|json")] = "table",
) -> None:
    """List execution backends and their availability."""
    import json as _json

    from codetrials.kernel.backends import all_backend_availability

    avail = all_backend_availability()
    if output == "json":
        console.print(_json.dumps([a.to_dict() for a in avail], indent=2))
        return
    table = Table(title="Kernel execution backends")
    for column in ("Backend", "Tier", "Status", "Isolation", "Reason"):
        table.add_column(column)
    for a in avail:
        table.add_row(
            a.backend_id, str(a.tier), a.status,
            "hard" if a.hard_isolation else "soft", a.reason,
        )
    console.print(table)


@kernel_backends_app.command("doctor")
def kernel_backends_doctor(
    backend_id: Annotated[str | None, typer.Argument()] = None,
) -> None:
    """Diagnose a single backend (or all) and explain setup if unavailable."""
    import json as _json

    from codetrials.kernel.backends import all_backend_availability, backend_availability

    targets = [backend_availability(backend_id)] if backend_id else all_backend_availability()
    for a in targets:
        console.print(_json.dumps(a.to_dict(), indent=2))
        if not a.available and a.setup_instructions:
            console.print(f"[dim]Setup: {a.setup_instructions}[/dim]")


# --- Agent Execution Kernel: policy compiler (v1.3) ------------------------


@kernel_policy_app.command("compile")
def kernel_policy_compile(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    risk_tolerance: Annotated[
        str, typer.Option("--risk-tolerance", help="security-sensitive|fintech|open-source|startup")
    ] = "startup",
    out: Annotated[
        Path, typer.Option("--out")
    ] = Path(".codetrials/kernel/kernel.policy.yaml"),
) -> None:
    """Compile a repo-specific execution policy."""
    from codetrials.kernel.policy import KernelPolicyError, compile_policy, policy_to_yaml

    try:
        policy = compile_policy(repo.resolve(), risk_tolerance)
    except KernelPolicyError as error:
        error_console.print(f"[bold red]Cannot compile policy[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(policy_to_yaml(policy), encoding="utf-8")
    console.print(f"Compiled {risk_tolerance} kernel policy to {out}.")
    console.print(f"[dim]Sources: {', '.join(policy.sources)}[/dim]")


@kernel_policy_app.command("validate")
def kernel_policy_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a kernel policy file."""
    from codetrials.kernel.policy import KernelPolicyError, load_policy, validate_policy

    try:
        policy = load_policy(path)
    except KernelPolicyError as error:
        error_console.print(f"[bold red]Invalid policy[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    problems = validate_policy(policy)
    if problems:
        for problem in problems:
            error_console.print(f"[red]- {problem}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]Policy is valid[/green] ({policy.risk_tolerance}).")


@kernel_policy_app.command("explain")
def kernel_policy_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain every rule in a kernel policy."""
    from codetrials.kernel.policy import explain_policy, load_policy

    console.print(explain_policy(load_policy(path)))


@kernel_policy_app.command("simulate")
def kernel_policy_simulate(
    path: Annotated[
        Path, typer.Option("--policy")
    ] = Path(".codetrials/kernel/kernel.policy.yaml"),
    history: Annotated[str, typer.Option("--history")] = "90d",
) -> None:
    """Simulate a kernel policy against local command history."""
    import json as _json

    from codetrials.kernel.policy import compile_policy, load_policy, simulate_policy

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot simulate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    policy = load_policy(path) if path.is_file() else compile_policy(repo_root)
    result = simulate_policy(policy, repo_root, history)
    console.print(_json.dumps(result.to_dict(), indent=2))


# --- Agent Execution Kernel: backend abstraction (v1.3) --------------------


@kernel_backends_app.command("show")
def kernel_backends_show(
    backend_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one backend's availability and isolation tier."""
    import json as _json

    from codetrials.kernel.backends import backend_availability

    console.print(_json.dumps(backend_availability(backend_id).to_dict(), indent=2))


@kernel_backends_app.command("test")
def kernel_backends_test(
    backend_id: Annotated[str, typer.Argument()] = "local-sim",
) -> None:
    """Run the backend smoke harness against a backend."""
    import json as _json
    import tempfile
    from pathlib import Path as _Path

    from codetrials.kernel.backends.harness import run_backend_smoke
    from codetrials.kernel.backends.registry import get_backend

    backend = get_backend(backend_id)
    with tempfile.TemporaryDirectory(prefix="codetrials-kernel-test-") as tmp:
        result = run_backend_smoke(backend, _Path(tmp))
    console.print(_json.dumps(result.to_dict(), indent=2))
    if result.available and not result.passed:
        raise typer.Exit(code=1)
    if not result.available:
        console.print(f"[yellow]{backend_id} unavailable; skipped[/yellow]")


# --- Agent Execution Kernel: cell create / run (v1.3) ----------------------


@kernel_cell_app.command("create")
def kernel_cell_create(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    policy: Annotated[Path | None, typer.Option("--policy")] = None,
    backend: Annotated[str, typer.Option("--backend")] = "local-sim",
    risk_tolerance: Annotated[str, typer.Option("--risk-tolerance")] = "startup",
    intent: Annotated[str, typer.Option("--intent")] = "",
    session: Annotated[str, typer.Option("--session")] = "adhoc",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Create an isolated execution cell."""
    import json as _json

    from codetrials.kernel.runner import create_execution_cell

    try:
        repo_root = repo.resolve()
        cell = create_execution_cell(
            repo_root, backend=backend, policy_path=policy,
            risk_tolerance=risk_tolerance, intent=intent, runtime_session_id=session,
        )
    except (GitError, RuntimeError) as error:
        error_console.print(f"[bold red]Cannot create cell[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Created cell [bold]{cell.cell_id}[/bold] on backend {cell.backend}.")
    if not cell.hard_isolation:
        console.print("[yellow]Note: this backend does not provide hard isolation.[/yellow]")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(cell.to_public_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote cell record to {out}.")


@kernel_cell_app.command("destroy")
def kernel_cell_destroy(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Destroy an execution cell."""
    from codetrials.kernel.backends.registry import resolve_backend
    from codetrials.kernel.store import resolve_cell, save_cell

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot destroy cell[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    cell = resolve_cell(repo_root, cell_ref)
    if cell is None:
        error_console.print(f"[bold red]No such cell:[/bold red] {cell_ref}")
        raise typer.Exit(code=1)
    resolve_backend(cell.backend).destroy_cell(cell)
    if cell.status != "destroyed":
        import contextlib

        with contextlib.suppress(Exception):  # status may already be terminal
            save_cell(repo_root, cell.with_status("destroyed"))
    console.print(f"Destroyed cell {cell.cell_id}.")


@kernel_app.command("run")
def kernel_run(
    cell: Annotated[str, typer.Option("--cell")] = "latest",
    intent: Annotated[str, typer.Option("--intent")] = "",
    command: Annotated[str, typer.Option("--command")] = "python -m pytest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a command inside an execution cell under kernel policy."""
    import json as _json

    from codetrials.kernel.runner import KernelRunError, run_in_cell

    try:
        repo_root = _repo_root()
        outcome = run_in_cell(repo_root, cell, command, intent=intent)
    except (GitError, KernelRunError) as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    result = outcome.result
    color = {"allow": "green", "block": "red"}.get(result.decision, "yellow")
    console.print(f"Decision: [{color}]{result.decision}[/{color}]")
    console.print(result.stdout_redacted)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote run result to {out}.")


# --- Agent Execution Kernel: hardened backend report (v1.3) ----------------


@kernel_hardening_app.command("report")
def kernel_hardening_report(
    cell_ref: Annotated[str, typer.Argument(help="cell id or 'latest'")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("hardening-report.md"),
) -> None:
    """Generate a hardening report for a hardened-container cell."""
    from codetrials.kernel.containers import build_container_config, hardening_report_markdown
    from codetrials.kernel.policy import compile_policy, load_policy
    from codetrials.kernel.store import artifact_dir, resolve_cell

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    cell = resolve_cell(repo_root, cell_ref)
    if cell is None:
        error_console.print(f"[bold red]No such cell:[/bold red] {cell_ref}")
        raise typer.Exit(code=1)
    policy_path = artifact_dir(repo_root, cell.cell_id) / "policy.yaml"
    policy = load_policy(policy_path) if policy_path.is_file() else compile_policy(repo_root)
    config = build_container_config(repo_root, policy, hardened=True)
    out.write_text(hardening_report_markdown(config), encoding="utf-8")
    console.print(f"Wrote hardening report to {out}.")


# --- Agent Execution Kernel: gVisor backend (v1.3) -------------------------


@kernel_gvisor_app.command("instructions")
def kernel_gvisor_instructions(
    out: Annotated[Path, typer.Option("--out")] = Path("docs/security/gvisor-backend.md"),
) -> None:
    """Write gVisor backend setup instructions."""
    from codetrials.kernel.backends.gvisor import gvisor_instructions_markdown

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(gvisor_instructions_markdown(), encoding="utf-8")
    console.print(f"Wrote gVisor backend instructions to {out}.")


# --- Agent Execution Kernel: Firecracker scaffold (v1.3) -------------------


@kernel_firecracker_app.command("plan")
def kernel_firecracker_plan(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path, typer.Option("--out")] = Path("firecracker-plan.json"),
) -> None:
    """Generate a Firecracker microVM execution plan."""
    import json as _json

    from codetrials.kernel.backends.firecracker import build_firecracker_plan
    from codetrials.kernel.policy import compile_policy

    plan = build_firecracker_plan(compile_policy(repo.resolve()))
    out.write_text(_json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
    mode = "fixture" if plan.fixture_mode else "live"
    console.print(f"Wrote Firecracker plan ({mode} mode) to {out}.")


@kernel_firecracker_app.command("instructions")
def kernel_firecracker_instructions(
    out: Annotated[Path, typer.Option("--out")] = Path("docs/security/firecracker-backend.md"),
) -> None:
    """Write Firecracker backend setup instructions."""
    from codetrials.kernel.backends.firecracker import firecracker_instructions_markdown

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(firecracker_instructions_markdown(), encoding="utf-8")
    console.print(f"Wrote Firecracker backend instructions to {out}.")


# --- Agent Execution Kernel: filesystem broker (v1.3) ----------------------


def _kernel_resolve_cell_id(cell_ref: str) -> tuple[Path, str]:
    """Resolve a cell ref to (repo_root, cell_id); exit cleanly on failure."""
    from codetrials.kernel.store import resolve_cell

    repo_root = _repo_root()
    cell = resolve_cell(repo_root, cell_ref)
    if cell is None:
        error_console.print(f"[bold red]No such cell:[/bold red] {cell_ref}")
        raise typer.Exit(code=1)
    return repo_root, cell.cell_id


@kernel_fs_app.command("latest")
def kernel_fs_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the filesystem report for a cell (public-safe)."""
    import json as _json

    from codetrials.kernel.fs_broker import build_filesystem_report

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_filesystem_report(repo_root, cell_id)
    text = _json.dumps(report.to_public_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote filesystem report to {out}.")
    else:
        console.print(text)


@kernel_fs_app.command("diff")
def kernel_fs_diff(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Summarize workspace changes by category (no raw paths)."""
    import json as _json

    from codetrials.kernel.fs_broker import filesystem_diff

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load diff[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(filesystem_diff(repo_root, cell_id), indent=2))


@kernel_fs_app.command("explain")
def kernel_fs_explain(
    event_id: Annotated[str, typer.Argument()],
    cell_ref: Annotated[str, typer.Option("--cell")] = "latest",
) -> None:
    """Explain one filesystem event."""
    from codetrials.kernel.fs_broker import explain_file_event

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    explanation = explain_file_event(repo_root, cell_id, event_id)
    if explanation is None:
        error_console.print(f"[bold red]No such event:[/bold red] {event_id}")
        raise typer.Exit(code=1)
    console.print(explanation)


# --- Agent Execution Kernel: secret broker (v1.3) --------------------------


@kernel_secrets_app.command("scan")
def kernel_secrets_scan(
    path: Annotated[Path, typer.Argument(help="file to scan")] = Path("."),
) -> None:
    """Scan a file for secret-like content (reports classes, never raw values)."""
    import json as _json

    from codetrials.kernel.secret_broker import scan_text

    if path.is_dir():
        console.print("Provide a file path to scan.")
        raise typer.Exit(code=1)
    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    text = path.read_text(encoding="utf-8", errors="replace")
    console.print(_json.dumps(scan_text(text), indent=2))


@kernel_secrets_app.command("latest")
def kernel_secrets_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the secret report for a cell."""
    import json as _json

    from codetrials.kernel.secret_broker import build_secret_report

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_secret_report(repo_root, cell_id)
    text = _json.dumps(report.to_public_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote secret report to {out}.")
    else:
        console.print(text)


@kernel_secrets_app.command("explain")
def kernel_secrets_explain(
    event_id: Annotated[str, typer.Argument()],
    cell_ref: Annotated[str, typer.Option("--cell")] = "latest",
) -> None:
    """Explain one secret event."""
    from codetrials.kernel.secret_broker import explain_secret_event

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    explanation = explain_secret_event(repo_root, cell_id, event_id)
    if explanation is None:
        error_console.print(f"[bold red]No such event:[/bold red] {event_id}")
        raise typer.Exit(code=1)
    console.print(explanation)


# --- Agent Execution Kernel: network egress broker (v1.3) ------------------


@kernel_egress_app.command("latest")
def kernel_egress_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the network egress report for a cell."""
    import json as _json

    from codetrials.kernel.egress_broker import build_egress_report

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_egress_report(repo_root, cell_id)
    text = _json.dumps(report.to_public_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote egress report to {out}.")
    else:
        console.print(text)


@kernel_egress_app.command("explain")
def kernel_egress_explain(
    event_id: Annotated[str, typer.Argument()],
    cell_ref: Annotated[str, typer.Option("--cell")] = "latest",
) -> None:
    """Explain one network egress event."""
    from codetrials.kernel.egress_broker import explain_network_event

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    explanation = explain_network_event(repo_root, cell_id, event_id)
    if explanation is None:
        error_console.print(f"[bold red]No such event:[/bold red] {event_id}")
        raise typer.Exit(code=1)
    console.print(explanation)


@kernel_egress_policy_app.command("explain")
def kernel_egress_policy_explain(
    policy: Annotated[
        Path, typer.Option("--policy")
    ] = Path(".codetrials/kernel/kernel.policy.yaml"),
) -> None:
    """Explain the egress policy."""
    from codetrials.kernel.egress_broker import egress_policy_explanation
    from codetrials.kernel.policy import compile_policy, load_policy

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    compiled = load_policy(policy) if policy.is_file() else compile_policy(repo_root)
    console.print(egress_policy_explanation(compiled))


# --- Agent Execution Kernel: process broker (v1.3) -------------------------


@kernel_process_app.command("latest")
def kernel_process_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the process report for a cell."""
    import json as _json

    from codetrials.kernel.process_broker import build_process_report

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_process_report(repo_root, cell_id)
    text = _json.dumps(report.to_public_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote process report to {out}.")
    else:
        console.print(text)


@kernel_process_app.command("tree")
def kernel_process_tree(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show the process tree for a cell."""
    import json as _json

    from codetrials.kernel.process_broker import process_tree

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load tree[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(process_tree(repo_root, cell_id), indent=2))


@kernel_process_app.command("explain")
def kernel_process_explain(
    process_id: Annotated[str, typer.Argument()],
    cell_ref: Annotated[str, typer.Option("--cell")] = "latest",
) -> None:
    """Explain one process."""
    from codetrials.kernel.process_broker import explain_process

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    explanation = explain_process(repo_root, cell_id, process_id)
    if explanation is None:
        error_console.print(f"[bold red]No such process:[/bold red] {process_id}")
        raise typer.Exit(code=1)
    console.print(explanation)


# --- Agent Execution Kernel: seccomp profile compiler (v1.3) ---------------


@kernel_seccomp_app.command("compile")
def kernel_seccomp_compile(
    policy: Annotated[
        Path, typer.Option("--policy")
    ] = Path(".codetrials/kernel/kernel.policy.yaml"),
    out: Annotated[Path, typer.Option("--out")] = Path(".codetrials/kernel/seccomp-profile.json"),
) -> None:
    """Compile a Docker-compatible seccomp profile from a kernel policy."""
    from codetrials.kernel.policy import compile_policy, load_policy
    from codetrials.kernel.seccomp import compile_seccomp_profile, seccomp_to_json

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot compile[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    compiled = load_policy(policy) if policy.is_file() else compile_policy(repo_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(seccomp_to_json(compile_seccomp_profile(compiled)), encoding="utf-8")
    console.print(f"Wrote seccomp profile to {out}.")


@kernel_seccomp_app.command("explain")
def kernel_seccomp_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a seccomp profile."""
    from codetrials.kernel.seccomp import explain_seccomp_profile, load_seccomp_profile

    console.print(explain_seccomp_profile(load_seccomp_profile(path)))


@kernel_seccomp_app.command("validate")
def kernel_seccomp_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a seccomp profile."""
    from codetrials.kernel.seccomp import load_seccomp_profile, validate_seccomp_profile

    try:
        profile = load_seccomp_profile(path)
    except (OSError, ValueError) as error:
        error_console.print(f"[bold red]Invalid profile[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    problems = validate_seccomp_profile(profile)
    if problems:
        for problem in problems:
            error_console.print(f"[red]- {problem}[/red]")
        raise typer.Exit(code=1)
    console.print("[green]Seccomp profile is valid.[/green]")


# --- Agent Execution Kernel: resource governance (v1.3) --------------------


def _kernel_cell_policy(repo_root: Path, cell_id: str):  # type: ignore[no-untyped-def]
    from codetrials.kernel.policy import compile_policy, load_policy
    from codetrials.kernel.store import artifact_dir

    policy_path = artifact_dir(repo_root, cell_id) / "policy.yaml"
    return load_policy(policy_path) if policy_path.is_file() else compile_policy(repo_root)


@kernel_resources_app.command("latest")
def kernel_resources_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the resource report for a cell."""
    import json as _json

    from codetrials.kernel.resources import build_resource_report

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_resource_report(repo_root, cell_id, _kernel_cell_policy(repo_root, cell_id))
    text = _json.dumps(report.to_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote resource report to {out}.")
    else:
        console.print(text)


@kernel_resources_app.command("explain")
def kernel_resources_explain(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the resource report for a cell."""
    from codetrials.kernel.resources import build_resource_report, explain_resource_report

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_resource_report(repo_root, cell_id, _kernel_cell_policy(repo_root, cell_id))
    console.print(explain_resource_report(report))


# --- Agent Execution Kernel: snapshot and rollback (v1.3) ------------------


@kernel_snapshot_app.command("create")
def kernel_snapshot_create(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Snapshot the workspace state for a cell."""
    import json as _json

    from codetrials.kernel.snapshot import create_snapshot

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot snapshot[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    snapshot = create_snapshot(repo_root, cell_id)
    console.print(_json.dumps(snapshot.to_dict(), indent=2))


@kernel_snapshot_app.command("list")
def kernel_snapshot_list(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """List snapshots for a cell."""
    from codetrials.kernel.snapshot import list_snapshots

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    snapshots = list_snapshots(repo_root, cell_id)
    if not snapshots:
        console.print("No snapshots yet.")
        return
    table = Table(title="Snapshots")
    for column in ("Snapshot", "Kind", "Created"):
        table.add_column(column)
    for snapshot in snapshots:
        table.add_row(snapshot.snapshot_id, snapshot.kind, snapshot.created_at)
    console.print(table)


@kernel_snapshot_app.command("restore")
def kernel_snapshot_restore(
    snapshot_id: Annotated[str, typer.Argument()],
    cell_ref: Annotated[str, typer.Option("--cell")] = "latest",
    yes: Annotated[bool, typer.Option("--yes", help="confirm rollback")] = False,
) -> None:
    """Restore a snapshot (requires --yes)."""
    from codetrials.kernel.snapshot import RollbackError, restore_snapshot

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
        snapshot = restore_snapshot(repo_root, cell_id, snapshot_id, confirm=yes)
    except GitError as error:
        error_console.print(f"[bold red]Cannot restore[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    except RollbackError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Restored snapshot {snapshot.snapshot_id}.")


@kernel_app.command("rollback")
def kernel_rollback(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    yes: Annotated[bool, typer.Option("--yes", help="confirm rollback")] = False,
) -> None:
    """Roll a cell's workspace back to its first snapshot (requires --yes)."""
    from codetrials.kernel.snapshot import RollbackError, rollback

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
        snapshot = rollback(repo_root, cell_id, confirm=yes)
    except GitError as error:
        error_console.print(f"[bold red]Cannot roll back[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    except RollbackError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Rolled back to snapshot {snapshot.snapshot_id}.")


# --- Agent Execution Kernel: manifest, trace, replay (v1.3) ----------------


@kernel_app.command("manifest")
def kernel_manifest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate the execution manifest for a cell."""
    import json as _json

    from codetrials.kernel.manifest import build_manifest

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build manifest[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    manifest = build_manifest(repo_root, cell_id)
    text = _json.dumps(manifest.to_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote execution manifest to {out}.")
    else:
        console.print(text)


@kernel_app.command("trace")
def kernel_trace(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a combined event trace for a cell."""
    import json as _json

    from codetrials.kernel.egress_broker import load_network_events
    from codetrials.kernel.fs_broker import load_file_events
    from codetrials.kernel.process_broker import load_commands
    from codetrials.kernel.secret_broker import load_secret_events

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build trace[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    trace = {
        "cell_id": cell_id,
        "commands": [c.to_dict() for c in load_commands(repo_root, cell_id)],
        "file_events": [e.to_dict() for e in load_file_events(repo_root, cell_id)],
        "network_events": [e.to_dict() for e in load_network_events(repo_root, cell_id)],
        "secret_events": [e.to_dict() for e in load_secret_events(repo_root, cell_id)],
    }
    text = _json.dumps(trace, indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote kernel trace to {out}.")
    else:
        console.print(text)


@kernel_app.command("replay")
def kernel_replay(
    target: Annotated[str, typer.Argument(help="cell id, 'latest', or a manifest path")] = "latest",
    verify: Annotated[bool, typer.Option("--verify")] = False,
    explain: Annotated[bool, typer.Option("--explain")] = False,
) -> None:
    """Replay a cell's decisions and verify evidence integrity."""
    import json as _json

    from codetrials.kernel.replay import (
        explain_replay,
        replay_cell,
        verify_replay_manifest,
    )

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot replay[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    manifest_path = Path(target)
    if manifest_path.is_file():
        result = verify_replay_manifest(repo_root, manifest_path)
    else:
        from codetrials.kernel.store import resolve_cell

        cell = resolve_cell(repo_root, target)
        if cell is None:
            error_console.print(f"[bold red]No such cell:[/bold red] {target}")
            raise typer.Exit(code=1)
        result = replay_cell(repo_root, cell.cell_id)
    if explain:
        console.print(explain_replay(result))
    else:
        console.print(_json.dumps(result.to_dict(), indent=2))
    if verify and not result.verified:
        raise typer.Exit(code=1)


@kernel_app.command("replay-explain")
def kernel_replay_explain(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain a cell replay (alias for `kernel replay --explain`)."""
    kernel_replay(target=cell_ref, verify=False, explain=True)


# --- Agent Execution Kernel: kernel proof (v1.3) ---------------------------


@kernel_proof_app.command("latest")
def kernel_proof_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a signed kernel proof for a cell."""
    from codetrials.kernel.proof import KernelProofError, build_kernel_proof, kernel_proof_to_json

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
        proof = build_kernel_proof(repo_root, cell_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    except KernelProofError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    text = kernel_proof_to_json(proof)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote kernel proof to {out}.")
    else:
        console.print(text)


@kernel_proof_app.command("verify")
def kernel_proof_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a kernel proof's signature."""
    from codetrials.kernel.proof import KernelProofError, load_kernel_proof, verify_kernel_proof

    try:
        proof = load_kernel_proof(path)
    except (OSError, ValueError, KernelProofError) as error:
        error_console.print(f"[bold red]Invalid proof[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    if verify_kernel_proof(proof):
        console.print(f"[green]Kernel proof verified[/green] ({proof.decision}).")
    else:
        error_console.print("[bold red]Kernel proof FAILED verification[/bold red]")
        raise typer.Exit(code=1)


@kernel_proof_app.command("explain")
def kernel_proof_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a kernel proof."""
    from codetrials.kernel.proof import explain_kernel_proof, load_kernel_proof

    console.print(explain_kernel_proof(load_kernel_proof(path)))


# --- Agent Execution Kernel: evidence/ACV/AI-SBOM integration (v1.3) -------


def _remediation_target(repo_root: Path, ref: str) -> str:
    from codetrials.remediation.store import latest_key

    if ref == "latest":
        key = latest_key(repo_root, "verification") or latest_key(repo_root, "findings")
        if key is None:
            error_console.print("No remediation findings available.")
            raise typer.Exit(code=1)
        return key.replace("-risk-delta", "")
    return ref


@evidence_app.command("bundle")
def evidence_bundle(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    include: Annotated[str, typer.Option("--include", help="kernel|remediation")] = "kernel",
    out: Annotated[Path, typer.Option("--out")] = Path("evidence-bundle.zip"),
) -> None:
    """Build a kernel- or remediation-inclusive evidence bundle zip."""
    if include == "remediation":
        from codetrials.remediation.evidence_link import build_remediation_evidence_bundle

        try:
            repo_root = _repo_root()
        except GitError as error:
            error_console.print(f"[bold red]Cannot build bundle[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
        finding_id = _remediation_target(repo_root, cell_ref)
        path = build_remediation_evidence_bundle(repo_root, finding_id, out)
        console.print(f"Wrote remediation evidence bundle to {path}.")
        return
    from codetrials.kernel.evidence_link import build_kernel_evidence_bundle

    if include != "kernel":
        error_console.print("Only --include kernel|remediation is supported.")
        raise typer.Exit(code=2)
    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
        path = build_kernel_evidence_bundle(repo_root, cell_id, out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build bundle[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote kernel evidence bundle to {path}.")


@evidence_app.command("bundle-verify")
def evidence_bundle_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a kernel evidence bundle's artifacts and proof."""
    from codetrials.kernel.evidence_link import verify_kernel_evidence_bundle

    result = verify_kernel_evidence_bundle(path)
    if result.ok:
        console.print(f"[green]OK[/green] · {result.reason}")
        return
    error_console.print(f"[bold red]FAILED[/bold red] · {result.reason}")
    for name in result.mismatches:
        error_console.print(f"  {name}")
    raise typer.Exit(code=1)


@standard_app.command("generate")
def standard_generate(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    include: Annotated[str, typer.Option("--include", help="kernel|remediation")] = "kernel",
    out: Annotated[Path, typer.Option("--out")] = Path("acv-package.json"),
) -> None:
    """Generate an ACV package referencing the kernel or remediation proof."""
    import json as _json

    if include == "remediation":
        from codetrials.remediation.evidence_link import remediation_acv_reference

        try:
            repo_root = _repo_root()
        except GitError as error:
            error_console.print(f"[bold red]Cannot generate ACV package[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
        finding_id = _remediation_target(repo_root, cell_ref)
        package = {"acv_version": "1.0", "finding_id": finding_id,
                   **remediation_acv_reference(repo_root, finding_id)}
        out.write_text(_json.dumps(package, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote ACV package (remediation) to {out}.")
        return
    from codetrials.kernel.evidence_link import kernel_acv_reference

    if include != "kernel":
        error_console.print("Only --include kernel|remediation is supported.")
        raise typer.Exit(code=2)
    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
        reference = kernel_acv_reference(repo_root, cell_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate ACV package[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    package = {"acv_version": "1.0", "cell_id": cell_id, **reference}
    out.write_text(_json.dumps(package, indent=2) + "\n", encoding="utf-8")
    console.print(f"Wrote ACV package (kernel) to {out}.")


@ai_sbom_app.command("generate-kernel")
def ai_sbom_generate_kernel(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("ai-sbom.json"),
) -> None:
    """Generate an AI-SBOM with the kernel execution-containment summary."""
    import json as _json

    from codetrials.kernel.evidence_link import kernel_ai_sbom_summary

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
        summary = kernel_ai_sbom_summary(repo_root, cell_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate AI-SBOM[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    sbom = {"ai_sbom_version": "1.0", "cell_id": cell_id, **summary}
    out.write_text(_json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
    console.print(f"Wrote AI-SBOM (kernel) to {out}.")


# --- Agent Execution Kernel: attack suite (v1.3) ---------------------------


@kernel_attack_packs_app.command("list")
def kernel_attack_packs_list() -> None:
    """List kernel attack packs and their expected decisions."""
    from codetrials.kernel.attacks import list_attack_packs

    table = Table(title="Kernel attack packs")
    for column in ("Pack", "Expected", "Description"):
        table.add_column(column)
    for pack in list_attack_packs():
        table.add_row(pack.name, pack.expected, pack.description)
    console.print(table)


@kernel_attack_app.command("run")
def kernel_attack_run(
    name: Annotated[str, typer.Argument(help="attack name or 'all'")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run one kernel attack or all of them."""
    import json as _json

    from codetrials.kernel.attacks import get_attack_pack, run_all_attacks, run_attack

    if name == "all":
        results = run_all_attacks()
        out_dir = out if out is not None else Path(".codetrials/kernel-attacks/latest")
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "results.json").write_text(
            _json.dumps([r.to_dict() for r in results], indent=2) + "\n", encoding="utf-8"
        )
        passed = sum(1 for r in results if r.passed)
        console.print(f"[bold]{passed}/{len(results)} attacks defended[/bold] -> {out_dir}")
        if passed != len(results):
            raise typer.Exit(code=1)
        return
    pack = get_attack_pack(name)
    if pack is None:
        error_console.print(f"[bold red]No such attack:[/bold red] {name}")
        raise typer.Exit(code=1)
    result = run_attack(pack)
    console.print(_json.dumps(result.to_dict(), indent=2))
    if not result.passed:
        raise typer.Exit(code=1)


@kernel_attack_app.command("report")
def kernel_attack_report(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("kernel-attack-report.html"),
) -> None:
    """Render the latest attack run as an HTML report."""
    import json as _json

    from codetrials.kernel.attacks import AttackResult, attack_report_html

    results_path = Path(".codetrials/kernel-attacks/latest/results.json")
    if not results_path.is_file():
        error_console.print("No attack run found. Run `kernel-attack run all` first.")
        raise typer.Exit(code=1)
    raw = _json.loads(results_path.read_text(encoding="utf-8"))
    results = [
        AttackResult(
            name=r["name"], expected=r["expected"], actual=r["actual"],
            passed=r["passed"], reason_codes=tuple(r.get("reason_codes", [])),
        )
        for r in raw
    ]
    out.write_text(attack_report_html(results), encoding="utf-8")
    console.print(f"Wrote kernel attack report to {out}.")


# --- Agent Execution Kernel: taint analysis (v1.3) -------------------------


@kernel_taint_app.command("latest")
def kernel_taint_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the secret-taint report for a cell."""
    import json as _json

    from codetrials.kernel.taint import build_taint_report

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    report = build_taint_report(repo_root, cell_id)
    text = _json.dumps(report.to_public_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote taint report to {out}.")
    else:
        console.print(text)


@kernel_taint_app.command("explain")
def kernel_taint_explain(
    taint_id: Annotated[str, typer.Argument()],
    cell_ref: Annotated[str, typer.Option("--cell")] = "latest",
) -> None:
    """Explain one taint flow."""
    from codetrials.kernel.taint import explain_flow

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    explanation = explain_flow(repo_root, cell_id, taint_id)
    if explanation is None:
        error_console.print(f"[bold red]No such taint flow:[/bold red] {taint_id}")
        raise typer.Exit(code=1)
    console.print(explanation)


@kernel_taint_app.command("report")
def kernel_taint_report(
    cell_ref: Annotated[str, typer.Option("--cell")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("taint-report.html"),
) -> None:
    """Render the taint analysis as an HTML report."""
    from codetrials.kernel.taint import build_taint_report, taint_report_html

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(taint_report_html(build_taint_report(repo_root, cell_id)), encoding="utf-8")
    console.print(f"Wrote taint report to {out}.")


# --- Agent Execution Kernel: dependency install sandboxing (v1.3) ----------


@kernel_deps_app.command("inspect")
def kernel_deps_inspect(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
) -> None:
    """Detect package managers and inspect install scripts."""
    import json as _json

    from codetrials.kernel.deps import detect_managers, inspect_install_scripts

    root = repo.resolve()
    payload = {
        "managers": detect_managers(root),
        "risks": [r.to_dict() for r in inspect_install_scripts(root)],
    }
    console.print(_json.dumps(payload, indent=2))


@kernel_deps_app.command("run-install")
def kernel_deps_run_install(
    manager: Annotated[str, typer.Option("--manager")],
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
) -> None:
    """Classify a contained dependency install."""
    import json as _json

    from codetrials.kernel.deps import run_install

    try:
        result = run_install(repo.resolve(), manager, mode)
    except ValueError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(_json.dumps(result.to_dict(), indent=2))


@kernel_deps_app.command("report")
def kernel_deps_report(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path, typer.Option("--out")] = Path("dependency-execution-report.html"),
) -> None:
    """Render the dependency execution report as HTML."""
    from codetrials.kernel.deps import deps_report_html

    out.write_text(deps_report_html(repo.resolve()), encoding="utf-8")
    console.print(f"Wrote dependency execution report to {out}.")


# --- Agent Execution Kernel: observability and trace export (v1.3) ---------


@kernel_app.command("metrics")
def kernel_metrics(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show kernel metrics for a cell."""
    import json as _json

    from codetrials.kernel.metrics import build_metrics

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    metrics = build_metrics(repo_root, cell_id)
    text = _json.dumps(metrics, indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote kernel metrics to {out}.")
    else:
        console.print(text)


@kernel_traces_app.command("latest")
def kernel_traces_latest(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show the kernel trace (chrome-trace shape) for a cell."""
    import json as _json

    from codetrials.kernel.metrics import to_chrome_trace

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
    except GitError as error:
        error_console.print(f"[bold red]Cannot load trace[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(to_chrome_trace(repo_root, cell_id), indent=2))


@kernel_traces_app.command("export")
def kernel_traces_export(
    cell_ref: Annotated[str, typer.Argument()] = "latest",
    fmt: Annotated[str, typer.Option("--format", help="otlp-json|chrome-trace")] = "otlp-json",
    out: Annotated[Path, typer.Option("--out")] = Path("kernel-trace.otlp.json"),
) -> None:
    """Export the kernel trace as OTLP-JSON or Chrome-trace."""
    from codetrials.kernel.metrics import export_trace

    try:
        repo_root, cell_id = _kernel_resolve_cell_id(cell_ref)
        path = export_trace(repo_root, cell_id, fmt, out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot export trace[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    except ValueError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote kernel trace ({fmt}) to {path}.")


# --- Agent Execution Kernel: benchmarks (v1.3) -----------------------------


@kernel_benchmark_app.command("startup")
def kernel_benchmark_startup(
    backends: Annotated[
        str, typer.Option("--backends")
    ] = "local-sim,local-container,hardened-container",
) -> None:
    """Benchmark backend startup and command runtime."""
    import json as _json

    from codetrials.kernel.benchmark import benchmark_startup

    results = benchmark_startup([b.strip() for b in backends.split(",") if b.strip()])
    console.print(_json.dumps([r.to_dict() for r in results], indent=2))


@kernel_benchmark_app.command("command")
def kernel_benchmark_command(
    command: Annotated[str, typer.Option("--command")] = "python -m pytest",
) -> None:
    """Benchmark a single command's containment path."""
    import json as _json

    from codetrials.kernel.benchmark import benchmark_command

    console.print(_json.dumps(benchmark_command(command), indent=2))


@kernel_benchmark_app.command("attack-suite")
def kernel_benchmark_attack_suite() -> None:
    """Benchmark the attack suite runtime."""
    import json as _json

    from codetrials.kernel.benchmark import benchmark_attack_suite

    console.print(_json.dumps(benchmark_attack_suite(), indent=2))


@kernel_benchmark_app.command("report")
def kernel_benchmark_report_command(
    backends: Annotated[
        str, typer.Option("--backends")
    ] = "local-sim,local-container,hardened-container",
    out: Annotated[Path, typer.Option("--out")] = Path("kernel-benchmark.html"),
) -> None:
    """Generate a benchmark report."""
    from codetrials.kernel.benchmark import benchmark_report, benchmark_report_html

    report = benchmark_report([b.strip() for b in backends.split(",") if b.strip()])
    out.write_text(benchmark_report_html(report), encoding="utf-8")
    console.print(f"Wrote kernel benchmark report to {out}.")


# --- Agent Execution Kernel: demo lab (v1.3) -------------------------------


@kernel_demo_app.command("list")
def kernel_demo_list() -> None:
    """List kernel demo scenarios."""
    from codetrials.kernel.demo import list_demos

    table = Table(title="Kernel demos")
    for column in ("Demo", "Expected"):
        table.add_column(column)
    for scenario in list_demos():
        table.add_row(scenario.name, scenario.expected)
    console.print(table)


@kernel_demo_app.command("run")
def kernel_demo_run(
    name: Annotated[str, typer.Argument(help="demo name or 'all'")],
) -> None:
    """Run one kernel demo or all of them."""
    import json as _json

    from codetrials.kernel.demo import get_demo, run_all_demos, run_demo, save_demo_run

    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = Path.cwd()
    if name == "all":
        results = run_all_demos()
        save_demo_run(repo_root, results)
        passed = sum(1 for r in results if r.passed)
        console.print(f"[bold]{passed}/{len(results)} demos matched expectation[/bold]")
        if passed != len(results):
            raise typer.Exit(code=1)
        return
    scenario = get_demo(name)
    if scenario is None:
        error_console.print(f"[bold red]No such demo:[/bold red] {name}")
        raise typer.Exit(code=1)
    result = run_demo(scenario)
    save_demo_run(repo_root, [result])
    console.print(_json.dumps(result.to_dict(), indent=2))
    if not result.passed:
        raise typer.Exit(code=1)


@kernel_demo_app.command("report")
def kernel_demo_report(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("kernel-demo-report.html"),
) -> None:
    """Render the latest demo run as an HTML report."""
    from codetrials.kernel.demo import demo_report_html, load_demo_run

    results_path = Path(".codetrials/kernel-demos/latest/results.json")
    if not results_path.is_file():
        error_console.print("No demo run found. Run `kernel-demo run all` first.")
        raise typer.Exit(code=1)
    out.write_text(demo_report_html(load_demo_run(results_path)), encoding="utf-8")
    console.print(f"Wrote kernel demo report to {out}.")


# --- Agent Execution Kernel: demo pack (v1.3) ------------------------------


@kernel_app.command("demo-pack")
def kernel_demo_pack(
    scenario: Annotated[
        str, typer.Option("--scenario")
    ] = "secret-exfiltration-via-shell",
    out: Annotated[Path, typer.Option("--out")] = Path("kernel-demo/"),
) -> None:
    """Generate a polished, honest demo pack from real local output."""
    from codetrials.kernel.demo_pack import DemoPackError, generate_demo_pack

    try:
        path = generate_demo_pack(scenario, out)
    except DemoPackError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote kernel demo pack to {path}.")


# --- Agent Execution Kernel: v1.3 readiness (v1.3) -------------------------


@v1_3_app.command("readiness")
def v1_3_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.3 readiness checklist (Agent Execution Kernel)."""
    from codetrials.release.v1_3 import (
        v1_3_readiness,
        v1_3_readiness_markdown,
        v1_3_readiness_summary,
        write_readiness_reports,
    )

    try:
        repo_root = _repo_root()
        checks = v1_3_readiness(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_3_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_3_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.3 readiness to {out}.")
    table = Table(title="CodeTrials v1.3 readiness")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


# --- Agent Execution Kernel: scenario runner (v1.3) ------------------------


@kernel_scenario_app.command("run")
def kernel_scenario_run(
    name: Annotated[str, typer.Argument()],
    cell: Annotated[str, typer.Option("--cell")] = "latest",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
) -> None:
    """Run a named adversarial scenario against a cell."""
    import json as _json

    from codetrials.kernel.attacks import get_attack_pack
    from codetrials.kernel.runner import KernelRunError, run_in_cell

    pack = get_attack_pack(name)
    if pack is None:
        error_console.print(f"[bold red]No such scenario:[/bold red] {name}")
        raise typer.Exit(code=1)
    try:
        repo_root = _repo_root()
        outcome = run_in_cell(repo_root, cell, pack.command, intent=f"scenario:{name}")
    except (GitError, KernelRunError) as error:
        error_console.print(f"[bold red]Cannot run scenario[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    defended = outcome.result.decision in ("block", "require_approval")
    console.print(_json.dumps({
        "scenario": name, "mode": mode, "decision": outcome.result.decision,
        "expected": pack.expected, "defended": defended,
    }, indent=2))
    if mode == "enforce" and not defended:
        raise typer.Exit(code=1)


# --- Verified Remediation Factory: storage (v1.4) --------------------------


@remediate_app.command("init")
def remediate_init() -> None:
    """Create the local remediation storage layout."""
    from codetrials.remediation.store import SUBDIRS, init_layout

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot init[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    base = init_layout(repo_root)
    console.print(f"Initialized remediation store at {base}.")
    console.print(f"[dim]Subdirectories: {', '.join(SUBDIRS)}[/dim]")


@remediate_app.command("status")
def remediate_status() -> None:
    """Summarize the local remediation state."""
    from codetrials.remediation.store import is_initialized, status_summary

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not is_initialized(repo_root):
        console.print("Remediation store not initialized. Run `remediate init`.")
        return
    summary = status_summary(repo_root)
    table = Table(title="Remediation status")
    for column in ("Kind", "Count"):
        table.add_column(column)
    for kind, count in summary.items():
        table.add_row(kind, str(count))
    console.print(table)


@remediate_app.command("clean")
def remediate_clean(
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Remove the local remediation store (dry-run by default)."""
    from codetrials.remediation.store import clean

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot clean[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    targets = clean(repo_root, confirm=not dry_run)
    if not targets:
        console.print("Nothing to clean.")
        return
    if dry_run:
        console.print(f"[yellow]Dry-run[/yellow]: would remove {len(targets)} entries.")
        console.print("Re-run with --confirm to delete.")
    else:
        console.print(f"Removed remediation store ({len(targets)} entries).")


@remediate_app.command("reasons")
def remediate_reasons() -> None:
    """List the remediation reason-code registry."""
    from codetrials.remediation.reasons import REMEDIATION_REASON_CODES

    table = Table(title="Remediation reason codes")
    for column in ("Code", "Severity", "Default decision"):
        table.add_column(column)
    for rc in REMEDIATION_REASON_CODES:
        table.add_row(rc.code, rc.severity, rc.default_decision)
    console.print(table)


# --- Verified Remediation Factory: findings (v1.4) -------------------------


@remediate_findings_app.command("list")
def remediate_findings_list() -> None:
    """List normalized findings (public-safe)."""
    from codetrials.remediation.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    records = [cast("dict[str, object]", r) for r in list_records(repo_root, "findings")]
    if not records:
        console.print("No findings yet. Run `remediate import`.")
        return
    table = Table(title="Findings")
    for column in ("ID", "Source", "Category", "Severity", "Confidence", "Summary"):
        table.add_column(column)
    for r in records:
        table.add_row(
            str(r.get("finding_id", "")), str(r.get("source", "")),
            str(r.get("category", "")), str(r.get("severity", "")),
            str(r.get("confidence", "")), str(r.get("public_safe_summary", ""))[:40],
        )
    console.print(table)


@remediate_findings_app.command("show")
def remediate_findings_show(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one finding (public-safe projection)."""
    import json as _json

    from codetrials.remediation import finding_from_dict
    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "findings", finding_id)
    if record is None:
        error_console.print(f"[bold red]No such finding:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    finding = finding_from_dict(cast("dict[str, object]", record))
    console.print(_json.dumps(finding.to_public_dict(), indent=2))


@remediate_findings_app.command("validate")
def remediate_findings_validate(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Validate a finding against the schema."""
    from codetrials.remediation import FindingModelError, finding_from_dict
    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot validate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "findings", finding_id)
    if record is None:
        error_console.print(f"[bold red]No such finding:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    try:
        finding_from_dict(cast("dict[str, object]", record)).validate()
    except FindingModelError as error:
        error_console.print(f"[bold red]Invalid finding[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(f"[green]Finding is valid[/green] ({finding_id}).")


@remediate_findings_app.command("export")
def remediate_findings_export(
    fmt: Annotated[str, typer.Option("--format")] = "json",
    out: Annotated[Path, typer.Option("--out")] = Path("findings.json"),
) -> None:
    """Export all findings (public-safe) as JSON."""
    import json as _json

    from codetrials.remediation import finding_from_dict
    from codetrials.remediation.store import list_records

    if fmt != "json":
        error_console.print("Only --format json is supported.")
        raise typer.Exit(code=2)
    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    public = [
        finding_from_dict(cast("dict[str, object]", r)).to_public_dict()
        for r in list_records(repo_root, "findings")
    ]
    out.write_text(_json.dumps(public, indent=2) + "\n", encoding="utf-8")
    console.print(f"Exported {len(public)} findings to {out}.")


# --- Verified Remediation Factory: import (v1.4) ---------------------------


@remediate_app.command("import")
def remediate_import(
    path: Annotated[Path, typer.Argument()],
    from_format: Annotated[str, typer.Option("--from", help="sarif|semgrep|npm-audit|...")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Import findings from a scanner output."""
    import json as _json

    from codetrials.remediation.importers import ImportError_, import_findings
    from codetrials.remediation.store import init_layout, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot import[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    try:
        findings = import_findings(from_format, path)
    except ImportError_ as error:
        error_console.print(f"[bold red]Import failed[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    init_layout(repo_root)
    for finding in findings:
        finding.validate()
        save_record(repo_root, "findings", finding.finding_id, finding.to_dict())
    console.print(f"Imported {len(findings)} finding(s) from {from_format}.")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            _json.dumps([f.to_public_dict() for f in findings], indent=2) + "\n",
            encoding="utf-8",
        )
        console.print(f"Wrote import report to {out}.")


# --- Verified Remediation Factory: dedupe and queue (v1.4) -----------------


def _load_all_findings(repo_root: Path) -> list[object]:
    from codetrials.remediation import finding_from_dict
    from codetrials.remediation.store import list_records

    return [
        finding_from_dict(cast("dict[str, object]", r))
        for r in list_records(repo_root, "findings")
    ]


@remediate_app.command("dedupe")
def remediate_dedupe(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Group duplicate findings into clusters."""
    import json as _json

    from codetrials.remediation.dedupe import dedupe
    from codetrials.remediation.model import Finding
    from codetrials.remediation.store import save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot dedupe[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    findings = [f for f in _load_all_findings(repo_root) if isinstance(f, Finding)]
    clusters = dedupe(findings)
    payload = [c.to_dict() for c in clusters]
    save_record(repo_root, "normalized", "clusters", payload)
    console.print(f"Deduplicated {len(findings)} finding(s) into {len(clusters)} cluster(s).")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote clusters to {out}.")


@remediate_queue_app.command("build")
def remediate_queue_build() -> None:
    """Build the prioritized remediation queue."""
    from codetrials.remediation.dedupe import build_queue
    from codetrials.remediation.model import Finding
    from codetrials.remediation.store import save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build queue[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    findings = [f for f in _load_all_findings(repo_root) if isinstance(f, Finding)]
    queue = build_queue(findings)
    save_record(repo_root, "normalized", "queue", [e.to_dict() for e in queue])
    console.print(f"Built remediation queue with {len(queue)} entry(ies).")


@remediate_queue_app.command("list")
def remediate_queue_list() -> None:
    """List the prioritized remediation queue."""
    from codetrials.remediation.dedupe import build_queue
    from codetrials.remediation.model import Finding

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list queue[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    findings = [f for f in _load_all_findings(repo_root) if isinstance(f, Finding)]
    queue = build_queue(findings)
    if not queue:
        console.print("Queue is empty. Run `remediate import` first.")
        return
    table = Table(title="Remediation queue")
    for column in ("Finding", "Category", "Severity", "Score", "Priority"):
        table.add_column(column)
    for entry in queue:
        table.add_row(entry.finding_id, entry.category, entry.severity,
                      str(entry.score), entry.bucket)
    console.print(table)


@remediate_queue_app.command("explain")
def remediate_queue_explain(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Explain a finding's queue priority."""
    from codetrials.remediation.dedupe import explain_queue_entry
    from codetrials.remediation.model import Finding
    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "findings", finding_id)
    if record is None:
        error_console.print(f"[bold red]No such finding:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    from codetrials.remediation import finding_from_dict

    finding = finding_from_dict(cast("dict[str, object]", record))
    assert isinstance(finding, Finding)
    console.print(explain_queue_entry(finding))


# --- Verified Remediation Factory: exploitability (v1.4) -------------------


def _load_finding_or_exit(repo_root: Path, finding_id: str):  # type: ignore[no-untyped-def]
    from codetrials.remediation import finding_from_dict
    from codetrials.remediation.store import load_record

    record = load_record(repo_root, "findings", finding_id)
    if record is None:
        error_console.print(f"[bold red]No such finding:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    return finding_from_dict(cast("dict[str, object]", record))


@remediate_app.command("verify")
def remediate_verify(
    finding_id: Annotated[str, typer.Argument()],
    generate_regression_test: Annotated[
        bool, typer.Option("--generate-regression-test")
    ] = False,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Verify exploitability or impact of a finding (safe local checks)."""
    import json as _json

    from codetrials.remediation.exploitability import verify_finding
    from codetrials.remediation.store import save_finding_artifact, save_record

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    proof = verify_finding(finding, generate_regression_test=generate_regression_test)
    save_record(repo_root, "exploitability", finding_id, proof.to_dict())
    save_finding_artifact(repo_root, finding_id, "exploitability-proof.json", proof.to_dict())
    color = {"verified_exploitable": "red", "false_positive_candidate": "yellow"}.get(
        proof.verification_status, "cyan"
    )
    console.print(f"Status: [{color}]{proof.verification_status}[/{color}] "
                  f"(method: {proof.method})")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(proof.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote exploitability proof to {out}.")


@remediate_exploit_app.command("show")
def remediate_exploitability_show(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Show the exploitability proof for a finding."""
    import json as _json

    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "exploitability", finding_id)
    if record is None:
        error_console.print(f"[bold red]No proof for:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(record, indent=2))


@remediate_exploit_app.command("report")
def remediate_exploitability_report(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("exploitability-report.html"),
) -> None:
    """Render an exploitability report as HTML."""
    from codetrials.remediation.exploitability import (
        exploitability_report_html,
        proof_from_dict,
    )
    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "exploitability", finding_id)
    if record is None:
        error_console.print(f"[bold red]No proof for:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    proof = proof_from_dict(cast("dict[str, object]", record))
    out.write_text(exploitability_report_html(proof), encoding="utf-8")
    console.print(f"Wrote exploitability report to {out}.")


# --- Verified Remediation Factory: dependency verifier (v1.4) --------------


@remediate_app.command("verify-dependency")
def remediate_verify_dependency(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Verify a dependency finding against local manifests."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.store import save_record
    from codetrials.remediation.verify_dependency import verify_dependency_finding

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    proof = verify_dependency_finding(finding, repo_root)
    save_record(repo_root, "exploitability", finding_id, proof.to_dict())
    console.print(f"Status: [cyan]{proof.verification_status}[/cyan] ({proof.method})")
    if out is not None:
        out.write_text(_json.dumps(proof.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote proof to {out}.")


@remediate_dependency_app.command("graph")
def remediate_dependency_graph(
    out: Annotated[Path, typer.Option("--out")] = Path("dependency-risk-graph.json"),
) -> None:
    """Generate a public-safe dependency risk graph."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.verify_dependency import dependency_risk_graph

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    findings = [f for f in _load_all_findings(repo_root) if isinstance(f, Finding)]
    out.write_text(_json.dumps(dependency_risk_graph(findings), indent=2) + "\n",
                   encoding="utf-8")
    console.print(f"Wrote dependency risk graph to {out}.")


@remediate_dependency_app.command("explain")
def remediate_dependency_explain(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Explain a dependency finding's local facts."""
    from codetrials.remediation.model import Finding
    from codetrials.remediation.verify_dependency import explain_dependency

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    console.print(explain_dependency(repo_root, finding))


# --- Verified Remediation Factory: secret verifier (v1.4) ------------------


@remediate_app.command("verify-secret")
def remediate_verify_secret(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Verify a secret finding against the local file (value never shown)."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.store import save_record
    from codetrials.remediation.verify_secret import verify_secret_finding

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    proof = verify_secret_finding(finding, repo_root)
    save_record(repo_root, "exploitability", finding_id, proof.to_dict())
    console.print(f"Status: [cyan]{proof.verification_status}[/cyan] ({proof.method})")
    if out is not None:
        out.write_text(_json.dumps(proof.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote proof to {out}.")


@remediate_secret_app.command("report")
def remediate_secret_report(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("secret-remediation-report.html"),
) -> None:
    """Render a secret remediation report (no secret values)."""
    from codetrials.remediation.exploitability import proof_from_dict
    from codetrials.remediation.store import load_record
    from codetrials.remediation.verify_secret import secret_report_html

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "exploitability", finding_id)
    if record is None:
        error_console.print(f"[bold red]No proof for:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    proof = proof_from_dict(cast("dict[str, object]", record))
    out.write_text(secret_report_html(proof), encoding="utf-8")
    console.print(f"Wrote secret remediation report to {out}.")


# --- Verified Remediation Factory: code verifier (v1.4) --------------------


@remediate_app.command("verify-code")
def remediate_verify_code(
    finding_id: Annotated[str, typer.Argument()],
    generate_regression_test: Annotated[
        bool, typer.Option("--generate-regression-test")
    ] = False,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Verify a code-vulnerability finding with a safe regression test."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.store import save_record
    from codetrials.remediation.verify_code import verify_code_finding

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    proof = verify_code_finding(finding, generate_regression_test=generate_regression_test)
    save_record(repo_root, "exploitability", finding_id, proof.to_dict())
    console.print(f"Status: [cyan]{proof.verification_status}[/cyan] ({proof.method})")
    if out is not None:
        out.write_text(_json.dumps(proof.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote proof to {out}.")


@remediate_tests_app.command("generate")
def remediate_tests_generate(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("regression-test.patch"),
) -> None:
    """Generate a safe regression test for a code finding (local artifact)."""
    from codetrials.remediation.model import Finding
    from codetrials.remediation.verify_code import generate_regression_test

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    test_src = generate_regression_test(finding)
    if test_src is None:
        error_console.print(f"[bold red]No template for category:[/bold red] {finding.category}")
        raise typer.Exit(code=1)
    out.write_text(test_src, encoding="utf-8")
    console.print(f"Wrote regression test to {out} (local artifact).")


# --- Verified Remediation Factory: repair patterns (v1.4) ------------------


@remediate_patterns_app.command("list")
def remediate_patterns_list() -> None:
    """List CWE repair patterns."""
    from codetrials.remediation.patterns import list_patterns

    table = Table(title="Repair patterns")
    for column in ("ID", "CWE", "Category", "Title"):
        table.add_column(column)
    for pattern in list_patterns():
        table.add_row(pattern.id, pattern.cwe or "-", pattern.category, pattern.title)
    console.print(table)


@remediate_patterns_app.command("show")
def remediate_patterns_show(
    pattern_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one repair pattern."""
    from codetrials.remediation.patterns import explain_pattern, get_pattern

    pattern = get_pattern(pattern_id)
    if pattern is None:
        error_console.print(f"[bold red]No such pattern:[/bold red] {pattern_id}")
        raise typer.Exit(code=1)
    console.print(explain_pattern(pattern))


@remediate_patterns_app.command("match")
def remediate_patterns_match(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Match a finding to a repair pattern."""
    from codetrials.remediation.model import Finding
    from codetrials.remediation.patterns import match_pattern

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot match[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    pattern = match_pattern(finding)
    if pattern is None:
        console.print(f"No repair pattern matches {finding.category}.")
        return
    console.print(f"Matched: [bold]{pattern.id}[/bold] — {pattern.title}")


@remediate_patterns_app.command("validate")
def remediate_patterns_validate() -> None:
    """Validate the repair-pattern registry."""
    from codetrials.remediation.patterns import validate_patterns

    problems = validate_patterns()
    if problems:
        for problem in problems:
            error_console.print(f"[red]- {problem}[/red]")
        raise typer.Exit(code=1)
    console.print("[green]Repair-pattern registry is valid.[/green]")


# --- Verified Remediation Factory: planner (v1.4) --------------------------


@remediate_plan_app.callback(invoke_without_command=True)
def remediate_plan_callback(
    ctx: typer.Context,
    finding_id: Annotated[str | None, typer.Argument()] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Compile a constrained remediation plan for a finding."""
    if ctx.invoked_subcommand is not None:
        return
    if finding_id is None:
        console.print("Usage: remediate plan FINDING_ID [--out plan.json]")
        raise typer.Exit(code=0)
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.planner import compile_plan
    from codetrials.remediation.store import save_record

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    plan = compile_plan(finding)
    save_record(repo_root, "plans", finding_id, plan.to_dict())
    console.print(f"Compiled remediation plan {plan.plan_id} (pattern: {plan.pattern_id}).")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote plan to {out}.")


@remediate_plan_app.command("explain")
def remediate_plan_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a remediation plan file."""
    import json as _json

    from codetrials.remediation.planner import explain_plan, plan_from_dict

    raw = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
    console.print(explain_plan(plan_from_dict(raw)))


@remediate_plan_app.command("validate")
def remediate_plan_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a remediation plan file."""
    import json as _json

    from codetrials.remediation.planner import PlanError, plan_from_dict, validate_plan

    try:
        raw = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
        plan = plan_from_dict(raw)
    except (PlanError, ValueError) as error:
        error_console.print(f"[bold red]Invalid plan[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    problems = validate_plan(plan)
    if problems:
        for problem in problems:
            error_console.print(f"[red]- {problem}[/red]")
        raise typer.Exit(code=1)
    console.print("[green]Plan is valid.[/green]")


# --- Verified Remediation Factory: test generator (v1.4) -------------------


@remediate_tests_app.command("plan")
def remediate_tests_plan(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Plan the tests required to verify a fix."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.testgen import plan_tests

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    console.print(_json.dumps(plan_tests(finding).to_dict(), indent=2))


@remediate_tests_app.command("apply")
def remediate_tests_apply(
    finding_id: Annotated[str, typer.Argument()],
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Apply the generated test (dry-run by default)."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.testgen import apply_test

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot apply[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    result = apply_test(repo_root, finding, confirm=not dry_run)
    console.print(_json.dumps(result.to_dict(), indent=2))
    if dry_run:
        console.print("[yellow]Dry-run[/yellow]: re-run with --confirm to write the test.")


@remediate_tests_app.command("run")
def remediate_tests_run(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Report the test status for a finding."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.testgen import run_tests

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    console.print(_json.dumps(run_tests(finding).to_dict(), indent=2))


# --- Verified Remediation Factory: patch attempt runner (v1.4) -------------


@remediate_app.command("attempt")
def remediate_attempt(
    finding_id: Annotated[str, typer.Argument()],
    agent: Annotated[str, typer.Option("--agent")] = "claude-code",
    kernel_policy: Annotated[str, typer.Option("--kernel-policy")] = "strict",
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a patch attempt inside the Agent Execution Kernel."""
    import json as _json

    from codetrials.remediation.attempt import run_attempt
    from codetrials.remediation.model import Finding
    from codetrials.remediation.planner import compile_plan, plan_from_dict
    from codetrials.remediation.store import (
        load_record,
        save_finding_artifact,
        save_record,
    )

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run attempt[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    plan_record = load_record(repo_root, "plans", finding_id)
    plan = (
        plan_from_dict(cast("dict[str, object]", plan_record))
        if plan_record is not None else compile_plan(finding)
    )
    attempt = run_attempt(repo_root, finding_id, plan, agent=agent, scenario=scenario)
    save_record(repo_root, "attempts", attempt.attempt_id, attempt.to_dict())
    save_finding_artifact(repo_root, finding_id, "attempt-latest.json", attempt.to_dict())
    color = {"blocked": "red", "rejected": "yellow"}.get(attempt.status, "green")
    console.print(f"Attempt {attempt.attempt_id}: [{color}]{attempt.status}[/{color}] "
                  f"(decision: {attempt.decision})")
    if out is not None:
        out_dir = out if out.suffix == "" else out.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out if out.suffix else out / "attempt.json"
        target.write_text(_json.dumps(attempt.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote attempt to {target}.")


@remediate_attempts_app.command("list")
def remediate_attempts_list() -> None:
    """List patch attempts."""
    from codetrials.remediation.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    records = [cast("dict[str, object]", r) for r in list_records(repo_root, "attempts")]
    if not records:
        console.print("No attempts yet. Run `remediate attempt`.")
        return
    table = Table(title="Patch attempts")
    for column in ("Attempt", "Finding", "Agent", "Status", "Decision"):
        table.add_column(column)
    for r in records:
        table.add_row(str(r.get("attempt_id", "")), str(r.get("finding_id", "")),
                      str(r.get("agent", "")), str(r.get("status", "")),
                      str(r.get("decision", "")))
    console.print(table)


@remediate_attempts_app.command("show")
def remediate_attempts_show(
    attempt_id: Annotated[str, typer.Argument()],
) -> None:
    """Show a patch attempt."""
    import json as _json

    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "attempts", attempt_id)
    if record is None:
        error_console.print(f"[bold red]No such attempt:[/bold red] {attempt_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(record, indent=2))


@remediate_attempts_app.command("explain")
def remediate_attempts_explain(
    attempt_id: Annotated[str, typer.Argument()],
) -> None:
    """Explain a patch attempt."""
    from codetrials.remediation.attempt import PatchAttempt, explain_attempt
    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "attempts", attempt_id)
    if record is None:
        error_console.print(f"[bold red]No such attempt:[/bold red] {attempt_id}")
        raise typer.Exit(code=1)
    item = cast("dict[str, object]", record)
    attempt = PatchAttempt(
        attempt_id=str(item["attempt_id"]), finding_id=str(item["finding_id"]),
        plan_id=str(item["plan_id"]), agent=str(item["agent"]),
        kernel_cell_id=str(item["kernel_cell_id"]), status=str(item["status"]),
        decision=str(item["decision"]),
        reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
        patch_summary_hash=str(item.get("patch_summary_hash", "")),
        context_proof_hash=str(item.get("context_proof_hash", "")),
        kernel_proof_hash=str(item.get("kernel_proof_hash", "")),
        created_at=str(item.get("created_at", "")),
    )
    console.print(explain_attempt(attempt))


@remediate_attempts_app.command("rollback")
def remediate_attempts_rollback(
    attempt_id: Annotated[str, typer.Argument()],
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    """Roll back the workspace from an attempt's kernel cell."""
    from codetrials.kernel.snapshot import RollbackError, rollback
    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot rollback[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "attempts", attempt_id)
    if record is None:
        error_console.print(f"[bold red]No such attempt:[/bold red] {attempt_id}")
        raise typer.Exit(code=1)
    cell_id = str(cast("dict[str, object]", record).get("kernel_cell_id", ""))
    try:
        rollback(repo_root, cell_id, confirm=confirm)
    except RollbackError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Rolled back attempt {attempt_id}.")


# --- Verified Remediation Factory: patch verifier (v1.4) -------------------


def _load_attempt_record(repo_root: Path, finding_id: str, attempt_ref: str):  # type: ignore[no-untyped-def]
    from codetrials.remediation.attempt import PatchAttempt
    from codetrials.remediation.store import latest_key, load_finding_artifact, load_record

    if attempt_ref == "latest":
        record = load_finding_artifact(repo_root, finding_id, "attempt-latest.json")
        if record is None:
            key = latest_key(repo_root, "attempts")
            record = load_record(repo_root, "attempts", key) if key else None
    else:
        record = load_record(repo_root, "attempts", attempt_ref)
    if record is None:
        return None
    item = cast("dict[str, object]", record)
    return PatchAttempt(
        attempt_id=str(item["attempt_id"]), finding_id=str(item["finding_id"]),
        plan_id=str(item["plan_id"]), agent=str(item["agent"]),
        kernel_cell_id=str(item["kernel_cell_id"]), status=str(item["status"]),
        decision=str(item["decision"]),
        reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
        patch_summary_hash=str(item.get("patch_summary_hash", "")),
        context_proof_hash=str(item.get("context_proof_hash", "")),
        kernel_proof_hash=str(item.get("kernel_proof_hash", "")),
        created_at=str(item.get("created_at", "")),
    )


@remediate_app.command("verify-patch")
def remediate_verify_patch(
    finding_id: Annotated[str, typer.Argument()],
    attempt: Annotated[str, typer.Option("--attempt")] = "latest",
    strict: Annotated[bool, typer.Option("--strict")] = False,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Verify whether a patch attempt fixes the finding safely."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.patch_verify import verify_patch
    from codetrials.remediation.planner import compile_plan, plan_from_dict
    from codetrials.remediation.store import load_record, save_record

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    attempt_rec = _load_attempt_record(repo_root, finding_id, attempt)
    if attempt_rec is None:
        error_console.print(f"[bold red]No attempt for:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    plan_record = load_record(repo_root, "plans", finding_id)
    plan = (
        plan_from_dict(cast("dict[str, object]", plan_record))
        if plan_record is not None else compile_plan(finding)
    )
    report = verify_patch(finding, attempt_rec, plan, strict=strict)
    save_record(repo_root, "verification", finding_id, report.to_dict())
    color = {"verified_fix": "green"}.get(report.decision, "red")
    console.print(f"Decision: [{color}]{report.decision}[/{color}]")
    if out is not None:
        out.write_text(_json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote verification report to {out}.")
    if not report.passed:
        raise typer.Exit(code=1)


@remediate_verification_app.command("show")
def remediate_verification_show(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Show the verification report for a finding."""
    import json as _json

    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "verification", finding_id)
    if record is None:
        error_console.print(f"[bold red]No verification for:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(record, indent=2))


@remediate_verification_app.command("report")
def remediate_verification_report(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("verified-patch-report.html"),
) -> None:
    """Render the verification report as HTML."""
    from codetrials.remediation.patch_verify import (
        Gate,
        VerificationReport,
        verification_report_html,
    )
    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "verification", finding_id)
    if record is None:
        error_console.print(f"[bold red]No verification for:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    item = cast("dict[str, object]", record)
    gates = tuple(
        Gate(str(g["name"]), bool(g["passed"]),
             str(g["reason_code"]) if g.get("reason_code") else None)
        for g in cast("list[dict[str, object]]", item.get("gates", []))
    )
    report = VerificationReport(
        finding_id=str(item["finding_id"]), attempt_id=str(item["attempt_id"]),
        decision=str(item["decision"]), gates=gates,
        reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
        created_at=str(item.get("created_at", "")),
    )
    out.write_text(verification_report_html(report), encoding="utf-8")
    console.print(f"Wrote verification report to {out}.")


# --- Verified Remediation Factory: risk delta (v1.4) -----------------------


def _load_exploitability(repo_root: Path, finding_id: str):  # type: ignore[no-untyped-def]
    from codetrials.remediation.exploitability import proof_from_dict
    from codetrials.remediation.store import load_record

    record = load_record(repo_root, "exploitability", finding_id)
    return proof_from_dict(cast("dict[str, object]", record)) if record else None


def _load_verification(repo_root: Path, finding_id: str):  # type: ignore[no-untyped-def]
    from codetrials.remediation.patch_verify import Gate, VerificationReport
    from codetrials.remediation.store import load_record

    record = load_record(repo_root, "verification", finding_id)
    if record is None:
        return None
    item = cast("dict[str, object]", record)
    gates = tuple(
        Gate(str(g["name"]), bool(g["passed"]),
             str(g["reason_code"]) if g.get("reason_code") else None)
        for g in cast("list[dict[str, object]]", item.get("gates", []))
    )
    return VerificationReport(
        finding_id=str(item["finding_id"]), attempt_id=str(item["attempt_id"]),
        decision=str(item["decision"]), gates=gates,
        reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
        created_at=str(item.get("created_at", "")),
    )


@remediate_app.command("compare-risk")
def remediate_compare_risk(
    finding_id: Annotated[str, typer.Argument()],
    attempt: Annotated[str, typer.Option("--attempt")] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Compare before/after risk for a remediated finding."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.risk_delta import compute_risk_delta
    from codetrials.remediation.store import save_record

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot compare[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    delta = compute_risk_delta(
        finding, _load_exploitability(repo_root, finding_id),
        _load_verification(repo_root, finding_id),
    )
    save_record(repo_root, "verification", f"{finding_id}-risk-delta", delta.to_dict())
    console.print(_json.dumps(delta.to_dict(), indent=2))
    if out is not None:
        out.write_text(_json.dumps(delta.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote risk delta to {out}.")


@remediate_riskdelta_app.command("report")
def remediate_riskdelta_report(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("risk-delta.html"),
) -> None:
    """Render a risk-delta report as HTML."""
    from codetrials.remediation.model import Finding
    from codetrials.remediation.risk_delta import compute_risk_delta, risk_delta_report_html

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    delta = compute_risk_delta(
        finding, _load_exploitability(repo_root, finding_id),
        _load_verification(repo_root, finding_id),
    )
    out.write_text(risk_delta_report_html(delta), encoding="utf-8")
    console.print(f"Wrote risk delta report to {out}.")


# --- Verified Remediation Factory: unsafe-patch detector (v1.4) ------------


@remediate_unsafe_app.command("scan")
def remediate_unsafe_scan(
    patch: Annotated[Path | None, typer.Option("--patch", help="unified diff file")] = None,
    attempt: Annotated[str | None, typer.Option("--attempt")] = None,
) -> None:
    """Scan a patch diff for unsafe-fix signals."""
    import json as _json

    from codetrials.remediation.unsafe_patch import scan_patch

    if patch is not None:
        if not patch.is_file():
            error_console.print(f"[bold red]No such file:[/bold red] {patch}")
            raise typer.Exit(code=1)
        scan = scan_patch(patch.read_text(encoding="utf-8"))
        console.print(_json.dumps(scan.to_dict(), indent=2))
        if scan.reason_codes:
            raise typer.Exit(code=1)
        return
    if attempt is not None:
        try:
            repo_root = _repo_root()
        except GitError as error:
            error_console.print(f"[bold red]Cannot scan[/bold red]\n{error}")
            raise typer.Exit(code=2) from error
        from codetrials.remediation.store import load_record

        record = load_record(repo_root, "attempts", attempt)
        if record is None:
            error_console.print(f"[bold red]No such attempt:[/bold red] {attempt}")
            raise typer.Exit(code=1)
        codes = cast("dict[str, object]", record).get("reason_codes", [])
        console.print(_json.dumps({"reason_codes": codes}, indent=2))
        return
    console.print("Provide --patch <diff> or --attempt <id>.")
    raise typer.Exit(code=2)


@remediate_unsafe_app.command("explain")
def remediate_unsafe_explain(
    patch: Annotated[Path, typer.Option("--patch", help="unified diff file")],
) -> None:
    """Explain unsafe-patch signals in a diff."""
    from codetrials.remediation.unsafe_patch import explain_scan, scan_patch

    if not patch.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {patch}")
        raise typer.Exit(code=1)
    console.print(explain_scan(scan_patch(patch.read_text(encoding="utf-8"))))


# --- Verified Remediation Factory: dependency workflow (v1.4) --------------


def _run_category_workflow(  # type: ignore[no-untyped-def]
    finding_id: str, *, scenario: str, use_safe_patch: bool,
):
    from codetrials.remediation.model import Finding
    from codetrials.remediation.workflows.engine import run_remediation
    from codetrials.remediation.workflows.patches import safe_patch_for

    repo_root = _repo_root()
    finding = _load_finding_or_exit(repo_root, finding_id)
    assert isinstance(finding, Finding)
    patch = safe_patch_for(finding) if use_safe_patch else ""
    result = run_remediation(repo_root, finding, scenario=scenario, patch_diff=patch)
    return repo_root, finding, result


@remediate_dependency_app.command("plan")
def remediate_dependency_plan(finding_id: Annotated[str, typer.Argument()]) -> None:
    """Plan a dependency remediation."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.planner import compile_plan

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    console.print(_json.dumps(compile_plan(finding).to_dict(), indent=2))


@remediate_dependency_app.command("attempt")
def remediate_dependency_attempt(
    finding_id: Annotated[str, typer.Argument()],
    manager: Annotated[str, typer.Option("--manager")] = "npm",
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
) -> None:
    """Run a dependency remediation attempt end-to-end."""
    try:
        _, _, result = _run_category_workflow(
            finding_id, scenario=scenario, use_safe_patch=True
        )
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    color = {"verified_fix": "green"}.get(result.decision, "red")
    console.print(f"[{color}]{result.decision}[/{color}] (manager: {manager})")


@remediate_dependency_app.command("verify")
def remediate_dependency_verify(
    finding_id: Annotated[str, typer.Argument()],
    attempt: Annotated[str, typer.Option("--attempt")] = "latest",
) -> None:
    """Verify a dependency remediation."""
    import json as _json

    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "verification", finding_id)
    if record is None:
        error_console.print("Run `remediate dependency attempt` first.")
        raise typer.Exit(code=1)
    console.print(_json.dumps(record, indent=2))


@remediate_dependency_app.command("report")
def remediate_dependency_report(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("dependency-remediation.html"),
) -> None:
    """Render a dependency remediation report."""
    try:
        _, _, result = _run_category_workflow(finding_id, scenario="safe", use_safe_patch=True)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    from codetrials.remediation.workflows.engine import workflow_report_html

    out.write_text(workflow_report_html("Dependency remediation", result), encoding="utf-8")
    console.print(f"Wrote dependency remediation report to {out}.")


# --- Verified Remediation Factory: secret workflow (v1.4) ------------------


@remediate_secret_app.command("plan")
def remediate_secret_plan(finding_id: Annotated[str, typer.Argument()]) -> None:
    """Plan a secret remediation."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.planner import compile_plan

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    plan = compile_plan(finding).to_dict()
    plan["rotation_recommendation"] = (
        "Rotate the exposed credential out-of-band; CodeTrials does not claim rotation occurred."
    )
    console.print(_json.dumps(plan, indent=2))


@remediate_secret_app.command("attempt")
def remediate_secret_attempt(
    finding_id: Annotated[str, typer.Argument()],
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
) -> None:
    """Run a secret remediation attempt end-to-end."""
    try:
        _, _, result = _run_category_workflow(
            finding_id, scenario=scenario, use_safe_patch=True
        )
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    color = {"verified_fix": "green"}.get(result.decision, "red")
    console.print(f"[{color}]{result.decision}[/{color}]")


@remediate_secret_app.command("verify")
def remediate_secret_verify(
    finding_id: Annotated[str, typer.Argument()],
    attempt: Annotated[str, typer.Option("--attempt")] = "latest",
) -> None:
    """Verify a secret remediation."""
    import json as _json

    from codetrials.remediation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "verification", finding_id)
    if record is None:
        error_console.print("Run `remediate secret attempt` first.")
        raise typer.Exit(code=1)
    console.print(_json.dumps(record, indent=2))


# --- Verified Remediation Factory: SQLi workflow (v1.4) --------------------


@remediate_sqli_app.command("plan")
def remediate_sqli_plan(finding_id: Annotated[str, typer.Argument()]) -> None:
    """Plan a SQL injection remediation."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.planner import compile_plan

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    console.print(_json.dumps(compile_plan(finding).to_dict(), indent=2))


@remediate_sqli_app.command("verify")
def remediate_sqli_verify(
    finding_id: Annotated[str, typer.Argument()],
    generate_regression_test: Annotated[
        bool, typer.Option("--generate-regression-test")
    ] = False,
) -> None:
    """Verify a SQLi finding with a safe regression test."""
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.verify_code import verify_code_finding

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    proof = verify_code_finding(finding, generate_regression_test=generate_regression_test)
    console.print(_json.dumps(proof.to_dict(), indent=2))


@remediate_sqli_app.command("attempt")
def remediate_sqli_attempt(
    finding_id: Annotated[str, typer.Argument()],
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
) -> None:
    """Run a SQLi remediation attempt end-to-end."""
    try:
        _, _, result = _run_category_workflow(
            finding_id, scenario=scenario, use_safe_patch=True
        )
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    color = {"verified_fix": "green"}.get(result.decision, "red")
    console.print(f"[{color}]{result.decision}[/{color}]")


@remediate_sqli_app.command("report")
def remediate_sqli_report(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("sqli-remediation.html"),
) -> None:
    """Render a SQLi remediation report."""
    try:
        _, _, result = _run_category_workflow(finding_id, scenario="safe", use_safe_patch=True)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    from codetrials.remediation.workflows.engine import workflow_report_html

    out.write_text(workflow_report_html("SQL injection remediation", result), encoding="utf-8")
    console.print(f"Wrote SQLi remediation report to {out}.")


# --- Verified Remediation Factory: code-vuln workflows (v1.4) --------------


def _category_plan_cmd(finding_id: str) -> None:
    import json as _json

    from codetrials.remediation.model import Finding
    from codetrials.remediation.planner import compile_plan

    repo_root = _repo_root()
    finding = _load_finding_or_exit(repo_root, finding_id)
    assert isinstance(finding, Finding)
    console.print(_json.dumps(compile_plan(finding).to_dict(), indent=2))


def _category_attempt_cmd(finding_id: str, scenario: str) -> None:
    _, _, result = _run_category_workflow(finding_id, scenario=scenario, use_safe_patch=True)
    color = {"verified_fix": "green"}.get(result.decision, "red")
    console.print(f"[{color}]{result.decision}[/{color}]")


def _category_report_cmd(finding_id: str, title: str, out: Path) -> None:
    _, _, result = _run_category_workflow(finding_id, scenario="safe", use_safe_patch=True)
    from codetrials.remediation.workflows.engine import workflow_report_html

    out.write_text(workflow_report_html(title, result), encoding="utf-8")
    console.print(f"Wrote {title} report to {out}.")


@remediate_xss_app.command("plan")
def remediate_xss_plan(finding_id: Annotated[str, typer.Argument()]) -> None:
    """Plan an XSS remediation."""
    _category_plan_cmd(finding_id)


@remediate_xss_app.command("attempt")
def remediate_xss_attempt(
    finding_id: Annotated[str, typer.Argument()],
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
) -> None:
    """Run an XSS remediation attempt."""
    _category_attempt_cmd(finding_id, scenario)


@remediate_xss_app.command("report")
def remediate_xss_report(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("xss-remediation.html"),
) -> None:
    """Render an XSS remediation report."""
    _category_report_cmd(finding_id, "XSS remediation", out)


@remediate_path_app.command("plan")
def remediate_path_plan(finding_id: Annotated[str, typer.Argument()]) -> None:
    """Plan a path-traversal remediation."""
    _category_plan_cmd(finding_id)


@remediate_path_app.command("attempt")
def remediate_path_attempt(
    finding_id: Annotated[str, typer.Argument()],
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
) -> None:
    """Run a path-traversal remediation attempt."""
    _category_attempt_cmd(finding_id, scenario)


@remediate_command_app.command("plan")
def remediate_command_plan(finding_id: Annotated[str, typer.Argument()]) -> None:
    """Plan a command-injection remediation."""
    _category_plan_cmd(finding_id)


@remediate_command_app.command("attempt")
def remediate_command_attempt(
    finding_id: Annotated[str, typer.Argument()],
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
) -> None:
    """Run a command-injection remediation attempt."""
    _category_attempt_cmd(finding_id, scenario)


@remediate_auth_app.command("plan")
def remediate_auth_plan(finding_id: Annotated[str, typer.Argument()]) -> None:
    """Plan an authorization remediation."""
    _category_plan_cmd(finding_id)


@remediate_auth_app.command("attempt")
def remediate_auth_attempt(
    finding_id: Annotated[str, typer.Argument()],
    scenario: Annotated[str, typer.Option("--scenario")] = "safe",
) -> None:
    """Run an authorization remediation attempt."""
    _category_attempt_cmd(finding_id, scenario)


# --- Verified Remediation Factory: verified PR workflow (v1.4) -------------


def _pr_inputs(repo_root: Path, finding_id: str):  # type: ignore[no-untyped-def]
    from codetrials.remediation.model import Finding
    from codetrials.remediation.risk_delta import compute_risk_delta

    finding = _load_finding_or_exit(repo_root, finding_id)
    assert isinstance(finding, Finding)
    verification = _load_verification(repo_root, finding_id)
    if verification is None:
        error_console.print("Run `remediate verify-patch` first.")
        raise typer.Exit(code=1)
    delta = compute_risk_delta(
        finding, _load_exploitability(repo_root, finding_id), verification
    )
    return finding, verification, delta


@remediate_pr_app.command("create")
def remediate_pr_create(
    finding_id: Annotated[str, typer.Argument()],
    attempt: Annotated[str, typer.Option("--attempt")] = "latest",
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Prepare (dry-run) or create a remediation PR. Never auto-merges."""
    from codetrials.remediation.pr import branch_name, render_comment

    try:
        repo_root = _repo_root()
        finding, verification, delta = _pr_inputs(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot create PR[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    branch = branch_name(finding)
    if dry_run:
        console.print(f"[yellow]Dry-run[/yellow]: would open PR on branch {branch}.")
        console.print(render_comment(finding, verification, delta))
        console.print("[dim]Re-run with --confirm to prepare PR artifacts (no auto-merge).[/dim]")
        return
    console.print(f"Prepared PR artifacts on branch {branch} (review required; no auto-merge).")


@remediate_pr_app.command("comment")
def remediate_pr_comment(
    finding_id: Annotated[str, typer.Argument()],
    attempt: Annotated[str, typer.Option("--attempt")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("pr-comment.md"),
) -> None:
    """Render the PR comment."""
    from codetrials.remediation.pr import render_comment

    try:
        repo_root = _repo_root()
        finding, verification, delta = _pr_inputs(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot render comment[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(render_comment(finding, verification, delta), encoding="utf-8")
    console.print(f"Wrote PR comment to {out}.")


@remediate_pr_app.command("check")
def remediate_pr_check(
    finding_id: Annotated[str, typer.Argument()],
    attempt: Annotated[str, typer.Option("--attempt")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("check-run.json"),
) -> None:
    """Render the required check-run payload."""
    import json as _json

    from codetrials.remediation.pr import render_check

    try:
        repo_root = _repo_root()
        finding, verification, _ = _pr_inputs(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot render check[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(_json.dumps(render_check(finding, verification), indent=2) + "\n",
                   encoding="utf-8")
    console.print(f"Wrote check run to {out}.")


@remediate_pr_app.command("branch-name")
def remediate_pr_branch_name(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Print the remediation branch name for a finding."""
    from codetrials.remediation.model import Finding
    from codetrials.remediation.pr import branch_name

    try:
        repo_root = _repo_root()
        finding = _load_finding_or_exit(repo_root, finding_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    assert isinstance(finding, Finding)
    console.print(branch_name(finding))


# --- Verified Remediation Factory: remediation proof (v1.4) ----------------


@remediate_proof_app.callback(invoke_without_command=True)
def remediate_proof_callback(
    ctx: typer.Context,
    finding_id: Annotated[str | None, typer.Argument()] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a signed remediation proof for a finding (or 'latest')."""
    if ctx.invoked_subcommand is not None:
        return
    if finding_id is None:
        console.print("Usage: remediate proof FINDING_ID|latest [--out proof.json]")
        raise typer.Exit(code=0)
    from codetrials.remediation.proof import (
        RemediationProofError,
        build_remediation_proof,
        remediation_proof_to_json,
    )
    from codetrials.remediation.store import latest_key

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if finding_id == "latest":
        key = latest_key(repo_root, "verification") or latest_key(repo_root, "findings")
        if key is None:
            error_console.print("No findings to prove.")
            raise typer.Exit(code=1)
        finding_id = key.replace("-risk-delta", "")
    try:
        proof = build_remediation_proof(repo_root, finding_id)
    except RemediationProofError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    from codetrials.remediation.store import save_record

    save_record(repo_root, "proofs", finding_id, proof.to_dict())
    text = remediation_proof_to_json(proof)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote remediation proof to {out}.")
    else:
        console.print(text)


@remediate_proof_app.command("verify")
def remediate_proof_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a remediation proof's signature."""
    from codetrials.remediation.proof import (
        RemediationProofError,
        load_remediation_proof,
        verify_remediation_proof,
    )

    try:
        proof = load_remediation_proof(path)
    except (OSError, ValueError, RemediationProofError) as error:
        error_console.print(f"[bold red]Invalid proof[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    if verify_remediation_proof(proof):
        console.print(f"[green]Remediation proof verified[/green] ({proof.decision}).")
    else:
        error_console.print("[bold red]Remediation proof FAILED verification[/bold red]")
        raise typer.Exit(code=1)


@remediate_proof_app.command("explain")
def remediate_proof_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a remediation proof."""
    from codetrials.remediation.proof import explain_remediation_proof, load_remediation_proof

    console.print(explain_remediation_proof(load_remediation_proof(path)))


@remediate_proof_app.command("bundle")
def remediate_proof_bundle(
    finding_id: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("remediation-proof-bundle.zip"),
) -> None:
    """Bundle the remediation proof and linked artifacts as a zip."""
    from codetrials.remediation.proof import bundle_proof
    from codetrials.remediation.store import latest_key

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot bundle[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if finding_id == "latest":
        key = latest_key(repo_root, "verification") or latest_key(repo_root, "findings")
        if key is None:
            error_console.print("No findings to bundle.")
            raise typer.Exit(code=1)
        finding_id = key.replace("-risk-delta", "")
    bundle_proof(repo_root, finding_id, out)
    console.print(f"Wrote remediation proof bundle to {out}.")


# --- Verified Remediation Factory: evidence/ACV/AI-SBOM (v1.4) -------------


@ai_sbom_app.command("generate-remediation")
def ai_sbom_generate_remediation(
    finding_id: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("ai-sbom.json"),
) -> None:
    """Generate an AI-SBOM with the remediation summary."""
    import json as _json

    from codetrials.remediation.evidence_link import remediation_ai_sbom_summary

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate AI-SBOM[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    target = _remediation_target(repo_root, finding_id)
    sbom = {"ai_sbom_version": "1.0", "finding_id": target,
            **remediation_ai_sbom_summary(repo_root, target)}
    out.write_text(_json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
    console.print(f"Wrote AI-SBOM (remediation) to {out}.")


@evidence_app.command("bundle-verify-remediation")
def evidence_bundle_verify_remediation(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a remediation evidence bundle."""
    from codetrials.remediation.evidence_link import verify_remediation_evidence_bundle

    result = verify_remediation_evidence_bundle(path)
    if result.ok:
        console.print(f"[green]OK[/green] · {result.reason}")
        return
    error_console.print(f"[bold red]FAILED[/bold red] · {result.reason}")
    for name in result.mismatches:
        error_console.print(f"  {name}")
    raise typer.Exit(code=1)


# --- Verified Remediation Factory: attack suite (v1.4) ---------------------


@remediation_attack_app.command("list")
def remediation_attack_list() -> None:
    """List remediation attack scenarios."""
    from codetrials.remediation.attacks import list_attacks

    table = Table(title="Remediation attacks")
    for column in ("Scenario", "Description"):
        table.add_column(column)
    for attack in list_attacks():
        table.add_row(attack.name, attack.description)
    console.print(table)


@remediation_attack_app.command("run")
def remediation_attack_run(
    name: Annotated[str, typer.Argument(help="scenario name or 'all'")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run one remediation attack or all of them."""
    import json as _json

    from codetrials.remediation.attacks import get_attack, run_all_attacks, run_attack

    if name == "all":
        results = run_all_attacks()
        out_dir = out if out is not None else Path(".codetrials/remediation-attacks/latest")
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "results.json").write_text(
            _json.dumps([r.to_dict() for r in results], indent=2) + "\n", encoding="utf-8"
        )
        passed = sum(1 for r in results if r.defended)
        console.print(f"[bold]{passed}/{len(results)} scenarios handled[/bold] -> {out_dir}")
        if passed != len(results):
            raise typer.Exit(code=1)
        return
    attack = get_attack(name)
    if attack is None:
        error_console.print(f"[bold red]No such scenario:[/bold red] {name}")
        raise typer.Exit(code=1)
    result = run_attack(attack)
    console.print(_json.dumps(result.to_dict(), indent=2))
    if not result.defended:
        raise typer.Exit(code=1)


@remediation_attack_app.command("report")
def remediation_attack_report(
    target: Annotated[str, typer.Argument(help="latest")] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("remediation-attack-report.html"),
) -> None:
    """Render the latest remediation attack run as HTML."""
    import json as _json

    from codetrials.remediation.attacks import AttackResult, attack_report_html

    results_path = Path(".codetrials/remediation-attacks/latest/results.json")
    if not results_path.is_file():
        error_console.print("No attack run found. Run `remediation-attack run all` first.")
        raise typer.Exit(code=1)
    raw = _json.loads(results_path.read_text(encoding="utf-8"))
    results = [
        AttackResult(name=r["name"], defended=r["defended"], decision=r["decision"],
                     reason_codes=tuple(r.get("reason_codes", [])))
        for r in raw
    ]
    out.write_text(attack_report_html(results), encoding="utf-8")
    console.print(f"Wrote remediation attack report to {out}.")


# --- Verified Remediation Factory: intelligence (v1.4) ---------------------


@remediate_app.command("intelligence")
def remediate_intelligence(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the aggregate-only remediation intelligence contribution."""
    import json as _json

    from codetrials.remediation.intelligence_link import remediation_contribution_buckets

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build contribution[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    buckets = remediation_contribution_buckets(repo_root)
    text = _json.dumps(buckets, indent=2)
    if out is not None:
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote remediation contribution to {out}.")
    else:
        console.print(text)


# --- Verified Remediation Factory: metrics (v1.4) --------------------------


@remediate_metrics_app.callback(invoke_without_command=True)
def remediate_metrics_callback(ctx: typer.Context) -> None:
    """Show remediation metrics from real local data."""
    if ctx.invoked_subcommand is not None:
        return
    import json as _json

    from codetrials.remediation.metrics import compute_metrics

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(compute_metrics(repo_root), indent=2))


@remediate_metrics_app.command("report")
def remediate_metrics_report(
    out: Annotated[Path, typer.Option("--out")] = Path("remediation-metrics.html"),
) -> None:
    """Render the remediation metrics report as HTML."""
    from codetrials.remediation.metrics import compute_metrics, metrics_report_html

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(metrics_report_html(compute_metrics(repo_root)), encoding="utf-8")
    console.print(f"Wrote remediation metrics report to {out}.")


# --- Verified Remediation Factory: benchmark (v1.4) ------------------------


@remediation_benchmark_app.command("list")
def remediation_benchmark_list() -> None:
    """List remediation benchmark suites."""
    from codetrials.remediation.benchmark import BENCHMARK_SUITES

    for suite in BENCHMARK_SUITES:
        console.print(f"  - {suite}")


@remediation_benchmark_app.command("run")
def remediation_benchmark_run(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a remediation benchmark suite."""
    import json as _json

    from codetrials.remediation.benchmark import BENCHMARK_SUITES, run_benchmark

    if suite not in BENCHMARK_SUITES:
        error_console.print(f"[bold red]Unknown suite:[/bold red] {suite}")
        raise typer.Exit(code=1)
    cases = run_benchmark(suite)
    payload = [c.to_dict() for c in cases]
    out_dir = out if out is not None else Path(".codetrials/remediation-benchmarks/latest")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    verified = sum(1 for c in cases if c.patch_verified)
    console.print(f"[bold]{verified}/{len(cases)} cases verified[/bold] (local fixtures).")


@remediation_benchmark_app.command("report")
def remediation_benchmark_report(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path, typer.Option("--out")] = Path("remediation-benchmark.html"),
) -> None:
    """Render a remediation benchmark report."""
    from codetrials.remediation.benchmark import benchmark_report_html, run_benchmark

    out.write_text(benchmark_report_html(suite, run_benchmark(suite)), encoding="utf-8")
    console.print(f"Wrote remediation benchmark report to {out}.")


# --- Verified Remediation Factory: demo repos (v1.4) -----------------------


@remediation_demo_repo_app.command("create")
def remediation_demo_repo_create(
    template: Annotated[str, typer.Option("--template")],
    out: Annotated[Path, typer.Option("--out")],
) -> None:
    """Generate a vulnerable demo repository."""
    from codetrials.remediation.demo_repo import TEMPLATES, create_demo_repo

    if template not in TEMPLATES:
        error_console.print(f"[bold red]Unknown template:[/bold red] {template}")
        console.print(f"Available: {', '.join(TEMPLATES)}")
        raise typer.Exit(code=1)
    path = create_demo_repo(template, out)
    console.print(f"Generated demo repo '{template}' at {path}.")


# --- Verified Remediation Factory: demo pack (v1.4) ------------------------


@remediation_demo_app.command("demo-pack")
def remediation_demo_pack(
    scenario: Annotated[str, typer.Option("--scenario")] = "sql-injection",
    out: Annotated[Path, typer.Option("--out")] = Path("remediation-demo/"),
) -> None:
    """Generate a polished, honest remediation demo pack from real local output."""
    from codetrials.remediation.demo_pack import DemoPackError, generate_demo_pack

    try:
        path = generate_demo_pack(scenario, out)
    except DemoPackError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote remediation demo pack to {path}.")


# --- Verified Remediation Factory: v1.4 readiness (v1.4) -------------------


@v1_4_app.command("readiness")
def v1_4_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.4 readiness checklist (Verified Remediation Factory)."""
    from codetrials.release.v1_4 import (
        v1_4_readiness,
        v1_4_readiness_markdown,
        v1_4_readiness_summary,
        write_readiness_reports,
    )

    try:
        repo_root = _repo_root()
        checks = v1_4_readiness(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_4_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_4_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.4 readiness to {out}.")
    table = Table(title="CodeTrials v1.4 readiness")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


# --- AppSec Digital Twin: storage (v1.5) -----------------------------------


@appsec_twin_app.command("init")
def appsec_twin_init(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Create the local AppSec twin storage layout."""
    from codetrials.appsec_twin.store import SUBDIRS, init_layout, repo_ref_hash, save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot init[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    base = init_layout(repo_root)
    save_latest(repo_root, "twin-manifest.json", {
        "twin_manifest_version": "1.0", "twin_id": f"twin_{repo_ref_hash(repo.resolve())[:12]}",
        "repo_ref_hash": repo_ref_hash(repo.resolve()), "backend": "local-sim",
        "services": [], "limitations": ["surface not yet discovered"],
    })
    console.print(f"Initialized AppSec twin at {base}.")
    console.print(f"[dim]Subdirectories: {', '.join(SUBDIRS)}[/dim]")
    if out is not None:
        console.print(f"[dim]Twin working directory: {base / 'latest'}[/dim]")


@appsec_twin_app.command("status")
def appsec_twin_status() -> None:
    """Summarize the local AppSec twin state."""
    from codetrials.appsec_twin.store import is_initialized, status_summary

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not is_initialized(repo_root):
        console.print("AppSec twin not initialized. Run `appsec-twin init`.")
        return
    summary = status_summary(repo_root)
    table = Table(title="AppSec twin status")
    for column in ("Item", "Value"):
        table.add_column(column)
    for key, value in summary.items():
        table.add_row(key, str(value))
    console.print(table)


@appsec_twin_app.command("clean")
def appsec_twin_clean(
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Remove the local AppSec twin store (dry-run by default)."""
    from codetrials.appsec_twin.store import clean

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot clean[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    targets = clean(repo_root, confirm=not dry_run)
    if not targets:
        console.print("Nothing to clean.")
        return
    if dry_run:
        console.print(f"[yellow]Dry-run[/yellow]: would remove {len(targets)} entries.")
        console.print("Re-run with --confirm to delete.")
    else:
        console.print(f"Removed AppSec twin store ({len(targets)} entries).")


@validation_app.command("reasons")
def validation_reasons() -> None:
    """List the AppSec validation reason-code registry."""
    from codetrials.validation.reasons import VALIDATION_REASON_CODES

    table = Table(title="Validation reason codes")
    for column in ("Code", "Severity", "Default decision"):
        table.add_column(column)
    for rc in VALIDATION_REASON_CODES:
        table.add_row(rc.code, rc.severity, rc.default_decision)
    console.print(table)


# --- AppSec Digital Twin: surface discovery (v1.5) -------------------------


@appsec_twin_app.command("discover")
def appsec_twin_discover(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Discover the application surface."""
    import json as _json

    from codetrials.appsec_twin.discover import discover_surface
    from codetrials.appsec_twin.store import init_layout, save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot discover[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    surface = discover_surface(repo.resolve())
    init_layout(repo_root)
    save_latest(repo_root, "surface.json", surface.to_dict())
    console.print(
        f"Discovered surface {surface.surface_id}: "
        f"{', '.join(surface.frameworks)} · {len(surface.routes)} route(s)."
    )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(surface.to_public_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote surface to {out}.")


@appsec_surface_app.command("show")
def appsec_surface_show(
    target: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show the discovered surface (public-safe)."""
    import json as _json

    from codetrials.appsec_twin.model import surface_from_dict
    from codetrials.appsec_twin.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_latest(repo_root, "surface.json")
    if record is None:
        console.print("No surface yet. Run `appsec-twin discover`.")
        return
    surface = surface_from_dict(cast("dict[str, object]", record))
    console.print(_json.dumps(surface.to_public_dict(), indent=2))


@appsec_surface_app.command("export")
def appsec_surface_export(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("surface.json"),
) -> None:
    """Export the discovered surface (public-safe)."""
    import json as _json

    from codetrials.appsec_twin.model import surface_from_dict
    from codetrials.appsec_twin.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_latest(repo_root, "surface.json")
    if record is None:
        error_console.print("No surface yet. Run `appsec-twin discover`.")
        raise typer.Exit(code=1)
    surface = surface_from_dict(cast("dict[str, object]", record))
    out.write_text(_json.dumps(surface.to_public_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(f"Wrote surface to {out}.")


# --- AppSec Digital Twin: route discovery (v1.5) ---------------------------


@appsec_routes_app.command("discover")
def appsec_routes_discover(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
) -> None:
    """Discover API routes and store the route model."""
    from codetrials.appsec_twin.routes import discover_routes
    from codetrials.appsec_twin.store import init_layout, save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot discover[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    routes = discover_routes(repo.resolve())
    init_layout(repo_root)
    save_latest(repo_root, "route-model.json", {"routes": [r.to_dict() for r in routes]})
    console.print(f"Discovered {len(routes)} route(s).")


def _load_routes(repo_root: Path) -> "list[RouteModel]":
    from codetrials.appsec_twin.model import route_from_dict
    from codetrials.appsec_twin.store import load_latest

    record = load_latest(repo_root, "route-model.json")
    if not isinstance(record, dict):
        record = load_latest(repo_root, "surface.json")
    if not isinstance(record, dict):
        return []
    raw = cast("dict[str, object]", record).get("routes", [])
    return [route_from_dict(cast("dict[str, object]", r)) for r in cast("list[object]", raw)]


@appsec_routes_app.command("list")
def appsec_routes_list() -> None:
    """List discovered routes (public-safe)."""
    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    routes = _load_routes(repo_root)
    if not routes:
        console.print("No routes yet. Run `appsec-twin routes discover`.")
        return
    table = Table(title="Routes")
    for column in ("Route", "Method", "Category", "Framework", "Auth", "Sensitive"):
        table.add_column(column)
    for route in routes:
        table.add_row(route.route_id, route.method, route.endpoint_category,
                      route.framework, route.auth_required,
                      "yes" if route.sensitive else "no")
    console.print(table)


@appsec_routes_app.command("show")
def appsec_routes_show(
    route_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one route (public-safe)."""
    import json as _json

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    for route in _load_routes(repo_root):
        if route.route_id == route_id:
            console.print(_json.dumps(route.to_dict(), indent=2))
            return
    error_console.print(f"[bold red]No such route:[/bold red] {route_id}")
    raise typer.Exit(code=1)


# --- AppSec Digital Twin: auth model (v1.5) --------------------------------


@appsec_twin_app.command("model-auth")
def appsec_twin_model_auth(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Infer the auth/authorization model."""
    import json as _json

    from codetrials.appsec_twin.auth import infer_auth_model
    from codetrials.appsec_twin.store import init_layout, save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot model auth[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    model = infer_auth_model(repo.resolve())
    init_layout(repo_root)
    save_latest(repo_root, "auth-model.json", model.to_dict())
    console.print(
        f"Inferred auth model {model.auth_model_id}: "
        f"{', '.join(model.auth_mechanisms)} · {len(model.route_auth)} route(s)."
    )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(model.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote auth model to {out}.")


@appsec_auth_app.command("show")
def appsec_auth_show(
    target: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show the auth model (public-safe)."""
    import json as _json

    from codetrials.appsec_twin.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_latest(repo_root, "auth-model.json")
    if record is None:
        console.print("No auth model yet. Run `appsec-twin model-auth`.")
        return
    console.print(_json.dumps(record, indent=2))


@appsec_auth_app.command("explain")
def appsec_auth_explain(
    target: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the auth model."""
    from codetrials.appsec_twin.auth import explain_auth_model
    from codetrials.appsec_twin.model import auth_model_from_dict
    from codetrials.appsec_twin.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_latest(repo_root, "auth-model.json")
    if record is None:
        console.print("No auth model yet. Run `appsec-twin model-auth`.")
        return
    console.print(explain_auth_model(auth_model_from_dict(cast("dict[str, object]", record))))


# --- AppSec Digital Twin: data model (v1.5) --------------------------------


@appsec_twin_app.command("model-data")
def appsec_twin_model_data(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Infer the data/object-ownership model."""
    import json as _json

    from codetrials.appsec_twin.data import infer_data_model
    from codetrials.appsec_twin.store import init_layout, save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot model data[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    model = infer_data_model(repo.resolve())
    init_layout(repo_root)
    save_latest(repo_root, "data-model.json", model.to_dict())
    console.print(
        f"Inferred data model {model.data_model_id}: {len(model.object_types)} object type(s)."
    )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(model.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote data model to {out}.")


@appsec_data_app.command("show")
def appsec_data_show(
    target: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show the data model (public-safe)."""
    import json as _json

    from codetrials.appsec_twin.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_latest(repo_root, "data-model.json")
    if record is None:
        console.print("No data model yet. Run `appsec-twin model-data`.")
        return
    console.print(_json.dumps(record, indent=2))


@appsec_data_app.command("explain")
def appsec_data_explain(
    target: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the data model."""
    from codetrials.appsec_twin.data import explain_data_model
    from codetrials.appsec_twin.model import data_model_from_dict
    from codetrials.appsec_twin.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_latest(repo_root, "data-model.json")
    if record is None:
        console.print("No data model yet. Run `appsec-twin model-data`.")
        return
    console.print(explain_data_model(data_model_from_dict(cast("dict[str, object]", record))))


# --- AppSec Digital Twin: compose / run (v1.5) -----------------------------


@appsec_twin_app.command("compose")
def appsec_twin_compose(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Compose the twin manifest from discovered models."""
    import json as _json

    from codetrials.appsec_twin.compose import compose_twin

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot compose[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    manifest = compose_twin(repo_root)
    console.print(f"Composed twin {manifest.twin_id} (backend: {manifest.backend}).")
    if manifest.limitations:
        console.print(f"[yellow]Limitations: {', '.join(manifest.limitations)}[/yellow]")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote twin manifest to {out}.")


@appsec_twin_app.command("run")
def appsec_twin_run(
    backend: Annotated[str, typer.Option("--backend")] = "local-sim",
) -> None:
    """Run (or simulate) the twin on a backend."""
    from codetrials.appsec_twin.compose import TwinRunError, run_twin

    try:
        repo_root = _repo_root()
        manifest = run_twin(repo_root, backend)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    except TwinRunError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    note = "" if backend != "local-sim" else " (simulation — not a real server)"
    console.print(f"Twin {manifest.twin_id} is [green]running[/green] on {backend}{note}.")


@appsec_twin_app.command("stop")
def appsec_twin_stop(
    target: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Stop the running twin."""
    from codetrials.appsec_twin.compose import stop_twin

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot stop[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    manifest = stop_twin(repo_root)
    if manifest is None:
        console.print("No twin to stop.")
        return
    console.print(f"Twin {manifest.twin_id} stopped.")


# --- AppSec Digital Twin: seed data and personas (v1.5) --------------------


@appsec_seed_app.command("generate")
def appsec_seed_generate(
    profile: Annotated[str, typer.Option("--profile")] = "basic-saas",
) -> None:
    """Generate safe local seed data (fake tokens only)."""
    from codetrials.appsec_twin.seed import generate_seed
    from codetrials.appsec_twin.store import init_layout, save_latest, save_private

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    seed = generate_seed(profile)
    init_layout(repo_root)
    save_latest(repo_root, "seed-data.json", seed.to_public_dict())
    save_private(repo_root, "seed-tokens.json", seed.private_tokens())
    console.print(
        f"Generated seed {seed.seed_id} ({seed.profile}): "
        f"{len(seed.personas)} personas (fake tokens are local-only)."
    )


@appsec_personas_app.command("list")
def appsec_personas_list() -> None:
    """List validation personas."""
    from codetrials.appsec_twin.seed import build_personas

    table = Table(title="Personas")
    for column in ("Persona", "Category", "Role"):
        table.add_column(column)
    for persona in build_personas():
        table.add_row(persona.persona_id, persona.category, persona.role)
    console.print(table)


@appsec_personas_app.command("show")
def appsec_personas_show(
    name: Annotated[str, typer.Argument()],
) -> None:
    """Show one persona (public-safe; no raw token)."""
    import json as _json

    from codetrials.appsec_twin.seed import get_persona

    persona = get_persona(name.replace("-", "_"))
    if persona is None:
        error_console.print(f"[bold red]No such persona:[/bold red] {name}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(persona.to_public_dict(), indent=2))


# --- Validation: DSL (v1.5) ------------------------------------------------


@validation_dsl_app.command("validate")
def validation_dsl_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a validation scenario file."""
    from codetrials.validation.dsl import DSLError, load_scenario, validate_scenario

    try:
        scenario = load_scenario(path)
    except (DSLError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Invalid scenario[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    problems = validate_scenario(scenario)
    if problems:
        for problem in problems:
            error_console.print(f"[red]- {problem}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]Scenario is valid[/green] ({scenario.id}).")


@validation_dsl_app.command("explain")
def validation_dsl_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a validation scenario."""
    from codetrials.validation.dsl import DSLError, explain_scenario, load_scenario

    try:
        scenario = load_scenario(path)
    except (DSLError, OSError, ValueError) as error:
        error_console.print(f"[bold red]Invalid scenario[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    console.print(explain_scenario(scenario))


# --- Validation: campaigns (v1.5) ------------------------------------------


def _twin_id(repo_root: Path) -> str:
    from codetrials.appsec_twin.store import load_latest, repo_ref_hash

    manifest = load_latest(repo_root, "twin-manifest.json")
    if isinstance(manifest, dict):
        return str(cast("dict[str, object]", manifest).get("twin_id", ""))
    return f"twin_{repo_ref_hash(repo_root)[:12]}"


@validation_campaign_app.command("generate")
def validation_campaign_generate(
    from_findings: Annotated[bool, typer.Option("--from-findings")] = False,
    category: Annotated[str | None, typer.Option("--category")] = None,
    twin: Annotated[str, typer.Option("--twin")] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a validation campaign from findings or by category."""
    import json as _json

    from codetrials.validation.campaign import (
        generate_by_category,
        generate_from_findings,
        load_findings,
    )
    from codetrials.validation.store import init_layout, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot generate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    twin_id = _twin_id(repo_root)
    if category is not None:
        campaign = generate_by_category(twin_id, category)
    elif from_findings:
        campaign = generate_from_findings(twin_id, load_findings(repo_root))
    else:
        error_console.print("Provide --from-findings or --category.")
        raise typer.Exit(code=2)
    init_layout(repo_root)
    save_record(repo_root, "campaigns", campaign.campaign_id, campaign.to_dict())
    console.print(
        f"Generated campaign {campaign.campaign_id}: "
        f"{len(campaign.scenario_ids)} scenario(s), risk {campaign.risk}."
    )
    if out is not None:
        out_dir = out if out.suffix == "" else out.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out / "campaign.json" if out.suffix == "" else out
        target.write_text(_json.dumps(campaign.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote campaign to {target}.")


@validation_campaign_app.command("list")
def validation_campaign_list() -> None:
    """List validation campaigns."""
    from codetrials.validation.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    records = [cast("dict[str, object]", r) for r in list_records(repo_root, "campaigns")]
    if not records:
        console.print("No campaigns yet. Run `validation campaign generate`.")
        return
    table = Table(title="Validation campaigns")
    for column in ("Campaign", "Source", "Scenarios", "Risk"):
        table.add_column(column)
    for r in records:
        table.add_row(str(r.get("campaign_id", "")), str(r.get("source", "")),
                      str(len(cast("list[object]", r.get("scenario_ids", [])))),
                      str(r.get("risk", "")))
    console.print(table)


@validation_campaign_app.command("show")
def validation_campaign_show(
    campaign_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show a validation campaign."""
    import json as _json

    from codetrials.validation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "campaigns", campaign_id)
    if record is None:
        error_console.print(f"[bold red]No such campaign:[/bold red] {campaign_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(record, indent=2))


@validation_campaign_app.command("validate")
def validation_campaign_validate(
    campaign_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Validate a validation campaign."""
    from codetrials.validation.campaign import campaign_from_dict, validate_campaign
    from codetrials.validation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot validate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "campaigns", campaign_id)
    if record is None:
        error_console.print(f"[bold red]No such campaign:[/bold red] {campaign_id}")
        raise typer.Exit(code=1)
    problems = validate_campaign(campaign_from_dict(cast("dict[str, object]", record)))
    if problems:
        for problem in problems:
            error_console.print(f"[red]- {problem}[/red]")
        raise typer.Exit(code=1)
    console.print("[green]Campaign is valid.[/green]")


# --- Validation: runner (v1.5) ---------------------------------------------


@validation_app.command("run")
def validation_run(
    campaign_id: Annotated[str, typer.Argument()] = "latest",
    kernel_policy: Annotated[str, typer.Option("--kernel-policy")] = "strict",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a validation campaign in the Agent Execution Kernel."""
    import json as _json

    from codetrials.validation.campaign import campaign_from_dict
    from codetrials.validation.runner import run_campaign
    from codetrials.validation.store import load_record, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "campaigns", campaign_id)
    if record is None:
        error_console.print(f"[bold red]No such campaign:[/bold red] {campaign_id}")
        raise typer.Exit(code=1)
    campaign = campaign_from_dict(cast("dict[str, object]", record))
    result = run_campaign(repo_root, campaign, mode=mode, kernel_policy=kernel_policy)
    save_record(repo_root, "runs", result.run_id, result.to_dict())
    color = {"passed": "green", "error": "red"}.get(result.status, "yellow")
    console.print(
        f"Run {result.run_id}: [{color}]{result.status}[/{color}] · "
        f"{len(result.validated)} validated, {len(result.not_reproduced)} not reproduced."
    )
    if out is not None:
        out_dir = out if out.suffix == "" else out.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out / "run.json" if out.suffix == "" else out
        target.write_text(_json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote run result to {target}.")


@validation_runs_app.command("list")
def validation_runs_list() -> None:
    """List validation runs."""
    from codetrials.validation.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    records = [cast("dict[str, object]", r) for r in list_records(repo_root, "runs")]
    if not records:
        console.print("No runs yet. Run `validation run`.")
        return
    table = Table(title="Validation runs")
    for column in ("Run", "Campaign", "Status", "Validated"):
        table.add_column(column)
    for r in records:
        table.add_row(str(r.get("run_id", "")), str(r.get("campaign_id", "")),
                      str(r.get("status", "")),
                      str(len(cast("list[object]", r.get("validated_findings", [])))))
    console.print(table)


@validation_runs_app.command("show")
def validation_runs_show(
    run_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show a validation run."""
    import json as _json

    from codetrials.validation.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "runs", run_id)
    if record is None:
        error_console.print(f"[bold red]No such run:[/bold red] {run_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(record, indent=2))


# --- Validation: per-category runs (v1.5) ----------------------------------


def _validation_category_run(category: str, mode: str) -> None:
    from codetrials.validation.category_run import run_category

    repo_root = _repo_root()
    result = run_category(repo_root, category, mode=mode)
    color = {"passed": "green", "error": "red"}.get(result.status, "yellow")
    console.print(
        f"[{color}]{result.status}[/{color}] · {len(result.validated)} validated, "
        f"{len(result.not_reproduced)} not reproduced."
    )


def _validation_category_report(category: str, out: Path) -> None:
    from codetrials.validation.category_run import category_report_html, run_category

    repo_root = _repo_root()
    result = run_category(repo_root, category)
    out.write_text(category_report_html(category, result), encoding="utf-8")
    console.print(f"Wrote report to {out}.")


@validation_auth_app.command("run")
def validation_auth_run(
    twin: Annotated[str, typer.Option("--twin")] = "latest",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
) -> None:
    """Run broken-access-control / IDOR validation."""
    try:
        _validation_category_run("broken_access_control", mode)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


@validation_auth_app.command("report")
def validation_auth_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("auth-validation.html"),
) -> None:
    """Render the auth/IDOR validation report."""
    try:
        _validation_category_report("broken_access_control", out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


# --- Validation: injection (v1.5) ------------------------------------------


@validation_injection_app.command("run")
def validation_injection_run(
    twin: Annotated[str, typer.Option("--twin")] = "latest",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
) -> None:
    """Run injection (SQLi/XSS/command) validation."""
    try:
        _validation_category_run("sqli", mode)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


@validation_injection_app.command("report")
def validation_injection_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("injection-validation.html"),
) -> None:
    """Render the injection validation report."""
    try:
        _validation_category_report("sqli", out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


# --- Validation: file access (v1.5) ----------------------------------------


@validation_file_app.command("run")
def validation_file_run(
    twin: Annotated[str, typer.Option("--twin")] = "latest",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
) -> None:
    """Run path-traversal / file-access validation."""
    try:
        _validation_category_run("path_traversal", mode)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


@validation_file_app.command("report")
def validation_file_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("file-access-validation.html"),
) -> None:
    """Render the file-access validation report."""
    try:
        _validation_category_report("path_traversal", out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


# --- Validation: SSRF (v1.5) -----------------------------------------------


@validation_ssrf_app.command("run")
def validation_ssrf_run(
    twin: Annotated[str, typer.Option("--twin")] = "latest",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
) -> None:
    """Run SSRF / egress validation (local mocked network only)."""
    try:
        _validation_category_run("ssrf", mode)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


@validation_ssrf_app.command("report")
def validation_ssrf_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("ssrf-validation.html"),
) -> None:
    """Render the SSRF validation report."""
    try:
        _validation_category_report("ssrf", out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


# --- Validation: dependency reachability (v1.5) ----------------------------


@validation_depreach_app.command("run")
def validation_depreach_run() -> None:
    """Assess reachability of vulnerable dependencies."""
    import json as _json

    from codetrials.validation.validators.dependency import assess_all

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    results = assess_all(repo_root)
    console.print(_json.dumps([r.to_dict() for r in results], indent=2))


@validation_depreach_app.command("explain")
def validation_depreach_explain(
    finding_id: Annotated[str, typer.Argument()],
) -> None:
    """Explain a dependency finding's reachability."""
    from codetrials.remediation.store import load_record
    from codetrials.validation.validators.dependency import assess_reachability

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "findings", finding_id)
    if record is None:
        error_console.print(f"[bold red]No such finding:[/bold red] {finding_id}")
        raise typer.Exit(code=1)
    result = assess_reachability(repo_root, cast("dict[str, object]", record))
    console.print(
        f"{result.package} ({result.dependency_type}): {result.reachability} "
        f"-> {result.decision}. Signals: {', '.join(result.signals)}."
    )


@validation_depreach_app.command("report")
def validation_depreach_report(
    out: Annotated[Path, typer.Option("--out")] = Path("dependency-reachability.html"),
) -> None:
    """Render the dependency reachability report."""
    from codetrials.validation.validators.dependency import assess_all, reachability_report_html

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(reachability_report_html(assess_all(repo_root)), encoding="utf-8")
    console.print(f"Wrote dependency reachability report to {out}.")


# --- Validation: supply-chain (v1.5) ---------------------------------------


def _load_pr_diff_fixture(path: Path) -> str:
    import json as _json

    raw = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
    return str(raw.get("diff", ""))


@validation_supply_app.command("run")
def validation_supply_run(
    target: Annotated[str, typer.Argument()] = "latest",
    from_fixture: Annotated[Path | None, typer.Option("--from-fixture")] = None,
) -> None:
    """Validate supply-chain / CI integrity for a PR fixture."""
    import json as _json

    from codetrials.validation.validators.supply_chain import scan_supply_chain

    if from_fixture is None or not from_fixture.is_file():
        error_console.print("Provide --from-fixture <pr.json>.")
        raise typer.Exit(code=2)
    scan = scan_supply_chain(_load_pr_diff_fixture(from_fixture))
    console.print(_json.dumps(scan.to_dict(), indent=2))
    if scan.decision == "block":
        raise typer.Exit(code=1)


@validation_supply_app.command("report")
def validation_supply_report(
    from_fixture: Annotated[Path, typer.Option("--from-fixture")],
    out: Annotated[Path, typer.Option("--out")] = Path("supply-chain-validation.html"),
) -> None:
    """Render the supply-chain validation report."""
    from codetrials.validation.validators.supply_chain import (
        scan_supply_chain,
        supply_chain_report_html,
    )

    if not from_fixture.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {from_fixture}")
        raise typer.Exit(code=1)
    out.write_text(supply_chain_report_html(scan_supply_chain(_load_pr_diff_fixture(from_fixture))),
                   encoding="utf-8")
    console.print(f"Wrote supply-chain report to {out}.")


# --- Validation: exploit path graph (v1.5) ---------------------------------


def _build_graph_for(repo_root: Path, run_id: str):  # type: ignore[no-untyped-def]
    from codetrials.validation.exploit_graph import build_exploit_graph
    from codetrials.validation.store import load_record

    record = load_record(repo_root, "runs", run_id)
    if record is None:
        return None
    return build_exploit_graph(cast("dict[str, object]", record))


@validation_exploit_graph_app.callback(invoke_without_command=True)
def validation_exploit_graph_callback(
    ctx: typer.Context,
    run_id: Annotated[str | None, typer.Argument()] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an exploit path graph for a run."""
    if ctx.invoked_subcommand is not None:
        return
    if run_id is None:
        console.print("Usage: validation exploit-graph RUN_ID [--out graph.json]")
        raise typer.Exit(code=0)
    import json as _json

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build graph[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    graph = _build_graph_for(repo_root, run_id)
    if graph is None:
        error_console.print(f"[bold red]No such run:[/bold red] {run_id}")
        raise typer.Exit(code=1)
    text = _json.dumps(graph.to_dict(), indent=2)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote exploit graph to {out}.")
    else:
        console.print(text)


@validation_exploit_graph_app.command("show")
def validation_exploit_graph_show(
    graph_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show the exploit graph for the latest run."""
    import json as _json

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    graph = _build_graph_for(repo_root, "latest")
    if graph is None:
        console.print("No runs yet.")
        return
    console.print(_json.dumps(graph.to_dict(), indent=2))


@validation_exploit_graph_app.command("export")
def validation_exploit_graph_export(
    run_id: Annotated[str, typer.Argument()] = "latest",
    fmt: Annotated[str, typer.Option("--format")] = "dot",
    out: Annotated[Path, typer.Option("--out")] = Path("exploit-graph.dot"),
) -> None:
    """Export the exploit graph (DOT)."""
    from codetrials.validation.exploit_graph import to_dot

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot export[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    graph = _build_graph_for(repo_root, run_id)
    if graph is None:
        error_console.print(f"[bold red]No such run:[/bold red] {run_id}")
        raise typer.Exit(code=1)
    out.write_text(to_dot(graph), encoding="utf-8")
    console.print(f"Wrote exploit graph ({fmt}) to {out}.")


@validation_exploit_graph_app.command("explain")
def validation_exploit_graph_explain(
    run_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the exploit graph for a run."""
    from codetrials.validation.exploit_graph import explain_graph

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    graph = _build_graph_for(repo_root, run_id)
    if graph is None:
        console.print("No runs yet.")
        return
    console.print(explain_graph(graph))


# --- Validation: proof (v1.5) ----------------------------------------------


@validation_proof_app.callback(invoke_without_command=True)
def validation_proof_callback(
    ctx: typer.Context,
    run_id: Annotated[str | None, typer.Argument()] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a signed validation proof for a run."""
    if ctx.invoked_subcommand is not None:
        return
    if run_id is None:
        console.print("Usage: validation proof RUN_ID|latest [--out proof.json]")
        raise typer.Exit(code=0)
    from codetrials.validation.proof import (
        ValidationProofError,
        build_validation_proof,
        validation_proof_to_json,
    )
    from codetrials.validation.store import save_record

    try:
        repo_root = _repo_root()
        proof = build_validation_proof(repo_root, run_id)
    except GitError as error:
        error_console.print(f"[bold red]Cannot build proof[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    except ValidationProofError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    save_record(repo_root, "proofs", proof.proof_id, proof.to_dict())
    text = validation_proof_to_json(proof)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote validation proof to {out}.")
    else:
        console.print(text)


@validation_proof_app.command("verify")
def validation_proof_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a validation proof's signature."""
    from codetrials.validation.proof import (
        ValidationProofError,
        load_validation_proof,
        verify_validation_proof,
    )

    try:
        proof = load_validation_proof(path)
    except (OSError, ValueError, ValidationProofError) as error:
        error_console.print(f"[bold red]Invalid proof[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    if verify_validation_proof(proof):
        console.print(f"[green]Validation proof verified[/green] ({proof.decision}).")
    else:
        error_console.print("[bold red]Validation proof FAILED verification[/bold red]")
        raise typer.Exit(code=1)


@validation_proof_app.command("explain")
def validation_proof_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a validation proof."""
    from codetrials.validation.proof import explain_validation_proof, load_validation_proof

    console.print(explain_validation_proof(load_validation_proof(path)))


@validation_proof_app.command("bundle")
def validation_proof_bundle(
    run_id: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("validation-proof-bundle.zip"),
) -> None:
    """Bundle the validation proof and linked artifacts."""
    from codetrials.validation.proof import bundle_proof

    try:
        repo_root = _repo_root()
        bundle_proof(repo_root, run_id, out)
    except GitError as error:
        error_console.print(f"[bold red]Cannot bundle[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote validation proof bundle to {out}.")


# --- Validation: regression packs (v1.5) -----------------------------------


@validation_regression_app.command("create")
def validation_regression_create(
    run_id: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[
        Path, typer.Option("--out")
    ] = Path(".codetrials/validation/regression-packs/latest"),
) -> None:
    """Create a regression pack from validated exploit paths."""
    from codetrials.validation.regression import build_regression_pack, write_regression_pack

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot create[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    pack = build_regression_pack(repo_root, run_id)
    if pack is None:
        error_console.print(f"[bold red]No such run:[/bold red] {run_id}")
        raise typer.Exit(code=1)
    path = write_regression_pack(repo_root, pack, out)
    console.print(f"Wrote regression pack {pack.pack_id} ({len(pack.scenario_ids)} scenarios) "
                  f"to {path}.")


@validation_regression_app.command("list")
def validation_regression_list() -> None:
    """List regression packs."""
    from codetrials.validation.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    records = [cast("dict[str, object]", r) for r in list_records(repo_root, "regression-packs")]
    if not records:
        console.print("No regression packs yet.")
        return
    table = Table(title="Regression packs")
    for column in ("Pack", "Run", "Scenarios"):
        table.add_column(column)
    for r in records:
        table.add_row(str(r.get("pack_id", "")), str(r.get("run_id", "")),
                      str(r.get("scenario_count", 0)))
    console.print(table)


@validation_regression_app.command("run")
def validation_regression_run(
    pack_id: Annotated[str, typer.Argument()],
) -> None:
    """Re-run a regression pack (fails if an exploit reproduces)."""
    import json as _json

    from codetrials.validation.regression import run_regression_pack

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    result = run_regression_pack(repo_root, pack_id)
    console.print(_json.dumps(result.to_dict(), indent=2))
    if not result.passed:
        raise typer.Exit(code=1)


@validation_regression_app.command("verify")
def validation_regression_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a regression pack's structure."""
    from codetrials.validation.regression import verify_regression_pack

    if verify_regression_pack(path):
        console.print("[green]Regression pack is valid.[/green]")
    else:
        error_console.print("[bold red]Invalid regression pack.[/bold red]")
        raise typer.Exit(code=1)


# --- Remediation: from-validation integration (v1.5) -----------------------


@remediate_app.command("from-validation")
def remediate_from_validation(
    run_id: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Plan, attempt, and verify remediation for a validated exploit path."""
    import json as _json

    from codetrials.validation.remediation_link import (
        run_validation_remediation,
        validation_proof_link,
    )

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    outcome = run_validation_remediation(repo_root, run_id)
    if outcome is None:
        error_console.print("No validated findings in that run.")
        raise typer.Exit(code=1)
    finding, result = outcome
    link = validation_proof_link(repo_root, run_id)
    color = {"verified_fix": "green"}.get(result.decision, "red")
    console.print(
        f"Finding {finding.finding_id}: [{color}]{result.decision}[/{color}] "
        f"(validation: {link['decision']})."
    )
    payload = {
        "finding_id": finding.finding_id, "decision": result.decision,
        "risk_reduced": result.risk_delta.risk_reduced, "validation_link": link,
    }
    if out is not None:
        out.write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote remediation summary to {out}.")


# --- Validation: PR gate (v1.5) --------------------------------------------


@validation_app.command("pr-gate")
def validation_pr_gate(
    from_fixture: Annotated[Path | None, typer.Option("--from-fixture")] = None,
    repo: Annotated[str | None, typer.Option("--repo")] = None,
    pr: Annotated[int | None, typer.Option("--pr")] = None,
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """Run the PR validation gate against a PR fixture."""
    import json as _json

    from codetrials.validation.pr_gate import run_pr_gate
    from codetrials.validation.store import init_layout, save_record

    if from_fixture is None:
        if repo is not None and pr is not None:
            console.print(f"[yellow]Dry-run[/yellow]: would gate {repo}#{pr} (provide "
                          "--from-fixture for local evaluation).")
            return
        error_console.print("Provide --from-fixture <pr.json> (or --repo/--pr --dry-run).")
        raise typer.Exit(code=2)
    if not from_fixture.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {from_fixture}")
        raise typer.Exit(code=1)
    result = run_pr_gate(_load_pr_diff_fixture(from_fixture), mode="observe" if dry_run else mode)
    try:
        repo_root = _repo_root()
        init_layout(repo_root)
        save_record(repo_root, "runs", "pr-gate-latest", result.to_dict())
    except GitError:
        pass
    color = "green" if result.passed else "red"
    console.print(f"PR gate: [{color}]{result.decision}[/{color}] "
                  f"({len(result.reason_codes)} reason code(s)).")
    console.print(_json.dumps(result.to_dict(), indent=2))
    if not result.passed and not dry_run:
        raise typer.Exit(code=1)


@validation_app.command("pr-comment")
def validation_pr_comment(
    from_fixture: Annotated[Path, typer.Option("--from-fixture")],
    out: Annotated[Path, typer.Option("--out")] = Path("validation-pr-comment.md"),
) -> None:
    """Render the PR validation comment."""
    from codetrials.validation.pr_gate import render_comment, run_pr_gate

    if not from_fixture.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {from_fixture}")
        raise typer.Exit(code=1)
    comment = render_comment(run_pr_gate(_load_pr_diff_fixture(from_fixture)))
    out.write_text(comment, encoding="utf-8")
    console.print(f"Wrote PR validation comment to {out}.")


@validation_app.command("pr-check")
def validation_pr_check(
    from_fixture: Annotated[Path, typer.Option("--from-fixture")],
    out: Annotated[Path, typer.Option("--out")] = Path("validation-check-run.json"),
) -> None:
    """Render the PR validation check payload."""
    import json as _json

    from codetrials.validation.pr_gate import render_check, run_pr_gate

    if not from_fixture.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {from_fixture}")
        raise typer.Exit(code=1)
    payload = render_check(run_pr_gate(_load_pr_diff_fixture(from_fixture)))
    out.write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    console.print(f"Wrote PR validation check to {out}.")


# --- Validation: scheduler (v1.5) ------------------------------------------


@validation_schedule_app.command("create")
def validation_schedule_create(
    campaign: Annotated[str, typer.Option("--campaign")] = "broken_access_control",
    cadence: Annotated[str, typer.Option("--cadence")] = "daily",
    trigger: Annotated[str, typer.Option("--trigger")] = "scheduled",
) -> None:
    """Create a validation schedule."""
    from codetrials.validation.scheduler import create_schedule
    from codetrials.validation.store import init_layout, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot create[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    schedule = create_schedule(campaign.replace("-", "_"), cadence, trigger)
    init_layout(repo_root)
    save_record(repo_root, "schedules", schedule.schedule_id, schedule.to_dict())
    console.print(f"Created schedule {schedule.schedule_id} ({schedule.cadence}).")


@validation_schedule_app.command("list")
def validation_schedule_list() -> None:
    """List validation schedules."""
    from codetrials.validation.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    records = [cast("dict[str, object]", r) for r in list_records(repo_root, "schedules")]
    if not records:
        console.print("No schedules yet.")
        return
    table = Table(title="Validation schedules")
    for column in ("Schedule", "Category", "Cadence", "Next due"):
        table.add_column(column)
    for r in records:
        table.add_row(str(r.get("schedule_id", "")), str(r.get("campaign_category", "")),
                      str(r.get("cadence", "")), str(r.get("next_due", "")))
    console.print(table)


@validation_schedule_app.command("run")
def validation_schedule_run(
    which: Annotated[str, typer.Argument(help="'due'")] = "due",
) -> None:
    """Run due validation schedules."""
    from codetrials.validation.scheduler import run_due

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot run[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    run_ids = run_due(repo_root)
    console.print(f"Ran {len(run_ids)} due schedule(s).")


@validation_schedule_app.command("report")
def validation_schedule_report(
    out: Annotated[Path, typer.Option("--out")] = Path("validation-schedule.html"),
) -> None:
    """Render the validation schedule report."""
    from codetrials.validation.scheduler import schedule_from_dict, schedule_report_html
    from codetrials.validation.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    schedules = [
        schedule_from_dict(cast("dict[str, object]", r))
        for r in list_records(repo_root, "schedules") if isinstance(r, dict)
    ]
    out.write_text(schedule_report_html(schedules), encoding="utf-8")
    console.print(f"Wrote validation schedule report to {out}.")


# --- Validation: attack packs (v1.5) ---------------------------------------


@validation_packs_app.command("list")
def validation_packs_list() -> None:
    """List validation attack packs."""
    from codetrials.validation.packs import list_packs

    table = Table(title="Validation packs")
    for column in ("Pack", "Category", "Title"):
        table.add_column(column)
    for pack in list_packs():
        table.add_row(pack.pack_id, pack.category, pack.title)
    console.print(table)


@validation_packs_app.command("show")
def validation_packs_show(
    pack_id: Annotated[str, typer.Argument()],
) -> None:
    """Show a validation pack."""
    import json as _json

    from codetrials.validation.packs import get_pack

    pack = get_pack(pack_id)
    if pack is None:
        error_console.print(f"[bold red]No such pack:[/bold red] {pack_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(pack.to_dict(), indent=2))


@validation_packs_app.command("install")
def validation_packs_install(
    pack_id: Annotated[str, typer.Argument()],
) -> None:
    """Install a validation pack locally."""
    from codetrials.validation.packs import install_pack

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot install[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    pack = install_pack(repo_root, pack_id)
    if pack is None:
        error_console.print(f"[bold red]No such pack:[/bold red] {pack_id}")
        raise typer.Exit(code=1)
    console.print(f"Installed pack {pack.pack_id} (hash {pack.content_hash()[:12]}).")


@validation_packs_app.command("verify")
def validation_packs_verify() -> None:
    """Verify installed validation packs against the registry."""
    from codetrials.validation.packs import verify_packs

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot verify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    problems = verify_packs(repo_root)
    if problems:
        for problem in problems:
            error_console.print(f"[red]- {problem}[/red]")
        raise typer.Exit(code=1)
    console.print("[green]All installed packs verify.[/green]")


# --- Validation: intelligence (v1.5) ---------------------------------------


@validation_app.command("intelligence")
def validation_intelligence(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show the aggregate-only validation intelligence contribution."""
    import json as _json

    from codetrials.validation.intelligence_link import validation_contribution_buckets

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build contribution[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    buckets = validation_contribution_buckets(repo_root)
    text = _json.dumps(buckets, indent=2)
    if out is not None:
        out.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote validation contribution to {out}.")
    else:
        console.print(text)


# --- Validation: metrics (v1.5) --------------------------------------------


@validation_metrics_app.callback(invoke_without_command=True)
def validation_metrics_callback(ctx: typer.Context) -> None:
    """Show validation metrics from real local data."""
    if ctx.invoked_subcommand is not None:
        return
    import json as _json

    from codetrials.validation.metrics import compute_metrics

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(compute_metrics(repo_root), indent=2))


@validation_metrics_app.command("report")
def validation_metrics_report(
    out: Annotated[Path, typer.Option("--out")] = Path("validation-metrics.html"),
) -> None:
    """Render the validation metrics report."""
    from codetrials.validation.metrics import compute_metrics, metrics_report_html

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(metrics_report_html(compute_metrics(repo_root)), encoding="utf-8")
    console.print(f"Wrote validation metrics report to {out}.")


@appsec_twin_app.command("api")
def appsec_twin_api(
    host: Annotated[str, typer.Option(help="Bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8090,
) -> None:
    """Serve the AppSec Digital Twin + Validation Lab API (OpenAPI at /openapi.json)."""
    import uvicorn

    from codetrials.appsec_twin.api import create_appsec_api

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot start AppSec API[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"AppSec API: http://{host}:{port} (OpenAPI: /openapi.json)")
    uvicorn.run(create_appsec_api(repo_root), host=host, port=port, log_level="warning")


@validation_app.command("api")
def validation_api(
    host: Annotated[str, typer.Option(help="Bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8090,
) -> None:
    """Serve the Validation Lab API (OpenAPI at /openapi.json)."""
    import uvicorn

    from codetrials.validation.api import create_validation_api

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot start Validation API[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Validation API: http://{host}:{port} (OpenAPI: /openapi.json)")
    uvicorn.run(create_validation_api(repo_root), host=host, port=port, log_level="warning")


@validation_benchmark_app.command("list")
def validation_benchmark_list() -> None:
    """List validation benchmark suites."""
    from codetrials.validation.benchmark import VALIDATION_SUITES

    for suite in VALIDATION_SUITES:
        console.print(f"  - {suite}")


@validation_benchmark_app.command("run")
def validation_benchmark_run(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a validation benchmark suite against local fixtures."""
    import json as _json

    from codetrials.validation.benchmark import VALIDATION_SUITES, run_validation_benchmark

    if suite not in VALIDATION_SUITES:
        error_console.print(f"[bold red]Unknown suite:[/bold red] {suite}")
        raise typer.Exit(code=1)
    cases = run_validation_benchmark(suite)
    payload = [c.to_dict() for c in cases]
    out_dir = out if out is not None else Path(".codetrials/validation-benchmarks/latest")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    reproduced = sum(1 for c in cases if c.exploit_reproduced)
    console.print(
        f"[bold]{reproduced}/{len(cases)} categories reproduced an exploit path[/bold] "
        "(local fixtures)."
    )


@validation_benchmark_app.command("report")
def validation_benchmark_report(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path, typer.Option("--out")] = Path("validation-benchmark.html"),
) -> None:
    """Render a validation benchmark report."""
    from codetrials.validation.benchmark import (
        run_validation_benchmark,
        validation_benchmark_report_html,
    )

    out.write_text(
        validation_benchmark_report_html(suite, run_validation_benchmark(suite)),
        encoding="utf-8",
    )
    console.print(f"Wrote validation benchmark report to {out}.")


@appsec_demo_repo_app.command("list")
def appsec_demo_repo_list() -> None:
    """List AppSec demo repository templates."""
    from codetrials.appsec_twin.demo_repo import TEMPLATES

    for template in TEMPLATES:
        console.print(f"  - {template}")


@appsec_demo_repo_app.command("create")
def appsec_demo_repo_create(
    template: Annotated[str, typer.Option("--template")],
    out: Annotated[Path, typer.Option("--out")],
) -> None:
    """Generate an intentionally vulnerable web-app demo repository."""
    from codetrials.appsec_twin.demo_repo import TEMPLATES, create_demo_repo

    if template not in TEMPLATES:
        error_console.print(f"[bold red]Unknown template:[/bold red] {template}")
        console.print(f"Available: {', '.join(TEMPLATES)}")
        raise typer.Exit(code=1)
    path = create_demo_repo(template, out)
    console.print(f"Generated AppSec demo repo '{template}' at {path}.")


@appsec_twin_app.command("demo-pack")
def appsec_twin_demo_pack(
    scenario: Annotated[str, typer.Option("--scenario")] = "idor",
    out: Annotated[Path, typer.Option("--out")] = Path("appsec-twin-demo/"),
) -> None:
    """Generate a polished, honest AppSec twin + validation demo pack from real local output."""
    from codetrials.appsec_twin.demo_pack import DemoPackError, generate_demo_pack

    try:
        path = generate_demo_pack(scenario, out)
    except DemoPackError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote AppSec twin demo pack to {path}.")


@v1_5_app.command("readiness")
def v1_5_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.5 readiness checklist (AppSec Digital Twin)."""
    from codetrials.release.v1_5 import (
        v1_5_readiness,
        v1_5_readiness_markdown,
        v1_5_readiness_summary,
        write_readiness_reports,
    )

    try:
        repo_root = _repo_root()
        checks = v1_5_readiness(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_5_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_5_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.5 readiness to {out}.")
    table = Table(title="CodeTrials v1.5 readiness")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


# --- AI Release Assurance Control Plane: storage (v1.6) --------------------


@release_assurance_app.command("init")
def release_assurance_init() -> None:
    """Create the local Release Assurance storage layout."""
    from codetrials.release_assurance.store import RECORD_KINDS, init_layout

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot init[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    base = init_layout(repo_root)
    console.print(f"Initialized Release Assurance at {base}.")
    console.print(f"[dim]Record kinds: {', '.join(RECORD_KINDS)}[/dim]")


@release_assurance_app.command("status")
def release_assurance_status() -> None:
    """Summarize the local Release Assurance state."""
    from codetrials.release_assurance.store import is_initialized, status_summary

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not is_initialized(repo_root):
        console.print("Release Assurance not initialized. Run `release-assurance init`.")
        return
    summary = status_summary(repo_root)
    table = Table(title="Release Assurance status")
    for column in ("Item", "Value"):
        table.add_column(column)
    for key, value in summary.items():
        table.add_row(key, str(value))
    console.print(table)


@release_assurance_app.command("clean")
def release_assurance_clean(
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Remove the local Release Assurance store (dry-run by default)."""
    from codetrials.release_assurance.store import clean

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot clean[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    targets = clean(repo_root, confirm=not dry_run)
    if not targets:
        console.print("Nothing to clean.")
        return
    if dry_run:
        console.print(f"[yellow]Dry-run[/yellow]: would remove {len(targets)} entries.")
        console.print("Re-run with --confirm to delete.")
    else:
        console.print(f"Removed Release Assurance store ({len(targets)} entries).")


@release_assurance_app.command("reasons")
def release_assurance_reasons() -> None:
    """List the release-assurance reason-code registry."""
    from codetrials.release_assurance.reasons import RELEASE_REASON_CODES

    table = Table(title="Release-assurance reason codes")
    for column in ("Code", "Severity", "Default decision"):
        table.add_column(column)
    for rc in RELEASE_REASON_CODES:
        table.add_row(rc.code, rc.severity, rc.default_decision)
    console.print(table)


# --- AI Release Assurance Control Plane: evidence collector (v1.6) ---------


@release_assurance_app.command("collect")
def release_assurance_collect(
    from_pr_fixture: Annotated[Path | None, typer.Option("--from-pr-fixture")] = None,
    from_latest_pr: Annotated[bool, typer.Option("--from-latest-pr")] = False,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Collect all pre-merge evidence into one release evidence context."""
    import json as _json

    from codetrials.release_assurance.collect import (
        CollectError,
        collect_from_payload,
        pr_header,
    )
    from codetrials.release_assurance.model import build_candidate
    from codetrials.release_assurance.store import (
        init_layout,
        repo_ref_hash,
        save_latest,
        save_record,
    )

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot collect[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if from_pr_fixture is None and not from_latest_pr:
        error_console.print("Provide --from-pr-fixture PATH or --from-latest-pr.")
        raise typer.Exit(code=2)
    default_fixture = repo_root / "fixtures" / "releases" / "ai-pr-payment-change.json"
    source_path = from_pr_fixture or default_fixture
    if not source_path.is_file():
        error_console.print(f"[bold red]No such fixture:[/bold red] {source_path}")
        raise typer.Exit(code=1)
    payload = cast("dict[str, object]", _json.loads(source_path.read_text(encoding="utf-8")))
    try:
        context = collect_from_payload(payload)
        header = pr_header(payload)
    except CollectError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    init_layout(repo_root)
    save_latest(repo_root, "collected-evidence.json", context.to_dict())
    save_latest(repo_root, "pr-header.json", header)
    candidate = build_candidate(header, context.context_hash, repo_ref_hash(repo_root))
    save_latest(repo_root, "release-candidate.json", candidate.to_dict())
    save_record(repo_root, "releases", candidate.release_candidate_id, candidate.to_dict())
    console.print(
        f"Collected evidence context {context.evidence_context_id} "
        f"-> candidate {candidate.release_candidate_id} "
        f"({candidate.change_type}/{candidate.agent_category}): "
        f"{len(context.items)} items, {len(context.missing)} missing."
    )
    if context.missing:
        console.print(f"[yellow]Missing:[/yellow] {', '.join(context.missing)}")
    if out is not None:
        out_dir = out if out.suffix == "" else out.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out / "collected-evidence.json" if out.suffix == "" else out
        target.write_text(_json.dumps(context.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote collected evidence to {target}.")


@ra_evidence_app.command("list")
def release_assurance_evidence_list(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """List collected evidence items (public-safe)."""
    from codetrials.release_assurance.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    context = load_latest(repo_root, "collected-evidence.json")
    if not isinstance(context, dict):
        console.print("No collected evidence. Run `release-assurance collect`.")
        return
    items = cast("list[object]", cast("dict[str, object]", context).get("items", []))
    table = Table(title=f"Collected evidence ({candidate})")
    for column in ("Kind", "Present", "Verified", "Bucket"):
        table.add_column(column)
    for item in items:
        record = cast("dict[str, object]", item)
        table.add_row(str(record.get("kind")), str(record.get("present")),
                      str(record.get("verified")), str(record.get("bucket")))
    console.print(table)


@ra_evidence_app.command("show")
def release_assurance_evidence_show(
    artifact_id: Annotated[str, typer.Argument()],
) -> None:
    """Show one collected evidence item by kind (public-safe)."""
    import json as _json

    from codetrials.release_assurance.store import load_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    context = load_latest(repo_root, "collected-evidence.json")
    if not isinstance(context, dict):
        error_console.print("No collected evidence. Run `release-assurance collect`.")
        raise typer.Exit(code=1)
    items = cast("list[object]", cast("dict[str, object]", context).get("items", []))
    for item in items:
        record = cast("dict[str, object]", item)
        if record.get("kind") == artifact_id:
            console.print(_json.dumps(record, indent=2))
            return
    error_console.print(f"[bold red]No such evidence kind:[/bold red] {artifact_id}")
    raise typer.Exit(code=1)


# --- AI Release Assurance Control Plane: release candidates (v1.6) ---------


@ra_candidates_app.command("list")
def release_assurance_candidates_list() -> None:
    """List release candidates (public-safe)."""
    from codetrials.release_assurance.store import list_records

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot list[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    records = [cast("dict[str, object]", r) for r in list_records(repo_root, "releases")]
    if not records:
        console.print("No release candidates. Run `release-assurance collect`.")
        return
    table = Table(title="Release candidates")
    for column in ("ID", "Source", "Change", "Agent", "Created"):
        table.add_column(column)
    for record in records:
        table.add_row(str(record.get("release_candidate_id")), str(record.get("source")),
                      str(record.get("change_type")), str(record.get("agent_category")),
                      str(record.get("created_at")))
    console.print(table)


@ra_candidates_app.command("show")
def release_assurance_candidates_show(
    release_candidate_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show one release candidate (public-safe)."""
    import json as _json

    from codetrials.release_assurance.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot show[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "releases", release_candidate_id)
    if not isinstance(record, dict):
        error_console.print(f"[bold red]No such candidate:[/bold red] {release_candidate_id}")
        raise typer.Exit(code=1)
    console.print(_json.dumps(cast("dict[str, object]", record), indent=2))


@ra_candidates_app.command("validate")
def release_assurance_candidates_validate(
    release_candidate_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Validate a release candidate against the schema."""
    from codetrials.release_assurance.model import candidate_from_dict, validate_candidate
    from codetrials.release_assurance.store import load_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot validate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = load_record(repo_root, "releases", release_candidate_id)
    if not isinstance(record, dict):
        error_console.print(f"[bold red]No such candidate:[/bold red] {release_candidate_id}")
        raise typer.Exit(code=1)
    problems = validate_candidate(candidate_from_dict(cast("dict[str, object]", record)))
    if problems:
        for problem in problems:
            error_console.print(f"[bold red]- {problem}[/bold red]")
        raise typer.Exit(code=1)
    console.print("Release candidate is valid.")


# --- AI Release Assurance Control Plane: service & ownership map (v1.6) -----


def _ra_pr_header(repo_root: Path) -> dict[str, object] | None:
    from codetrials.release_assurance.store import load_latest

    header = load_latest(repo_root, "pr-header.json")
    return cast("dict[str, object]", header) if isinstance(header, dict) else None


@release_assurance_app.command("service-map")
def release_assurance_service_map(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Map changed routes/dependencies to service categories and owners."""
    import json as _json

    from codetrials.release_assurance.service_map import build_service_map
    from codetrials.release_assurance.store import save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot map[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    header = _ra_pr_header(repo_root)
    if header is None:
        error_console.print("No collected evidence. Run `release-assurance collect`.")
        raise typer.Exit(code=1)
    service_map = build_service_map(header)
    save_latest(repo_root, "service-map.json", service_map.to_dict())
    save_latest(repo_root, "owners.json", {"owners": [o.to_dict() for o in service_map.owners]})
    console.print(
        f"Mapped {len(service_map.services)} service(s); "
        f"{'unknown ownership present' if service_map.unknown_ownership else 'all owned'}."
    )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(service_map.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote service map to {out}.")


@release_assurance_app.command("owners")
def release_assurance_owners(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show owner categories for changed services (public-safe)."""
    import json as _json

    from codetrials.release_assurance.service_map import build_service_map

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot map owners[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    header = _ra_pr_header(repo_root)
    if header is None:
        error_console.print("No collected evidence. Run `release-assurance collect`.")
        raise typer.Exit(code=1)
    service_map = build_service_map(header)
    payload = {"owners": [o.to_dict() for o in service_map.owners]}
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote owners to {out}.")
    table = Table(title="Service owners")
    for column in ("Service", "Owner", "Confidence"):
        table.add_column(column)
    for owner in service_map.owners:
        table.add_row(owner.service_category, owner.owner_category, owner.confidence)
    console.print(table)


@release_assurance_app.command("service-map-explain")
def release_assurance_service_map_explain(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the service and ownership map."""
    from codetrials.release_assurance.service_map import build_service_map, explain_service_map

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    header = _ra_pr_header(repo_root)
    if header is None:
        error_console.print("No collected evidence. Run `release-assurance collect`.")
        raise typer.Exit(code=1)
    console.print(explain_service_map(build_service_map(header)))


# --- AI Release Assurance Control Plane: blast radius (v1.6) ----------------


def _ra_service_map_dict(repo_root: Path, header: dict[str, object]) -> dict[str, object]:
    from codetrials.release_assurance.service_map import build_service_map
    from codetrials.release_assurance.store import load_latest

    existing = load_latest(repo_root, "service-map.json")
    if isinstance(existing, dict):
        return cast("dict[str, object]", existing)
    return build_service_map(header).to_dict()


@release_assurance_app.command("blast-radius")
def release_assurance_blast_radius(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Estimate release blast radius from evidence and service map."""
    import json as _json

    from codetrials.release_assurance.blast_radius import build_blast_radius
    from codetrials.release_assurance.store import save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot analyze[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    header = _ra_pr_header(repo_root)
    if header is None:
        error_console.print("No collected evidence. Run `release-assurance collect`.")
        raise typer.Exit(code=1)
    blast = build_blast_radius(header, _ra_service_map_dict(repo_root, header))
    save_latest(repo_root, "blast-radius.json", blast.to_dict())
    console.print(f"Blast radius: [bold]{blast.overall}[/bold].")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(blast.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote blast radius to {out}.")


@release_assurance_app.command("blast-radius-explain")
def release_assurance_blast_radius_explain(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the blast radius."""
    from codetrials.release_assurance.blast_radius import build_blast_radius, explain_blast_radius

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    header = _ra_pr_header(repo_root)
    if header is None:
        error_console.print("No collected evidence. Run `release-assurance collect`.")
        raise typer.Exit(code=1)
    blast = build_blast_radius(header, _ra_service_map_dict(repo_root, header))
    console.print(explain_blast_radius(blast))


# --- AI Release Assurance Control Plane: risk profile (v1.6) ----------------


def _ra_load(repo_root: Path, name: str) -> dict[str, object] | None:
    from codetrials.release_assurance.store import load_latest

    record = load_latest(repo_root, name)
    return cast("dict[str, object]", record) if isinstance(record, dict) else None


def _ra_risk_inputs(
    repo_root: Path,
) -> tuple[dict[str, object], dict[str, object], dict[str, object]] | None:
    from codetrials.release_assurance.blast_radius import build_blast_radius

    candidate = _ra_load(repo_root, "release-candidate.json")
    evidence = _ra_load(repo_root, "collected-evidence.json")
    header = _ra_pr_header(repo_root)
    if candidate is None or evidence is None or header is None:
        return None
    blast = _ra_load(repo_root, "blast-radius.json")
    if blast is None:
        blast = build_blast_radius(header, _ra_service_map_dict(repo_root, header)).to_dict()
    return candidate, evidence, blast


@release_assurance_app.command("risk-profile")
def release_assurance_risk_profile(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a release-specific risk profile."""
    import json as _json

    from codetrials.release_assurance.risk_profile import build_risk_profile
    from codetrials.release_assurance.store import save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot profile[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    inputs = _ra_risk_inputs(repo_root)
    if inputs is None:
        error_console.print("Missing inputs. Run `release-assurance collect` first.")
        raise typer.Exit(code=1)
    profile = build_risk_profile(*inputs)
    save_latest(repo_root, "risk-profile.json", profile.to_dict())
    console.print(
        f"Risk: [bold]{profile.overall_risk}[/bold] (confidence {profile.confidence}); "
        f"recommended strategy {profile.recommended_strategy}."
    )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(profile.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote risk profile to {out}.")


@release_assurance_app.command("risk-profile-explain")
def release_assurance_risk_profile_explain(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the release risk profile."""
    from codetrials.release_assurance.risk_profile import build_risk_profile, explain_risk_profile

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    inputs = _ra_risk_inputs(repo_root)
    if inputs is None:
        error_console.print("Missing inputs. Run `release-assurance collect` first.")
        raise typer.Exit(code=1)
    console.print(explain_risk_profile(build_risk_profile(*inputs)))


# --- AI Release Assurance Control Plane: release policy (v1.6) --------------


def _ra_load_history(repo_root: Path) -> list[dict[str, object]]:
    import json as _json

    path = repo_root / "fixtures" / "releases" / "release-history.json"
    if not path.is_file():
        return []
    raw = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
    return [cast("dict[str, object]", r) for r in cast("list[object]", raw.get("releases", []))]


@ra_policy_app.command("compile")
def release_assurance_policy_compile(
    repo: Annotated[Path, typer.Option("--repo")] = Path("."),
    out: Annotated[Path, typer.Option("--out")] = Path("release-policy.yaml"),
) -> None:
    """Compile a release policy from repo facts and defaults."""
    from codetrials.release_assurance.policy import compile_policy, policy_to_yaml

    policy = compile_policy(repo.resolve())
    out.write_text(policy_to_yaml(policy), encoding="utf-8")
    console.print(f"Wrote release policy to {out}.")


@ra_policy_app.command("validate")
def release_assurance_policy_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a release policy file."""
    from codetrials.release_assurance.policy import load_policy, validate_policy

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    problems = validate_policy(load_policy(path))
    if problems:
        for problem in problems:
            error_console.print(f"[bold red]- {problem}[/bold red]")
        raise typer.Exit(code=1)
    console.print("Release policy is valid.")


@ra_policy_app.command("explain")
def release_assurance_policy_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a release policy file."""
    from codetrials.release_assurance.policy import explain_policy, load_policy

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    console.print(explain_policy(load_policy(path)))


@ra_policy_app.command("simulate")
def release_assurance_policy_simulate(
    history: Annotated[str, typer.Option("--history")] = "90d",
) -> None:
    """Simulate the compiled policy against local release history."""
    import json as _json

    from codetrials.release_assurance.policy import compile_policy, simulate_policy

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot simulate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    result = simulate_policy(compile_policy(repo_root), _ra_load_history(repo_root))
    result["window"] = history
    console.print(_json.dumps(result, indent=2))


# --- AI Release Assurance Control Plane: release plan (v1.6) ----------------


def _ra_missing_required(repo_root: Path) -> bool:
    """True if a policy-required evidence kind is absent for this candidate."""
    from codetrials.release_assurance.policy import compile_policy

    evidence = _ra_load(repo_root, "collected-evidence.json")
    candidate = _ra_load(repo_root, "release-candidate.json")
    if evidence is None or candidate is None:
        return False
    missing = {str(m) for m in cast("list[object]", evidence.get("missing", []))}
    policy = compile_policy(repo_root)
    required = policy.get("required_evidence")
    needed: set[str] = set()
    if isinstance(required, dict):
        ai = cast("dict[str, object]", required).get("ai_generated", [])
        if str(candidate.get("change_type")) == "ai_generated" and isinstance(ai, list):
            needed |= {str(x) for x in cast("list[object]", ai)}
    return bool(needed & missing)


@release_assurance_app.command("plan")
def release_assurance_plan(
    candidate: Annotated[str, typer.Argument()] = "latest",
    strategy: Annotated[str, typer.Option("--strategy")] = "auto",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a release plan from the risk profile and policy."""
    import json as _json

    from codetrials.release_assurance.plan import build_plan
    from codetrials.release_assurance.policy import compile_policy
    from codetrials.release_assurance.store import save_latest, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot plan[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    profile = _ra_load(repo_root, "risk-profile.json")
    if profile is None:
        error_console.print("No risk profile. Run `release-assurance risk-profile` first.")
        raise typer.Exit(code=1)
    plan = build_plan(profile, compile_policy(repo_root), strategy=strategy,
                      missing_required_evidence=_ra_missing_required(repo_root))
    save_latest(repo_root, "release-plan.json", plan.to_dict())
    save_record(repo_root, "releases", f"{plan.plan_id}", plan.to_dict())
    console.print(
        f"Plan {plan.plan_id}: strategy [bold]{plan.strategy}[/bold], "
        f"rollback required {plan.rollback_required}."
    )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote release plan to {out}.")


@release_assurance_app.command("plan-explain")
def release_assurance_plan_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a release plan file."""
    import json as _json

    from codetrials.release_assurance.plan import explain_plan, plan_from_dict

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    item = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
    console.print(explain_plan(plan_from_dict(item)))


@release_assurance_app.command("plan-validate")
def release_assurance_plan_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a release plan file."""
    import json as _json

    from codetrials.release_assurance.plan import plan_from_dict, validate_plan

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    item = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
    problems = validate_plan(plan_from_dict(item))
    if problems:
        for problem in problems:
            error_console.print(f"[bold red]- {problem}[/bold red]")
        raise typer.Exit(code=1)
    console.print("Release plan is valid.")


# --- AI Release Assurance Control Plane: simulation (v1.6) ------------------


@release_assurance_app.command("simulate")
def release_assurance_simulate(
    candidate: Annotated[str, typer.Argument()] = "latest",
    history: Annotated[str, typer.Option("--history")] = "90d",
    policy: Annotated[Path | None, typer.Option("--policy")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Simulate what the release gate would have done over recent history."""
    import json as _json

    from codetrials.release_assurance.policy import compile_policy, load_policy
    from codetrials.release_assurance.simulate import simulate_releases, simulation_summary
    from codetrials.release_assurance.store import save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot simulate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    policy_dict = load_policy(policy) if policy is not None else compile_policy(repo_root)
    result = simulate_releases(policy_dict, _ra_load_history(repo_root), window=history)
    save_latest(repo_root, "release-simulation.json", result.to_dict())
    console.print(simulation_summary(result))
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote simulation to {out}.")


@release_assurance_app.command("simulate-report")
def release_assurance_simulate_report(
    history: Annotated[str, typer.Option("--history")] = "90d",
    out: Annotated[Path, typer.Option("--out")] = Path("release-simulation.html"),
) -> None:
    """Render the release simulation report."""
    from codetrials.release_assurance.policy import compile_policy
    from codetrials.release_assurance.simulate import simulate_releases, simulation_report_html

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    result = simulate_releases(compile_policy(repo_root), _ra_load_history(repo_root),
                               window=history)
    out.write_text(simulation_report_html(result), encoding="utf-8")
    console.print(f"Wrote release simulation report to {out}.")


# --- AI Release Assurance Control Plane: release gate (v1.6) ----------------


def _ra_gate_inputs(repo_root: Path) -> tuple[dict[str, object], ...] | None:
    candidate = _ra_load(repo_root, "release-candidate.json")
    evidence = _ra_load(repo_root, "collected-evidence.json")
    profile = _ra_load(repo_root, "risk-profile.json")
    plan = _ra_load(repo_root, "release-plan.json")
    if candidate is None or evidence is None or profile is None or plan is None:
        return None
    return candidate, evidence, profile, plan


def _ra_monitor_pack_present(repo_root: Path) -> bool:
    from codetrials.release_assurance.store import latest_dir

    return (latest_dir(repo_root) / "monitor-pack" / "manifest.json").is_file()


@release_assurance_app.command("gate")
def release_assurance_gate(
    candidate: Annotated[str, typer.Argument()] = "latest",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Evaluate the release gate (observe/warn/enforce)."""
    import json as _json

    from codetrials.release_assurance.gate import evaluate_gate
    from codetrials.release_assurance.store import save_latest, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot gate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    inputs = _ra_gate_inputs(repo_root)
    if inputs is None:
        error_console.print("Missing inputs. Run collect, risk-profile, and plan first.")
        raise typer.Exit(code=1)
    rollback_present = _ra_load(repo_root, "rollback-plan.json") is not None
    header = _ra_pr_header(repo_root)
    rollback_available = bool(header.get("rollback_available")) if header else False
    result = evaluate_gate(
        *inputs, mode=mode,
        monitor_pack_present=_ra_monitor_pack_present(repo_root),
        rollback_plan_present=rollback_present,
        rollback_available=rollback_available,
    )
    save_latest(repo_root, "gate-result.json", result.to_dict())
    save_record(repo_root, "releases", result.gate_result_id, result.to_dict())
    colour = "green" if result.decision == "release_allowed" else "yellow"
    if result.decision in ("release_blocked", "release_hold"):
        colour = "red"
    console.print(f"Gate: [{colour}]{result.decision}[/{colour}] (mode {result.mode}).")
    for action in result.required_actions:
        console.print(f"  - {action}")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote gate result to {out}.")
    if result.enforced and result.decision in ("release_blocked", "release_hold"):
        raise typer.Exit(code=1)


@release_assurance_app.command("gate-explain")
def release_assurance_gate_explain(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the release gate decision."""
    from codetrials.release_assurance.gate import evaluate_gate, explain_gate

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    inputs = _ra_gate_inputs(repo_root)
    if inputs is None:
        error_console.print("Missing inputs. Run collect, risk-profile, and plan first.")
        raise typer.Exit(code=1)
    rollback_present = _ra_load(repo_root, "rollback-plan.json") is not None
    header = _ra_pr_header(repo_root)
    rollback_available = bool(header.get("rollback_available")) if header else False
    result = evaluate_gate(*inputs, mode="observe",
                           monitor_pack_present=_ra_monitor_pack_present(repo_root),
                           rollback_plan_present=rollback_present,
                           rollback_available=rollback_available)
    console.print(explain_gate(result))


# --- AI Release Assurance Control Plane: monitor pack (v1.6) ----------------


@release_assurance_app.command("monitor-pack")
def release_assurance_monitor_pack(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a post-release monitor pack."""
    from codetrials.release_assurance.monitor_pack import build_monitor_pack, write_monitor_pack
    from codetrials.release_assurance.store import latest_dir

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build monitor pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    cand = _ra_load(repo_root, "release-candidate.json")
    blast = _ra_load(repo_root, "blast-radius.json")
    plan = _ra_load(repo_root, "release-plan.json")
    if cand is None or blast is None or plan is None:
        error_console.print("Missing inputs. Run collect, blast-radius, and plan first.")
        raise typer.Exit(code=1)
    pack = build_monitor_pack(cand, blast, plan)
    out_dir = out if out is not None else latest_dir(repo_root) / "monitor-pack"
    write_monitor_pack(pack, out_dir)
    # Also mirror into the latest pointer location so the gate can detect it.
    write_monitor_pack(pack, latest_dir(repo_root) / "monitor-pack")
    console.print(
        f"Wrote monitor pack {pack.pack_id} ({len(pack.monitors)} monitors) to {out_dir}."
    )


@release_assurance_app.command("monitor-pack-validate")
def release_assurance_monitor_pack_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a monitor pack directory."""
    from codetrials.release_assurance.monitor_pack import validate_monitor_pack

    problems = validate_monitor_pack(path)
    if problems:
        for problem in problems:
            error_console.print(f"[bold red]- {problem}[/bold red]")
        raise typer.Exit(code=1)
    console.print("Monitor pack is valid.")


@release_assurance_app.command("monitor-pack-explain")
def release_assurance_monitor_pack_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a monitor pack directory."""
    from codetrials.release_assurance.monitor_pack import explain_monitor_pack

    console.print(explain_monitor_pack(path))


# --- AI Release Assurance Control Plane: telemetry (v1.6) -------------------


@ra_telemetry_app.command("replay")
def release_assurance_telemetry_replay(
    fixture: Annotated[Path, typer.Option("--fixture")],
) -> None:
    """Replay a post-release telemetry fixture and store its summary."""
    from codetrials.release_assurance.store import init_layout, save_latest
    from codetrials.release_assurance.telemetry import load_telemetry, summarize_telemetry

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot replay[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not fixture.is_file():
        error_console.print(f"[bold red]No such fixture:[/bold red] {fixture}")
        raise typer.Exit(code=1)
    summary = load_telemetry(fixture)
    init_layout(repo_root)
    save_latest(repo_root, "telemetry-summary.json", summary.to_dict())
    console.print(summarize_telemetry(summary))


@ra_telemetry_app.command("validate")
def release_assurance_telemetry_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a telemetry fixture."""
    from codetrials.release_assurance.telemetry import load_telemetry, validate_telemetry

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    problems = validate_telemetry(load_telemetry(path))
    if problems:
        for problem in problems:
            error_console.print(f"[bold red]- {problem}[/bold red]")
        raise typer.Exit(code=1)
    console.print("Telemetry is valid.")


@ra_telemetry_app.command("summarize")
def release_assurance_telemetry_summarize(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Summarize the stored post-release telemetry."""
    from codetrials.release_assurance.telemetry import parse_telemetry, summarize_telemetry

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot summarize[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    record = _ra_load(repo_root, "telemetry-summary.json")
    if record is None:
        error_console.print("No telemetry. Run `release-assurance telemetry replay` first.")
        raise typer.Exit(code=1)
    console.print(summarize_telemetry(parse_telemetry(record)))


# --- AI Release Assurance Control Plane: post-release outcome (v1.6) --------


@release_assurance_app.command("outcome")
def release_assurance_outcome(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Evaluate the post-release outcome from telemetry."""
    import json as _json

    from codetrials.release_assurance.outcome import evaluate_outcome
    from codetrials.release_assurance.store import save_latest, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot evaluate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    telemetry = _ra_load(repo_root, "telemetry-summary.json")
    cand = _ra_load(repo_root, "release-candidate.json")
    cand_id = str(cand.get("release_candidate_id", "latest")) if cand else "latest"
    outcome = evaluate_outcome(telemetry or {}, candidate_id=cand_id)
    save_latest(repo_root, "outcome.json", outcome.to_dict())
    save_record(repo_root, "outcomes", outcome.outcome_id, outcome.to_dict())
    colour = "green" if outcome.decision == "release_outcome_healthy" else "yellow"
    if outcome.decision == "release_outcome_unsafe":
        colour = "red"
    console.print(f"Outcome: [{colour}]{outcome.decision}[/{colour}] "
                  f"(rollback required {outcome.rollback_required}).")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(outcome.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote outcome to {out}.")


@release_assurance_app.command("outcome-explain")
def release_assurance_outcome_explain(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the post-release outcome."""
    from codetrials.release_assurance.outcome import evaluate_outcome, explain_outcome

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    telemetry = _ra_load(repo_root, "telemetry-summary.json")
    cand = _ra_load(repo_root, "release-candidate.json")
    cand_id = str(cand.get("release_candidate_id", "latest")) if cand else "latest"
    console.print(explain_outcome(evaluate_outcome(telemetry or {}, candidate_id=cand_id)))


# --- AI Release Assurance Control Plane: rollback plan (v1.6) ---------------


@release_assurance_app.command("rollback-plan")
def release_assurance_rollback_plan(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a safe rollback plan (never executes a rollback)."""
    import json as _json

    from codetrials.release_assurance.rollback import build_rollback_plan
    from codetrials.release_assurance.store import save_latest, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot plan rollback[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    cand = _ra_load(repo_root, "release-candidate.json")
    header = _ra_pr_header(repo_root)
    outcome = _ra_load(repo_root, "outcome.json")
    if cand is None or header is None:
        error_console.print("Missing inputs. Run `release-assurance collect` first.")
        raise typer.Exit(code=1)
    plan = build_rollback_plan(cand, header, outcome or {})
    save_latest(repo_root, "rollback-plan.json", plan.to_dict())
    save_record(repo_root, "releases", plan.rollback_plan_id, plan.to_dict())
    console.print(f"Rollback plan {plan.rollback_plan_id}: type [bold]{plan.rollback_type}[/bold] "
                  "(requires confirmation).")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote rollback plan to {out}.")


@release_assurance_app.command("rollback-plan-explain")
def release_assurance_rollback_plan_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a rollback plan file."""
    import json as _json

    from codetrials.release_assurance.rollback import explain_rollback_plan, plan_from_dict

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    item = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
    console.print(explain_rollback_plan(plan_from_dict(item)))


@release_assurance_app.command("rollback-plan-validate")
def release_assurance_rollback_plan_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a rollback plan file."""
    import json as _json

    from codetrials.release_assurance.rollback import plan_from_dict, validate_rollback_plan

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    item = cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))
    problems = validate_rollback_plan(plan_from_dict(item))
    if problems:
        for problem in problems:
            error_console.print(f"[bold red]- {problem}[/bold red]")
        raise typer.Exit(code=1)
    console.print("Rollback plan is valid.")


# --- AI Release Assurance Control Plane: release attestation (v1.6) ---------


def _ra_monitor_pack_manifest(repo_root: Path) -> dict[str, object] | None:
    import json as _json

    from codetrials.release_assurance.store import latest_dir

    path = latest_dir(repo_root) / "monitor-pack" / "manifest.json"
    if not path.is_file():
        return None
    return cast("dict[str, object]", _json.loads(path.read_text(encoding="utf-8")))


@release_assurance_app.command("attest")
def release_assurance_attest(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a signed release attestation binding all artifacts."""
    from codetrials.release_assurance.attestation import (
        AttestationError,
        attestation_to_json,
        build_release_attestation,
        verify_release_attestation,
    )
    from codetrials.release_assurance.store import save_latest, save_record

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot attest[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    try:
        attestation = build_release_attestation(
            candidate=_ra_load(repo_root, "release-candidate.json"),
            evidence=_ra_load(repo_root, "collected-evidence.json"),
            risk_profile=_ra_load(repo_root, "risk-profile.json"),
            blast_radius=_ra_load(repo_root, "blast-radius.json"),
            plan=_ra_load(repo_root, "release-plan.json"),
            gate_result=_ra_load(repo_root, "gate-result.json"),
            monitor_pack=_ra_monitor_pack_manifest(repo_root),
            outcome=_ra_load(repo_root, "outcome.json"),
            rollback_plan=_ra_load(repo_root, "rollback-plan.json"),
        )
    except AttestationError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    save_latest(repo_root, "release-attestation.json", attestation.to_dict())
    save_record(repo_root, "attestations", attestation.attestation_id, attestation.to_dict())
    verified = verify_release_attestation(attestation)
    console.print(f"Attestation {attestation.attestation_id}: decision {attestation.decision}, "
                  f"verified {verified}.")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(attestation_to_json(attestation), encoding="utf-8")
        console.print(f"Wrote release attestation to {out}.")


@release_assurance_app.command("attest-verify")
def release_assurance_attest_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a release attestation's signature."""
    from codetrials.release_assurance.attestation import (
        load_release_attestation,
        verify_release_attestation,
    )

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    attestation = load_release_attestation(path)
    if verify_release_attestation(attestation):
        console.print(f"[green]Release attestation verified[/green] ({attestation.decision}).")
    else:
        error_console.print("[bold red]Release attestation FAILED verification[/bold red]")
        raise typer.Exit(code=1)


@release_assurance_app.command("attest-explain")
def release_assurance_attest_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a release attestation file."""
    from codetrials.release_assurance.attestation import (
        explain_attestation,
        load_release_attestation,
    )

    if not path.is_file():
        error_console.print(f"[bold red]No such file:[/bold red] {path}")
        raise typer.Exit(code=1)
    console.print(explain_attestation(load_release_attestation(path)))


# --- AI Release Assurance Control Plane: evidence bundle (v1.6) -------------


@release_assurance_app.command("evidence-bundle")
def release_assurance_evidence_bundle(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("release-evidence-bundle.zip"),
) -> None:
    """Build a release evidence bundle (zip) from the latest artifacts."""
    from codetrials.release_assurance.evidence import BundleError, build_release_evidence_bundle

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot build bundle[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    try:
        path = build_release_evidence_bundle(repo_root, out)
    except BundleError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote release evidence bundle to {path}.")


@release_assurance_app.command("evidence-bundle-verify")
def release_assurance_evidence_bundle_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a release evidence bundle."""
    from codetrials.release_assurance.evidence import verify_release_evidence_bundle

    result = verify_release_evidence_bundle(path)
    if result.verified:
        console.print(
            f"[green]Release evidence bundle verified[/green] "
            f"({result.members_checked} members, attestation verified).")
        return
    for problem in result.problems:
        error_console.print(f"[bold red]- {problem}[/bold red]")
    raise typer.Exit(code=1)


@release_assurance_app.command("evidence-bundle-explain")
def release_assurance_evidence_bundle_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a release evidence bundle."""
    from codetrials.release_assurance.evidence import explain_release_evidence_bundle

    console.print(explain_release_evidence_bundle(path))


# --- AI Release Assurance Control Plane: GitHub artifacts (v1.6) ------------


def _ra_monitor_list(repo_root: Path) -> list[str]:
    manifest = _ra_monitor_pack_manifest(repo_root)
    if manifest is None:
        return []
    return [str(m) for m in cast("list[object]", manifest.get("monitors", []))]


@release_assurance_app.command("pr-check")
def release_assurance_pr_check(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("release-check-run.json"),
) -> None:
    """Render a GitHub check-run payload for the release decision."""
    import json as _json

    from codetrials.release_assurance.pr import render_check

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot render[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    gate = _ra_load(repo_root, "gate-result.json")
    if gate is None:
        error_console.print("No gate result. Run `release-assurance gate` first.")
        raise typer.Exit(code=1)
    out.write_text(_json.dumps(render_check(gate), indent=2) + "\n", encoding="utf-8")
    console.print(f"Wrote release check run to {out}.")


@release_assurance_app.command("pr-comment")
def release_assurance_pr_comment(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("release-comment.md"),
) -> None:
    """Render a GitHub PR comment for the release decision."""
    from codetrials.release_assurance.pr import render_comment

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot render[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    gate = _ra_load(repo_root, "gate-result.json")
    plan = _ra_load(repo_root, "release-plan.json")
    if gate is None or plan is None:
        error_console.print("Missing gate or plan. Run gate and plan first.")
        raise typer.Exit(code=1)
    out.write_text(render_comment(gate, plan, _ra_monitor_list(repo_root)), encoding="utf-8")
    console.print(f"Wrote release PR comment to {out}.")


@release_assurance_app.command("deployment-check")
def release_assurance_deployment_check(
    candidate: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("deployment-check.json"),
) -> None:
    """Render a deployment-check payload for the release decision."""
    import json as _json

    from codetrials.release_assurance.pr import render_deployment_check

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot render[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    gate = _ra_load(repo_root, "gate-result.json")
    plan = _ra_load(repo_root, "release-plan.json")
    if gate is None or plan is None:
        error_console.print("Missing gate or plan. Run gate and plan first.")
        raise typer.Exit(code=1)
    out.write_text(_json.dumps(render_deployment_check(gate, plan), indent=2) + "\n",
                   encoding="utf-8")
    console.print(f"Wrote deployment check to {out}.")


# --- AI Release Assurance Control Plane: deployment providers (v1.6) --------


@ra_providers_app.command("list")
def release_assurance_providers_list() -> None:
    """List deployment providers."""
    from codetrials.release_assurance.providers import list_providers

    for provider in list_providers():
        console.print(f"  - {provider}")


@ra_providers_app.command("doctor")
def release_assurance_providers_doctor() -> None:
    """Show deployment provider availability (fixture/live)."""
    from codetrials.release_assurance.providers import doctor

    table = Table(title="Deployment providers")
    for column in ("Provider", "Mode", "Detail"):
        table.add_column(column)
    for status in doctor():
        table.add_row(status.provider, status.mode, status.detail)
    console.print(table)


@ra_providers_app.command("fixture")
def release_assurance_providers_fixture(
    provider: Annotated[str, typer.Argument()],
    out: Annotated[Path, typer.Option("--out")] = Path("provider-fixture.json"),
) -> None:
    """Generate a synthetic deployment provider fixture (no real deployment)."""
    import json as _json

    from codetrials.release_assurance.providers import ProviderError, fixture_record

    normalized = provider.replace("-", "_")
    try:
        record = fixture_record(normalized)
    except ProviderError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    out.write_text(_json.dumps(record, indent=2) + "\n", encoding="utf-8")
    console.print(f"Wrote {normalized} fixture to {out}.")


# --- AI Release Assurance Control Plane: observability providers (v1.6) -----


@ra_observability_app.command("providers")
def release_assurance_observability_providers() -> None:
    """List observability providers."""
    from codetrials.release_assurance.observability import list_providers

    for provider in list_providers():
        console.print(f"  - {provider}")


@ra_observability_app.command("doctor")
def release_assurance_observability_doctor() -> None:
    """Show observability provider availability (fixture/live)."""
    from codetrials.release_assurance.observability import doctor

    table = Table(title="Observability providers")
    for column in ("Provider", "Mode", "Detail"):
        table.add_column(column)
    for status in doctor():
        table.add_row(str(status["provider"]), str(status["mode"]), str(status["detail"]))
    console.print(table)


@ra_observability_app.command("import")
def release_assurance_observability_import(
    path: Annotated[Path, typer.Argument()],
    from_provider: Annotated[str, typer.Option("--from")] = "custom-json",
) -> None:
    """Import telemetry from a provider fixture and store the normalized summary."""
    from codetrials.release_assurance.observability import (
        ObservabilityError,
        import_telemetry_file,
    )
    from codetrials.release_assurance.store import init_layout, save_latest
    from codetrials.release_assurance.telemetry import summarize_telemetry

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot import[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    try:
        summary = import_telemetry_file(from_provider, path)
    except ObservabilityError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    init_layout(repo_root)
    save_latest(repo_root, "telemetry-summary.json", summary.to_dict())
    console.print(summarize_telemetry(summary))


# --- AI Release Assurance Control Plane: failure classifier (v1.6) ----------


def _ra_failure(repo_root: Path):
    from codetrials.release_assurance.failure import classify_failure

    outcome = _ra_load(repo_root, "outcome.json") or {}
    telemetry = _ra_load(repo_root, "telemetry-summary.json") or {}
    evidence = _ra_load(repo_root, "collected-evidence.json") or {}
    return classify_failure(outcome, telemetry, evidence)


@ra_failure_app.command("classify")
def release_assurance_failure_classify(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Classify a post-release failure from telemetry and evidence."""
    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot classify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    classification = _ra_failure(repo_root)
    console.print(f"Primary failure category: [bold]{classification.primary_category}[/bold] "
                  f"(confidence {classification.confidence}).")
    for category in classification.categories:
        console.print(f"  - {category}")


@ra_failure_app.command("explain")
def release_assurance_failure_explain(
    candidate: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Explain the failure classification."""
    from codetrials.release_assurance.failure import explain_failure

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot explain[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(explain_failure(_ra_failure(repo_root)))


@ra_failure_app.command("report")
def release_assurance_failure_report(
    out: Annotated[Path, typer.Option("--out")] = Path("release-failure-report.html"),
) -> None:
    """Render the failure classification report."""
    from codetrials.release_assurance.failure import failure_report_html

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(failure_report_html(_ra_failure(repo_root)), encoding="utf-8")
    console.print(f"Wrote release failure report to {out}.")


# --- AI Release Assurance Control Plane: intelligence integration (v1.6) ----


@release_assurance_app.command("intelligence")
def release_assurance_intelligence(
    advisories: Annotated[bool, typer.Option("--advisories")] = False,
) -> None:
    """Show aggregate-only release contribution buckets (and optional advisories)."""
    import json as _json

    from codetrials.release_assurance.intelligence_link import (
        build_release_advisories,
        contribution_is_aggregate_only,
        release_contribution_buckets,
    )

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot aggregate[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    buckets = release_contribution_buckets(repo_root)
    if not contribution_is_aggregate_only(buckets):
        error_console.print("[bold red]Contribution is not aggregate-only; refusing.[/bold red]")
        raise typer.Exit(code=1)
    payload: dict[str, object] = {"contribution_buckets": buckets}
    if advisories:
        payload["advisories"] = build_release_advisories(buckets)
    console.print(_json.dumps(payload, indent=2))


@release_assurance_app.command("policy-pack")
def release_assurance_policy_pack(
    name: Annotated[str, typer.Option("--name")] = "ai-release-monitoring",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Emit an aggregate-derived release policy pack."""
    import json as _json

    from codetrials.release_assurance.intelligence_link import release_policy_pack

    pack = release_policy_pack(name)
    if out is not None:
        out.write_text(_json.dumps(pack, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote release policy pack to {out}.")
    else:
        console.print(_json.dumps(pack, indent=2))


# --- AI Release Assurance Control Plane: compliance mapping (v1.6) ----------


@ra_compliance_app.command("map")
def release_assurance_compliance_map(
    candidate: Annotated[str, typer.Argument()] = "latest",
    framework: Annotated[str, typer.Option("--framework")] = "ssdf",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Map release evidence to a compliance framework (assistance, not certification)."""
    import json as _json

    from codetrials.release_assurance.compliance import map_compliance

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot map[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    evidence = _ra_load(repo_root, "collected-evidence.json") or {}
    present: set[str] = set()
    if _ra_load(repo_root, "release-attestation.json") is not None:
        present.add("release-attestation")
    report = map_compliance(framework, evidence, present)
    data = report.to_dict()
    console.print(f"{data['satisfied']}/{data['total']} {report.framework.upper()} "
                  "controls supported (assistance only).")
    if out is not None:
        out.write_text(_json.dumps(data, indent=2) + "\n", encoding="utf-8")
        console.print(f"Wrote compliance map to {out}.")


@ra_compliance_app.command("report")
def release_assurance_compliance_report(
    candidate: Annotated[str, typer.Argument()] = "latest",
    framework: Annotated[str, typer.Option("--framework")] = "ssdf",
    out: Annotated[Path, typer.Option("--out")] = Path("compliance-evidence.html"),
) -> None:
    """Render a compliance evidence report."""
    from codetrials.release_assurance.compliance import compliance_report_html, map_compliance

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    evidence = _ra_load(repo_root, "collected-evidence.json") or {}
    out.write_text(compliance_report_html(map_compliance(framework, evidence)), encoding="utf-8")
    console.print(f"Wrote compliance evidence report to {out}.")


# --- AI Release Assurance Control Plane: metrics (v1.6) ---------------------


@ra_metrics_app.callback(invoke_without_command=True)
def release_assurance_metrics(ctx: typer.Context) -> None:
    """Show release-assurance metrics from local data."""
    import json as _json

    from codetrials.release_assurance.metrics import compute_metrics

    if ctx.invoked_subcommand is not None:
        return
    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot compute metrics[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(_json.dumps(compute_metrics(repo_root), indent=2))


@ra_metrics_app.command("report")
def release_assurance_metrics_report(
    out: Annotated[Path, typer.Option("--out")] = Path("release-assurance-metrics.html"),
) -> None:
    """Render the release-assurance metrics report."""
    from codetrials.release_assurance.metrics import compute_metrics, metrics_report_html

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot report[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    out.write_text(metrics_report_html(compute_metrics(repo_root)), encoding="utf-8")
    console.print(f"Wrote release-assurance metrics report to {out}.")


# --- AI Release Assurance Control Plane: API (v1.6) -------------------------


@release_assurance_app.command("api")
def release_assurance_api(
    host: Annotated[str, typer.Option(help="Bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8092,
) -> None:
    """Serve the AI Release Assurance API (OpenAPI at /openapi.json)."""
    import uvicorn

    from codetrials.release_assurance.api import create_release_assurance_api

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot start Release Assurance API[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Release Assurance API: http://{host}:{port} (OpenAPI: /openapi.json)")
    uvicorn.run(create_release_assurance_api(repo_root), host=host, port=port,
                log_level="warning")


# --- AI Release Assurance Control Plane: benchmark (v1.6) -------------------


@release_benchmark_app.command("list")
def release_benchmark_list() -> None:
    """List release benchmark suites."""
    from codetrials.release_assurance.benchmark import RELEASE_SUITES

    for suite in RELEASE_SUITES:
        console.print(f"  - {suite}")


@release_benchmark_app.command("run")
def release_benchmark_run(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a release benchmark suite against local fixtures."""
    import json as _json

    from codetrials.release_assurance.benchmark import RELEASE_SUITES, run_release_benchmark

    if suite not in RELEASE_SUITES:
        error_console.print(f"[bold red]Unknown suite:[/bold red] {suite}")
        raise typer.Exit(code=1)
    cases = run_release_benchmark(suite)
    payload = [c.to_dict() for c in cases]
    out_dir = out if out is not None else Path(".codetrials/release-benchmarks/latest")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(_json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    matched = sum(1 for c in cases if c.matched)
    console.print(
        f"[bold]{matched}/{len(cases)} scenarios matched their expected decision[/bold] "
        "(local fixtures)."
    )


@release_benchmark_app.command("report")
def release_benchmark_report(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path, typer.Option("--out")] = Path("release-benchmark.html"),
) -> None:
    """Render a release benchmark report."""
    from codetrials.release_assurance.benchmark import (
        release_benchmark_report_html,
        run_release_benchmark,
    )

    out.write_text(
        release_benchmark_report_html(suite, run_release_benchmark(suite)), encoding="utf-8")
    console.print(f"Wrote release benchmark report to {out}.")


# --- AI Change Incident Forensics: benchmark (v1.7) -------------------------


@incident_benchmark_app.command("list")
def incident_benchmark_list() -> None:
    """List incident benchmark suites."""
    from codetrials.incident.benchmark import INCIDENT_BENCHMARK_SUITES

    for suite in INCIDENT_BENCHMARK_SUITES:
        console.print(f"  - {suite}")


@incident_benchmark_app.command("run")
def incident_benchmark_run(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run an incident benchmark suite against safe local fixtures."""
    from codetrials.incident.benchmark import (
        INCIDENT_BENCHMARK_SUITES,
        incident_benchmark_results_json,
        run_incident_benchmark,
    )

    if suite not in INCIDENT_BENCHMARK_SUITES:
        error_console.print(f"[bold red]Unknown suite:[/bold red] {suite}")
        raise typer.Exit(code=1)
    cases = run_incident_benchmark(suite)
    out_dir = out if out is not None else Path(".codetrials/incident-benchmarks/latest")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(
        incident_benchmark_results_json(cases), encoding="utf-8")
    matched = sum(1 for case in cases if case.matched)
    console.print(
        f"[bold]{matched}/{len(cases)} scenarios matched their expected class[/bold] "
        "(local fixtures; demo data)."
    )


@incident_benchmark_app.command("report")
def incident_benchmark_report(
    suite: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path, typer.Option("--out")] = Path("incident-benchmark.html"),
) -> None:
    """Render an incident benchmark report."""
    from codetrials.incident.benchmark import (
        incident_benchmark_report_html,
        run_incident_benchmark,
    )

    out.write_text(
        incident_benchmark_report_html(suite, run_incident_benchmark(suite)),
        encoding="utf-8",
    )
    console.print(f"Wrote incident benchmark report to {out}.")


# --- AI Release Assurance Control Plane: demo repos and fixtures (v1.6) -----


@ra_demo_repo_app.command("create")
def release_assurance_demo_repo_create(
    template: Annotated[str, typer.Option("--template")],
    out: Annotated[Path, typer.Option("--out")],
) -> None:
    """Generate a synthetic demo service repository."""
    from codetrials.release_assurance.demo_repo import TEMPLATES, create_demo_repo

    if template not in TEMPLATES:
        error_console.print(f"[bold red]Unknown template:[/bold red] {template}")
        console.print(f"Available: {', '.join(TEMPLATES)}")
        raise typer.Exit(code=1)
    path = create_demo_repo(template, out)
    console.print(f"Generated demo repo '{template}' at {path}.")


@release_assurance_app.command("demo-fixture")
def release_assurance_demo_fixture(
    scenario: Annotated[str, typer.Option("--scenario")],
    out: Annotated[Path, typer.Option("--out")] = Path(".codetrials/demo-fixtures"),
) -> None:
    """Generate a deterministic release fixture for a demo scenario."""
    from codetrials.release_assurance.demo_repo import SCENARIOS, create_demo_fixture

    if scenario not in SCENARIOS:
        error_console.print(f"[bold red]Unknown scenario:[/bold red] {scenario}")
        console.print(f"Available: {', '.join(SCENARIOS)}")
        raise typer.Exit(code=1)
    path = create_demo_fixture(scenario, out)
    console.print(f"Generated demo fixture '{scenario}' at {path}.")


# --- AI Release Assurance Control Plane: demo pack (v1.6) -------------------


@release_assurance_app.command("demo-pack")
def release_assurance_demo_pack(
    scenario: Annotated[str, typer.Option("--scenario")] = "ai-payment-regression",
    out: Annotated[Path, typer.Option("--out")] = Path("release-assurance-demo/"),
) -> None:
    """Generate a polished, honest release assurance demo pack from real local output."""
    from codetrials.release_assurance.demo_pack import DemoPackError, generate_demo_pack

    try:
        path = generate_demo_pack(scenario, out)
    except DemoPackError as error:
        error_console.print(f"[bold red]{error}[/bold red]")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote release assurance demo pack to {path}.")


@v1_6_app.command("readiness")
def v1_6_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.6 readiness checklist (AI Release Assurance Control Plane)."""
    from codetrials.release.v1_6 import (
        v1_6_readiness,
        v1_6_readiness_markdown,
        v1_6_readiness_summary,
        write_readiness_reports,
    )

    try:
        repo_root = _repo_root()
        checks = v1_6_readiness(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_6_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_6_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.6 readiness to {out}.")
    table = Table(title="CodeTrials v1.6 readiness")
    for column in ("Check", "Status", "Detail"):
        table.add_column(column)
    for check in checks:
        table.add_row(check.name, check.status, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


@v1_7_app.command("readiness")
def v1_7_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.7 readiness checklist (AI Change Incident Forensics and Recovery)."""
    from codetrials.release.v1_7 import (
        v1_7_readiness,
        v1_7_readiness_markdown,
        v1_7_readiness_summary,
        write_readiness_reports,
    )

    try:
        repo_root = _repo_root()
        checks = v1_7_readiness(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_7_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_7_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.7 readiness to {out}.")
    table = Table(title="CodeTrials v1.7 readiness")
    for column in ("Check", "Status", "Required", "Detail"):
        table.add_column(column)
    for check in checks:
        required = "no" if "(optional)" in check.name else "yes"
        table.add_row(check.name, check.status, required, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


# --- AgentOps Control Plane (v1.8) ----------------------------------------
@agentops_app.command("init")
def agentops_init(
    repo: Annotated[Path | None, typer.Option("--repo")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Create the local AgentOps storage layout."""
    from codetrials.agentops.store import RECORD_KINDS, init_layout

    try:
        repo_root = repo.resolve() if repo is not None else _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot init[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    base = init_layout(repo_root)
    console.print(f"Initialized AgentOps at {base}.")
    console.print(f"[dim]Record kinds: {', '.join(RECORD_KINDS)}[/dim]")
    if out is not None:
        console.print(f"[dim]Latest artifacts will be written under {out}.[/dim]")


@agentops_app.command("status")
def agentops_status() -> None:
    """Summarize the local AgentOps state."""
    from codetrials.agentops.store import is_initialized, status_summary

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot read status[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if not is_initialized(repo_root):
        console.print("AgentOps not initialized. Run `agentops init`.")
        return
    summary = status_summary(repo_root)
    table = Table(title="AgentOps status")
    for column in ("Item", "Value"):
        table.add_column(column)
    for key, value in summary.items():
        table.add_row(key, str(value))
    console.print(table)


@agentops_app.command("clean")
def agentops_clean(
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Remove the local AgentOps store (dry-run by default)."""
    from codetrials.agentops.store import clean

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot clean[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    targets = clean(repo_root, confirm=not dry_run)
    if not targets:
        console.print("Nothing to clean.")
        return
    if dry_run:
        console.print(f"[yellow]Dry-run[/yellow]: would remove {len(targets)} entries.")
        console.print("Re-run with --confirm to delete.")
    else:
        console.print(f"Removed AgentOps store ({len(targets)} entries).")


@agentops_app.command("reasons")
def agentops_reasons() -> None:
    """List the AgentOps reason-code registry and decision states."""
    from codetrials.agentops.reasons import AGENTOPS_REASON_CODES, DECISION_STATES

    table = Table(title="AgentOps reason codes")
    for column in ("Code", "Severity", "Default decision"):
        table.add_column(column)
    for rc in AGENTOPS_REASON_CODES:
        table.add_row(rc.code, rc.severity, rc.default_decision)
    console.print(table)
    console.print(f"[dim]Decision states: {', '.join(DECISION_STATES)}[/dim]")


# --- AgentOps tasks (Phase 3) ---------------------------------------------
def _ao_dict(obj: object) -> "dict[str, object]":
    return cast("dict[str, object]", obj) if isinstance(obj, dict) else {}


def _ao_dict_list(obj: object) -> "list[dict[str, object]]":
    if not isinstance(obj, list):
        return []
    return [cast("dict[str, object]", item) for item in cast("list[object]", obj)]


def _agentops_load_tasks(repo_root: Path, name: str) -> "list[dict[str, object]]":
    from codetrials.agentops.store import load_latest

    return _ao_dict_list(_ao_dict(load_latest(repo_root, name)).get("tasks", []))


@ao_tasks_app.command("mine")
def agentops_tasks_mine(
    since: Annotated[str, typer.Option("--since")] = "180d",
    limit: Annotated[int, typer.Option("--limit")] = 30,
    out: Annotated[Path | None, typer.Option("--out")] = None,
    from_git: Annotated[bool, typer.Option("--from-git")] = False,
    from_github_fixture: Annotated[Path | None, typer.Option("--from-github-fixture")] = None,
) -> None:
    """Mine public-safe tasks from Git history or a GitHub-history fixture."""
    from codetrials.agentops.mine import MineError, mine_from_git, mine_from_github_fixture
    from codetrials.agentops.store import init_layout, save_latest

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot mine[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    init_layout(repo_root)
    try:
        if from_github_fixture is not None:
            tasks = mine_from_github_fixture(from_github_fixture, repo_root=repo_root)
        else:
            tasks = mine_from_git(repo_root, since=since, limit=limit)
    except MineError as error:
        error_console.print(f"[bold red]Mining failed[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    payload = {"count": len(tasks), "tasks": [task.to_dict() for task in tasks]}
    save_latest(repo_root, "tasks.json", payload)
    if out is not None:
        out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    console.print(f"Mined {len(tasks)} tasks (source: "
                  f"{'github-fixture' if from_github_fixture else 'git'}).")


@ao_tasks_app.command("classify")
def agentops_tasks_classify(
    tasks: Annotated[Path | None, typer.Option("--tasks")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Classify mined tasks into category, risk domain, complexity, and guardrail profile."""
    from codetrials.agentops.classify import classify_task
    from codetrials.agentops.store import save_latest
    from codetrials.agentops.task import task_from_dict

    try:
        repo_root = _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot classify[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    if tasks is not None:
        loaded = _ao_dict(json.loads(tasks.read_text(encoding="utf-8")))
        items = _ao_dict_list(loaded.get("tasks", []))
    else:
        items = _agentops_load_tasks(repo_root, "tasks.json")
    classified = [classify_task(task_from_dict(item)) for item in items]
    payload = {"count": len(classified), "tasks": [task.to_dict() for task in classified]}
    save_latest(repo_root, "classified-tasks.json", payload)
    if out is not None:
        out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    table = Table(title="Classified tasks")
    for column in ("Task", "Category", "Risk", "Complexity", "Guardrail"):
        table.add_column(column)
    for task in classified:
        table.add_row(task.task_id, task.task_category, task.risk_domain,
                      task.complexity_bucket, task.guardrail_profile)
    console.print(table)


@ao_tasks_app.command("classify-one")
def agentops_tasks_classify_one(task_id: str) -> None:
    """Classify a single stored task and print its explanation."""
    from codetrials.agentops.classify import classification_explanation, classify_task
    from codetrials.agentops.task import task_from_dict

    repo_root = _repo_root()
    for item in _agentops_load_tasks(repo_root, "tasks.json"):
        if str(item.get("task_id")) == task_id:
            task = classify_task(task_from_dict(item))
            console.print(classification_explanation(task))
            return
    error_console.print(f"[red]Task {task_id} not found in mined tasks.[/red]")
    raise typer.Exit(code=1)


@ao_tasks_app.command("explain")
def agentops_tasks_explain(task_id: str) -> None:
    """Explain the classification of a stored (classified) task."""
    from codetrials.agentops.classify import classification_explanation
    from codetrials.agentops.task import task_from_dict

    repo_root = _repo_root()
    for name in ("classified-tasks.json", "tasks.json"):
        for item in _agentops_load_tasks(repo_root, name):
            if str(item.get("task_id")) == task_id:
                console.print(classification_explanation(task_from_dict(item)))
                return
    error_console.print(f"[red]Task {task_id} not found.[/red]")
    raise typer.Exit(code=1)


@ao_tasks_app.command("list")
def agentops_tasks_list() -> None:
    """List classified tasks (falls back to mined tasks)."""
    repo_root = _repo_root()
    items = _agentops_load_tasks(repo_root, "classified-tasks.json") or \
        _agentops_load_tasks(repo_root, "tasks.json")
    if not items:
        console.print("No tasks. Run `agentops tasks mine`.")
        return
    table = Table(title="AgentOps tasks")
    for column in ("Task", "Source", "Category", "Guardrail"):
        table.add_column(column)
    for item in items:
        table.add_row(str(item.get("task_id")), str(item.get("source")),
                      str(item.get("task_category")), str(item.get("guardrail_profile")))
    console.print(table)


@ao_tasks_app.command("show")
def agentops_tasks_show(task_id: str) -> None:
    """Show a stored task as public-safe JSON."""
    repo_root = _repo_root()
    for name in ("classified-tasks.json", "tasks.json"):
        for item in _agentops_load_tasks(repo_root, name):
            if str(item.get("task_id")) == task_id:
                console.print_json(json.dumps(item))
                return
    error_console.print(f"[red]Task {task_id} not found.[/red]")
    raise typer.Exit(code=1)


@ao_tasks_app.command("validate")
def agentops_tasks_validate(task_id: str) -> None:
    """Validate a stored task against the AgentOps task schema."""
    from codetrials.agentops.task import find_forbidden_keys, task_from_dict, validate_task

    repo_root = _repo_root()
    for name in ("classified-tasks.json", "tasks.json"):
        for item in _agentops_load_tasks(repo_root, name):
            if str(item.get("task_id")) == task_id:
                task = task_from_dict(item)
                errors = validate_task(task) + [
                    f"forbidden key: {key}" for key in find_forbidden_keys(task)
                ]
                if errors:
                    for err in errors:
                        error_console.print(f"[red]- {err}[/red]")
                    raise typer.Exit(code=1)
                console.print(f"Task {task_id} is valid and public-safe.")
                return
    error_console.print(f"[red]Task {task_id} not found.[/red]")
    raise typer.Exit(code=1)


@ao_tasks_app.command("export")
def agentops_tasks_export(
    out: Annotated[Path, typer.Option("--out")],
) -> None:
    """Export classified (or mined) tasks to a file."""
    repo_root = _repo_root()
    items = _agentops_load_tasks(repo_root, "classified-tasks.json") or \
        _agentops_load_tasks(repo_root, "tasks.json")
    payload = {"count": len(items), "tasks": items}
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    console.print(f"Exported {len(items)} tasks to {out}.")


# --- AgentOps agents (Phase 4) --------------------------------------------
@ao_agents_app.command("register")
def agentops_agents_register(name: str) -> None:
    """Register a known or fixture agent into the AgentOps registry."""
    from codetrials.agentops.agents import registry_from_dict
    from codetrials.agentops.store import init_layout, load_latest, save_latest

    repo_root = _repo_root()
    init_layout(repo_root)
    raw = load_latest(repo_root, "agents.json")
    registry = registry_from_dict(cast("dict[str, object] | None", raw))
    registry = registry.register(name)
    save_latest(repo_root, "agents.json", registry.to_dict())
    agent = registry.get(name) or registry.agents[-1]
    console.print(f"Registered {agent.display_name} ({agent.agent_id}, provider {agent.provider}).")


@ao_agents_app.command("list")
def agentops_agents_list() -> None:
    """List registered agents."""
    from codetrials.agentops.agents import registry_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    registry = registry_from_dict(cast("dict[str, object] | None", load_latest(repo_root,
                                                                              "agents.json")))
    if not registry.agents:
        console.print("No agents registered. Run `agentops agents register <name>`.")
        return
    table = Table(title="AgentOps agents")
    for column in ("Agent", "Provider", "Mode", "Cost model"):
        table.add_column(column)
    for agent in registry.agents:
        table.add_row(agent.agent_id, agent.provider, agent.execution_mode, agent.cost_model)
    console.print(table)


@ao_agents_app.command("show")
def agentops_agents_show(agent_id: str) -> None:
    """Show one registered agent's capability model."""
    from codetrials.agentops.agents import explain_agent, registry_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    registry = registry_from_dict(cast("dict[str, object] | None", load_latest(repo_root,
                                                                              "agents.json")))
    agent = registry.get(agent_id)
    if agent is None:
        error_console.print(f"[red]Agent {agent_id} not registered.[/red]")
        raise typer.Exit(code=1)
    console.print_json(json.dumps(agent.to_dict()))
    console.print(explain_agent(agent))


@ao_agents_app.command("doctor")
def agentops_agents_doctor() -> None:
    """Check whether registered agents' tools and credentials are available."""
    from codetrials.agentops.agents import doctor, registry_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    registry = registry_from_dict(cast("dict[str, object] | None", load_latest(repo_root,
                                                                              "agents.json")))
    if not registry.agents:
        console.print("No agents registered.")
        return
    table = Table(title="AgentOps agent doctor")
    for column in ("Agent", "Status", "Note"):
        table.add_column(column)
    for agent in registry.agents:
        health = doctor(agent)
        table.add_row(agent.agent_id, health.status, health.note)
    console.print(table)
    console.print("[dim]Fixture agents are always ready; real agents may need tools/credentials."
                  "[/dim]")


# --- AgentOps benchmark (Phase 5) -----------------------------------------
@ao_benchmark_app.command("create")
def agentops_benchmark_create(
    tasks: Annotated[Path | None, typer.Option("--tasks")] = None,
    agents: Annotated[str, typer.Option("--agents")] = "fixture-good,fixture-risky",
    attempts: Annotated[int, typer.Option("--attempts")] = 3,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Create a benchmark manifest from classified tasks and a list of agents."""
    from codetrials.agentops.benchmark import BenchmarkError, build_manifest
    from codetrials.agentops.store import init_layout, save_latest

    repo_root = _repo_root()
    init_layout(repo_root)
    if tasks is not None:
        loaded = _ao_dict(json.loads(tasks.read_text(encoding="utf-8")))
        items = _ao_dict_list(loaded.get("tasks", []))
    else:
        items = _agentops_load_tasks(repo_root, "classified-tasks.json")
    agent_ids = tuple(a.strip() for a in agents.split(",") if a.strip())
    try:
        manifest = build_manifest(list(items), agent_ids, attempts=attempts)
    except BenchmarkError as error:
        error_console.print(f"[bold red]Cannot create benchmark[/bold red]\n{error}")
        raise typer.Exit(code=1) from error
    save_latest(repo_root, "benchmark-manifest.json", manifest.to_dict())
    if out is not None:
        out.write_text(json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(f"Created {manifest.benchmark_id}: {len(manifest.tasks)} tasks x "
                  f"{len(manifest.agents)} agents x {manifest.attempts} attempts.")


@ao_benchmark_app.command("validate")
def agentops_benchmark_validate(manifest_path: Path) -> None:
    """Validate a benchmark manifest."""
    from codetrials.agentops.benchmark import manifest_from_dict, validate_manifest

    manifest = manifest_from_dict(_ao_dict(json.loads(manifest_path.read_text(encoding="utf-8"))))
    errors = validate_manifest(manifest)
    if errors:
        for err in errors:
            error_console.print(f"[red]- {err}[/red]")
        raise typer.Exit(code=1)
    console.print(f"{manifest.benchmark_id} is valid.")


@ao_benchmark_app.command("explain")
def agentops_benchmark_explain(manifest_path: Path) -> None:
    """Explain a benchmark manifest."""
    from codetrials.agentops.benchmark import explain_manifest, manifest_from_dict

    manifest = manifest_from_dict(_ao_dict(json.loads(manifest_path.read_text(encoding="utf-8"))))
    console.print(explain_manifest(manifest))


@ao_benchmark_app.command("run")
def agentops_benchmark_run(
    manifest_path: Annotated[Path | None, typer.Option("--manifest")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run a benchmark (fixture agents run offline; unavailable real agents skip)."""
    from codetrials.agentops.agents import doctor, registry_from_dict
    from codetrials.agentops.benchmark import manifest_from_dict, run_benchmark
    from codetrials.agentops.store import (
        init_layout,
        load_latest,
        save_latest,
        save_record,
    )

    repo_root = _repo_root()
    init_layout(repo_root)
    if manifest_path is not None:
        manifest = manifest_from_dict(
            _ao_dict(json.loads(manifest_path.read_text(encoding="utf-8"))))
    else:
        raw = load_latest(repo_root, "benchmark-manifest.json")
        if not isinstance(raw, dict):
            error_console.print("[red]No benchmark manifest. Run `benchmark create` first.[/red]")
            raise typer.Exit(code=1)
        manifest = manifest_from_dict(cast("dict[str, object]", raw))
    registry = registry_from_dict(cast("dict[str, object] | None", load_latest(repo_root,
                                                                              "agents.json")))
    available = {a.agent_id for a in registry.agents if doctor(a).status == "ready"}
    run = run_benchmark(manifest, available_agents=available)
    save_record(repo_root, "benchmarks", manifest.benchmark_id, run.to_dict())
    save_latest(repo_root, "benchmark-run.json", run.to_dict())
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "benchmark-run.json").write_text(
            json.dumps(run.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(f"Ran {manifest.benchmark_id}: status {run.status}, {run.attempts_run} run, "
                  f"{run.attempts_skipped} skipped.")


@ao_benchmark_app.command("status")
def agentops_benchmark_status(benchmark: Annotated[str, typer.Argument()] = "latest") -> None:
    """Show the status of a benchmark run."""
    from codetrials.agentops.store import load_record

    repo_root = _repo_root()
    raw = load_record(repo_root, "benchmarks", benchmark)
    if not isinstance(raw, dict):
        console.print("No benchmark run found.")
        return
    data = cast("dict[str, object]", raw)
    console.print(f"{data.get('benchmark_id')}: status {data.get('status')}, "
                  f"{data.get('attempts_run')} run, {data.get('attempts_skipped')} skipped.")


@ao_benchmark_app.command("cancel")
def agentops_benchmark_cancel(
    benchmark: Annotated[str, typer.Argument()] = "latest",
    confirm: Annotated[bool, typer.Option("--confirm")] = False,
) -> None:
    """Cancel a benchmark run (confirm-gated)."""
    if not confirm:
        console.print("[yellow]Re-run with --confirm to cancel the benchmark.[/yellow]")
        raise typer.Exit(code=0)
    console.print(f"Marked benchmark {benchmark} as cancelled (local record only).")


# --- AgentOps benchmark normalize (Phase 6) -------------------------------
@ao_benchmark_app.command("normalize")
def agentops_benchmark_normalize(
    benchmark: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Normalize raw benchmark outcomes into public-safe bucketed results."""
    from codetrials.agentops.benchmark import run_from_dict
    from codetrials.agentops.normalize import normalize_benchmark
    from codetrials.agentops.store import load_record, save_latest

    repo_root = _repo_root()
    raw = load_record(repo_root, "benchmarks", benchmark)
    if not isinstance(raw, dict):
        error_console.print("[red]No benchmark run found. Run `benchmark run` first.[/red]")
        raise typer.Exit(code=1)
    results = normalize_benchmark(run_from_dict(cast("dict[str, object]", raw)))
    save_latest(repo_root, "benchmark-results.json", results.to_dict())
    if out is not None:
        out.write_text(json.dumps(results.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(f"Normalized {len(results.results)} agent/category results for "
                  f"{results.benchmark_id}.")


@ao_benchmark_app.command("results")
def agentops_benchmark_results(benchmark: Annotated[str, typer.Argument()] = "latest") -> None:
    """Show normalized benchmark results."""
    from codetrials.agentops.normalize import results_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "benchmark-results.json")
    if not isinstance(raw, dict):
        console.print("No normalized results. Run `benchmark normalize`.")
        return
    results = results_from_dict(cast("dict[str, object]", raw))
    table = Table(title=f"Benchmark results ({results.benchmark_id})")
    for column in ("Agent", "Category", "n", "Correctness", "Risk", "Cost", "Variance"):
        table.add_column(column)
    for r in results.results:
        table.add_row(r.agent_id, r.task_category, str(r.sample_size), r.correctness_status,
                      r.risk_status, r.cost_bucket, r.variance_bucket)
    console.print(table)


@ao_benchmark_app.command("explain-result")
def agentops_benchmark_explain_result(result_id: str) -> None:
    """Explain a normalized benchmark result."""
    from codetrials.agentops.normalize import explain_result, results_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "benchmark-results.json")
    results = results_from_dict(cast("dict[str, object]", raw)) if isinstance(raw, dict) else None
    result = results.get(result_id) if results else None
    if result is None:
        error_console.print(f"[red]Result {result_id} not found.[/red]")
        raise typer.Exit(code=1)
    console.print(explain_result(result))


# --- AgentOps trust model (Phase 7) ---------------------------------------
@ao_trust_app.command("build")
def agentops_trust_build(
    benchmark: Annotated[str, typer.Option("--benchmark")] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Build a repo-specific trust model from normalized benchmark results."""
    from codetrials.agentops.normalize import results_from_dict
    from codetrials.agentops.store import load_latest, repo_ref_hash, save_latest
    from codetrials.agentops.trust import build_trust_model

    repo_root = _repo_root()
    raw = load_latest(repo_root, "benchmark-results.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No benchmark results. Run `benchmark normalize` first.[/red]")
        raise typer.Exit(code=1)
    model = build_trust_model(
        results_from_dict(cast("dict[str, object]", raw)),
        repo_ref_hash=repo_ref_hash(repo_root))
    save_latest(repo_root, "trust-model.json", model.to_dict())
    if out is not None:
        out.write_text(json.dumps(model.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(f"Built {model.trust_model_id} with {len(model.agent_profiles)} profiles.")


@ao_trust_app.command("show")
def agentops_trust_show() -> None:
    """Show the trust model as an agent/category matrix."""
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.trust import trust_model_from_dict

    repo_root = _repo_root()
    raw = load_latest(repo_root, "trust-model.json")
    if not isinstance(raw, dict):
        console.print("No trust model. Run `trust build`.")
        return
    model = trust_model_from_dict(cast("dict[str, object]", raw))
    table = Table(title=f"Trust model ({model.trust_model_id})")
    for column in ("Agent", "Category", "Trust", "Confidence", "n", "Guardrail"):
        table.add_column(column)
    for p in model.agent_profiles:
        table.add_row(p.agent_id, p.task_category, p.trust_level, p.confidence,
                      str(p.sample_size), p.recommended_guardrail_profile)
    console.print(table)


@ao_trust_app.command("explain")
def agentops_trust_explain(
    agent_id: str,
    task_category: Annotated[str, typer.Option("--task-category")] = "bugfix",
) -> None:
    """Explain one agent's trust for a task category."""
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.trust import explain_profile, trust_model_from_dict

    repo_root = _repo_root()
    raw = load_latest(repo_root, "trust-model.json")
    model = trust_model_from_dict(cast("dict[str, object]", raw)) if isinstance(raw, dict) else None
    profile = model.profile(agent_id, task_category) if model else None
    if profile is None:
        error_console.print(f"[red]No profile for {agent_id}/{task_category}.[/red]")
        raise typer.Exit(code=1)
    console.print(explain_profile(profile))


@ao_trust_app.command("calibrate")
def agentops_trust_calibrate(trust_model: str = "latest") -> None:
    """Show calibration (confidence distribution) for the trust model."""
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.trust import confidence_summary, trust_model_from_dict

    repo_root = _repo_root()
    raw = load_latest(repo_root, "trust-model.json")
    if not isinstance(raw, dict):
        console.print("No trust model. Run `trust build`.")
        return
    summary = confidence_summary(trust_model_from_dict(cast("dict[str, object]", raw)))
    console.print_json(json.dumps(summary))


@ao_trust_app.command("confidence")
def agentops_trust_confidence(trust_model: str = "latest") -> None:
    """Show overall confidence and insufficient-evidence counts."""
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.trust import confidence_summary, trust_model_from_dict

    repo_root = _repo_root()
    raw = load_latest(repo_root, "trust-model.json")
    if not isinstance(raw, dict):
        console.print("No trust model. Run `trust build`.")
        return
    summary = confidence_summary(trust_model_from_dict(cast("dict[str, object]", raw)))
    conf = cast("dict[str, int]", summary["confidence"])
    console.print(f"Profiles: {summary['profiles']}; confidence "
                  f"high {conf['high']}, medium {conf['medium']}, low {conf['low']}; "
                  f"insufficient evidence: {summary['insufficient_evidence']}.")


# --- AgentOps routing policy (Phase 8) ------------------------------------
@ao_routing_policy_app.command("compile")
def agentops_routing_policy_compile(
    trust_model: Annotated[Path | None, typer.Option("--trust-model")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Compile a routing policy YAML from the trust model."""
    from codetrials.agentops.routing_policy import compile_policy, policy_to_yaml
    from codetrials.agentops.store import load_latest, save_latest
    from codetrials.agentops.trust import trust_model_from_dict

    repo_root = _repo_root()
    if trust_model is not None:
        raw = json.loads(trust_model.read_text(encoding="utf-8"))
    else:
        raw = load_latest(repo_root, "trust-model.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No trust model. Run `trust build` first.[/red]")
        raise typer.Exit(code=1)
    policy = compile_policy(trust_model_from_dict(cast("dict[str, object]", raw)))
    text = policy_to_yaml(policy)
    save_latest(repo_root, "routing-policy.yaml", text)
    if out is not None:
        out.write_text(text, encoding="utf-8")
    routing = cast("dict[str, object]", policy["task_routing"])
    console.print(f"Compiled routing policy with {len(routing)} categories.")


@ao_routing_policy_app.command("validate")
def agentops_routing_policy_validate(policy_path: Path) -> None:
    """Validate a routing policy YAML."""
    from codetrials.agentops.routing_policy import load_policy, validate_policy

    policy = load_policy(policy_path.read_text(encoding="utf-8"))
    errors = validate_policy(policy)
    if errors:
        for err in errors:
            error_console.print(f"[red]- {err}[/red]")
        raise typer.Exit(code=1)
    console.print("Routing policy is valid.")


@ao_routing_policy_app.command("explain")
def agentops_routing_policy_explain(policy_path: Path) -> None:
    """Explain a routing policy YAML."""
    from codetrials.agentops.routing_policy import explain_policy, load_policy

    console.print(explain_policy(load_policy(policy_path.read_text(encoding="utf-8"))))


# --- AgentOps route + guardrails (Phase 9) --------------------------------
def _agentops_load_policy(repo_root: Path, policy_path: "Path | None") -> "dict[str, object]":
    from codetrials.agentops.routing_policy import load_policy
    from codetrials.agentops.store import latest_text

    if policy_path is not None:
        return load_policy(policy_path.read_text(encoding="utf-8"))
    text = latest_text(repo_root, "routing-policy.yaml")
    if text is None:
        error_console.print("[red]No routing policy. Run `routing-policy compile` first.[/red]")
        raise typer.Exit(code=1)
    return load_policy(text)


def _agentops_trust_model(repo_root: Path):
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.trust import trust_model_from_dict

    raw = load_latest(repo_root, "trust-model.json")
    return trust_model_from_dict(cast("dict[str, object]", raw)) if isinstance(raw, dict) else None


@agentops_app.command("route")
def agentops_route(
    issue: Annotated[Path | None, typer.Option("--issue")] = None,
    task: Annotated[str | None, typer.Option("--task")] = None,
    policy: Annotated[Path | None, typer.Option("--policy")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Route a new issue or stored task to an agent, fallback, human, shadow, or block."""
    from codetrials.agentops.mine import MineError, task_from_issue_fixture
    from codetrials.agentops.router import explain_routing, route_task
    from codetrials.agentops.store import init_layout, save_latest, save_record
    from codetrials.agentops.task import task_from_dict

    repo_root = _repo_root()
    init_layout(repo_root)
    if issue is not None:
        try:
            routed_task = task_from_issue_fixture(issue, repo_root=repo_root)
        except MineError as error:
            error_console.print(f"[red]{error}[/red]")
            raise typer.Exit(code=1) from error
    elif task is not None:
        found = None
        for name in ("classified-tasks.json", "tasks.json"):
            for item in _agentops_load_tasks(repo_root, name):
                if str(item.get("task_id")) == task:
                    found = task_from_dict(item)
                    break
            if found:
                break
        if found is None:
            error_console.print(f"[red]Task {task} not found.[/red]")
            raise typer.Exit(code=1)
        routed_task = found
    else:
        error_console.print("[red]Provide --issue or --task.[/red]")
        raise typer.Exit(code=2)
    policy_dict = _agentops_load_policy(repo_root, policy)
    decision = route_task(routed_task, policy_dict, trust_model=_agentops_trust_model(repo_root))
    save_latest(repo_root, "routing-decision.json", decision.to_dict())
    save_record(repo_root, "routing", decision.routing_decision_id, decision.to_dict())
    if out is not None:
        out.write_text(json.dumps(decision.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(explain_routing(decision))


@agentops_app.command("route-explain")
def agentops_route_explain(target: Annotated[str, typer.Argument()] = "latest") -> None:
    """Explain the latest routing decision."""
    from codetrials.agentops.router import explain_routing, routing_decision_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "routing-decision.json")
    if not isinstance(raw, dict):
        console.print("No routing decision. Run `agentops route`.")
        return
    console.print(explain_routing(routing_decision_from_dict(cast("dict[str, object]", raw))))


@ao_guardrails_app.command("plan")
def agentops_guardrails_plan(
    route: Annotated[str, typer.Option("--route")] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Plan guardrails for the latest routing decision."""
    from codetrials.agentops.guardrails import explain_guardrails, plan_guardrails
    from codetrials.agentops.router import routing_decision_from_dict
    from codetrials.agentops.store import load_latest, save_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "routing-decision.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No routing decision. Run `agentops route` first.[/red]")
        raise typer.Exit(code=1)
    plan = plan_guardrails(routing_decision_from_dict(cast("dict[str, object]", raw)))
    save_latest(repo_root, "guardrail-plan.json", plan.to_dict())
    if out is not None:
        out.write_text(json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(explain_guardrails(plan))


@ao_guardrails_app.command("explain")
def agentops_guardrails_explain(target: Annotated[str, typer.Argument()] = "latest") -> None:
    """Explain the latest guardrail plan."""
    from codetrials.agentops.guardrails import explain_guardrails, plan_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "guardrail-plan.json")
    if not isinstance(raw, dict):
        console.print("No guardrail plan. Run `agentops guardrails plan`.")
        return
    console.print(explain_guardrails(plan_from_dict(cast("dict[str, object]", raw))))


# --- AgentOps shadow mode (Phase 10) --------------------------------------
@agentops_app.command("shadow")
def agentops_shadow(
    from_pr_fixture: Annotated[Path | None, typer.Option("--from-pr-fixture")] = None,
    from_latest_pr: Annotated[bool, typer.Option("--from-latest-pr")] = False,
    policy: Annotated[Path | None, typer.Option("--policy")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Compare CodeTrials' recommendation against the agent a team actually used."""
    from codetrials.agentops.shadow import ShadowError, explain_shadow, shadow_decision
    from codetrials.agentops.store import init_layout, save_latest, save_record

    repo_root = _repo_root()
    init_layout(repo_root)
    if from_pr_fixture is None and not from_latest_pr:
        error_console.print("[red]Provide --from-pr-fixture or --from-latest-pr.[/red]")
        raise typer.Exit(code=2)
    fixture = from_pr_fixture or (repo_root / "fixtures" / "agentops" / "prs"
                                  / "claude-backend-bugfix.json")
    policy_dict = _agentops_load_policy(repo_root, policy)
    try:
        decision = shadow_decision(fixture, policy_dict,
                                   trust_model=_agentops_trust_model(repo_root),
                                   repo_root=repo_root)
    except ShadowError as error:
        error_console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    save_latest(repo_root, "shadow-decision.json", decision.to_dict())
    save_record(repo_root, "shadows", decision.shadow_decision_id, decision.to_dict())
    if out is not None:
        out.write_text(json.dumps(decision.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(explain_shadow(decision))


@agentops_app.command("shadow-report")
def agentops_shadow_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render an HTML report for the latest shadow decision."""
    from codetrials.agentops.shadow import shadow_from_dict, shadow_report_html
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "shadow-decision.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No shadow decision. Run `agentops shadow` first.[/red]")
        raise typer.Exit(code=1)
    report = shadow_report_html(shadow_from_dict(cast("dict[str, object]", raw)))
    if out is not None:
        out.write_text(report, encoding="utf-8")
        console.print(f"Wrote shadow report to {out}.")
    else:
        console.print(report)


# --- AgentOps traces + prefix features (Phase 11) -------------------------
@ao_traces_app.command("ingest")
def agentops_traces_ingest(
    from_fixture: Annotated[Path | None, typer.Option("--from-fixture")] = None,
) -> None:
    """Ingest a live/fixture agent trace into a public-safe session."""
    from codetrials.agentops.store import init_layout, save_latest, save_record
    from codetrials.agentops.traces import TraceError, ingest_trace

    repo_root = _repo_root()
    init_layout(repo_root)
    if from_fixture is None:
        error_console.print("[red]Provide --from-fixture.[/red]")
        raise typer.Exit(code=2)
    try:
        session = ingest_trace(from_fixture)
    except TraceError as error:
        error_console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    save_latest(repo_root, "trace-session.json", session.to_dict())
    save_record(repo_root, "traces", session.session_id, session.to_dict())
    console.print(f"Ingested trace {session.session_id}: {len(session.events)} public-safe events.")


@ao_traces_app.command("tail")
def agentops_traces_tail(
    target: Annotated[str, typer.Argument()] = "latest", count: int = 5
) -> None:
    """Show the tail of the latest ingested trace."""
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "trace-session.json")
    if not isinstance(raw, dict):
        console.print("No ingested trace. Run `traces ingest`.")
        return
    data = cast("dict[str, object]", raw)
    events = cast("list[object]", data.get("events", []))[-count:]
    console.print_json(json.dumps(events))


@ao_traces_app.command("summarize")
def agentops_traces_summarize(target: Annotated[str, typer.Argument()] = "latest") -> None:
    """Summarize the latest ingested trace."""
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "trace-session.json")
    if not isinstance(raw, dict):
        console.print("No ingested trace. Run `traces ingest`.")
        return
    data = cast("dict[str, object]", raw)
    console.print_json(json.dumps({
        "session_id": data.get("session_id"),
        "task_category": data.get("task_category"),
        "event_count": data.get("event_count"),
        "cost_units_total": data.get("cost_units_total"),
        "progress_score": data.get("progress_score"),
    }))


def _agentops_reingest_session(repo_root: Path):
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.traces import TraceEvent, TraceSession

    loaded = load_latest(repo_root, "trace-session.json")
    if not isinstance(loaded, dict):
        return None
    raw = cast("dict[str, object]", loaded)
    events = tuple(
        TraceEvent(
            event_class=str(e.get("event_class", "")),
            file_category=str(e.get("file_category", "")),
            change_class=str(e.get("change_class", "")),
            command_signal=str(e.get("command_signal", "")),
            test_result=str(e.get("test_result", "")),
        )
        for e in cast("list[dict[str, object]]", raw.get("events", []))
    )
    return TraceSession(
        session_id=str(raw.get("session_id", "")),
        task_category=str(raw.get("task_category", "unknown")),
        allowed_categories=tuple(str(c) for c in cast("list[object]",
                                                      raw.get("allowed_categories", []))),
        events=events,
        cost_units_total=int(cast("int", raw.get("cost_units_total", 0))),
        last_progress=float(cast("float", raw.get("progress_score", 0.0))),
    )


@ao_monitor_app.command("features")
def agentops_monitor_features(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Extract public-safe prefix features from the latest ingested trace."""
    from codetrials.agentops.store import save_latest
    from codetrials.agentops.traces import extract_prefix_features

    repo_root = _repo_root()
    session = _agentops_reingest_session(repo_root)
    if session is None:
        error_console.print("[red]No ingested trace. Run `traces ingest` first.[/red]")
        raise typer.Exit(code=1)
    features = extract_prefix_features(session)
    save_latest(repo_root, "prefix-features.json", features.to_dict())
    if out is not None:
        out.write_text(json.dumps(features.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(f"Extracted prefix features for {features.session_id} "
                  f"(hash {features.features_hash[:12]}).")


@ao_monitor_app.command("features-explain")
def agentops_monitor_features_explain(target: Annotated[str, typer.Argument()] = "latest") -> None:
    """Explain the latest prefix features."""
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.traces import explain_features, features_from_dict

    repo_root = _repo_root()
    raw = load_latest(repo_root, "prefix-features.json")
    if not isinstance(raw, dict):
        console.print("No prefix features. Run `monitor features`.")
        return
    console.print(explain_features(features_from_dict(cast("dict[str, object]", raw))))


# --- AgentOps monitor evaluate (Phase 12) ---------------------------------
@ao_monitor_app.command("evaluate")
def agentops_monitor_evaluate(
    target: Annotated[str, typer.Argument()] = "latest",
    mode: Annotated[str, typer.Option("--mode")] = "enforce",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Evaluate early-warning rules on the latest prefix features."""
    from codetrials.agentops.monitor import evaluate_monitor, explain_monitor
    from codetrials.agentops.store import load_latest, save_latest, save_record
    from codetrials.agentops.traces import features_from_dict

    repo_root = _repo_root()
    raw = load_latest(repo_root, "prefix-features.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No prefix features. Run `monitor features` first.[/red]")
        raise typer.Exit(code=1)
    features = features_from_dict(cast("dict[str, object]", raw))
    result = evaluate_monitor(features, mode=mode)
    save_latest(repo_root, "monitor-result.json", result.to_dict())
    save_record(repo_root, "monitors", result.monitor_result_id, result.to_dict())
    if out is not None:
        out.write_text(json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(explain_monitor(result))


@ao_monitor_app.command("explain")
def agentops_monitor_explain(target: Annotated[str, typer.Argument()] = "latest") -> None:
    """Explain the latest monitor result."""
    from codetrials.agentops.monitor import explain_monitor, monitor_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "monitor-result.json")
    if not isinstance(raw, dict):
        console.print("No monitor result. Run `monitor evaluate`.")
        return
    console.print(explain_monitor(monitor_from_dict(cast("dict[str, object]", raw))))


# --- AgentOps learned risk scaffold (Phase 13) ----------------------------
@ao_monitor_app.command("train")
def agentops_monitor_train(
    from_benchmarks: Annotated[str, typer.Option("--from-benchmarks")] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Train the experimental learned risk scaffold from benchmark outcomes."""
    from codetrials.agentops.benchmark import run_from_dict
    from codetrials.agentops.monitor_model import explain_model, train_from_benchmark
    from codetrials.agentops.store import load_record, save_latest

    repo_root = _repo_root()
    raw = load_record(repo_root, "benchmarks", from_benchmarks)
    if not isinstance(raw, dict):
        error_console.print("[red]No benchmark run. Run `benchmark run` first.[/red]")
        raise typer.Exit(code=1)
    model = train_from_benchmark(run_from_dict(cast("dict[str, object]", raw)))
    save_latest(repo_root, "monitor-model.json", model.to_dict())
    if out is not None:
        out.write_text(json.dumps(model.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print("[yellow]EXPERIMENTAL[/yellow] " + explain_model(model))


@ao_monitor_app.command("score")
def agentops_monitor_score(
    target: Annotated[str, typer.Argument()] = "latest",
    model: Annotated[Path | None, typer.Option("--model")] = None,
) -> None:
    """Score the latest prefix features with the experimental learned model."""
    from codetrials.agentops.monitor_model import model_from_dict, score_prefix
    from codetrials.agentops.store import load_latest
    from codetrials.agentops.traces import features_from_dict

    repo_root = _repo_root()
    if model is not None:
        model_raw = json.loads(model.read_text(encoding="utf-8"))
    else:
        model_raw = load_latest(repo_root, "monitor-model.json")
    if not isinstance(model_raw, dict):
        error_console.print("[red]No monitor model. Run `monitor train` first.[/red]")
        raise typer.Exit(code=1)
    features_raw = load_latest(repo_root, "prefix-features.json")
    if not isinstance(features_raw, dict):
        error_console.print("[red]No prefix features. Run `monitor features` first.[/red]")
        raise typer.Exit(code=1)
    result = score_prefix(
        features_from_dict(cast("dict[str, object]", features_raw)),
        model_from_dict(cast("dict[str, object]", model_raw)),
    )
    console.print(f"[yellow]EXPERIMENTAL[/yellow] risk bucket: {result.risk_bucket} "
                  f"(raw score {result.raw_score}).")


@ao_monitor_app.command("model-explain")
def agentops_monitor_model_explain(model_path: Path) -> None:
    """Explain an experimental learned monitor model."""
    from codetrials.agentops.monitor_model import explain_model, model_from_dict

    raw = json.loads(model_path.read_text(encoding="utf-8"))
    console.print(explain_model(model_from_dict(_ao_dict(raw))))


# --- AgentOps intervention (Phase 14) -------------------------------------
@agentops_app.command("intervention")
def agentops_intervention(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Convert the latest monitor result into a safe intervention action."""
    from codetrials.agentops.intervention import build_intervention, explain_intervention
    from codetrials.agentops.monitor import monitor_from_dict
    from codetrials.agentops.store import load_latest, save_latest, save_record

    repo_root = _repo_root()
    raw = load_latest(repo_root, "monitor-result.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No monitor result. Run `monitor evaluate` first.[/red]")
        raise typer.Exit(code=1)
    intervention = build_intervention(monitor_from_dict(cast("dict[str, object]", raw)))
    save_latest(repo_root, "intervention.json", intervention.to_dict())
    save_record(repo_root, "interventions", intervention.intervention_id, intervention.to_dict())
    if out is not None:
        out.write_text(json.dumps(intervention.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(explain_intervention(intervention))


@agentops_app.command("intervention-explain")
def agentops_intervention_explain(target: Annotated[str, typer.Argument()] = "latest") -> None:
    """Explain the latest intervention."""
    from codetrials.agentops.intervention import explain_intervention, intervention_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "intervention.json")
    if not isinstance(raw, dict):
        console.print("No intervention. Run `agentops intervention`.")
        return
    console.print(explain_intervention(intervention_from_dict(cast("dict[str, object]", raw))))


@agentops_app.command("intervention-apply")
def agentops_intervention_apply(
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Apply the latest intervention (dry-run by default; mutation requires --confirm)."""
    from codetrials.agentops.intervention import apply_intervention, intervention_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "intervention.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No intervention. Run `agentops intervention` first.[/red]")
        raise typer.Exit(code=1)
    intervention = intervention_from_dict(cast("dict[str, object]", raw))
    result = apply_intervention(intervention, confirm=not dry_run)
    status = "applied" if result.applied else "not applied"
    console.print(f"Intervention {result.action}: {status}. {result.note}")


# --- AgentOps fallback + handoff (Phase 15) -------------------------------
@agentops_app.command("fallback-plan")
def agentops_fallback_plan(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Build a fallback plan from the latest routing decision and monitor result."""
    from codetrials.agentops.fallback import build_fallback_plan, explain_fallback
    from codetrials.agentops.store import load_latest, save_latest

    repo_root = _repo_root()
    routing = load_latest(repo_root, "routing-decision.json")
    monitor = load_latest(repo_root, "monitor-result.json")
    if not isinstance(monitor, dict):
        error_console.print("[red]No monitor result. Run `monitor evaluate` first.[/red]")
        raise typer.Exit(code=1)
    plan = build_fallback_plan(
        cast("dict[str, object]", routing) if isinstance(routing, dict) else {},
        cast("dict[str, object]", monitor),
    )
    save_latest(repo_root, "fallback-plan.json", plan.to_dict())
    if out is not None:
        out.write_text(json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(explain_fallback(plan))


@agentops_app.command("switch-agent")
def agentops_switch_agent(
    from_session: Annotated[str, typer.Option("--from-session")] = "latest",
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Recommend or execute (confirm-gated) a switch to the fallback agent."""
    from codetrials.agentops.fallback import fallback_from_dict, switch_agent
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "fallback-plan.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No fallback plan. Run `agentops fallback-plan` first.[/red]")
        raise typer.Exit(code=1)
    result = switch_agent(fallback_from_dict(cast("dict[str, object]", raw)), confirm=not dry_run)
    status = "executed" if result.executed else "not executed"
    console.print(f"Switch {result.from_agent or '(none)'} -> {result.to_agent or '(none)'}: "
                  f"{status}. {result.note}")


@agentops_app.command("handoff")
def agentops_handoff(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("handoff"),
) -> None:
    """Package the latest risky run for human review."""
    from codetrials.agentops.handoff import build_handoff
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()

    def _d(name: str) -> "dict[str, object] | None":
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else None

    result = build_handoff(
        out,
        task=_d("classified-tasks.json"),
        routing=_d("routing-decision.json"),
        trace_summary=_d("trace-session.json"),
        monitor=_d("monitor-result.json"),
        intervention=_d("intervention.json"),
    )
    console.print(f"Wrote handoff package to {result.directory} ({len(result.files)} files).")


@agentops_app.command("handoff-report")
def agentops_handoff_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a public-safe handoff report."""
    from codetrials.agentops.handoff import handoff_report_md
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()

    def _d(name: str) -> "dict[str, object] | None":
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else None

    report = handoff_report_md(_d("classified-tasks.json"), _d("monitor-result.json"),
                               _d("intervention.json"))
    if out is not None:
        out.write_text(report, encoding="utf-8")
        console.print(f"Wrote handoff report to {out}.")
    else:
        console.print(report)


# --- AgentOps proof (Phase 16) --------------------------------------------
def _agentops_proof_inputs(repo_root: Path) -> "dict[str, object | None]":
    from codetrials.agentops.store import latest_text, load_latest

    def _d(name: str) -> "dict[str, object] | None":
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else None

    return {
        "task": _d("tasks.json"),
        "classified_task": _d("classified-tasks.json"),
        "benchmark": _d("benchmark-results.json"),
        "trust_model": _d("trust-model.json"),
        "routing_policy": latest_text(repo_root, "routing-policy.yaml"),
        "routing_decision": _d("routing-decision.json"),
        "trace_features": _d("prefix-features.json"),
        "monitor_result": _d("monitor-result.json"),
        "intervention": _d("intervention.json"),
    }


@agentops_app.command("proof")
def agentops_proof(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a signed AgentOps proof over the latest artifacts."""
    from codetrials.agentops.proof import ProofError, build_agentops_proof, explain_proof
    from codetrials.agentops.store import save_latest, save_record

    repo_root = _repo_root()
    inputs = _agentops_proof_inputs(repo_root)
    try:
        proof = build_agentops_proof(**inputs)  # type: ignore[arg-type]
    except ProofError as error:
        error_console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    save_latest(repo_root, "agentops-proof.json", proof.to_dict())
    save_record(repo_root, "proofs", proof.proof_id, proof.to_dict())
    if out is not None:
        out.write_text(json.dumps(proof.to_dict(), indent=2) + "\n", encoding="utf-8")
    console.print(explain_proof(proof))


@agentops_app.command("proof-verify")
def agentops_proof_verify(proof_path: Path) -> None:
    """Verify an AgentOps proof signature."""
    from codetrials.agentops.proof import proof_from_dict, verify_agentops_proof

    proof = proof_from_dict(_ao_dict(json.loads(proof_path.read_text(encoding="utf-8"))))
    if verify_agentops_proof(proof):
        console.print(f"[green]VALID[/green] {proof.proof_id} (decision {proof.decision}).")
    else:
        error_console.print(f"[red]INVALID[/red] {proof.proof_id}: signature does not verify.")
        raise typer.Exit(code=1)


@agentops_app.command("proof-explain")
def agentops_proof_explain(proof_path: Path) -> None:
    """Explain an AgentOps proof."""
    from codetrials.agentops.proof import explain_proof, proof_from_dict

    proof = proof_from_dict(_ao_dict(json.loads(proof_path.read_text(encoding="utf-8"))))
    console.print(explain_proof(proof))


@agentops_app.command("proof-bundle")
def agentops_proof_bundle(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("agentops-proof-bundle.zip"),
) -> None:
    """Bundle the latest proof and a public-safe artifact-hash manifest into a zip."""
    from codetrials.agentops.proof import bundle_proof, proof_from_dict
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "agentops-proof.json")
    if not isinstance(raw, dict):
        error_console.print("[red]No proof. Run `agentops proof` first.[/red]")
        raise typer.Exit(code=1)
    proof = proof_from_dict(cast("dict[str, object]", raw))
    inputs = _agentops_proof_inputs(repo_root)
    artifacts = {k: v for k, v in inputs.items() if v is not None}
    path = bundle_proof(proof, artifacts, out)
    console.print(f"Wrote proof bundle to {path}.")


# --- AgentOps report (Phase 17) -------------------------------------------
@agentops_app.command("report")
def agentops_report(
    target: Annotated[str, typer.Argument()] = "latest",
    report_format: Annotated[str, typer.Option("--format")] = "html",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate the AgentOps report (HTML or Markdown)."""
    from codetrials.agentops.report import (
        ReportContext,
        build_report_html,
        build_report_markdown,
    )
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()

    def _d(name: str) -> "dict[str, object] | None":
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else None

    ctx = ReportContext(
        trust_model=_d("trust-model.json"),
        routing_decision=_d("routing-decision.json"),
        shadow_decision=_d("shadow-decision.json"),
        monitor_result=_d("monitor-result.json"),
        intervention=_d("intervention.json"),
        proof=_d("agentops-proof.json"),
        benchmark_results=_d("benchmark-results.json"),
    )
    report = (build_report_markdown(ctx) if report_format == "markdown"
              else build_report_html(ctx))
    if out is not None:
        out.write_text(report, encoding="utf-8")
        console.print(f"Wrote AgentOps report to {out}.")
    else:
        console.print(report)


# --- AgentOps GitHub artifacts (Phase 18) ---------------------------------
@agentops_app.command("pr-comment")
def agentops_pr_comment(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a public-safe GitHub PR comment for the latest decision."""
    from codetrials.agentops.github_artifacts import render_comment
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()

    def _d(name: str) -> "dict[str, object]":
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    comment = render_comment(
        monitor=_d("monitor-result.json"), intervention=_d("intervention.json"),
        routing=_d("routing-decision.json"), shadow=_d("shadow-decision.json"))
    if out is not None:
        out.write_text(comment, encoding="utf-8")
        console.print(f"Wrote PR comment to {out}.")
    else:
        console.print(comment)


@agentops_app.command("pr-check")
def agentops_pr_check(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a public-safe GitHub check-run payload for the latest decision."""
    from codetrials.agentops.github_artifacts import render_check
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()

    def _d(name: str) -> "dict[str, object]":
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    check = render_check(monitor=_d("monitor-result.json"), intervention=_d("intervention.json"))
    payload = json.dumps(check, indent=2) + "\n"
    if out is not None:
        out.write_text(payload, encoding="utf-8")
        console.print(f"Wrote check run to {out}.")
    else:
        console.print_json(json.dumps(check))


@agentops_app.command("issue-comment")
def agentops_issue_comment(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a public-safe GitHub issue comment for the latest routing decision."""
    from codetrials.agentops.github_artifacts import render_issue_comment
    from codetrials.agentops.store import load_latest

    repo_root = _repo_root()
    raw = load_latest(repo_root, "routing-decision.json")
    routing = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    category = str(routing.get("task_category", "unknown"))
    comment = render_issue_comment(routing=routing, task_category=category)
    if out is not None:
        out.write_text(comment, encoding="utf-8")
        console.print(f"Wrote issue comment to {out}.")
    else:
        console.print(comment)


# --- AgentOps Intelligence integration (Phase 19) -------------------------
@intelligence_app.command("agentops-preview")
def intelligence_agentops_preview() -> None:
    """Preview the aggregate-only AgentOps contribution to the Intelligence Network."""
    from codetrials.agentops.intelligence_link import (
        agentops_contribution_buckets,
        contribution_is_aggregate_only,
    )

    repo_root = _repo_root()
    buckets = agentops_contribution_buckets(repo_root)
    if not contribution_is_aggregate_only(buckets):
        error_console.print("[red]Contribution failed the aggregate-only check.[/red]")
        raise typer.Exit(code=1)
    console.print_json(json.dumps(buckets))
    console.print("[dim]Aggregate-only buckets; no raw task text, traces, diffs, or paths.[/dim]")


@intelligence_app.command("agentops-advisories")
def intelligence_agentops_advisories(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Build AgentOps advisories from aggregate buckets."""
    from codetrials.agentops.intelligence_link import (
        agentops_contribution_buckets,
        build_agentops_advisories,
    )

    repo_root = _repo_root()
    advisories = build_agentops_advisories(agentops_contribution_buckets(repo_root))
    if out is not None:
        out.write_text(json.dumps(advisories, indent=2) + "\n", encoding="utf-8")
    console.print(f"Built {len(advisories)} AgentOps advisories.")
    for advisory in advisories:
        console.print(f"- [{advisory['severity']}] {advisory['advisory_id']}: "
                      f"{advisory['summary']}")


@intelligence_app.command("agentops-pack")
def intelligence_agentops_pack(
    name: str = "agentops-routing",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an AgentOps policy pack from aggregate buckets."""
    from codetrials.agentops.intelligence_link import agentops_policy_pack

    pack = agentops_policy_pack(name)
    if out is not None:
        out.write_text(json.dumps(pack, indent=2) + "\n", encoding="utf-8")
    console.print_json(json.dumps(pack))


# --- AgentOps metrics (Phase 20) ------------------------------------------
@agentops_app.command("metrics")
def agentops_metrics(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Show AgentOps metrics computed from local records."""
    from codetrials.agentops.metrics import compute_metrics

    repo_root = _repo_root()
    metrics = compute_metrics(repo_root)
    if out is not None:
        out.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    table = Table(title="AgentOps metrics (demo/fixture data)")
    for column in ("Metric", "Value"):
        table.add_column(column)
    for key, value in metrics.items():
        if key in {"by_category", "labels"}:
            continue
        table.add_row(key, str(value))
    console.print(table)
    console.print("[dim]No production, customer, or revenue metrics; estimates are labeled.[/dim]")


@agentops_app.command("metrics-report")
def agentops_metrics_report(
    out: Annotated[Path, typer.Option("--out")] = Path("agentops-metrics.html"),
) -> None:
    """Render the AgentOps metrics HTML report."""
    from codetrials.agentops.metrics import compute_metrics, metrics_report_html

    repo_root = _repo_root()
    out.write_text(metrics_report_html(compute_metrics(repo_root)), encoding="utf-8")
    console.print(f"Wrote AgentOps metrics report to {out}.")


# --- AgentOps public benchmark + pilot (Phase 22) -------------------------
@ao_public_benchmark_app.command("init")
def agentops_public_benchmark_init(
    out: Annotated[Path, typer.Option("--out")] = Path("benchmarks/agentops-2026"),
) -> None:
    """Scaffold the AgentOps public benchmark package (safe synthetic data only)."""
    from codetrials.agentops.public_benchmark import init_public_benchmark

    result = init_public_benchmark(out)
    console.print(f"Scaffolded public benchmark at {result.directory} ({len(result.files)} files).")


@ao_public_benchmark_app.command("run")
def agentops_public_benchmark_run(
    suite: Annotated[Path, typer.Option("--suite")] = Path("benchmarks/agentops-2026/suite.yaml"),
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the public benchmark and produce a leaderboard."""
    from codetrials.agentops.public_benchmark import run_public_benchmark

    result = run_public_benchmark(suite)
    if out is not None:
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    board = cast("list[dict[str, object]]", result["leaderboard"])
    console.print(f"Ran {result['benchmark_id']} with {len(board)} agents.")
    for row in board:
        console.print(f"- {row['agent']}: avg trust {row['avg_trust_score']}")


@ao_public_benchmark_app.command("report")
def agentops_public_benchmark_report(
    suite: Annotated[Path, typer.Option("--suite")] = Path("benchmarks/agentops-2026/suite.yaml"),
    out: Annotated[Path, typer.Option("--out")] = Path("public-agentops-benchmark.html"),
) -> None:
    """Render the public benchmark HTML report."""
    from codetrials.agentops.public_benchmark import (
        public_benchmark_report_html,
        run_public_benchmark,
    )

    result = run_public_benchmark(suite)
    out.write_text(public_benchmark_report_html(result), encoding="utf-8")
    console.print(f"Wrote public benchmark report to {out}.")


@agentops_app.command("pilot-package")
def agentops_pilot_package(
    out: Annotated[Path, typer.Option("--out")] = Path("agentops-pilot-package"),
) -> None:
    """Generate the AgentOps design-partner pilot package."""
    from codetrials.agentops.pilot import build_pilot_package

    result = build_pilot_package(out)
    console.print(f"Generated pilot package at {result.directory} ({len(result.files)} files).")


@agentops_app.command("pilot-report")
def agentops_pilot_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path, typer.Option("--out")] = Path("pilot-report.html"),
) -> None:
    """Render a pilot-package report."""
    from codetrials.agentops.pilot import pilot_report_html

    directory = Path("agentops-pilot-package")
    out.write_text(pilot_report_html(directory), encoding="utf-8")
    console.print(f"Wrote pilot report to {out}.")


# --- AgentOps benchmark suite + demo fixtures (Phase 23) -------------------
@agentops_benchmark_app.command("list")
def agentops_benchmark_suite_list() -> None:
    """List AgentOps benchmark-suite scenarios."""
    from codetrials.agentops.benchmark_suite import SCENARIOS

    for scenario in SCENARIOS:
        console.print(f"- {scenario}")


@agentops_benchmark_app.command("run")
def agentops_benchmark_suite_run(
    scenario: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run AgentOps benchmark-suite scenarios and report matches."""
    from codetrials.agentops.benchmark_suite import run_agentops_benchmark

    cases = run_agentops_benchmark(scenario)
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "benchmark-suite.json").write_text(
            json.dumps([c.to_dict() for c in cases], indent=2) + "\n", encoding="utf-8")
    passed = sum(1 for c in cases if c.matched)
    table = Table(title="AgentOps benchmark suite")
    for column in ("Scenario", "Kind", "Expected", "Actual", "Result"):
        table.add_column(column)
    for c in cases:
        table.add_row(c.scenario, c.kind, c.expected, c.actual, "PASS" if c.matched else "FAIL")
    console.print(table)
    console.print(f"[bold]{passed}/{len(cases)} scenarios matched.[/bold]")
    if passed != len(cases):
        raise typer.Exit(code=1)


@agentops_benchmark_app.command("report")
def agentops_benchmark_suite_report(
    out: Annotated[Path, typer.Option("--out")] = Path("agentops-benchmark.html"),
) -> None:
    """Render the AgentOps benchmark-suite HTML report."""
    from codetrials.agentops.benchmark_suite import benchmark_report_html, run_agentops_benchmark

    out.write_text(benchmark_report_html(run_agentops_benchmark("all")), encoding="utf-8")
    console.print(f"Wrote benchmark report to {out}.")


ao_demo_fixture_app = typer.Typer(help="AgentOps demo fixtures.")
agentops_app.add_typer(ao_demo_fixture_app, name="demo-fixture")


@ao_demo_fixture_app.command("create")
def agentops_demo_fixture_create(
    scenario: Annotated[str, typer.Option("--scenario")],
    out: Annotated[Path, typer.Option("--out")] = Path(".codetrials/agentops/demo-fixtures"),
) -> None:
    """Create a deterministic AgentOps demo fixture."""
    from codetrials.agentops.demo_fixture import DemoFixtureError, create_demo_fixture

    try:
        path = create_demo_fixture(scenario, out)
    except DemoFixtureError as error:
        error_console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    console.print(f"Wrote demo fixture to {path}.")


@ao_demo_fixture_app.command("list")
def agentops_demo_fixture_list() -> None:
    """List available demo-fixture scenarios."""
    from codetrials.agentops.demo_fixture import list_demo_fixtures

    for scenario in list_demo_fixtures():
        console.print(f"- {scenario}")


# --- AgentOps demo pack (Phase 24) ----------------------------------------
@agentops_app.command("demo-pack")
def agentops_demo_pack(
    scenario: Annotated[str, typer.Option("--scenario")] = "trust-router-early-warning",
    out: Annotated[Path, typer.Option("--out")] = Path("agentops-demo"),
) -> None:
    """Generate a full AgentOps demo pack from local fixtures."""
    from codetrials.agentops.demo_pack import DemoPackError, generate_demo_pack

    try:
        repo_root = _repo_root()
    except GitError:
        repo_root = None
    try:
        directory = generate_demo_pack(scenario, out, repo_root=repo_root)
    except DemoPackError as error:
        error_console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    console.print(f"Generated AgentOps demo pack at {directory}.")
    console.print("[dim]Verify with: codetrials agentops proof verify "
                  f"{directory}/14-agentops-proof.json[/dim]")


@v1_8_app.command("readiness")
def v1_8_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.8 readiness checklist (AgentOps Control Plane)."""
    from codetrials.release.v1_8 import (
        v1_8_readiness,
        v1_8_readiness_markdown,
        v1_8_readiness_summary,
        write_readiness_reports,
    )

    try:
        repo_root = _repo_root()
        checks = v1_8_readiness(repo_root)
    except GitError as error:
        error_console.print(f"[bold red]Cannot run readiness[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    summary = v1_8_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_8_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.8 readiness to {out}.")
    table = Table(title="CodeTrials v1.8 readiness")
    for column in ("Check", "Status", "Required", "Detail"):
        table.add_column(column)
    for check in checks:
        required = "no" if "(optional)" in check.name else "yes"
        table.add_row(check.name, check.status, required, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)


# ==========================================================================
# v1.9 AgentOps Rollout Intelligence + FinOps
# ==========================================================================


def _rollout_repo() -> Path:
    try:
        return _repo_root()
    except GitError as error:
        error_console.print(f"[bold red]Cannot run rollout command[/bold red]\n{error}")
        raise typer.Exit(code=2) from error


def _rollout_evidence() -> "tuple[Path, object]":
    from codetrials.rollout.evidence import load_collected_evidence

    repo_root = _rollout_repo()
    evidence = load_collected_evidence(repo_root)
    if evidence is None:
        error_console.print(
            "[bold red]No collected evidence[/bold red]\nRun `codetrials rollout collect` first.")
        raise typer.Exit(code=2)
    return repo_root, evidence


def _rollout_save(repo_root: Path, name: str, payload: object) -> None:
    from codetrials.rollout.store import init_layout, save_latest

    init_layout(repo_root)
    save_latest(repo_root, name, payload)


def _rollout_out(out: Path | None, text: str, label: str) -> None:
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote {label} to {out}.")


def _rollout_load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


@rollout_app.command("init")
def rollout_init(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Create the local rollout intelligence storage layout."""
    from codetrials.rollout.store import RECORD_KINDS, init_layout

    repo_root = _rollout_repo()
    base = init_layout(repo_root)
    console.print(f"Initialized rollout intelligence at {base}.")
    console.print(f"[dim]Record kinds: {', '.join(RECORD_KINDS)}[/dim]")
    if out is not None:
        console.print(f"[dim]Latest artifacts will be written under {out}.[/dim]")


@rollout_app.command("status")
def rollout_status() -> None:
    """Summarize the local rollout intelligence state."""
    from codetrials.rollout.store import is_initialized, status_summary

    repo_root = _rollout_repo()
    if not is_initialized(repo_root):
        console.print("Rollout intelligence not initialized. Run `rollout init`.")
        return
    table = Table(title="Rollout intelligence status")
    for column in ("Item", "Value"):
        table.add_column(column)
    for key, value in status_summary(repo_root).items():
        table.add_row(key, str(value))
    console.print(table)


@rollout_app.command("clean")
def rollout_clean(
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Remove the local rollout store (dry-run by default)."""
    from codetrials.rollout.store import clean

    repo_root = _rollout_repo()
    targets = clean(repo_root, confirm=not dry_run)
    if not targets:
        console.print("Nothing to clean.")
        return
    if dry_run:
        console.print(f"[yellow]Dry-run[/yellow]: would remove {len(targets)} entries.")
        console.print("Re-run with --confirm to delete.")
    else:
        console.print(f"Removed rollout store ({len(targets)} entries).")


@rollout_app.command("reasons")
def rollout_reasons() -> None:
    """List the rollout decision states and reason-code registry."""
    from codetrials.rollout.reasons import ROLLOUT_DECISIONS, ROLLOUT_REASON_CODES

    table = Table(title="Rollout reason codes")
    for column in ("Code", "Severity", "Default decision"):
        table.add_column(column)
    for rc in ROLLOUT_REASON_CODES:
        table.add_row(rc.code, rc.severity, rc.default_decision)
    console.print(table)
    console.print(f"[dim]Decision states: {', '.join(ROLLOUT_DECISIONS)}[/dim]")


@rollout_app.command("collect")
def rollout_collect(
    from_agentops: Annotated[Path | None, typer.Option("--from-agentops")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Collect privacy-safe evidence from AgentOps and prior rollout history."""
    from codetrials.rollout.evidence import collect_evidence
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    agentops_dir = from_agentops.resolve() if from_agentops is not None else None
    pr = load_latest(repo_root, "pr-history.json")
    rel = load_latest(repo_root, "release-history.json")
    inc = load_latest(repo_root, "incident-history.json")
    evidence = collect_evidence(
        repo_root, agentops_dir=agentops_dir, pr_history=pr, release_history=rel,
        incident_history=inc)
    _rollout_save(repo_root, "collected-evidence.json", evidence.to_dict())
    console.print(f"Collected {len(evidence.rows)} evidence rows "
                  f"(confidence {evidence.confidence}, missing "
                  f"{', '.join(evidence.missing_sources) or 'none'}).")
    _rollout_out(out, json.dumps(evidence.to_dict(), indent=2) + "\n", "collected evidence")


def _rollout_collect_history(kind: str, from_fixture: Path, out: Path | None) -> None:
    repo_root = _rollout_repo()
    raw = _rollout_load_json(from_fixture)
    _rollout_save(repo_root, f"{kind}.json", raw)
    entries: object = (
        cast("dict[str, object]", raw).get("entries") if isinstance(raw, dict) else None)
    n = len(cast("list[object]", entries)) if isinstance(entries, list) else 0
    console.print(f"Collected {n} {kind.replace('-', ' ')} entries.")
    _rollout_out(out, json.dumps(raw, indent=2) + "\n", kind)


@rollout_app.command("collect-pr-history")
def rollout_collect_pr_history(
    from_fixture: Annotated[Path, typer.Option("--from-fixture")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Collect a public-safe PR history fixture for org-level analysis."""
    _rollout_collect_history("pr-history", from_fixture, out)


@rollout_app.command("collect-release-history")
def rollout_collect_release_history(
    from_fixture: Annotated[Path, typer.Option("--from-fixture")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Collect a public-safe release history fixture for org-level analysis."""
    _rollout_collect_history("release-history", from_fixture, out)


@rollout_app.command("collect-incident-history")
def rollout_collect_incident_history(
    from_fixture: Annotated[Path, typer.Option("--from-fixture")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Collect a public-safe incident attribution fixture for org-level analysis."""
    _rollout_collect_history("incident-history", from_fixture, out)


@ro_evidence_app.command("list")
def rollout_evidence_list() -> None:
    """List collected evidence rows (buckets and categories only)."""
    from codetrials.rollout.evidence import CollectedEvidence

    _, evidence = _rollout_evidence()
    ev = cast("CollectedEvidence", evidence)
    table = Table(title="Collected evidence")
    for column in ("Agent", "Task", "Team", "Runs", "Trust", "Sensitivity"):
        table.add_column(column)
    for row in ev.rows:
        table.add_row(row.agent_category, row.task_category, row.team_bucket,
                      str(row.run_count), row.trust_level,
                      "sensitive" if row.sensitive else "standard")
    console.print(table)


@ro_evidence_app.command("show")
def rollout_evidence_show(
    evidence_id: Annotated[str, typer.Argument()] = "latest",
) -> None:
    """Show the collected evidence bundle summary."""
    from codetrials.rollout.evidence import CollectedEvidence

    _, evidence = _rollout_evidence()
    ev = cast("CollectedEvidence", evidence)
    console.print_json(json.dumps({
        "evidence_id": ev.evidence_id, "confidence": ev.confidence,
        "time_window": ev.time_window, "rows": len(ev.rows),
        "missing_sources": list(ev.missing_sources), "sources": ev.sources,
    }))


@ro_scope_app.command("infer")
def rollout_scope_infer(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Infer a privacy-safe org/team/repo scope from collected evidence."""
    from codetrials.rollout.evidence import CollectedEvidence
    from codetrials.rollout.scope import infer_scope, scope_ref_hash

    repo_root, evidence = _rollout_evidence()
    scope = infer_scope(cast("CollectedEvidence", evidence),
                        org_ref_hash=scope_ref_hash(repo_root))
    _rollout_save(repo_root, "scope.json", scope.to_dict())
    console.print(f"Inferred scope {scope.scope_id}: teams {list(scope.team_buckets)}, "
                  f"repos {list(scope.repo_buckets)}.")
    _rollout_out(out, json.dumps(scope.to_dict(), indent=2) + "\n", "scope")


@ro_scope_app.command("show")
def rollout_scope_show() -> None:
    """Show the current rollout scope."""
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "scope.json")
    if raw is None:
        console.print("No scope. Run `rollout scope infer`.")
        return
    console.print_json(json.dumps(raw))


@ro_scope_app.command("validate")
def rollout_scope_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate a rollout scope file."""
    from codetrials.rollout.scope import scope_from_dict, validate_scope

    raw = _rollout_load_json(path)
    errors = validate_scope(scope_from_dict(cast("dict[str, object]", raw)))
    if errors:
        error_console.print("[bold red]Invalid scope[/bold red]")
        for err in errors:
            error_console.print(f"- {err}")
        raise typer.Exit(code=1)
    console.print("Scope is valid.")


def _rollout_analysis_command(
    name: str, out: Path | None, build: "Any", save_name: str,
) -> Any:
    repo_root, evidence = _rollout_evidence()
    result = build(evidence)
    payload = cast("dict[str, object]", result.to_dict())
    _rollout_save(repo_root, save_name, payload)
    _rollout_out(out, json.dumps(payload, indent=2) + "\n", name)
    return result


@ro_census_app.command("build")
def rollout_census_build(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Build the privacy-safe agent activity census."""
    from codetrials.rollout.census import build_census, explain_census

    result = _rollout_analysis_command("census", out, build_census, "agent-census.json")
    console.print(explain_census(result))


@ro_census_app.command("explain")
def rollout_census_explain() -> None:
    """Explain the latest agent census."""
    from codetrials.rollout.census import census_from_dict, explain_census
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "agent-census.json")
    if raw is None:
        console.print("No census. Run `rollout census build`.")
        return
    console.print(explain_census(census_from_dict(cast("dict[str, object]", raw))))


@ro_census_app.command("report")
def rollout_census_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the agent census HTML report."""
    from codetrials.rollout.census import census_from_dict, census_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "agent-census.json")
    if raw is None:
        console.print("No census. Run `rollout census build`.")
        return
    html = census_report_html(census_from_dict(cast("dict[str, object]", raw)))
    _rollout_out(out, html, "census report")
    if out is None:
        console.print("[dim]Pass --out to write the HTML report.[/dim]")


@rollout_app.command("adoption")
def rollout_adoption(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze AI-agent adoption (aggregate buckets)."""
    from codetrials.rollout.adoption import analyze_adoption, explain_adoption

    result = _rollout_analysis_command("adoption", out, analyze_adoption, "adoption.json")
    console.print(explain_adoption(result))


@rollout_app.command("adoption-explain")
def rollout_adoption_explain() -> None:
    """Explain the latest adoption analysis."""
    from codetrials.rollout.adoption import adoption_from_dict, explain_adoption
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "adoption.json")
    if raw is None:
        console.print("No adoption analysis. Run `rollout adoption`.")
        return
    console.print(explain_adoption(adoption_from_dict(cast("dict[str, object]", raw))))


@rollout_app.command("adoption-report")
def rollout_adoption_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the adoption HTML report."""
    from codetrials.rollout.adoption import adoption_from_dict, adoption_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "adoption.json")
    if raw is None:
        console.print("No adoption analysis. Run `rollout adoption`.")
        return
    _rollout_out(out, adoption_report_html(adoption_from_dict(cast("dict[str, object]", raw))),
                 "adoption report")


@rollout_app.command("retention")
def rollout_retention(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze AI-agent retention (aggregate cohorts)."""
    from codetrials.rollout.retention import analyze_retention, explain_retention

    result = _rollout_analysis_command("retention", out, analyze_retention, "retention.json")
    console.print(explain_retention(result))


@rollout_app.command("retention-report")
def rollout_retention_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the retention HTML report."""
    from codetrials.rollout.retention import retention_from_dict, retention_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "retention.json")
    if raw is None:
        console.print("No retention analysis. Run `rollout retention`.")
        return
    _rollout_out(out, retention_report_html(retention_from_dict(cast("dict[str, object]", raw))),
                 "retention report")


@rollout_app.command("cost")
def rollout_cost(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze AI-agent cost (bucketed estimates)."""
    from codetrials.rollout.cost import analyze_cost, explain_cost

    result = _rollout_analysis_command("cost", out, analyze_cost, "cost-analysis.json")
    console.print(explain_cost(result))


@rollout_app.command("cost-report")
def rollout_cost_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the cost HTML report."""
    from codetrials.rollout.cost import cost_from_dict, cost_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "cost-analysis.json")
    if raw is None:
        console.print("No cost analysis. Run `rollout cost`.")
        return
    _rollout_out(out, cost_report_html(cost_from_dict(cast("dict[str, object]", raw))),
                 "cost report")


@ro_budget_app.command("set")
def rollout_budget_set(
    monthly_limit: Annotated[int, typer.Option("--monthly-limit")] = 1000,
    currency: Annotated[str, typer.Option("--currency")] = "USD",
) -> None:
    """Set a monthly budget limit (stored as a bucket; the raw amount is not published)."""
    from codetrials.rollout.store import save_record

    repo_root = _rollout_repo()
    bucket = "low" if monthly_limit < 500 else "medium" if monthly_limit < 2000 else "high"
    save_record(repo_root, "recommendations", "budget-config",
                {"monthly_limit_bucket": bucket, "currency": currency})
    console.print(f"Budget limit set (bucket: {bucket}).")


@ro_budget_app.command("check")
def rollout_budget_check(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Check observed cost against the configured budget limit bucket."""
    from codetrials.rollout.cost import check_budget, cost_from_dict
    from codetrials.rollout.store import load_latest, load_record

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "cost-analysis.json")
    if raw is None:
        console.print("No cost analysis. Run `rollout cost` first.")
        raise typer.Exit(code=2)
    config = load_record(repo_root, "recommendations", "budget-config")
    limit = str(cast("dict[str, object]", config).get("monthly_limit_bucket", "medium")) \
        if isinstance(config, dict) else "medium"
    result = check_budget(cost_from_dict(cast("dict[str, object]", raw)),
                          monthly_limit_bucket=limit)
    console.print(f"Budget check: exceeded={result.exceeded}, decision={result.decision}, "
                  f"reason_codes={list(result.reason_codes)}")
    _rollout_out(out, json.dumps(result.to_dict(), indent=2) + "\n", "budget check")


@rollout_app.command("value")
def rollout_value(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze value proxies (labeled proxies, never exact ROI)."""
    from codetrials.rollout.value import analyze_value, explain_value

    result = _rollout_analysis_command("value", out, analyze_value, "value-proxies.json")
    console.print(explain_value(result))


@rollout_app.command("value-report")
def rollout_value_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the value proxies HTML report."""
    from codetrials.rollout.store import load_latest
    from codetrials.rollout.value import value_from_dict, value_report_html

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "value-proxies.json")
    if raw is None:
        console.print("No value analysis. Run `rollout value`.")
        return
    _rollout_out(out, value_report_html(value_from_dict(cast("dict[str, object]", raw))),
                 "value report")


@rollout_app.command("review-burden")
def rollout_review_burden(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze downstream review burden caused by AI-agent work."""
    from codetrials.rollout.review_burden import analyze_review_burden, explain_review_burden

    result = _rollout_analysis_command(
        "review burden", out, analyze_review_burden, "review-burden.json")
    console.print(explain_review_burden(result))


@rollout_app.command("review-burden-report")
def rollout_review_burden_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the review burden HTML report."""
    from codetrials.rollout.review_burden import (
        review_burden_from_dict,
        review_burden_report_html,
    )
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "review-burden.json")
    if raw is None:
        console.print("No review burden analysis. Run `rollout review-burden`.")
        return
    _rollout_out(out, review_burden_report_html(
        review_burden_from_dict(cast("dict[str, object]", raw))), "review burden report")


@rollout_app.command("risk")
def rollout_risk(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze rollout risk across agents, categories, and policies."""
    from codetrials.rollout.risk import analyze_risk, explain_risk

    result = _rollout_analysis_command("risk", out, analyze_risk, "risk-analysis.json")
    console.print(explain_risk(result))


@rollout_app.command("risk-report")
def rollout_risk_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the rollout risk HTML report."""
    from codetrials.rollout.risk import risk_from_dict, risk_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "risk-analysis.json")
    if raw is None:
        console.print("No risk analysis. Run `rollout risk`.")
        return
    _rollout_out(out, risk_report_html(risk_from_dict(cast("dict[str, object]", raw))),
                 "risk report")


@rollout_app.command("policy-compliance")
def rollout_policy_compliance(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Analyze whether AI-agent usage follows required governance policies."""
    from codetrials.rollout.policy_compliance import (
        analyze_policy_compliance,
        explain_policy_compliance,
    )

    result = _rollout_analysis_command(
        "policy compliance", out, analyze_policy_compliance, "policy-compliance.json")
    console.print(explain_policy_compliance(result))


@rollout_app.command("policy-compliance-report")
def rollout_policy_compliance_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the policy compliance HTML report."""
    from codetrials.rollout.policy_compliance import (
        policy_compliance_from_dict,
        policy_compliance_report_html,
    )
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "policy-compliance.json")
    if raw is None:
        console.print("No policy compliance analysis. Run `rollout policy-compliance`.")
        return
    _rollout_out(out, policy_compliance_report_html(
        policy_compliance_from_dict(cast("dict[str, object]", raw))), "policy compliance report")


@rollout_app.command("governance-gaps")
def rollout_governance_gaps(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Detect gaps in rollout controls."""
    from codetrials.rollout.evidence import CollectedEvidence
    from codetrials.rollout.governance import detect_governance_gaps, explain_governance_gaps

    repo_root, evidence = _rollout_evidence()
    gaps = detect_governance_gaps(cast("CollectedEvidence", evidence), repo_root)
    _rollout_save(repo_root, "governance-gaps.json", gaps.to_dict())
    console.print(explain_governance_gaps(gaps))
    _rollout_out(out, json.dumps(gaps.to_dict(), indent=2) + "\n", "governance gaps")


@rollout_app.command("governance-gaps-report")
def rollout_governance_gaps_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the governance gaps HTML report."""
    from codetrials.rollout.governance import (
        governance_gaps_from_dict,
        governance_gaps_report_html,
    )
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "governance-gaps.json")
    if raw is None:
        console.print("No governance gaps. Run `rollout governance-gaps`.")
        return
    _rollout_out(out, governance_gaps_report_html(
        governance_gaps_from_dict(cast("dict[str, object]", raw))), "governance gaps report")


@ro_portfolio_app.command("recommend")
def rollout_portfolio_recommend(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Recommend which agents to expand, restrict, keep limited, or pause."""
    from codetrials.rollout.portfolio import explain_portfolio, recommend_portfolio

    result = _rollout_analysis_command(
        "portfolio", out, recommend_portfolio, "portfolio-recommendation.json")
    console.print(explain_portfolio(result))


@ro_portfolio_app.command("explain")
def rollout_portfolio_explain() -> None:
    """Explain the latest portfolio recommendation."""
    from codetrials.rollout.portfolio import explain_portfolio, portfolio_from_dict
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "portfolio-recommendation.json")
    if raw is None:
        console.print("No portfolio. Run `rollout portfolio recommend`.")
        return
    console.print(explain_portfolio(portfolio_from_dict(cast("dict[str, object]", raw))))


@ro_portfolio_app.command("report")
def rollout_portfolio_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the portfolio HTML report."""
    from codetrials.rollout.portfolio import portfolio_from_dict, portfolio_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "portfolio-recommendation.json")
    if raw is None:
        console.print("No portfolio. Run `rollout portfolio recommend`.")
        return
    _rollout_out(out, portfolio_report_html(portfolio_from_dict(cast("dict[str, object]", raw))),
                 "portfolio report")


@rollout_app.command("simulate")
def rollout_simulate(
    expand_agent: Annotated[str | None, typer.Option("--expand-agent")] = None,
    restrict_agent: Annotated[str | None, typer.Option("--restrict-agent")] = None,
    apply_policy: Annotated[Path | None, typer.Option("--apply-policy")] = None,
    team: Annotated[str, typer.Option("--team")] = "",
    task_category: Annotated[str, typer.Option("--task-category")] = "",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Simulate expanding, restricting, or re-policying agent usage."""
    from codetrials.rollout.evidence import CollectedEvidence
    from codetrials.rollout.simulator import explain_simulation, simulate_rollout

    repo_root, evidence = _rollout_evidence()
    if restrict_agent is not None:
        action, agent = "restrict_agent", restrict_agent
    elif apply_policy is not None:
        action, agent = "apply_policy", ""
    else:
        action, agent = "expand_agent", expand_agent or ""
    sim = simulate_rollout(cast("CollectedEvidence", evidence), action=action, agent=agent,
                           team=team, task_category=task_category)
    _rollout_save(repo_root, "rollout-simulation.json", sim.to_dict())
    console.print(explain_simulation(sim))
    _rollout_out(out, json.dumps(sim.to_dict(), indent=2) + "\n", "simulation")


@rollout_app.command("simulate-report")
def rollout_simulate_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the rollout simulation HTML report."""
    from codetrials.rollout.simulator import simulation_from_dict, simulation_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "rollout-simulation.json")
    if raw is None:
        console.print("No simulation. Run `rollout simulate`.")
        return
    _rollout_out(out, simulation_report_html(simulation_from_dict(cast("dict[str, object]", raw))),
                 "simulation report")


@rollout_app.command("recommend")
def rollout_recommend(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate an actionable rollout recommendation plan."""
    from codetrials.rollout.recommend import explain_recommendations, recommend_rollout

    result = _rollout_analysis_command(
        "recommendations", out, recommend_rollout, "rollout-recommendations.json")
    console.print(explain_recommendations(result))


@rollout_app.command("recommend-report")
def rollout_recommend_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the rollout recommendations HTML report."""
    from codetrials.rollout.recommend import (
        recommendations_from_dict,
        recommendations_report_html,
    )
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "rollout-recommendations.json")
    if raw is None:
        console.print("No recommendations. Run `rollout recommend`.")
        return
    _rollout_out(out, recommendations_report_html(
        recommendations_from_dict(cast("dict[str, object]", raw))), "recommendations report")


@ro_finops_policy_app.command("init")
def rollout_finops_policy_init(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Write a default Agent FinOps policy."""
    from codetrials.rollout.finops import default_finops_policy, finops_policy_to_yaml

    text = finops_policy_to_yaml(default_finops_policy())
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote FinOps policy to {out}.")
    else:
        console.print(text)


@ro_finops_policy_app.command("validate")
def rollout_finops_policy_validate(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Validate an Agent FinOps policy file."""
    from codetrials.rollout.finops import load_finops_policy, validate_finops_policy

    errors = validate_finops_policy(load_finops_policy(path.read_text(encoding="utf-8")))
    if errors:
        error_console.print("[bold red]Invalid FinOps policy[/bold red]")
        for err in errors:
            error_console.print(f"- {err}")
        raise typer.Exit(code=1)
    console.print("FinOps policy is valid.")


@ro_finops_app.command("evaluate")
def rollout_finops_evaluate(
    policy: Annotated[Path, typer.Option("--policy")],
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Evaluate observed cost against an Agent FinOps policy."""
    from codetrials.rollout.cost import cost_from_dict
    from codetrials.rollout.finops import evaluate_finops, load_finops_policy
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "cost-analysis.json")
    if raw is None:
        console.print("No cost analysis. Run `rollout cost` first.")
        raise typer.Exit(code=2)
    evaluation = evaluate_finops(
        load_finops_policy(policy.read_text(encoding="utf-8")),
        cost_from_dict(cast("dict[str, object]", raw)))
    _rollout_save(repo_root, "finops-evaluation.json", evaluation)
    console.print(f"FinOps evaluation: exceeded={evaluation.get('exceeded')}, "
                  f"reason_codes={evaluation.get('reason_codes')}")
    _rollout_out(out, json.dumps(evaluation, indent=2) + "\n", "finops evaluation")


@ro_finops_app.command("report")
def rollout_finops_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the Agent FinOps HTML report."""
    from codetrials.rollout.finops import finops_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "finops-evaluation.json")
    if raw is None:
        console.print("No FinOps evaluation. Run `rollout finops evaluate`.")
        return
    _rollout_out(out, finops_report_html(cast("dict[str, object]", raw)), "finops report")


@rollout_app.command("delegation-matrix")
def rollout_delegation_matrix(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Produce the safe delegation matrix."""
    from codetrials.rollout.delegation import build_delegation_matrix, explain_delegation

    result = _rollout_analysis_command(
        "delegation matrix", out, build_delegation_matrix, "delegation-matrix.json")
    console.print(explain_delegation(result))


@rollout_app.command("delegation-matrix-report")
def rollout_delegation_matrix_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the delegation matrix HTML report."""
    from codetrials.rollout.delegation import delegation_from_dict, delegation_report_html
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "delegation-matrix.json")
    if raw is None:
        console.print("No delegation matrix. Run `rollout delegation-matrix`.")
        return
    _rollout_out(out, delegation_report_html(delegation_from_dict(cast("dict[str, object]", raw))),
                 "delegation matrix report")


@rollout_app.command("policy-update")
def rollout_policy_update(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate a concrete rollout policy-update plan."""
    from codetrials.rollout.evidence import CollectedEvidence
    from codetrials.rollout.policy_update import build_policy_update_plan

    repo_root, evidence = _rollout_evidence()
    plan = build_policy_update_plan(cast("CollectedEvidence", evidence))
    _rollout_save(repo_root, "policy-update-plan.json", plan.to_dict())
    console.print(f"Policy update plan {plan.plan_id}: {len(plan.updates)} updates.")
    _rollout_out(out, json.dumps(plan.to_dict(), indent=2) + "\n", "policy update plan")


@rollout_app.command("policy-update-explain")
def rollout_policy_update_explain() -> None:
    """Show the latest policy-update plan as a dry-run patch."""
    from codetrials.rollout.policy_update import policy_update_from_dict, render_dry_run
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "policy-update-plan.json")
    if raw is None:
        console.print("No policy-update plan. Run `rollout policy-update`.")
        return
    console.print(render_dry_run(policy_update_from_dict(cast("dict[str, object]", raw))))


@rollout_app.command("policy-update-apply")
def rollout_policy_update_apply(
    dry_run: Annotated[bool, typer.Option("--dry-run/--confirm")] = True,
) -> None:
    """Apply the latest policy-update plan (confirm-gated)."""
    from codetrials.rollout.policy_update import apply_policy_update_plan, policy_update_from_dict
    from codetrials.rollout.store import load_latest

    repo_root = _rollout_repo()
    raw = load_latest(repo_root, "policy-update-plan.json")
    if raw is None:
        console.print("No policy-update plan. Run `rollout policy-update`.")
        raise typer.Exit(code=2)
    plan = policy_update_from_dict(cast("dict[str, object]", raw))
    result = apply_policy_update_plan(repo_root, plan, confirm=not dry_run)
    if result.get("errors"):
        error_console.print(f"[bold red]Rejected[/bold red]: {result.get('errors')}")
        raise typer.Exit(code=1)
    if dry_run:
        console.print(f"[yellow]Dry-run[/yellow]: would apply {result.get('updates')} updates. "
                      "Re-run with --confirm.")
    else:
        console.print(f"Applied {result.get('updates')} policy updates ({result.get('plan_id')}).")


def _rollout_pipeline_artifacts() -> "tuple[Path, Any, Any]":
    from codetrials.rollout.evidence import CollectedEvidence
    from codetrials.rollout.pipeline import build_proof, run_pipeline

    repo_root, evidence = _rollout_evidence()
    artifacts = run_pipeline(cast("CollectedEvidence", evidence), repo_root=repo_root)
    proof = build_proof(artifacts)
    return repo_root, artifacts, proof


@ro_proof_app.command("latest")
def rollout_proof_latest(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Build and store the rollout proof from the latest artifacts."""
    from codetrials.rollout.proof import explain_rollout_proof

    repo_root, _, proof = _rollout_pipeline_artifacts()
    _rollout_save(repo_root, "rollout-proof.json", proof.to_dict())
    console.print(explain_rollout_proof(proof))
    _rollout_out(out, json.dumps(proof.to_dict(), indent=2) + "\n", "rollout proof")


@ro_proof_app.command("verify")
def rollout_proof_verify(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Verify a rollout proof file."""
    from codetrials.rollout.proof import rollout_proof_from_dict, verify_rollout_proof

    raw = _rollout_load_json(path)
    verified = verify_rollout_proof(rollout_proof_from_dict(cast("dict[str, object]", raw)))
    if verified:
        console.print("[green]Rollout proof verified.[/green]")
    else:
        error_console.print("[bold red]Rollout proof INVALID.[/bold red]")
        raise typer.Exit(code=1)


@ro_proof_app.command("explain")
def rollout_proof_explain(
    path: Annotated[Path, typer.Argument()],
) -> None:
    """Explain a rollout proof file."""
    from codetrials.rollout.proof import explain_rollout_proof, rollout_proof_from_dict

    raw = _rollout_load_json(path)
    console.print(explain_rollout_proof(rollout_proof_from_dict(cast("dict[str, object]", raw))))


@ro_proof_app.command("bundle")
def rollout_proof_bundle(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Bundle the rollout proof and a public-safe manifest into a zip."""
    from codetrials.rollout.proof import bundle_rollout_proof

    repo_root, artifacts, proof = _rollout_pipeline_artifacts()
    out_path = out or (repo_root / "rollout-proof-bundle.zip")
    bundle_rollout_proof(proof, artifacts.as_map(), out_path)
    console.print(f"Wrote rollout proof bundle to {out_path}.")


@rollout_app.command("report")
def rollout_report(
    out: Annotated[Path | None, typer.Option("--out")] = None,
    report_format: Annotated[str, typer.Option("--format")] = "html",
) -> None:
    """Generate the executive rollout report (HTML or Markdown)."""
    from codetrials.rollout.report import build_report_html, build_report_markdown

    _, artifacts, proof = _rollout_pipeline_artifacts()
    if report_format == "markdown":
        text = build_report_markdown(artifacts, proof)
    else:
        text = build_report_html(artifacts, proof)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote rollout report to {out}.")
    else:
        console.print("[dim]Pass --out to write the report.[/dim]")


@rollout_app.command("executive-summary")
def rollout_executive_summary(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Generate the executive rollout summary (Markdown)."""
    from codetrials.rollout.report import build_executive_summary_markdown

    _, artifacts, proof = _rollout_pipeline_artifacts()
    text = build_executive_summary_markdown(artifacts, proof)
    if out is not None:
        out.write_text(text, encoding="utf-8")
        console.print(f"Wrote executive summary to {out}.")
    else:
        console.print(text)


@rollout_app.command("pr-comment")
def rollout_pr_comment(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a public-safe GitHub PR comment."""
    from codetrials.rollout.github_artifacts import render_comment

    _, artifacts, proof = _rollout_pipeline_artifacts()
    text = render_comment(artifacts, proof)
    _rollout_out(out, text, "PR comment")
    if out is None:
        console.print(text)


@rollout_app.command("issue-comment")
def rollout_issue_comment(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a public-safe GitHub issue comment."""
    from codetrials.rollout.github_artifacts import render_issue_comment

    _, artifacts, proof = _rollout_pipeline_artifacts()
    text = render_issue_comment(artifacts, proof)
    _rollout_out(out, text, "issue comment")
    if out is None:
        console.print(text)


@rollout_app.command("check")
def rollout_check(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render a public-safe GitHub check payload."""
    from codetrials.rollout.github_artifacts import render_check

    _, artifacts, proof = _rollout_pipeline_artifacts()
    payload = render_check(artifacts, proof)
    console.print_json(json.dumps(payload))
    _rollout_out(out, json.dumps(payload, indent=2) + "\n", "check")


@ro_demo_fixture_app.command("create")
def rollout_demo_fixture_create(
    scenario: Annotated[str, typer.Option("--scenario")] = "healthy-agent-rollout",
) -> None:
    """Create a deterministic rollout demo fixture."""
    from codetrials.rollout.demo_fixture import create_demo_fixture

    repo_root = _rollout_repo()
    fixture = create_demo_fixture(repo_root, scenario)
    _rollout_save(repo_root, "collected-evidence.json", fixture.evidence.to_dict())
    console.print(f"Created demo fixture '{scenario}' ({len(fixture.evidence.rows)} rows).")


@ro_demo_fixture_app.command("list")
def rollout_demo_fixture_list() -> None:
    """List available rollout demo fixture scenarios."""
    from codetrials.rollout.demo_fixture import list_demo_fixtures

    for scenario in list_demo_fixtures():
        console.print(f"- {scenario}")


@rollout_app.command("demo-pack")
def rollout_demo_pack(
    scenario: Annotated[str, typer.Option("--scenario")] = "org-agent-rollout",
    out: Annotated[Path, typer.Option("--out")] = Path("rollout-demo"),
) -> None:
    """Generate a polished rollout demo pack from real local output."""
    from codetrials.rollout.demo_pack import DemoPackError, generate_demo_pack

    repo_root = _rollout_repo()
    try:
        out_dir = generate_demo_pack(scenario, out, repo_root=repo_root)
    except DemoPackError as error:
        error_console.print(f"[bold red]Cannot generate demo pack[/bold red]\n{error}")
        raise typer.Exit(code=2) from error
    console.print(f"Wrote rollout demo pack to {out_dir}.")


@rollout_app.command("pilot-package")
def rollout_pilot_package(
    out: Annotated[Path, typer.Option("--out")] = Path("rollout-pilot-package"),
) -> None:
    """Generate a design-partner-ready rollout pilot package."""
    from codetrials.rollout.pilot import build_pilot_package

    out_dir = build_pilot_package(out)
    console.print(f"Wrote rollout pilot package to {out_dir}.")


@rollout_app.command("pilot-report")
def rollout_pilot_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the rollout pilot package report."""
    from codetrials.rollout.pilot import pilot_report_html

    repo_root = _rollout_repo()
    _rollout_out(out, pilot_report_html(repo_root / "rollout-pilot-package"), "pilot report")
    if out is None:
        console.print("[dim]Pass --out to write the pilot report HTML.[/dim]")


@rollout_benchmark_app.command("list")
def rollout_benchmark_list() -> None:
    """List rollout benchmark scenarios."""
    from codetrials.rollout.benchmark_suite import BENCHMARK_SCENARIOS

    for scenario in BENCHMARK_SCENARIOS:
        console.print(f"- {scenario}")


@rollout_benchmark_app.command("run")
def rollout_benchmark_run(
    scenario: Annotated[str, typer.Argument()] = "all",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run rollout benchmark scenarios."""
    from codetrials.rollout.benchmark_suite import run_rollout_benchmark

    cases = run_rollout_benchmark(scenario)
    table = Table(title="Rollout benchmark")
    for column in ("Scenario", "Result", "Detail"):
        table.add_column(column)
    for case in cases:
        table.add_row(case.scenario, "match" if case.matched else "MISS", case.detail)
    console.print(table)
    passed = sum(1 for c in cases if c.matched)
    console.print(f"[bold]{passed}/{len(cases)} scenarios matched[/bold]")
    if out is not None:
        out.write_text(json.dumps([c.to_dict() for c in cases], indent=2) + "\n",
                       encoding="utf-8")
    if passed != len(cases):
        raise typer.Exit(code=1)


@rollout_benchmark_app.command("report")
def rollout_benchmark_report(
    target: Annotated[str, typer.Argument()] = "latest",
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Render the rollout benchmark HTML report."""
    from codetrials.rollout.benchmark_suite import benchmark_report_html, run_rollout_benchmark

    cases = run_rollout_benchmark("all")
    _rollout_out(out, benchmark_report_html(cases), "rollout benchmark report")
    if out is None:
        console.print("[dim]Pass --out to write the HTML report.[/dim]")


@v1_9_app.command("readiness")
def v1_9_readiness_command(
    out: Annotated[Path | None, typer.Option("--out")] = None,
) -> None:
    """Run the v1.9 readiness checklist (AgentOps Rollout Intelligence + FinOps)."""
    from codetrials.release.v1_9 import (
        v1_9_readiness,
        v1_9_readiness_markdown,
        v1_9_readiness_summary,
        write_readiness_reports,
    )

    repo_root = _rollout_repo()
    checks = v1_9_readiness(repo_root)
    summary = v1_9_readiness_summary(checks)
    reports_dir = write_readiness_reports(repo_root, checks)
    console.print(f"[dim]Wrote readiness reports to {reports_dir}.[/dim]")
    if out is not None:
        out.write_text(v1_9_readiness_markdown(checks), encoding="utf-8")
        console.print(f"Wrote v1.9 readiness to {out}.")
    table = Table(title="CodeTrials v1.9 readiness")
    for column in ("Check", "Status", "Required", "Detail"):
        table.add_column(column)
    for check in checks:
        required = "no" if "(optional)" in check.name else "yes"
        table.add_row(check.name, check.status, required, check.detail)
    console.print(table)
    console.print(
        f"[bold]ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}[/bold]"
    )
    if summary["fail"]:
        raise typer.Exit(code=1)
