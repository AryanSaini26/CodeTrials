# CodeTrials Incident SDK (Python)

Public-safe client for the local CodeTrials incident-forensics API.

```python
from codetrials_incident import IncidentClient

client = IncidentClient(base_url="http://localhost:8765")
ingested = client.ingest_incident(signal_payload)
incident_id = ingested["incident"]["incident_id"]

client.link_incident_to_release(incident_id, release_payload)
client.build_incident_timeline(incident_id)
client.build_causal_graph(incident_id)
client.analyze_ai_change_attribution(incident_id)
client.generate_recovery_plan(incident_id)
client.generate_postmortem(incident_id)
proof = client.get_incident_proof(incident_id)
client.verify_incident_proof(proof["proof"]["proof_id"])
```

The API returns redacted public artifacts only.
