# Reference values and endorsements

Reference Value Sets pin expected component digests to a manifest validity window and lifecycle.
Endorsement Bundles bind source-free publisher/platform/owner categories to subject hashes. A local
Trusted Reference Registry explicitly lists trusted sets and endorsers; discovery never expands
trust automatically, and revoked material fails closed.

Lifecycle states are active, superseded, revoked, expired, grace period, and emergency replacement.
Conflicting active measurements or endorsement states produce a conflict appraisal. The signed
Reference Appraisal Bundle reuses CodeTrials signing providers.

CoRIM import/export is an experimental projection only. Native CodeTrials reference appraisal does
not depend on CoRIM and an imported projection is not trusted until an operator adds it explicitly.
