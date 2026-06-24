# Runbook: benchmark delivery checklist

Run through this before sending a private report.

## Suite quality

- [ ] `codetrials suite audit suites/<name>.yaml` — tasks are gold/silver
- [ ] `codetrials leakage scan suites/<name>.yaml --fail-on-leak` — no leakage
- [ ] At least 20 tasks, 3+ agents, 3 attempts each

## Run integrity

- [ ] Ran under `--sandbox hardened-docker`
- [ ] Policy applied (`--policy codetrials.policy.yaml`)
- [ ] Public **and** hidden checks present
- [ ] `codetrials evidence build latest` and `evidence verify latest` pass

## Report quality

- [ ] Executive summary names the safest agent and the riskiest behavior
- [ ] Recommendations are specific (allow / review / block per agent)
- [ ] 30-day rollout plan is filled in
- [ ] `codetrials partner anonymize latest` reviewed — no repo names, paths,
      usernames, or secrets

## Handoff

- [ ] Walkthrough call booked
- [ ] Asked the "would you pay?" question
- [ ] Logged the lead / next step
