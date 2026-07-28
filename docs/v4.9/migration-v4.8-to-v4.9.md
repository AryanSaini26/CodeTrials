# Migration from v4.8 to v4.9

v4.9 is additive. Existing runtime attestation artifacts and Action Permits remain readable.
Transaction claims on permits are optional; supply them only when enforcing a transaction step.
The new `transactions` workspace is contained below `.codetrials/transactions`. Runtime identity
bindings can be required alongside transaction bindings. No v4.8 data migration is destructive.
