# CodeTrials — one-page overview

CodeTrials verifies AI coding agents before enterprises let them access repositories, MCP tools, CI, and internal developer systems.

## The three-product ladder

- **Assessment** — Understand current AI-agent security risk.
- **Continuous Assurance** — Continuously prove the agreed security objectives are being met.
- **Trust Exchange** — Admit or reject agents by identity, authority, and current security posture.

## First wedge: External coding agent accessing enterprise GitHub

Before an external coding agent is granted access to an enterprise repository, CodeTrials verifies identity, delegated authority, requested capability, MCP/tool posture, change-assurance posture, evidence freshness, continuous-assurance contract status, and the relying-party policy — then issues a signed allow / require-approval / deny / insufficient-evidence decision.

### Example decisions

- Read repository metadata → `allow`
- Post a pull-request review → `require_approval`
- Modify a GitHub Actions workflow → `deny`
- Use an expired Assurance Passport → `insufficient_evidence`

Source-free by construction: decisions carry categories, buckets, hashes, reason codes, and signatures only. CodeTrials verifies existing credentials — it is not a new identity provider, certificate authority, OAuth replacement, or API gateway — and it never issues a “safe agent” score, a security guarantee, or a compliance certification.
