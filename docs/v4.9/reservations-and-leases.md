# Reservations, Leases, and Fencing

Reservations have explicit requested, active, consumed, released, expired, and invalid states.
Leases cannot outlive their reservation. Fencing tokens increase monotonically, so a coordinator
that lost its lease cannot commit later. Conflicting resource claims and wait-graph cycles fail.
