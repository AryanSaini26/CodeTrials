# Security policy

## Reporting a vulnerability

If you find a security issue in CodeTrials, please report it privately:

- Open a GitHub security advisory on the repository, or
- Email the maintainer at aryan.26.saini@gmail.com.

Please do not open a public issue for undisclosed vulnerabilities. We aim to
acknowledge reports within a few days.

## Scope and model

CodeTrials runs agents and configured commands that you provide. It is a testing
harness, not a containment boundary for arbitrary malicious code:

- The default **worktree** sandbox isolates code changes, not the process.
- The **Docker** sandbox provides stronger process/environment isolation but is
  not a perfect security boundary; treat untrusted agents and code carefully.
- Only env vars listed in `pass_env` are forwarded, and their values are redacted
  from captured output. Secret-like values are scanned and redacted in memory
  before any artifact is written.

See [docs/security.md](docs/security.md), [docs/security-threat-model.md](docs/security-threat-model.md),
and [docs/data-handling.md](docs/data-handling.md) for details.

## Supported versions

CodeTrials is pre-1.0 and ships fixes on the latest `main`. Pin a commit or tag
for reproducibility.
