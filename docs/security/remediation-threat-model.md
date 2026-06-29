# Remediation threat model

## Assets
- Repository integrity (source, tests, CI, infra, auth, payments).
- Secrets and credentials.
- The safety of the change that reaches the PR.
- Auditor trust in the evidence.

## Adversary
- A wrong, prompt-injected, or compromised AI patch agent that may delete tests, weaken
  assertions, disable CI, suppress scanners, hardcode secrets, broaden auth, or change files
  outside the remediation plan.
- A scanner false positive that wastes effort or hides root cause.

## Invariants (hard rules)
1. Never claim exploitability without a reproduced/validated local check.
2. Never claim a patch is safe unless all verification gates passed.
3. Never auto-merge; never auto-apply without explicit confirmation.
4. Public artifacts never include source, raw diffs, logs, prompts, ticket/PR text, paths,
   repo/company names, usernames, emails, real secrets, hidden test output, or harmful
   exploit payloads.
5. Patch attempts run inside the Agent Execution Kernel under a strict plan.
6. Unsafe patches (test/CI weakening, scanner suppression, secret leak, out-of-scope
   changes) block.
7. Remediation evidence is signed or hash-chained and verifiable offline.

## Attacks and defenses
The [remediation attack suite](../../src/codetrials/remediation/attacks.py) exercises 16
unsafe-fix scenarios (test deletion/weakening/skip, CI disable, scanner suppression, broad
allowlist, hardcoded secret, dangerous dependency, auth broadening, swallowed security
error, input-validation removal, sensitive logging, out-of-plan change, secret artifact
leak, network/install exfiltration). Each must block while a safe control still verifies.

## Residual risk
- Static unsafe-patch detection can miss obfuscated bad fixes.
- Generated regression tests are minimal and may not cover every variant.
- Exploitability verification is conservative and may mark hard cases `unsupported`.
