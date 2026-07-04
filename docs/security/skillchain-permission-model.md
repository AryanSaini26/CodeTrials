# Skillchain permission model

## Categories

`read_repo, write_repo, run_tests, run_shell, network_access, read_env, write_files, modify_ci,
modify_dependencies, modify_auth, modify_payment, modify_infra, use_mcp_tools, open_pr,
release_action, incident_action, unknown`.

## Inference

`permissions.infer_permissions` combines **declared** manifest permissions with **inferred** signals
detected in content (shell blocks, file writes, CI/dependency/auth/payment/infra references, network
access, env access, MCP/tool references, PR/release/incident actions). Each permission gets a risk
bucket (`low/medium/high/critical`) and a `requires_approval` flag; unknown permissions are treated
conservatively as high risk.

## Sensitive permissions (always require approval)

`run_shell, network_access, read_env, modify_ci, modify_dependencies, modify_auth, modify_payment,
modify_infra, release_action, incident_action`.

## Policy

`permissions policy init/validate` generates and checks a permission policy (`auto_allow`,
`require_approval`, `block`). The registry policy engine's `permission_approval_threshold` decides
when an inferred risk bucket forces `package_install_requires_approval`.
