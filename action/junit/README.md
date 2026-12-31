# Compare existing JUnit results

Use this after generating two XML reports from the same suite on the original and proposed versions. This action runs only the bundled comparison code using Python 3.12 or 3.13 on the runner. It installs nothing, needs no token and sends no XML to a service. It writes counts to the job summary and to step outputs.

```yaml
# Put this step in an existing job with python3 and both files in the workspace.
- name: Did the upgrade lose a clean pass?
  id: outcomes
  if: ${{ !cancelled() }}
  uses: AryanSaini26/CodeTrials/action/junit@862a92fa81e130b1fc0f84b90be977ca48e2f91f
  with:
    baseline: results/before.xml
    candidate: results/after.xml
    enforce: 'false'
```

Use a Linux runner, trusted Python on PATH and workspace-relative paths to two different regular files. Keep the original test jobs required. Run the comparison in a separate low-permission job if the test source is untrusted. The action cannot establish which revision produced a report. Keep revision IDs and runner metadata alongside the result.

| Output | Meaning |
| --- | --- |
| `verdict` | `retained` if all previous clean passes survived and IDs stayed fixed. `review` for any loss or ID change. `invalid` for unusable reports or inputs. |
| `lost` | A clean pass that became a failure, error, skip, retry pass or removal. |
| `added`, `removed` | Changes to the set of (classname, name) identities. A removed clean pass is counted in both removed and lost. |

Advisory mode succeeds on `review`. Set `enforce: 'true'` to fail on it. Invalid input fails in either mode, including no clean baseline passes, missing or duplicate identities, inconsistent suite totals, reports over 16 MiB and unsupported outcome formats. An existing failure can remain or become an error without losing a clean pass. Always check the test runner's own result too.

[Public comparison](../../examples/dependencies/) · [Report an independent result](https://github.com/AryanSaini26/CodeTrials/issues/new?template=reproduction.md)
