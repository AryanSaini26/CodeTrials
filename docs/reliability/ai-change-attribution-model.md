# AI Change Attribution Model

The attribution model classifies incident contribution as `confirmed_by_fixture`, `likely`,
`possible`, `unlikely`, or `insufficient_evidence`. It uses release linkage score, time proximity,
service overlap, monitor overlap, AI-change evidence, post-release outcome, and evidence
completeness.

Attribution outputs include reason codes, supporting evidence hashes, counter-evidence hashes,
confidence, and explicit limitations. They do not include raw diffs, prompts, source files,
observability payloads, or customer data.

Limitations:

- the model is evidence-backed but not a production root-cause proof;
- private operational context may change the final conclusion;
- missing release or monitor evidence should be treated as uncertainty, not certainty;
- human incident reviewers own final causal language.

