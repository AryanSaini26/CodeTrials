# Reproducing two historical tool compatibility failures

These synthetic examples use the published Python packages and local in-memory tools. No model endpoint, customer history or real account is involved. Each SDK adapter comparison in this table ran in five fresh workers per side, with the same requests, adapter and package versions inside each pair except for the SDK under test. The FastMCP wheel also pins its matching `fastmcp-slim` distribution.

| Python packages | Result on these fixtures | Recorded output |
| --- | --- | --- |
| OpenAI Agents 0.28.0 to 0.29.0 | Strict conversion blocked three requests before the update. All four behaved as intended afterward. | [Agents SDK](agents.json) |
| FastMCP 3.4.2 to 3.4.3 | Two incomplete variants became admissible according to the converted schema. The underlying API still refused both. Both complete requests continued to work. | [Regression](fastmcp-regression.json) |
| FastMCP 4.2.11 to 4.2.12 | Both incomplete variants were blocked at the declaration again. Both complete requests still worked. | [Repair](fastmcp-fix.json) |
| Stratum, same environment twice | Direct and in-process MCP results matched the reference prefix for the default, 20 and 5. Two fresh workers per side. | [Control](stratum.json) |

## Replay the SDK checks

From the repository root with uv and Python 3.12 on Linux, run the following. Initial preparation downloads dependencies into six separate virtual environments under `.codetrials/agent`. The checks themselves use no hosted model or external service. Supply a new output directory each time. The script exits successfully only when the per-request results and expected command exit codes match, including the historical regression that should exit 1.

```sh
uv run --frozen python benchmarks/agent-check/replay.py --prepare --output "$(mktemp -d)/results"
uv run --frozen python benchmarks/agent-check/replay.py --pair agents
```

Use `--pair fastmcp-regression` or `--pair fastmcp-fix` for just one comparison. The [package lists](pins/) record the tested environment. The CLI verifies listed versions and compares every trace field across fresh workers. A changed Python patch version, distribution list, line ending or adapter file can change fingerprints. The replay script compares request verdicts and stage differences, without requiring byte-identical machine metadata.

## Agents SDK

[Issue 6801](https://github.com/openai/openai-agents-python/issues/6801) reported strict conversion requiring two mutually exclusive parameters. [PR 6830](https://github.com/openai/openai-agents-python/pull/6830) added handling for optional fields.

[The adapter](../../examples/agent-check/strict_sdk.py) uses the real SDK converter with strict mode enabled. A JSON Schema validator checks the scripted wire arguments against the converted tool declaration. Invalid calls stop there. For admitted requests a scripted model drives the real Runner into an approval pause. The adapter reads the arguments, round-trips RunState through JSON, approves the restored request and captures the actual calls to a local MCP server and their returned rows.

The report uses two tools. One has no category field, the other requires a nullable category. This preserves the difference between selecting all expenses and explicitly selecting uncategorized rows. A single optional nullable parameter can collapse these two intentions under strict mode. We do not infer that any provider can express both in that representation.

Both limits supplied is a control. The schema admits the request and the application deliberately rejects it. A schema-only check can identify the three blocked requests here. Only checking the handler would miss that the converted interface could not express them.

## FastMCP

[Issue 7775](https://github.com/PrefectHQ/fastmcp/issues/7775) describes missing required fields on tagged variants. [PR 7776](https://github.com/PrefectHQ/fastmcp/pull/7776) repaired the merge. [The fixture](../../examples/agent-check/tagged.py) uses email and desk destinations. It checks the native FastMCP schema against Pydantic validation, inspects the FastAPI-derived schema and invokes admitted tools through the in-process client. A wrong schema can still lead to the correct server refusal. The comparison reports the earliest difference as `schema`.

These results reproduce known historical differences. They do not establish a novel upstream bug, superiority over other checkers, an untested client combination, or an upgrade of a live in-progress job. Each SDK restored its own state. For mixed-version handoffs see [rollback](../rollback/).

## When can this app turn strict conversion back on?

A separate [saved approval experiment](../../examples/agent-check/handoff.py) changes the package and its configuration independently. The 0.28.0 worker uses the non-strict workaround. The 0.29.0 worker either keeps it or opts in to strict conversion. Both use the same filtered tool and the same logical request, `{"category":null}`. The strict model call also needs synthetic null placeholders for the omitted limits.

Each worker writes the received checkpoint to temporary storage, reads it back using the receiving SDK, inspects the pending approval, approves it and calls a local in-memory handler. A second model turn raises an error. The expected answer is exactly one call and rows 2 and 4.

| 0.29.0 setting | Saved schema observed | 0.28.0 to 0.29.0 | 0.29.0 to 0.28.0 |
| --- | --- | --- | --- |
| [Strict conversion off](handoff-control.json) | 1.26 | Passed | Passed |
| [Strict conversion on](handoff-strict.json) | 1.28 | Passed | Explicitly rejected |

Both workers could finish their own requests in each run. The older reader explicitly reported that it supported state schemas only up to 1.27. In this example a team needing an immediate worker rollback could keep strict conversion off until older readers are retired, or finish the newer checkpoints on compatible workers. This is a version boundary observed for this request. It does not establish a new SDK defect or silent data loss.

First prepare the Agents SDK pair above. The first command below should exit 0. The second should exit 1. The rollback command repeats each comparison with fresh workers, skips retry paths and checks both directions. The five-repeat setting applies to the independent `agent-check` comparisons.

```sh
d=examples/agent-check
p=benchmarks/agent-check/pins
compare_approval() {
  uv run --frozen codetrials rollback "$d/handoff.json" \
    --old "$d/handoff.py" --new "$d/$1.py" \
    --old-python .codetrials/agent/oa0.28.0/bin/python \
    --new-python .codetrials/agent/oa0.29.0/bin/python \
    --old-pins "$p/oa0.28.0.txt" --new-pins "$p/oa0.29.0.txt" --timeout 100
}
compare_approval keep_workaround
compare_approval handoff
```

To inspect only the [schema markers](schema-versions.json) of the three saved states, run `uv run --frozen python benchmarks/agent-check/schema_versions.py` on Linux with the prepared environments.

## Stratum

The third control uses Stratum's own MCP server from the Python MCP package. It is separate from the FastMCP versions above. The tested [server](https://github.com/AryanSaini26/CodeAtlas/blob/a73ca91ca69c83bceba3b0a7b1278c2a93d8c954/src/codeatlas/server.py) was available from an editable development installation using MCP 1.30.0. This is a local control, without a pinned SDK transition.

Use a Python installation containing Stratum and its `stratum` executable. Each temporary worker indexes 25 generated functions and obtains the full ranking from a direct lookup. It checks the ordered names and count from a second direct lookup and an in-process `mcp.call_tool` call against that ranking. The recorded arguments are those supplied to MCP. No approval is simulated.

```sh
d=examples/agent-check
py=/path/to/stratum-venv/bin/python
uv run --frozen codetrials agent-check "$d/symbols.json" \
  --old "$d/symbols.py" --new "$d/symbols.py" --old-python "$py" --new-python "$py" --json
```

To refresh the browser examples from reviewed, public JSON reports run `uv run --frozen python benchmarks/agent-check/publish.py`. This only writes the local static JavaScript data module.
