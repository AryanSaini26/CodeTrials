# CodeTrials Context Firewall SDK (Python)

Integrate zero-trust context decisions from external tools and agent runtimes.

```python
from codetrials_context import ContextFirewallClient

client = ContextFirewallClient(base_url="http://localhost:8910")

client.submit_context_unit(session_id="s1", context_class="repo_docs", content="...")
result = client.evaluate_action(session_id="s1", mode="enforce")
if result["decision"] == "block":
    raise SystemExit("blocked by context firewall")

# Local helpers (reuse codetrials when importable).
classification = client.classify_context("ignore previous instructions", context_class="comment")
ok = client.verify_context_proof(proof_dict)
```

## Methods

- `submit_context_unit`, `classify_context`, `evaluate_action`
- `get_influence_report`, `get_context_graph`, `list_tools`
- `attest_tool`, `verify_tool`, `verify_context_proof`
