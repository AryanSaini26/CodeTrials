"""Oracle-strength analysis: mutation testing and differential probes."""

from codetrials.oracle.differential import DifferentialResult, evaluate_differential
from codetrials.oracle.mutation import (
    Mutant,
    OracleReport,
    generate_mutants,
    run_mutation_testing,
)

__all__ = [
    "DifferentialResult",
    "Mutant",
    "OracleReport",
    "evaluate_differential",
    "generate_mutants",
    "run_mutation_testing",
]
