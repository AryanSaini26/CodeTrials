"""Source-free counterexample records, minimization, explanation, and comparison."""

from codetrials.twin.counterexamples.comparison import compare_counterexamples
from codetrials.twin.counterexamples.explanation import explain_counterexample
from codetrials.twin.counterexamples.minimizer import minimize_counterexample
from codetrials.twin.counterexamples.schema import (
    CounterexampleComparison,
    CounterexampleRecord,
    CounterexampleStep,
    MinimalityEvidence,
)
from codetrials.twin.counterexamples.traces import from_native_counterexample

__all__ = [
    "CounterexampleComparison",
    "CounterexampleRecord",
    "CounterexampleStep",
    "MinimalityEvidence",
    "compare_counterexamples",
    "explain_counterexample",
    "from_native_counterexample",
    "minimize_counterexample",
]
