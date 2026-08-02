# Memory lifecycle monitoring

Phase 10 adds source-free events for all twelve required memory-security categories. Deterministic
feature detectors cover direct and environment-injected writes, sleeper activation, pre-extracted
multimodal signals, authority laundering, trusted echoes, cross-agent contagion, extraction probes,
oversharing, and slow temporal drift. Recorded event links and shared anonymous origin groups form
the bounded cross-memory causal reconstruction.

The default thresholds are explicit: 0.25 authority and purpose deltas, one additional scope, 0.20
staleness delta, 0.15 conflict ratio, 0.30 source-distribution distance, and 0.20 suspicious-write
ratio. Equality triggers review. Deployments must calibrate these thresholds against their own
traffic. Feature-based rules can flag benign migrations or bulk operations and can miss obfuscated,
low-and-slow, novel, or unobserved attacks. A clear result is not proof that memory is safe.

Signals are projected through the existing CodeTrials Signals registry and privacy contract. Signed
Memory Security Event Bundles bind events, drift findings, the reconstructed graph, and their Signal
projections for offline verification. No raw memory, prompt, image, OCR output, retrieved context,
tenant identity, endpoint, credential, or secret is included. Multimodal automated tests use one
pre-extracted text hash fixture and never invoke OCR.
