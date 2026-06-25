# Runtime intent and blast-radius budgets

Runtime intent certificates bind a session to the user’s request. They are
deterministic JSON records created from raw text:

```bash
codetrials intent create \
  --raw "Fix auth token expiry without changing CI or dependencies" \
  --repo . \
  --out intent.json

codetrials intent explain intent.json
codetrials runtime session create --agent codex --intent-file intent.json
```

Intent extraction is conservative. It can narrow permissions by identifying
allowed domains such as `auth` and forbidden domains such as `ci`, `infra`,
`payments`, and `dependencies`; it does not expand static policy permissions.

Blast-radius budget usage is tracked from persisted Runtime actions:

```bash
codetrials runtime budget show latest
codetrials runtime budget explain latest
```

The first enforcement hook lives in the Runtime proxy. In `enforce` mode, actions
that target forbidden intent domains or exceed session budgets are blocked before
execution and recorded with stable reason codes.
