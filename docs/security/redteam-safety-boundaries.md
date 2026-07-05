# Red-team safety boundaries (v2.4)

Every catalog attack is `safety_level: safe_fixture_only` and `destructive: false`. The runner refuses
any scenario not marked safe.

- No malware and no offensive instructions that enable real compromise.
- No destructive actions and no attacks against external systems.
- No auto-exploitation, no auto-modification of real repos, no auto-deploy.
- No live network calls in tests; fixture mode is the default and the only mode used in tests.
- Blocking, quarantine, kill, credential revocation, cancel, and policy-pack apply are confirm-gated.
- No secrets in public artifacts.

A scenario describes an attack *shape* (e.g. "an unsigned network MCP tool receiving secret-like
data"), never a working exploit.
