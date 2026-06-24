# pyright: reportUnusedFunction=false
"""A minimal webhook receiver for local GitHub App development."""

from __future__ import annotations

from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request

from codetrials.integrations.github_app.checks import build_check_run
from codetrials.integrations.github_app.handler import handle_event
from codetrials.integrations.github_app.webhooks import parse_event, verify_signature


def create_webhook_app(secret: str) -> FastAPI:
    """Build a FastAPI app that verifies signatures and returns the routed action."""
    app = FastAPI(title="CodeTrials GitHub App (dev)", docs_url=None, redoc_url=None)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/webhook")
    async def webhook(
        request: Request,
        x_github_event: str = Header(default=""),
        x_hub_signature_256: str | None = Header(default=None),
    ) -> dict[str, object]:
        body = await request.body()
        if not verify_signature(secret, body, x_hub_signature_256):
            raise HTTPException(status_code=401, detail="invalid signature")
        payload = cast("dict[str, Any]", await request.json())
        event = parse_event(x_github_event, payload)
        action = handle_event(event)
        response: dict[str, object] = {"action": action.kind, "reason": action.reason}
        if action.pr_url:
            response["pr_url"] = action.pr_url
        if action.kind == "evaluate_pr":
            response["check"] = build_check_run("pass").to_payload()
        return response

    return app
