# CodeTrials Intelligence SDK (Python)

Consume the CodeTrials Intelligence Network from external tools.

```python
from codetrials_intelligence import IntelligenceClient

client = IntelligenceClient(base_url="http://localhost:8900")

# List and verify signed advisories.
for advisory in client.list_advisories():
    assert client.verify_advisory(advisory)  # uses local codetrials if available

# List, download, and verify packs.
packs = client.list_packs()
contents = client.download_pack("agent-ci-weakening-2026-07")

# Validate privacy locally, then submit an aggregate contribution.
problems = client.validate_privacy(payload)
if not problems:
    receipt = client.submit_contribution(payload)
```

## Capabilities

- `list_advisories()`, `get_advisory(id)`, `verify_advisory(dict)`
- `list_packs()`, `get_pack(id)`, `download_pack(id)`, `verify_pack(dict)`
- `drift()`, `simulate(pack_id, window=...)`
- `validate_privacy(payload)`, `submit_contribution(payload)`

Signature verification and privacy validation reuse the local `codetrials`
package when importable; `verify_*` returns `None` when it is not present.
