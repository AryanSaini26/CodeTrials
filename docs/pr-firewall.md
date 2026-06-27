# CodeTrials AI Agent PR Firewall

The AI Agent PR Firewall is the merge-facing product layer for AI-generated
software changes. It classifies a pull request, runs the PR gate, produces
policy-proof and Agent Change Verification artifacts, and renders the payloads a
GitHub required check or PR comment would use.

This release is local-first and fixture-friendly. It does not call the GitHub
API; install and uninstall are dry-run by default.

## Install plan

```bash
codetrials firewall install github \
  --repo AryanSaini26/CodeTrials \
  --policy codetrials.policy.yaml
```

Re-run with `--confirm` to write the local workflow file. Remote branch
protection and GitHub App settings still require human/operator confirmation.

## Evaluate a PR

```bash
codetrials firewall evaluate-pr \
  --repo AryanSaini26/CodeTrials \
  --pr 123 \
  --diff-file pr.diff \
  --mode enforce
```

Artifacts are written under `.codetrials/firewall/<owner>__<repo>/pr-<number>/`:

- `firewall-result.json`
- `acv-package.json`
- `policy-proof.json`
- `github-check.json`
- `pr-comment.md`

`--mode warn` reports blocks without failing the command. `--mode enforce`
returns nonzero when the firewall verdict is `block`.

## Comment, doctor, status, uninstall

```bash
codetrials firewall comment --repo owner/repo --pr 123 --diff-file pr.diff --out comment.md
codetrials firewall doctor github --repo owner/repo
codetrials firewall status --repo owner/repo
codetrials firewall uninstall github --repo owner/repo
```

The uninstall command prints a safe removal plan and never deletes historical
run artifacts by default.
