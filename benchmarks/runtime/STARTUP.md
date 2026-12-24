# Suite validation startup

Run `uv run python benchmarks/runtime/startup.py` at the repository root. Both dispatchers validate the same example in separate processes. The script alternates execution order, discards one warmup per path and verifies identical stdout before reporting medians. No agent or task runs.

| Path | Five wall times in seconds | Median |
| --- | --- | --- |
| Full command catalog | 1.9099, 1.9077, 1.8837, 2.0256, 1.9293 | 1.9099 |
| Suite commands | 0.4123, 0.4265, 0.4535, 0.4684, 0.5171 | 0.4535 |

Local Linux, Python 3.12, concurrent background work. These numbers cover process startup, imports, CLI construction, parsing and validation. They say nothing about the time needed to run a coding agent. The full compatibility catalog remains available through `codetrials --all`.
