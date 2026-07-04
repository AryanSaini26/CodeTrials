# demo-service (Skillchain fixture repo)

A synthetic target repository used by CodeTrials Skillchain demos to show
compatibility checks and confirm-gated installs. It has a Python runtime, the
`uv` package manager, a `pytest` test framework, and a GitHub Actions CI file so
that a packaged skill/playbook is judged **compatible** and installable here.

No real service code lives here. Install output is written under
`.codetrials/skills/<name>/` when `--confirm` is passed.
