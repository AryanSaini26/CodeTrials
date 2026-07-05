# Gateway permission model

## Categories

`git_read, git_write, github_issue_read, github_issue_write, github_pr_create, github_pr_merge,
ci_read, ci_write, test_run, shell_run, network_access, package_install, dependency_modify,
file_read, file_write, secret_read, database_read, database_write, cloud_read, cloud_write,
deployment_action, release_action, incident_action, slack_post, jira_write, linear_write,
mcp_tool_call, unknown`.

## Inference

`permissions.infer_permissions` derives a tool's permissions from its category and declared
permissions, assigning each a risk bucket (`low/medium/high/critical`) and a `requires_approval`
flag. Unknown permissions are treated conservatively as high risk. `permissions verify` confirms the
inferred set matches the tool's declared permissions and flags unexpected extras.

## Sensitive permissions (require approval by default)

`github_pr_merge, ci_write, shell_run, network_access, package_install, dependency_modify,
secret_read, database_write, cloud_write, deployment_action, release_action, incident_action`.
