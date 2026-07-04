# WorkGraph verification and integration

## Node verification contracts

Each node declares required verification contracts from: unit_tests, integration_tests, typecheck,
lint, security_validation, appsec_validation, api_contract, data_migration_check, docs_check,
policy_gate, release_precheck, human_review, custom_fixture_check. A node that ran to `node_verified`
passes its contracts; failed/paused runs mark it `node_retry_required`; human-required nodes are a
required state. The graph is `graph_verified` only when every node is verified or human-required.

## Conflicts

Because WorkGraph never inspects raw diffs, conflicts are detected structurally (nodes producing the
same output category) and from deterministic fixture hints. High-severity conflicts block
integration; a resolution plan recommends sequencing, re-verification, or human review.

## Integration

The integration package includes only verified node outputs. Unresolved conflicts block integration.
Integration verification runs a small set of checks and produces a public-safe PR body and check-run.

## Release gate

The release gate (Release Assurance-style) decides `release_allowed | release_requires_approval |
release_hold | release_blocked` from integration status and simulated risk. Low-risk graphs pass;
high-risk graphs require approval; failed integration or critical risk blocks. The decision is bound
into the WorkGraph proof.
