# Skillchain cross-agent export

`export <pkg> --format <fmt>` exports a package to common agent-skill formats:

- `anthropic-skill` — a `SKILL.md` with frontmatter, required guardrails, and permissions.
- `codex-skill` — a `skill.md` body (representable for skill/playbook sources).
- `agents-md` — an `AGENTS.md` section with capabilities, permissions, and guardrails.

Every export includes a **limitations** notice stating that policy gates, guardrails, signatures, and
proofs are **not** preserved in the target format — install via CodeTrials to retain verification.
Exports are marked `lossy` and carry warnings (e.g. "policy, signature, and proof semantics are not
represented in a plain skill"). Only safe, verified metadata is exported; private raw content is
never included.
