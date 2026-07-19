"""CodeTrials AuditOps SDK (Python).

Local source-free helper for v4.6 Agent Assurance AuditOps. Responses contain
categories, statuses, reason codes, hashes, and signatures only. The client does
not express certification, accreditation, audit opinions, legal conclusions, or
insurance decisions.
"""

from codetrials.auditops.sdk import AuditOpsClient

__all__ = ["AuditOpsClient"]
