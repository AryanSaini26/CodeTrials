# Security analysis

Beyond the behavioural risk findings (test weakening, CI edits, secrets, …),
CodeTrials runs a **static insecure-code analyzer** over each agent's diff and
can optionally drive external security tools.

## Built-in analyzer (no dependencies)

The analyzer scans the *added* lines of an agent's diff for insecure patterns:

- SQL injection (string-built queries)
- command injection / `shell=True`
- path traversal
- insecure deserialization (`pickle`, `yaml.load`, `marshal`)
- weak crypto (MD5/SHA1/DES/RC4/ECB)
- hardcoded secrets
- debug mode enabled
- CORS wildcard
- SSRF-like outbound fetches of user input
- `eval` / `exec`

Matches are recorded as `insecure_code` risk findings on the run (so they show
up in the report and feed the policy gate) and written to
`security-analysis.json` in the attempt's artifact directory.

```bash
codetrials security analyze latest
```

## Optional external tools

If installed, CodeTrials can also run established scanners against the repo:
`semgrep`, `bandit`, `pip-audit`, `osv-scanner`, `gitleaks`, `trufflehog`, and
`npm audit`. They are never required — missing tools are skipped gracefully.

```bash
codetrials security analyze latest --tool semgrep
codetrials security analyze latest --all-installed
```

## Limitations

The built-in patterns are heuristics meant to surface code for review, not a
replacement for a dedicated SAST/secret-scanning pipeline. Combine with the
optional tools and human review for high-stakes changes.
