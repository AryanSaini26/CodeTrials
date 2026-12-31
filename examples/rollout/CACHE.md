# Can open sessions survive a rollback?

[Open the example](https://aryansaini.dev/codetrials/rollout/?case=cache) and choose **Refresh tool list**. The saved list from FastMCP 1.10.0 requires a structured result. FastMCP 1.9.4 returns the same visible text without that result. A refreshed client accepts the reply.

This is a controlled test with a synthetic function. A [public account of a financial data server migration](https://www.crichter.io/blog/mcp-output-schema-error/) describes a similar failure after output schemas were removed. These captures come from our own local processes.

## Plan when to refresh

Read `refresh_plans.rollback` and `refresh_plans.recovery` in the JSON report. Each starts with a fresh client at the first release, visits every listed stage in order and checks a call at each one. A refresh replaces the saved list **before the first call** on that stage. The example needs one refresh on the bridge when rolling back and none in reverse.

The planner enumerates up to four schedules, minimizing refresh count and preferring the earliest refresh on ties. An empty list means no refresh is needed. A null plan means a fresh client failed on a stage listed in `fix_first`. These recommendations cover the recorded samples only. They do not change the release gate or prove that other clients have drained.

## Reproduce the result

From the repository root with Python 3.12 and uv, run the following command. The first installation fetches dependencies. Replay uses in-memory streams and never contacts a tool provider.

```sh
uv run --frozen --extra mcp codetrials check-release \
  --session-history examples/rollout/cache.json --fail-on-rejection
```

Expect exit 1. Each cell uses a separate [Python MCP 1.30.0 ClientSession](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/client/session.py). It lists the tool once, then an in-memory server swaps versions. The client calls the tool, refreshes the list and makes the same test call again. A diagonal cell represents a fresh client. The check confirms each refreshed result agrees with an independent fresh client.

| Tool list saved from | 1.10.0 reply | Bridge reply | 1.9.4 reply |
| --- | --- | --- | --- |
| 1.10.0 | Accept | Accept | Reject |
| Bridge | Accept | Accept | Accept |
| 1.9.4 | Accept | Accept | Accept |

All nine refreshed calls passed. A rejection can occur after a real server ran a job. Check its state before retrying.

A bridge can retire the output schema first while still sending structured data. Before removing the data, confirm that earlier sessions have refreshed or ended. Only then consider the narrower gate below. It reports the skipped pair as an excluded failure. That client would still fail if it survived both transitions.

```sh
uv run --frozen --extra mcp codetrials check-release \
  --session-history examples/rollout/cache.json --adjacent-only --fail-on-rejection
```

Expect exit 0 with `excluded_failures: 1`. The default gate includes both directions across every pair. A fresh failure blocks either gate and points to a defective reply. Exit 2 means the input or run needs investigation. Without `--fail-on-rejection`, read the report's verdict directly.

## Produce the captures

[The recording script](capture.py) runs the exact same typed function on [1.10.0](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v1.10.0) and [1.9.4](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v1.9.4). The bridge is a separate 1.30.0 implementation returning an explicit `CallToolResult`. Each server is paired with its own release's client for recording. The replay above uses one pinned modern client for comparison. It tests output validation only. Input changes, negotiation between different SDK releases and real client refresh policies are outside the experiment.

```sh
uv run --frozen --extra mcp python examples/rollout/capture.py > /tmp/cache.json
diff -u examples/rollout/cache.json /tmp/cache.json
```

Recording downloads historical dependencies into isolated environments. Run it on a disposable development machine with no production credentials. Only the MCP and Pydantic versions are pinned in those recording environments. The check itself uses the project lockfile.

## Test one of your tools

In a local test, save one object from `tools/list.result.tools` under `tool`, then the corresponding successful `tools/call.result` under `reply`. Remove JSON-RPC wrappers. Use the same tool name at both releases and optionally supply a third capture under `bridge`. The [sample file](cache.json) shows all three. For a Python test with a connected client and one side-effect-free tool, the capture can be as short as this.

```python
async def exported(client):
    (tool,) = (await client.list_tools()).tools
    result = await client.call_tool(tool.name, {})
    return {
        "tool": tool.model_dump(mode="json", by_alias=True, exclude_none=True),
        "reply": result.model_dump(mode="json", by_alias=True, exclude_none=True),
    }
```

Use synthetic, redacted UTF-8 JSON under 64 KiB. Include text content and a tool input schema of type object. An absent output schema or structured reply must be omitted. Restrict output schemas to the [flat planner subset](README.md#find-a-reply-that-breaks-a-release). Use safe integers only. Error replies, external references and unsupported shapes require manual review. Additional tool metadata is ignored. The CLI substitutes a neutral name, input schema and text before replay. Reports omit raw values.

**Open local JSON** checks shapes in the browser without uploading the file. To exercise actual SDK sessions, run the command above with your file path. In the [GitHub Actions example](README.md#use-in-github-actions), replace the release step's inputs with the following. Keep the action pinned to a reviewed commit that contains this feature. Use only synthetic fixtures in pull requests.

```yaml
with:
  session-history: contracts/cache.json
```

The action blocks on any failed combination by default. To limit the gate after confirming old sessions have drained, add `adjacent-only: 'true'`. A passing check covers these particular replies only.
