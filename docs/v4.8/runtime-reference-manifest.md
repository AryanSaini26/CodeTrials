# Runtime Reference Manifest v1

The manifest deterministically binds an anonymous agent identity to an image or executable digest,
model identity, tool bundle, sanitized configuration, policy, dependencies, Assurance Passport,
Agent Card, authority, expected platform/TEE, debug policy, minimum TCB, validity, and limitations.

Configuration and policy secret-bearing keys are removed before hashing. Raw model weights, tool
descriptors, configuration values, and authority documents are never embedded. The manifest uses
the existing CodeTrials signing-provider abstraction and is independently verifiable when an
independently verifiable provider is configured.

Comparisons identify image, model, tool, configuration, policy, authority, and platform changes.
Any mismatch remains evidence for appraisal; it is not silently accepted as an update.
