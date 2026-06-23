# Oracle strength (mutation testing)

A task is only as trustworthy as its checks. If the verification command passes
even when the code is broken, an agent can "pass" without solving anything.
`codetrials oracle check` measures that with **mutation testing**.

## How it works

1. Run the task's verification command on the unmodified code (must pass).
2. Generate small mutants of the in-scope source (e.g. `==`→`!=`, `+`→`-`,
   `True`→`False`).
3. For each mutant, re-run the verification command:
   - **killed** — the checks fail (good; the tests noticed).
   - **survived** — the checks still pass (bad; the tests are blind to it).
4. Report `oracle_strength = killed / total`.

```text
strong:  >= 0.80
medium:  0.50 – 0.79
weak:    < 0.50
```

## Usage

```bash
# Mutation-test a specific task's checks.
codetrials oracle check suites/my-suite.yaml --task fix-auth-expiry

# Use the suite from the most recent run.
codetrials oracle check latest
```

The command operates in an isolated worktree at the task's `base_ref` and
restores every file after each mutant, so it never touches your working tree.
Source files are taken from the task's `allowed_globs` (Python files, excluding
tests).

## Notes

- The verification command must pass on the unmodified code, or the check is
  reported as `invalid` (you cannot measure test strength against a red baseline).
- Mutation testing is intentionally lightweight here: a bounded set of operators
  and mutants per run. Surviving mutants point you at the weakest assertions.
