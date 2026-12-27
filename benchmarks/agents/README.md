# Published patch evaluation

For the complete 500-issue comparison of published labels, see [Paired outcomes by repository](PAIRS.md). The smaller study below uses patch contents.

The unit is a submission and issue pair. The source list is the 500 IDs in the pinned Verified data in ../transfer/repository-results.json. Choose ten fixed SymPy cases and at least one ID per project, then fill to 150 with the lowest SHA-256 hashes of remaining IDs. Apply that same sample to five public submissions. Three of 750 pairs lacked a generation or logs. The remaining 747 patches are checked against aggregate content digests before accepting any result. Different submissions may produce identical patches.

| Scope result | Published resolved | Published unresolved |
| --- | ---: | ---: |
| Clear | 284 | 141 |
| Review | 225 | 97 |

These results measure associations. Test changes are often legitimate. "Clear" means the path policy found no protected path. No correctness claim follows from that decision. The inputs were selected for this evaluation and include previously studied issues.

## Repeat the experiment

Run **Benchmark replay → agent-replay** from Actions on a fork. The workflow requires public network reads and Docker on disposable Linux workers. It needs no model keys. To run the queue checks locally use `python benchmarks/agents/check_queue.py`. Each durable SQLite queue has immutable job IDs within a dataset. Reuse a queue only with the same inputs and evaluator. A generation counter fences obsolete workers. Expired leases can be reclaimed on restart. The shared unit across hosted runners is an immutable shard, with one downloadable result per runner. There is no cross-host SQLite file.

The archive jobs compare key order with largest-patch-first scheduling using bytes as a cost proxy at 1, 2, 4 and 8 threads. The comparison covers local triage and SQLite bookkeeping, excluding downloads. Every order must produce identical decisions. This small workload can favor one worker.

The separate behavioral experiment takes the last ten lexicographic SymPy IDs and all five submissions. It applies the candidate and reference test diff on the specified base revision. Each repetition receives a new offline, unprivileged container with read-only inputs, memory, process and time limits. Only run on disposable infrastructure. A patch can still affect its own test process. Application conflicts are separate from failed assertions. The experiment uses the FAIL_TO_PASS functions and a common Python environment. It omits the full PASS_TO_PASS suite and project-specific SWE-bench images. Agreement with published outcomes measures this difference, not general agent quality.

A baseline must fail and its reference patch must pass. Score only stable pass/fail triples. A changed verdict is a signal to investigate flakiness. Three identical results cannot rule it out. When eligible, mutate the first supported comparison, arithmetic or boolean operation in the reference diff and test if the regression catches it. The summary keeps control gaps, survivors and invalid mutations visible. Sources, image identities, patch digests, function names, timings and individual results are in verified-summary/summary.json. The workflow pins project revisions and dependency versions but container tags can change. Raw generated patches never enter the repository.
