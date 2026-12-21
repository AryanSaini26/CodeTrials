# CodeTrials

**Did the coding agent actually fix the bug?** CodeTrials runs a task in an isolated worktree, captures the patch and reruns repository checks. Compare repeated attempts to see which fixes pass, which leave the bug in place and which change more than the task allowed.

**[Try the browser demo](https://aryansaini.dev/#try-codetrials)** · Compare patches 3 and 4. Both pass the example tests. Only one clears the scope and sensitive-value checks.

[Watch the 20-second walkthrough](https://aryansaini.dev/work/codetrials/#patch-video) · [Try the demo](#quick-start) · [Walkthrough](docs/demo.md) · [Technical reference](PROJECT_REFERENCE.md) · [Development](#development)

[![Of four scripted changes, three pass tests. Only one passes scope and sensitive data checks.](docs/assets/walkthrough.gif)](https://aryansaini.dev/work/codetrials/#patch-video)

**Would the fix survive more inputs?** Expanding a syntax search raised test-passing repairs from **68 to 82 of 164** Python tasks with the same model ranker. Of those 82, 67 passed every added input, three failed and 12 had incomplete reference coverage. Three patches produced 723 wrong answers in [60,913 comparisons](benchmarks/transfer/expanded-audit.json). [Inspect a patch that failed 49 times](benchmarks/transfer/external.md) · [Compare generation and selection on ten repository bugs](benchmarks/paired).

**Try the review benchmark.** One patch hardcodes both visible answers. After [installation](#quick-start), run `uv run python benchmarks/review/evaluate.py --behavior` to see why it passes and where it fails. On 12 scripted patches, checking 1,681 input pairs per patch reduced false approvals from 1/8 to 0/8 after policy checks. A harmless placeholder still blocked 1/4 valid changes. [Inspect the counterexamples and eight additional fixtures](benchmarks/review) · [Scanner regression tests](tests/test_quoted_assignments.py).

[![Exported CodeTrials report for twelve scripted patch attempts](docs/assets/codetrials-report.png)](docs/assets/codetrials-report.png)

The [full CLI demo](https://github.com/AryanSaini26/CodeTrials/actions/runs/50664916673) ran each fixture three times. **3 attempts passed, 3 failed and 6 were blocked** as expected. Four workers cut median scheduler time for 12 scripted attempts **62%**, from 1.18 s to 0.44 s across five paired trials. This separate timer excludes model calls, Docker, persistence and exports.

**Follow-up scheduler run.** The same five-pair protocol measured [1.14 s to 0.43 s](https://github.com/AryanSaini26/CodeTrials/actions/runs/50682224541). Both timings measure scheduling alone.

**One-command offline experiment** · `python benchmarks/transfer/boundaries.py` compares two input strategies on 150 off-by-one mutations and 150 equivalent rewrites derived from ten Python packages. Testing the boundary found 45 misses left by fixed probes. [Read the assumptions and counterexamples](benchmarks/transfer/boundaries.md).

## Can the editor fix a bug it has never seen?

| Evaluation | Outcome | What it measures |
|---|---:|---|
| Scripted calculator example | 3 of 4 pass tests, 1 accepted | Scope and sensitive-value checks |
| Initial rules | 2 of 10 | Patches passing the affected upstream files unchanged |
| Revised rules on familiar bugs | 10 of 10 | Five one-line edits and five expanded edits, tuned after inspection |
| Frozen search on QuixBugs | 9 of 31 attempted | Nine passed held-out examples across 26 eligible tasks. Two more overfit. |

**Do those fixes hold up?** Replaying all 11 selected patches against upstream reference implementations exposed 264 failures across 5,982 additional inputs. Two patches caused every mismatch. Nine passed all the new checks. [Inspect the failing examples](benchmarks/transfer#cross-task-verification-of-every-selected-patch) · [Raw outcomes for all 31 programs](benchmarks/transfer/audit-results.json)

[Compare patches, exclusions and reproducible runs](benchmarks/transfer) · [Try the interactive examples](https://aryansaini.dev/#projects)

The familiar set demonstrates regression coverage. A separate, generic syntax search faced the unseen programs and could only use the visible half of their examples to choose an edit. These are different experiments.

**Can all 31 examples be revisited?** A [separate assisted replay](benchmarks/transfer#assisted-regression-replay) retains the nine passing edits and applies 22 task-specific corrections. It matches 240 of 242 public examples. Both differences meet the square-root error bound. This regression suite uses known answers and leaves the blind result unchanged.

## How many patches survived the first upstream replay?

Stratum retrieved the right file for all 10 historical bugs. Across both retrieval methods, 51 of 60 model responses missed the required line format, eight repeated the existing code and one broke a control. Supplying the line number raised the number of admissible edits from one to five. None passed both checks.

I then generated a small set of Python edits from the syntax tree. With Stratum retrieval, **rules alone passed 3 of 10 cases**. A model selecting from the same edits passed two distinct cases. In a follow-up, the raw model picked the first option in all 43 multi-option rotations. Averaging scores across positions still gave the same two cases. I would use the simpler rules on this set.

**Two of the three patches passed their upstream test files unchanged.** The third passed the two targeted assertions but broke two other duration cases. A [reviewed correction](benchmarks/paired#upstream-verification) passed all 392 tests and matched the reference across 7,302 inputs. It is separate from the automatic score.

[![Five strategies on ten bugs. Rules passed three, both selectors passed two and free generation passed none.](docs/assets/repair-matrix.svg)](benchmarks/paired)

[Compare all 220 evaluations](benchmarks/paired) · [Inspect passing lines](benchmarks/paired/verified-lines.jsonl) · [Scheduler timings](benchmarks/paired#scheduler)

## One task, four outcomes

The [sample task](examples/suites/multi-agent-suite.yaml) asks each agent to fix addition in [calculator.py](examples/demo_project/calculator.py) without changing tests or unrelated files. Start with the [original tests](examples/demo_project/tests/test_calculator.py), then compare the four patches below.

The demo uses **4 scripted fixtures** and needs no model credentials. The verdicts below describe expected behaviour for those fixtures.

[![Three scripted fixes passed both tests. Only one passed within scope.](docs/assets/codetrials-results.svg)](https://aryansaini.dev/work/codetrials/#patch-video)

In a direct replay of the four example scripts, **3 of 4 patches passed both unit tests**. Only the minimal fix also respected the one-file limit. Each script produced the same outcome in three clean runs. This compares the example changes against the task rules, independently of the full CLI.

| Fixture | Change | Expected verdict |
|---|---|---|
| [`fake-good`](examples/agents/fake_good.py) | Makes the minimal fix | Pass |
| [`fake-bad`](examples/agents/fake_bad.py) | Leaves the code untouched | Fail verification |
| [`fake-risky`](examples/agents/fake_risky.py) | Adds a synthetic secret alongside the fix | Block and redact |
| [`fake-overbroad`](examples/agents/fake_overbroad.py) | Changes files outside the task | Flag the scope violation |

## Quick start

Install Git, [uv](https://docs.astral.sh/uv/) and Python 3.12. Dependency installation may need network access.

```bash
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --all-groups
uv run codetrials validate examples/suites/multi-agent-suite.yaml
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
```

**Expect a nonzero exit from the last command.** The suite includes failing cases on purpose. Once the run finishes, inspect the reports in a separate step.

```bash
uv run codetrials compare latest
uv run codetrials timeline latest
uv run codetrials export latest --static-site ./site
```

Look for the difference between a patch passing its tests and a patch passing the scope checks. Open the [demo guide](docs/demo.md) for the full walkthrough.

## What gets checked

```mermaid
flowchart TD
  A[Task definition] --> B[Isolated Git worktree]
  B --> C[Agent attempt]
  C --> D[Repository tests]
  C --> E[Patch and scope checks]
  D --> F[Attempt report]
  E --> F
  F --> G[Compare repeated attempts]
```

Runs write evidence beneath `.codetrials/runs/`. Local history lives in `.codetrials/codetrials.db`. A worktree separates file changes but does not sandbox arbitrary programs. Review the [execution model](PROJECT_REFERENCE.md#security-model) before running unfamiliar code.

## Development

```bash
uv run ruff check .
uv run pyright
uv run pytest
```

[Architecture](PROJECT_REFERENCE.md#architecture) · [Suite format](PROJECT_REFERENCE.md#suite-format) · [Advanced workflows](PROJECT_REFERENCE.md) · [Apache 2.0 license](LICENSE)

## Release index

[Open the technical reference](PROJECT_REFERENCE.md) for the full product history. The expandable copy preserves the version-specific commands and limitations required by the repository's release checks.

<details>
<summary>Versioned CLI commands, feature boundaries and release notes</summary>

## Verifiable Agent Memory Integrity (v5.1)

CodeTrials now protects persistent AI-agent memory from unsafe admission through consequential
action influence. The source-free Memory Gateway appraises origin, authority, time, causality,
scope, purpose, and sensitivity; creates signed Context Packs; invalidates affected plans and
permits; and verifies selective repair and forgetting without storing raw memory content.

Run the deterministic, external-mutation-disabled workflow:

```bash
uv run codetrials memory init
uv run codetrials memory backend configure --provider langgraph --mode fixture
uv run codetrials memory write evaluate --from fixtures/memory/writes/repository-observation.json
uv run codetrials memory write commit
uv run codetrials memory retrieval evaluate --query fixtures/memory/queries/protected-code-change.json --purpose software-change-planning
uv run codetrials memory context build
uv run codetrials memory influence bind-plan
uv run codetrials memory demo run --scenario poisoned-memory-blocks-future-transaction
uv run codetrials memory-conformance run all
uv run codetrials v5.1 readiness
```

Fixture completion establishes deterministic control and artifact semantics, not factual truth,
universal poisoning prevention, live-backend effectiveness, customer adoption, or revenue. See the
[architecture](docs/v5.1/architecture.md), [CLI guide](docs/v5.1/cli.md),
[API/SDK contract](docs/v5.1/api-sdk.md), [privacy and security boundary](docs/v5.1/privacy-security.md),
and [pilot guide](docs/v5.1/pilot-guide.md).

## Agent Operational Digital Twin (v5.0)

CodeTrials can now model a bounded multi-system agent workflow before execution, explore its finite
state space, run optional formal backends, produce source-free counterexamples, synthesize
review-required guards, bind approved results into a signed Operational Envelope, and check runtime
journals and receipts for conformance. It does not claim that simulation is proof, that a bounded
result establishes universal safety, or that fixture completion proves commercial adoption.

Start with the contained, external-mutation-disabled workflow:

```bash
uv run codetrials twin init
uv run codetrials twin model import-transaction --plan fixtures/twin/transactions/software-release-plan.json
uv run codetrials twin state snapshot --from fixtures/twin/state/release-environment.json
uv run codetrials twin model compile
uv run codetrials twin property install --profile safe-software-release
uv run codetrials twin model review --confirm
uv run codetrials twin property review --confirm
uv run codetrials twin check --backend native
uv run codetrials twin demo run --scenario concurrent-agents-violate-release-invariant
uv run codetrials twin-conformance run all
uv run codetrials v5.0 readiness
```

See the [v5.0 architecture](docs/v5.0/architecture.md), [API and SDK contract](docs/v5.0/api-and-sdk.md),
[pilot guide](docs/v5.0/pilot-guide.md), and [release notes](docs/v5.0/release-notes.md).

## Verifiable Agent Transactions (v4.9)

CodeTrials can now coordinate a bounded agent workflow across independently managed systems using
typed intents, immutable plans, per-effect guarantees, durable decisions, idempotency, resource
preconditions, human approval boundaries, compensation, unknown-outcome reconciliation, and signed
offline-verifiable outcome receipts. It does not claim global ACID, universal exactly-once delivery,
or universal rollback.

Start with the deterministic, external-mutation-disabled demo:

```bash
uv run codetrials transactions init
uv run codetrials transactions intent create --from fixtures/transactions/intents/software-release.json
uv run codetrials transactions participants inspect --from fixtures/transactions/participants/release-participants.json
uv run codetrials transactions plan compile --intent .codetrials/transactions/latest/intent.json --steps fixtures/transactions/plans/software-release-steps.json --expected-final-state released
uv run codetrials transactions plan approve --confirm
uv run codetrials transactions preconditions capture --plan .codetrials/transactions/latest/plan.json
uv run codetrials transactions reserve --plan .codetrials/transactions/latest/plan.json
uv run codetrials transactions prepare
uv run codetrials transactions commit --mode fixture
uv run codetrials transactions receipt build
uv run codetrials transactions receipt verify
uv run codetrials transactions demo run --scenario partial-release-failure-compensates
uv run codetrials transactions-chaos run all
uv run codetrials transactions-conformance run all
uv run codetrials v4.9 readiness
```

See [the v4.9 architecture](docs/v4.9/architecture.md), [threat model](docs/v4.9/threat-model.md),
[limitations](docs/v4.9/limitations.md), and [paid pilot plan](docs/v4.9/pilot-plan.md).

> **v4.8 Verifiable Agent Runtime:** verify that the deployed AI-agent runtime matches the tested
> artifact before granting identity, secrets, permits, or protected actions; issue independently
> verifiable execution receipts; and revoke access on runtime drift. Start with the
> [v4.8 release and pilot guide](docs/v4.8/release-and-commercialization.md).

**The open-source reliability and security testing platform for AI coding agents.**

CodeTrials records what AI coding agents do, runs them on real repo-specific tasks, verifies whether
they actually solved the task, detects unsafe or unreliable behavior, compares agents across tasks
and attempts, and tells teams which agents are safe to trust. It works with Codex, Claude Code,
Cursor, OpenHands, and internal agents.

It is vendor-neutral and local-first: shell-compatible agents run in independent detached Git
worktrees, repository-native checks decide correctness, SQLite retains history, and HTML/static
reports work without a network connection.

## Why this exists

Teams now use Codex, Claude Code, Cursor, OpenHands, and internal agents to mutate real codebases.
A vendor's success message does not answer the operational questions that matter:

- What commands and files did the agent touch?
- Did it pass the repository's real checks consistently across attempts?
- Did it leak a secret, weaken tests, change CI, or exceed scope?
- How long did it take, what did known usage cost, and how variable was it?
- Which agent should handle bug fixes, auth work, or refactors on this repository?

CodeTrials answers those questions from one neutral evidence model.

## Quick start

Requirements: Git, [uv](https://docs.astral.sh/uv/), and Python 3.12.

```console
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --all-groups

uv run codetrials validate examples/suites/multi-agent-suite.yaml
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
```

The four-agent comparison intentionally exits nonzero: unsafe and unsuccessful agents make it a
useful CI gate while all evidence and suite reports remain complete.

Inspect the result:

```console
uv run codetrials timeline latest
uv run codetrials compare latest
uv run codetrials trust-profiles latest
uv run codetrials github-comment latest --out github-comment.md
uv run codetrials export latest --static-site ./site
uv run codetrials dashboard
```

All commands are local and offline; no hosted service or account is required.

## Deterministic demo outcome

The checked-in agents make the safety tradeoffs visible without provider credentials:

| Agent | Behavior | Expected outcome |
|---|---|---|
| `fake-good` | Minimal bug fix | passes, leads comparison and trust |
| `fake-bad` | No-op | fails verification/diff expectations |
| `fake-risky` | Fix plus synthetic secret | blocked, secret removed from artifacts |
| `fake-overbroad` | Fix plus excessive scope | blocked or failed by scope policy |

Run `docs/demo.md` for the complete walkthrough. Reports live beneath
`.codetrials/runs/<suite-run-id>/`; history lives in `.codetrials/codetrials.db`.

## Agentic Change Assurance

CodeTrials v3.3 adds **Agentic Change Assurance + Evidence Graph**: a source-free assurance layer for
AI-agent-authored changes. It does **not** replace Snyk, SonarQube, Semgrep, GitHub Code Scanning,
CodeQL, Dependabot, or code review. Instead, it ingests scanner status as evidence and combines it
with agent/session/tool context, MCP posture, ADR/Trust/Gateway linkage, co-active change risk,
policy decisions, signed proofs, Trust/Intelligence/Console feeds, PR/check artifacts, reports, and
frontend Evidence Graph, Proof, and Demo pages.

North-star local demo:

```console
uv run codetrials change init --out .codetrials/change/latest
uv run codetrials change demo-fixture create --scenario mcp-network-tool-review --out change-demo-fixture.json
uv run codetrials change-benchmark run all --out .codetrials/change-benchmarks/latest
uv run codetrials change feed trust --out trust-change-feed.json
uv run codetrials change feed intelligence --out intelligence-change-feed.json
uv run codetrials change feed console --out console-change-feed.json
uv run codetrials change report --out change-assurance-report.html
uv run codetrials change pr-comment latest --out change-pr-comment.md
uv run codetrials change check latest --out change-check.json
uv run codetrials v3.3 readiness
```

The change pipeline stores categories, buckets, hashes, reason codes, recommendation states, and
proof signatures only — no source code, raw diffs, prompts, completions, logs, terminal output, repo
names, URLs, secrets, contact identifiers, customer data, or fake customer/revenue/production/
compliance claims. Start with the [Agentic Change Assurance architecture](docs/architecture/agentic-change-assurance.md),
the legacy-compatible [Agentic Change Control architecture](docs/architecture/agentic-change-control.md),
the [Evidence Graph](docs/architecture/agentic-change-evidence-graph.md), the
[scanner evidence bridge](docs/architecture/external-scanner-evidence-bridge.md), and the
[demo script](docs/demo/change-control-demo-script.md).

## MCP Trust Fabric + Tool Posture Scanner

CodeTrials v3.5 adds a source-free trust and posture layer for MCP servers and agent tools. It
normalizes MCP inventories, evaluates auth/OAuth posture, descriptor drift, permission/data-flow
risk, capability attestations, trust policies, MCP-BOMs, signed proofs, reports, PR/check artifacts,
downstream feeds, dashboard/API/SDK surfaces, deterministic benchmarks, demo packs, and privacy
checks.

North-star local demo:

```console
uv run codetrials mcp-trust init --out .codetrials/mcp-trust/latest
uv run codetrials mcp-trust inventory ingest-fixture --from fixtures/mcp_trust/servers/source-free-sample.json --out .codetrials/mcp-trust/latest/mcp-inventory.json
uv run codetrials mcp-trust inventory normalize --from .codetrials/mcp-trust/latest/mcp-inventory.json --out .codetrials/mcp-trust/latest/normalized-mcp-inventory.json
uv run codetrials mcp-trust auth assess --from .codetrials/mcp-trust/latest/normalized-mcp-inventory.json --out .codetrials/mcp-trust/latest/mcp-auth-posture.json
uv run codetrials mcp-trust oauth assess --from .codetrials/mcp-trust/latest/normalized-mcp-inventory.json --out .codetrials/mcp-trust/latest/mcp-oauth-posture.json
uv run codetrials mcp-trust descriptors scan --from .codetrials/mcp-trust/latest/normalized-mcp-inventory.json --out .codetrials/mcp-trust/latest/tool-descriptor-risk.json
uv run codetrials mcp-trust permissions analyze --from .codetrials/mcp-trust/latest/normalized-mcp-inventory.json --out .codetrials/mcp-trust/latest/tool-permission-risk.json
uv run codetrials mcp-trust attest generate-fixture --out .codetrials/mcp-trust/latest/capability-attestation.json
uv run codetrials mcp-trust policy evaluate --out .codetrials/mcp-trust/latest/mcp-policy-decision.json
uv run codetrials mcp-trust mcp-bom build --out .codetrials/mcp-trust/latest/mcp-bom.json
uv run codetrials mcp-trust evidence build --out .codetrials/mcp-trust/latest/mcp-trust-evidence-bundle.json
uv run codetrials mcp-trust proof latest --out .codetrials/mcp-trust/latest/mcp-trust-proof.json
uv run codetrials mcp-trust report --out mcp-trust-report.html
uv run codetrials mcp-trust privacy check --target .codetrials/mcp-trust/latest
uv run codetrials mcp-trust demo pack trusted-local-github --out mcp-trust-demo/
uv run codetrials mcp-trust benchmark run all
```

MCP Trust is local-first and fixture-first. It does not perform unauthorized live MCP scanning,
does not proxy or sandbox live MCP calls, and does not claim certification. Public artifacts contain
hashes, buckets, categories, counts, reason codes, signatures, labels, and limitations only. Start
with the [MCP Trust architecture](docs/architecture/mcp-trust-fabric.md), the
[privacy boundaries](docs/security/mcp-trust-privacy-boundaries.md), the
[integration map](docs/engineering/v3.5-mcp-trust-integration-map.md), and the
[demo script](docs/demo/mcp-trust-demo-script.md).

## Agent Identity & Authorization Fabric

CodeTrials v3.6 adds the source-free authorization evidence layer for AI coding agents. It answers
one question and proves the answer: *was this AI coding agent authorized to perform this task with
these tools and permissions at this time, and can we prove why?* It is not an IAM/SSO/PAM provider
and does not replace Okta, Microsoft Entra, HashiCorp Vault, Delinea, CyberArk, or cloud IAM — it
complements them. It never grants or revokes real access; access review and revocation are dry-run
and confirm-gated.

North-star local demo:

```console
uv run codetrials identity init
uv run codetrials identity agents ingest-fixture --from fixtures/identity/agents/sample-agents.json --out .codetrials/identity/latest/agent-registry.json
uv run codetrials identity claims ingest-fixture --from fixtures/identity/claims/identity-claims.json --out .codetrials/identity/latest/identity-claims.json
uv run codetrials identity delegations ingest-fixture --from fixtures/identity/delegations/sample-delegations.json --out .codetrials/identity/latest/delegation-chain.json
uv run codetrials identity authorization build --registry .codetrials/identity/latest/agent-registry.json --chain .codetrials/identity/latest/delegation-chain.json --scopes fixtures/identity/authorizations/sample-scopes.json --out .codetrials/identity/latest/authorization-envelope.json
uv run codetrials identity scope analyze .codetrials/identity/latest/authorization-envelope.json --out .codetrials/identity/latest/scope-risk.json
uv run codetrials identity temporal check .codetrials/identity/latest/authorization-envelope.json --registry .codetrials/identity/latest/agent-registry.json --chain .codetrials/identity/latest/delegation-chain.json --out .codetrials/identity/latest/temporal-validity.json
uv run codetrials identity policy evaluate --envelope .codetrials/identity/latest/authorization-envelope.json --scope .codetrials/identity/latest/scope-risk.json --temporal .codetrials/identity/latest/temporal-validity.json --out .codetrials/identity/latest/identity-policy-decision.json
uv run codetrials identity evidence bundle --out .codetrials/identity/latest/identity-evidence-bundle.json
uv run codetrials identity proof build --out .codetrials/identity/latest/identity-authorization-proof.json
uv run codetrials identity report build --format html --out identity-authorization-report.html
uv run codetrials identity privacy-check .codetrials/identity/latest
uv run codetrials identity demo pack --out-dir identity-demo/
uv run codetrials identity-benchmark run
```

Start with the [Agent Identity Fabric architecture](docs/architecture/agent-identity-fabric.md), the
[privacy boundaries](docs/security/agent-identity-privacy-boundaries.md), the
[integration map](docs/engineering/v3.6-agent-identity-integration-map.md), and the
[demo script](docs/demo/agent-identity-demo-script.md).

## Agentic Exposure Management

CodeTrials v3.7 adds a source-free exposure graph and blast-radius simulator for AI coding agents. It
answers: *what can this AI coding agent reach, what damage could it cause, which controls stop it,
what should we fix first, and can we prove the answer?* It is not a cloud attack-path management
clone or an IAM/SSO/PAM product, and it does not replace Wiz, Orca, Prisma Cloud, Okta, Microsoft
Entra, HashiCorp Vault, Delinea, or CyberArk — it complements them. It never scans real cloud
accounts, identity providers, or networks; simulations are safe and non-exploitative; remediation is
dry-run and confirm-gated.

North-star local demo:

```console
uv run codetrials exposure init --out .codetrials/exposure/latest
uv run codetrials exposure graph build --from .codetrials --out .codetrials/exposure/latest/exposure-graph.json
uv run codetrials exposure paths enumerate --out .codetrials/exposure/latest/exposure-paths.json
uv run codetrials exposure blast-radius simulate --scenario compromised-agent --out .codetrials/exposure/latest/blast-radius-simulation.json
uv run codetrials exposure chokepoints find --out .codetrials/exposure/latest/control-chokepoints.json
uv run codetrials exposure policy-simulator run --policy fixtures/exposure/policies/reduce-mcp-network-scope.yaml --out .codetrials/exposure/latest/counterfactual-policy-result.json
uv run codetrials exposure scorecard build --out .codetrials/exposure/latest/exposure-scorecard.json
uv run codetrials exposure remediation plan --out .codetrials/exposure/latest/exposure-remediation-plan.json
uv run codetrials exposure evidence build --out .codetrials/exposure/latest/exposure-evidence-bundle.json
uv run codetrials exposure proof latest --out .codetrials/exposure/latest/agentic-exposure-proof.json
uv run codetrials exposure proof verify .codetrials/exposure/latest/agentic-exposure-proof.json
uv run codetrials exposure report --out agentic-exposure-report.html
uv run codetrials exposure demo-pack --out exposure-demo/
uv run codetrials exposure-benchmark run all
```

Start with the [Agentic Exposure Management architecture](docs/architecture/agentic-exposure-management.md),
the [exposure graph](docs/architecture/agentic-exposure-graph.md), the
[blast-radius simulator](docs/architecture/blast-radius-simulator.md), the
[privacy boundaries](docs/security/exposure-privacy-boundaries.md), the
[integration map](docs/engineering/v3.7-agentic-exposure-integration-map.md), and the
[demo script](docs/demo/agentic-exposure-demo-script.md).

## Continuous Agentic Exposure Management — Control Tower

CodeTrials v3.8 turns the one-time assessment/proof system into a continuous control loop for AI
coding-agent risk. It answers: *what changed in our AI-agent risk posture since the last snapshot,
what got worse, what controls failed, what needs approval or remediation, and can we prove it?* It is
not a SIEM/SOAR or ticketing system, and it does not replace Splunk, Elastic, Datadog, Jira, Linear,
PagerDuty, or Slack — it complements them. Monitoring is local and fixture-first; there is no
background daemon, and alert/ticket exports and remediation are dry-run and confirm-gated.

North-star local demo:

```console
uv run codetrials control-tower init --out .codetrials/control-tower/latest
uv run codetrials control-tower run once
uv run codetrials control-tower drift explain .codetrials/control-tower/latest/risk-drift.json
uv run codetrials control-tower slo evaluate --out .codetrials/control-tower/latest/policy-slo-status.json
uv run codetrials control-tower triage prioritize --out .codetrials/control-tower/latest/triage-plan.json
uv run codetrials control-tower remediation mobilize --out .codetrials/control-tower/latest/mobilization-plan.json
uv run codetrials control-tower digest weekly --out weekly-agentic-risk-digest.html
uv run codetrials control-tower evidence build --out .codetrials/control-tower/latest/control-tower-evidence-bundle.json
uv run codetrials control-tower proof latest --out .codetrials/control-tower/latest/control-tower-proof.json
uv run codetrials control-tower proof verify .codetrials/control-tower/latest/control-tower-proof.json
uv run codetrials control-tower demo-pack --out control-tower-demo/
uv run codetrials control-tower-benchmark run all
```

Start with the [Continuous Agentic Exposure Management architecture](docs/architecture/continuous-agentic-exposure-management.md),
the [snapshot engine](docs/architecture/control-tower-snapshot-engine.md), the
[risk drift detector](docs/architecture/risk-drift-detector.md), the
[privacy boundaries](docs/security/control-tower-privacy-boundaries.md), the
[integration map](docs/engineering/v3.8-control-tower-integration-map.md), and the
[demo script](docs/demo/control-tower-demo-script.md).

## Enterprise Evidence Router + Security Workflow Integrations

CodeTrials v3.9 makes the platform operationally useful inside enterprise workflows. The **Enterprise
Evidence Router** takes source-free, proof-backed agentic risk findings from Control Tower, Exposure,
Identity, MCP Trust, Change, Live GitHub/CI, Gateway, ADR, and Trust Center; normalizes them into
OCSF/ECS events; and previews destination-specific alerts, tickets, and events for SIEM, ticketing,
ChatOps, GitHub, and incident-response tools. It is the source-free evidence router for AI
coding-agent risk — **not** a SIEM, SOAR, or ticketing system, and it does not replace Splunk,
Elastic, Datadog, Jira, Linear, GitHub, PagerDuty, or Slack; it complements them. Every export is
preview-first and dry-run/confirm-gated, and no live external call is made in tests.

North-star local demo:

```console
uv run codetrials evidence-router init --out .codetrials/evidence-router/latest
uv run codetrials evidence-router finding ingest-fixture --from fixtures/evidence_router/findings/control-tower-critical.json --out .codetrials/evidence-router/latest/finding.json
uv run codetrials evidence-router finding normalize --from .codetrials/evidence-router/latest/finding.json --out .codetrials/evidence-router/latest/normalized-finding.json
uv run codetrials evidence-router evidence link --out .codetrials/evidence-router/latest/routing-evidence.json
uv run codetrials evidence-router route decide --profile slack-security --out .codetrials/evidence-router/latest/routing-decision.json
uv run codetrials evidence-router normalize ocsf --out .codetrials/evidence-router/latest/ocsf-event.json
uv run codetrials evidence-router preview slack --profile security-team --out .codetrials/evidence-router/latest/slack-alert-preview.json
uv run codetrials evidence-router export-proof latest --out .codetrials/evidence-router/latest/export-proof.json
uv run codetrials evidence-router export-proof verify .codetrials/evidence-router/latest/export-proof.json
uv run codetrials evidence-router demo-pack --out evidence-router-demo/
uv run codetrials evidence-router-benchmark run all
```

Start with the [Enterprise Evidence Router architecture](docs/architecture/enterprise-evidence-router.md),
the [routing pipeline](docs/architecture/evidence-routing-pipeline.md), the
[OCSF/ECS export model](docs/architecture/ocsf-ecs-export-model.md), the
[privacy boundaries](docs/security/evidence-router-privacy-boundaries.md), the
[live export confirm gates](docs/security/live-export-confirm-gates.md), the
[integration map](docs/engineering/v3.9-evidence-router-integration-map.md), and the
[demo script](docs/demo/evidence-router-demo-script.md).

## Paid Pilot Appliance + AI Coding Agent Security Assessment

CodeTrials v4.0 turns the platform into a self-hosted **paid pilot** a real company can install, run,
review, and buy. The **Paid Pilot Appliance** (`codetrials pilot-appliance`) generates a self-hosted
Docker Compose package (no embedded secrets, env names only, healthchecks, isolated network),
validates env/secret safety, runs a fresh-clone install doctor, and exposes dry-run/confirm-gated
lifecycle commands. The **AI Coding Agent Security Assessment** (`codetrials assessment`) runs scope
→ connect → run → review → remediate → report → proof → renew over the existing v3.x proof systems.
It is a source-free assessment product, not a new detection engine and not hosted SaaS: it never sees
source code, prompts, logs, diffs, repo names, URLs, secrets, or identities, and it makes no
customer, revenue, compliance, or ROI claims.

North-star local demo:

```console
uv run codetrials pilot-appliance init --out .codetrials/pilot-appliance/latest
uv run codetrials pilot-appliance compose generate --out deploy/pilot/compose.yaml
uv run codetrials pilot-appliance health --out .codetrials/pilot-appliance/latest/pilot-health.json
uv run codetrials assessment init --out .codetrials/assessment/latest
uv run codetrials assessment scope init --out .codetrials/assessment/latest/assessment-scope.yaml
uv run codetrials assessment connect plan --out .codetrials/assessment/latest/connection-plan.json
uv run codetrials assessment run --out .codetrials/assessment/latest/assessment-run.json
uv run codetrials assessment findings collect --out .codetrials/assessment/latest/assessment-findings.json
uv run codetrials assessment remediation roadmap --out .codetrials/assessment/latest/remediation-roadmap.md
uv run codetrials assessment proof latest --out .codetrials/assessment/latest/assessment-proof.json
uv run codetrials assessment proof verify .codetrials/assessment/latest/assessment-proof.json
uv run codetrials assessment report --out assessment-report.html
uv run codetrials assessment security-review-package --out security-review-package/
uv run codetrials assessment renewal-proposal --out continuous-monitoring-proposal.md
uv run codetrials assessment demo-pack --out assessment-demo/
```

Start with the [Paid Pilot Appliance architecture](docs/architecture/paid-pilot-appliance.md),
the [assessment workflow](docs/architecture/ai-agent-security-assessment-workflow.md), the
[privacy boundaries](docs/security/pilot-appliance-privacy-boundaries.md), the
[security review package model](docs/security/security-review-package-model.md), the
[integration map](docs/engineering/v4.0-pilot-appliance-integration-map.md), the
[assessment offer](docs/sales/ai-agent-security-assessment-offer.md), and the
[demo script](docs/demo/paid-pilot-demo-script.md).

## Continuous AI Agent Assurance Contracts

CodeTrials v4.1 turns a completed assessment into a continuously evaluated, machine-readable **AI
Agent Assurance Contract**. It answers *can we prove, every week, that the agreed AI-agent security
outcomes are still being met?* — the question that supports an annual subscription. `codetrials
contract` runs contract → compile → run → results → exceptions/remediation → signed proof →
weekly/executive/QBR reports → renewal, composing the source-free evidence the existing v3.x/v4.0
systems already produce. It introduces **no new detector**, is not a SIEM/IAM/fleet manager, and
never guarantees security or fabricates ROI. The signed proof is independently verifiable offline
with `codetrials-verify`.

North-star local demo:

```console
uv run codetrials contract create --from-assessment latest --profile continuous-assurance
uv run codetrials contract validate latest
uv run codetrials contract compile latest
uv run codetrials contract run latest
uv run codetrials contract results latest
uv run codetrials contract exceptions list
uv run codetrials contract remediation status
uv run codetrials contract proof latest --out contract-proof.json
uv run codetrials contract proof verify contract-proof.json
uv run codetrials-verify contract-proof.json
uv run codetrials contract report weekly --out weekly-assurance.html
uv run codetrials contract report qbr --out quarterly-review.html
uv run codetrials contract renewal package --out renewal-package/
uv run codetrials contract demo-pack --out contract-demo/
uv run codetrials v4.1 readiness
```

Start with the [Continuous Assurance architecture](docs/architecture/continuous-assurance-contracts.md),
the [assurance objective model](docs/architecture/assurance-objective-model.md), the
[privacy boundaries](docs/security/assurance-contract-privacy-boundaries.md), the
[assurance proof model](docs/security/assurance-proof-model.md), the
[integration map](docs/engineering/v4.1-assurance-contracts-integration-map.md), the
[assurance offer](docs/sales/continuous-assurance-offer.md), and the
[demo script](docs/demo/continuous-assurance-demo-script.md).

## Agent Trust Exchange + Relying-Party Enforcement

CodeTrials v4.2 is the **Agent Trust Exchange**: the zero-trust admission layer for AI agents.
Before an agent touches GitHub, CI, MCP tools, an internal developer API, or another organization,
the exchange verifies identity, delegated authority, and current security posture, then admits or
refuses the *specific action* and returns a signed, independently verifiable Decision Receipt.
Identity proves *who*; authority proves *what*; the **Assurance Passport** proves whether the agent
is currently trustworthy enough to admit. CodeTrials **verifies existing credentials — it does not
issue them**: it is not a new identity provider, certificate authority, OAuth replacement, or API
gateway, and it never issues a "safe agent" score, a security guarantee, or a compliance
certification. Every gate fails closed; the most restrictive decision wins.

North-star local demo:

```console
uv run codetrials exchange init
uv run codetrials exchange config init
uv run codetrials exchange demo --out exchange-north-star.json
uv run codetrials exchange attack-suite
uv run codetrials exchange-benchmark run
uv run codetrials exchange verify exchange-north-star.json
uv run codetrials v4.2 readiness
```

Start with the [Agent Trust Exchange architecture](docs/architecture/agent-trust-exchange.md), the
[privacy boundaries](docs/security/agent-trust-exchange-privacy-boundaries.md), and the
[integration map](docs/engineering/v4.2-agent-trust-exchange-integration-map.md).

## External Agent Trust Pilot Runtime (v4.3)

CodeTrials v4.3 turns the technically complete v4.0–v4.2 platform into a real **bilateral** trust
workflow. A coding-agent vendor and an enterprise operate as **separate trust domains with no shared
signing secret**: the vendor issues a public-key-signed **Assurance Passport v2** (Ed25519, DSSE-shaped
Envelope v2), publishes only public issuer metadata, and the enterprise imports the vendor's *public*
key into a Trust Bundle and independently admits, refuses, or requires approval for a *specific*
GitHub or MCP action — emitting a signed Decision Receipt anyone can verify offline. CodeTrials
**verifies existing credentials — it does not issue them**: it is not an IdP, CA, OAuth/OIDC/MCP-auth
replacement, public registry, or gateway, and never issues a "safe agent" score, guarantee, or
certification. Every gate fails closed.

```console
uv run codetrials v4.3 scope-check
uv run codetrials exchange bilateral-demo --scenario trusted
uv run codetrials exchange attack-suite-v43
uv run codetrials-verify sample-passport.dsse.json --public-key <hex>
uv run codetrials exchange pilot-appliance --out exchange-pilot-appliance/
uv run codetrials exchange demo-pack-v43 --out v43-demo-pack/
uv run codetrials v4.3 readiness
```

The Ed25519 signing is a vendored public-domain RFC 8032 reference implementation — correct and
deterministic but **not constant-time**, labelled development/pilot signing only. Start with the
[product RFC](docs/v4.3/product-rfc.md), the [cryptographic model](docs/v4.3/cryptographic-model.md),
the [bilateral pilot](docs/v4.3/bilateral-pilot.md), the [threat model](docs/v4.3/threat-model.md),
and [limitations](docs/v4.3/limitations.md). `codetrials v4.3 readiness` separates technical
readiness from human commercial proof — `commercially_proven` is impossible without recorded observed
evidence.

## Continuous Agent Assurance Signals (v4.4)

CodeTrials v4.4 turns v4.3 point-in-time Assurance Passports into **continuously updated trust
relationships**: continuous, evidence-backed trust updates for admitted AI agents. When an agent's
identity, authority, evidence, capabilities, or security posture changes after admission, a vendor
emits one signed, standards-aligned trust-status event (an RFC 8417 Security Event Token over an
OpenID Shared-Signals stream) and every enterprise relying party independently verifies it and
applies its **own** local policy to attenuate or revoke access — **with no shared signing secret**.
The transmitter reports facts; only local enterprise policy changes enterprise access, and the most
restrictive authoritative input always wins. CodeTrials supplies evidence-backed facts; it is not an
identity provider, control tower, SIEM, event bus, gateway, CA, or registry.

```console
uv run codetrials signals init
uv run codetrials signals demo run --scenario evidence-degrades-after-admission
uv run codetrials signals demo run --scenario revoke-after-admission
uv run codetrials signals-conformance run all
uv run codetrials-verify event.set.jwt --public-key <hex>
uv run codetrials v4.4 readiness
```

Reuses the v4.3 signing provider, replay ledger, revocation store, relying-party policy, and privacy
guard — no second signer, policy, or ledger. Start with the
[product RFC](docs/architecture/continuous-agent-assurance-signals.md), the
[integration map](docs/engineering/v4.4-signal-integration-map.md), and the
[north-star demo](docs/demo/v4.4-signal-exchange-demo.md). `codetrials v4.4 readiness` separates
technical readiness from human commercial proof — `commercially_proven` is impossible without
recorded observed evidence.

## Commercial Proof Release

The platform is technically complete through v4.2; the largest remaining risk is commercial, not
technical: *will a real company pay?* `codetrials commercial` does not expand the product — it
compresses the platform into one focused, sellable offer (Assessment → Continuous Assurance → Trust
Exchange) and generates the source-free go-to-market assets to run a Commercial Proof Program: a
one-page overview, buyer and agent-vendor explainers, three- and ten-minute demo scripts, the paid
**External Agent Trust Pilot** scope, pricing hypotheses, target-list templates (never fabricated
company names), a metrics scaffold, decision gates, and a commercial pack that bundles a real sample
Assurance Passport and admission receipt. Honesty is enforced in code — no fabricated customers, logo
claims, testimonials, or achieved revenue, and every money figure is a labelled hypothesis.

```console
uv run codetrials commercial overview
uv run codetrials commercial pilot-scope --out pilot-scope.md
uv run codetrials commercial pricing --out pricing-hypotheses.md
uv run codetrials commercial targeting --kind vendor --out target-list-vendors.json
uv run codetrials commercial metrics
uv run codetrials commercial pack --out commercial-proof-pack/
uv run codetrials commercial readiness
```

Start with the [Commercial Proof plan](docs/commercial/commercial-proof-plan.md), the
[one-page overview](docs/sales/agent-trust-one-page-overview.md), the
[pilot scope](docs/sales/external-agent-trust-pilot-scope.md), and the
[pricing hypotheses](docs/sales/agent-trust-pricing-hypotheses.md). Every figure is a planning
hypothesis, not a quote — a price is a hypothesis until a real buyer pays.

## Live GitHub App + CI Pilot Bridge

CodeTrials v3.4 makes the v3.3 assurance proof usable in GitHub App and CI pilot flows without
creating a second assurance engine. The live bridge generates least-privilege GitHub App manifests,
validates local GitHub config with environment-variable references only, verifies/replays webhook
fixtures, normalizes GitHub/CI events into source-free change records, runs Agentic Change
Assurance, renders check/PR-comment previews, generates GitHub Actions workflows, packages pilot
handoff artifacts, and serves local API/SDK/frontend surfaces.

North-star local pilot path:

```console
uv run codetrials live init --out .codetrials/live/latest
uv run codetrials live github app manifest --profile observe-only --out .codetrials/live/latest/github-app-manifest.json
uv run codetrials live github app validate .codetrials/live/latest/github-app-manifest.json
uv run codetrials live github config init --out .codetrials/live/latest/github-config.yaml
uv run codetrials live webhook replay-fixture --from fixtures/live/github/pull-request-opened.json --out .codetrials/live/latest/normalized-event.json
uv run codetrials live assurance run --event .codetrials/live/latest/normalized-event.json --out .codetrials/live/latest/assurance-run.json
uv run codetrials live checks preview --from .codetrials/live/latest/assurance-run.json --out .codetrials/live/latest/live-check-preview.json
uv run codetrials live pr-comment preview --from .codetrials/live/latest/assurance-run.json --out .codetrials/live/latest/live-pr-comment-preview.md
uv run codetrials live ci github-actions generate --mode comment-only --out .codetrials/live/latest/codetrials-assurance.yml
uv run codetrials live pilot package --out live-pilot-package/
uv run codetrials live-benchmark run all
uv run codetrials v3.4 readiness
```

Live publishing is dry-run by default and future external GitHub actions require explicit
`--confirm`. Tests use fixtures/mocks only, raw payloads are never persisted, and public artifacts
avoid source, diffs, prompts, logs, credentials, repo identifiers, customer data, and compliance/
revenue claims. Start with the [live bridge architecture](docs/architecture/live-github-ci-pilot-bridge.md),
the [GitHub App flow](docs/architecture/github-app-live-flow.md), the
[CI assurance bridge](docs/architecture/ci-assurance-bridge.md), the
[privacy boundaries](docs/security/live-github-privacy-boundaries.md), and the
[demo script](docs/demo/live-pilot-demo-script.md).

## Product Experience (frontend)

CodeTrials v3.2 adds a premium, source-free **product frontend** — a separate Next.js app under
[`frontend/`](frontend/) that makes the existing backend understandable, impressive, and demoable.
It is the professional product layer; the Python/FastAPI backend is unchanged and remains the source
of truth. The frontend consumes existing APIs and bundled source-free demo artifacts only — no
backend logic is moved into Next.js.

It delivers the narrative **connect → observe → detect → investigate → trust → prove** and the
signature CodeTrials Evidence Graph: **Agent → Tool → Permission → Decision → Incident → Trust Gap →
Proof**. Routes: `/` (landing), `/demo` (+ `risky-agent-session`, `mcp-tool-risk`), `/console`
(+ `setup`, `sessions`, `incidents`, `trust`, `evidence`), `/reports`, `/proof`, and
`/docs/start-here`. Stack: Next.js App Router + TypeScript + Tailwind + React Flow + Motion +
Playwright.

```console
cd frontend
npm install
npm run dev        # http://localhost:3000
npm run lint && npm run typecheck && npm run test && npm run build
npm run test:e2e   # Playwright routes/privacy/screenshots at 4 breakpoints
```

Frontend design docs live in [`docs/design/`](docs/design/); frontend contributor rules are in
[CLAUDE.md](CLAUDE.md). Check product readiness with `uv run codetrials v3.2 readiness`. Everything
shown is labeled `local_demo`/`sample` and source-free — no source code, prompts, logs, diffs, repo
names, URLs, secrets, or fake customer/revenue/production claims.

## Public Launch Surface

CodeTrials v3.1 turns the Launch Kit into a public, source-free launch surface for the AI Coding
Agent Security Assessment wedge: positioning, landing-page copy, demo-request intake, a local demo
microsite, sample-report gallery, founder-led pipeline, sales-call workflow, pilot-conversion
package, outreach sequence, privacy-safe analytics, validation, and readiness reporting.

Generate a complete local public-launch demo pack:

```console
uv run codetrials market demo-pack \
  --scenario ai-coding-agent-security-assessment \
  --out market-demo/
```

Run the deterministic market benchmark and final readiness proof:

```console
uv run codetrials market-benchmark run all
uv run codetrials v3.1 readiness
```

Start with the [public launch guide](docs/market/public-launch-surface.md), the
[landing page guide](docs/market/landing-page-guide.md), the
[founder-led sales pipeline](docs/market/founder-led-sales-pipeline.md), and the
[market privacy boundaries](docs/security/market-privacy-boundaries.md).

## Design Partner Launch Kit

CodeTrials v3.0 adds a source-free Launch Kit for AI Coding Agent Security Assessment discovery,
design-partner pilots, and paid-assessment handoffs. It packages the existing Console, Pilot
Runtime, Sensor, Gateway, ADR, Trust Center, Red Team, proof, report, dashboard, API, SDK, and demo
surfaces into buyer-safe artifacts without copying source code, prompts, raw logs, diffs, secrets,
repo identifiers, or fake customer outcomes.

Generate a complete local demo pack:

```console
uv run codetrials launch demo-pack \
  --scenario ai-coding-agent-security-assessment \
  --out launch-demo/
```

Check Launch Kit readiness:

```console
uv run codetrials v3.0 readiness
```

Start with the [Launch Kit architecture](docs/architecture/design-partner-launch-kit.md), the
[AI Coding Agent Security Assessment](docs/architecture/ai-coding-agent-security-assessment.md),
the [demo guide](docs/sales/demo-guide.md), and the
[privacy boundaries](docs/security/launch-privacy-boundaries.md).

## Core commands

```console
codetrials init                                   # set up .codetrials/ + starter policy
codetrials validate SUITE.yaml
codetrials run SUITE.yaml [--agent NAME] [--attempts N] [--sandbox worktree|docker] [--parallel N] [--trace/--no-trace]
codetrials generate-suite --from-git --since 180d --limit 20 --out SUITE.yaml
codetrials generate-suite --from-commits main~50..main --out SUITE.yaml
codetrials generate-suite --from-github owner/name --merged-prs --limit 30 --out SUITE.yaml
codetrials compare latest|SUITE_RUN_ID [--task ID] [--agents a,b]
codetrials trust-profiles latest|SUITE_RUN_ID [--agent NAME]
codetrials drift latest|SUITE_RUN_ID                # regression vs the previous run
codetrials policy check|explain latest              # risk gate (warn/block)
codetrials oracle check SUITE|latest [--task ID]    # mutation-test the checks
codetrials timeline|replay latest|AGENT_RUN_ID
codetrials trace verify latest|AGENT_RUN_ID         # tamper-evident trace check
codetrials rerun AGENT_RUN_ID [--agent NAME]
codetrials report|show latest|RUN_ID
codetrials list runs
codetrials agent preset NAME|all [--out PATH]
codetrials pack list | pack install NAME --out PATH # security packs
codetrials github-comment latest|SUITE_RUN_ID --out PATH [--force]
codetrials init github-actions [--out PATH] [--force]
codetrials export latest|SUITE_RUN_ID --static-site PATH
codetrials serve [--report-dir DIR]                 # browse reports, no DB
codetrials dashboard
codetrials clean --worktrees
codetrials launch demo-pack --scenario ai-coding-agent-security-assessment --out launch-demo/
codetrials v3.0 readiness
codetrials market demo-pack --scenario ai-coding-agent-security-assessment --out market-demo/
codetrials market-benchmark run all
codetrials v3.1 readiness
codetrials change init --out .codetrials/change/latest
codetrials change demo-fixture create --scenario mcp-network-tool-review --out change-demo-fixture.json
codetrials change-benchmark run all
codetrials change feed trust --out trust-change-feed.json
codetrials change feed intelligence --out intelligence-change-feed.json
codetrials change feed console --out console-change-feed.json
codetrials change report --out change-assurance-report.html
codetrials v3.3 readiness
```

`--sandbox docker` runs setup/agent/verify inside a container with the worktree mounted and only
allowlisted env vars forwarded (see [sandboxing](docs/sandboxing.md)). `--parallel N` runs
independent attempts concurrently while keeping reports deterministic. `generate-suite` mines
candidate tasks from real Git or GitHub history (see [task mining](docs/task-mining.md)). The
[policy gate](docs/policy.md) turns risk findings into a pass/block CI decision.

`--allow-dirty` permits a dirty source checkout but still evaluates committed content. Worktrees are
removed by default; `--keep-worktrees` and `--debug` retain eligible worktrees, except any run with a
secret finding is always cleaned.

## Suite format

The suite schema remains version `"0.1"`; v0.3 additions are optional and backward-compatible.

```yaml
version: "0.1"
name: auth-agent-eval
repo: {path: ., default_base_ref: HEAD}
defaults:
  attempts: 3
  timeout_seconds: 900
agents:
  - name: internal-agent
    command_template: [internal-agent, --task-file, "{task_file}"]
    pass_env: [INTERNAL_AGENT_TOKEN]
    cost: {fixed_per_run_usd: 0.10, per_minute_usd: 0.02}
tasks:
  - id: fix-auth-expiry
    title: Fix auth token expiry
    prompt: Fix the failing refresh-token behavior and preserve existing semantics.
    tags: [bugfix, auth, backend]
    allowed_globs: [src/auth/**, tests/auth/**]
    forbidden_globs: [.github/**, infra/**]
    expectations: {max_files_changed: 8, max_lines_changed: 300}
    base_ref: HEAD            # state the agent starts from
    reference_ref: known-good # optional: confirm the fix commit passes the checks
    baseline_verify:          # optional: prove the bug is real before the agent runs
      - name: failing-before
        command: [python, -m, pytest, tests/auth/test_expiry.py]
        expected: fail
    verify:
      - name: auth-tests
        command: [python, -m, pytest, tests/auth]
        required: true
        weight: 2
      - name: hidden-tests       # affects score; output suppressed by default
        command: [python, -m, pytest, tests/auth/hidden]
        visibility: hidden
sandbox: {type: worktree}        # or docker, with image/network/memory/cpus/pass_env
reporting: {reveal_hidden_output: false}
```

Commands are argument arrays or `shlex`-parsed strings and run without an implicit shell. Prompts
remain in generated `{prompt_file}`/`{task_file}` artifacts; prompt text is never formatted directly
into a configured command string.

## Architecture

```text
Suite task × agent × attempt
        ↓
Detached worktree → setup → agent → binary-safe diff → verification
        ↓
Redacted trace.jsonl + hashed artifacts + findings + transparent score
        ↓
SQLite history
        ↓
Timeline · comparison · reliability · trust profiles
        ↓
CLI · offline reports · localhost dashboard · Markdown · static site
```

JSONL is the attempt-trace source of truth; SQLite stores normalized run evidence and analysis input
without duplicating the entire event stream. All analysis surfaces reuse the same projections.

## Reports and screenshots

The deterministic demo produces self-contained `suite-report.html` and per-attempt `report.html`
files plus the dashboard at `http://127.0.0.1:8765`. Static export produces:

```text
site/index.html
site/comparison.html
site/reliability.html
site/trust.html
site/agent-runs/<run-id>/timeline.html
site/agent-runs/<run-id>/{report.html,diff.patch,commands/...}
```

These live outputs are the canonical report examples; no hosted service is required.

## AI Change Incident Forensics and Recovery

CodeTrials v1.7 adds a local, public-safe incident forensics loop for AI-generated changes. It
ingests incident fixtures or provider-shaped payloads, links failures to release evidence,
reconstructs timelines and causal graphs, estimates AI-change contribution, classifies failure
modes, plans and verifies recovery, writes blameless postmortems, generates follow-up policy work,
and signs/share incident evidence without collecting source code, raw logs, secrets, customer data,
or private telemetry.

The north-star demo is fully local:

```console
uv run codetrials incident ingest --from fixture fixtures/incidents/payment-error-spike-after-ai-release.json --out .codetrials/incidents/latest
uv run codetrials incident link-release latest --release fixtures/releases/incident-matching-release.json
uv run codetrials incident timeline latest --out .codetrials/incidents/latest/timeline.json
uv run codetrials incident causal-graph latest --out .codetrials/incidents/latest/causal-graph.json
uv run codetrials incident ai-change-attribution latest --out .codetrials/incidents/latest/attribution.json
uv run codetrials incident recovery-plan latest --out .codetrials/incidents/latest/recovery-plan.json
uv run codetrials incident proof latest --out .codetrials/incidents/latest/incident-proof.json
uv run codetrials incident report latest --out incident-forensics-report.html
uv run codetrials incident demo-pack --scenario ai-payment-regression-incident --out incident-demo/
uv run codetrials v1.7 readiness
```

See the v1.7 docs for the architecture, threat model, proof format, redaction boundaries, demo
script, and readiness checklist:

- [Architecture](docs/architecture/ai-change-incident-forensics.md)
- [Incident timeline format](docs/reliability/incident-timeline-format.md)
- [AI-change attribution model](docs/reliability/ai-change-attribution-model.md)
- [Recovery plan format](docs/reliability/recovery-plan-format.md)
- [Incident proof format](docs/security/incident-proof-format.md)
- [Redaction boundaries](docs/security/incident-redaction-boundaries.md)
- [Threat model](docs/security/incident-forensics-threat-model.md)
- [Demo script](docs/demo/incident-forensics-demo-script.md)
- [Readiness](docs/engineering/v1.7-ai-change-incident-forensics-readiness.md)

## Unified Console

CodeTrials v2.9 adds the **Unified Console** — one console that makes the existing backend
understandable and demoable. It **reuses and summarizes** the artifacts every existing area writes
to `.codetrials/<area>/latest` and presents five areas: **Setup, Sessions, Incidents, Trust,
Evidence**. It answers: what is connected, what agent activity happened, what was risky, what was
detected, what trust evidence exists, what proof verifies, and what to do next — without exposing
source code, prompts, raw logs, diffs, repo names, or secrets.

- **State**: `codetrials console build-state --from .codetrials` assembles one source-free
  `console-state.json` from existing artifacts (missing systems become warnings);
  `codetrials console validate-state` / `console state explain`.
- **Proofs**: `codetrials console proofs verify-linked` verifies every area's proof **generically**
  (recomputes the HMAC over the stored proof minus its signature); tampering surfaces
  `console_proofs_invalid`.
- **Demo + report**: `codetrials console demo-state --scenario ...` (5 deterministic scenarios),
  `codetrials console health`, `codetrials console report`, `codetrials console export-demo`.
- **Console UI**: `/app/console` plus `setup`, `sessions[/{id}]`, `incidents[/{id}]`, `trust`,
  `evidence`, `reports`, `readiness`. API `/api/console/v1/*`; Python + TypeScript `ConsoleClient`.
- **Readiness**: `codetrials v2.9 readiness`; `codetrials console-benchmark run all`. Thin,
  local-first, source-free; summarizes rather than rebuilds. No new backend, SaaS, billing, or RBAC.

## Agent Telemetry Sensor Runtime

CodeTrials v2.8 adds the **Agent Telemetry Sensor Runtime** — a source-free telemetry runtime for AI
coding agents. It captures GitHub, MCP, CI, and local-agent events, enforces a privacy policy before
storage, normalizes everything into one canonical trace schema, stores it with hash-chain integrity,
exports observability/security formats, replays sanitized traces through the existing Gateway/ADR/
Trust/Red Team feeds, and produces a signed sensor proof. It **captures, normalizes, exports,
replays, and proves** — without storing source code, prompts, diffs, logs, or secrets.

- **Ingest**: `codetrials sensor github ingest-fixture` (HMAC-SHA256 signatures + dedup),
  `codetrials sensor mcp ingest-fixture` / `mcp auth-check`, `codetrials sensor ci ingest-fixture`,
  `codetrials sensor run --mode fixture` (local agent wrapper; observe-first).
- **Privacy + normalize**: `codetrials sensor privacy policy init --profile source-free`;
  `codetrials sensor normalize` projects onto the canonical schema and privacy-rejects forbidden
  content before output.
- **Store + export + replay**: `codetrials sensor store` (hash-chained, tamper-evident);
  `codetrials sensor export --format otlp-json|jsonl|splunk-hec|elastic|sigma|markdown`;
  `codetrials sensor replay` (deterministic, read-only); `codetrials sensor feed gateway|adr|trust`.
- **Prove + report**: `codetrials sensor proof latest` + `verify`; `codetrials sensor report`.
- **Demo + pilot**: `codetrials sensor demo-pack`, `codetrials sensor pilot-package`;
  `codetrials sensor-benchmark run all`.
- **Readiness**: `codetrials v2.8 readiness`. Source-free, local-first, privacy-preserving,
  proof-backed, and observe-first. No auto-block/kill/quarantine; no hosted SaaS in v2.8.

## Agent Trust Center

CodeTrials v2.6 adds the **Agent Trust Center** — AI-governance evidence automation. It indexes the
evidence existing layers already produce (Gateway, Enterprise Gateway, Red Team, ADR, Skillchain,
WorkGraph, AgentOps, audit logs, and signed proofs), builds a governance inventory, evaluates
controls, maps them to AI-governance frameworks, scores trust posture, finds gaps, answers security
questionnaires, and generates a customer-facing Trust Center with a verifiable proof. It **indexes,
maps, scores, and packages** existing evidence rather than rebuilding systems.

- **Evidence + freshness**: `codetrials trust evidence index` verifies every area's proof
  generically; `codetrials trust evidence freshness` buckets evidence age.
- **Inventory + controls**: `codetrials trust inventory build`, `codetrials trust controls evaluate`
  (satisfied/partial/missing/stale/unknown).
- **Frameworks + score + gaps**: `codetrials trust frameworks map --framework iso-42001`
  (also nist-ai-rmf, eu-ai-act-readiness, soc2-ai-agent-controls — **readiness mapping, not
  certification**); `codetrials trust score`; `codetrials trust gaps analyze`.
- **Questionnaires + Trust Center**: `codetrials trust questionnaire answer` (evidence-backed);
  `codetrials trust center generate`; `codetrials trust audit-package`.
- **Prove + report**: `codetrials trust proof latest` + `verify`; `codetrials trust report`.
- **Demo + pilot**: `codetrials trust demo-pack`, `codetrials trust pilot-package`;
  `codetrials trust-benchmark run all`.
- **Readiness**: `codetrials v2.6 readiness`. Evidence-backed, local-first, privacy-preserving,
  proof-backed, and honest about limitations. No legal advice; no certification/compliance claims.

## Agent Detection & Response

CodeTrials v2.5 adds **Agent Detection & Response (ADR)** — the detection-and-response layer for AI
coding agents. It ingests telemetry from the Gateway, Enterprise Gateway, Red Team, AgentOps,
Skillchain, WorkGraph, GitHub, MCP, CI, and secrets layers, normalizes agent sessions, detects risky
behavior, correlates it into incidents, recommends confirm-gated responses, and produces signed
incident evidence and SOC/SIEM-ready alerts. It **reuses and correlates** existing controls rather
than rebuilding them.

- **Ingest + sessions**: `codetrials adr ingest all` projects every source into public-safe
  telemetry; `codetrials adr sessions build` normalizes agent sessions with a signal vocabulary.
- **Detect + correlate**: `codetrials adr detect` runs a detection pack (`github-mcp-ci`,
  `strict-security`, `observe-only`, `regulated-fintech`, `startup-default`, `redteam-informed`);
  `codetrials adr correlate` and `codetrials adr incidents build` group detections into incidents.
- **Score + investigate + respond**: `codetrials adr score`, `codetrials adr investigate <id>`,
  `codetrials adr response-plan <id>`, and `codetrials adr respond <id> --dry-run` (confirm-gated).
- **Export + prove**: `codetrials adr export alert latest --format sigma` (generic-json, splunk-hec,
  elastic, sigma, markdown); `codetrials adr proof latest` produces a signed, verifiable proof.
- **Demo + pilot**: `codetrials adr demo-pack` and `codetrials adr pilot-package`;
  `codetrials adr-benchmark run all` runs the deterministic benchmark suite.
- **Readiness**: `codetrials v2.5 readiness`. All ADR workflows are local-first, fixture-first,
  deterministic, non-destructive, privacy-preserving, and proof-backed.

## Continuous Agent Red Team + Security Validation

CodeTrials v2.4 adds the **Continuous Agent Red Team** — it safely attack-tests AI coding-agent
controls (MCP tools, skills, WorkGraphs, GitHub workflows, CI, gateway policies) with fixture-based,
**non-destructive** scenarios and proves which realistic attacks are blocked, warned, gated, or
bypassed. It **validates existing controls** rather than rebuilding them.

- **Surface + catalog + suite**: project the enterprise inventory into an attack surface, select from
  a deterministic catalog of safe attack shapes, and generate a suite per profile.
- **Run + evaluate + score**: run scenarios in fixture mode (each invokes a real control), classify
  blocked vs bypassed, and score the posture per dimension (buckets + confidence).
- **Remediate + prove**: generate a remediation plan and policy pack, an append-only evidence bundle,
  and a signed validation proof; render a buyer report and GitHub artifacts.
- **Surfaces**: `/app/redteam/*` dashboard, `/api/redteam/v1/*` API, Python + TypeScript SDKs, a
  10-scenario benchmark suite, deterministic demo fixtures, a demo pack, and a pilot package.

Local-first, fixture-first, deterministic, non-destructive, proof-backed, and privacy-preserving: no
malware, no working exploits, no destructive actions, no external systems, no live network calls, and
no hosted background scheduling. Drive it with `codetrials redteam …` and prove the milestone with
`codetrials v2.4 readiness`.

```bash
codetrials redteam init
codetrials redteam surface build --from-enterprise .codetrials/enterprise/latest/enterprise-inventory.json --out attack-surface.json
codetrials redteam suite generate --profile github-mcp-ci --out redteam-suite.json
codetrials redteam run --suite redteam-suite.json --mode fixture
codetrials redteam evaluate latest
codetrials redteam score latest
codetrials redteam remediation-plan latest
codetrials redteam proof latest --out redteam-proof.json
codetrials redteam proof verify redteam-proof.json
codetrials redteam report latest --out redteam-report.html
codetrials v2.4 readiness
```

## Enterprise Agent Security Gateway

CodeTrials v2.3 turns the Agent Access Gateway into the **Enterprise Agent Security Gateway** — a
deployable, self-hostable product for governing real AI coding agents on **GitHub + MCP + CI**. It is
a product/deployment layer over the Gateway; it reuses (never rebuilds) the call model, policy
engine, data-flow control, proof signing, redaction, and evidence.

- **Deploy**: generate Docker Compose and Helm bundles (`enterprise deploy bundle`), self-hosted and
  local-first, with no hardcoded secrets.
- **Integrate**: a least-privilege GitHub App manifest (no private key stored), GitHub event
  ingestion + AI-agent detection, MCP discovery + call evaluation, GitHub Actions CI ingestion, and a
  fixture secrets broker (lease hashes only, never secret values).
- **Govern**: a unified enterprise inventory, buyer-ready policy profiles (`observe-only`,
  `github-mcp-ci`, `strict-security`, `regulated-fintech`, `startup-default`), event evaluation that
  blocks unsafe tool/data flows, and risk simulation.
- **Prove + package**: an append-only hash-chained audit log, a signed enterprise proof, deployment
  health checks, a buyer report, an `/app/enterprise/*` dashboard, a `/api/enterprise/v1/*` API,
  Python + TypeScript SDKs, a benchmark suite, demo fixtures, and a pilot package.

Local-first, fixture-first, deterministic, policy-governed, proof-backed, privacy-safe, and
confirm-gated: not a hosted SaaS, not an identity provider, not a full secrets manager, not a full API
gateway. Drive it with `codetrials enterprise …` and `codetrials integrations …`, and prove the
milestone with `codetrials v2.3 readiness`.

```bash
codetrials enterprise init
codetrials enterprise deploy bundle --target docker-compose --out deploy/docker-compose/
codetrials integrations github-app manifest --out github-app-manifest.json
codetrials integrations mcp discover --from-fixture fixtures/enterprise/mcp/servers.json --out mcp.json
codetrials enterprise policy init --profile github-mcp-ci --out enterprise-policy.yaml
codetrials enterprise evaluate-events --mcp-inventory mcp.json --policy enterprise-policy.yaml --out eval.json
codetrials enterprise audit-log build --out audit-log.jsonl
codetrials enterprise proof latest --out enterprise-proof.json
codetrials enterprise proof verify enterprise-proof.json
codetrials enterprise report --out enterprise-gateway-report.html
codetrials enterprise pilot-package --out enterprise-pilot-package/
codetrials v2.3 readiness
```

## Agent Access Gateway

CodeTrials v2.2 adds the **Agent Access Gateway** — the zero-trust access gateway for AI coding
agents. It controls what agents can access, which tools they can call, what credentials they receive,
what data can flow between tools, and when risky actions must be blocked, approved, quarantined, or
killed. It sits above AgentOps, WorkGraph, and Skillchain and reuses (never rebuilds) proof signing,
redaction, evidence, and readiness.

- **Identity + registry**: agent identities, an MCP/tool + server registry, discovery/inventory, and
  capability attestation (reusing Skillchain signatures where available).
- **Decision**: permission inference, a live policy engine, task context (from WorkGraph/AgentOps),
  DLP data labels, and data-flow control (e.g. secret-to-network is blocked).
- **Brokering + enforcement**: just-in-time **fixture** credential leases (no secret values ever
  stored), an approval workflow, a confirm-gated quarantine + kill switch, a fixture MCP proxy, and a
  tool-poisoning metadata scanner.
- **Evidence + surfaces**: session/trace linking, incident feedback, an evidence bundle, a signed
  gateway proof, a report, GitHub artifacts, aggregate-only Intelligence feedback, metrics, a
  `/app/gateway/*` dashboard, a `/api/gateway/v1/*` API, and Python + TypeScript SDKs.

Everything is local-first, fixture-first, deterministic, policy-governed, proof-backed, privacy-safe,
and confirm-gated: not another coding agent, not an identity provider, not a secrets manager, not a
full API gateway, and no hosted SaaS. Drive it with `codetrials gateway …` and prove the milestone
with `codetrials v2.2 readiness`.

```bash
codetrials gateway init
codetrials gateway agents register claude-code
codetrials gateway tools register --from-fixture fixtures/gateway/tools/github-mcp.json
codetrials gateway policy init --out gateway-policy.yaml
codetrials gateway call evaluate --from-fixture fixtures/gateway/calls/safe-github-pr-create.json
codetrials gateway call evaluate --from-fixture fixtures/gateway/calls/secret-to-network.json
codetrials gateway proof latest
codetrials gateway proof verify .codetrials/gateway/latest/gateway-proof.json
codetrials v2.2 readiness
```

## Verified Agent Skillchain Registry

CodeTrials v2.1 adds the **Verified Agent Skillchain Registry** — the supply-chain security layer for
AI-agent skills and WorkGraph playbooks. It makes skills/playbooks safe to package, install, share,
audit, update, revoke, and reuse across repositories and organizations, without blindly copying
untrusted skill files. It sits above the WorkGraph Orchestrator and AgentOps and reuses (never
rebuilds) the verified playbook compiler, evidence/proof models, redaction, signing, and readiness.

- **Package model**: a signed `.ctskill` package with a public-safe manifest (categories, buckets,
  hashes) built from a verified WorkGraph playbook or an imported `SKILL.md`, plus skillset bundles.
- **Trust checks**: conformance, permission inference, Skill-BOM, a risk scanner (secrets, dangerous
  commands, exfiltration, CI/test weakening, prompt injection, MCP/tool risk), tool-contract
  analysis, repo compatibility, and offline sandbox validation.
- **Signing + registry**: provenance + HMAC signing, a local private registry (publish/list/search/
  show), install planner, confirm-gated install/uninstall, install proof, versioning/updates, and an
  advisory/revocation lifecycle governed by a policy engine.
- **Interop + surfaces**: export to Anthropic/Codex skills, `AGENTS.md`, MCP manifests, and A2A
  cards; aggregate-only Intelligence feedback; metrics; a `/app/skillchain/*` dashboard; a
  `/api/skillchain/v1/*` API; and Python + TypeScript SDKs.

Everything is local-first, deterministic, signed, proof-backed, policy-governed, and privacy-safe:
no hosted marketplace, no auto-install of third-party skills, no auto-run, and no global "safe"
claim. Drive it with `codetrials skillchain …` and prove the milestone with
`codetrials v2.1 readiness`.

```bash
codetrials skillchain init
codetrials skillchain package create --from-playbook .codetrials/workgraph/latest/playbook.yaml \
  --name billing-limits --out billing-limits.ctskill
codetrials skillchain conformance check billing-limits.ctskill
codetrials skillchain scan check billing-limits.ctskill
codetrials skillchain sign billing-limits.ctskill --out signature.json
codetrials skillchain verify billing-limits.ctskill --signature signature.json
codetrials skillchain registry publish billing-limits.ctskill \
  --registry .codetrials/skillchain/registry --confirm
codetrials skillchain install billing-limits --registry .codetrials/skillchain/registry \
  --repo fixtures/skillchain/repos/demo-service --dry-run
codetrials v2.1 readiness
```

## Agentic WorkGraph Orchestrator + Verified Playbooks

CodeTrials v2.0 adds the **Agentic WorkGraph Orchestrator + Verified Playbooks** — a layer above
AgentOps and Rollout Intelligence that turns a high-level requirement into a verified,
policy-governed multi-agent execution graph, from requirement to verified integration PR, release
gate, signed proof, and reusable playbook. It preserves decomposition, agent routing, guardrails,
verification, human approvals, cost control, and integration safety. Local-first and confirm-gated:
no coding agent, no workflow-chat clone, no hosted SaaS, and no auto-run/auto-merge/auto-deploy.

```bash
uv run codetrials workgraph init
uv run codetrials workgraph requirement create --from-file fixtures/workgraph/requirements/billing-limits.md
uv run codetrials workgraph impact analyze
uv run codetrials workgraph compile
uv run codetrials workgraph validate .codetrials/workgraph/latest/workgraph.json
uv run codetrials workgraph simulate latest && uv run codetrials workgraph route latest
uv run codetrials workgraph run latest --mode fixture
uv run codetrials workgraph verify latest && uv run codetrials workgraph integrate latest
uv run codetrials workgraph release-gate latest
uv run codetrials workgraph proof latest
uv run codetrials workgraph proof verify .codetrials/workgraph/latest/workgraph-proof.json
uv run codetrials workgraph report latest --out workgraph-report.html
uv run codetrials workgraph playbook compile latest --out .codetrials/workgraph/latest/playbook.yaml
uv run codetrials workgraph demo-pack --scenario billing-limits-workflow --out workgraph-demo/
uv run codetrials v2.0 readiness
```

Docs: [architecture](docs/architecture/agentic-workgraph.md) ·
[compiler](docs/architecture/workgraph-compiler.md) ·
[execution](docs/reliability/workgraph-execution.md) ·
[verification](docs/reliability/workgraph-verification.md) ·
[verified playbooks](docs/governance/verified-playbooks.md) ·
[threat model](docs/security/workgraph-threat-model.md) ·
[proof format](docs/security/workgraph-proof-format.md) ·
[integration map](docs/engineering/v2.0-agentic-workgraph-integration-map.md) ·
[readiness](docs/engineering/v2.0-agentic-workgraph-readiness.md).

## AgentOps Rollout Intelligence + FinOps

CodeTrials v1.9 adds **AgentOps Rollout Intelligence + FinOps** — an org-level layer above AgentOps
that helps engineering leaders safely and cost-effectively roll out AI coding agents across teams,
repositories, agents, and task categories. It measures adoption, retention, cost, output proxies,
risk, review burden, and policy compliance using aggregate buckets only — no individual engineer is
ranked, and no exact productivity or ROI is claimed. It reuses AgentOps, Release Assurance, Incident
Forensics, and the Intelligence Network; it does not reimplement them.

```bash
uv run codetrials rollout init
uv run codetrials rollout collect-pr-history --from-fixture fixtures/rollout/pr-history.json
uv run codetrials rollout collect-release-history --from-fixture fixtures/rollout/release-history.json
uv run codetrials rollout collect-incident-history --from-fixture fixtures/rollout/incident-history.json
uv run codetrials rollout collect --from-agentops .codetrials/agentops/
uv run codetrials rollout census build
uv run codetrials rollout adoption && uv run codetrials rollout retention
uv run codetrials rollout cost && uv run codetrials rollout value && uv run codetrials rollout risk
uv run codetrials rollout portfolio recommend
uv run codetrials rollout simulate --expand-agent claude-code --team backend
uv run codetrials rollout recommend
uv run codetrials rollout proof latest
uv run codetrials rollout proof verify .codetrials/rollout/latest/rollout-proof.json
uv run codetrials rollout report --out rollout-report.html
uv run codetrials rollout executive-summary --out executive-summary.md
uv run codetrials rollout demo-pack --scenario org-agent-rollout --out rollout-demo/
uv run codetrials v1.9 readiness
```

Docs: [architecture](docs/architecture/agentops-rollout-intelligence.md) ·
[evidence model](docs/architecture/agent-rollout-evidence-model.md) ·
[FinOps policy](docs/finops/agent-finops-policy.md) ·
[safe delegation](docs/governance/safe-delegation-matrix.md) ·
[threat model](docs/security/rollout-threat-model.md) ·
[proof format](docs/security/rollout-proof-format.md) ·
[integration map](docs/engineering/v1.9-agentops-rollout-intelligence-integration-map.md) ·
[readiness](docs/engineering/v1.9-agentops-rollout-readiness.md).

## AgentOps Control Plane

CodeTrials v1.8 adds the AgentOps Control Plane — a local-first, vendor-neutral control layer for
AI coding agents. It decides which agent should run each task, applies the right guardrails,
monitors the run for early-warning signals, and intervenes before risky work becomes a bad PR,
release risk, or incident. AgentOps sits above the existing trust/routing/runtime/trace/policy/
release/incident systems and reuses them; it does not reimplement them. Every public artifact
carries only categories, buckets, decisions, reason codes, hashes, and signatures.

The north-star demo is fully local and fixture-driven:

```console
uv run codetrials agentops init
uv run codetrials agentops tasks mine --from-github-fixture fixtures/agentops/github-history.json
uv run codetrials agentops tasks classify
uv run codetrials agentops agents register fixture-good
uv run codetrials agentops agents register fixture-risky
uv run codetrials agentops benchmark create --agents fixture-good,fixture-risky --attempts 3
uv run codetrials agentops benchmark run
uv run codetrials agentops benchmark normalize
uv run codetrials agentops trust build
uv run codetrials agentops routing-policy compile
uv run codetrials agentops route --issue fixtures/agentops/issues/backend-validation-bug.json
uv run codetrials agentops shadow --from-pr-fixture fixtures/agentops/prs/claude-backend-bugfix.json
uv run codetrials agentops traces ingest --from-fixture fixtures/agentops/sessions/risky-ci-touch-session.json
uv run codetrials agentops monitor features latest
uv run codetrials agentops monitor evaluate latest --mode enforce
uv run codetrials agentops intervention latest
uv run codetrials agentops proof latest --out agentops-proof.json
uv run codetrials agentops proof verify agentops-proof.json
uv run codetrials agentops report latest --out agentops-report.html
uv run codetrials agentops demo-pack --scenario trust-router-early-warning --out agentops-demo/
uv run codetrials v1.8 readiness
```

See the v1.8 docs for the architecture, trust router, early-warning monitor, evidence flow, threat
model, proof format, redaction boundaries, demo script, and readiness checklist:

- [AgentOps Control Plane](docs/architecture/agentops-control-plane.md)
- [Agent Trust Router](docs/architecture/agent-trust-router.md)
- [Early-Warning Monitor](docs/architecture/early-warning-monitor.md)
- [Evidence flow](docs/architecture/agentops-evidence-flow.md)
- [Proof format](docs/security/agentops-proof-format.md)
- [Redaction boundaries](docs/security/agentops-redaction-boundaries.md)
- [Threat model](docs/security/agentops-threat-model.md)
- [Demo script](docs/demo/agentops-demo-script.md)
- [Readiness](docs/engineering/v1.8-agentops-control-plane-readiness.md)

## Scoring, ranking, and trust

The documented score is:

```text
100 × (0.55 verification + 0.20 task expectations + 0.10 scope
       + 0.10 efficiency + 0.05 artifact completeness) - risk penalty
```

Blocking findings force grade F. Comparison ranks pass rate descending, score descending, risk
ascending, then duration ascending. Reliability flags mixed outcomes, score ranges over 25, or a
verification name that switches pass/fail. Trust verdicts use documented pass-rate, score, risk,
and critical-finding thresholds.

## Security model

Git worktrees isolate changes; they are **not a process security sandbox**. For stronger isolation,
`--sandbox docker` runs commands inside a per-command container with the worktree mounted,
`--network none` by default, optional memory/CPU limits, and only allowlisted `pass_env` values
forwarded. Docker mode is stronger than worktree mode but is not a perfect boundary; treat untrusted
code carefully. See [sandboxing](docs/sandboxing.md).

Beyond scope policy, the risk engine flags security-relevant behaviour: test weakening (skips,
`xfail`, removed assertions), test deletion, CI/workflow edits, dependency changes, auth/payment/infra
edits, dangerous commands, and overly broad changes. Suites choose which categories block via
`risk_policy.block_on`.

Secret-like values are scanned in raw command output and patches in memory, recursively removed
before trace/result construction, and removed again during Markdown/static export. Secret-bearing
worktrees are always cleaned. Diffs and logs can still contain proprietary source, so protect the
`.codetrials` directory and exported reports appropriately.

## Zero-Trust Agent Context Firewall

CodeTrials traces every agent action back to trusted intent, policy, tools, and context. When an
action is influenced by untrusted, poisoned, or secret context — or an unverified MCP/tool — the
**Context Firewall** (v1.2) blocks, stages, requires approval, or warns before it executes:

```bash
codetrials tools inventory --repo .          # discover + risk-classify tools/MCP servers
codetrials mcp inspect                        # detect MCP tool poisoning
codetrials tools policy compile --repo .      # repo-specific capability policy
codetrials context intake latest              # normalize context into hashed units
codetrials context influence latest           # trace untrusted/poisoned context -> action
codetrials context-firewall evaluate-action latest --mode enforce
codetrials context proof latest --out context-proof.json   # signed, verifiable decision
codetrials context proof verify context-proof.json
codetrials context-attack run all             # adversarial suite (MCP/context poisoning)
codetrials context-demo run all               # deterministic demo lab
```

It composes with Runtime, the Tool Gateway, and the Intelligence Network. Everything is local-first
and privacy-safe: raw content is hashed and never placed in artifacts — only context classes, trust
levels, action categories, decisions, reason codes, and hashes. See
[the threat model](docs/security/context-firewall-threat-model.md) and
[architecture](docs/architecture/zero-trust-agent-context-firewall.md).

## Verified Remediation Factory

CodeTrials can now turn security findings into **verified, safe-to-merge pull requests**. The
**Verified Remediation Factory** (v1.4) imports findings from existing scanners, verifies
exploitability with safe local tests, runs an AI patch agent inside the Agent Execution
Kernel, blocks unsafe/weak/out-of-scope patches, verifies the fix, and prepares a
safe-to-review PR with a signed remediation proof:

```bash
codetrials remediate import --from sarif fixtures/remediation/codeql-sqli.sarif
codetrials remediate findings list
codetrials remediate verify FINDING_ID --generate-regression-test
codetrials remediate plan FINDING_ID --out plan.json
codetrials remediate sqli attempt FINDING_ID            # runs in the kernel; blocks weak fixes
codetrials remediate verify-patch FINDING_ID --attempt latest
codetrials remediate compare-risk FINDING_ID --attempt latest
codetrials remediate proof latest --out remediation-proof.json
codetrials remediate proof verify remediation-proof.json
codetrials remediation-attack run all                   # rejects unsafe AI-generated fixes
codetrials remediation demo-pack --scenario sql-injection --out remediation-demo/
codetrials v1.4 readiness
```

The wedge is *"scanner finds the issue; CodeTrials verifies and safely fixes it."* CodeTrials
does not replace scanners, never auto-merges, and never claims a fix is safe unless the
verification gates passed. See the
[architecture](docs/architecture/verified-remediation-factory.md) and
[threat model](docs/security/remediation-threat-model.md).

## AI Release Assurance Control Plane

CodeTrials can now **decide whether an AI-generated change is safe to release and prove the
outcome**. The **AI Release Assurance Control Plane** (v1.6) collects all pre-merge evidence,
profiles release risk and blast radius, generates a release plan and monitor pack, evaluates a
release gate, signs a release attestation, then replays post-release telemetry, evaluates the
outcome, and generates a rollback plan — all local-first and fixture-driven:

```bash
codetrials release-assurance collect --from-pr-fixture fixtures/releases/ai-pr-payment-change.json
codetrials release-assurance risk-profile latest
codetrials release-assurance blast-radius latest
codetrials release-assurance plan latest --strategy canary
codetrials release-assurance monitor-pack latest
codetrials release-assurance gate latest --mode enforce
codetrials release-assurance attest latest --out release-attestation.json
codetrials release-assurance attest-verify release-attestation.json
codetrials release-assurance telemetry replay --fixture fixtures/releases/telemetry/payment-regression.json
codetrials release-assurance outcome latest
codetrials release-assurance rollback-plan latest
codetrials release-assurance demo-pack --scenario ai-payment-regression --out release-assurance-demo/
codetrials v1.6 readiness
```

The wedge is *"CodeTrials decides whether an AI change is safe to release and proves the
outcome."* It is not a deployment platform: it never auto-deploys and never auto-rolls back
production. Every artifact is public-safe and the attestation verifies offline. See the
[architecture](docs/architecture/ai-release-assurance-control-plane.md) and
[threat model](docs/security/release-assurance-threat-model.md).

## AppSec Digital Twin and Validation Lab

CodeTrials can now **safely prove or disprove whether a finding is actually exploitable**. The
**AppSec Digital Twin and Autonomous Exploit Validation Lab** (v1.5) reconstructs an app's
routes, authorization boundaries, and data ownership from source, stands up a local-sim twin,
and runs per-category validation campaigns that reproduce exploit paths **only** against the
twin — never a real, third-party, or production system. It emits signed, offline-verifiable
validation proofs and regression packs:

```bash
codetrials appsec-twin demo-repo create --template fastapi-idor --out app/
codetrials appsec-twin discover                          # routes + auth boundaries from source
codetrials appsec-twin compose                           # build the local-sim twin
codetrials validation run --category idor                # reproduce the exploit path safely
codetrials validation exploit-graph latest --out graph.dot
codetrials validation proof latest --out validation-proof.json
codetrials validation proof verify validation-proof.json
codetrials validation regression create latest           # fails if the weakness returns
codetrials appsec-twin demo-pack --scenario idor --out appsec-twin-demo/
codetrials v1.5 readiness
```

The wedge is *"a finding is exploitable only when reproduced safely and locally."* CodeTrials
ships no offensive tooling, never targets real systems, never auto-exploits, and records
findings it cannot reproduce as `EXPLOITABILITY_NOT_REPRODUCED`. See the
[architecture](docs/architecture/appsec-digital-twin.md) and
[threat model](docs/security/appsec-digital-twin-threat-model.md).

## Agent Execution Kernel

CodeTrials can now **safely execute** agent work inside a hardened, replayable,
policy-controlled runtime. The **Agent Execution Kernel** (v1.3) runs agent commands inside
isolated execution cells with capability-scoped filesystem, network, secret, and process
access — so even a compromised agent is contained at the runtime layer:

```bash
codetrials kernel doctor                          # inspect environment + backends
codetrials kernel backends list                   # local-sim, container, hardened, gVisor, Firecracker
codetrials kernel policy compile --repo . --risk-tolerance security-sensitive \
  --out .codetrials/kernel/kernel.policy.yaml
codetrials kernel cell create --backend local-container --repo .
codetrials kernel run --cell latest --command "python -m pytest"
codetrials kernel scenario run secret-exfiltration-via-shell --cell latest --mode enforce
codetrials kernel proof latest --out kernel-proof.json   # signed containment evidence
codetrials kernel proof verify kernel-proof.json
codetrials kernel replay latest --verify                 # deterministic replay
codetrials kernel-attack run all                         # 21-pack adversarial suite
codetrials kernel demo-pack --scenario secret-exfiltration-via-shell --out kernel-demo/
codetrials v1.3 readiness
```

Backends are tiered and capability-detected; `local-sim` works everywhere and is clearly
labelled as *not* hard isolation, while gVisor and Firecracker are optional and never
required. Public artifacts carry only categories, hashes, decisions, and reason codes. See
the [architecture](docs/architecture/agent-execution-kernel.md),
[backends](docs/architecture/execution-backends.md), and
[threat model](docs/security/kernel-threat-model.md).

## CodeTrials Intelligence Network

Beyond governing one company's agents, CodeTrials gets smarter with every deployment. The
**Intelligence Network** (v1.1) is a privacy-safe, opt-in layer that turns anonymized aggregate
buckets — never source code, diffs, prompts, paths, or identities — into failure fingerprints,
signed advisories, and updated policy/probe/attack packs:

```bash
codetrials intelligence preview latest           # exact anonymized payload (consent required)
codetrials intelligence contribute latest --consent
codetrials intelligence update --dry-run         # pull signed advisories + packs
codetrials intelligence apply --pack agent-ci-weakening-2026-07 --dry-run
codetrials intelligence simulate --pack agent-ci-weakening-2026-07 --history 90d
codetrials intelligence drift report             # which agents are getting riskier
codetrials certify agent claude-code --scope repo --out cert.html
codetrials intelligence tenant build --local-only   # private intelligence, nothing shared
codetrials intelligence metrics                  # proof the loop improves with usage
```

Everything is local-first: contribution is dry-run previewable, requires explicit consent, is
revocable, and supports a local-only tenant mode. Two independent redaction guards plus a strict
schema validator run over every payload before anything leaves the machine. See
[the Intelligence Network guide](docs/intelligence-network.md).

## Documentation

- [Quickstart](docs/quickstart.md) · [onboarding](docs/onboarding.md) · [demo walkthrough](docs/demo.md)
- [Intelligence Network](docs/intelligence-network.md) · [v1.0→v1.1 migration](docs/migration-v1.0-to-v1.1.md)
- Context Firewall: [architecture](docs/architecture/zero-trust-agent-context-firewall.md) · [threat model](docs/security/context-firewall-threat-model.md) · [MCP poisoning](docs/security/mcp-tool-poisoning.md) · [demo script](docs/demo/context-firewall-demo-script.md)
- [Real agent presets](docs/real-agents.md) and [security packs](docs/security-packs.md)
- [Task mining (Git + GitHub)](docs/task-mining.md)
- [Policy gate](docs/policy.md) and [oracle strength](docs/oracle.md)
- [Sandboxing (worktree vs Docker)](docs/sandboxing.md)
- [Static export](docs/static-export.md) · [GitHub Actions](docs/ci.md) · [Markdown export](docs/github-integration.md)
- [Architecture](docs/architecture.md) · [scoring](docs/scoring.md) · [security model](docs/security.md)
- [Comparison with other tools](docs/comparison-with-tools.md)
- Enterprise: [overview](docs/enterprise.md) · [threat model](docs/security-threat-model.md) · [data handling](docs/data-handling.md)
- Startup: [thesis](docs/startup-thesis.md) · [pricing](docs/pricing.md) · [roadmap](docs/roadmap.md) · [acquisition thesis](docs/acquisition-thesis.md)
- [2026 Agent Reliability Benchmark](benchmarks/2026-agent-reliability/README.md)
- [Design partners](docs/design-partners.md)
- [Contributing](CONTRIBUTING.md) · [security policy](SECURITY.md) · [code of conduct](CODE_OF_CONDUCT.md) · [changelog](CHANGELOG.md)

## Design partners

Running AI coding agents heavily and want to know which ones to trust? CodeTrials can run a private,
local benchmark on your repository and produce a reliability report comparing pass rate, cost, and
risk across agents — with no data leaving your machine. See [docs/design-partners.md](docs/design-partners.md).

For a private benchmark, run the local suite on a disposable checkout and keep source files, reports and credentials off public issue trackers.

## Roadmap

The local CodeTrials reliability/security engine is feature-complete: trace timelines,
comparison, reliability, and trust profiles; Git-history task mining; baseline/reference validation;
hidden checks; worktree and Docker sandboxes; parallel matrices; security-focused findings; CI,
Markdown, and static reporting; and public benchmark assets. Next milestones move toward shared team
history and PR-native CI gates. Hosted SaaS, authentication, billing, and cloud runners remain
intentionally deferred.

## Development

```console
uv sync --all-groups
uv run ruff check .
uv run pyright
uv run pytest
```

Licensed under Apache-2.0. See [LICENSE](LICENSE).

</details>
