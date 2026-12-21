# Official Verified evaluation

Run **Official SWE-bench Verified replay** on a fork to repeat the ten paired issues. The [first successful run](https://github.com/AryanSaini26/CodeTrials/actions/runs/50839520354) used the pinned [upstream harness](https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e) and [Verified split](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified/tree/78f471bf655a3137b2e8a75af1501690ec009ec3). Each job pulls the dataset-specified image, requires a passing reference, verifies the frozen patch hashes and invokes the upstream evaluator in an empty working directory per attempt. Only the Docker resource, capability and network options are restricted. Test scripts, patch application, parsers and resolution rules come from upstream. The image tags are mutable, so each report records the local image ID.

Across the fifty candidates the harness recorded 43 successful and seven failed FAIL_TO_PASS checks. No PASS_TO_PASS failure occurred. These are repeated checks across the same issues, not independent test cases. Three previous application conflicts became scorable. Agreement on this sample measures evaluator fidelity, not general repair accuracy. CodeTrials did not generate these submissions.

## Run a complete 500-issue submission

Use disposable Linux machines with Docker, no credentials and enough disk for the applicable images. Never execute arbitrary patches on a personal or shared machine. Install with Python 3.12 from the repository root.

```sh
python -m pip install git+https://github.com/SWE-bench/SWE-bench.git@02e7a74ffd0b707aab73d203fe87bdc7c76afc8e
python benchmarks/official/evaluate.py --predictions predictions.jsonl --shards 500 --shard 0
```

Use each shard number 0 through 499 on a fresh runner with the same input file. Smaller shard counts group multiple images on a machine. The input is one JSON object per issue with instance_id and model_patch, one nonempty patch per ID. Each shard runs both reference and candidate and emits an official-*.json file per issue. Collect the 500 files in one clean directory and run the following from there.

```sh
python /path/to/CodeTrials/benchmarks/official/evaluate.py --full-report
```

Each shard checks the entire JSONL file before starting Docker. A SHA-256 digest binds the sorted issue IDs and patch hashes together. Aggregation recomputes this digest and rejects mixed submissions, unknown outcomes, missing issues, mismatched images and failed references. It removes an earlier output before recomputing so a failed attempt cannot leave an old score in place.

The standard limit is 1,200 seconds per evaluation. Candidate application failures and timeouts stay in the denominator as separate outcomes. A timeout requires both the upstream run log and its test-output marker. Other missing reports and infrastructure errors stop scoring. Run `python benchmarks/official/test_report.py` for offline tests with simulated reports.

## Comparing archived and fresh results

The five diagnostic reruns use an equal 300-second test budget for reference and submitted patches. They are separate from the 50-patch comparison and full submissions. A timed-out submission is inconclusive about correctness. Its reference must still pass.

 The 500-ID archive audit separately re-parses existing test logs of one public submission. It does not start 500 new containers. It retains absent, unparsed and unavailable cases, and never counts them as passing.
