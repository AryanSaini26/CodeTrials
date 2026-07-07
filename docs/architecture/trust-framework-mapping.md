# Trust framework mapping

`src/codetrials/trust/frameworks.py` defines mapping targets; `src/codetrials/trust/framework_map.py`
maps evaluated controls (and their evidence) to each framework's objectives.

## Frameworks (readiness/mapping only)

ISO 42001, NIST AI RMF, EU AI Act readiness, SOC 2-style AI-agent controls, OWASP LLM/agentic risks,
CSA MAESTRO agentic-AI, internal AI policy, customer security review, vendor risk, and privacy
review. Every framework is labeled `readiness_mapping` and carries the disclaimer *"Readiness/mapping
only — not a certification, audit, or compliance claim."*

## Mapping result

Each objective is `mapped` (all required controls satisfied), `partial` (some satisfied),
`missing` (none), `not_applicable`, or `unknown`, with mapped controls, evidence hashes, and
limitations. A framework map is `trust_framework_mapped` or `trust_framework_gap`.

## Internal policy

`src/codetrials/trust/policy_template.py` lets teams express a custom internal AI policy in YAML;
`map_custom_policy` maps its requirements to controls. Validation rejects references to unknown
controls.

**No framework mapping asserts certification or compliance.** Mappings are readiness signals that
link governance claims to evidence.
