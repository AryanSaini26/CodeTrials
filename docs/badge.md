# Trust badges

A product-led growth loop: a shareable "CodeTrials Verified" badge that links
back to a public report.

```bash
codetrials badge generate latest --out badge.svg
codetrials badge verify <suite_run_id> --token <token>
```

## Output

`badge generate` prints a Markdown snippet you can drop into a README:

```markdown
[![CodeTrials Verified](https://codetrials.dev/badge/<report-id>.svg)](https://codetrials.dev/badge/<report-id>)
```

It also prints a **verification token** and can write an inline SVG. The token is
a deterministic hash of the suite run's id, status, and average score, so
`badge verify` confirms a badge actually corresponds to a recorded run — public
reports never expose the badge unless you enable it.

Pair with the public report CTA so a badge invites others to "run this benchmark
on your repo."
