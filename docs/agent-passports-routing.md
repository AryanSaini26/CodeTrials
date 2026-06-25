# Agent passports and routing

Agent passports describe a local coding agent in a portable JSON document:

- stable identity and version;
- declared capabilities such as `bugfix`, `tests`, `docs`, or `security`;
- a starting trust profile (`trusted`, `needs_review`, or `blocked`);
- optional cost hints.

```bash
codetrials agent passport create codex \
  --version 1.2.3 \
  --capability bugfix \
  --capability tests \
  --trust-profile trusted \
  --out codex.passport.json

codetrials agent passport verify codex.passport.json
codetrials agent passport explain codex.passport.json
```

The trust-aware router reads SQLite-backed suite results and recommends an agent
per task tag using pass rate, trust score, risk, cost, and deterministic
tiebreakers:

```bash
codetrials agent route latest
codetrials agent route latest --task-tag bugfix --out routing.json
```

Routing is advisory. It does not dispatch work by itself; wrappers can use the
JSON report to decide which agent should handle a task type and when a human
review gate should stay in place.
