# Contributing

CodeTrials targets Python 3.12 and uses uv for dependency and environment management.

```console
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --all-groups
make check
```

Keep changes local-first, typed, deterministic where practical, and backwards-compatible with
existing suites. Add focused tests for behavior changes. Never commit `.codetrials`, credentials,
provider transcripts, or generated evaluation worktrees.

Before opening a pull request, run `uv run ruff check .`, `uv run python tools/typecheck.py`, and `uv run pytest`.
Document changes to public CLI or suite configuration and update the changelog for user-visible
features.

## Release checks

Run `make check` in an editable checkout to check the active release. The separate archive job checks the pinned historical revision. The default Python wheel contains the evaluator. Test its installed commands outside the checkout with `tools/check_wheel.py` as in CI. Development uses Python 3.12. CI installs and exercises the release wheel separately on 3.13.

## Benchmark replays

Use the **Benchmark replay** workflow and select an experiment by name. Each selection runs its original steps and dependencies. The size option applies only to completion, and expansion only to external transfer. For local reproduction inspect the corresponding job and its pinned inputs. The workflow selects only experiments matching changed paths on pull requests and pushes. The selector uses the merge base on pull requests and the previous revision on pushes. Editing workflow wiring alone does not launch model jobs. CI still verifies the frozen results on every change.

## Frontend review

Never show forbidden private data in the public interface. Use only bundled examples and approved summary fields. Never add fake claims about customers, users, revenue or production outcomes. See [the display rules](docs/design/source-free-ui-rules.md). From `frontend/`, run lint, type checking, unit tests, a production build and Playwright against that build.
