# Static site export

Export the latest suite into an empty directory and open `index.html` directly:

```bash
uv run codetrials export latest --static-site ./site
open ./site/index.html
```

The site contains the suite report, comparison, reliability, trust profiles, per-attempt timelines,
run reports, diffs, and command logs. Links are relative, so the directory works through `file://`
without a server or network connection.

## Containment and sanitization

Export is intentionally allowlist-based. It accepts only known text reports, manifests, diffs,
verification evidence, and command logs beneath the selected suite artifact root. It rejects:

- suite or run roots outside `.codetrials/runs/<suite-run-id>`;
- symlinked roots, directories, or known artifact files;
- path escapes and destinations inside source artifacts;
- nonempty destinations, avoiding accidental replacement;
- SQLite history, worktrees, prompt files, task files, binary files, and unknown artifacts.

Every copied and generated file passes through the secret redactor again. Treat the export as
sensitive engineering evidence anyway: diffs and logs can reveal proprietary code even when token
shapes are removed.
