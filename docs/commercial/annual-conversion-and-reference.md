# v4.4.1 annual conversion and reference creation

This phase starts only after a paid continuous-assurance pilot has been completed and an executive
readout has been delivered. CodeTrials can prepare the evidence structure, but Aryan must present
the annual options, negotiate the contract, and obtain any reference permission.

## Annual option rule

Offer only packages supported by observed pilot value:

- vendor assurance subscription;
- enterprise Assurance Receiver;
- combined bilateral deployment;
- additional protected workflows;
- additional business units or relying parties;
- continuous evidence refresh;
- annual reassessment.

Real proposal details, pricing, procurement notes, contract comments, and names stay under
`.codetrials/commercial/private/contract-status/`.

## Honest case-study boundary

A case study requires written permission before any customer category, quote, purchase decision, or
pilot result can be used externally. Do not fabricate ROI, prevented incidents, production outcomes,
or customer quotes. Public artifacts may summarize only approved categories and buckets.

## Commands

```bash
uv run codetrials commercial annual-conversion options
uv run codetrials commercial annual-conversion contract-tracker
uv run codetrials commercial annual-conversion case-study-template
uv run codetrials commercial annual-conversion gate-c-template --out gate-c.json
uv run codetrials commercial annual-conversion gate-c gate-c.json
uv run codetrials commercial annual-conversion pack --out annual-conversion-pack
```

`gate-c` records whether the sprint has commercial proof. Strong commercial proof additionally
requires an annual contract, reference permission, and a second prospect entering substantially the
same motion.
