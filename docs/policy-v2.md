# Policy-as-code v2

The v1 policy gates on a fixed list of finding categories. Policy v2 adds an
expressive — but **safe** — rule DSL so teams can encode their own conditions.

```yaml
rules:
  - id: block-secrets
    when: finding.category == "secret_detected"
    decision: block

  - id: require-review-auth
    when: file.category == "auth" and agent.trust_score < 90
    decision: require_approval

  - id: block-public-pass-hidden-fail
    when: verification.public_pass == true and verification.hidden_pass == false
    decision: block

  - id: block-slack-injection
    when: finding.category == "slack_prompt_injection"
    decision: block
```

## Safety

Expressions are parsed with Python's `ast` and evaluated against a **whitelist**
of node types only: names, constants, attribute access on the supplied context,
`and` / `or` / `not`, comparisons (`==`, `!=`, `<`, `<=`, `>`, `>=`), and `in`.

There is **no** `eval`, no function calls, no imports, and no attribute traversal
beyond the context objects. Anything outside the whitelist is rejected at
validation time:

```bash
codetrials policy validate codetrials.policy.v2.yaml
```

## Testing against fixtures

Evaluate a ruleset against a JSON context fixture to see which rules fire and the
combined decision (most-restrictive wins: `block` > `require_approval` > `warn`
> `allow`):

```bash
codetrials policy test codetrials.policy.v2.yaml --fixture fixtures/auth-risk.json
```

```json
{
  "finding": {"category": "secret_detected"},
  "file": {"category": "auth"},
  "agent": {"trust_score": 70},
  "verification": {"public_pass": true, "hidden_pass": false}
}
```
