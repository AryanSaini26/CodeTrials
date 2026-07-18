# v4.4.1 illustrative CAD one-million ARR model

These are planning scenarios only. They are not achieved revenue, not a forecast, and not a promise
that CodeTrials can close or retain customers at these levels.

| Scenario | Enterprise customers | Enterprise average ACV | Vendor subscriptions | Vendor average ACV | Illustrative ARR |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 10 | CAD 100,000 | 0 | CAD 0 | CAD 1,000,000 |
| B | 6 | CAD 125,000 | 10 | CAD 30,000 | CAD 1,050,000 |
| C | 4 | CAD 175,000 | 10 | CAD 40,000 | CAD 1,100,000 |

The model matters only after paid-pilot evidence shows repeatability:

- similar ICP;
- similar buyer;
- similar protected workflow;
- similar pilot scope;
- similar pricing structure;
- customer-specific work below approximately thirty percent;
- at least one annual decision recorded.

Generate the machine-readable model with:

```bash
uv run codetrials commercial repeatability million-arr-model
```
