# Prepare, Commit, and Abort

Cooperating participants receive transaction-bound prepare requests and expiring tokens. Commit
requests bind the token, permit, fingerprint, and fencing token. Unsupported prepare is explicit.
Partial or possible effects cannot finalize as success; abort only applies to prepared work.
