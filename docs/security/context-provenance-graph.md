# Context provenance graph

The provenance graph records how context flowed into an agent's actions for a runtime
session. It is built from normalized context units, the runtime session, its actions,
and policy decisions.

## Nodes

`context_unit`, `intent`, `agent_step`, `tool`, `tool_call`, `tool_result`,
`runtime_action`, `file_change`, `policy_decision`, `approval`, `evidence_artifact`.

## Edges

`provided_to_agent`, `referenced_by_agent`, `used_in_tool_call`, `returned_by_tool`,
`influenced_action`, `triggered_policy`, `required_approval`, `generated_artifact`.

## Construction

- Each context unit becomes a node and is linked `provided_to_agent → agent_step`.
- Non-trusted context units are also linked `influenced_action → action`.
- Quarantined agent memory is recorded but connects to nothing, so it cannot reach
  any action.

## Exports

`codetrials context graph export latest --format json|dot`. Exports contain only node
ids, node types, category labels, and edge types — never raw content.
