# v4.4.1 discovery qualification scorecard

Every qualified discovery conversation should be scored using ten 0–5 dimensions:

- pain severity;
- pain recency;
- business consequence;
- current workaround;
- buyer authority;
- budget availability;
- deployment timeline;
- technical fit;
- willingness to pilot;
- willingness to pay.

The public scorecard stores only category buckets and booleans. Real names, companies, notes,
customer systems, source code, URLs, emails, and deal details belong only in
`.codetrials/commercial/private/`.

Useful commands:

```bash
uv run codetrials commercial discovery score-template --out scorecard.json
uv run codetrials commercial discovery score scorecard.json
uv run codetrials commercial discovery gate-a scorecards.json
```

Market Gate A may continue only if source-free scored interviews show at least:

- five meaningful current problems;
- three technical follow-up requests;
- two named deployment/deal categories;
- one credible budget path.

If the gate fails, do not build more product. Revise the ICP, message, or offer and conduct another
twenty qualified interviews.
