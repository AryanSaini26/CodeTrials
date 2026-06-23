"""Oracle-strength analysis: mutation testing and differential probes."""

from codetrials.oracle.mutation import (
    Mutant,
    OracleReport,
    generate_mutants,
    run_mutation_testing,
)

__all__ = [
    "Mutant",
    "OracleReport",
    "generate_mutants",
    "run_mutation_testing",
]
