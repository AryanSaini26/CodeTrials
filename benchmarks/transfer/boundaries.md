# Can three carefully chosen inputs catch an off-by-one?

Run `python benchmarks/transfer/boundaries.py` in a checkout with Python 3.12. No API key or network is needed. [150 comparison sites](boundaries.json) · [Every missed mutation](boundary-results.json) · [Implementation](boundaries.py).

| Probes per expression | Mutations detected | Equivalent rewrites rejected |
|---|---:|---:|
| Fixed integers −1, 0 and 1 | 105/150 | 0/150 |
| Threshold and its two neighbours | 150/150 | 0/150 |

A comparison such as x < 5 and its mutant x <= 5 agree for all three fixed probes. Trying 4, 5 and 6 exposes the difference at 5. The reversed comparison 5 > x must agree at every point.

## How the sample was built

The sampler parses installed Python source without importing the sampled modules. It selects comparisons of a name with an integer literal using <, <=, > or >=. Rank each location by a fixed seeded digest and take 15 per distribution across ten projects. The manifest records package version, relative path, source digest, line, column, operator and threshold. Each site supplies one inclusivity mutation and one equivalent operand reversal. The evaluator operates on integers in isolation. It never executes the project. Use the recorded distributions on Linux and pass `--sample` to regenerate the manifest. Wheels and platform-specific paths can change the sample.

This is an intentional positive control for this mutation family. Testing the boundary distinguishes every inclusivity mutation by construction. Repeated thresholds and related source files are correlated. The 300 generated variants are neither independent defects nor whole-program repairs. No claim about actual project behaviour, general code review accuracy or agent success follows. See the [separate frozen QuixBugs audit](README.md).
