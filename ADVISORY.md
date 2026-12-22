# Shadow review without a merge gate

Choose a consenting project, an independent reviewer and a time window before running. Freeze the checks, timeout and inclusion rules. Include consecutive eligible changes, including failures to evaluate. Run the extra checks in an isolated job with no deploy credentials. Do not run unfamiliar patches on a developer workstation. The summarizer only reads a local JSON file. It never executes patches or uploads labels.

1. Record normal CI and the initial review decision before showing the extra verdict. Use a stable unique case ID for each assessed revision.
2. Record flag if the extra checks found a regression, pass for a completed negative finding and unknown for missing, incomplete or untrustworthy evidence. Measure the extra job duration. Use null for an unavailable measurement.
3. Have the independent reviewer determine whether a regression exists, using a reproduction or an agreed reference, before disclosing the extra verdict. Preserve null for unresolved disagreements. Record a changed decision only if the reviewer confirms the advisory result affected it.
4. Save a JSON array and run the command below. A disagreement never fails the job. An invalid input fails validation.

```json
[
  {"case":"sample-a","verdict":"flag","regression":false,"extra_ms":1300,"decision_changed":false},
  {"case":"sample-b","verdict":"pass","regression":true,"extra_ms":800,"decision_changed":true},
  {"case":"sample-c","verdict":"unknown","regression":null}
]
```

```bash
uv run python -m codetrials.advisory observations.json
uv run python benchmarks/official/shadow.py
uv run python benchmarks/runtime/resident.py
uv run python benchmarks/runtime/capture.py
```

False alarms are flags on reviewed clean cases. Misses are passes on reviewed regressions. Unreviewed and inconclusive counts can overlap. Only known pairs enter the confusion matrix. Divide extra_ms by 60,000 for measured job minutes. Always report timing and decision coverage separately. The example is fictional.

## Archived check

Against 500 published outcomes, the [archive](benchmarks/adjudication/audit.json) comparison found 329 matching passes, 165 matching failures, four passes where the published result failed and no flags on published passes. Two logs could not be graded. These labels describe evaluator agreement. They are not independent reviewer labels. There are no recorded human decisions or CI timing observations in this dataset.

## Cancellation and memory

Pass a threading.Event as the cancel keyword to CommandRunner.run. Setting it before launch skips the command. During execution the runner checks at intervals of up to 50 ms while draining output or awaiting exit. Cancellation discards partial output and returns exit 130 with cancelled true. A natural 130 remains distinct. On POSIX the process group receives SIGKILL and the leader is reaped. A detached descendant can escape. The temporary-file fallback kills only the direct child. [Tests](tests/test_cancellation.py) cover quiet, noisy, closed-pipe and inherited-pipe processes.

For 32 MiB split across stdout and stderr, five fresh Linux Python 3.12 runs measured median parent peak RSS **34,196 KiB** and child peak RSS **27,784 KiB**. Parent samples were 34,196 / 34,452 / 34,196 / 34,004 / 34,164. Child samples were 27,784 / 27,784 / 27,788 / 27,784 / 27,788. Linux high-water marks can include inherited pages and occur at different times. Do not add them. The separate capture probe measures only Python parent allocations.

## Live pilot on CodeTrials

The [CI shadow job](.github/workflows/ci.yml) waits for ordinary checks. It records their status before running [a separate decision table](tools/shadow_review.py) against the PR revision. It runs on a fresh read-only runner without persisted credentials, deployment secrets or merge authority. It uploads shadow.json and writes the first disagreement to the job summary with input, expected decisions, actual decisions and a replay command. A missing artifact counts as missing evidence, never a pass.

The probe checks every pair of two-task status vectors (5 × 5 choices on each side), reversing the candidate order to exercise ID alignment. The 625 cases cover accounting in the paired selector API only. A green probe says nothing about arbitrary patch correctness. A separate [seeded control](tools/check_shadow.py) deliberately suppresses reported regressions. That breaks 96 combinations, including case 1, where the second task moves from a pass to a standard test failure. The real implementation reported all 625 correctly in the local run. The control never contributes to pilot outcomes.

~~~sh
uv run --frozen python tools/shadow_review.py --case 1
uv run --frozen python tools/check_shadow.py
~~~

Starting with the PR that introduces this job, take the first 20 consecutive distinct PR numbers targeting main with a checks run. Keep the earliest assessed head per PR, even if the job fails. For each, retain the normal result, head SHA, run URL, artifact, probe milliseconds, and the job's full elapsed time from Actions (including setup). Download artifacts before 90 days. List skipped jobs and cancelled or missing artifacts separately as unknown, with null timings when unavailable. Never substitute a later successful revision.

An independent reviewer should record an initial judgment before opening the advisory job, check the behavior at the recorded SHA and record whether the result changed that decision. Preserve a copy of the original artifact. In the review copy fill observation.regression and observation.decision_changed only with confirmed booleans. Set top-level reproduced to true, false or null and ci_job_ms to the full job duration in milliseconds or null. Include the supporting link separately. Divide total ci_job_ms by 60,000 for measured job minutes. Leave conflicts unresolved. Run `uv run python tools/summarize_shadow.py reviews/*.json` for counts, mistakes and probe time on collected artifacts. Reconcile against all 20 PRs before reporting coverage, elapsed CI minutes, reproducibility or rates. No reviewer studies have been completed.
