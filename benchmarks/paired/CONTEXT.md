# What a stronger excerpt changed

I froze 100 GitHub issues linked by single-issue closing references in non-merge Python changes during 2026. They come from pytest, Pylint, SymPy, xarray, Astropy and Matplotlib. Each run starts at the parent of the linked change. [These 400 rows](context-results.csv) identify the original repository, issue, query digest, pre-fix commit, and fix. The reports were collected after the changes, so edited issues and residual overlap are possible. This is a convenience sample.

| Retrieval | Changed line visible / 74 | Edit proposed / 100 | Edit on reference line | Median pack + propose |
| --- | ---: | ---: | ---: | ---: |
| ripgrep | 18 | 80 | 2 | 33.84 ms |
| BM25 | 21 | 79 | 2 | 12.90 ms |
| Stratum | 23 | 80 | 2 | 18.35 ms |
| Stratum adaptive | 24 | 80 | 1 | 54.08 ms |

All four modes used the same rule-based editor and an 8,192-byte UTF-8 packet budget. It inspects the enclosing Python AST and only edits visible lines. The editor proposes at most one change before scoring. Twenty-six issues had no verifiable removed or replaced line. No proposal exactly recreated its reference file. Equivalent solutions can differ, and upstream tests were not executed on these proposals. This experiment cannot establish model repair success. Latencies include parsing, packing and proposing only, measured locally with three worker processes.

## Reproduction

Check out [Stratum](https://github.com/AryanSaini26/CodeAtlas/tree/6a619b78a9dd6196038bddebcc3a95b6800e5226), install ripgrep and use Python 3.12. For each distinct repo and issue in the CSV, place a bare Git mirror under mirrors/REPO_NAME and a JSON file under issues/ containing repo, issue, base, sha (the fix column), and query. Query is the issue title, newline, then the body truncated to 16,384 total characters. Verify the UTF-8 SHA-256 before comparing an edited issue. No GitHub issue text or repository contents are stored in the results.

~~~sh
PYTHONPATH=../CodeAtlas/src:../CodeAtlas/tools:../CodeAtlas/benchmarks/workspace python benchmarks/paired/context_trial.py issues mirrors /tmp/observations.csv
python benchmarks/paired/compare_context.py
~~~

The comparison script also pairs recorded 0.5B and 1.5B attempts by case, seed, mode and retrieval. Excluding rule-only runs, the existing archives have 13 and 15 strict outcomes across 180 attempts each. Use --rates with four per-million-token rates to model input and output costs for each model. Missing model timings and prices stay null. These archived outcomes predate the 100-issue experiment.

## Generated price probes

[Run the differential harness](price_trial.py) with Node 24 and the [trusted daily engine](https://github.com/AryanSaini26/MyFinance/blob/57cd26fe111f0749c835e70454c3f1fdbabe9912/hosted/lib/execution.ts).

~~~sh
python benchmarks/paired/price_trial.py ../MyFinance/hosted/lib/execution.ts
~~~

The harness generates 25,000 price and basis-point cases, computes an independent Python Decimal answer, and launches four parallel Node workers in temporary directories with restricted file reads. It repeats every variant three times and checks determinism. Use only trusted local modules. Process separation is not a sandbox for unknown code.

[Results](price-results.json) show zero mismatches for the existing MyFinance module. Three seeded alternatives yielded 16 floating-point, 3,844 premature-rounding and 12,513 truncation mismatches. The counts can overlap. One example is 0.145 dollars at zero fees. The decimal answer is 15 cents and the naive float calculation yields 14. The timing includes process startup and JSON transfer. No money or external API was involved.
