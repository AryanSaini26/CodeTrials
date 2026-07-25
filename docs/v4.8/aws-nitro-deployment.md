# AWS Nitro attestation fixture and deployment guide

`fixtures/attestation/evidence/aws-nitro.json` is synthetic and offline-only.
It exercises ES384 COSE algorithm selection, certificate-chain status, PCR
measurements, nonce binding, user-data binding, workload-key binding, TCB
status, and debug state through `AwsNitroProvider`.

For a live deployment, create a dedicated Nitro Enclave parent instance, build
and measure the EIF, request a nonce-bound attestation document inside the
enclave, verify the AWS Nitro root chain and COSE signature outside the
enclave, then compare PCRs and the workload public-key hash with an approved
reference set. Keep the raw document private and import only normalized claims.
Tear down the enclave and parent instance after testing. Live AWS resources are
billable and are not provisioned by CodeTrials.
