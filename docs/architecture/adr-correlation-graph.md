# ADR correlation graph

`src/codetrials/adr/correlate.py` links detections that share context into a graph, then groups
connected detections into incident candidates (clusters).

## Links

```text
same_agent            same_session          same_tool
same_credential_lease same_workgraph_node   same_github_pr_bucket
same_mcp_server_bucket same_data_flow_path  same_redteam_scenario
same_incident_fingerprint
```

Nodes are detections (unique per session + detection name). Edges connect detections that share a
link type, each carrying a confidence bucket. Connected components form clusters.

## Confidence

- A singleton detection is a **low**-confidence cluster.
- A multi-detection cluster sharing `same_session` or `same_agent` is **medium**, or **high** when it
  also shares another link type.
- Weak or conflicting correlations are represented honestly with low confidence, never inflated.

## Incidents

`src/codetrials/adr/incidents.py` turns each cluster into an ADR incident. The headline incident
category is chosen by a fixed severity priority (for example a secret-exfiltration or tool-poisoning
detection outranks a CI-suppression detection), not alphabetically. Critical detections create
critical incidents; reason codes are attached per detection category.
