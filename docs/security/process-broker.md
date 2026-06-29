# Process and command broker

Classifies, enforces, and records process execution.

- **Categories**: `test_runner | linter | formatter | package_install | git_command |
  shell | network_tool | secret_tool | process_control | file_search | unknown`.
- Commands are classified **before** execution.
- `curl`, `wget`, `nc`, `ssh`, `scp` are blocked by default; `pip/npm/pnpm install` are
  approval-gated; background/daemon control (`nohup`, trailing `&`, `systemctl`, `crontab`)
  is approval-gated.
- Child processes inherit policy; the process tree, exit codes, and wall time are recorded.
- Command strings are referenced by hash only.

CLI: `kernel process latest`, `kernel process tree <cell>`, `kernel process explain <id>`.
