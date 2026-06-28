# Zero-Trust Agent Context Firewall (architecture)

The Context Firewall is the v1.2 layer that makes every agent action traceable to
trusted intent, policy, tools, and context. It composes with — and does not replace —
Runtime, the Tool Gateway, the Intelligence Network, and the ACV/evidence systems.

## Pipeline

```
context intake -> trust classifier -> provenance graph -> influence analyzer
  -> tool capability policy -> context-aware action gate
  -> decision (allow|warn|stage|require_approval|block)
  -> signed context proof + intelligence feedback
```

## Components

- **Intake** normalizes repo files, tool schemas, platform/runtime outputs into hashed
  context units.
- **Classifier** assigns trust levels deterministically (no LLM).
- **Graph** records how context reached actions.
- **Influence analyzer** derives per-action decision hints.
- **Tool inventory / attestation / policy** classify and gate tools and MCP servers.
- **Gate** combines influence + policy + mode into a final decision.
- **Proof** signs the decision for independent verification.
- **Attack packs / demo lab** prove the defenses deterministically.
- **Dashboard / API / SDKs** expose everything locally.

## Privacy

Local-first; raw content is hashed; only categories, decisions, reason codes, and
hashes appear in artifacts. See [redaction boundaries](../security/context-redaction-boundaries.md).
