# Resource Preconditions

Preconditions bind a hashed resource identity to an exact version or state category. Supported
fixture patterns include SHA, ETag, object generation, compare-and-set versions, and state hashes.
Verification occurs immediately before an effect; stale state blocks execution.
