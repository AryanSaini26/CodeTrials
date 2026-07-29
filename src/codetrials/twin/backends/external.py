"""Common executable backend normalization."""

from __future__ import annotations

import shutil
from pathlib import Path

from codetrials.twin.backends.base import (
    BackendRequest,
    BackendResult,
    FormalBackend,
    ProcessResult,
    run_isolated,
)
from codetrials.twin.models import VerificationStatus


class ExecutableBackend(FormalBackend):
    name = "external"
    executable = ""
    bounded = True

    def detect_availability(self) -> bool:
        return shutil.which(self.executable) is not None

    def validate_model(self, model_text: str) -> tuple[str, ...]:
        return () if model_text.strip() else ("empty_model",)

    def compile(self, request: BackendRequest, model_text: str) -> str:
        del request
        errors = self.validate_model(model_text)
        if errors:
            raise ValueError("; ".join(errors))
        return model_text

    def command(self, request: BackendRequest) -> tuple[str, ...]:
        del request
        return (self.executable,)

    def run(self, request: BackendRequest, compiled_text: str) -> BackendResult:
        if not self.detect_availability():
            return BackendResult(
                backend=self.name,
                available=False,
                verification_status=VerificationStatus.UNSUPPORTED,
                completeness="none",
                assumptions=request.assumptions,
                bound=request.bound,
                limitations=self.report_limitations(),
                reason_codes=("TWIN_BACKEND_UNAVAILABLE",),
            )
        process = run_isolated(
            self.command(request),
            input_text=compiled_text,
            timeout_seconds=request.timeout_seconds,
            memory_limit_mb=request.memory_limit_mb,
            cwd=Path.cwd(),
        )
        return self.parse_result(request, process)

    def parse_result(self, request: BackendRequest, process: ProcessResult) -> BackendResult:
        if process.timed_out:
            return BackendResult(
                backend=self.name,
                available=True,
                verification_status=VerificationStatus.INCONCLUSIVE,
                completeness="none",
                assumptions=request.assumptions,
                bound=request.bound,
                runtime_bucket="timeout",
                limitations=self.report_limitations(),
                reason_codes=("TWIN_VERIFICATION_TIMEOUT",),
            )
        combined = f"{process.stdout}\n{process.stderr}".lower()
        safe_markers = ("no error", "no counterexample", "unsat", "success")
        if process.exit_code == 0 and any(marker in combined for marker in safe_markers):
            status = (
                VerificationStatus.NO_COUNTEREXAMPLE_WITHIN_BOUND
                if self.bounded
                else VerificationStatus.INVARIANT_PROVED
            )
            completeness = "bounded" if self.bounded else "proved"
            counterexample = ()
        elif "counterexample" in combined or "unsat invariant" in combined:
            status = VerificationStatus.COUNTEREXAMPLE_FOUND
            completeness = "bounded" if self.bounded else "none"
            counterexample = ("backend_counterexample",)
        else:
            status = VerificationStatus.BACKEND_FAILED
            completeness = "none"
            counterexample = ()
        return BackendResult(
            backend=self.name,
            available=True,
            verification_status=status,
            completeness=completeness,
            assumptions=request.assumptions,
            bound=request.bound,
            counterexample_categories=counterexample,
            runtime_bucket="completed",
            limitations=self.report_limitations(),
            reason_codes=(
                ("TWIN_BACKEND_FAILED",)
                if status is VerificationStatus.BACKEND_FAILED
                else ()
            ),
        )

    def report_limitations(self) -> tuple[str, ...]:
        return (
            "external_backend_semantics_apply",
            "result_bound_to_compiled_reviewed_model",
        )
