# Source-only compatibility catalog

Older experiments and their full command catalog remain here so existing development workflows, fixtures and recorded studies can still run. They are outside the installable evaluator and are not supported product features. This preserves the original 53,608-line command file for compatibility. Do not add commands to it.

Use `uv sync --frozen --all-groups` in the repository root for a development install. It adds both source roots. The ten suite commands in `src/codetrials/commands` and the two offline review commands run without loading this catalog. A source checkout can still run `uv run codetrials --all`.

Run `uv run python tools/typecheck.py` for strict checking across the two source roots. It stages the merged namespace because static analysis cannot follow pkgutil's runtime path extension. Run `uv run pytest` to include the legacy tests.
