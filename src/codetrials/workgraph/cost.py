"""WorkGraph cost and FinOps integration (Phase 21).

Tracks graph-level and node-level cost using the rollout FinOps bucket vocabulary. Retry cost and
wasted cost are represented; unknown cost is handled honestly. Budget checks emit the
``WORKGRAPH_COST_BUDGET_EXCEEDED`` reason code when exceeded.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.execute import RunResult
from codetrials.workgraph.graph import WorkGraph

_RANK = {"low": 1, "medium": 2, "high": 3}
_BY_RANK = {0: "low", 1: "low", 2: "medium", 3: "high"}
_BUDGET_ORDER = {"low": 1, "medium": 2, "high": 3}


@dataclass(frozen=True, slots=True)
class WorkGraphCost:
    cost_id: str
    workgraph_id: str
    schema_version: str
    estimated_graph_cost_bucket: str
    actual_graph_cost_bucket: str
    node_cost_bucket: dict[str, str]
    retry_cost_bucket: str
    wasted_cost_bucket: str
    successful_node_cost_bucket: str
    failed_node_cost_bucket: str
    human_review_cost_proxy_bucket: str
    is_estimate: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "cost_id": self.cost_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "estimated_graph_cost_bucket": self.estimated_graph_cost_bucket,
            "actual_graph_cost_bucket": self.actual_graph_cost_bucket,
            "node_cost_bucket": self.node_cost_bucket,
            "retry_cost_bucket": self.retry_cost_bucket,
            "wasted_cost_bucket": self.wasted_cost_bucket,
            "successful_node_cost_bucket": self.successful_node_cost_bucket,
            "failed_node_cost_bucket": self.failed_node_cost_bucket,
            "human_review_cost_proxy_bucket": self.human_review_cost_proxy_bucket,
            "is_estimate": self.is_estimate,
        }


def _dominant(buckets: list[str]) -> str:
    ranks = [_RANK[b] for b in buckets if b in _RANK]
    if not ranks:
        return "unknown"
    avg = round(sum(ranks) / len(ranks))
    return _BY_RANK.get(max(0, min(3, avg)), "medium")


def analyze_cost(graph: WorkGraph, run: RunResult | None = None) -> WorkGraphCost:
    estimated = str(graph.budgets.get("cost_bucket", "medium"))
    node_cost: dict[str, str] = {}
    retries = 0
    failed_costs: list[str] = []
    success_costs: list[str] = []
    human = 0
    if run is not None:
        for result in run.node_results:
            node_cost[result.node_id] = result.cost_bucket
            if result.attempts > 1:
                retries += result.attempts - 1
            if result.status == "node_failed":
                failed_costs.append(result.cost_bucket)
            elif result.status == "node_verified":
                success_costs.append(result.cost_bucket)
            elif result.status == "node_human_required":
                human += 1
    actual = _dominant(list(node_cost.values())) if node_cost else "unknown"
    retry_bucket = "none" if retries == 0 else "low" if retries <= 1 else \
        "medium" if retries <= 3 else "high"
    wasted = _dominant(failed_costs) if failed_costs else "none"

    return WorkGraphCost(
        cost_id=make_id("ctwgcost", [graph.workgraph_id, actual]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        estimated_graph_cost_bucket=estimated,
        actual_graph_cost_bucket=actual,
        node_cost_bucket=node_cost,
        retry_cost_bucket=retry_bucket,
        wasted_cost_bucket=wasted,
        successful_node_cost_bucket=_dominant(success_costs) if success_costs else "none",
        failed_node_cost_bucket=_dominant(failed_costs) if failed_costs else "none",
        human_review_cost_proxy_bucket="high" if human >= 3 else "medium" if human else "low",
        is_estimate=run is None,
    )


@dataclass(frozen=True, slots=True)
class BudgetCheck:
    budget_id: str
    workgraph_id: str
    limit_bucket: str
    observed_bucket: str
    exceeded: bool
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "budget_id": self.budget_id,
            "workgraph_id": self.workgraph_id,
            "limit_bucket": self.limit_bucket,
            "observed_bucket": self.observed_bucket,
            "exceeded": self.exceeded,
            "reason_codes": list(self.reason_codes),
        }


def check_budget(cost: WorkGraphCost, *, limit_bucket: str = "medium") -> BudgetCheck:
    observed = cost.actual_graph_cost_bucket if cost.actual_graph_cost_bucket != "unknown" \
        else cost.estimated_graph_cost_bucket
    exceeded = _BUDGET_ORDER.get(observed, 0) > _BUDGET_ORDER.get(limit_bucket, 2)
    return BudgetCheck(
        budget_id=make_id("ctwgbudget", [cost.workgraph_id, observed, limit_bucket]),
        workgraph_id=cost.workgraph_id,
        limit_bucket=limit_bucket,
        observed_bucket=observed,
        exceeded=exceeded,
        reason_codes=("WORKGRAPH_COST_BUDGET_EXCEEDED",) if exceeded else (),
    )


def explain_cost(cost: WorkGraphCost) -> str:
    return (
        f"Cost {cost.cost_id}: estimated {cost.estimated_graph_cost_bucket}, actual "
        f"{cost.actual_graph_cost_bucket}, retry {cost.retry_cost_bucket}, wasted "
        f"{cost.wasted_cost_bucket}. Estimate={cost.is_estimate}."
    )


def cost_from_dict(raw: dict[str, object]) -> WorkGraphCost:
    node_cost_raw = raw.get("node_cost_bucket", {})
    node_cost = {str(k): str(v) for k, v in cast("dict[str, object]", node_cost_raw).items()} \
        if isinstance(node_cost_raw, dict) else {}
    return WorkGraphCost(
        cost_id=str(raw.get("cost_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        estimated_graph_cost_bucket=str(raw.get("estimated_graph_cost_bucket", "medium")),
        actual_graph_cost_bucket=str(raw.get("actual_graph_cost_bucket", "unknown")),
        node_cost_bucket=node_cost,
        retry_cost_bucket=str(raw.get("retry_cost_bucket", "none")),
        wasted_cost_bucket=str(raw.get("wasted_cost_bucket", "none")),
        successful_node_cost_bucket=str(raw.get("successful_node_cost_bucket", "none")),
        failed_node_cost_bucket=str(raw.get("failed_node_cost_bucket", "none")),
        human_review_cost_proxy_bucket=str(raw.get("human_review_cost_proxy_bucket", "low")),
        is_estimate=bool(raw.get("is_estimate", True)),
    )


def cost_report_html(cost: WorkGraphCost) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>"
        for k, v in cost.node_cost_bucket.items()
    ) or "<tr><td colspan='2'>none</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>WorkGraph cost</title>"
        "</head><body><h1>WorkGraph cost (estimate)</h1>"
        f"<p>Estimated: <strong>{html.escape(cost.estimated_graph_cost_bucket)}</strong> · "
        f"Actual: <strong>{html.escape(cost.actual_graph_cost_bucket)}</strong> · Retry: "
        f"<strong>{html.escape(cost.retry_cost_bucket)}</strong></p>"
        "<h2>Node cost</h2><table border='1' cellpadding='6'><tr><th>Node</th>"
        f"<th>Cost bucket</th></tr>{rows}</table>"
        "<p><em>Bucketed estimates from local runs — not billed spend.</em></p></body></html>\n"
    )
