"""GitHub Check and portable CI artifact projection."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TwinGitHubCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = "CodeTrials Operational Twin"
    conclusion: str
    title: str
    summary: str
    verification_status: str
    property_results: dict[str, str]
    bounds: dict[str, int]
    counterexample_summary: str
    envelope_hash: str
    required_action: str
    annotations: tuple[dict[str, str], ...] = ()

    def github_payload(self) -> dict[str, object]:
        return {
            "name": self.name,
            "conclusion": self.conclusion,
            "output": {
                "title": self.title,
                "summary": self.summary,
                "annotations": list(self.annotations),
            },
        }


def build_github_check(
    *,
    verification_status: str,
    property_results: dict[str, str],
    bounds: dict[str, int],
    counterexample_summary: str,
    envelope_hash: str,
    required_action: str,
) -> TwinGitHubCheck:
    failed = any(value != "passed" for value in property_results.values())
    conclusion = (
        "failure"
        if failed or verification_status == "counterexample_found"
        else (
            "neutral"
            if verification_status
            in {"inconclusive", "no_counterexample_within_bound"}
            else "success"
        )
    )
    summary = (
        f"status={verification_status}; properties={len(property_results)}; "
        f"bounds={dict(sorted(bounds.items()))}; action={required_action}"
    )
    return TwinGitHubCheck(
        conclusion=conclusion,
        title=f"Operational Twin: {verification_status}",
        summary=summary,
        verification_status=verification_status,
        property_results=dict(sorted(property_results.items())),
        bounds=dict(sorted(bounds.items())),
        counterexample_summary=counterexample_summary,
        envelope_hash=envelope_hash,
        required_action=required_action,
    )
