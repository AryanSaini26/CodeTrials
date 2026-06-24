"""Optional cloud upload of redacted reports (never source, diffs, or secrets)."""

from codetrials.cloud.auth import CloudConfig, load_config, save_config
from codetrials.cloud.client import CloudClient, CloudError, UploadResult
from codetrials.cloud.redaction import (
    CloudRedactionError,
    assert_upload_safe,
    redact_text,
)
from codetrials.cloud.upload import UploadPayload, build_upload_payload

__all__ = [
    "CloudClient",
    "CloudConfig",
    "CloudError",
    "CloudRedactionError",
    "UploadPayload",
    "UploadResult",
    "assert_upload_safe",
    "build_upload_payload",
    "load_config",
    "redact_text",
    "save_config",
]
