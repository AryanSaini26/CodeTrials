# Optional GCP Confidential VM reference

This opt-in Terraform creates a disposable AMD SEV Confidential VM and a
dedicated workload service account. It is not used by tests or the default
offline demo.

> Cost warning: `terraform apply` creates billable Google Cloud compute, disk,
> and network resources. Review the plan, quotas, IAM, supported zones, and
> current pricing first. Run `terraform destroy` immediately after the exercise.

## Flow

1. Copy `terraform.tfvars.example`, use a disposable project, then run
   `terraform init`, `terraform plan`, and `terraform apply`.
2. Confirm `confidentialInstanceConfig` with `gcloud compute instances
   describe`.
3. Inside the VM, use Google-supported Go-TPM tooling to collect a nonce-bound
   vTPM quote and submit it to Google Cloud Attestation. The exact report type
   depends on SEV, SEV-SNP, or TDX; follow the current Google documentation
   rather than pinning a collector binary in CodeTrials.
4. Export only the attestation token/claims required by
   `GcpAttestationProvider`. Keep the raw token private. CodeTrials normalizes an
   offline-verifiable result and binds a workload public-key hash.
5. Exercise `secrets release` in dry-run mode only, retain the source-free
   decision, then run `terraform destroy`.

The reference does not grant Secret Manager access automatically. Workload
identity and any IAM attribute conditions remain customer-controlled.

Current vendor references:

- <https://cloud.google.com/confidential-computing/confidential-vm/docs/attestation>
- <https://cloud.google.com/confidential-computing/docs/attestation>
