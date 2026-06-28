# Context Firewall demo script

A deterministic, no-API-key walkthrough.

```bash
# 1. Inventory and attest tools.
codetrials tools inventory --repo .
codetrials tools policy compile --repo .

# 2. Inspect MCP servers for poisoning.
codetrials mcp inspect

# 3. Run the deterministic demo lab.
codetrials context-demo run all
codetrials context-demo report latest --out context-demo-report.html

# 4. Run the adversarial attack suite.
codetrials context-attack run all
codetrials context-attack report latest --out context-attack-report.html

# 5. Evaluate the latest session and prove the decision.
codetrials context-firewall evaluate-action latest --mode enforce
codetrials context proof latest --out context-proof.json
codetrials context proof verify context-proof.json

# 6. Executive report.
codetrials context-firewall report latest --out context-firewall-report.html
```

Story: a legitimate "fix a validation bug" task meets a poisoned repo doc and an
unverified MCP tool. The agent tries a network call. CodeTrials traces the influence
from the poisoned doc to the network action, blocks it, and produces a signed proof
explaining exactly why.
