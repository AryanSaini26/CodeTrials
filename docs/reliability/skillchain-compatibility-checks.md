# Skillchain compatibility checks

`compatibility check <pkg> --repo <dir>` judges whether a package fits a target repo, returning
`compatible`, `partially_compatible`, `incompatible`, or `unknown`.

Repo signals detected: languages (python/js/go/rust), package managers (uv/poetry/pip/npm), test
frameworks (pytest/jest), CI systems (github_actions/gitlab/circleci), and whether the repo has an
AgentOps/WorkGraph control plane. The checker matches these against the package's permission
categories and required guardrails.

A sensitive package (human-required guardrail) installed into a repo without a CodeTrials control
plane is **incompatible**; a package that wants tests or CI in a repo lacking them is **partially
compatible**. Output carries repo-signal categories and buckets only — never file contents.
