# v4.7 partner workspace

Phase 12 adds source-free partner workspace primitives for brokers, MGAs, insurers, reinsurers,
assurance partners, and authorized reviewers. These objects are workflow and evidence projections,
not hosted insurance operations and not a policy-administration system.

## Roles

Supported roles are:

- submission analyst;
- technical reviewer;
- underwriter;
- portfolio analyst;
- claims reviewer;
- broker;
- reinsurer observer;
- engagement administrator.

The human organization retains every binding insurance decision. CodeTrials records source-free
technical workflow facts and guardrail outcomes only.

## Participant isolation

Workspace access is scoped to one anonymous participant bucket and one portfolio bucket. Access is
denied when:

- the role is not assigned to the workspace;
- the request crosses participant buckets;
- the request crosses portfolio buckets;
- the artifact category is not explicitly allowed.

The verdict is source-free and contains only status, role, artifact category, reason, and reason
codes.

## Workflow assignments

The workflow assignment catalog covers:

- submission assignment;
- evidence review;
- technical referral;
- condition review;
- portfolio review;
- renewal review;
- claims evidence request.

Assignments route work to role categories rather than named individuals.

## Dashboard summary

The partner dashboard summary shows buckets for submission statuses, evidence completeness,
referrals, conditions, material changes, renewal deadlines, concentration status, and incident
updates. It does not expose private comments, named customers, repositories, policy terms, or claims
correspondence.

## Collaboration records

Public collaboration records include a summary category, assignment ID, artifact hashes, and whether
a private comment exists. Private comments remain local and are not rendered into public artifacts.

## Performance metrics

Performance metrics are bucketed and source-free. They can measure workflow facts such as evidence
completion timing, referral timing, request counts, condition counts, renewal preparation, material
change handling, and customer-specific work. Fixture data must never claim productivity improvement,
partner efficiency, or observed commercial impact.
