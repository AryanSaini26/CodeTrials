# Runtime SDK and API

## Runtime API

Expose runtime decisions as an HTTP service (OpenAPI at `/openapi.json`).

```bash
codetrials runtime api --host 127.0.0.1 --port 8088
```

Endpoints: `POST /api/runtime/sessions`, `POST /api/runtime/actions/preflight`,
`POST /api/runtime/actions/result`, `GET /api/runtime/sessions/{id}`,
`GET /api/runtime/sessions/{id}/decisions`, `GET /api/runtime/sessions/{id}/evidence`.
Decisions return stable reason codes. Set `CODETRIALS_RUNTIME_TOKEN` to require a
bearer token; a simple per-client rate limit is applied.

## Python SDK (`sdk/python/`)

```python
from codetrials_runtime import CodeTrialsRuntime

runtime = CodeTrialsRuntime(repo_root=".", session_id="<session>")   # in-process
decision = runtime.preflight({"kind": "file_write", "path": "src/auth/session.py"})
if not decision.allow:
    raise SystemExit(decision.reason_code)
```

Pass `base_url=` instead of `repo_root=` to use the remote Runtime API.

## TypeScript SDK (`sdk/typescript/`)

A minimal `fetch`-based `CodeTrialsRuntime` client with `createSession` and
`preflight`. See `sdk/typescript/README.md`.

## Live dashboard

The `/runtime` and `/runtime/sessions/<id>` pages show the live action timeline,
decisions, blast-radius budget meter, approvals, staged diffs, and evidence
summary. Run `codetrials dashboard`.
