# CodeTrials

**Did the coding agent actually fix the bug?** CodeTrials runs a task in an isolated worktree, captures the patch and reruns repository checks. Compare repeated attempts to see which fixes pass, which leave the bug in place and which change more than the task allowed.

**[Compare two recorded patches](https://aryansaini.dev/demo/codetrials/?issue=sympy__sympy-23950&a=20250415_openhands&b=20250612_trae)** · Both passed four regression tests. Only one passed the repair test. [Try the scripted review](https://aryansaini.dev/#try-codetrials).

**[Test the original code before accepting a fix](https://aryansaini.dev/demo/codetrials/#reliability)** · Compare assertion failures, empty suites, timeouts and missing tools. The [Linux capture benchmark](benchmarks/runtime/capture.py) measures how much memory the Python parent allocates while draining both output streams.

**Standard tests missed wrong answers in three patches.** Of 82 standard passes, 67 passed every added check and 12 had incomplete evidence. Three accounted for 723 incorrect outputs across 60,913 extra inputs checked against two agreeing references. [Expanded study](benchmarks/transfer/expanded-audit.json) · [All experiments](EXPERIMENTS.md)

**[Review archived verdicts](https://aryansaini.dev/demo/codetrials/#experiment)** · Score disagreements without blocking merges. The [advisory report](ADVISORY.md) separates missing evidence from negative results and reviewer decisions from historical labels. The [command runner](src/codetrials/runtime/runner.py) now supports cancellation during output capture and after both pipes close.

```bash
uv run python benchmarks/official/shadow.py
```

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

[Walkthrough](docs/demo.md) · [Technical reference](PROJECT_REFERENCE.md) · [Development](EXPERIMENTS.md#development)
