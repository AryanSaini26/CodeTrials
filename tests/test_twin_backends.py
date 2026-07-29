from __future__ import annotations

import pytest

from codetrials.twin.backends.apalache import ApalacheBackend
from codetrials.twin.backends.base import BackendRequest, ProcessResult
from codetrials.twin.backends.exporters import (
    export_alloy,
    export_maude,
    export_pluscal,
    export_smt2,
    export_tla,
)
from codetrials.twin.backends.normalization import compare_backend_results
from codetrials.twin.backends.tlc import TLCBackend
from codetrials.twin.ir.schema import OperationalTwinIR
from codetrials.twin.ir.types import DomainType, TypeDeclaration
from codetrials.twin.models import VerificationStatus
from codetrials.twin.properties.templates import install_profile


def model() -> OperationalTwinIR:
    return OperationalTwinIR(
        model_id="model-" + "a" * 16,
        model_version=1,
        workflow_category="software_release",
        type_declarations=(
            TypeDeclaration(
                name="release_status",
                domain_type=DomainType.STATUS,
                enum_values=("ready", "deployed"),
            ),
        ),
    )


def request(bound: int | None = 10) -> BackendRequest:
    return BackendRequest(
        model_hash=model().digest(),
        property_hashes=("b" * 64,),
        assumptions=("finite_agents",),
        bound=bound,
    )


def test_exports_are_deterministic_and_explicitly_bounded() -> None:
    properties = install_profile("safe-software-release")
    tla = export_tla(model(), properties)
    assert "MODULE CodeTrialsTwin" in tla
    assert "requires human review" in tla
    assert export_tla(model(), properties) == tla
    assert "--algorithm CodeTrialsTwin" in export_pluscal(model())
    alloy = export_alloy(model(), properties, bound=5)
    assert "check Property_1 for 5" in alloy
    smt = export_smt2(model(), properties, bound=3)
    assert "release_status_3" in smt
    assert "(check-sat)" in smt
    assert "Experimental export" in export_maude(model())


def test_bounded_backend_timeout_failure_and_counterexample_normalization() -> None:
    backend = ApalacheBackend()
    timeout = backend.parse_result(
        request(),
        ProcessResult(exit_code=None, stdout="", stderr="", timed_out=True),
    )
    assert timeout.verification_status is VerificationStatus.INCONCLUSIVE
    assert timeout.reason_codes == ("TWIN_VERIFICATION_TIMEOUT",)
    safe = backend.parse_result(
        request(),
        ProcessResult(exit_code=0, stdout="No counterexample", stderr="", timed_out=False),
    )
    assert safe.verification_status is VerificationStatus.NO_COUNTEREXAMPLE_WITHIN_BOUND
    assert safe.completeness == "bounded"
    unsafe = backend.parse_result(
        request(),
        ProcessResult(exit_code=1, stdout="Counterexample", stderr="", timed_out=False),
    )
    assert unsafe.verification_status is VerificationStatus.COUNTEREXAMPLE_FOUND


def test_unavailable_backend_and_disagreement_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = ApalacheBackend()
    monkeypatch.setattr(backend, "detect_availability", lambda: False)
    unavailable = backend.run(request(), "model")
    assert unavailable.verification_status is VerificationStatus.UNSUPPORTED
    proved = TLCBackend().parse_result(
        request(None),
        ProcessResult(exit_code=0, stdout="No error", stderr="", timed_out=False),
    )
    comparison = compare_backend_results((proved, unavailable))
    assert comparison.review_required is True
    assert comparison.reason_codes == ("TWIN_BACKEND_DISAGREEMENT",)
