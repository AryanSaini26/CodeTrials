# Lead capture

The hosted backend can optionally collect private-benchmark interest via a simple
endpoint — no growth hacks, just a form target.

```http
POST /api/v1/leads
Content-Type: application/json

{
  "name": "Dana Dev",
  "email": "dana@acme.test",
  "company": "Acme",
  "repo_hosting": "github",
  "agents_used": "claude, codex",
  "team_size": "20",
  "interest": "private benchmark"
}
```

`email` is required; everything else is optional. The endpoint stores the lead in
the backend's `leads` table and returns `{"id": ..., "status": "received"}`.

If you don't run the backend, the primary CTA still works: open an issue with the
**`private-benchmark`** label or email the address in
[request a private benchmark](request-private-benchmark.md).
