# Pilot security-review & evidence package

`exchange/pilot_appliance.security_review_package()` assembles a source-free index for an enterprise
security review: architecture, trust boundaries, cryptographic model, public-key lifecycle, passport
schema, relying-party policy, MCP integration, GitHub permissions, webhook verification, data-handling
model, retention/deletion, threat model, attack-suite results, performance results, a sample passport
and Decision Receipt, standalone verification instructions, incident/key-compromise runbooks,
limitations, and open questions.

All examples are labelled `sample`/`fixture`/`observed` accurately. There are **no unsupported
compliance claims**, no raw secrets or customer material, and the package generates without network
access. See [cryptographic-model](cryptographic-model.md), [threat-model](threat-model.md), and
[limitations](limitations.md).
