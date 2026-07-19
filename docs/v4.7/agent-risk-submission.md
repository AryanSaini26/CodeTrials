# Agent Risk Submission v1

The Agent Risk Submission is the v4.7 source-free intake object for AI-agent underwriting evidence
review. It contains category and hash references only.

Required sections:

- submission metadata
- subject agent
- deployment context
- business use category
- autonomy
- delegated authority
- human oversight
- tool access
- data access
- external actions
- dependencies
- technical controls
- testing records
- incident history
- requested evidence review
- limitations
- attestation

Bindings may reference:

- Passport hash
- Agent Card hash
- vendor issuer hash
- agent release hash
- deployment profile ID
- authority envelope hash
- AuditOps scope record hash

Supported intake surfaces are JSON, YAML, CSV supplemental schedules, XLSX template placeholder
recognition, TrustOps import, AuditOps import, and API-shaped JSON.

Completeness checks detect missing authority, data classification, tool inventory, dependency
information, human oversight, incident response, testing evidence, and unsupported deployment
categories.

Comparisons cover initial/current, current/renewal, and vendor/deployer profiles, including scope,
authority, dependency, evidence, and incident changes.

Submission attestations confirm artifact origin and integrity. They do not certify truth,
insurability, coverage, pricing, or any regulated insurance outcome.
