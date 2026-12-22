# Which Java repairs deserve the first 145 reviews?

I compared two ways to spend the same review budget. I kept the 571 distinct, unambiguous Java patches and the [original rules](TRIAGE.md). For each of five projects, I trained a small logistic ranker on the other four projects. I gave the ranker exactly as many slots as the rules flagged in the held-out project.

| Held out | Patches | Overfit labels | Slots | Rules caught | Ranker caught |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chart | 87 | 53 | 19 | 14 | 18 |
| Closure | 45 | 27 | 8 | 3 | 5 |
| Lang | 150 | 92 | 34 | 22 | 29 |
| Math | 265 | 179 | 78 | 64 | 67 |
| Time | 24 | 18 | 6 | 5 | 5 |
| **Total** | **571** | **369** | **145** | **108** | **124** |

False alerts fell from 37 to 21 at this budget. Precision rose from 74.5% to 85.5%. Recall rose from 29.3% to 33.6%, leaving **245 overfitting patches outside the shortlist**. I kept prioritization optional. A deferred patch still needs review.

The features summarize changed lines, including branches, identifiers and literals. A digest of the original patch breaks ties. Even adversarial tie ordering gives the same counts at these cutoffs. These labels were previously studied, and multiple patches share a bug. This is retrospective cross-validation. The score is a ranking margin with no probability interpretation.

## How much work would an advisory check add?

I read merge commits from [Datadog's Java client](https://github.com/DataDog/java-dogstatsd-client/commit/d56540ff678473ef990c5ad4a73f88ad07253a14) in reverse first-parent order, starting with my own #359. No code from the repository ran. The script calls the existing path checker and the original lexical Java triage, then independently compares whole Git trees.

| Historical sample | Changed paths | Test or workflow paths | Java changes | Inspect | Unknown | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [20 consecutive merges](merges.json) | 74 | 24 | 5 | 0 | 0 | 14.7 ms |
| [20 consecutive production Java merges](java_merges.json) | 165 | 73 | 20 | 8 | 1 | 28.0 ms |

The samples overlap. Only five of the first twenty touched production Java. For the second sample I kept going until twenty merges touched src/main/java. The other paths still count for scope checks. Neither sample had a disagreement with the independent path check. A test-path match is normal on many PRs. The Java alerts have no independent bug labels.

Timings cover local diff retrieval and advisory scoring, using the median of three runs per PR followed by nearest-rank p95. Checkout, interpreter startup, tree cross-check and CI queue time are excluded. No reviewer outcomes were recorded. See the [prospective protocol](../../ADVISORY.md).

## Run locally

Use the [pinned DRR checkout and attribution](TRIAGE.md). The optional CLI trains on all five projects for ranking new local candidates. The evaluation above always separates training and test projects.

~~~sh
uv run python benchmarks/review/heldout_priority.py /tmp/drr
uv run python benchmarks/review/check_priority.py
uv run python benchmarks/review/prioritize.py /tmp/drr --limit 1 first.patch second.patch
git clone --bare https://github.com/DataDog/java-dogstatsd-client.git /tmp/history
uv run python tools/replay_merges.py /tmp/history
uv run python tools/replay_merges.py /tmp/history --java-only
~~~
