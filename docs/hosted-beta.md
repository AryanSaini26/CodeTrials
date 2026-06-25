# Multi-tenant hosted beta

The hosted backend supports multiple organizations and projects, so a team can
upload and browse reports scoped to their org — without source code ever leaving
their machine.

## Backend endpoints

| Method & path | Purpose |
|---|---|
| `POST /api/v1/orgs` | Create an org; returns an org-scoped token |
| `GET  /api/v1/orgs` | List orgs |
| `GET  /api/v1/me` | The org the token belongs to |
| `POST /api/v1/projects` | Create a project (org token required) |
| `GET  /api/v1/projects` | List the org's projects |
| `POST /api/v1/reports` | Upload a redacted report scoped to the org |
| `GET  /api/v1/reports` | List the org's reports |

## Tenancy & isolation

- Creating an org returns an **org-scoped API token** and an `owner` membership.
- Tokens are hashed (SHA-256); only the org they belong to is accessible.
- Reports are scoped by `org_id` — `GET /api/v1/reports` **never** returns
  another org's reports (covered by a cross-org isolation test).
- Roles: `owner`, `admin`, `developer`, `viewer`, `runner` (membership model in
  place for future enforcement).

The single-tenant `POST /api/v1/uploads` path still works for offline/local use,
so existing flows are unchanged.
