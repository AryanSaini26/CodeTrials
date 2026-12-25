# How many example-passing repairs survive extra tests?

On all 164 Python tasks from [HumanEvalPack](https://github.com/bigcode-project/octopack/tree/e17a8f6470264286bc6a52eb8263582083bf3bf6), I expanded the search only when the first pass found no candidate. **Standard test passes rose from 68 to 82.** Both runs used the same Qwen model to rank syntax edits. Of the 14 additional passes, 12 passed every extra input, one failed and one lacked complete reference coverage.

## What changed?

| Search and ranking | Shortlists | Standard passes / 164 | All added inputs passed | Failed extra inputs | Inconclusive |
|---|---:|---:|---:|---:|---:|
| Original search, first example-passing candidate | 82 | 65 | 49 | 6 | 10 |
| Original search, model rank | 82 | 68 | 55 | 2 | 11 |
| Expanded search, first example-passing candidate | 96 | 79 | 61 | 7 | 11 |
| Expanded search, model rank | 96 | 82 | 67 | 3 | 12 |

The last three columns partition standard passes. An inconclusive patch agreed on every comparable input, but the references disagreed or could not complete at least one input. A definite failure takes precedence.

**The bigger gain came from search.** The first pass tried up to 200 single-site syntax edits. When no proposal passed the public examples, a [second pass](expand_external.py) tried up to 200 more, including swapping operands, removing a statement or substituting an operator or built-in. This affected 61 tasks and left all earlier choices intact. The number of edits tested rose from 11,867 to 14,671. The expansion was designed after seeing the first results. This is an iterative experiment on public tasks.

**Model contribution.** [Qwen2.5-Coder-0.5B-Instruct](rank_external.py) ranks at most six candidates by average token log likelihood of the changed line given its prefix. The model does not generate the edits. Against the first qualifying candidate, ranking gained four passes and lost one. On the 34 tasks with no identical assertion syntax shared between example and scoring suites, the expanded strategies tied at 14. Equivalent assertions can differ syntactically. The dataset is public and training overlap is unknown.

**Unsolved cases.** Even with expansion, 47 tasks had no qualifying candidate, 14 already passed their examples, six had no examples and one example failed to parse. Another 14 proposed patches failed the standard tests. All remain in the denominator.

## Verification

1. [Split](external.py) the pinned corpus into public examples plus buggy programs and a separate scoring file. The proposal container only receives examples and programs. Rank before scoring and log the frozen file digest. Execute candidate code offline in disposable, resource-limited Docker containers. This is intended for pinned fixtures.
2. Require each broken program to fail and the reference to pass the supplied scoring tests. All 164 controls behaved as expected. Verify candidate hashes and rerun examples. At most one candidate per method can count for each task.
3. Rebuild both selected patches from their hashes. [Replay](stress_external.py) the additional inputs from [HumanEval+ v0.1.10](https://github.com/evalplus/humanevalplus_release/releases/tag/v0.1.10). Compare with both the HumanEvalPack and HumanEval+ reference implementations on separate copies of each input. Require matching types, element-wise sequence equality and tolerance for floats. Each call gets two CPU seconds and a hard eight-second wall limit. Report candidate errors and reference timeouts separately. The audit uses its own comparator and excludes reference disagreements. It is separate from the official EvalPlus score.

For the 82 expanded, model-ranked passes, **60,913 inputs** had usable references. Another 484 were unresolved, including 29 reference timeouts. Tasks Python/40, Python/101 and Python/127 returned wrong answers. Those three caused 49, 355 and 319 wrong outputs respectively, or **723 mismatches**. None of the selected patches timed out.

**Why change the budget?** The [first audit](https://github.com/AryanSaini26/CodeTrials/actions/runs/50709569616) allowed 250 ms of wall time per call. It reported 65 complete model-ranked passes, four failures and 13 inconclusive results. [Repeating it](https://github.com/AryanSaini26/CodeTrials/actions/runs/50710413779) moved one more task into the inconclusive group. On Python/154 a patch hit execution errors at 250 ms yet matched both references with the larger budget. Both searches were rechecked on unchanged patch hashes and the same inputs. The table uses the longer budget throughout. A change in evaluation time limits is not a repair improvement.

### A patch worth inspecting

On Python/40 the first and model-ranked choices both passed the standard tests. The first matched both references on all 979 additional inputs. The model's choice disagreed on 49, starting at zero-based input 13. This information was never fed back into the ranking. See the two patch hashes under Python/40 in the [expanded audit](expanded-audit.json).

## Reproduce

Run `python benchmarks/transfer/check_external.py` at the repository root. It validates the stored task IDs, score rankings, denominators, unchanged choices and audit classifications offline. To rerun the full experiments, dispatch [Benchmark replay → external](../../.github/workflows/benchmark-replay.yml) with expansion off and on, then run [Benchmark replay → stress](../../.github/workflows/benchmark-replay.yml). The audit reconstructs the published selections, independently of any later reranking.

| Evidence | Original | Expanded |
|---|---|---|
| Search | [Run](https://github.com/AryanSaini26/CodeTrials/actions/runs/50707107155) · [164 outcomes](external-results.json) | [Run](https://github.com/AryanSaini26/CodeTrials/actions/runs/50708627302) · [164 outcomes](expanded-results.json) |
| Differential checks | [Run](https://github.com/AryanSaini26/CodeTrials/actions/runs/50712159464) · [Comparisons](external-audit.json) | [Run](https://github.com/AryanSaini26/CodeTrials/actions/runs/50712159464) · [Comparisons](expanded-audit.json) |
