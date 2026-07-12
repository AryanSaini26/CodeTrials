# CodeTrials v3.2 — Source-Free UI Rules

The product UI is source-free by construction. It renders only view models already reduced to
categories, buckets, hashes, and reason codes by `src/codetrials/product/data.py`, and every page is
guarded by `find_forbidden_keys` in tests.

## Never show

```text
source code            raw diffs             raw logs
raw traces             raw prompts           raw completions
raw terminal output    raw tool responses    file paths
repo names             company names         usernames
emails                 URLs                  secrets
tokens                 customer data         fake customer names
fake logos             fake revenue          fake testimonials
fake production claims  fake compliance claims
```

## Allowed

```text
agent category         source system category  tool category
permission category    data label              decision category
risk bucket            incident category       gap category
proof status           reason code             artifact hash
proof signature        redacted summary        local_demo label
sample label
```

## Enforcement

1. `product/data.py` builds view models from console/demo state and drops any non-allowed field.
2. Every component `escape()`s dynamic values.
3. Tests assert `find_forbidden_keys(view_model) == []` and scan rendered HTML for forbidden
   substrings and fake-claim phrases.
4. Every product page shows a persistent source-free banner and a visible `local_demo` / `sample`
   label.

## Honesty rules

- No fake customers, logos, testimonials, revenue, production usage, or compliance/certification
  claims.
- The proof viewer states plainly what a proof does **and does not** verify, and its limitations.
- Demo data is labeled `local_demo`; report samples are labeled `sample`.
