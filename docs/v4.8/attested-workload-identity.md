# Attested workload identity

An Attested Workload Identity is issued only from a verified Runtime Attestation Result. It binds
the Runtime Manifest, Passport, Agent Card, authority, deployment, agent, ephemeral workload public
key, optional SPIFFE ID, validity, and audiences.

Development key generation keeps private seed bytes in an in-memory workload-boundary object and
never serializes them. Production runtimes must replace that seam with their protected workload
boundary. The registry prevents public-key reuse across deployments, agents, or manifests and
supports suspension, irreversible revocation, and rotation to a fresh key.
