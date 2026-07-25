# Confidential GPU attestation fixture and deployment guide

`fixtures/attestation/evidence/nvidia-gpu.json` is synthetic and offline-only.
`NvidiaGpuProvider` normalizes firmware measurement, device-certificate hash,
confidential-computing mode, TCB status, nonce, and workload-key binding. It
does not redistribute NVIDIA SDK components.

For a live deployment, select a supported confidential-VM and GPU combination,
install the vendor-supported attestation stack, collect a nonce-bound GPU
attestation token, validate the device certificate and token outside the
workload, and combine the GPU result with CPU/runtime evidence using CodeTrials
composite appraisal. Omitted GPU evidence fails any policy that requires it.
Destroy live GPU resources promptly because they can be expensive.
