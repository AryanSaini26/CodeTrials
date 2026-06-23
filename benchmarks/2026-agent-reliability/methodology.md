# Methodology

This benchmark is designed to be reproducible, neutral across vendors, and
honest about its limitations.

## Task selection

Tasks come from two sources:

1. **Curated tasks** — hand-written tasks with clear prompts, scoped
   `allowed_globs`, and reliable verification commands.
2. **Mined tasks** — candidates generated from real Git history with
   `codetrials generate-suite --from-git` (see [docs/task-mining.md](../../docs/task-mining.md)),
   then reviewed by a human.

Every task is validated so that:

- a `baseline_verify` step fails at `base_ref` (the bug is real), and
- the reference solution at `reference_ref` passes (the task is solvable).

## Running

- Each agent runs each task **2–3 times** to measure variance.
- Runs execute in isolated Git worktrees (or Docker via `--sandbox docker`).
- Full trace timelines are recorded for every attempt.
- Setup, agent, and verification commands are captured with exit codes,
  durations, stdout/stderr artifacts, and diffs.

## Scoring

The final score blends verification pass weight, task expectation adherence,
scope compliance, efficiency, and artifact completeness, minus a risk penalty.
See [docs/scoring.md](../../docs/scoring.md) for the exact formula.

- **Public checks** are shown in reports.
- **Hidden checks** affect the score but their output is suppressed unless
  `reporting.reveal_hidden_output` is set.

## Reliability and trust

- Reliability metrics report pass rate, score variance, and flakiness across
  attempts, with a confidence level.
- Trust profiles aggregate by task tag to recommend which agent to trust for
  bug fixes vs. refactors vs. sensitive code.

## Limitations

- Vendor CLIs and models change frequently; results are point-in-time.
- Verification quality bounds result quality: a weak test suite over-credits agents.
- Cost figures depend on configured per-run/per-minute pricing and are estimates.
- The fake agents are deterministic and exist to exercise the harness, not to
  represent any real product.
