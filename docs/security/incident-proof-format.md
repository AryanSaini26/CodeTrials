# Incident Proof Format

Incident proofs bind public-safe artifact hashes into a signed local proof. The proof records the
proof version, proof ID, creation time, CodeTrials version, artifact hashes, decision, reason
codes, and signature.

Verification checks the signature and, when a repository root is available, compares local
artifact hashes to the proof. Evidence bundles include the proof, manifest, evidence links, and
public artifacts.

The proof proves artifact integrity for the local public-safe record. It does not prove production
root cause, live recovery, customer impact, or external provider authenticity.

