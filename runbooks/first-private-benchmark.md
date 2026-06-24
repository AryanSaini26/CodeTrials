# Runbook: first private benchmark

End-to-end steps to deliver value to your first user.

1. **Intro call (15 min).** Which agents do they use? Which repos/tasks matter?
   What's their risk tolerance?
2. **Set up.** `codetrials partner init <name>` and send them
   `partner collect-repo-info <name>`.
3. **Build the suite.** `codetrials generate-suite --from-github <org/repo>
   --quality gold --limit 30 --out suites/<name>.yaml`, then `suite audit` and
   `leakage scan --fail-on-leak`.
4. **Run.** `codetrials run suites/<name>.yaml --agents codex,claude,copilot,cursor
   --attempts 3 --sandbox hardened-docker --policy codetrials.policy.yaml`.
5. **Report.** `codetrials partner report latest --name "<Company>" --out
   <name>-report.html` and `codetrials partner anonymize latest --out
   <name>-anonymized.json`.
6. **Walk through findings.** Where should each agent be allowed / reviewed /
   blocked?
7. **Ask the money question.** "Would you pay for this monthly?"
8. **Convert.** Move interested teams to the [self-hosted beta](../docs/self-hosted-beta.md).

See the [delivery checklist](benchmark-delivery-checklist.md) before sending the
report.
