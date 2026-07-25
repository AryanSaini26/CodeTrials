# Azure confidential attestation fixture and deployment guide

`fixtures/attestation/evidence/azure-confidential.json` is synthetic and
offline-only. `AzureAttestationProvider` checks the declared attestation type,
policy claims, measurements, nonce, workload-key binding, signature status,
certificate-chain status, debug state, and TCB status.

For a live deployment, use a disposable confidential VM or confidential
container environment, request a nonce-bound Microsoft Azure Attestation token,
validate its issuer metadata and signature outside the workload, and appraise
the normalized claims against an enterprise reference set. Do not persist raw
tokens in CodeTrials artifacts. Destroy live resources after testing; Azure
compute, disk, network, and attestation usage may incur charges.
