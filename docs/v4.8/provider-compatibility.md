# Provider compatibility matrix

| Provider | Status | Unit-test path | Production collection |
| --- | --- | --- | --- |
| Fixture | `fixture_validated` | deterministic vector | unsupported |
| Software emulation | `experimental` | local deterministic | unsupported |
| Generic TPM | `fixture_validated` | quote fixture | delegated |
| AWS Nitro Enclaves | `offline_verified` | COSE/claim fixture | delegated |
| Google Cloud Attestation | `delegated_verification` | OIDC/PKI/EAT projection | delegated |
| Azure Attestation | `delegated_verification` | token projection | delegated |
| SPIFFE/SPIRE | `fixture_validated` | SVID/selectors projection | delegated |
| NVIDIA GPU | `offline_verified` | evidence fixture | delegated |
| Confidential Containers/Trustee | `experimental` | configuration fixture | delegated |

Statuses describe CodeTrials support, not provider certification. Offline adapters require callers to
supply current trust metadata and evidence. No provider SDK or restricted NVIDIA component is
redistributed.
