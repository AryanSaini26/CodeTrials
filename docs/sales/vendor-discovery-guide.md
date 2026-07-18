# v4.4.1 vendor discovery guide

Use this guide for source-free conversations with AI coding-agent or developer-agent vendors. The
goal is to learn whether enterprise security review is blocking a real deal or deployment, not to
collect private customer details.

Ask about:

- the most recent enterprise security objection;
- the affected deal or deployment category;
- evidence the enterprise required;
- GitHub, CI, MCP, IAM, internal API, or A2A integrations involved;
- the current workaround;
- security owner and budget owner roles;
- calendar-time cost;
- revenue-band or strategic consequence;
- willingness to introduce the enterprise security owner;
- willingness to pay or co-pay for an independent assessment or pilot.

Store real notes only under `.codetrials/commercial/private/call-notes/`. Public artifacts may use
anonymous interview IDs, categories, booleans, score buckets, and aggregate counts only.

Generate the machine-readable guide:

```bash
uv run codetrials commercial discovery vendor-guide
```
