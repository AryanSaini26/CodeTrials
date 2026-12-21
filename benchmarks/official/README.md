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

Incomplete sets fail closed. Never combine submissions. Missing reports or infrastructure errors stop scoring. Application failures count in the denominator. The 500-ID archive audit separately re-parses existing test logs of one public submission. It does not start 500 new containers. It retains absent, unparsed and unavailable cases, and never counts them as passing.
