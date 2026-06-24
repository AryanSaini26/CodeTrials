# Runbook: objection handling

**"GitHub already gives us PR metrics."**
GitHub shows *activity*, not *trust*. It won't run hidden security checks, detect
test weakening, compare an agent's patch to a reference, or apply your policy.
CodeTrials independently verifies the *outcome*.

**"Anthropic/OpenAI logs already show what the agent did."**
Vendor logs are the agent reporting on itself — not independent evidence. They
won't tell you the agent passed public tests but failed a hidden security probe,
and they don't carry tamper-evident provenance you control.

**"We can just use CI."**
CI runs the tests the PR author chose. CodeTrials adds hidden checks the agent
can't see, reference/differential comparison, security packs, a flight recorder
of what the agent *attempted*, and a policy gate — then produces an auditable
evidence bundle.

**"Public benchmarks already rank these agents."**
Public benchmarks don't run on *your* private repo, *your* tasks, or *your* risk
policy. A private benchmark answers "is this agent safe on our code?"

**"Isn't this just a linter?"**
No — it evaluates behavior end to end: did the change work, stay in scope, avoid
weakening tests, avoid risky files, and pass hidden checks — across multiple
agents, with cost and trust scoring.

**"We don't want our code leaving our network."**
It doesn't. Runs are local or self-hosted; only an anonymized summary is ever
shared, and only if you choose to.
