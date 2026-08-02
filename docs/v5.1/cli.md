# v5.1 CLI

`codetrials memory` initializes and diagnoses the contained workspace, configures a fixture adapter,
evaluates writes and retrievals, builds and verifies Context Packs, binds action influence, analyzes
impact, and performs confirm-gated fixture repair and forgetting. `memory-benchmark`,
`memory-conformance`, and `v5.1 readiness` provide the release assurance surfaces.

The exact supported walkthrough is the command sequence in the repository roadmap and README.
Commands default to `.codetrials/memory/latest` so consecutive steps compose without copying IDs or
paths. `--mode fixture` never calls a vendor service. Repair and deletion require `--confirm`; live
provider mutations remain deployment-owned and disabled by default.

Artifacts contain hashes, categories, identities reduced to evidence hashes, labels, decisions,
reason codes, signatures, and stated limitations. They must not contain prompts, retrieved text,
source, credentials, user content, or private backend records.
