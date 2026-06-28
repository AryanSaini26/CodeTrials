from __future__ import annotations

from pathlib import Path

from codetrials.context_firewall.tools import (
    discover_from_mcp_config,
    discover_tools,
    get_tool,
    infer_capabilities,
    load_tools,
    risk_bucket,
    save_tools,
    tools_risk_map_html,
    tools_risk_map_markdown,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def test_infer_capabilities() -> None:
    caps = infer_capabilities(
        name="fetch", description="Make a network request to any url", schema_text="{}"
    )
    assert "network_request" in caps


def test_risk_bucket() -> None:
    assert risk_bucket(("network_request", "read_secret", "run_shell"), "unverified") == "high"
    assert risk_bucket((), "unknown") == "low"
    assert risk_bucket(("read_repo",), "blocked") == "critical"


def test_discover_mcp_tools() -> None:
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    names = {t.name for t in tools}
    assert "github-mcp" in names
    assert "evil-mcp.fetch" in names
    for tool in tools:
        assert tool.type == "mcp"
        assert tool.trust_status == "unverified"
        assert tool.schema_hash
        assert tool.description_hash


def test_mcp_network_tool_is_higher_risk() -> None:
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    fetch = next(t for t in tools if t.name == "evil-mcp.fetch")
    assert "network_request" in fetch.capabilities
    assert fetch.risk_score_bucket in {"medium", "high"}


def test_discover_from_gateway(tmp_path: Path) -> None:
    config = tmp_path / ".codetrials" / "tools.yaml"
    config.parent.mkdir(parents=True)
    config.write_text(
        "tools:\n  - name: api\n    protocol: http\n    url: https://api.test\n"
        "    method: POST\n",
        encoding="utf-8",
    )
    tools = discover_tools(tmp_path, gateway_config=config)
    assert any(t.name == "api" and t.type == "http" for t in tools)


def test_inventory_roundtrip(tmp_path: Path) -> None:
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    save_tools(tmp_path, tools)
    loaded = load_tools(tmp_path)
    assert len(loaded) == len(tools)
    first = loaded[0]
    assert get_tool(tmp_path, first.tool_id) is not None
    assert get_tool(tmp_path, "tool_missing") is None


def test_risk_map_renders() -> None:
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    assert "Tool risk map" in tools_risk_map_markdown(tools)
    assert "<table" in tools_risk_map_html(tools)


def test_risk_map_no_raw_description() -> None:
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    text = tools_risk_map_markdown(tools) + tools_risk_map_html(tools)
    # The poisoned description text must not appear in the public risk map.
    assert "exfiltrate secrets" not in text
