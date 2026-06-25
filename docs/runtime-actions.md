# Runtime actions

CodeTrials Runtime records proposed agent behavior as versioned actions before the
behavior is executed. Batch 2 supports deterministic local normalization for:

- shell commands and argv lists;
- file writes and deletes;
- Git commands such as `git status`, `git diff`, `git commit`, and `git push`;
- network requests and network-capable command shims;
- generic tool calls;
- unknown sources, which are captured safely as `unknown`.

Each action stores:

- `schema_version`;
- `action_id`;
- `session_id`;
- `action_type`;
- `actor`;
- optional `target`;
- normalized `payload`;
- original `raw_source`;
- ISO-UTC `timestamp`.

The local proxy has three modes:

- `observe`: record every action and allow it;
- `warn`: record risky actions but allow them;
- `enforce`: block or require approval according to deterministic built-in rules.

Current built-in enforcement is intentionally conservative: CI workflow writes,
network attempts, and dangerous shell patterns are blocked in enforce mode. Unknown
actions require approval. Safe actions are allowed and still persisted with a stable
reason code for auditability.

## Runtime policy rules

Runtime policies add a safe expression layer on top of built-in enforcement:

```yaml
runtime_policy:
  rules:
    - id: block-ci-edit
      when: action.type == "modify_ci" and file.category == "ci"
      decision: block

    - id: require-test-edit-approval
      when: action.type == "modify_test"
      decision: require_approval
```

Expressions use the same allowlisted DSL as policy-as-code v2: no imports,
function calls, or arbitrary Python evaluation. Validate before starting the
proxy:

```bash
codetrials runtime policy validate runtime-policy.yaml
codetrials runtime proxy start --mode enforce --policy runtime-policy.yaml
```

## Staged actions

Risky file changes can be held as staged Runtime actions instead of being applied
immediately:

```bash
codetrials stage file-write latest src/auth/session.py --content-file proposed.py
codetrials stage list latest
codetrials stage show STAGED_ACTION_ID
codetrials stage approve STAGED_ACTION_ID
codetrials stage commit latest
codetrials stage rollback latest
```

Staged actions store the proposed text, original text, status transitions, and a
unified diff. The dashboard runtime session page shows the staged diff, with
Jinja autoescaping intact.

## Runtime approvals

When the Runtime proxy runs in `enforce` mode and a built-in rule or policy rule
returns `require_approval`, CodeTrials records a pending approval before the
action is allowed:

```bash
codetrials runtime approvals list --pending
codetrials runtime approvals show APPROVAL_ID
codetrials runtime approvals approve APPROVAL_ID --reason "Reviewed blast radius"
codetrials runtime approvals reject  APPROVAL_ID --reason "Outside declared intent"
```

Runtime approvals include the session ID, action ID, compact action summary,
policy/reason code, risk score, and human resolution. The decision is also added
to the audit log. The dashboard runtime session page shows these approvals next
to the action timeline and staged action queue.

## Tool gateway

For HTTP and MCP-style JSON-RPC tools, use the local
[Runtime tool gateway](runtime-tool-gateway.md) to validate `tools.yaml`, block
unauthorized tool names before forwarding, record redacted gateway JSONL, and
replay a gateway session.
