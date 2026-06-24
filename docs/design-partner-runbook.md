# Design-partner runbook (delivering a private benchmark)

A step-by-step playbook for delivering a paid/concierge private benchmark report.

## 1. Intro call (15 minutes)

- Which agents do they use? (Claude Code, Codex, Copilot, Cursor, Devin, …)
- Which repos/tasks matter most?
- What is their risk tolerance and which areas are sensitive (auth, payments,
  infra)?

## 2. Set up the engagement

```bash
codetrials partner init <name>
codetrials partner collect-repo-info <name>   # send them the checklist
```

## 3. Build the suite

Mine real history into gold-quality tasks (or use their suite):

```bash
codetrials generate-suite --from-github <org/repo> --quality gold --limit 30 --out suites/<name>.yaml
codetrials suite audit suites/<name>.yaml
codetrials leakage scan suites/<name>.yaml --fail-on-leak
```

## 4. Run the benchmark

```bash
codetrials run suites/<name>.yaml --agents codex,claude,copilot,cursor \
  --attempts 3 --sandbox hardened-docker --policy codetrials.policy.yaml
```

## 5. Generate and deliver

```bash
codetrials partner report latest --name "<Company>" --out <name>-report.html
codetrials partner anonymize latest --out <name>-anonymized.json
```

Walk through the findings, then ask: *would you pay for this monthly?* Convert
interested teams to the self-hosted beta.

## Quality bar

- Every task is gold/silver (run `suite audit`).
- No leakage (`leakage scan` clean).
- Report sections filled, recommendations specific.
- Anonymized export reviewed before it leaves your machine.
