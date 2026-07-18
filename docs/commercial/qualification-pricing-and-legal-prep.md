# Qualification, pricing, and legal preparation

Phase 4 adds strict qualification, pricing/concession rules, and human-review templates.

## Qualification

Generate a template:

```bash
uv run codetrials commercial offer qualification-template --out qualification.json
```

Evaluate it:

```bash
uv run codetrials commercial offer qualification-check qualification.json
```

Required conditions:

- real protected workflow;
- real enterprise security or platform owner;
- real deployment blocker or material concern;
- named technical champion;
- named decision-maker;
- timeline;
- budget discussion;
- willingness to sign scope;
- willingness to pay;
- accepted data boundary.

## Pricing and concession rules

```bash
uv run codetrials commercial offer pricing-rules --out pricing-rules.json
```

Discounts require return commitments such as reference permission, product feedback, partner
introduction, or multi-year intent. Do not discount solely because a prospect asks, and do not
promise unlimited custom work.

## Templates

```bash
uv run codetrials commercial offer templates --out commercial-offer-templates
```

All templates are drafts and require human legal review before use.
