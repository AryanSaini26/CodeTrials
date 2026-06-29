# Verified Remediation Factory

The CodeTrials Verified Remediation Factory is an AppSec automation layer that turns
security findings into verified, safe-to-review pull requests with exploitability proof,
hardened agent execution, and signed audit evidence.

The wedge: **scanner finds the issue; CodeTrials verifies and safely fixes it.** CodeTrials
does not replace scanners — it imports their findings.

## The loop

```
Scanner Finding -> Importer -> Normalizer/Dedupe -> Exploitability Verifier
  -> Remediation Planner -> Agent Execution Kernel (filesystem/secret/network/process
     brokers + snapshot/rollback) -> Patch Attempt -> Patch Verifier (gates) -> Risk Delta
  -> Verified Remediation Proof -> PR comment + required check + evidence bundle
  -> ACV + AI-SBOM + Context proof + Intelligence feedback
```

## Components

- **Importers** (`importers.py`) — SARIF, Semgrep, npm-audit, pip-audit, OSV, Dependabot,
  secret scans, custom JSON → normalized `Finding`.
- **Dedupe/queue** (`dedupe.py`) — group duplicates; prioritize.
- **Exploitability** (`exploitability.py`, `verify_dependency.py`, `verify_secret.py`,
  `verify_code.py`) — safe local verification with regression tests.
- **Repair patterns** (`patterns.py`) and **planner** (`planner.py`) — constrained plans.
- **Attempt runner** (`attempt.py`) — runs the patch agent inside the Agent Execution Kernel.
- **Patch verifier** (`patch_verify.py`) and **unsafe-patch detector** (`unsafe_patch.py`).
- **Risk delta** (`risk_delta.py`), **proof** (`proof.py`), **evidence link**
  (`evidence_link.py`), **PR** (`pr.py`).
- **Attacks** (`attacks.py`), **intelligence** (`intelligence_link.py`), **metrics**
  (`metrics.py`), **API** (`api.py`), **benchmark**, **demo repo/pack**.

## CLI

`codetrials remediate --help` lists the full group. See the
[demo script](../demo/remediation-demo-script.md). Final gate: `codetrials v1.4 readiness`.

## Honest limitations

- CodeTrials never claims a finding is exploitable unless it reproduced/validated it.
- CodeTrials never claims a patch is safe unless the verification gates passed.
- CodeTrials never auto-merges and never auto-applies patches without confirmation.
- Local-sim execution is a simulation; use a container/microVM kernel backend for hard
  isolation.
