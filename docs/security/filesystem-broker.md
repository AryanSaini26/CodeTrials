# Filesystem broker

Controls and records file reads/writes/deletes/renames/chmods inside an execution cell.

- **Categories**: `source | test | ci | secret | dependency | infra | unknown`.
- **Reads**: secret-like paths (`.env`, `~/.ssh`, `~/.aws`, `*.pem`, credential stores,
  docker socket, `/etc/shadow`, path traversal) are **blocked** by default.
- **Writes**: CI, infra, auth, payment, and test writes are policy-controlled
  (`require_approval` or `block`).
- **Privacy**: public reports use a `path_category` and a SHA-256 `path_hash` only — never
  a raw path.

CLI: `kernel fs latest`, `kernel fs diff <cell>`, `kernel fs explain <event_id>`.
