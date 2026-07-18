# v4.4.1 enterprise discovery guide

Use this guide for source-free conversations with enterprise security, platform, developer
productivity, AI governance, or identity teams. The goal is to determine whether one protected
GitHub, MCP, CI, or internal-platform workflow needs independent continuous assurance.

Ask about:

- agent categories currently enabled or evaluated;
- protected resource categories;
- current approval process;
- identity controls required before access;
- security evidence required from vendors;
- existing GitHub, IAM, MCP, or platform controls;
- remaining evidence gaps;
- incident categories of concern;
- operational owner role;
- budget owner role;
- willingness to run a source-free sandbox pilot.

Do not put real organization names, emails, internal system names, protected resource names, raw
incidents, source code, or logs in public artifacts.

Generate the machine-readable guide:

```bash
uv run codetrials commercial discovery enterprise-guide
```
