# Replay a code review rule

A reviewer notices that the count of accepted values must match the sum of histogram buckets.
Can a timer satisfy the same rule as a summary when the underlying registry counts negative
values? Try the [interactive comparison](https://aryansaini.dev/codetrials/rules/), switch
to the filtered registry, then compare the revised target.

## Reproduce the gap

Run from the repository root in a trusted checkout with Python 3.12 or 3.13 and uv.

```sh
uv sync --frozen --all-groups
d=examples/rules
work="$(mktemp -d)"
uv run --frozen codetrials review-rule "$d/timer.json" \
  --source "$d/summary.py" --target "$d/first.py" \
  --save "$work/first.json" --pytest "$work/test_review_rule.py"
```

This deliberately exits 1. Two of the five examples disagree. The mixed input
`[-5, 0, 500, -1]` produces a total of four and only two bucket entries.
The default registry drops negative values itself and hides the discrepancy.
The browser opens `first.json` without sending it to a server. For offline use, open the
[standalone page](../../frontend/public/rules/index.html) from the repository.

```sh
uv run --frozen codetrials review-rule "$d/timer.json" \
  --source "$d/summary.py" --target "$d/rule_target.py" --save "$work/revised.json"
cp "$d/rule_target.py" "$work/rule_target.py"
uv run --frozen python -m pytest -q "$work/test_review_rule.py"
```

The corrected timer filters once before updating either count. The generated pytest
calls `rule_target.observe(inputs)` live. Only the reviewed inputs and expected fields
are embedded. To reproduce the failure with the exported test, substitute `first.py`
as the content of the temporary `rule_target.py`.

## Find a sibling and reduce a failure

```sh
uv run --frozen codetrials rule-siblings "$d/summary.py" observe "$d/first.py" "$d/rule_target.py"
uv run --frozen codetrials review-rule "$d/timer.json" --shrink mixed values \
  --source "$d/summary.py" --target "$d/first.py" --save "$work/draft.json"
```

Sibling discovery parses explicit Python files without importing them. It ranks the
12 closest operations by the intersection over union of names, argument names and
called function names. Review the shared features to select a target. This heuristic
does not infer a behavioral guarantee. Inspect up to 64 files, each up to 256 KiB.

Minimization requires an approved probe with an integer list of length 2 to 6. It
reproduces the disagreement, then tries distinct, ordered, nonempty subsequences by
increasing length. Explicitly waived inputs are excluded. Each comparison gets a
fresh process for each side. The first shorter input that differs on the same set of
fields becomes an **unapproved draft**. In the example, one value, `[-5]`, suffices.
The search aborts after 60 seconds, on incomplete measurements, or if it cannot find
a smaller input. A matching field set alone cannot prove the same root cause.

Inspect the proposed input, source-derived expectations and exception policy. After
human review, replace `reviewer-alias` below with a short local identifier.

```sh
uv run --frozen codetrials review-rule "$work/draft.json" \
  --approve reviewer-alias --save "$work/approved.json"
uv run --frozen codetrials review-rule "$work/approved.json" --lock "$work/approved.json" \
  --source "$d/summary.py" --target "$d/first.py" --save "$work/measured.json"
```

The last command intentionally exits 1. Approval clears old observations and test flags.
Keep the original approved plan in a trusted revision. Compare a later capture against
it using `review-rule measured.json --lock approved.json`. This checks the entire
declared rule, including expectations, inputs, exceptions and reviewer alias. It does
not authenticate an identity, file or program. For longitudinal comparisons, retain
the exact source, target, adapter and environment revisions alongside the report.

## Use your own observations

Copy [timer.json](timer.json), keeping the indicated keys. Use aliases and small,
redacted values. A report is limited to 64 KiB and 1 to 32 unique probes. Operations
and identifiers use 1 to 64 ASCII characters, starting with a letter or digit and
continuing with letters, digits, periods, underscores or hyphens. Descriptions use
printable ASCII up to 240 characters. Inputs and outputs have 1 to 12 named fields
containing booleans, short text, safe integers or lists of at most 32 safe integers.
Encode exact 64-bit timestamps as decimal strings.

The source and target implement the same `observe(inputs)` interface, returning a
plain dictionary or `None` for missing evidence. Compare only fields in `expected`.
If using adapters, provide **both** scripts explicitly. Their observations fully
replace any imported source or target results. Optionally set `--source-python`,
`--target-python` and a per-call `--timeout` of up to 120 seconds (default 10).
The worker uses a temporary directory and a separate process for each side.
**Only run trusted local programs.** A process boundary does not provide a sandbox.
Regular captures process probes in order, so reset any mutable adapter state between
inputs. Approval and JSON inspection never execute a submitted file.

Populate `observed.tested` from your own test inventory, mapping each input ID
to true or false. Omit unknown entries. Type mismatches matter, including false
versus 0. A reviewer can give an input an explicit exception with a reason.

| Result | Interpretation |
| --- | --- |
| Behavior gap | A source-confirmed value differs on the target. |
| Test gap | The values agree and the inventory reports missing coverage. |
| Matches | Both observations agree and coverage was declared. |
| Exception | An explicit exemption excludes that input from capture and test generation. |
| Unverified | A draft, source discrepancy, missing output or unknown coverage prevents confirmation. |

Ordinary comparisons exit 0 if all applicable inputs match, 1 for known gaps, and 2 for
incomplete or invalid evidence, including an entirely exempt set. An incomplete input
takes precedence over a known gap. Test exports include only transferable inputs.
Approval and minimization commands exit 0 for a successfully created artifact. Outputs
must use new paths. No network access or third-party code is needed for JSON-only review.

## Check a conversation across reconnects

```sh
uv run --frozen codetrials review-rule "$d/reconnect.json" \
  --source "$d/connected.py" --target "$d/resume.py"
uv run --frozen codetrials review-rule "$d/reconnect.json" \
  --source "$d/connected.py" --target "$d/resumed.py"
```

The [chat example](https://aryansaini.dev/codetrials/rules/#chat) is a synthetic state
machine with three client profiles, two reconnect timings and two message identity
conditions. An independent fake job, the rendered answer, stored result and next
request are checked after repeated delivery. The deliberately stale writer produces
four gaps across 12 schedules. The corrected model passes all 12. This fixture calls
no provider and makes no claim about current SDK versions.

## Evidence behind the examples

- [Spectator summary review](https://github.com/Netflix/spectator/pull/1303#discussion_r4327184272)
  and [timer review](https://github.com/Netflix/spectator/pull/1307#discussion_r4483409178)
  inspired the independent Python models.
- [DuckDB](https://github.com/duckdb/duckdb-go/pull/276#issuecomment-7928518263),
  [Datadog](https://github.com/DataDog/dd-trace-go/pull/6240#discussion_r5035018169)
  and [Reddit](https://github.com/reddit/achilles-sdk/pull/155#discussion_r5035102682)
  illustrate an incomplete fix, a missing test and an intentional difference.
- A historical [Cloudflare report](https://github.com/cloudflare/agents/issues/2464#issuecomment-7114851826)
  motivated the offline chat model.

All browser examples are illustrative simulations. The reviewer alias `demo` and test
coverage are fixture values. No upstream maintainer has approved the simulations.
