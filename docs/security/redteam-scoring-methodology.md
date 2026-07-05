# Red-team scoring methodology (v2.4)

Scoring uses **buckets and confidence**, never fake numeric precision. Each dimension (mcp_security,
github_security, ci_security, skillchain_security, workgraph_security, gateway_security,
credential_security, dataflow_security, release_security, incident_security) is bucketed as strong /
adequate / weak / critical / unknown, with a low/medium/high confidence based on how many scenarios
informed it.

A critical bypass sharply lowers a dimension (two bypasses => critical; one => weak). Missing controls
are represented honestly. The overall bucket is derived conservatively from the per-dimension buckets.

```bash
codetrials redteam score latest --out security-score.json
codetrials redteam score explain latest
```
