# pyright: reportUnusedFunction=false
"""FastAPI application for browsing local CodeTrials history."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from codetrials.analysis import (
    ComparisonResult,
    ReliabilityResult,
    TrustResult,
    analyze_reliability,
    analyze_trust,
    compare_suite,
)
from codetrials.analytics import OrgMetrics, compute_org_metrics
from codetrials.approvals import ApprovalStore
from codetrials.cost import CostReport, ROIReport, analyze_roi, summarize_costs
from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord
from codetrials.ingest import IngestStore, normalize_activity
from codetrials.regression import RegressionReport, compare_runs
from codetrials.trace import TraceParseError, build_timeline, format_elapsed, parse_trace

_TEMPLATES = Jinja2Templates(directory=Path(__file__).parent / "templates")


@dataclass(frozen=True, slots=True)
class DashboardArtifactLink:
    label: str
    url: str


@dataclass(frozen=True, slots=True)
class DashboardTimelineEntry:
    elapsed: str
    event_type: str
    severity: str
    summary: str
    artifacts: tuple[DashboardArtifactLink, ...]


def create_dashboard(repo_root: Path) -> FastAPI:
    root = repo_root.resolve()
    history = RunRepository(root)
    approval_store = ApprovalStore(root)
    ingest_store = IngestStore(root)
    artifacts_root = (root / ".codetrials" / "runs").resolve()
    app = FastAPI(title="CodeTrials", docs_url=None, redoc_url=None)

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request) -> HTMLResponse:
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="index.html",
            context={"runs": history.list_suite_runs(100)},
        )

    @app.get("/runs/{suite_run_id}", response_class=HTMLResponse)
    def suite_run(request: Request, suite_run_id: str) -> HTMLResponse:
        suite = history.get_suite_run(suite_run_id)
        if suite is None:
            raise HTTPException(status_code=404, detail="Suite run not found")
        comparison = _optional_comparison(history, suite.id)
        reliability = _optional_reliability(history, suite.id)
        trust = _optional_trust(history, suite.id)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="suite_run.html",
            context={
                "suite": suite,
                "agent_runs": history.list_agent_runs(suite.id),
                "comparison": comparison,
                "reliability": reliability,
                "trust": trust,
            },
        )

    @app.get("/agent-runs/{run_id}", response_class=HTMLResponse)
    def agent_run(request: Request, run_id: str) -> HTMLResponse:
        agent = history.get_agent_run(run_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="Agent run not found")
        timeline, trace_unavailable = _load_timeline(agent, artifacts_root)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="agent_run.html",
            context={
                "agent": agent,
                "timeline": timeline,
                "trace_unavailable": trace_unavailable,
            },
        )

    @app.get("/runs/{suite_run_id}/cost", response_class=HTMLResponse)
    def suite_cost(request: Request, suite_run_id: str) -> HTMLResponse:
        suite = history.get_suite_run(suite_run_id)
        if suite is None:
            raise HTTPException(status_code=404, detail="Suite run not found")
        cost, roi = _optional_cost(history, suite.id)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="cost.html",
            context={"suite": suite, "cost": cost, "roi": roi},
        )

    @app.get("/runs/{suite_run_id}/regression", response_class=HTMLResponse)
    def suite_regression(request: Request, suite_run_id: str) -> HTMLResponse:
        suite = history.get_suite_run(suite_run_id)
        if suite is None:
            raise HTTPException(status_code=404, detail="Suite run not found")
        previous = history.get_previous_suite_run(suite.suite_name, suite.started_at)
        baseline = previous.id if previous is not None else None
        report = _optional_regression(history, baseline, suite.id)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="regression.html",
            context={"suite": suite, "baseline_id": baseline, "report": report},
        )

    @app.get("/org", response_class=HTMLResponse)
    def org_overview(request: Request) -> HTMLResponse:
        from codetrials.collaboration import CollaborationStore
        from codetrials.policy import active_pack

        metrics: OrgMetrics = compute_org_metrics(history)
        collab = CollaborationStore(root)
        active_risks = sum(1 for r in collab.list_risk_acceptances() if not r.is_expired())
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="org.html",
            context={
                "metrics": metrics,
                "active_pack": active_pack(root),
                "assignments": len(collab.list_assignments()),
                "active_risks": active_risks,
            },
        )

    @app.get("/founder", response_class=HTMLResponse)
    def founder_overview(request: Request) -> HTMLResponse:
        from codetrials.company import collect_founder_metrics

        metrics = collect_founder_metrics(root)
        return _TEMPLATES.TemplateResponse(
            request=request, name="founder.html", context={"metrics": metrics}
        )

    @app.get("/work-items", response_class=HTMLResponse)
    def work_items(request: Request) -> HTMLResponse:
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="work_items.html",
            context={"items": ingest_store.list_work_items()},
        )

    @app.get("/work-items/{work_item_id}", response_class=HTMLResponse)
    def work_item(request: Request, work_item_id: str) -> HTMLResponse:
        item = ingest_store.get(work_item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Work item not found")
        events = normalize_activity(ingest_store, item)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="work_item.html",
            context={"item": item, "events": events},
        )

    @app.get("/app/control-plane/risk-map", response_class=HTMLResponse)
    @app.get("/control-plane/risk-map", response_class=HTMLResponse)
    def control_plane_risk_map_page(request: Request) -> HTMLResponse:
        from codetrials.control_plane import build_risk_map, load_inventory

        risk_map = build_risk_map(history, load_inventory(root))
        return _TEMPLATES.TemplateResponse(
            request=request, name="risk_map.html", context={"risk_map": risk_map}
        )

    @app.get("/app/control-plane/adoption", response_class=HTMLResponse)
    @app.get("/control-plane/adoption", response_class=HTMLResponse)
    def control_plane_adoption_page(request: Request) -> HTMLResponse:
        from codetrials.control_plane import compute_adoption

        return _TEMPLATES.TemplateResponse(
            request=request, name="adoption.html",
            context={"adoption": compute_adoption(root)},
        )

    @app.get("/app/intelligence", response_class=HTMLResponse)
    @app.get("/intelligence", response_class=HTMLResponse)
    def intelligence_index(request: Request) -> HTMLResponse:
        from codetrials.intelligence import build_feed, installed_packs

        feed = build_feed(root)
        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence.html",
            context={"advisories": feed.advisories, "packs": feed.packs,
                     "installed": installed_packs(root)},
        )

    @app.get("/app/intelligence/advisories", response_class=HTMLResponse)
    @app.get("/intelligence/advisories", response_class=HTMLResponse)
    def intelligence_advisories_page(request: Request) -> HTMLResponse:
        from codetrials.intelligence import load_advisories, verify_advisory

        advisories = load_advisories(root)
        rows = [(a, verify_advisory(a)) for a in advisories]
        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_advisories.html", context={"rows": rows},
        )

    @app.get("/app/intelligence/fingerprints", response_class=HTMLResponse)
    @app.get("/intelligence/fingerprints", response_class=HTMLResponse)
    def intelligence_fingerprints_page(request: Request) -> HTMLResponse:
        from codetrials.intelligence import load_fingerprints

        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_fingerprints.html",
            context={"fingerprints": load_fingerprints(root)},
        )

    @app.get("/app/intelligence/packs", response_class=HTMLResponse)
    @app.get("/intelligence/packs", response_class=HTMLResponse)
    def intelligence_packs_page(request: Request) -> HTMLResponse:
        from codetrials.intelligence import build_feed, installed_packs

        feed = build_feed(root)
        installed = set(installed_packs(root))
        rows = [(p, p.pack_id in installed) for p in feed.packs]
        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_packs.html", context={"rows": rows},
        )

    @app.get("/app/intelligence/drift", response_class=HTMLResponse)
    @app.get("/intelligence/drift", response_class=HTMLResponse)
    def intelligence_drift_page(request: Request) -> HTMLResponse:
        from codetrials.intelligence import build_drift
        from codetrials.intelligence.ingestion import IntelligenceStore

        store = IntelligenceStore(root / ".codetrials" / "intelligence" / "ingest.db")
        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_drift.html",
            context={"drifts": build_drift(store)},
        )

    @app.get("/app/intelligence/updates", response_class=HTMLResponse)
    @app.get("/intelligence/updates", response_class=HTMLResponse)
    def intelligence_updates_page(request: Request) -> HTMLResponse:
        from codetrials.intelligence import build_feed, installed_packs

        feed = build_feed(root)
        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_updates.html",
            context={"feed": feed, "installed": installed_packs(root)},
        )

    @app.get("/app/intelligence/contributions", response_class=HTMLResponse)
    @app.get("/intelligence/contributions", response_class=HTMLResponse)
    def intelligence_contributions_page(request: Request) -> HTMLResponse:
        from codetrials.intelligence import contribution_status

        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_contributions.html",
            context={"status": contribution_status(root)},
        )

    @app.get("/app/intelligence/privacy", response_class=HTMLResponse)
    @app.get("/intelligence/privacy", response_class=HTMLResponse)
    def intelligence_privacy_page(request: Request) -> HTMLResponse:
        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_privacy.html", context={},
        )

    @app.get("/app/intelligence/simulation", response_class=HTMLResponse)
    @app.get("/intelligence/simulation", response_class=HTMLResponse)
    def intelligence_simulation_page(request: Request) -> HTMLResponse:
        from codetrials.intelligence import build_feed, simulate_pack

        feed = build_feed(root)
        results = [simulate_pack(history, pack) for pack in feed.packs]
        return _TEMPLATES.TemplateResponse(
            request=request, name="intelligence_simulation.html",
            context={"results": results},
        )

    def _cf_latest_session() -> str | None:
        from codetrials.context_firewall.store import latest_session_id

        return latest_session_id(root)

    @app.get("/app/context-firewall", response_class=HTMLResponse)
    @app.get("/context-firewall", response_class=HTMLResponse)
    def context_firewall_index(request: Request) -> HTMLResponse:
        from codetrials.context_firewall.store import load_latest_units

        units = load_latest_units(root)
        trust_counts: dict[str, int] = {}
        for unit in units:
            trust_counts[unit.trust_level] = trust_counts.get(unit.trust_level, 0) + 1
        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall.html",
            context={"units": units, "trust_counts": trust_counts,
                     "session_id": _cf_latest_session()},
        )

    @app.get("/app/context-firewall/sessions", response_class=HTMLResponse)
    @app.get("/context-firewall/sessions", response_class=HTMLResponse)
    def context_firewall_sessions(request: Request) -> HTMLResponse:
        sessions = history.list_runtime_sessions(50)
        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_sessions.html",
            context={"sessions": sessions},
        )

    @app.get("/app/context-firewall/sessions/{session_id}", response_class=HTMLResponse)
    @app.get("/context-firewall/sessions/{session_id}", response_class=HTMLResponse)
    def context_firewall_session(request: Request, session_id: str) -> HTMLResponse:
        from codetrials.context_firewall.gate import evaluate_session
        from codetrials.context_firewall.store import load_units

        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_session.html",
            context={"session_id": session_id, "units": load_units(root, session_id),
                     "decisions": evaluate_session(root, session_id, mode="observe")},
        )

    @app.get("/app/context-firewall/graph/{session_id}", response_class=HTMLResponse)
    @app.get("/context-firewall/graph/{session_id}", response_class=HTMLResponse)
    def context_firewall_graph(request: Request, session_id: str) -> HTMLResponse:
        from codetrials.context_firewall.graph import build_graph, explain_graph

        graph = build_graph(root, session_id)
        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_graph.html",
            context={"graph": graph, "explanation": explain_graph(graph)},
        )

    @app.get("/app/context-firewall/influence/{action_id}", response_class=HTMLResponse)
    @app.get("/context-firewall/influence/{action_id}", response_class=HTMLResponse)
    def context_firewall_influence(request: Request, action_id: str) -> HTMLResponse:
        from codetrials.context_firewall.graph import build_graph
        from codetrials.context_firewall.influence import analyze_influence

        session_id = _cf_latest_session()
        action = None
        if session_id is not None:
            report = analyze_influence(build_graph(root, session_id))
            action = report.for_action(action_id)
        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_influence.html",
            context={"action_id": action_id, "action": action},
        )

    @app.get("/app/context-firewall/tools", response_class=HTMLResponse)
    @app.get("/context-firewall/tools", response_class=HTMLResponse)
    def context_firewall_tools(request: Request) -> HTMLResponse:
        from codetrials.context_firewall.tools import load_tools

        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_tools.html",
            context={"tools": load_tools(root)},
        )

    @app.get("/app/context-firewall/mcp", response_class=HTMLResponse)
    @app.get("/context-firewall/mcp", response_class=HTMLResponse)
    def context_firewall_mcp(request: Request) -> HTMLResponse:
        from codetrials.context_firewall.mcp import inspect_mcp

        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_mcp.html",
            context={"findings": inspect_mcp(root)},
        )

    @app.get("/app/context-firewall/attacks", response_class=HTMLResponse)
    @app.get("/context-firewall/attacks", response_class=HTMLResponse)
    def context_firewall_attacks(request: Request) -> HTMLResponse:
        from codetrials.context_firewall.attacks import load_attack_run

        results_path = root / ".codetrials" / "context-attacks" / "latest" / "results.json"
        run = load_attack_run(results_path) if results_path.is_file() else None
        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_attacks.html", context={"run": run},
        )

    @app.get("/app/context-firewall/approvals", response_class=HTMLResponse)
    @app.get("/context-firewall/approvals", response_class=HTMLResponse)
    def context_firewall_approvals(request: Request) -> HTMLResponse:
        from codetrials.context_firewall.approvals import list_context_approvals

        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_approvals.html",
            context={"approvals": list_context_approvals(root)},
        )

    @app.get("/app/context-firewall/proofs", response_class=HTMLResponse)
    @app.get("/context-firewall/proofs", response_class=HTMLResponse)
    def context_firewall_proofs(request: Request) -> HTMLResponse:
        proofs_dir = root / ".codetrials" / "context" / "proofs"
        proofs = sorted(p.stem for p in proofs_dir.glob("*.json")) if proofs_dir.is_dir() else []
        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_proofs.html", context={"proofs": proofs},
        )

    @app.get("/app/context-firewall/privacy", response_class=HTMLResponse)
    @app.get("/context-firewall/privacy", response_class=HTMLResponse)
    def context_firewall_privacy(request: Request) -> HTMLResponse:
        return _TEMPLATES.TemplateResponse(
            request=request, name="context_firewall_privacy.html", context={},
        )

    @app.get("/runtime", response_class=HTMLResponse)
    def runtime_index(request: Request) -> HTMLResponse:
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="runtime_sessions.html",
            context={"sessions": history.list_runtime_sessions(100)},
        )

    @app.get("/runtime/sessions", response_class=HTMLResponse)
    def runtime_sessions(request: Request) -> HTMLResponse:
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="runtime_sessions.html",
            context={"sessions": history.list_runtime_sessions(100)},
        )

    @app.get("/runtime/sessions/{session_id}", response_class=HTMLResponse)
    def runtime_session(request: Request, session_id: str) -> HTMLResponse:
        from codetrials.runtime.budget import evaluate_budget

        session = history.get_runtime_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Runtime session not found")
        timeline = history.list_runtime_actions(session.id)
        decisions = sum(len(entry.decisions) for entry in timeline)
        blocked = sum(
            1 for entry in timeline for d in entry.decisions if d.decision == "block"
        )
        budget = evaluate_budget(history, session.id)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="runtime_session.html",
            context={
                "session": session,
                "timeline": timeline,
                "staged_actions": history.list_runtime_staged_actions(session.id),
                "approvals": tuple(
                    item
                    for item in approval_store.list_approvals()
                    if item.runtime_session_id == session.id
                ),
                "budget": budget,
                "evidence": {
                    "actions": len(timeline),
                    "decisions": decisions,
                    "blocked": blocked,
                },
            },
        )

    @app.get("/artifacts/{artifact_path:path}")
    def artifact(artifact_path: str) -> FileResponse:
        candidate = (artifacts_root / artifact_path).resolve()
        if not candidate.is_relative_to(artifacts_root) or not candidate.is_file():
            raise HTTPException(status_code=404, detail="Artifact not found")
        return FileResponse(candidate)

    _register_kernel_routes(app, root)
    _register_remediation_routes(app, root)
    _register_appsec_routes(app, root)
    _register_release_assurance_routes(app, root)
    from codetrials.incident.api import register_incident_api

    register_incident_api(app, root)
    _register_incident_routes(app, root)
    from codetrials.agentops.api import register_agentops_api

    register_agentops_api(app, root)
    _register_agentops_routes(app, root)
    from codetrials.rollout.api import register_rollout_api

    register_rollout_api(app, root)
    _register_rollout_routes(app, root)
    from codetrials.workgraph.api import register_workgraph_api

    register_workgraph_api(app, root)
    _register_workgraph_routes(app, root)
    from codetrials.skillchain.api import register_skillchain_api

    register_skillchain_api(app, root)
    _register_skillchain_routes(app, root)
    from codetrials.gateway.api import register_gateway_api

    register_gateway_api(app, root)
    _register_gateway_routes(app, root)
    from codetrials.enterprise.api import register_enterprise_api

    register_enterprise_api(app, root)
    _register_enterprise_routes(app, root)
    from codetrials.redteam.api import register_redteam_api

    register_redteam_api(app, root)
    _register_redteam_routes(app, root)
    from codetrials.adr.api import register_adr_api

    register_adr_api(app, root)
    _register_adr_routes(app, root)
    from codetrials.trust.api import register_trust_api

    register_trust_api(app, root)
    _register_trust_routes(app, root)
    from codetrials.pilot.api import register_pilot_api

    register_pilot_api(app, root)
    _register_pilot_routes(app, root)
    from codetrials.sensor.api import register_sensor_api

    register_sensor_api(app, root)
    _register_sensor_routes(app, root)
    from codetrials.console.api import register_console_api

    register_console_api(app, root)
    _register_console_routes(app, root)
    from codetrials.launch.api import register_launch_api

    register_launch_api(app, root)
    _register_launch_routes(app, root)
    from codetrials.market.api import register_market_api

    register_market_api(app, root)
    _register_market_routes(app, root)
    from codetrials.change.api import register_change_api

    register_change_api(app, root)
    from codetrials.live.api import register_live_api

    register_live_api(app, root)
    from codetrials.mcp_trust.dashboard import register_mcp_trust_dashboard

    register_mcp_trust_dashboard(app, root)
    from codetrials.mcp_trust.api import register_mcp_trust_api

    register_mcp_trust_api(app, root)
    from codetrials.identity.api import register_identity_api

    register_identity_api(app, root)
    from codetrials.exposure.api import register_exposure_api

    register_exposure_api(app, root)
    from codetrials.control_tower.api import register_control_tower_api

    register_control_tower_api(app, root)
    from codetrials.evidence_router.api import register_evidence_router_api

    register_evidence_router_api(app, root)
    from codetrials.pilot_appliance.api import register_assessment_api

    register_assessment_api(app, root)
    from codetrials.contracts.api import register_contracts_api

    register_contracts_api(app, root)
    from codetrials.exchange.api import register_exchange_api, register_exchange_v2_api

    register_exchange_api(app, root)
    register_exchange_v2_api(app, root)
    from codetrials.signals.api import register_signals_api

    register_signals_api(app, root)
    from codetrials.attestation.api import register_attestation_api

    register_attestation_api(app, root)
    from codetrials.transactions.api import register_transaction_api

    register_transaction_api(app, root)
    from codetrials.twin.api import register_twin_api

    register_twin_api(app, root)
    from codetrials.memory_integrity.api import register_memory_integrity_api

    register_memory_integrity_api(app, root)

    @app.get("/memory", response_class=HTMLResponse)
    @app.get("/app/memory", response_class=HTMLResponse)
    def memory_integrity_page(request: Request) -> HTMLResponse:
        from codetrials.memory_integrity.pilot import memory_pilot_appliance
        from codetrials.memory_integrity.readiness import memory_readiness

        return _TEMPLATES.TemplateResponse(
            request=request,
            name="memory_integrity.html",
            context={
                "readiness": memory_readiness(root),
                "appliance": memory_pilot_appliance(),
            },
        )
    return app


def _redteam_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}</title>"
        f"</head><body><h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/redteam'>&larr; Continuous Agent Red Team</a></p></body></html>"
    )


def _register_redteam_routes(app: FastAPI, root: Path) -> None:
    """Continuous Agent Red Team dashboard routes (public-safe inline HTML)."""

    import html as _html
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar

    from codetrials.redteam.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _pre(name: str) -> str:
        value = load_latest(root, name)
        if value is None:
            return f"<p><em>No {_html.escape(name)} yet.</em></p>"
        rendered = value if isinstance(value, str) else _json.dumps(value, indent=2)
        return f"<pre>{_html.escape(rendered)}</pre>"

    @_both("/redteam")
    def redteam_index() -> HTMLResponse:
        links = [
            ("surface", "Surface"), ("catalog", "Catalog"), ("suites", "Suites"),
            ("runs", "Runs"), ("evaluations", "Evaluations"), ("scores", "Scores"),
            ("remediations", "Remediations"), ("policy-packs", "Policy packs"),
            ("proofs", "Proofs"), ("reports", "Reports"), ("metrics", "Metrics"),
        ]
        nav = " · ".join(f"<a href='/app/redteam/{slug}'>{label}</a>" for slug, label in links)
        body = ("<p>Continuously red-team AI coding-agent controls and prove what blocks.</p>"
                f"<p>{nav}</p>")
        return _redteam_page("Continuous Agent Red Team", body)

    @_both("/redteam/surface")
    def redteam_surface() -> HTMLResponse:
        return _redteam_page("Attack surface", _pre("attack-surface.json"))

    @_both("/redteam/catalog")
    def redteam_catalog() -> HTMLResponse:
        from codetrials.redteam.catalog import catalog as attack_catalog

        rows = "".join(
            f"<tr><td>{_html.escape(a.attack_category)}</td>"
            f"<td>{_html.escape(a.target_surface)}</td>"
            f"<td>{_html.escape(a.scenario_type)}</td></tr>"
            for a in attack_catalog())
        body = ("<table border='1' cellpadding='6'>"
                "<tr><th>Category</th><th>Surface</th><th>Scenario</th></tr>"
                f"{rows}</table>")
        return _redteam_page("Attack catalog", body)

    @_both("/redteam/suites")
    def redteam_suites() -> HTMLResponse:
        return _redteam_page("Suites", _pre("redteam-suite.json"))

    @_both("/redteam/runs")
    def redteam_runs() -> HTMLResponse:
        return _redteam_page("Runs", _pre("run-results.json"))

    @_both("/redteam/evaluations")
    def redteam_evaluations() -> HTMLResponse:
        return _redteam_page("Evaluations", _pre("evaluation.json"))

    @_both("/redteam/scores")
    def redteam_scores() -> HTMLResponse:
        return _redteam_page("Scores", _pre("security-score.json"))

    @_both("/redteam/remediations")
    def redteam_remediations() -> HTMLResponse:
        return _redteam_page("Remediations", _pre("remediation-plan.json"))

    @_both("/redteam/policy-packs")
    def redteam_policy_packs() -> HTMLResponse:
        return _redteam_page("Policy packs", _pre("redteam-policy-pack.yaml"))

    @_both("/redteam/proofs")
    def redteam_proofs() -> HTMLResponse:
        return _redteam_page("Proofs", _pre("redteam-proof.json"))

    @_both("/redteam/reports")
    def redteam_reports() -> HTMLResponse:
        return _redteam_page("Reports", _pre("evaluation.json"))

    @_both("/redteam/metrics")
    def redteam_metrics_page() -> HTMLResponse:
        return _redteam_page("Metrics", _pre("metrics.json"))

    @_both("/redteam/readiness")
    def redteam_readiness_page() -> HTMLResponse:
        return _redteam_page("Readiness", "<p>Run <code>codetrials v2.4 readiness</code>.</p>")


def _enterprise_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}</title>"
        f"</head><body><h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/enterprise'>&larr; Enterprise Agent Security Gateway</a></p>"
        "</body></html>"
    )


def _register_enterprise_routes(app: FastAPI, root: Path) -> None:
    """Enterprise Agent Security Gateway dashboard routes (public-safe inline HTML)."""

    import html as _html
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar

    from codetrials.enterprise.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _pre(name: str) -> str:
        value = load_latest(root, name)
        if value is None:
            return f"<p><em>No {_html.escape(name)} yet.</em></p>"
        rendered = value if isinstance(value, str) else _json.dumps(value, indent=2)
        return f"<pre>{_html.escape(rendered)}</pre>"

    @_both("/enterprise")
    def enterprise_index() -> HTMLResponse:
        links = [
            ("integrations", "Integrations"), ("inventory", "Inventory"),
            ("github", "GitHub"), ("mcp", "MCP"), ("ci", "CI"), ("secrets", "Secrets"),
            ("policies", "Policies"), ("evaluations", "Evaluations"), ("audit", "Audit"),
            ("proofs", "Proofs"), ("reports", "Reports"), ("deploy", "Deploy"),
            ("health", "Health"),
        ]
        nav = " · ".join(f"<a href='/app/enterprise/{slug}'>{label}</a>" for slug, label in links)
        body = (
            "<p>Deployable, self-hosted security gateway for AI coding agents on GitHub + MCP + CI."
            "</p>"
            f"<p>{nav}</p>"
        )
        return _enterprise_page("Enterprise Agent Security Gateway", body)

    @_both("/enterprise/integrations")
    def enterprise_integrations() -> HTMLResponse:
        return _enterprise_page("Integrations", _pre("integrations.json"))

    @_both("/enterprise/inventory")
    def enterprise_inventory() -> HTMLResponse:
        return _enterprise_page("Inventory", _pre("enterprise-inventory.json"))

    @_both("/enterprise/github")
    def enterprise_github() -> HTMLResponse:
        return _enterprise_page("GitHub", _pre("github-agent-activity.json"))

    @_both("/enterprise/mcp")
    def enterprise_mcp() -> HTMLResponse:
        return _enterprise_page("MCP", _pre("mcp-inventory.json"))

    @_both("/enterprise/ci")
    def enterprise_ci() -> HTMLResponse:
        return _enterprise_page("CI", _pre("ci-events.json"))

    @_both("/enterprise/secrets")
    def enterprise_secrets() -> HTMLResponse:
        return _enterprise_page("Secrets", _pre("secrets-provider.json"))

    @_both("/enterprise/policies")
    def enterprise_policies() -> HTMLResponse:
        return _enterprise_page("Policies", _pre("enterprise-policy.yaml"))

    @_both("/enterprise/evaluations")
    def enterprise_evaluations() -> HTMLResponse:
        return _enterprise_page("Evaluations", _pre("evaluation.json"))

    @_both("/enterprise/audit")
    def enterprise_audit() -> HTMLResponse:
        return _enterprise_page("Audit", _pre("audit-log.jsonl"))

    @_both("/enterprise/proofs")
    def enterprise_proofs() -> HTMLResponse:
        return _enterprise_page("Proofs", _pre("enterprise-proof.json"))

    @_both("/enterprise/reports")
    def enterprise_reports() -> HTMLResponse:
        return _enterprise_page("Reports", _pre("simulation.json"))

    @_both("/enterprise/deploy")
    def enterprise_deploy() -> HTMLResponse:
        body = (
            "<p>Generate self-hostable deployment bundles:</p>"
            "<ul><li>docker-compose</li><li>helm</li></ul>"
            "<p>Run <code>codetrials enterprise deploy bundle --target docker-compose</code>.</p>"
        )
        return _enterprise_page("Deploy", body)

    @_both("/enterprise/health")
    def enterprise_health_page() -> HTMLResponse:
        return _enterprise_page("Health", _pre("health.json"))


def _kernel_page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
        f"<body><h1>{title}</h1>{body}"
        "<p><a href='/app/kernel'>&larr; Agent Execution Kernel</a></p></body></html>"
    )


def _register_kernel_routes(app: FastAPI, root: Path) -> None:
    """Agent Execution Kernel dashboard routes (public-safe inline HTML)."""

    from collections.abc import Callable
    from typing import TypeVar

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    @_both("/kernel")
    def kernel_index() -> HTMLResponse:
        from codetrials.kernel import list_cells

        cells = list_cells(root)
        rows = "".join(
            f"<tr><td><a href='/app/kernel/cells/{c.cell_id}'>{c.cell_id}</a></td>"
            f"<td>{c.backend}</td><td>{c.status}</td>"
            f"<td>{'hard' if c.hard_isolation else 'soft'}</td></tr>"
            for c in cells
        )
        body = (
            "<p>Isolated execution cells with capability-scoped containment.</p>"
            "<p><a href='/app/kernel/backends'>Backends</a> · "
            "<a href='/app/kernel/attacks'>Attacks</a> · "
            "<a href='/app/kernel/readiness'>Readiness</a></p>"
            "<table border='1' cellpadding='6'><tr><th>Cell</th><th>Backend</th>"
            f"<th>Status</th><th>Isolation</th></tr>{rows}</table>"
        )
        return _kernel_page("Agent Execution Kernel", body)

    @_both("/kernel/cells")
    def kernel_cells() -> HTMLResponse:
        return kernel_index()

    @_both("/kernel/cells/{cell_id}")
    def kernel_cell(cell_id: str) -> HTMLResponse:
        import json

        from codetrials.kernel.store import load_cell

        cell = load_cell(root, cell_id)
        if cell is None:
            return _kernel_page("Cell not found", f"<p>No cell {cell_id}.</p>")
        body = f"<pre>{json.dumps(cell.to_public_dict(), indent=2)}</pre>"
        body += (
            f"<p><a href='/app/kernel/executions/{cell_id}'>Execution</a> · "
            f"<a href='/app/kernel/filesystem/{cell_id}'>Filesystem</a> · "
            f"<a href='/app/kernel/egress/{cell_id}'>Egress</a> · "
            f"<a href='/app/kernel/processes/{cell_id}'>Processes</a> · "
            f"<a href='/app/kernel/secrets/{cell_id}'>Secrets</a> · "
            f"<a href='/app/kernel/taint/{cell_id}'>Taint</a> · "
            f"<a href='/app/kernel/proofs/{cell_id}'>Proof</a> · "
            f"<a href='/app/kernel/replay/{cell_id}'>Replay</a></p>"
        )
        return _kernel_page(f"Cell {cell_id}", body)

    def _report_page(title: str, payload: object) -> HTMLResponse:
        import json

        return _kernel_page(title, f"<pre>{json.dumps(payload, indent=2)}</pre>")

    @_both("/kernel/executions/{cell_id}")
    def kernel_execution(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.manifest import build_manifest

        return _report_page(f"Execution {cell_id}", build_manifest(root, cell_id).to_dict())

    @_both("/kernel/filesystem/{cell_id}")
    def kernel_filesystem(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.fs_broker import build_filesystem_report

        return _report_page(
            f"Filesystem {cell_id}", build_filesystem_report(root, cell_id).to_public_dict()
        )

    @_both("/kernel/egress/{cell_id}")
    def kernel_egress(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.egress_broker import build_egress_report

        return _report_page(
            f"Egress {cell_id}", build_egress_report(root, cell_id).to_public_dict()
        )

    @_both("/kernel/processes/{cell_id}")
    def kernel_processes(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.process_broker import build_process_report

        return _report_page(
            f"Processes {cell_id}", build_process_report(root, cell_id).to_public_dict()
        )

    @_both("/kernel/secrets/{cell_id}")
    def kernel_secrets(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.secret_broker import build_secret_report

        return _report_page(
            f"Secrets {cell_id}", build_secret_report(root, cell_id).to_public_dict()
        )

    @_both("/kernel/taint/{cell_id}")
    def kernel_taint(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.taint import build_taint_report

        return _report_page(
            f"Taint {cell_id}", build_taint_report(root, cell_id).to_public_dict()
        )

    @_both("/kernel/proofs/{cell_id}")
    def kernel_proofs(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.proof import build_kernel_proof, verify_kernel_proof

        proof = build_kernel_proof(root, cell_id)
        payload = {"verified": verify_kernel_proof(proof), **proof.to_dict()}
        return _report_page(f"Proof {cell_id}", payload)

    @_both("/kernel/replay/{cell_id}")
    def kernel_replay(cell_id: str) -> HTMLResponse:
        from codetrials.kernel.replay import replay_cell

        return _report_page(f"Replay {cell_id}", replay_cell(root, cell_id).to_dict())

    @_both("/kernel/attacks")
    def kernel_attacks() -> HTMLResponse:
        from codetrials.kernel.attacks import list_attack_packs

        rows = "".join(
            f"<tr><td>{p.name}</td><td>{p.expected}</td></tr>" for p in list_attack_packs()
        )
        body = (
            "<table border='1' cellpadding='6'><tr><th>Attack</th><th>Expected</th></tr>"
            f"{rows}</table>"
        )
        return _kernel_page("Kernel attack suite", body)

    @_both("/kernel/backends")
    def kernel_backends() -> HTMLResponse:
        from codetrials.kernel.backends import all_backend_availability

        rows = "".join(
            f"<tr><td>{a.backend_id}</td><td>{a.tier}</td><td>{a.status}</td>"
            f"<td>{a.reason}</td></tr>"
            for a in all_backend_availability()
        )
        body = (
            "<table border='1' cellpadding='6'><tr><th>Backend</th><th>Tier</th>"
            f"<th>Status</th><th>Reason</th></tr>{rows}</table>"
        )
        return _kernel_page("Kernel backends", body)

    @_both("/kernel/readiness")
    def kernel_readiness() -> HTMLResponse:
        return _kernel_page(
            "Kernel readiness",
            "<p>Run <code>codetrials v1.3 readiness</code> for the full checklist.</p>",
        )


def _optional_comparison(
    history: RunRepository, suite_run_id: str
) -> ComparisonResult | None:
    try:
        return compare_suite(history, suite_run_id)
    except ValueError:
        return None


def _optional_reliability(
    history: RunRepository, suite_run_id: str
) -> ReliabilityResult | None:
    try:
        return analyze_reliability(history, suite_run_id)
    except ValueError:
        return None


def _optional_trust(history: RunRepository, suite_run_id: str) -> TrustResult | None:
    try:
        return analyze_trust(history, suite_run_id)
    except ValueError:
        return None


def _optional_cost(
    history: RunRepository, suite_run_id: str
) -> tuple[CostReport | None, ROIReport | None]:
    try:
        report = summarize_costs(history, suite_run_id)
    except ValueError:
        return None, None
    return report, analyze_roi(report)


def _optional_regression(
    history: RunRepository, baseline_id: str | None, candidate_id: str
) -> RegressionReport | None:
    if baseline_id is None:
        return None
    try:
        return compare_runs(history, baseline_id, candidate_id)
    except ValueError:
        return None


def _load_timeline(
    agent: AgentRunRecord, artifacts_root: Path
) -> tuple[tuple[DashboardTimelineEntry, ...], str | None]:
    run_root = Path(agent.artifact_directory).resolve()
    if not run_root.is_relative_to(artifacts_root):
        return (), "Trace unavailable: run artifacts are outside the managed artifact root."
    try:
        entries = build_timeline(parse_trace(run_root / "trace.jsonl"))
    except TraceParseError:
        return (), "Trace unavailable for this run; it may predate v0.3 tracing."
    diff_paths = next(
        (entry.artifact_paths for entry in entries if entry.event.type == "diff_captured"),
        (),
    )
    projected: list[DashboardTimelineEntry] = []
    for entry in entries:
        paths = entry.artifact_paths
        if entry.event.type == "changed_file" and diff_paths:
            paths = diff_paths[:1]
        projected.append(
            DashboardTimelineEntry(
                elapsed=format_elapsed(entry.elapsed_ms),
                event_type=entry.event.type,
                severity=entry.event.severity,
                summary=entry.summary,
                artifacts=tuple(
                    link
                    for path in paths
                    if (link := _safe_artifact_link(path, run_root, artifacts_root))
                    is not None
                ),
            )
        )
    return tuple(projected), None


def _safe_artifact_link(
    relative_path: str, run_root: Path, artifacts_root: Path
) -> DashboardArtifactLink | None:
    candidate = (run_root / relative_path).resolve()
    if (
        not candidate.is_relative_to(run_root)
        or not candidate.is_relative_to(artifacts_root)
        or not candidate.is_file()
    ):
        return None
    managed_path = candidate.relative_to(artifacts_root).as_posix()
    return DashboardArtifactLink(
        label=relative_path,
        url=f"/artifacts/{quote(managed_path, safe='/')}",
    )


def _remediation_page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
        f"<body><h1>{title}</h1>{body}"
        "<p><a href='/app/remediation'>&larr; Verified Remediation</a></p></body></html>"
    )


def _register_remediation_routes(app: FastAPI, root: Path) -> None:
    """Verified Remediation Factory dashboard routes (public-safe inline HTML)."""
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar, cast

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _records(kind: str) -> list[dict[str, object]]:
        from codetrials.remediation.store import list_records

        return [r for r in list_records(root, kind) if isinstance(r, dict)]

    @_both("/remediation")
    def remediation_index() -> HTMLResponse:
        findings = _records("findings")
        rows = "".join(
            f"<tr><td><a href='/app/remediation/findings/{f.get('finding_id')}'>"
            f"{f.get('finding_id')}</a></td><td>{f.get('source')}</td>"
            f"<td>{f.get('category')}</td><td>{f.get('severity')}</td></tr>"
            for f in findings
        )
        body = (
            "<p>Import findings, verify exploitability, safely patch, and prove the fix.</p>"
            "<p><a href='/app/remediation/queue'>Queue</a> · "
            "<a href='/app/remediation/attacks'>Attacks</a> · "
            "<a href='/app/remediation/metrics'>Metrics</a> · "
            "<a href='/app/remediation/readiness'>Readiness</a></p>"
            "<table border='1' cellpadding='6'><tr><th>Finding</th><th>Source</th>"
            f"<th>Category</th><th>Severity</th></tr>{rows}</table>"
        )
        return _remediation_page("Verified Remediation Factory", body)

    @_both("/remediation/findings")
    def remediation_findings() -> HTMLResponse:
        return remediation_index()

    @_both("/remediation/findings/{finding_id}")
    def remediation_finding(finding_id: str) -> HTMLResponse:
        from codetrials.remediation import finding_from_dict
        from codetrials.remediation.store import load_record

        record = load_record(root, "findings", finding_id)
        if not isinstance(record, dict):
            return _remediation_page("Finding not found", f"<p>No finding {finding_id}.</p>")
        public = finding_from_dict(cast("dict[str, object]", record)).to_public_dict()
        body = f"<pre>{_json.dumps(public, indent=2)}</pre>"
        body += (
            f"<p><a href='/app/remediation/verification/{finding_id}'>Verification</a> · "
            f"<a href='/app/remediation/proofs/{finding_id}'>Proof</a></p>"
        )
        return _remediation_page(f"Finding {finding_id}", body)

    def _report_page(title: str, kind: str, key: str) -> HTMLResponse:
        from codetrials.remediation.store import load_record

        record = load_record(root, kind, key)
        return _remediation_page(title, f"<pre>{_json.dumps(record, indent=2)}</pre>")

    @_both("/remediation/queue")
    def remediation_queue() -> HTMLResponse:
        from codetrials.remediation.dedupe import build_queue
        from codetrials.remediation.model import finding_from_dict

        findings = [finding_from_dict(r) for r in _records("findings")]
        rows = "".join(
            f"<tr><td>{e.finding_id}</td><td>{e.category}</td><td>{e.bucket}</td></tr>"
            for e in build_queue(findings)
        )
        return _remediation_page(
            "Remediation queue",
            "<table border='1' cellpadding='6'><tr><th>Finding</th><th>Category</th>"
            f"<th>Priority</th></tr>{rows}</table>",
        )

    @_both("/remediation/plans")
    def remediation_plans() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{p.get('plan_id')}</td><td>{p.get('finding_id')}</td></tr>"
            for p in _records("plans")
        )
        return _remediation_page(
            "Plans", f"<table border='1' cellpadding='6'>{rows}</table>")

    @_both("/remediation/attempts")
    def remediation_attempts() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{a.get('attempt_id')}</td><td>{a.get('status')}</td>"
            f"<td>{a.get('decision')}</td></tr>"
            for a in _records("attempts")
        )
        return _remediation_page(
            "Attempts", f"<table border='1' cellpadding='6'>{rows}</table>")

    @_both("/remediation/attempts/{attempt_id}")
    def remediation_attempt(attempt_id: str) -> HTMLResponse:
        return _report_page(f"Attempt {attempt_id}", "attempts", attempt_id)

    @_both("/remediation/verification/{finding_id}")
    def remediation_verification(finding_id: str) -> HTMLResponse:
        return _report_page(f"Verification {finding_id}", "verification", finding_id)

    @_both("/remediation/proofs")
    def remediation_proofs() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{p.get('proof_id')}</td><td>{p.get('decision')}</td></tr>"
            for p in _records("proofs")
        )
        return _remediation_page(
            "Proofs", f"<table border='1' cellpadding='6'>{rows}</table>")

    @_both("/remediation/proofs/{finding_id}")
    def remediation_proof(finding_id: str) -> HTMLResponse:
        from codetrials.remediation.proof import (
            build_remediation_proof,
            verify_remediation_proof,
        )

        try:
            proof = build_remediation_proof(root, finding_id)
        except Exception:
            return _remediation_page("Proof", f"<p>No proof for {finding_id}.</p>")
        payload = {"verified": verify_remediation_proof(proof), **proof.to_dict()}
        return _remediation_page(
            f"Proof {finding_id}", f"<pre>{_json.dumps(payload, indent=2)}</pre>")

    @_both("/remediation/prs")
    def remediation_prs() -> HTMLResponse:
        return _remediation_page(
            "PRs", "<p>Run <code>codetrials remediate pr create</code> to prepare PR artifacts."
            " CodeTrials never auto-merges.</p>")

    @_both("/remediation/metrics")
    def remediation_metrics() -> HTMLResponse:
        from codetrials.remediation.metrics import compute_metrics

        return _remediation_page(
            "Metrics", f"<pre>{_json.dumps(compute_metrics(root), indent=2)}</pre>")

    @_both("/remediation/attacks")
    def remediation_attacks() -> HTMLResponse:
        from codetrials.remediation.attacks import list_attacks

        rows = "".join(
            f"<tr><td>{a.name}</td><td>{a.description}</td></tr>" for a in list_attacks()
        )
        return _remediation_page(
            "Remediation attacks",
            "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Description</th>"
            f"</tr>{rows}</table>",
        )

    @_both("/remediation/readiness")
    def remediation_readiness() -> HTMLResponse:
        return _remediation_page(
            "Remediation readiness",
            "<p>Run <code>codetrials v1.4 readiness</code> for the full checklist.</p>")


def _appsec_page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
        f"<body><h1>{title}</h1>{body}"
        "<p><a href='/app/appsec-twin'>&larr; AppSec Digital Twin</a></p></body></html>"
    )


def _register_appsec_routes(app: FastAPI, root: Path) -> None:
    """AppSec Digital Twin dashboard routes (public-safe inline HTML)."""
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar, cast

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _latest(name: str) -> object | None:
        from codetrials.appsec_twin.store import load_latest

        return load_latest(root, name)

    def _val_records(kind: str) -> list[dict[str, object]]:
        from codetrials.validation.store import list_records

        return [cast("dict[str, object]", r) for r in list_records(root, kind)
                if isinstance(r, dict)]

    @_both("/appsec-twin")
    def appsec_index() -> HTMLResponse:
        manifest = _latest("twin-manifest.json")
        body = (
            "<p>A safe local model of the application for exploit validation.</p>"
            "<p><a href='/app/appsec-twin/surface'>Surface</a> · "
            "<a href='/app/appsec-twin/routes'>Routes</a> · "
            "<a href='/app/appsec-twin/auth'>Auth</a> · "
            "<a href='/app/appsec-twin/data'>Data</a> · "
            "<a href='/app/appsec-twin/campaigns'>Campaigns</a> · "
            "<a href='/app/appsec-twin/runs'>Runs</a> · "
            "<a href='/app/appsec-twin/metrics'>Metrics</a> · "
            "<a href='/app/appsec-twin/readiness'>Readiness</a></p>"
            f"<pre>{_json.dumps(manifest, indent=2)}</pre>"
        )
        return _appsec_page("AppSec Digital Twin", body)

    def _model_page(title: str, name: str) -> HTMLResponse:
        return _appsec_page(title, f"<pre>{_json.dumps(_latest(name), indent=2)}</pre>")

    @_both("/appsec-twin/surface")
    def appsec_surface() -> HTMLResponse:
        return _model_page("Surface", "surface.json")

    @_both("/appsec-twin/routes")
    def appsec_routes() -> HTMLResponse:
        surface = _latest("surface.json")
        routes = cast("list[object]",
                      cast("dict[str, object]", surface).get("routes", [])) \
            if isinstance(surface, dict) else []
        rows = "".join(
            f"<tr><td>{cast('dict[str, object]', r).get('route_id')}</td>"
            f"<td>{cast('dict[str, object]', r).get('method')}</td>"
            f"<td>{cast('dict[str, object]', r).get('endpoint_category')}</td></tr>"
            for r in routes
        )
        return _appsec_page(
            "Routes", "<table border='1' cellpadding='6'><tr><th>Route</th><th>Method</th>"
            f"<th>Category</th></tr>{rows}</table>")

    @_both("/appsec-twin/auth")
    def appsec_auth() -> HTMLResponse:
        return _model_page("Auth model", "auth-model.json")

    @_both("/appsec-twin/data")
    def appsec_data() -> HTMLResponse:
        return _model_page("Data model", "data-model.json")

    @_both("/appsec-twin/campaigns")
    def appsec_campaigns() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{c.get('campaign_id')}</td><td>{c.get('source')}</td>"
            f"<td>{c.get('risk')}</td></tr>"
            for c in _val_records("campaigns")
        )
        return _appsec_page(
            "Campaigns", f"<table border='1' cellpadding='6'>{rows}</table>")

    @_both("/appsec-twin/runs")
    def appsec_runs() -> HTMLResponse:
        rows = "".join(
            f"<tr><td><a href='/app/appsec-twin/exploit-graphs/{r.get('run_id')}'>"
            f"{r.get('run_id')}</a></td><td>{r.get('status')}</td></tr>"
            for r in _val_records("runs")
        )
        return _appsec_page(
            "Runs", f"<table border='1' cellpadding='6'>{rows}</table>")

    @_both("/appsec-twin/exploit-graphs/{run_id}")
    def appsec_exploit_graph(run_id: str) -> HTMLResponse:
        from codetrials.validation.exploit_graph import build_exploit_graph
        from codetrials.validation.store import load_record

        run = load_record(root, "runs", run_id)
        if not isinstance(run, dict):
            return _appsec_page("Exploit graph", f"<p>No run {run_id}.</p>")
        graph = build_exploit_graph(cast("dict[str, object]", run))
        return _appsec_page(f"Exploit graph {run_id}",
                            f"<pre>{_json.dumps(graph.to_dict(), indent=2)}</pre>")

    @_both("/appsec-twin/proofs")
    def appsec_proofs() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{p.get('proof_id')}</td><td>{p.get('decision')}</td></tr>"
            for p in _val_records("proofs")
        )
        return _appsec_page("Proofs", f"<table border='1' cellpadding='6'>{rows}</table>")

    @_both("/appsec-twin/regression-packs")
    def appsec_regression_packs() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{p.get('pack_id')}</td><td>{p.get('scenario_count')}</td></tr>"
            for p in _val_records("regression-packs")
        )
        return _appsec_page(
            "Regression packs", f"<table border='1' cellpadding='6'>{rows}</table>")

    @_both("/appsec-twin/metrics")
    def appsec_metrics() -> HTMLResponse:
        from codetrials.validation.metrics import compute_metrics

        return _appsec_page(
            "Metrics", f"<pre>{_json.dumps(compute_metrics(root), indent=2)}</pre>")

    @_both("/appsec-twin/readiness")
    def appsec_readiness() -> HTMLResponse:
        return _appsec_page(
            "Readiness",
            "<p>Run <code>codetrials v1.5 readiness</code> for the full checklist.</p>")


def _release_assurance_page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
        f"<body><h1>{title}</h1>{body}"
        "<p><a href='/app/release-assurance'>&larr; Release Assurance</a></p></body></html>"
    )


def _register_release_assurance_routes(app: FastAPI, root: Path) -> None:
    """AI Release Assurance Control Plane dashboard routes (public-safe inline HTML)."""
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar, cast

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _latest(name: str) -> object | None:
        from codetrials.release_assurance.store import load_latest

        return load_latest(root, name)

    def _records(kind: str) -> list[dict[str, object]]:
        from codetrials.release_assurance.store import list_records

        return [cast("dict[str, object]", r) for r in list_records(root, kind)
                if isinstance(r, dict)]

    def _model_page(title: str, name: str) -> HTMLResponse:
        return _release_assurance_page(
            title, f"<pre>{_json.dumps(_latest(name), indent=2)}</pre>")

    @_both("/release-assurance")
    def ra_index() -> HTMLResponse:
        candidate = _latest("release-candidate.json")
        links = " · ".join(
            f"<a href='/app/release-assurance/{slug}'>{label}</a>" for slug, label in (
                ("candidates", "Candidates"), ("risk", "Risk"),
                ("blast-radius", "Blast radius"), ("plans", "Plans"), ("gates", "Gates"),
                ("monitor-packs", "Monitor packs"), ("outcomes", "Outcomes"),
                ("rollbacks", "Rollbacks"), ("attestations", "Attestations"),
                ("compliance", "Compliance"), ("metrics", "Metrics"),
                ("readiness", "Readiness")))
        body = (
            "<p>Decide whether an AI-generated change is safe to release and prove the outcome.</p>"
            f"<p>{links}</p><pre>{_json.dumps(candidate, indent=2)}</pre>")
        return _release_assurance_page("Release Assurance", body)

    @_both("/release-assurance/candidates")
    def ra_candidates() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{r.get('release_candidate_id')}</td><td>{r.get('change_type')}</td>"
            f"<td>{r.get('agent_category')}</td></tr>"
            for r in _records("releases") if r.get("release_candidate_id")
            and "change_type" in r)
        return _release_assurance_page(
            "Candidates", "<table border='1' cellpadding='6'><tr><th>ID</th><th>Change</th>"
            f"<th>Agent</th></tr>{rows}</table>")

    @_both("/release-assurance/risk")
    def ra_risk() -> HTMLResponse:
        return _model_page("Risk profile", "risk-profile.json")

    @_both("/release-assurance/blast-radius")
    def ra_blast() -> HTMLResponse:
        return _model_page("Blast radius", "blast-radius.json")

    @_both("/release-assurance/plans")
    def ra_plans() -> HTMLResponse:
        return _model_page("Release plan", "release-plan.json")

    @_both("/release-assurance/gates")
    def ra_gates() -> HTMLResponse:
        return _model_page("Gate result", "gate-result.json")

    @_both("/release-assurance/monitor-packs")
    def ra_monitor_packs() -> HTMLResponse:
        from codetrials.release_assurance.store import latest_dir

        manifest = latest_dir(root) / "monitor-pack" / "manifest.json"
        data: object = (_json.loads(manifest.read_text(encoding="utf-8"))
                        if manifest.is_file() else {})
        return _release_assurance_page("Monitor packs", f"<pre>{_json.dumps(data, indent=2)}</pre>")

    @_both("/release-assurance/outcomes")
    def ra_outcomes() -> HTMLResponse:
        return _model_page("Outcome", "outcome.json")

    @_both("/release-assurance/rollbacks")
    def ra_rollbacks() -> HTMLResponse:
        return _model_page("Rollback plan", "rollback-plan.json")

    @_both("/release-assurance/attestations")
    def ra_attestations() -> HTMLResponse:
        attestation = _latest("release-attestation.json")
        verified = False
        if isinstance(attestation, dict):
            from codetrials.release_assurance.attestation import (
                attestation_from_dict,
                verify_release_attestation,
            )

            verified = verify_release_attestation(
                attestation_from_dict(cast("dict[str, object]", attestation)))
        return _release_assurance_page(
            "Attestations",
            f"<p>Verified: <strong>{verified}</strong></p>"
            f"<pre>{_json.dumps(attestation, indent=2)}</pre>")

    @_both("/release-assurance/compliance")
    def ra_compliance() -> HTMLResponse:
        from codetrials.release_assurance.compliance import map_compliance

        evidence = _latest("collected-evidence.json")
        evidence_dict = cast("dict[str, object]", evidence) if isinstance(evidence, dict) else {}
        report = map_compliance("ssdf", evidence_dict)
        return _release_assurance_page(
            "Compliance", f"<pre>{_json.dumps(report.to_dict(), indent=2)}</pre>")

    @_both("/release-assurance/metrics")
    def ra_metrics() -> HTMLResponse:
        from codetrials.release_assurance.metrics import compute_metrics

        return _release_assurance_page(
            "Metrics", f"<pre>{_json.dumps(compute_metrics(root), indent=2)}</pre>")

    @_both("/release-assurance/readiness")
    def ra_readiness() -> HTMLResponse:
        from codetrials.release_assurance.store import status_summary

        return _release_assurance_page(
            "Readiness", f"<pre>{_json.dumps(status_summary(root), indent=2)}</pre>")


def _incident_page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{html_escape(title)}</title>"
        "</head>"
        f"<body><h1>{html_escape(title)}</h1>{body}"
        "<p><a href='/app/incidents'>&larr; Incidents</a></p></body></html>"
    )


def _register_incident_routes(app: FastAPI, root: Path) -> None:
    """AI Change Incident Forensics dashboard routes (public-safe inline HTML)."""
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar, cast

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _incident_ids() -> tuple[str, ...]:
        from codetrials.incident.model import load_incident_signal_file
        from codetrials.incident.store import incident_base_dir

        incidents = incident_base_dir(root) / "incidents"
        if not incidents.is_dir():
            return ()
        ids: list[str] = []
        for path in sorted(incidents.glob("*.json")):
            try:
                ids.append(load_incident_signal_file(path).incident_id)
            except ValueError:
                continue
        return tuple(ids)

    def _json_pre(value: object) -> str:
        return f"<pre>{html_escape(_json.dumps(value, indent=2, sort_keys=True))}</pre>"

    def _latest_or_id(incident_id: str) -> str:
        if incident_id != "latest":
            return incident_id
        ids = _incident_ids()
        return ids[-1] if ids else "latest"

    def _load_signal(incident_id: str):
        from codetrials.incident.store import load_incident_signal

        return load_incident_signal(root, incident_id)

    def _optional(call: Callable[[], object]) -> object | None:
        try:
            return call()
        except (OSError, ValueError):
            return None

    def _summary(incident_id: str) -> str:
        signal = _load_signal(incident_id)
        rows = (
            ("Incident", signal.incident_id),
            ("Status", signal.status),
            ("Severity", signal.severity),
            ("Signals", ", ".join(signal.signal_categories)),
            ("Services", ", ".join(signal.affected_service_categories)),
            ("Summary", signal.public_safe_summary),
        )
        table = "".join(
            f"<tr><th>{html_escape(label)}</th><td>{html_escape(value)}</td></tr>"
            for label, value in rows
        )
        return f"<table border='1' cellpadding='6'>{table}</table>"

    @_both("/incidents")
    def incidents_index() -> HTMLResponse:
        ids = _incident_ids()
        latest = ids[-1] if ids else "latest"
        links = (
            "<p>"
            "<a href='/app/incidents/list'>List</a> · "
            f"<a href='/app/incidents/{html_escape(latest)}'>Latest incident</a> · "
            "<a href='/app/incidents/metrics'>Metrics</a> · "
            "<a href='/app/incidents/readiness'>Readiness</a>"
            "</p>"
        )
        body = (
            "<p>AI Change Incident Forensics uses public-safe local artifacts only.</p>"
            f"{links}<p>Incidents: {len(ids)}</p>"
        )
        return _incident_page("Incidents", body)

    @_both("/incidents/list")
    def incidents_list() -> HTMLResponse:
        rows = "".join(
            f"<tr><td><a href='/app/incidents/{html_escape(incident_id)}'>"
            f"{html_escape(incident_id)}</a></td></tr>"
            for incident_id in _incident_ids()
        )
        return _incident_page(
            "Incident list",
            "<table border='1' cellpadding='6'><tr><th>Incident</th></tr>"
            f"{rows}</table>",
        )

    @_both("/incidents/metrics")
    def incidents_metrics() -> HTMLResponse:
        from codetrials.incident.metrics import compute_incident_metrics

        metrics = compute_incident_metrics(root)
        return _incident_page("Incident metrics", _json_pre(metrics.to_dict()))

    @_both("/incidents/readiness")
    def incidents_readiness() -> HTMLResponse:
        from codetrials.incident.store import status_summary

        return _incident_page("Incident readiness", _json_pre(status_summary(root)))

    @_both("/incidents/{incident_id}")
    def incident_detail(incident_id: str) -> HTMLResponse:
        selected = _latest_or_id(incident_id)
        signal = _load_signal(selected)
        links = " · ".join(
            f"<a href='/app/incidents/{html_escape(selected)}/{slug}'>{label}</a>"
            for slug, label in (
                ("timeline", "Timeline"),
                ("causal-graph", "Causal graph"),
                ("attribution", "Attribution"),
                ("recovery", "Recovery"),
                ("postmortem", "Postmortem"),
                ("followups", "Follow-ups"),
                ("proof", "Proof"),
            )
        )
        from codetrials.incident.intelligence import incident_preview_payload
        from codetrials.incident.store import (
            load_failure_classification,
            load_impact,
            load_policy_update_plan,
            load_release_linkage,
        )

        body = (
            _summary(selected)
            + f"<p>{links}</p>"
            + "<h2>Linked release</h2>"
            + _json_pre(_to_public_dict(_optional(lambda: load_release_linkage(root, selected))))
            + "<h2>Failure mode</h2>"
            + _json_pre(
                _to_public_dict(_optional(lambda: load_failure_classification(root, selected)))
            )
            + "<h2>Impact buckets</h2>"
            + _json_pre(_to_public_dict(_optional(lambda: load_impact(root, selected))))
            + "<h2>Policy update plan</h2>"
            + _json_pre(_to_public_dict(_optional(lambda: load_policy_update_plan(root, selected))))
            + "<h2>Intelligence contribution preview</h2>"
            + _json_pre(incident_preview_payload(root, selected))
            + "<h2>Limitations</h2>"
            + "<p>Public-safe dashboard view: no private code, event bodies, "
            "secrets, or customer data.</p>"
        )
        return _incident_page(f"Incident {signal.incident_id}", body)

    @_both("/incidents/{incident_id}/timeline")
    def incident_timeline(incident_id: str) -> HTMLResponse:
        from codetrials.incident.store import load_incident_timeline

        selected = _latest_or_id(incident_id)
        return _incident_page(
            "Incident timeline",
            _summary(selected)
            + _json_pre(_to_public_dict(_optional(lambda: load_incident_timeline(root, selected)))),
        )

    @_both("/incidents/{incident_id}/causal-graph")
    def incident_causal_graph(incident_id: str) -> HTMLResponse:
        from codetrials.incident.store import load_causal_graph

        selected = _latest_or_id(incident_id)
        return _incident_page(
            "Incident causal graph",
            _summary(selected)
            + _json_pre(_to_public_dict(_optional(lambda: load_causal_graph(root, selected)))),
        )

    @_both("/incidents/{incident_id}/attribution")
    def incident_attribution(incident_id: str) -> HTMLResponse:
        from codetrials.incident.store import load_attribution

        selected = _latest_or_id(incident_id)
        return _incident_page(
            "Incident attribution",
            _summary(selected)
            + _json_pre(_to_public_dict(_optional(lambda: load_attribution(root, selected)))),
        )

    @_both("/incidents/{incident_id}/recovery")
    def incident_recovery(incident_id: str) -> HTMLResponse:
        from codetrials.incident.store import load_recovery_plan, load_recovery_verification

        selected = _latest_or_id(incident_id)
        body = (
            _summary(selected)
            + "<h2>Recovery plan</h2>"
            + _json_pre(_to_public_dict(_optional(lambda: load_recovery_plan(root, selected))))
            + "<h2>Recovery verification</h2>"
            + _json_pre(
                _to_public_dict(_optional(lambda: load_recovery_verification(root, selected)))
            )
        )
        return _incident_page("Incident recovery", body)

    @_both("/incidents/{incident_id}/postmortem")
    def incident_postmortem(incident_id: str) -> HTMLResponse:
        from codetrials.incident.store import load_postmortem

        selected = _latest_or_id(incident_id)
        text = _optional(lambda: load_postmortem(root, selected))
        return _incident_page(
            "Incident postmortem",
            _summary(selected) + f"<pre>{html_escape(str(text or 'not available'))}</pre>",
        )

    @_both("/incidents/{incident_id}/followups")
    def incident_followups(incident_id: str) -> HTMLResponse:
        from codetrials.incident.store import load_followups

        selected = _latest_or_id(incident_id)
        return _incident_page(
            "Incident follow-ups",
            _summary(selected)
            + _json_pre(_to_public_dict(_optional(lambda: load_followups(root, selected)))),
        )

    @_both("/incidents/{incident_id}/proof")
    def incident_proof(incident_id: str) -> HTMLResponse:
        from codetrials.incident.proof import IncidentProof, verify_incident_proof
        from codetrials.incident.store import load_incident_proof

        selected = _latest_or_id(incident_id)
        proof = _optional(lambda: load_incident_proof(root, selected))
        verification = (
            verify_incident_proof(
                cast(IncidentProof, proof),
                repo_root=root,
                incident_id=selected,
            ).to_dict()
            if proof is not None
            else {"valid": False, "errors": ["proof unavailable"]}
        )
        body = (
            _summary(selected)
            + "<h2>Proof verification</h2>"
            + _json_pre(verification)
            + "<h2>Proof</h2>"
            + _json_pre(_to_public_dict(proof))
        )
        return _incident_page("Incident proof", body)


def _to_public_dict(value: object) -> object:
    if value is None:
        return {"available": False}
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return to_dict()
    return value


def html_escape(value: object) -> str:
    import html

    return html.escape(str(value))


def _register_agentops_routes(app: FastAPI, root: Path) -> None:
    """AgentOps Control Plane dashboard routes (public-safe inline HTML)."""

    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.agentops.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _page(title: str, body: str) -> HTMLResponse:
        return HTMLResponse(
            f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
            f"<body><h1>{title}</h1>{body}"
            "<p><a href='/app/agentops'>&larr; AgentOps Control Plane</a></p></body></html>"
        )

    def _latest(name: str) -> dict[str, object]:
        raw = load_latest(root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    def _items(name: str, key: str) -> list[dict[str, object]]:
        value = _latest(name).get(key, [])
        if not isinstance(value, list):
            return []
        return [cast("dict[str, object]", item) for item in cast("list[object]", value)]

    @_both("/agentops")
    def agentops_index() -> HTMLResponse:
        links = "".join(
            f"<li><a href='/app/agentops/{slug}'>{label}</a></li>"
            for slug, label in (
                ("tasks", "Tasks"), ("agents", "Agents"), ("benchmarks", "Benchmarks"),
                ("trust", "Trust model"), ("routing", "Routing"), ("shadow", "Shadow mode"),
                ("monitor", "Monitor"), ("interventions", "Interventions"),
                ("proofs", "Proofs"), ("metrics", "Metrics"), ("readiness", "Readiness"),
            )
        )
        return _page("AgentOps Control Plane",
                     f"<p>Local-first control layer for AI coding agents.</p><ul>{links}</ul>")

    @_both("/agentops/tasks")
    def agentops_tasks() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(t.get('task_id'))}</td>"
            f"<td>{html_escape(t.get('task_category'))}</td>"
            f"<td>{html_escape(t.get('guardrail_profile'))}</td></tr>"
            for t in _items("classified-tasks.json", "tasks")
        )
        return _page("AgentOps tasks", "<table border='1' cellpadding='6'><tr><th>Task</th>"
                     f"<th>Category</th><th>Guardrail</th></tr>{rows}</table>")

    @_both("/agentops/agents")
    def agentops_agents() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(a.get('agent_id'))}</td>"
            f"<td>{html_escape(a.get('provider'))}</td>"
            f"<td>{html_escape(a.get('execution_mode'))}</td></tr>"
            for a in _items("agents.json", "agents")
        )
        return _page("AgentOps agents", "<table border='1' cellpadding='6'><tr><th>Agent</th>"
                     f"<th>Provider</th><th>Mode</th></tr>{rows}</table>")

    @_both("/agentops/benchmarks")
    def agentops_benchmarks() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(r.get('agent_id'))}</td>"
            f"<td>{html_escape(r.get('task_category'))}</td>"
            f"<td>{html_escape(r.get('correctness_status'))}</td>"
            f"<td>{html_escape(r.get('risk_status'))}</td></tr>"
            for r in _items("benchmark-results.json", "results")
        )
        return _page("AgentOps benchmarks", "<table border='1' cellpadding='6'><tr><th>Agent</th>"
                     f"<th>Category</th><th>Correctness</th><th>Risk</th></tr>{rows}</table>")

    @_both("/agentops/trust")
    def agentops_trust() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(p.get('agent_id'))}</td>"
            f"<td>{html_escape(p.get('task_category'))}</td>"
            f"<td>{html_escape(p.get('trust_level'))}</td>"
            f"<td>{html_escape(p.get('confidence'))}</td></tr>"
            for p in _items("trust-model.json", "agent_profiles")
        )
        return _page("AgentOps trust model", "<table border='1' cellpadding='6'><tr><th>Agent</th>"
                     f"<th>Category</th><th>Trust</th><th>Confidence</th></tr>{rows}</table>")

    @_both("/agentops/routing")
    def agentops_routing() -> HTMLResponse:
        rd = _latest("routing-decision.json")
        return _page("AgentOps routing", "<ul>"
                     f"<li>Decision: {html_escape(rd.get('decision'))}</li>"
                     f"<li>Preferred: {html_escape(rd.get('preferred_agent'))}</li>"
                     f"<li>Fallback: {html_escape(rd.get('fallback_agent'))}</li>"
                     f"<li>Confidence: {html_escape(rd.get('confidence'))}</li></ul>")

    @_both("/agentops/shadow")
    def agentops_shadow() -> HTMLResponse:
        sd = _latest("shadow-decision.json")
        return _page("AgentOps shadow", "<ul>"
                     f"<li>Observed: {html_escape(sd.get('observed_agent'))}</li>"
                     f"<li>Recommended: {html_escape(sd.get('recommended_agent'))}</li>"
                     f"<li>Match: {html_escape(sd.get('decision_match'))}</li></ul>")

    @_both("/agentops/monitor")
    def agentops_monitor() -> HTMLResponse:
        mr = _latest("monitor-result.json")
        signals = mr.get("signals", [])
        signal_text = ", ".join(str(s) for s in cast("list[object]", signals)) \
            if isinstance(signals, list) else ""
        return _page("AgentOps monitor", "<ul>"
                     f"<li>Decision: {html_escape(mr.get('decision'))}</li>"
                     f"<li>Signals: {html_escape(signal_text)}</li>"
                     f"<li>Confidence: {html_escape(mr.get('confidence'))}</li></ul>")

    @_both("/agentops/interventions")
    def agentops_interventions() -> HTMLResponse:
        iv = _latest("intervention.json")
        return _page("AgentOps interventions", "<ul>"
                     f"<li>Action: {html_escape(iv.get('action'))}</li>"
                     f"<li>Requires confirmation: "
                     f"{html_escape(iv.get('requires_confirmation'))}</li></ul>")

    @_both("/agentops/proofs")
    def agentops_proofs() -> HTMLResponse:
        from codetrials.agentops.proof import proof_from_dict, verify_agentops_proof

        raw = _latest("agentops-proof.json")
        verified = verify_agentops_proof(proof_from_dict(raw)) if raw else False
        return _page("AgentOps proofs", "<ul>"
                     f"<li>Proof id: {html_escape(raw.get('proof_id'))}</li>"
                     f"<li>Decision: {html_escape(raw.get('decision'))}</li>"
                     f"<li>Verified: <strong>{verified}</strong></li></ul>")

    @_both("/agentops/metrics")
    def agentops_metrics() -> HTMLResponse:
        from codetrials.agentops.metrics import compute_metrics

        metrics = compute_metrics(root)
        rows = "".join(
            f"<tr><td>{html_escape(k)}</td><td>{html_escape(v)}</td></tr>"
            for k, v in metrics.items() if k not in {"by_category", "labels"}
        )
        return _page("AgentOps metrics", "<p>Demo/fixture data. No production metrics.</p>"
                     "<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>"
                     f"{rows}</table>")

    @_both("/agentops/readiness")
    def agentops_readiness() -> HTMLResponse:
        return _page("AgentOps readiness",
                     "<p>Run <code>codetrials v1.8 readiness</code> for the full checklist.</p>")


def _register_rollout_routes(app: FastAPI, root: Path) -> None:
    """AgentOps Rollout Intelligence dashboard routes (public-safe inline HTML)."""

    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.rollout.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _page(title: str, body: str) -> HTMLResponse:
        return HTMLResponse(
            f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
            f"<body><h1>{title}</h1>{body}"
            "<p><a href='/app/rollout'>&larr; Rollout Intelligence</a></p></body></html>"
        )

    def _latest(name: str) -> dict[str, object]:
        raw = load_latest(root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    def _items(name: str, key: str) -> list[dict[str, object]]:
        value = _latest(name).get(key, [])
        if not isinstance(value, list):
            return []
        return [cast("dict[str, object]", item) for item in cast("list[object]", value)]

    @_both("/rollout")
    def rollout_index() -> HTMLResponse:
        links = "".join(
            f"<li><a href='/app/rollout/{slug}'>{label}</a></li>"
            for slug, label in (
                ("census", "Agent census"), ("adoption", "Adoption"), ("retention", "Retention"),
                ("cost", "Cost"), ("value", "Value proxies"), ("review-burden", "Review burden"),
                ("risk", "Risk"), ("policy-compliance", "Policy compliance"),
                ("governance-gaps", "Governance gaps"), ("portfolio", "Portfolio"),
                ("simulations", "Simulations"), ("recommendations", "Recommendations"),
                ("delegation-matrix", "Delegation matrix"), ("proofs", "Proofs"),
                ("readiness", "Readiness"),
            )
        )
        return _page("AgentOps Rollout Intelligence",
                     "<p>Org-level rollout intelligence for AI coding agents. Aggregate buckets "
                     f"only; no individual is ranked.</p><ul>{links}</ul>")

    @_both("/rollout/census")
    def rollout_census() -> HTMLResponse:
        c = _latest("agent-census.json")
        return _page("Agent census", "<ul>"
                     f"<li>Agents active: {html_escape(c.get('agents_active_count_bucket'))}</li>"
                     f"<li>Repos: {html_escape(c.get('repos_with_agent_activity_bucket'))}</li>"
                     f"<li>Unknown activity: {html_escape(c.get('unknown_activity_bucket'))}</li>"
                     f"<li>Confidence: {html_escape(c.get('confidence'))}</li></ul>")

    @_both("/rollout/adoption")
    def rollout_adoption() -> HTMLResponse:
        a = _latest("adoption.json")
        return _page("Adoption", "<ul>"
                     f"<li>Stage: {html_escape(a.get('adoption_stage'))}</li>"
                     f"<li>First use: {html_escape(a.get('first_use_bucket'))}</li>"
                     f"<li>Active use: {html_escape(a.get('active_use_bucket'))}</li></ul>")

    @_both("/rollout/retention")
    def rollout_retention() -> HTMLResponse:
        r = _latest("retention.json")
        return _page("Retention", "<ul>"
                     f"<li>Overall cohort: {html_escape(r.get('overall_cohort'))}</li>"
                     f"<li>Repeat cohort: {html_escape(r.get('repeat_user_cohort_bucket'))}</li>"
                     "</ul>")

    @_both("/rollout/cost")
    def rollout_cost() -> HTMLResponse:
        c = _latest("cost-analysis.json")
        return _page("Cost", "<ul>"
                     f"<li>Overall (estimate): {html_escape(c.get('overall_cost_bucket'))}</li>"
                     f"<li>Unknown: {html_escape(c.get('unknown_cost_bucket'))}</li></ul>")

    @_both("/rollout/value")
    def rollout_value() -> HTMLResponse:
        v = _latest("value-proxies.json")
        return _page("Value proxies", "<ul>"
                     f"<li>Overall: {html_escape(v.get('overall_value_bucket'))}</li>"
                     f"<li>Safe delegation: {html_escape(v.get('safe_delegation_rate'))}</li></ul>")

    @_both("/rollout/review-burden")
    def rollout_review_burden() -> HTMLResponse:
        r = _latest("review-burden.json")
        return _page("Review burden", "<ul>"
                     f"<li>Overall: {html_escape(r.get('overall_burden_bucket'))}</li></ul>")

    @_both("/rollout/risk")
    def rollout_risk() -> HTMLResponse:
        r = _latest("risk-analysis.json")
        incident = html_escape(r.get("incident_linked_risk_bucket"))
        return _page("Rollout risk", "<ul>"
                     f"<li>Overall: {html_escape(r.get('overall_risk_bucket'))}</li>"
                     f"<li>Sensitive: {html_escape(r.get('sensitive_task_risk_bucket'))}</li>"
                     f"<li>Incident-linked: {incident}</li>"
                     "</ul>")

    @_both("/rollout/policy-compliance")
    def rollout_policy_compliance() -> HTMLResponse:
        c = _latest("policy-compliance.json")
        return _page("Policy compliance", "<ul>"
                     f"<li>Status: {html_escape(c.get('status'))}</li>"
                     f"<li>Rate: {html_escape(c.get('compliance_rate_bucket'))}</li></ul>")

    @_both("/rollout/governance-gaps")
    def rollout_governance_gaps() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(g.get('category'))}</td>"
            f"<td>{html_escape(g.get('severity'))}</td>"
            f"<td>{html_escape(g.get('recommended_action'))}</td></tr>"
            for g in _items("governance-gaps.json", "gaps")
        ) or "<tr><td colspan='3'>No gaps</td></tr>"
        return _page("Governance gaps", "<table border='1' cellpadding='6'><tr><th>Category</th>"
                     f"<th>Severity</th><th>Action</th></tr>{rows}</table>")

    @_both("/rollout/portfolio")
    def rollout_portfolio() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(r.get('agent_category'))}</td>"
            f"<td>{html_escape(r.get('task_category'))}</td>"
            f"<td>{html_escape(r.get('decision'))}</td>"
            f"<td>{html_escape(r.get('confidence'))}</td></tr>"
            for r in _items("portfolio-recommendation.json", "recommendations")
        ) or "<tr><td colspan='4'>No recommendations</td></tr>"
        return _page("Portfolio", "<table border='1' cellpadding='6'><tr><th>Agent</th>"
                     f"<th>Category</th><th>Decision</th><th>Confidence</th></tr>{rows}</table>")

    @_both("/rollout/simulations")
    def rollout_simulations() -> HTMLResponse:
        s = _latest("rollout-simulation.json")
        return _page("Rollout simulation", "<ul>"
                     f"<li>Action: {html_escape(s.get('action'))}</li>"
                     f"<li>Expected risk: {html_escape(s.get('expected_risk_bucket'))}</li>"
                     f"<li>Expected cost: {html_escape(s.get('expected_cost_bucket'))}</li></ul>")

    @_both("/rollout/recommendations")
    def rollout_recommendations() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(r.get('category'))}</td>"
            f"<td>{html_escape(r.get('agent_category'))}</td>"
            f"<td>{html_escape(r.get('task_category'))}</td></tr>"
            for r in _items("rollout-recommendations.json", "recommendations")
        ) or "<tr><td colspan='3'>No recommendations</td></tr>"
        return _page("Recommendations", "<table border='1' cellpadding='6'><tr><th>Category</th>"
                     f"<th>Agent</th><th>Task</th></tr>{rows}</table>")

    @_both("/rollout/delegation-matrix")
    def rollout_delegation_matrix() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(r.get('task_category'))}</td>"
            f"<td>{html_escape(r.get('recommended_agent'))}</td>"
            f"<td>{html_escape(r.get('allowed_autonomy_level'))}</td></tr>"
            for r in _items("delegation-matrix.json", "rows")
        ) or "<tr><td colspan='3'>No matrix</td></tr>"
        return _page("Delegation matrix", "<table border='1' cellpadding='6'><tr><th>Task</th>"
                     f"<th>Recommended</th><th>Autonomy</th></tr>{rows}</table>")

    @_both("/rollout/proofs")
    def rollout_proofs() -> HTMLResponse:
        p = _latest("rollout-proof.json")
        return _page("Rollout proofs", "<ul>"
                     f"<li>Proof id: {html_escape(p.get('proof_id'))}</li>"
                     f"<li>Decision: {html_escape(p.get('decision'))}</li></ul>")

    @_both("/rollout/readiness")
    def rollout_readiness() -> HTMLResponse:
        return _page("Rollout readiness",
                     "<p>Run <code>codetrials v1.9 readiness</code> for the full checklist.</p>")


def _register_workgraph_routes(app: FastAPI, root: Path) -> None:
    """Agentic WorkGraph dashboard routes (public-safe inline HTML)."""

    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.workgraph.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _page(title: str, body: str) -> HTMLResponse:
        return HTMLResponse(
            f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
            f"<body><h1>{title}</h1>{body}"
            "<p><a href='/app/workgraph'>&larr; WorkGraph</a></p></body></html>"
        )

    def _latest(name: str) -> dict[str, object]:
        raw = load_latest(root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    def _items(name: str, key: str) -> list[dict[str, object]]:
        value = _latest(name).get(key, [])
        if not isinstance(value, list):
            return []
        return [cast("dict[str, object]", item) for item in cast("list[object]", value)]

    @_both("/workgraph")
    def workgraph_index() -> HTMLResponse:
        links = "".join(
            f"<li><a href='/app/workgraph/{slug}'>{label}</a></li>"
            for slug, label in (
                ("requirements", "Requirements"), ("graphs", "Graphs"),
                ("simulation", "Simulation"), ("routing", "Routing"),
                ("execution", "Execution"), ("verification", "Verification"),
                ("integration", "Integration"), ("release-gate", "Release gate"),
                ("proofs", "Proofs"), ("playbooks", "Playbooks"), ("metrics", "Metrics"),
                ("readiness", "Readiness"),
            )
        )
        return _page("Agentic WorkGraph",
                     "<p>Verified, policy-governed multi-agent execution graphs. Buckets and "
                     f"decisions only.</p><ul>{links}</ul>")

    @_both("/workgraph/requirements")
    def workgraph_requirements() -> HTMLResponse:
        r = _latest("requirement.json")
        return _page("Requirement", "<ul>"
                     f"<li>Objective: {html_escape(r.get('objective_category'))}</li>"
                     f"<li>Risk domain: {html_escape(r.get('risk_domain'))}</li>"
                     f"<li>Complexity: {html_escape(r.get('complexity_bucket'))}</li></ul>")

    @_both("/workgraph/graphs")
    def workgraph_graphs() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(n.get('node_id'))}</td>"
            f"<td>{html_escape(n.get('node_type'))}</td>"
            f"<td>{html_escape(n.get('guardrail_profile'))}</td>"
            f"<td>{html_escape(n.get('status'))}</td></tr>"
            for n in _items("workgraph.json", "nodes")
        ) or "<tr><td colspan='4'>No graph</td></tr>"
        return _page("WorkGraph", "<table border='1' cellpadding='6'><tr><th>Node</th>"
                     f"<th>Type</th><th>Guardrail</th><th>Status</th></tr>{rows}</table>")

    @_both("/workgraph/simulation")
    def workgraph_simulation() -> HTMLResponse:
        s = _latest("simulation.json")
        review = html_escape(s.get("estimated_review_burden_bucket"))
        return _page("Simulation", "<ul>"
                     f"<li>Cost: {html_escape(s.get('estimated_cost_bucket'))}</li>"
                     f"<li>Risk: {html_escape(s.get('estimated_risk_bucket'))}</li>"
                     f"<li>Review burden: {review}</li>"
                     "</ul>")

    @_both("/workgraph/routing")
    def workgraph_routing() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(r.get('node_id'))}</td>"
            f"<td>{html_escape(r.get('preferred_agent'))}</td>"
            f"<td>{html_escape(r.get('fallback_agent'))}</td>"
            f"<td>{html_escape(r.get('human_required'))}</td></tr>"
            for r in _items("node-routing.json", "routes")
        ) or "<tr><td colspan='4'>No routing</td></tr>"
        return _page("Routing", "<table border='1' cellpadding='6'><tr><th>Node</th>"
                     f"<th>Preferred</th><th>Fallback</th><th>Human</th></tr>{rows}</table>")

    @_both("/workgraph/execution")
    def workgraph_execution() -> HTMLResponse:
        e = _latest("execution-plan.json")
        levels = e.get("levels", [])
        count = len(cast("list[object]", levels)) if isinstance(levels, list) else 0
        return _page("Execution plan", "<ul>"
                     f"<li>Levels: {count}</li>"
                     f"<li>Max concurrency: {html_escape(e.get('max_concurrency'))}</li></ul>")

    @_both("/workgraph/verification")
    def workgraph_verification() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(n.get('node_id'))}</td>"
            f"<td>{html_escape(n.get('status'))}</td></tr>"
            for n in _items("node-verification.json", "node_verifications")
        ) or "<tr><td colspan='2'>No verification</td></tr>"
        return _page("Verification", "<table border='1' cellpadding='6'><tr><th>Node</th>"
                     f"<th>Status</th></tr>{rows}</table>")

    @_both("/workgraph/integration")
    def workgraph_integration() -> HTMLResponse:
        i = _latest("integration-verification.json")
        return _page("Integration", "<ul>"
                     f"<li>Status: {html_escape(i.get('integration_status'))}</li></ul>")

    @_both("/workgraph/release-gate")
    def workgraph_release_gate() -> HTMLResponse:
        g = _latest("release-gate.json")
        return _page("Release gate", "<ul>"
                     f"<li>Decision: {html_escape(g.get('decision'))}</li>"
                     f"<li>Risk: {html_escape(g.get('release_risk_bucket'))}</li></ul>")

    @_both("/workgraph/proofs")
    def workgraph_proofs() -> HTMLResponse:
        p = _latest("workgraph-proof.json")
        return _page("Proofs", "<ul>"
                     f"<li>Proof id: {html_escape(p.get('proof_id'))}</li>"
                     f"<li>Decision: {html_escape(p.get('decision'))}</li></ul>")

    @_both("/workgraph/playbooks")
    def workgraph_playbooks() -> HTMLResponse:
        return _page("Playbooks",
                     "<p>Run <code>codetrials workgraph playbook compile latest</code> to compile "
                     "a verified playbook.</p>")

    @_both("/workgraph/metrics")
    def workgraph_metrics() -> HTMLResponse:
        return _page("Metrics",
                     "<p>Run <code>codetrials workgraph metrics</code> (demo/estimate data).</p>")

    @_both("/workgraph/readiness")
    def workgraph_readiness() -> HTMLResponse:
        return _page("Readiness",
                     "<p>Run <code>codetrials v2.0 readiness</code> for the full checklist.</p>")


def _register_skillchain_routes(app: FastAPI, root: Path) -> None:
    """Verified Agent Skillchain dashboard routes (public-safe inline HTML)."""

    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.skillchain.store import list_records, load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _page(title: str, body: str) -> HTMLResponse:
        return HTMLResponse(
            f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
            f"<body><h1>{title}</h1>{body}"
            "<p><a href='/app/skillchain'>&larr; Skillchain</a></p></body></html>"
        )

    def _latest(name: str) -> dict[str, object]:
        raw = load_latest(root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    def _records(kind: str) -> list[dict[str, object]]:
        return [cast("dict[str, object]", r) for r in list_records(root, kind)
                if isinstance(r, dict)]

    @_both("/skillchain")
    def skillchain_index() -> HTMLResponse:
        links = "".join(
            f"<li><a href='/app/skillchain/{slug}'>{label}</a></li>"
            for slug, label in (
                ("packages", "Packages"), ("registry", "Registry"),
                ("conformance", "Conformance"), ("permissions", "Permissions"),
                ("sbom", "Skill-BOM"), ("scans", "Scans"),
                ("compatibility", "Compatibility"), ("sandbox", "Sandbox"),
                ("installs", "Installs"), ("advisories", "Advisories"),
                ("revocations", "Revocations"), ("proofs", "Proofs"),
                ("metrics", "Metrics"), ("readiness", "Readiness"),
            )
        )
        return _page("Verified Agent Skillchain",
                     "<p>Safely package, sign, install, and reuse skills/playbooks. Statuses, "
                     f"buckets, and decisions only.</p><ul>{links}</ul>")

    @_both("/skillchain/packages")
    def skillchain_packages() -> HTMLResponse:
        m = _latest("package-manifest.json")
        packages = _records("packages")
        rows = "".join(
            f"<tr><td>{html_escape(p.get('name'))}</td>"
            f"<td>{html_escape(p.get('version'))}</td>"
            f"<td>{html_escape(p.get('package_type'))}</td></tr>"
            for p in packages
        ) or (f"<tr><td>{html_escape(m.get('name'))}</td>"
              f"<td>{html_escape(m.get('version'))}</td>"
              f"<td>{html_escape(m.get('package_type'))}</td></tr>"
              if m else "<tr><td colspan='3'>No packages</td></tr>")
        return _page("Packages", "<table border='1' cellpadding='6'><tr><th>Name</th>"
                     f"<th>Version</th><th>Type</th></tr>{rows}</table>")

    @_both("/skillchain/registry")
    def skillchain_registry() -> HTMLResponse:
        return _page("Registry",
                     "<p>Run <code>codetrials skillchain registry list</code> to view the local "
                     "private registry.</p>")

    @_both("/skillchain/conformance")
    def skillchain_conformance() -> HTMLResponse:
        c = _latest("conformance.json")
        return _page("Conformance", "<ul>"
                     f"<li>Status: {html_escape(c.get('status'))}</li></ul>")

    @_both("/skillchain/permissions")
    def skillchain_permissions() -> HTMLResponse:
        p = _latest("permissions.json")
        return _page("Permissions", "<ul>"
                     f"<li>Highest risk: {html_escape(p.get('highest_risk_bucket'))}</li>"
                     f"<li>Requires approval: {html_escape(p.get('requires_approval'))}</li></ul>")

    @_both("/skillchain/sbom")
    def skillchain_sbom() -> HTMLResponse:
        b = _latest("skill-bom.json")
        components = b.get("component_hashes", {})
        count = len(cast("dict[str, object]", components)) if isinstance(components, dict) else 0
        return _page("Skill-BOM", f"<ul><li>Components: {count}</li></ul>")

    @_both("/skillchain/scans")
    def skillchain_scans() -> HTMLResponse:
        s = _latest("scan-result.json")
        return _page("Scans", "<ul>"
                     f"<li>Status: {html_escape(s.get('status'))}</li>"
                     f"<li>Highest severity: {html_escape(s.get('highest_severity'))}</li></ul>")

    @_both("/skillchain/compatibility")
    def skillchain_compatibility() -> HTMLResponse:
        c = _latest("compatibility.json")
        return _page("Compatibility", "<ul>"
                     f"<li>Bucket: {html_escape(c.get('compatibility_bucket'))}</li></ul>")

    @_both("/skillchain/sandbox")
    def skillchain_sandbox() -> HTMLResponse:
        s = _latest("sandbox-validation.json")
        return _page("Sandbox", "<ul>"
                     f"<li>Status: {html_escape(s.get('status'))}</li></ul>")

    @_both("/skillchain/installs")
    def skillchain_installs() -> HTMLResponse:
        p = _latest("install-plan.json")
        return _page("Installs", "<ul>"
                     f"<li>Decision: {html_escape(p.get('decision'))}</li>"
                     f"<li>Compatibility: {html_escape(p.get('compatibility_bucket'))}</li></ul>")

    @_both("/skillchain/advisories")
    def skillchain_advisories() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(a.get('package_name'))}</td>"
            f"<td>{html_escape(a.get('severity'))}</td>"
            f"<td>{html_escape(a.get('status'))}</td></tr>"
            for a in _records("advisories")
        ) or "<tr><td colspan='3'>No advisories</td></tr>"
        return _page("Advisories", "<table border='1' cellpadding='6'><tr><th>Package</th>"
                     f"<th>Severity</th><th>Status</th></tr>{rows}</table>")

    @_both("/skillchain/revocations")
    def skillchain_revocations() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(r.get('package_name'))}</td>"
            f"<td>{html_escape(r.get('version'))}</td></tr>"
            for r in _records("revocations")
        ) or "<tr><td colspan='2'>No revocations</td></tr>"
        return _page("Revocations", "<table border='1' cellpadding='6'><tr><th>Package</th>"
                     f"<th>Version</th></tr>{rows}</table>")

    @_both("/skillchain/proofs")
    def skillchain_proofs() -> HTMLResponse:
        p = _latest("install-proof.json")
        return _page("Proofs", "<ul>"
                     f"<li>Proof id: {html_escape(p.get('proof_id'))}</li>"
                     f"<li>Decision: {html_escape(p.get('decision'))}</li></ul>")

    @_both("/skillchain/metrics")
    def skillchain_metrics() -> HTMLResponse:
        return _page("Metrics",
                     "<p>Run <code>codetrials skillchain metrics</code> (demo/estimate data).</p>")

    @_both("/skillchain/readiness")
    def skillchain_readiness() -> HTMLResponse:
        return _page("Readiness",
                     "<p>Run <code>codetrials v2.1 readiness</code> for the full checklist.</p>")


def _register_gateway_routes(app: FastAPI, root: Path) -> None:
    """Agent Access Gateway dashboard routes (public-safe inline HTML)."""

    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.gateway.store import list_records, load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _page(title: str, body: str) -> HTMLResponse:
        return HTMLResponse(
            f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
            f"<body><h1>{title}</h1>{body}"
            "<p><a href='/app/gateway'>&larr; Gateway</a></p></body></html>"
        )

    def _latest(name: str) -> dict[str, object]:
        raw = load_latest(root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    def _records(kind: str) -> list[dict[str, object]]:
        return [cast("dict[str, object]", r) for r in list_records(root, kind)
                if isinstance(r, dict)]

    @_both("/gateway")
    def gateway_index() -> HTMLResponse:
        links = "".join(
            f"<li><a href='/app/gateway/{slug}'>{label}</a></li>"
            for slug, label in (
                ("agents", "Agents"), ("tools", "Tools"), ("servers", "Servers"),
                ("inventory", "Inventory"), ("attestations", "Attestations"),
                ("permissions", "Permissions"), ("policies", "Policies"),
                ("credentials", "Credentials"), ("calls", "Calls"),
                ("dataflows", "Dataflows"), ("approvals", "Approvals"),
                ("quarantines", "Quarantines"), ("sessions", "Sessions"),
                ("proofs", "Proofs"), ("metrics", "Metrics"), ("readiness", "Readiness"),
            )
        )
        return _page("Agent Access Gateway",
                     "<p>Control live AI-agent access to tools, credentials, and data. Categories, "
                     f"labels, and decisions only.</p><ul>{links}</ul>")

    @_both("/gateway/agents")
    def gateway_agents() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(a.get('provider'))}</td>"
            f"<td>{html_escape(a.get('trust_level'))}</td>"
            f"<td>{html_escape(a.get('status'))}</td></tr>"
            for a in _records("agents")
        ) or "<tr><td colspan='3'>No agents</td></tr>"
        return _page("Agents", "<table border='1' cellpadding='6'><tr><th>Provider</th>"
                     f"<th>Trust</th><th>Status</th></tr>{rows}</table>")

    @_both("/gateway/tools")
    def gateway_tools() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(t.get('tool_category'))}</td>"
            f"<td>{html_escape(t.get('auth_mode'))}</td>"
            f"<td>{html_escape(t.get('signature_status'))}</td>"
            f"<td>{html_escape(t.get('risk_bucket'))}</td></tr>"
            for t in _records("tools")
        ) or "<tr><td colspan='4'>No tools</td></tr>"
        return _page("Tools", "<table border='1' cellpadding='6'><tr><th>Category</th>"
                     f"<th>Auth</th><th>Signature</th><th>Risk</th></tr>{rows}</table>")

    @_both("/gateway/servers")
    def gateway_servers() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(s.get('server_category'))}</td>"
            f"<td>{html_escape(s.get('auth_mode'))}</td></tr>"
            for s in _records("servers")
        ) or "<tr><td colspan='2'>No servers</td></tr>"
        return _page("Servers", "<table border='1' cellpadding='6'><tr><th>Category</th>"
                     f"<th>Auth</th></tr>{rows}</table>")

    @_both("/gateway/inventory")
    def gateway_inventory() -> HTMLResponse:
        i = _latest("inventory.json")
        return _page("Inventory", "<ul>"
                     f"<li>Tools: {html_escape(i.get('tool_count', 0))}</li>"
                     f"<li>Servers: {html_escape(i.get('server_count', 0))}</li></ul>")

    @_both("/gateway/attestations")
    def gateway_attestations() -> HTMLResponse:
        a = _latest("attestations.json")
        return _page("Attestations", "<ul>"
                     f"<li>Subject: {html_escape(a.get('subject_type'))}</li>"
                     f"<li>Status: {html_escape(a.get('verification_status'))}</li></ul>")

    @_both("/gateway/permissions")
    def gateway_permissions() -> HTMLResponse:
        p = _latest("permissions.json")
        return _page("Permissions", "<ul>"
                     f"<li>Highest risk: {html_escape(p.get('highest_risk_bucket'))}</li>"
                     f"<li>Requires approval: {html_escape(p.get('requires_approval'))}</li></ul>")

    @_both("/gateway/policies")
    def gateway_policies() -> HTMLResponse:
        return _page("Policies",
                     "<p>Run <code>codetrials gateway policy init</code> to generate a policy.</p>")

    @_both("/gateway/credentials")
    def gateway_credentials() -> HTMLResponse:
        c = _latest("credential-lease.json")
        return _page("Credentials", "<ul>"
                     f"<li>Status: {html_escape(c.get('status'))}</li>"
                     f"<li>TTL: {html_escape(c.get('ttl_bucket'))}</li></ul>")

    @_both("/gateway/calls")
    def gateway_calls() -> HTMLResponse:
        d = _latest("call-decision.json")
        return _page("Calls", "<ul>"
                     f"<li>Permission: {html_escape(d.get('permission_category'))}</li>"
                     f"<li>Input label: {html_escape(d.get('input_label'))}</li>"
                     f"<li>Decision: {html_escape(d.get('decision'))}</li></ul>")

    @_both("/gateway/dataflows")
    def gateway_dataflows() -> HTMLResponse:
        d = _latest("dataflow.json")
        return _page("Dataflows", "<ul>"
                     f"<li>Decision: {html_escape(d.get('decision'))}</li></ul>")

    @_both("/gateway/approvals")
    def gateway_approvals() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(a.get('permission_category'))}</td>"
            f"<td>{html_escape(a.get('risk_bucket'))}</td>"
            f"<td>{html_escape(a.get('status'))}</td></tr>"
            for a in _records("approvals")
        ) or "<tr><td colspan='3'>No approvals</td></tr>"
        return _page("Approvals", "<table border='1' cellpadding='6'><tr><th>Permission</th>"
                     f"<th>Risk</th><th>Status</th></tr>{rows}</table>")

    @_both("/gateway/quarantines")
    def gateway_quarantines() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(q.get('subject_type'))}</td>"
            f"<td>{html_escape(q.get('reason_code'))}</td>"
            f"<td>{html_escape(q.get('status'))}</td></tr>"
            for q in _records("quarantines")
        ) or "<tr><td colspan='3'>No quarantines</td></tr>"
        return _page("Quarantines", "<table border='1' cellpadding='6'><tr><th>Subject</th>"
                     f"<th>Reason</th><th>Status</th></tr>{rows}</table>")

    @_both("/gateway/sessions")
    def gateway_sessions() -> HTMLResponse:
        rows = "".join(
            f"<tr><td>{html_escape(s.get('risk_bucket'))}</td>"
            f"<td>{html_escape(s.get('status', s.get('event_count')))}</td></tr>"
            for s in _records("sessions")
        ) or "<tr><td colspan='2'>No sessions</td></tr>"
        return _page("Sessions", "<table border='1' cellpadding='6'><tr><th>Risk</th>"
                     f"<th>State</th></tr>{rows}</table>")

    @_both("/gateway/proofs")
    def gateway_proofs() -> HTMLResponse:
        p = _latest("gateway-proof.json")
        return _page("Proofs", "<ul>"
                     f"<li>Proof id: {html_escape(p.get('proof_id'))}</li>"
                     f"<li>Decision: {html_escape(p.get('decision'))}</li></ul>")

    @_both("/gateway/metrics")
    def gateway_metrics() -> HTMLResponse:
        return _page("Metrics",
                     "<p>Run <code>codetrials gateway metrics</code> (demo/estimate data).</p>")

    @_both("/gateway/readiness")
    def gateway_readiness() -> HTMLResponse:
        return _page("Readiness",
                     "<p>Run <code>codetrials v2.2 readiness</code> for the full checklist.</p>")


def _adr_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}</title>"
        f"</head><body><h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/adr'>&larr; Agent Detection &amp; Response</a></p></body></html>"
    )


def _register_adr_routes(app: FastAPI, root: Path) -> None:
    """Agent Detection & Response dashboard routes (public-safe inline HTML)."""

    import html as _html
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.adr.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _pre(name: str) -> str:
        value = load_latest(root, name)
        if value is None:
            return f"<p><em>No {_html.escape(name)} yet.</em></p>"
        rendered = value if isinstance(value, str) else _json.dumps(value, indent=2)
        return f"<pre>{_html.escape(rendered)}</pre>"

    def _dict(name: str) -> dict[str, object]:
        value = load_latest(root, name)
        return cast("dict[str, object]", value) if isinstance(value, dict) else {}

    @_both("/adr")
    def adr_index() -> HTMLResponse:
        links = [
            ("telemetry", "Telemetry"), ("sessions", "Sessions"), ("detections", "Detections"),
            ("incidents", "Incidents"), ("correlation", "Correlation"), ("risk", "Risk"),
            ("investigation", "Investigation"), ("response", "Response"), ("exports", "Exports"),
            ("proofs", "Proofs"), ("reports", "Reports"), ("metrics", "Metrics"),
            ("readiness", "Readiness"),
        ]
        nav = " · ".join(f"<a href='/app/adr/{slug}'>{label}</a>" for slug, label in links)
        body = ("<p>Detect, investigate, and respond to risky AI coding-agent sessions across "
                "GitHub, MCP, CI, secrets, skills, WorkGraphs, and gateway events.</p>"
                f"<p>{nav}</p>")
        return _adr_page("Agent Detection & Response", body)

    @_both("/adr/telemetry")
    def adr_telemetry() -> HTMLResponse:
        return _adr_page("Telemetry", _pre("telemetry-manifest.json"))

    @_both("/adr/sessions")
    def adr_sessions() -> HTMLResponse:
        bundle = _dict("agent-sessions.json")
        sessions = cast("list[dict[str, object]]", bundle.get("sessions", []) or [])
        rows = "".join(
            "<tr>"
            f"<td>{_html.escape(str(s.get('public_safe_summary', '')).split(':', 1)[0])}</td>"
            f"<td>{_html.escape(str(s.get('agent_category')))}</td>"
            f"<td>{_html.escape(str(s.get('risk_domain')))}</td>"
            f"<td>{len(cast('list[object]', s.get('signals', []) or []))}</td>"
            "</tr>"
            for s in sessions)
        table = (
            "<table border='1' cellpadding='6'><tr><th>Session</th><th>Agent</th>"
            f"<th>Risk domain</th><th>Signals</th></tr>{rows}</table>"
            if rows else "<p><em>No sessions yet.</em></p>")
        return _adr_page("Agent sessions", table)

    @_both("/adr/sessions/{session_id}")
    def adr_session(session_id: str) -> HTMLResponse:
        from codetrials.adr.sessions import find_session

        bundle = _dict("agent-sessions.json")
        sessions = cast("list[dict[str, object]]", bundle.get("sessions", []) or [])
        session = find_session(sessions, session_id)
        if session is None:
            return _adr_page("Session", "<p><em>Session not found.</em></p>")
        return _adr_page("Session", f"<pre>{_html.escape(_json.dumps(session, indent=2))}</pre>")

    @_both("/adr/detections")
    def adr_detections() -> HTMLResponse:
        from codetrials.adr.detections import catalog

        rows = "".join(
            f"<tr><td>{_html.escape(s.name)}</td>"
            f"<td>{_html.escape(s.detection_category)}</td>"
            f"<td>{_html.escape(s.severity)}</td></tr>"
            for s in catalog())
        return _adr_page(
            "Detections",
            "<table border='1' cellpadding='6'><tr><th>Name</th><th>Category</th>"
            f"<th>Severity</th></tr>{rows}</table>")

    @_both("/adr/incidents")
    def adr_incidents() -> HTMLResponse:
        return _adr_page("Incidents", _pre("adr-incidents.json"))

    @_both("/adr/incidents/{incident_id}")
    def adr_incident(incident_id: str) -> HTMLResponse:
        from codetrials.adr.incidents import find_incident

        incidents = cast(
            "list[dict[str, object]]", _dict("adr-incidents.json").get("incidents", []) or [])
        incident = find_incident(incidents, incident_id)
        if incident is None:
            return _adr_page("Incident", "<p><em>Incident not found.</em></p>")
        return _adr_page("Incident", f"<pre>{_html.escape(_json.dumps(incident, indent=2))}</pre>")

    @_both("/adr/correlation")
    def adr_correlation() -> HTMLResponse:
        return _adr_page("Correlation graph", _pre("correlation-graph.json"))

    @_both("/adr/risk")
    def adr_risk() -> HTMLResponse:
        return _adr_page("Risk score", _pre("risk-score.json"))

    @_both("/adr/investigation")
    def adr_investigation() -> HTMLResponse:
        return _adr_page("Investigation timeline", _pre("investigation-timeline.json"))

    @_both("/adr/response")
    def adr_response() -> HTMLResponse:
        return _adr_page("Response plan", _pre("response-plan.json"))

    @_both("/adr/exports")
    def adr_exports() -> HTMLResponse:
        return _adr_page(
            "Exports",
            "<p>Run <code>codetrials adr export alert latest --format sigma</code> for SOC/SIEM "
            "exports (generic-json, splunk-hec, elastic, sigma, markdown).</p>")

    @_both("/adr/proofs")
    def adr_proofs() -> HTMLResponse:
        proof = _dict("adr-proof.json")
        body = ("<ul>"
                f"<li>Proof id: {_html.escape(str(proof.get('proof_id')))}</li>"
                f"<li>Incident state: {_html.escape(str(proof.get('incident_state')))}</li>"
                "</ul>") if proof else "<p><em>No proof yet.</em></p>"
        return _adr_page("Proofs", body)

    @_both("/adr/reports")
    def adr_reports() -> HTMLResponse:
        return _adr_page(
            "Reports",
            "<p>Run <code>codetrials adr report latest --out adr-report.html</code>.</p>")

    @_both("/adr/metrics")
    def adr_metrics() -> HTMLResponse:
        return _adr_page(
            "Metrics",
            "<p>Run <code>codetrials adr metrics</code> (local demo data only).</p>")

    @_both("/adr/readiness")
    def adr_readiness() -> HTMLResponse:
        return _adr_page(
            "Readiness",
            "<p>Run <code>codetrials v2.5 readiness</code> for the full checklist.</p>")


def _trust_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}</title>"
        f"</head><body><h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/trust'>&larr; Agent Trust Center</a></p></body></html>"
    )


def _register_trust_routes(app: FastAPI, root: Path) -> None:
    """Agent Trust Center dashboard routes (public-safe inline HTML)."""

    import html as _html
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.trust.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _pre(name: str) -> str:
        value = load_latest(root, name)
        if value is None:
            return f"<p><em>No {_html.escape(name)} yet.</em></p>"
        rendered = value if isinstance(value, str) else _json.dumps(value, indent=2)
        return f"<pre>{_html.escape(rendered)}</pre>"

    def _dict(name: str) -> dict[str, object]:
        value = load_latest(root, name)
        return cast("dict[str, object]", value) if isinstance(value, dict) else {}

    @_both("/trust")
    def trust_index() -> HTMLResponse:
        links = [
            ("evidence", "Evidence"), ("inventory", "Inventory"), ("controls", "Controls"),
            ("frameworks", "Frameworks"), ("score", "Score"), ("gaps", "Gaps"),
            ("roadmap", "Roadmap"), ("questionnaires", "Questionnaires"),
            ("trust-center", "Trust Center"), ("audit-package", "Audit package"),
            ("exceptions", "Exceptions"), ("proofs", "Proofs"), ("reports", "Reports"),
            ("metrics", "Metrics"), ("readiness", "Readiness"),
        ]
        nav = " · ".join(f"<a href='/app/trust/{slug}'>{label}</a>" for slug, label in links)
        body = ("<p>Index evidence, map frameworks, score trust posture, and package governance "
                "proof. Not a certification or compliance claim.</p>"
                f"<p>{nav}</p>")
        return _trust_page("Agent Trust Center", body)

    @_both("/trust/evidence")
    def trust_evidence() -> HTMLResponse:
        return _trust_page("Evidence index", _pre("evidence-index.json"))

    @_both("/trust/inventory")
    def trust_inventory() -> HTMLResponse:
        inv = _dict("governance-inventory.json")
        items = cast("list[dict[str, object]]", inv.get("items", []) or [])
        rows = "".join(
            f"<tr><td>{_html.escape(str(i.get('category')))}</td>"
            f"<td>{'yes' if i.get('present') else 'no'}</td>"
            f"<td>{_html.escape(str(i.get('coverage_bucket')))}</td></tr>"
            for i in items)
        table = (
            "<table border='1' cellpadding='6'><tr><th>Category</th><th>Present</th>"
            f"<th>Coverage</th></tr>{rows}</table>"
            if rows else "<p><em>No inventory yet.</em></p>")
        return _trust_page("Governance inventory", table)

    @_both("/trust/controls")
    def trust_controls() -> HTMLResponse:
        return _trust_page("Control evaluation", _pre("control-evaluation.json"))

    @_both("/trust/frameworks")
    def trust_frameworks() -> HTMLResponse:
        return _trust_page("Framework mapping", _pre("framework-map.json"))

    @_both("/trust/score")
    def trust_score_page() -> HTMLResponse:
        return _trust_page("Trust score", _pre("trust-score.json"))

    @_both("/trust/gaps")
    def trust_gaps() -> HTMLResponse:
        return _trust_page("Governance gaps", _pre("gap-analysis.json"))

    @_both("/trust/roadmap")
    def trust_roadmap() -> HTMLResponse:
        return _trust_page("Remediation roadmap", _pre("governance-roadmap.json"))

    @_both("/trust/questionnaires")
    def trust_questionnaires() -> HTMLResponse:
        return _trust_page("Questionnaires", _pre("questionnaire.json"))

    @_both("/trust/trust-center")
    def trust_center() -> HTMLResponse:
        value = load_latest(root, "trust-center.html")
        if isinstance(value, str):
            return HTMLResponse(value)
        return _trust_page("Trust Center", "<p><em>No Trust Center yet.</em></p>")

    @_both("/trust/audit-package")
    def trust_audit() -> HTMLResponse:
        return _trust_page(
            "Audit package",
            "<p>Run <code>codetrials trust audit-package --out audit-package/</code>.</p>")

    @_both("/trust/exceptions")
    def trust_exceptions() -> HTMLResponse:
        return _trust_page(
            "Exceptions",
            "<p>Run <code>codetrials trust exceptions list</code>.</p>")

    @_both("/trust/proofs")
    def trust_proofs() -> HTMLResponse:
        proof = _dict("trust-proof.json")
        body = ("<ul>"
                f"<li>Proof id: {_html.escape(str(proof.get('proof_id')))}</li>"
                f"<li>State: {_html.escape(str(proof.get('trust_state')))}</li>"
                "</ul>") if proof else "<p><em>No proof yet.</em></p>"
        return _trust_page("Proofs", body)

    @_both("/trust/reports")
    def trust_reports() -> HTMLResponse:
        return _trust_page(
            "Reports",
            "<p>Run <code>codetrials trust report --out agent-trust-report.html</code>.</p>")

    @_both("/trust/metrics")
    def trust_metrics() -> HTMLResponse:
        return _trust_page(
            "Metrics",
            "<p>Run <code>codetrials trust metrics</code> (local demo data only).</p>")

    @_both("/trust/readiness")
    def trust_readiness() -> HTMLResponse:
        return _trust_page(
            "Readiness",
            "<p>Run <code>codetrials v2.6 readiness</code> for the full checklist.</p>")


def _pilot_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}</title>"
        f"</head><body><h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/pilot'>&larr; Production Pilot Runtime</a></p></body></html>"
    )


def _register_pilot_routes(app: FastAPI, root: Path) -> None:
    """Production Pilot Runtime dashboard routes (source-free inline HTML)."""

    import html as _html
    import json as _json
    from collections.abc import Callable, Mapping
    from typing import TypeVar, cast

    from codetrials.pilot.health import build_health
    from codetrials.pilot.metrics import build_metrics, render_metrics_html
    from codetrials.pilot.runtime_store import pilot_latest, public_safe, status_summary

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])
    latest = pilot_latest(root)

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _json_file(name: str) -> dict[str, object]:
        for path in (root / name, latest / name):
            if not path.is_file():
                continue
            try:
                payload: object = _json.loads(path.read_text(encoding="utf-8"))
            except (OSError, _json.JSONDecodeError):
                return {}
            return cast("dict[str, object]", payload) if isinstance(payload, dict) else {}
        return {}

    def _safe_pre(name: str) -> str:
        path = next(
            (candidate for candidate in (root / name, latest / name) if candidate.is_file()),
            None,
        )
        if path is None:
            return f"<p><em>No {_html.escape(name)} yet.</em></p>"
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            return f"<p><em>Cannot read {_html.escape(name)}.</em></p>"
        payload: dict[str, object] = {"artifact": name, "content": text}
        if not public_safe(payload):
            return (
                f"<p><em>{_html.escape(name)} is present but not displayed because it "
                "contains forbidden raw/private field names.</em></p>"
            )
        return f"<pre>{_html.escape(text)}</pre>"

    def _dict_table(payload: Mapping[str, object]) -> str:
        rows = "".join(
            "<tr>"
            f"<td>{_html.escape(str(key))}</td>"
            f"<td>{_html.escape(_json.dumps(value, sort_keys=True, default=str))}</td>"
            "</tr>"
            for key, value in sorted(payload.items())
            if public_safe({str(key): value})
        )
        return (
            "<table border='1' cellpadding='6'><tr><th>Field</th><th>Value</th></tr>"
            f"{rows}</table>"
            if rows else "<p><em>No public-safe fields yet.</em></p>"
        )

    def _event_summary(name: str) -> str:
        payload = _json_file(name)
        count = payload.get("event_count", 0)
        privacy = payload.get("privacy", "source-free")
        return (
            "<ul>"
            f"<li>Artifact: <code>{_html.escape(name)}</code></li>"
            f"<li>Events: {_html.escape(str(count))}</li>"
            f"<li>Privacy: {_html.escape(str(privacy))}</li>"
            "</ul>"
        )

    @_both("/pilot")
    def pilot_index() -> HTMLResponse:
        links = [
            ("config", "Config"), ("deploy", "Deploy"), ("github", "GitHub"),
            ("webhooks", "Webhooks"), ("mcp", "MCP"), ("ci", "CI"), ("agents", "Agents"),
            ("telemetry", "Telemetry"), ("privacy", "Privacy"), ("events", "Events"),
            ("refresh", "Refresh"), ("health", "Health"), ("reports", "Reports"),
            ("proofs", "Proofs"), ("metrics", "Metrics"), ("readiness", "Readiness"),
        ]
        nav = " · ".join(f"<a href='/app/pilot/{slug}'>{label}</a>" for slug, label in links)
        status = status_summary(root)
        body = (
            "<p>Source-free local dashboard for the Production Pilot Runtime.</p>"
            f"<p>{nav}</p>"
            f"<h2>Status</h2>{_dict_table(status)}"
        )
        return _pilot_page("Production Pilot Runtime", body)

    @_both("/pilot/config")
    def pilot_config_page() -> HTMLResponse:
        return _pilot_page(
            "Pilot config",
            "<p>Editable observe-first runtime config.</p>" + _safe_pre("pilot-config.yaml"),
        )

    @_both("/pilot/deploy")
    def pilot_deploy_page() -> HTMLResponse:
        configured = latest.is_dir()
        body = (
            "<ul>"
            f"<li>Runtime layout: {'present' if configured else 'missing'}</li>"
            f"<li>Docker/Helm bundles: {_html.escape(str((root / 'pilot-deploy').exists()))}</li>"
            "<li>Run <code>codetrials pilot deploy bundle</code> to generate a bundle.</li>"
            "</ul>"
        )
        return _pilot_page("Pilot deployment", body)

    @_both("/pilot/github")
    def pilot_github_page() -> HTMLResponse:
        return _pilot_page("Pilot GitHub", _dict_table(_json_file("github-app-manifest.json")))

    @_both("/pilot/webhooks")
    def pilot_webhooks_page() -> HTMLResponse:
        return _pilot_page("Pilot webhooks", _event_summary("github-webhook-events.json"))

    @_both("/pilot/mcp")
    def pilot_mcp_page() -> HTMLResponse:
        body = _event_summary("mcp-events.json") + _dict_table(_json_file("mcp-sensor-config.json"))
        return _pilot_page("Pilot MCP", body)

    @_both("/pilot/ci")
    def pilot_ci_page() -> HTMLResponse:
        return _pilot_page("Pilot CI", _event_summary("ci-events.json"))

    @_both("/pilot/agents")
    def pilot_agents_page() -> HTMLResponse:
        return _pilot_page("Pilot agents", _event_summary("agent-events.json"))

    @_both("/pilot/telemetry")
    def pilot_telemetry_page() -> HTMLResponse:
        payload = _json_file("normalized-telemetry.json")
        safe = {
            "event_count": payload.get("event_count", 0),
            "source_counts": payload.get("source_counts", {}),
            "privacy": payload.get("privacy", "source-free"),
        }
        return _pilot_page("Pilot telemetry", _dict_table(safe))

    @_both("/pilot/privacy")
    def pilot_privacy_page() -> HTMLResponse:
        checks = [_json_file("privacy-check.json"), _json_file("mcp-privacy-check.json")]
        rows = "".join(
            "<tr>"
            f"<td>{index}</td>"
            f"<td>{_html.escape(str(check.get('valid', 'missing')))}</td>"
            f"<td>{_html.escape(str(check.get('finding_count', 0)))}</td>"
            "</tr>"
            for index, check in enumerate(checks, start=1)
            if check
        ) or "<tr><td colspan='3'>No privacy check artifacts yet.</td></tr>"
        body = (
            "<p>Privacy policy content is summarized, not dumped, because it names forbidden "
            "raw fields by design.</p>"
            "<table border='1' cellpadding='6'><tr><th>Check</th><th>Valid</th>"
            f"<th>Findings</th></tr>{rows}</table>"
        )
        return _pilot_page("Pilot privacy", body)

    @_both("/pilot/events")
    def pilot_events_page() -> HTMLResponse:
        body = _safe_pre("pilot-event-summary.json")
        if "No pilot-event-summary.json" in body:
            body = _event_summary("pilot-events.jsonl")
        return _pilot_page("Pilot events", body)

    @_both("/pilot/refresh")
    def pilot_refresh_page() -> HTMLResponse:
        return _pilot_page("Pilot refresh", _dict_table(_json_file("refresh-result.json")))

    @_both("/pilot/health")
    def pilot_health_page() -> HTMLResponse:
        health: dict[str, object]
        try:
            health = build_health(root).to_dict()
        except (OSError, ValueError, _json.JSONDecodeError) as error:
            health = {"state": "unknown", "error": str(error)}
        return _pilot_page("Pilot health", _dict_table(health))

    @_both("/pilot/reports")
    def pilot_reports_page() -> HTMLResponse:
        latest_report = "present" if (latest / "pilot-report.html").is_file() else "missing"
        root_report = "present" if (root / "pilot-report.html").is_file() else "missing"
        body = (
            "<ul>"
            f"<li>HTML report: {latest_report}</li>"
            f"<li>Root report: {root_report}</li>"
            "</ul>"
        )
        return _pilot_page("Pilot reports", body)

    @_both("/pilot/proofs")
    def pilot_proofs_page() -> HTMLResponse:
        return _pilot_page("Pilot proofs", _dict_table(_json_file("pilot-proof.json")))

    @_both("/pilot/metrics")
    def pilot_metrics_page() -> HTMLResponse:
        try:
            return HTMLResponse(render_metrics_html(build_metrics(root)))
        except (OSError, ValueError, _json.JSONDecodeError) as error:
            return _pilot_page("Pilot metrics", f"<p><em>{_html.escape(str(error))}</em></p>")

    @_both("/pilot/readiness")
    def pilot_readiness_page() -> HTMLResponse:
        try:
            health = build_health(root)
            body = (
                "<ul>"
                f"<li>State: {_html.escape(health.state)}</li>"
                f"<li>Blocking issues: {len(health.blocking_issues)}</li>"
                f"<li>Advisory issues: {len(health.advisory_issues)}</li>"
                "</ul>"
                "<p>Run <code>codetrials pilot readiness-summary</code> for the Markdown "
                "design-partner summary.</p>"
            )
        except (OSError, ValueError, _json.JSONDecodeError) as error:
            body = f"<p><em>{_html.escape(str(error))}</em></p>"
        return _pilot_page("Pilot readiness", body)


def _sensor_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}</title>"
        f"</head><body><h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/sensor'>&larr; Agent Telemetry Sensor Runtime</a></p></body></html>"
    )


def _register_sensor_routes(app: FastAPI, root: Path) -> None:
    """Agent Telemetry Sensor Runtime dashboard routes (public-safe inline HTML)."""

    import html as _html
    import json as _json
    from collections.abc import Callable
    from typing import TypeVar, cast

    from codetrials.sensor.store import load_latest

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _pre(name: str) -> str:
        value = load_latest(root, name)
        if value is None:
            return f"<p><em>No {_html.escape(name)} yet.</em></p>"
        rendered = value if isinstance(value, str) else _json.dumps(value, indent=2)
        return f"<pre>{_html.escape(rendered[:8000])}</pre>"

    _PAGES: tuple[tuple[str, str, str], ...] = (
        ("schema", "Schema", "agent-telemetry-schema.json"),
        ("privacy", "Privacy", "privacy-check.json"),
        ("events", "Events", "agent-traces.jsonl"),
        ("github", "GitHub", "github-events.json"),
        ("mcp", "MCP", "mcp-events.json"),
        ("ci", "CI", "ci-events.json"),
        ("local-agent", "Local agent", "local-agent-events.json"),
        ("store", "Event store", "sensor-event-store.jsonl"),
        ("exports", "Exports", "otel-export.json"),
        ("replay", "Replay", "replay-result.json"),
        ("feeds", "Feeds", "gateway-sensor-feed.json"),
        ("proofs", "Proofs", "sensor-proof.json"),
        ("reports", "Reports", "sensor-report.html"),
        ("metrics", "Metrics", "metrics.json"),
    )

    @_both("/sensor")
    def sensor_index() -> HTMLResponse:
        links = [(slug, label) for slug, label, _ in _PAGES] + [("readiness", "Readiness")]
        nav = " · ".join(f"<a href='/app/sensor/{slug}'>{label}</a>" for slug, label in links)
        body = ("<p>Capture, normalize, export, replay, and prove source-free AI-agent telemetry. "
                "Observe-first; no source code, prompts, diffs, logs, or secrets.</p>"
                f"<p>{nav}</p>")
        return _sensor_page("Agent Telemetry Sensor Runtime", body)

    def _make(slug: str, label: str, artifact: str) -> None:
        @_both(f"/sensor/{slug}")
        def _page() -> HTMLResponse:
            return _sensor_page(label, _pre(artifact))

    for _slug, _label, _artifact in _PAGES:
        _make(_slug, _label, _artifact)

    @_both("/sensor/readiness")
    def sensor_readiness_page() -> HTMLResponse:
        value = load_latest(root, "metrics.json")
        summary = cast("dict[str, object]", value) if isinstance(value, dict) else {}
        body = (
            "<p>Run <code>codetrials v2.8 readiness</code> for the full checklist.</p>"
            f"<pre>{_html.escape(_json.dumps(summary, indent=2))}</pre>")
        return _sensor_page("Sensor readiness", body)


def _console_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}</title>"
        f"</head><body><h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/console'>&larr; Unified Console</a></p></body></html>"
    )


def _launch_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}"
        " - CodeTrials Launch Kit</title></head><body>"
        f"<h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/launch'>&larr; Launch Kit</a></p></body></html>"
    )


def _register_launch_routes(app: FastAPI, root: Path) -> None:
    """Design Partner Launch Kit dashboard routes (source-free inline HTML)."""

    import html as _html
    from collections.abc import Callable
    from typing import TypeVar

    from codetrials.launch.report import build_launch_report

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])
    latest = root / ".codetrials" / "launch" / "latest"
    artifacts: tuple[tuple[str, str, str, str], ...] = (
        (
            "intake",
            "Intake",
            "intake.json",
            "Confirm bucketed buyer context and qualification inputs.",
        ),
        (
            "scope",
            "Scope",
            "pilot-scope.md",
            "Confirm pilot scope, boundaries, and implementation profile.",
        ),
        (
            "assessment",
            "Assessment",
            "assessment/executive-summary.md",
            "Review source-free assessment readiness and evidence categories.",
        ),
        (
            "proposal",
            "Proposal",
            "proposal.md",
            "Check proposal readiness before sharing an editable buyer draft.",
        ),
        (
            "outreach",
            "Outreach",
            "outreach",
            "Prepare persona-targeted outreach without private traction claims.",
        ),
        (
            "pilot-summary",
            "Pilot summary",
            "pilot-summary.md",
            "Summarize evidence categories and remaining pilot gaps.",
        ),
        (
            "readiness",
            "Readiness",
            "launch-report.html",
            "Review aggregate launch readiness and next-step guidance.",
        ),
    )

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _artifact_status(relative: str) -> str:
        target = latest / relative
        if target.is_dir():
            return "present" if any(target.iterdir()) else "missing"
        return "present" if target.is_file() else "missing"

    def _privacy_note() -> str:
        return (
            "<p><em>Privacy boundary: this dashboard shows source-free artifact presence and "
            "readiness buckets only. It does not render artifact contents, prompts, logs, diffs, "
            "buyer identifiers, repository names, URLs, emails, or secrets.</em></p>"
        )

    def _card(slug: str, label: str, relative: str, next_action: str) -> str:
        status = _artifact_status(relative)
        return (
            "<article style='border:1px solid #e2e8f0;border-radius:8px;padding:12px;"
            "margin:12px 0'>"
            f"<h2><a href='/app/launch/{_html.escape(slug)}'>{_html.escape(label)}</a></h2>"
            f"<p>Status: <strong>{_html.escape(status)}</strong></p>"
            f"<p>Artifact category: <code>{_html.escape(relative)}</code></p>"
            f"<p>Next action: {_html.escape(next_action)}</p>"
            "</article>"
        )

    def _detail_page(slug: str) -> HTMLResponse:
        for item_slug, label, relative, next_action in artifacts:
            if item_slug == slug:
                body = (
                    f"{_privacy_note()}"
                    "<ul>"
                    f"<li>Area: {_html.escape(label)}</li>"
                    f"<li>Status: {_html.escape(_artifact_status(relative))}</li>"
                    f"<li>Artifact category: <code>{_html.escape(relative)}</code></li>"
                    f"<li>Recommended next action: {_html.escape(next_action)}</li>"
                    "</ul>"
                )
                if slug == "readiness":
                    report = build_launch_report(latest)
                    body += (
                        "<h2>Aggregate readiness</h2>"
                        "<ul>"
                        f"<li>Bucket: {_html.escape(report.readiness)}</li>"
                        f"<li>Present categories: {report.present_count}/{report.total_count}</li>"
                        "</ul>"
                    )
                return _launch_page(label, body)
        raise HTTPException(status_code=404, detail="Launch area not found")

    @_both("/launch")
    def launch_index() -> HTMLResponse:
        report = build_launch_report(latest)
        cards = "".join(_card(*artifact) for artifact in artifacts)
        workspace_status = "present" if latest.exists() else "missing"
        body = (
            "<p>Source-free local dashboard for the Design Partner Launch Kit.</p>"
            f"<p>Workspace: {_html.escape(workspace_status)}</p>"
            f"<p>Readiness: {_html.escape(report.readiness)}; artifact categories present: "
            f"{report.present_count}/{report.total_count}.</p>"
            f"{_privacy_note()}{cards}"
        )
        return _launch_page("CodeTrials Launch Kit", body)

    @_both("/launch/intake")
    def launch_intake() -> HTMLResponse:
        return _detail_page("intake")

    @_both("/launch/scope")
    def launch_scope() -> HTMLResponse:
        return _detail_page("scope")

    @_both("/launch/assessment")
    def launch_assessment() -> HTMLResponse:
        return _detail_page("assessment")

    @_both("/launch/proposal")
    def launch_proposal() -> HTMLResponse:
        return _detail_page("proposal")

    @_both("/launch/outreach")
    def launch_outreach() -> HTMLResponse:
        return _detail_page("outreach")

    @_both("/launch/pilot-summary")
    def launch_pilot_summary() -> HTMLResponse:
        return _detail_page("pilot-summary")

    @_both("/launch/readiness")
    def launch_readiness() -> HTMLResponse:
        return _detail_page("readiness")


def _market_page(title: str, body: str) -> HTMLResponse:
    import html as _html

    return HTMLResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>{_html.escape(title)}"
        " - CodeTrials Public Launch Surface</title></head><body>"
        f"<h1>{_html.escape(title)}</h1>{body}"
        "<p><a href='/app/market'>&larr; Public Launch Surface</a></p></body></html>"
    )


def _register_market_routes(app: FastAPI, root: Path) -> None:
    """Public Launch Surface dashboard routes (source-free inline HTML)."""

    import html as _html
    from collections import Counter
    from collections.abc import Callable
    from typing import TypeVar

    from codetrials.market.pipeline import load_pipeline
    from codetrials.market.report import build_market_report

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])
    latest = root / ".codetrials" / "market" / "latest"
    artifacts: tuple[tuple[str, str, tuple[str, ...], str], ...] = (
        (
            "positioning",
            "Positioning",
            ("positioning.json",),
            "Review narrow assessment positioning and buyer-fit language.",
        ),
        (
            "site",
            "Site",
            ("landing-page.md", "landing-page.html"),
            "Review landing page readiness and run public-asset validation.",
        ),
        (
            "demo",
            "Demo",
            ("demo-request-schema.json",),
            "Confirm demo request schema and demo microsite readiness.",
        ),
        (
            "reports",
            "Reports",
            ("reports",),
            "Review sample report-gallery readiness and missing-report warnings.",
        ),
        (
            "pipeline",
            "Pipeline",
            ("pipeline.json",),
            "Review category-only founder-led pipeline summary.",
        ),
        (
            "sales-calls",
            "Sales calls",
            ("discovery-call-plan.md", "call-notes-template.md"),
            "Prepare discovery call plan, notes template, and follow-up workflow.",
        ),
        (
            "launch-checklist",
            "Launch checklist",
            ("public-launch-checklist.md",),
            "Work through public launch checks and manual review gates.",
        ),
        (
            "readiness",
            "Readiness",
            ("market-report.html",),
            "Review aggregate market readiness and next-step guidance.",
        ),
    )

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _artifact_status(relatives: tuple[str, ...]) -> str:
        present = sum(1 for relative in relatives if _artifact_present(latest / relative))
        if present == len(relatives):
            return "present"
        if present:
            return "partial"
        return "missing"

    def _artifact_present(path: Path) -> bool:
        if path.is_dir():
            return any(path.iterdir())
        return path.is_file()

    def _privacy_note() -> str:
        return (
            "<p><em>Privacy boundary: this dashboard shows source-free artifact presence, "
            "readiness buckets, and category counts only. It never renders artifact contents, "
            "private identifiers, repositories, raw notes, prompts, logs, diffs, or credential "
            "values.</em></p>"
        )

    def _card(
        slug: str,
        label: str,
        relatives: tuple[str, ...],
        next_action: str,
    ) -> str:
        status = _artifact_status(relatives)
        artifact_text = ", ".join(relatives)
        return (
            "<article style='border:1px solid #e2e8f0;border-radius:8px;padding:12px;"
            "margin:12px 0'>"
            f"<h2><a href='/app/market/{_html.escape(slug)}'>{_html.escape(label)}</a></h2>"
            f"<p>Status: <strong>{_html.escape(status)}</strong></p>"
            f"<p>Artifact category: <code>{_html.escape(artifact_text)}</code></p>"
            f"<p>Next action: {_html.escape(next_action)}</p>"
            "</article>"
        )

    def _pipeline_summary() -> str:
        try:
            pipeline = load_pipeline(latest / "pipeline.json")
        except ValueError:
            return "<p>Pipeline summary: unavailable until a valid pipeline exists.</p>"
        by_stage = Counter(lead.stage for lead in pipeline.leads)
        by_persona = Counter(lead.persona_category for lead in pipeline.leads)
        stage_items = "".join(
            f"<li>{_html.escape(stage)}: {count}</li>"
            for stage, count in sorted(by_stage.items())
        )
        persona_items = "".join(
            f"<li>{_html.escape(persona)}: {count}</li>"
            for persona, count in sorted(by_persona.items())
        )
        if not stage_items:
            stage_items = "<li>none: 0</li>"
        if not persona_items:
            persona_items = "<li>none: 0</li>"
        return (
            "<h2>Pipeline summary</h2>"
            f"<p>Total source-free leads: {len(pipeline.leads)}</p>"
            "<h3>By stage</h3>"
            f"<ul>{stage_items}</ul>"
            "<h3>By persona</h3>"
            f"<ul>{persona_items}</ul>"
        )

    def _launch_checklist_summary() -> str:
        status = _artifact_status(("public-launch-checklist.md",))
        return (
            "<h2>Launch checklist</h2>"
            f"<p>Status: {_html.escape(status)}.</p>"
            "<p>Manual gates include demo-video review, outreach-list review, and final public "
            "asset review before launch.</p>"
        )

    def _detail_page(slug: str) -> HTMLResponse:
        for item_slug, label, relatives, next_action in artifacts:
            if item_slug == slug:
                artifact_text = ", ".join(relatives)
                body = (
                    f"{_privacy_note()}"
                    "<ul>"
                    f"<li>Area: {_html.escape(label)}</li>"
                    f"<li>Status: {_html.escape(_artifact_status(relatives))}</li>"
                    f"<li>Artifact category: <code>{_html.escape(artifact_text)}</code></li>"
                    f"<li>Recommended next action: {_html.escape(next_action)}</li>"
                    "</ul>"
                )
                if slug == "pipeline":
                    body += _pipeline_summary()
                if slug == "launch-checklist":
                    body += _launch_checklist_summary()
                if slug == "readiness":
                    report = build_market_report(latest)
                    body += (
                        "<h2>Aggregate readiness</h2>"
                        "<ul>"
                        f"<li>Bucket: {_html.escape(report.readiness)}</li>"
                        f"<li>Ready sections: {report.present_sections}/"
                        f"{report.total_sections}</li>"
                        "</ul>"
                    )
                return _market_page(label, body)
        raise HTTPException(status_code=404, detail="Market area not found")

    @_both("/market")
    def market_index() -> HTMLResponse:
        report = build_market_report(latest)
        cards = "".join(_card(*artifact) for artifact in artifacts)
        workspace_status = "present" if latest.exists() else "missing"
        body = (
            "<p>Source-free local dashboard for the CodeTrials Public Launch Surface.</p>"
            f"<p>Workspace: {_html.escape(workspace_status)}</p>"
            f"<p>Readiness: {_html.escape(report.readiness)}; ready sections: "
            f"{report.present_sections}/{report.total_sections}.</p>"
            f"{_privacy_note()}{_pipeline_summary()}{_launch_checklist_summary()}{cards}"
        )
        return _market_page("CodeTrials Public Launch Surface", body)

    @_both("/market/positioning")
    def market_positioning() -> HTMLResponse:
        return _detail_page("positioning")

    @_both("/market/site")
    def market_site() -> HTMLResponse:
        return _detail_page("site")

    @_both("/market/demo")
    def market_demo() -> HTMLResponse:
        return _detail_page("demo")

    @_both("/market/reports")
    def market_reports() -> HTMLResponse:
        return _detail_page("reports")

    @_both("/market/pipeline")
    def market_pipeline() -> HTMLResponse:
        return _detail_page("pipeline")

    @_both("/market/sales-calls")
    def market_sales_calls() -> HTMLResponse:
        return _detail_page("sales-calls")

    @_both("/market/launch-checklist")
    def market_launch_checklist() -> HTMLResponse:
        return _detail_page("launch-checklist")

    @_both("/market/readiness")
    def market_readiness() -> HTMLResponse:
        return _detail_page("readiness")


def _register_console_routes(app: FastAPI, root: Path) -> None:
    """Unified Console dashboard routes (public-safe inline HTML)."""

    import html as _html
    from collections.abc import Callable
    from typing import TypeVar, cast

    _F = TypeVar("_F", bound=Callable[..., HTMLResponse])

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    def _state() -> dict[str, object]:
        from codetrials.console.state import build_state
        from codetrials.console.store import load_latest

        latest = load_latest(root, "console-state.json")
        if isinstance(latest, dict):
            return cast("dict[str, object]", latest)
        demo = load_latest(root, "demo-state.json")
        if isinstance(demo, dict):
            return cast("dict[str, object]", demo)
        config = load_latest(root, "console-config.yaml")
        return build_state(root / ".codetrials",
                           config_text=config if isinstance(config, str) else None)

    def _slice(name: str) -> dict[str, object]:
        value = _state().get(name)
        return cast("dict[str, object]", value) if isinstance(value, dict) else {}

    def _list(name: str) -> list[dict[str, object]]:
        value = _state().get(name)
        return [cast("dict[str, object]", x) for x in cast("list[object]", value)
                if isinstance(x, dict)] if isinstance(value, list) else []

    def _kv_table(data: dict[str, object]) -> str:
        rows = "".join(
            f"<tr><td>{_html.escape(str(k))}</td><td>{_html.escape(str(v))}</td></tr>"
            for k, v in data.items() if not isinstance(v, (dict, list)))
        if not rows:
            return "<p><em>None.</em></p>"
        return f"<table border='1' cellpadding='6'>{rows}</table>"

    @_both("/console")
    def console_index() -> HTMLResponse:
        links = [
            ("setup", "Setup"), ("sessions", "Sessions"), ("incidents", "Incidents"),
            ("trust", "Trust"), ("evidence", "Evidence"), ("reports", "Reports"),
            ("readiness", "Readiness")]
        nav = " · ".join(f"<a href='/app/console/{slug}'>{label}</a>" for slug, label in links)
        state = _state()
        body = ("<p>One console summarizing setup, sessions, incidents, trust, and evidence from "
                "existing CodeTrials artifacts. Source-free.</p>"
                f"<p>mode: {_html.escape(str(state.get('mode', 'local')))}</p>"
                f"<p>{nav}</p>")
        return _console_page("Unified Console", body)

    @_both("/console/setup")
    def console_setup() -> HTMLResponse:
        return _console_page("Setup", _kv_table(_slice("setup")))

    @_both("/console/sessions")
    def console_sessions() -> HTMLResponse:
        rows = "".join(
            f"<tr><td><a href='/app/console/sessions/{_html.escape(str(s.get('session_hash')))}'>"
            f"{_html.escape(str(s.get('session_hash')))}</a></td>"
            f"<td>{_html.escape(str(s.get('agent_category')))}</td>"
            f"<td>{_html.escape(str(s.get('risk_bucket')))}</td>"
            f"<td>{_html.escape(str(s.get('gateway_decision')))}</td></tr>"
            for s in _list("sessions"))
        table = (
            "<table border='1' cellpadding='6'><tr><th>Session</th><th>Agent</th><th>Risk</th>"
            f"<th>Gateway</th></tr>{rows}</table>" if rows else "<p><em>No sessions.</em></p>")
        return _console_page("Sessions", table)

    @_both("/console/sessions/{session_id}")
    def console_session_detail(session_id: str) -> HTMLResponse:
        for session in _list("sessions"):
            if str(session.get("session_hash")) == session_id:
                return _console_page("Session detail", _kv_table(session))
        return _console_page("Session detail", "<p><em>Session not found.</em></p>")

    @_both("/console/incidents")
    def console_incidents() -> HTMLResponse:
        rows = "".join(
            f"<tr><td><a href='/app/console/incidents/{_html.escape(str(i.get('incident_id')))}'>"
            f"{_html.escape(str(i.get('incident_id')))}</a></td>"
            f"<td>{_html.escape(str(i.get('incident_category')))}</td>"
            f"<td>{_html.escape(str(i.get('severity_bucket')))}</td>"
            f"<td>{_html.escape(str(i.get('status')))}</td></tr>"
            for i in _list("incidents"))
        table = (
            "<table border='1' cellpadding='6'><tr><th>Incident</th><th>Category</th>"
            f"<th>Severity</th><th>Status</th></tr>{rows}</table>"
            if rows else "<p><em>No incidents.</em></p>")
        return _console_page("Incidents", table)

    @_both("/console/incidents/{incident_id}")
    def console_incident_detail(incident_id: str) -> HTMLResponse:
        for incident in _list("incidents"):
            if str(incident.get("incident_id")) == incident_id:
                return _console_page("Incident detail", _kv_table(incident))
        return _console_page("Incident detail", "<p><em>Incident not found.</em></p>")

    @_both("/console/trust")
    def console_trust() -> HTMLResponse:
        return _console_page("Trust", _kv_table(_slice("trust")))

    @_both("/console/evidence")
    def console_evidence() -> HTMLResponse:
        return _console_page("Evidence", _kv_table(_slice("evidence")))

    @_both("/console/reports")
    def console_reports() -> HTMLResponse:
        reports = _list("reports")
        items = "".join(
            f"<li>{_html.escape(str(r.get('area')))}: {_html.escape(str(r.get('report')))} "
            f"({_html.escape(str(r.get('status')))})</li>" for r in reports)
        body = f"<ul>{items}</ul>" if items else "<p><em>No reports yet.</em></p>"
        return _console_page("Reports", body)

    @_both("/console/readiness")
    def console_readiness() -> HTMLResponse:
        actions = _list("recommended_next_actions")
        items = "".join(
            f"<li>[{_html.escape(str(a.get('severity_bucket')))}] "
            f"{_html.escape(str(a.get('action_category')))}: "
            f"{_html.escape(str(a.get('public_safe_summary')))}</li>" for a in actions)
        body = ("<p>Run <code>codetrials v2.9 readiness</code> for the full checklist.</p>"
                f"<h2>Recommended next actions</h2><ul>{items}</ul>")
        return _console_page("Readiness", body)
