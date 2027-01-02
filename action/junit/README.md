# Compare existing JUnit results

Use this after generating two XML reports from the same suite on the original and proposed versions. This action runs only the bundled comparison code using Python 3.12 or 3.13 on the runner. It installs nothing, needs no token and sends no XML to a service. It writes counts to the job summary and to step outputs.

```yaml
# Put this step in an existing job with python3 and both files in the workspace.
- name: Did the upgrade lose a clean pass?
  id: outcomes
  if: ${{ !cancelled() }}
  uses: AryanSaini26/codetrials-junit@b86309d3b9aca83d089aa292bd3a1d3006ae5d27 # v1.0.0
  with:
    baseline: results/before.xml
    candidate: results/after.xml
    enforce: 'false'
```

[Share a trial result](https://github.com/AryanSaini26/CodeTrials/issues/new?template=junit-pilot.md) if the check changed your decision, added noise or failed to read a report. Do not upload XML, logs or private identifiers.

Use a Linux runner, trusted Python on PATH and workspace-relative paths to two different regular files. Keep the original test jobs required. Run the comparison in a separate low-permission job if the test source is untrusted. The action cannot establish which revision produced a report. Keep revision IDs and runner metadata alongside the result.

| Output | Meaning |
| --- | --- |
| `verdict` | `retained` if all previous clean passes survived and IDs stayed fixed. `review` for any loss or ID change. `invalid` for unusable reports or inputs. |
| `lost` | A clean pass that became a failure, error, skip, retry pass or removal. |
| `added`, `removed` | Changes to the set of (classname, name) identities. A removed clean pass is counted in both removed and lost. |

Advisory mode succeeds on `review`. Set `enforce: 'true'` to fail on it. Invalid input fails in either mode, including no clean baseline passes, missing or duplicate identities, inconsistent suite totals, reports over 16 MiB and unsupported outcome formats. An existing failure can remain or become an error without losing a clean pass. Always check the test runner's own result too.

[Public comparison](../../examples/dependencies/) · [Report an independent result](https://github.com/AryanSaini26/CodeTrials/issues/new?template=reproduction.md)

### Why did a partial report fail?

A suite declaring three tests but listing one failure leaves two identities unknown. Counting those as passing would hide removals. Export all testcases, keep parent totals consistent with their descendants and compare the complete files. The diagnostic identifies the affected side without printing XML, paths, test names or attribute values. This check uses counts only when present. If a producer omits both rows and totals, the reader cannot prove completeness.

### What if the process failed but the XML looks clean?

The [upstream example run](https://github.com/AryanSaini26/CodeTrials/actions/runs/53309402363) produced matching outcomes for 290 identities while the second process exited 1. To check both signals, use this version of the action with these additional inputs under `with`. Replace the step IDs with those of your two commands.

```yaml
baseline-outcome: ${{ steps.original.outcome }}
candidate-outcome: ${{ steps.proposed.outcome }}
```

Use `outcome` because `conclusion` can hide a failure after `continue-on-error`. A reported failure gives `review` even with zero lost passes. Enforcing mode then exits 1. A skipped, cancelled or unrecognized outcome gives `invalid`. An empty value leaves that side unchecked for backwards compatibility. Keep both test runs as required checks.

## Standalone distribution

[Try the browser review](https://aryansaini.dev/codetrials/upgrade-review/) with the saved Black replay or two local XML reports.

Run `sh action/junit/bundle.sh /tmp/junit-action` from a checkout to build a standalone composite action in a new directory. The [bundle.sh](bundle.sh) script copies only the comparison module, launcher, metadata, guide and license. CI exercises the artifact as a local action and publishes it for inspection. Use the pinned source reference above for installations. The [standalone release](https://github.com/AryanSaini26/codetrials-junit/releases/tag/v1.0.0) is available on [GitHub Marketplace](https://github.com/marketplace/actions/codetrials-junit-diff). Existing workflows can continue using the in-tree action.
