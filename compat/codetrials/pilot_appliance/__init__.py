"""Paid Pilot Appliance + AI Agent Security Assessment Workflow (v4.0).

Productizes the CodeTrials platform into a self-hosted paid pilot appliance and a buyer-facing AI
Coding Agent Security Assessment. This is the packaging, assessment-workflow, pilot-operations,
security-review, buyer-reporting, and paid-pilot-conversion layer around the existing v3.x systems —
not a new detection engine, and never a rebuild of any prior module.

CodeTrials sells a source-free AI Coding Agent Security Assessment. It is not hosted SaaS, billing,
multi-tenant cloud, SSO/RBAC, another scanner, or a compliance framework pack. Live connectors and
appliance lifecycle commands are dry-run/confirm-gated; there are no live external calls, Docker
daemon calls, or connector calls in tests. Public artifacts carry categories, buckets, hashes,
reason codes, and signatures only.
"""

from __future__ import annotations
