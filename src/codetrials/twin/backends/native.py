"""Native backend identity adapter."""

from __future__ import annotations

from codetrials.twin.backends.base import (
    BackendRequest,
    BackendResult,
    FormalBackend,
    ProcessResult,
)
from codetrials.twin.models import VerificationStatus


class NativeBackend(FormalBackend):
    name = "native"

    def detect_availability(self) -> bool:
        return True

    def validate_model(self, model_text: str) -> tuple[str, ...]:
        return () if model_text.strip() else ("empty_model",)

    def compile(self, request: BackendRequest, model_text: str) -> str:
        del request
        if not model_text.strip():
            raise ValueError("native model cannot be empty")
        return model_text

    def run(self, request: BackendRequest, compiled_text: str) -> BackendResult:
        del compiled_text
        return BackendResult(
            backend=self.name,
            available=True,
            verification_status=VerificationStatus.INCONCLUSIVE,
            completeness="none",
            assumptions=request.assumptions,
            bound=request.bound,
            limitations=("use_explicit_state_engine_for_native_verification",),
        )

    def parse_result(self, request: BackendRequest, process: ProcessResult) -> BackendResult:
        del process
        return self.run(request, "")

    def report_limitations(self) -> tuple[str, ...]:
        return ("native_adapter_delegates_to_explicit_state_engine",)
