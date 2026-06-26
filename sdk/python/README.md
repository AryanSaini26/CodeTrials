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
