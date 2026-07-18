# v4.4.1 commercial decision gates

This sprint uses gates to prevent technical momentum from replacing market evidence.

## Market Gate A — discovery proof

Continue only when the scored discovery set shows:

- at least five meaningful current problems;
- at least three requests for technical follow-up;
- at least two named deployment or deal categories;
- at least one credible budget path.

If this gate fails, revise the ICP, message, or offer before building more product. If forty
qualified interviews produce no credible willingness to pay, stop the startup expansion.

## Market Gate B — paid pilot start

The pilot should not begin until the vendor, enterprise relying party, technical owners,
decision-maker, signed scope, price, payment status, and success criteria are recorded in private
commercial evidence.

Generate the source-free gate template and evaluator with:

```bash
uv run codetrials commercial design-partner gate-b-template --out gate-b.json
uv run codetrials commercial design-partner gate-b gate-b.json
```

## Market Gate C — commercial proof

Commercial proof requires a completed paid pilot, executive readout, and annual decision. Stronger
proof additionally includes an annual contract, authorized reference, and a second prospect entering
substantially the same motion.

Generate and evaluate the source-free gate with:

```bash
uv run codetrials commercial annual-conversion gate-c-template --out gate-c.json
uv run codetrials commercial annual-conversion gate-c gate-c.json
```

If Gate C fails, keep the human commercial task open or close the sprint as commercially unproven.
Do not treat technical readiness as annual conversion.
