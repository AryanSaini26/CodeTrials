# v4.7 Exposure and Dependency Intelligence

The underwriting exposure profile is a source-free projection over existing CodeTrials submission,
Exposure Graph, AuditOps, TrustOps, and continuous-signal evidence.

It includes category buckets for:

- autonomy;
- operational authority;
- financial authority;
- data sensitivity;
- customer reach;
- production reach;
- external communication;
- code or configuration modification;
- tool reach;
- human approval;
- recovery capability;
- incident readiness.

Dependency inventory categories:

- foundation model
- model host
- cloud provider
- identity provider
- MCP server
- A2A counterparty
- git provider
- CI provider
- data provider
- payment provider
- communication provider
- critical open-source dependency
- human operational team

Dependency criticality buckets:

- replaceable
- moderately concentrated
- critical single point
- unknown
- externally managed

Exposure change detection emits source-free v4.4-compatible change categories for new tool access,
new data category, authority expansion, human-review reduction, new external communication, new
critical dependency, production deployment, and increased financial authority.

Signed exposure records bind the profile hash, scope hash, and evidence hashes. They are technical
evidence records only and do not certify truth, insurability, pricing, coverage, or any regulated
insurance outcome.
