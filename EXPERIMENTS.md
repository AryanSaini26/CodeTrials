# CodeTrials · Experiment archive

**Did the coding agent actually fix the bug?** CodeTrials runs a task in an isolated worktree, captures the patch and reruns repository checks. Compare repeated attempts to see which fixes pass, which leave the bug in place and which change more than the task allowed.

**[Compare two recorded patches](https://aryansaini.dev/demo/codetrials/?issue=sympy__sympy-23950&a=20250415_openhands&b=20250612_trae)** · Both passed four regression tests. Only one passed the repair test. [Try the scripted review](https://aryansaini.dev/#try-codetrials).

**[Test the original code before accepting a fix](https://aryansaini.dev/demo/codetrials/#reliability)** · Compare assertion failures, empty suites, timeouts and missing tools. The [Linux capture benchmark](benchmarks/runtime/capture.py) measures how much memory the Python parent allocates while draining both output streams.

[Watch the 20-second walkthrough](https://aryansaini.dev/work/codetrials/#patch-video) · [Try the demo](#quick-start) · [Walkthrough](docs/demo.md) · [Technical reference](PROJECT_REFERENCE.md) · [Development](#development)

[![Of four scripted changes, three pass tests. Only one passes scope and sensitive data checks.](docs/assets/walkthrough.gif)](https://aryansaini.dev/work/codetrials/#patch-video)

## What if the baseline never ran?

For `expected: fail`, verification now requires exit **1** without a timeout. A missing executable, termination signal, or pytest run with zero collected tests cannot validate the negative control. For other test tools, wrap the command to map a confirmed assertion failure to 1 and setup errors to a different code. An exit code alone cannot distinguish a broken test setup that also returns 1. Inspect the failure output and run a positive reference.

The runner retains the first MiB of each output stream plus a truncation marker. With explicitly forwarded secret values, a truncated stream is omitted altogether. On Linux, [the 32 MiB output probe](benchmarks/runtime/capture.py) reduced median peak Python allocations in the parent from **80.04 MiB to 5.00 MiB** over three trials per version on Python 3.12. This excludes the child and native allocations. Reproduce with `uv run python benchmarks/runtime/capture.py` and compare the same script against revision `92a4930`.

On POSIX, the runner drains both pipes and kills the command group on timeout. Detached processes can outlive the group. The fallback for Windows uses temporary disk space and terminates the direct child only. Use a disposable, resource-limited environment for unfamiliar code. [Regression tests](tests/test_runner_limits.py) cover deadlines, invalid bytes, simultaneous streams, redaction at the limit and negative controls.

The [CI suite](https://github.com/AryanSaini26/CodeTrials/actions/runs/50892507592/job/157092104143) passed **5,380 tests** with one optional gVisor check skipped. The browser demo uses recorded results and a local model. It does not execute submitted commands.

## Did the official evaluator agree?

I reran **50 published patches** from five agents on ten SymPy issues with the official SWE-bench harness. It resolved 43 and rejected seven. All 50 verdicts matched the published labels, including three cases the earlier targeted runner could not apply. Ten reference fixes passed. The candidates preserved 1,375 of 1,375 PASS_TO_PASS checks across runs.

[Official replay](https://github.com/AryanSaini26/CodeTrials/actions/runs/50839520354) · [Per-patch results](benchmarks/official/comparison.json) · [Run all 500 with your own predictions](benchmarks/official/README.md)

### Does the same agreement hold on a broader set?

I separately re-graded the [archived test output for a 500-issue OpenHands submission](https://github.com/AryanSaini26/CodeTrials/actions/runs/50841430036). Of 498 scorable logs, 494 verdicts matched the published results. One log was unavailable and one did not parse. All four differences involved Astropy.

The original results marked those four patches unresolved. In a [fresh Docker replay](https://github.com/AryanSaini26/CodeTrials/actions/runs/50845052952), all four patches and their reference fixes passed the target checks and 588 regression checks per group. The difference warrants comparing the original and current environments before revising any labels.

For SymPy #19040, the missing verdict had a different outcome. The reference passed 149 checks. The submitted patch [timed out after 20 minutes](https://github.com/AryanSaini26/CodeTrials/actions/runs/50842164480/job/156916905863) and [timed out again at five minutes](https://github.com/AryanSaini26/CodeTrials/actions/runs/50845052952/job/156926984112). I recorded a timeout separately from a completed test failure.

[All 500 archived outcomes](benchmarks/adjudication/audit.json) · [Five fresh comparisons with image IDs](benchmarks/adjudication/replay.json) · [Repeat the diagnostic runs](.github/workflows/discrepancies.yml)

## Can a scope check tell whether an agent fixed a bug?

Of **747 published patches across 12 repositories**, 425 cleared the implementation-only file rules. **141 of those 425 still failed to resolve the issue** in the published SWE-bench Verified results. Conversely, 225 patches flagged for review resolved the issue. A filename can tell us who should review an edit. It cannot establish that the fix works.

[Run the evaluation](https://github.com/AryanSaini26/CodeTrials/actions/workflows/agent-replay.yml) · [Sampling and controls](benchmarks/agents/README.md) · [Public submissions](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified)

Five CI workers check submissions from OpenHands, Warp, TRAE, Bloop and Gru. Five separate workers run 50 selected SymPy patches three times each in fresh network-disabled containers. Every issue has both an unpatched and a reference-fix control. The report separates inconsistent outcomes, application errors, timeouts and test failures. See the **score** job and its JSON artifact for the exact confusion matrix. The separate official run above measures what this shortcut missed.

## Check a real pull request

[Run the public replay in a fork](https://github.com/AryanSaini26/CodeTrials/actions/workflows/field-check.yml) · [Report your result](https://github.com/AryanSaini26/CodeTrials/issues/new?template=reproduction.md)

To see whether an agent edited tests or workflows, run this from CodeTrials with Python 3.12, Git and uv. Replace the checkout path and commit range with yours.

```bash
uv run --frozen python tools/change_scope.py HEAD^ HEAD --repo /path/to/project --names
```

The [command](tools/change_scope.py) reads committed filenames locally. It treats renames as a deletion and an addition so moving a test cannot hide its old path. Omit `--names` for counts only. Use `--strict` to exit 1 when a listed path matches. Test edits can be legitimate. Review the paths before deciding whether to block a change.

The advisory workflow runs on pull requests. For an independent run, fork the project, enable Actions and select **Change scope and public replay → Run workflow** in your fork. The [cross-check](tools/verify_scope.py) compares 40 non-merge commits each from Poetry, Black and pytest against full Git tree differences and a separate path classifier. It executes no code from those repositories. A pass checks inventory and rule consistency only. It does not establish the intent or correctness of a patch.

## Can a failing example guide the next repair?

Two patches passed the examples available to the editor but failed on other inputs. I added [counterexample-guided search](benchmarks/transfer/refine.py). It retains a failing input and its expected answer, rejects edits that repeat the mistake and tests the next candidate. On two known QuixBugs tasks, the replacements reduced failures from **1,305 to 0 on 2,000 generated cases**. [Inspect the examples and independent checks](benchmarks/transfer/refinement.md). The original blind score below stays unchanged.

## Frozen repair results

| What changed | Result | Limit |
| --- | --- | --- |
| [Expanded syntax search](benchmarks/transfer/external.md) | 68 → 82 of 164 passing HumanEvalPack tasks | Fixed ranker, visible examples |
| [Extra inputs](benchmarks/transfer/expanded-audit.json) | 723 wrong outputs from three otherwise passing fixes | Two references had to agree |
| [Follow-up on all 12 incomplete tasks](benchmarks/transfer/gaps.md) | 13 mismatches in 3,070 additional checks | Separate contracts, same frozen selections |
| [QuixBugs](benchmarks/transfer) | 9 of 26 eligible tasks passed held-out examples | No task-specific corrections included |

## Can an agent change the tests?

A check for `tests/` missed a real pytest change in `testing/python/integration.py`. I updated the [example suite](examples/suites/multi-agent-suite.yaml) and tested its file rules against 319 additional SWE-bench Verified patch pairs. It flagged all 319 pairs with test edits and none of the 319 implementation-only controls. [See the original miss, the false-positive example and the limits of syntax search](benchmarks/transfer/repository.md).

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

For a private benchmark, run the suite on a disposable checkout. Keep credentials, source and reports off public issue trackers.

<details>
<summary>CLI reference by feature and release</summary>

Prefix CLI commands with `uv run` in a source checkout. The [technical reference](PROJECT_REFERENCE.md) covers setup, release boundaries and Continuous Agent Assurance. For the Product Experience, see [frontend/](frontend/) and use `npm run` there to list available scripts.

| Component | Command help | Release check or guide |
| --- | --- | --- |
| AI Change Incident Forensics and Recovery | `codetrials incident ingest --help` | `codetrials v1.7 readiness` |
| AgentOps Control Plane | `codetrials agentops --help` | `codetrials v1.8 readiness` |
| Rollout Intelligence | `codetrials rollout --help` | `codetrials v1.9 readiness` |
| WorkGraph | `codetrials workgraph --help` | `codetrials v2.0 readiness` |
| Skillchain | `codetrials skillchain --help` | `codetrials v2.1 readiness` |
| Agent Access Gateway | `codetrials gateway --help` | `codetrials v2.2 readiness` |
| Enterprise Agent Security Gateway | `codetrials enterprise --help` | `codetrials v2.3 readiness` |
| Continuous Agent Red Team | `codetrials redteam --help` | `codetrials v2.4 readiness` |
| Agent Detection & Response | `codetrials adr --help` | `codetrials v2.5 readiness` |
| Agent Trust Center | `codetrials trust --help` | `codetrials v2.6 readiness` |
| Agent Telemetry Sensor Runtime | `codetrials sensor --help` | `codetrials v2.8 readiness` |
| Unified Console | `codetrials console --help` | `codetrials v2.9 readiness` |
| Design Partner Launch Kit | `codetrials launch demo-pack --help` | `codetrials v3.0 readiness` |
| Public Launch Surface | `codetrials market demo-pack --help` | `codetrials v3.1 readiness` |
| Agentic Change Assurance | `codetrials change --help` | `codetrials v3.3 readiness` |
| Live GitHub App + CI Pilot Bridge | `codetrials live --help` | `codetrials v3.4 readiness` |
| MCP Trust Fabric + Tool Posture Scanner | `codetrials mcp-trust --help` | [Guide](PROJECT_REFERENCE.md) |
| Agent Identity & Authorization Fabric | `codetrials identity --help` | [Guide](PROJECT_REFERENCE.md) |
| Agentic Exposure Management | `codetrials exposure --help` | [Guide](PROJECT_REFERENCE.md) |
| Continuous Agentic Exposure Management | `codetrials control-tower --help` | [Guide](PROJECT_REFERENCE.md) |
| Enterprise Evidence Router | `codetrials evidence-router --help` | [Guide](PROJECT_REFERENCE.md) |
| Paid Pilot Appliance | `codetrials assessment --help` | [Guide](PROJECT_REFERENCE.md) |
| Continuous Assurance | `codetrials contract --help` | [Guide](PROJECT_REFERENCE.md) |
| Agent Trust Exchange | `codetrials exchange --help` | [Guide](PROJECT_REFERENCE.md) |
| Commercial Proof | `codetrials commercial --help` | [Guide](PROJECT_REFERENCE.md) |

For local fixtures, MCP Trust does not perform unauthorized live MCP scanning. Read the [MCP Trust architecture](docs/architecture/mcp-trust-fabric.md), [privacy boundaries](docs/security/mcp-trust-privacy-boundaries.md) and [demo script](docs/demo/mcp-trust-demo-script.md) before using these commands.

```bash
uv run codetrials mcp-trust benchmark run all
uv run codetrials mcp-trust privacy check --target .codetrials/mcp-trust/latest
uv run codetrials mcp-trust demo pack trusted-local-github --out mcp-trust-demo/
```

</details>
