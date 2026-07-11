"""Minimal CodeTrials Public Launch Surface SDK example."""

from __future__ import annotations

from pathlib import Path

from codetrials_market import MarketClient


def main() -> None:
    client = MarketClient(repo_root=Path("."))
    client.generate_market_positioning()
    client.generate_landing_page()
    client.generate_demo_request_schema()
    client.init_market_pipeline()
    lead = client.add_market_lead(persona="appsec", stage="discovery", source="warm_intro")
    client.move_market_lead(str(lead["lead"]["lead_id"]), stage="demo")
    print(client.get_market_readiness()["state"])


if __name__ == "__main__":
    main()
