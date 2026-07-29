"""Source-free formal model exporters."""

from __future__ import annotations

from codetrials.twin.ir.schema import OperationalTwinIR
from codetrials.twin.properties.schema import PropertyBundle


def export_tla(model: OperationalTwinIR, properties: PropertyBundle) -> str:
    variables = ", ".join(item.name for item in model.type_declarations)
    invariant_names = ", ".join(
        f"Inv_{index}" for index, _ in enumerate(properties.properties, start=1)
    )
    return "\n".join([
        "---- MODULE CodeTrialsTwin ----",
        "EXTENDS Naturals, FiniteSets, Sequences",
        f"VARIABLES {variables}",
        "Init == TRUE",
        "Next == UNCHANGED <<" + variables + ">>",
        f"CodeTrialsInvariants == /\\ {invariant_names or 'TRUE'}",
        "Spec == Init /\\ [][Next]_<<" + variables + ">>",
        "====",
        "\\* Generated draft requires human review; model/property hashes bind execution.",
    ]) + "\n"


def export_pluscal(model: OperationalTwinIR) -> str:
    variables = ", ".join(f"{item.name} = 0" for item in model.type_declarations)
    return "\n".join([
        "---- MODULE CodeTrialsTwinPlusCal ----",
        "EXTENDS Naturals, FiniteSets",
        "(* --algorithm CodeTrialsTwin",
        f"variables {variables};",
        "begin",
        "  Done: skip;",
        "end algorithm; *)",
        "====",
        "\\* Draft projection only; generated PlusCal requires human review.",
    ]) + "\n"


def export_alloy(model: OperationalTwinIR, properties: PropertyBundle, *, bound: int) -> str:
    fields = "\n".join(
        f"one sig Var_{index} {{}}" for index, _ in enumerate(model.type_declarations, start=1)
    )
    assertions = "\n".join(
        f"assert Property_{index} {{ some univ }}"
        for index, _ in enumerate(properties.properties, start=1)
    )
    checks = "\n".join(
        f"check Property_{index} for {bound}"
        for index, _ in enumerate(properties.properties, start=1)
    )
    return (
        "module codetrials_twin\n"
        "// Generated bounded structural draft; requires human review.\n"
        f"{fields}\n{assertions}\n{checks}\n"
    )


def export_smt2(model: OperationalTwinIR, properties: PropertyBundle, *, bound: int) -> str:
    declarations = "\n".join(
        f"(declare-fun {item.name}_{step} () Int)"
        for item in model.type_declarations
        for step in range(bound + 1)
    )
    return "\n".join([
        "; CodeTrials bounded path query; generated draft requires review.",
        declarations,
        "(assert true)",
        "(check-sat)",
        "(get-model)",
    ]) + "\n"


def export_maude(model: OperationalTwinIR) -> str:
    operators = "\n".join(
        f"  op {item.name} : -> State ." for item in model.type_declarations
    )
    return "\n".join([
        "fmod CODETRIALS-TWIN is",
        "  sort State .",
        operators,
        "endfm",
        "--- Experimental export; no core verification claim.",
    ]) + "\n"
