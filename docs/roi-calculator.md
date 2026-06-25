# ROI calculator

Help a team justify CodeTrials with a transparent, editable worksheet — every
number comes from explicit assumptions, not a black box.

```bash
codetrials roi worksheet --out codetrials.roi.yaml   # editable assumptions
codetrials roi calculate latest --worksheet codetrials.roi.yaml
```

## Inputs (assumptions)

Developer hourly cost, average review time, agent PRs/month, manual PRs replaced,
failure-review penalty, security-incident cost estimate, agent cost/month, and
CodeTrials cost/month. When a real run exists, the **block rate** and **security
finding rate** are pulled from your local history to ground the estimate.

## Outputs

- Estimated time saved (hours/month)
- Monthly review cost for agent PRs
- Cost per trusted PR
- Wasted agent spend (on blocked work)
- Risk-reduction summary
- Payback period (months)

Every output is clearly labelled an **estimate based on your assumptions**, not a
guarantee. The ROI summary is also included in the partner report and the hosted
dashboard's report ROI page.
