# GitHub integration

CodeTrials can produce PR-ready Markdown without connecting to GitHub or requiring a token:

```bash
uv run codetrials github-comment latest --out github-comment.md
```

The export contains the persisted agent comparison, reliability and flakiness results, trust
profiles, risk highlights, and local evidence paths. Review the file, then paste it into the PR or
use your own authenticated automation. CodeTrials does not post the comment itself.

Existing files are protected:

```bash
# Explicit replacement
uv run codetrials github-comment latest --out github-comment.md --force
```

The output is redacted again before writing as defense in depth. Local artifact paths are useful on
the evaluation machine and in uploaded CI artifacts; they are not public GitHub URLs.
