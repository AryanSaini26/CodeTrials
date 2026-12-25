from __future__ import annotations

import sys
from pathlib import Path

from codetrials.oracle import generate_mutants, run_mutation_testing


def test_generate_mutants_covers_operators() -> None:
    source = "def f(x):\n    return x == 1\n# x < 2\nflag = True\n"
    mutants = generate_mutants("m.py", source)
    operators = {mutant.operator for mutant in mutants}
    assert "equality_to_inequality" in operators
    assert "true_to_false" in operators
    # Comment lines are not mutated.
    assert all(mutant.line_number != 3 for mutant in mutants)


def test_strong_tests_kill_mutants(tmp_path: Path) -> None:
    (tmp_path / "calc.py").write_text(
        "def add(a, b):\n    return a + b\n", encoding="utf-8"
    )
    (tmp_path / "test_calc.py").write_text(
        "from calc import add\n"
        "assert add(2, 3) == 5\n"
        "assert add(0, 0) == 0\n",
        encoding="utf-8",
    )
    verify = [sys.executable, "test_calc.py"]
    report = run_mutation_testing(tmp_path, [tmp_path / "calc.py"], verify)

    assert report.baseline_passed
    assert report.total >= 1
    # The "+ -> -" mutant must be caught by the assertions.
    assert report.killed >= 1
    assert report.level in {"strong", "medium", "weak"}


def test_weak_tests_let_mutants_survive(tmp_path: Path) -> None:
    (tmp_path / "calc.py").write_text(
        "def add(a, b):\n    return a + b\n", encoding="utf-8"
    )
    # This "test" never actually checks the result.
    (tmp_path / "test_calc.py").write_text(
        "from calc import add\nadd(2, 3)\n", encoding="utf-8"
    )
    verify = [sys.executable, "test_calc.py"]
    report = run_mutation_testing(tmp_path, [tmp_path / "calc.py"], verify)

    assert report.baseline_passed
    assert report.survived >= 1
    assert report.level == "weak"
    # The source file is restored after each mutant.
    assert (tmp_path / "calc.py").read_text(encoding="utf-8") == (
        "def add(a, b):\n    return a + b\n"
    )


def test_baseline_failure_is_invalid(tmp_path: Path) -> None:
    (tmp_path / "calc.py").write_text("x = 1\n", encoding="utf-8")
    verify = [sys.executable, "-c", "import sys; sys.exit(1)"]
    report = run_mutation_testing(tmp_path, [tmp_path / "calc.py"], verify)
    assert not report.baseline_passed
    assert report.level == "invalid"


def test_collection_error_is_not_a_kill(tmp_path: Path) -> None:
    calc = tmp_path / "calc.py"
    calc.write_text("flag = True\n")
    report = run_mutation_testing(
        tmp_path, [calc], [sys.executable, "-c", "import calc; exit(0 if calc.flag else 5)"]
    )
    assert report.killed == 0 and report.inconclusive == 1 and report.level == "unknown"
