# v4.8 build-to-runtime provenance chain

CodeTrials appraises an in-toto Statement and a SLSA Provenance v1 predicate, binds the statement
subject to a source-free artifact identity, validates OCI manifest descriptors where applicable,
and links an SPDX or CycloneDX projection by digest. The appraisal emits a signed CodeTrials result
using the existing signing-provider abstraction.

The verifier does not claim SLSA certification, reproduce a transparency log, or infer trust in an
unknown builder. Authentication is verified only when the caller supplies an explicitly trusted
signing provider; unauthenticated documents are reported with limitations.

The deterministic chain is:

`source revision → build definition → subject artifact → OCI manifest → linked SBOM → declared
runtime measurement`.

Raw source, build logs, invocation secrets, repository names, file paths, and private URLs are not
stored in the public verification result.
