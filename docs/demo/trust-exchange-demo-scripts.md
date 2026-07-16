# Trust Exchange — three-minute demo

Goal: show a buyer a signed admission decision for an external coding agent in under three minutes, entirely offline and source-free.

1. **Frame (30s).** “An external coding agent wants access to your repo. Before you say yes, you want proof it is who it claims, was authorized, and is currently safe.”
2. **Run the north-star demo (60s).** `codetrials exchange demo` — verify credential → normalize authority → mint Assurance Passport → admit `repository_read` on GitHub → `allow` with a signed receipt.
3. **Show a harder decision (30s).** `repository_write` → `require_approval`; `workflow_modify` → `deny`; expired passport → `insufficient_evidence`.
4. **Prove it offline (30s).** `codetrials exchange verify` the receipt — no server, no network, source-free.
5. **Close (30s).** “This is the admission check your GitHub app or CI controller calls. Want to run it on one of your repos for four weeks?”

# Trust Exchange — ten-minute demo

Goal: walk a technical buyer from assessment to admission to renewal evidence.

1. **Assessment baseline (2m).** Show a source-free assessment report — current AI-agent security risk in categories and buckets.
2. **Continuous assurance (2m).** `codetrials contract` — the agreed objectives, evaluated continuously, with a signed proof.
3. **Passport (1m).** The Assurance Passport composes that evidence into a short-lived, signed posture — never a “safe agent” score.
4. **Admission (2m).** `codetrials exchange demo` — the four decision outcomes against a relying-party policy, each with a signed receipt.
5. **Enforcement & bypass (1m).** A Short-Lived Action Permit is enforced at the gateway; a missing permit is a detected bypass.
6. **Attack suite (1m).** `codetrials exchange attack-suite` — eight adversarial scenarios, all blocked.
7. **Renewal (1m).** The pilot ends with an executive report and an annual rollout proposal.
