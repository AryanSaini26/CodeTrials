# CodeTrials Runtime SDK (Python)

Preflight agent actions against a local runtime proxy (in-process) or a remote
Runtime API.

```python
from codetrials_runtime import CodeTrialsRuntime

# In-process (no server): evaluate against the local repo + proxy.
runtime = CodeTrialsRuntime(repo_root=".", session_id="<session>")
decision = runtime.preflight({"kind": "file_write", "path": "src/auth/session.py"})
if not decision.allow:
    raise SystemExit(f"blocked by CodeTrials: {decision.reason_code}")

# Remote (against `codetrials runtime api`):
remote = CodeTrialsRuntime(base_url="http://localhost:8088", session_id="<session>")
remote.preflight({"kind": "shell_command", "command": "rm -rf build"})
```

## Incident forensics

```python
from codetrials_incident import IncidentClient

incidents = IncidentClient(base_url="http://localhost:8765")
ingested = incidents.ingest_incident(signal_payload)
incident_id = ingested["incident"]["incident_id"]
incidents.link_incident_to_release(incident_id, release_payload)
incidents.analyze_ai_change_attribution(incident_id)
incidents.generate_recovery_plan(incident_id)
incidents.generate_postmortem(incident_id)
proof = incidents.get_incident_proof(incident_id)
incidents.verify_incident_proof(proof["proof"]["proof_id"])
```

## Launch Kit

```python
from codetrials_launch import LaunchClient

launch = LaunchClient(repo_root=".")
launch.create_launch_intake(profile="appsec")
launch.score_launch_intake()
launch.generate_launch_scope(profile="github-mcp-ci")
launch.generate_mutual_action_plan()
launch.generate_success_criteria()
launch.build_launch_assessment()
launch.generate_launch_proposal(tier="design-partner")
launch.generate_launch_email(persona="appsec")
launch.generate_launch_linkedin(persona="platform_lead")
launch.generate_pilot_summary()
launch.draft_case_study()
print(launch.get_launch_readiness()["state"])
```
