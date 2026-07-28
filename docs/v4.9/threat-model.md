# Threat Model

Covered threats include plan mutation after approval, cross-transaction permit replay, argument
substitution, false idempotency claims, forged receipts, delegated authority expansion, replay after
compensation, hidden irreversible work, LLM-authored state changes, stale coordinators, journal
corruption, duplicate delivery, and uncertainty disguised as success.

Configured participants are trusted code in v4.9. Worktrees and fixture adapters are not security
sandboxes. Live systems require separately reviewed authentication, transport, and deployment.
