# Compare two fixes

[Open the comparison](https://aryansaini.dev/codetrials/compare/) and select **Paste outcomes**. Enter a shared input and the two JSON objects you observed. The browser finds the first different field, including a missing field, a different type or a different element inside a list. It can save the input for the CLI and generate a local pytest test once you select the expected behavior.

To work entirely offline, open [the standalone HTML file](../../frontend/public/compare/index.html) from a checkout. It includes the examples, font, license and comparison logic. No upload, GitHub token, tracking pixel, browser storage or third-party script is required. Navigate to a GitHub link only when you want to inspect the source.

## Two fixes for the same failure

Both [#4692 by xOrb1t](https://github.com/huggingface/sentence-transformers/pull/4692/files) and [#4716 by AryanSaini26](https://github.com/huggingface/sentence-transformers/pull/4716/files) let the retrieval evaluator score NDCG alone. The first checks precise scores and CSV headings. The second checks every metric group against a complete run.

```sh
d=examples/compare
uv run --frozen codetrials compare-fixes "$d/retrieval.json"
```

| Request | #4692 | #4716 |
| --- | --- | --- |
| Only MRR at 3 and 1 | Reject during evaluation | Select cosine_mrr@3 |
| Only NDCG at 1 and 2 | Select cosine_ndcg@2 | Select cosine_ndcg@2 |
| All groups disabled | Reject during evaluation | Reject during construction |

These are predictions from a source review. No upstream code ran to produce this table. The [record](retrieval.json) pins both proposal revisions. The initial evaluator file starts at 6873c4852 on each branch. [#4778](https://github.com/huggingface/sentence-transformers/pull/4778/files) modifies the same method for performance and stays in the related work section. A shared file or issue cannot establish a behavioral conflict.

The first difference on the MRR input is `/status`. Neither proposal supplies an authoritative answer to the design question. The comparison leaves that decision open.

## Replay only the guidance available at the time

```sh
d=examples/compare
uv run --frozen codetrials compare-fixes "$d/exceptions.json"
uv run --frozen codetrials compare-fixes "$d/exceptions.json" --as-of 2026-12-26T05:25:21Z
```

[An earlier pytest review](https://github.com/pytest-dev/pytest/pull/15705#issuecomment-7962300430) rejected exposing exception information on a failed message match. Two proposals agree with each other but both contradict that guidance. A [later review](https://github.com/pytest-dev/pytest/pull/15760#issuecomment-8085495362) identifies a separate problem with a mismatched exception type. At submission, the type case has no applicable guidance in this record. Only the later cutoff includes that decision.

These entries are human transcriptions of the reviewer's stated behavior. “Accepted” means the curator selected that specific expectation, independent of whether a PR was approved. CodeTrials does not infer approval, identity or authorship from a URL. The time filter applies to the supplied decision history. It cannot reconstruct older code, remove hindsight from free text or retrieve new comments from GitHub.

## Run trusted code side by side

Run the included synthetic checkout on Python 3.12 or 3.13. One adapter accidentally collapses purchases of equal value. The second counts every line.

```sh
d=examples/compare
uv run --frozen codetrials compare-fixes "$d/cart.json" \
  --left "$d/unique.py" --right "$d/all_items.py" --reduce 16 \
  --json > comparison.json
```

Open `comparison.json` with **Open report**. The recorded [example run](cart-report.json) removes currency and metadata while preserving both results, 150 and 300 cents. Each worker repeats its ordered observations in an independent process. The report includes hashes of the adapters and installed package inventories. These are local measurements. A package hash does not verify a claimed source revision.

For a new project, copy [cart.json](cart.json), choose a stable project scope and a version for the behavior under review, identify both contributors and pin each revision. Assign a unique ID to every case and include a distinct JSON input. Use `--left-python` and `--right-python` to run the same adapter against two trusted local installations. An adapter defines `observe(input)` and returns a JSON object. It can return `None` when removing a field puts a reduction probe outside the valid input domain. Represent an expected rejection explicitly, for example `{"status":"rejected","stage":"validation"}`. A crash, timeout, invalid response, inconsistent repeat or unsupported original input makes the run inconclusive.

Without adapter arguments, supply both outcomes in each case as in [retrieval.json](retrieval.json). Set `basis` to `recorded` for observations, `source` for a source review or `example` for an illustration. The CLI never loads a program path from a report or archive.

## Recover a missing regression case

```sh
d=examples/compare
uv run --frozen codetrials compare-fixes "$d/cart.json" \
  --left "$d/unique.py" --right "$d/all_items.py" \
  --history "$d/history.json" --replay-history
```

The later test suite lacks a pair of 75-cent charges. The [earlier decision](history.json) adds that exact input as `prior-1`. Only the second implementation reaches the expected 150 cents. Move the cutoff before 21 December 2026 and the extra input disappears.

- Keep the original source, reviewer, UTC timestamp, version, input, expected result and rationale. Keep drafts as `proposed`.
- To approve an expectation, review its source and update the archive manually. Use the actual approval time. To retire it, set `retired` to the UTC cutoff at which it ceased to apply. Narrow a decision by retiring it and recording a replacement.
- Only exact scope, version and input matches count. Conflicting approved outcomes produce `conflict`. Matching results can still produce `neither` when both candidates contradict a prior decision.
- Use `--history` alone to annotate existing observations. Adding `--replay-history` requires trusted adapters and replays missing, active, accepted inputs once each. It skips retired, future and unreviewed examples.

## Keep an explicit choice

```sh
d=examples/compare
uv run --frozen codetrials compare-fixes "$d/cart.json" \
  --left "$d/unique.py" --right "$d/all_items.py" --reduce 16 \
  --test test_checkout.py --case reduced --choose right
CT_ADAPTER="$PWD/$d/all_items.py" uv run --frozen pytest -q test_checkout.py
```

Run it with `unique.py` to observe the failure. The file uses a fixed test body and embeds the chosen input and outcome as data. It will not overwrite an existing file. Browser downloads work the same way. A saved review JSON is a draft you can import using `--history` and a cutoff on or after the draft date. Review the draft, update the attribution and pin the relevant version before sharing.

## Limits

Use trusted local code and synthetic inputs. Independent Python workers still have access to the operating system. The JSON report, downloaded tests and review drafts contain input and result data. Avoid secrets. Keep these files private until reviewed.

The first difference uses a JSON Pointer, prioritizing `status`, then lexical keys and list order. The suggested witness prioritizes a top-level status difference and then the fewest bytes in canonical JSON, breaking ties by case ID. Optional reduction greedily deletes individual keys and list items while retaining **both** entire results. Its probe budget bounds the search. A smaller untested input may exist. Agreement on a finite set of cases does not prove equivalence.

Files and reports are limited to 256 KiB. The viewer accepts integer-valued JSON number tokens within JavaScript's safe range and up to 32 container levels. Use the CLI for exact distinctions between integer and floating-point representations. Labels and credits in imported JSON are supplied by its author. CodeTrials does not post comments, download patches, rank contributors or block merges.
